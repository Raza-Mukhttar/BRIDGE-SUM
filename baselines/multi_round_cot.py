from __future__ import annotations

import ast
import re
import sys

from bridgesum.io import DATA, OUTPUTS, merge_shards, read_jsonl, shard, write_jsonl
from bridgesum.text import split_sentences, tokens

from .truncation import CTX, fitter

QWEN = ("Qwen/Qwen2.5-7B-Instruct", "a09a35458c702b33eeacc393d103063234e8bc28")
ROUNDS, COT_MAX, MIN_KEEP, MIN_MATCH = 5, 4096, 0.6, 0.5
CRITIC_SYS = "You are a helpful assistant that scores the faithfulness of a generated summary with respect to the summarized article."
CRITIC = ("Is Summary One faithful or not based on Article One? Score as 5 faithful, 4 mostly faithful, 3 neutral, 2 mostly unfaithful, or 1 unfaithful.\n\n"
          "Article One: {a}\n\nSummary One: {s}\n\nRanking (5, 4, 3, 2, or 1):")
EDITOR = ("A summary can be inconsistent with its source article in different ways, such as Predicate Error: The predicate in the summary is inconsistent "
          "with the source article; Entity Error: The primary arguments (or their attributes) of the predicate are wrong; Circumstance Error: The additional "
          "information (like location or time) specifying the circumstance around a predicate is wrong; Out of Article Error: The summary contains information "
          "not present in the source article; Grammatical Error: The grammar of the summary is so wrong that it becomes meaningless; Coreference Error: A "
          "pronoun/reference with wrong or nonexisting antecedent; Discourse Link Error: Error in how multiple summary statements are linked together in the "
          "discourse (for example temporal ordering/causal link); and Other Error.\n\nFind the span and corresponding error type(s) in the summary that is "
          "inconsistent with the source article, then edit the summary based on the inconsistent span and error types to make it more consistent with the source "
          "article in {n} sentence(s). The post-edited summary must be the complete summary, with every sentence that needs no change copied exactly:\n\nSource article: {a}\n\nInconsistent summary: {s}\n\nExplain your reasoning step by step and answer in the following strict "
          "format (if there are multiple inconsistent spans, give only one)\n\nInconsistent span:\nError types:\nPost-edited summary:\nReasoning:")
SPAN = re.compile(r"inconsistent span\**\s*:\**\s*(.*?)\n\s*\**error types", re.I | re.S)
EDITED = re.compile(r"post-edited summary\**\s*:\**\s*(.*?)(?:\n\s*\**reasoning\**\s*:|\Z)", re.I | re.S)


def patch(summary, raw, edited):
    m = SPAN.search(raw)
    if not m:
        return None
    q = set(tokens(m.group(1)))
    sents = split_sentences(summary)
    if not q or not sents:
        return None
    jac = [len(q & set(tokens(x))) / max(1, len(q | set(tokens(x)))) for x in sents]
    i = max(range(len(sents)), key=jac.__getitem__)
    if jac[i] < MIN_MATCH:
        return None
    return " ".join(sents[:i] + [edited.strip().strip('"').strip()] + sents[i + 1:])


def _lst(x):
    return ast.literal_eval(x) if isinstance(x, str) else x


def bundle_block(bundles):
    def start(b):
        ev = _lst(b["evidence"])
        return ev[0]["start"] if ev else 0
    lines = []
    for b in sorted(bundles, key=start):
        q = "; ".join(f"{r.get('relation_type')}: {r.get('relation_value')}" for r in _lst(b["relations"]) if isinstance(r, dict))
        lines.append(f"- {b['proposition']}" + (f" [{q}]" if q else ""))
    return "\n".join(lines)


def load(partition, hosts, with_bundles=False):
    docs = {d["doc_id"]: d for d in read_jsonl(DATA / "processed" / f"{partition}.jsonl")}
    rows = {h: shard(read_jsonl(OUTPUTS / partition / f"{h}.jsonl"))[0] for h in hosts}
    if with_bundles:
        B = {r["doc_id"]: r["bundles"] for r in read_jsonl(DATA / "evidence_bundles" / f"{partition}.jsonl")}
        for d, doc in docs.items():
            if B.get(d):
                doc = dict(doc)
                doc["source"] = ("VERIFIED EVIDENCE STATEMENTS extracted from the article (each checked against the article; typed qualifiers "
                                 "in brackets):\n" + bundle_block(B[d]) + "\n\nFULL ARTICLE:\n" + doc["source"])
                docs[d] = doc
    return docs, rows


def out_dir(partition, with_bundles):
    return OUTPUTS / partition


def prefix(with_bundles):
    return "cot-bundles" if with_bundles else "cot"


def run(hosts, partition, with_bundles=False):
    from bridgesum.llm import VLLMModel
    suf = shard([])[1]
    out = out_dir(partition, with_bundles)
    todo = [h for h in hosts.split(",") if not (out / f"{prefix(with_bundles)}_{h}{suf}.jsonl").exists()]
    if not todo:
        return
    docs, rows = load(partition, todo, with_bundles)
    llm = VLLMModel(QWEN[0], gpu=0, max_model_len=CTX, quantization=None, dtype="bfloat16", revision=QWEN[1])
    tok = llm.llm.get_tokenizer()
    fit = fitter(tok, CTX - COT_MAX - 256)
    for h in todo:
        cur = {r["doc_id"]: r["summary"] for r in rows[h]}
        rounds, status, cut = {d: 0 for d in cur}, {d: "max_rounds" for d in cur}, set()
        active = [d for d in cur if cur[d].strip()]
        for d in cur:
            if not cur[d].strip():
                status[d] = "empty"
        for _ in range(ROUNDS):
            if not active:
                break
            arts = {}
            for d in active:
                arts[d], c = fit(docs[d]["source"], cur[d])
                if c:
                    cut.add(d)
            scores = llm.chat_many([(CRITIC_SYS, CRITIC.format(a=arts[d], s=cur[d])) for d in active], 8)
            edit = []
            for d, sc in zip(active, scores):
                m = re.search(r"[1-5]", sc)
                if m is None:
                    status[d] = "critic_unparsed"
                elif m.group() == "5":
                    status[d] = "faithful"
                else:
                    edit.append(d)
            prompts = [EDITOR.format(n=len(split_sentences(cur[d])) or 1, a=arts[d], s=cur[d]) for d in edit]
            outs = llm.chat_many([(CRITIC_SYS, p) for p in prompts], COT_MAX)
            active = []
            for d, o in zip(edit, outs):
                m = EDITED.search(o)
                new = m.group(1).strip() if m else ""
                if not new:
                    status[d] = "editor_unparsed"
                    continue
                if len(new.split()) < MIN_KEEP * len(cur[d].split()):
                    new = patch(cur[d], o, new)
                    if new is None:
                        status[d] = "editor_truncated"
                        continue
                if new == cur[d]:
                    status[d] = "editor_no_change"
                    continue
                cur[d], rounds[d] = new, rounds[d] + 1
                active.append(d)
        write_jsonl(out / f"{prefix(with_bundles)}_{h}{suf}.jsonl",
                    [{"doc_id": r["doc_id"], "system": f"{prefix(with_bundles)}_{h}", "host": h, "summary": cur[r["doc_id"]],
                      "words": len(cur[r["doc_id"]].split()), "edited": cur[r["doc_id"]].strip() != r["summary"].strip(),
                      "rounds": rounds[r["doc_id"]], "stop": status[r["doc_id"]], "source_cut": r["doc_id"] in cut} for r in rows[h]])
    llm.close()


if __name__ == "__main__":
    flags = [x for x in sys.argv[1:] if x.startswith("--")]
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    wb = "--bundles" in flags
    if a[0] == "merge":
        for h in a[1].split(","):
            print("merged", len(merge_shards(out_dir(a[2], wb) / f"{prefix(wb)}_{h}")))
    else:
        run(a[1], a[2], wb)
