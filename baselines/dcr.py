from __future__ import annotations

import ast
import os
import re
import sys
import time

from bridgesum.io import DATA, OUTPUTS, get_logger, merge_shards, read_jsonl, shard, write_jsonl
from bridgesum.text import sentence_spans, split_sentences, tokens

from .truncation import CTX as DCR_CTX, REFINE_MAX, dcr_fits

QWEN = ("Qwen/Qwen2.5-7B-Instruct", "a09a35458c702b33eeacc393d103063234e8bc28")
SYSTEMS = {"default": "dcr", "bundles": "dcr-bundles", "budget": "dcr-budget"}
TAU = 0.5
MARGIN, SENT_MAX = 64, 512
BUDGET = {"billsum": 9, "ectsum": 16, "multilexsum": 46}
N_CAND, MAX_ROUNDS = 4, 6
SYS = "You are a careful editor who checks summaries against their source documents."


def critique_prompt(passages: str, sentence: str) -> str:
    return (f"SOURCE PASSAGES:\n{passages}\n\nSUMMARY SENTENCE:\n{sentence}\n\nThis sentence may "
            "contain information that the source does not support. Explain specifically which part is "
            "unsupported or wrong according to the passages and how it should be corrected (or say that "
            "it should be removed). Be brief.")


def critique_prompt_bundles(evidence: str, sentence: str) -> str:
    return (f"EVIDENCE BUNDLES (source facts with their qualifiers and evidence):\n{evidence}\n\n"
            f"SUMMARY SENTENCE:\n{sentence}\n\nThis sentence may contain information that the source does not "
            "support. Explain specifically which part is unsupported or wrong according to the evidence "
            "and how it should be corrected (or say that it should be removed). Be brief.")


def feedback(fb: list) -> str:
    return "\n\n".join(f"Sentence: {s}\nFeedback: {c}" for s, c in fb)


def refine_prompt(summary: str, fb: list) -> str:
    return (f"SUMMARY:\n{summary}\n\nFEEDBACK ON FLAGGED SENTENCES:\n" + feedback(fb)
            + "\n\nRevise the summary: fix only the flagged sentences according to the feedback (correct or "
            "delete them) and keep every other sentence exactly as it is. Output only the revised summary "
            "as continuous prose.")


def refine_prompt_source(source: str, summary: str, fb: list) -> str:
    return (f"SOURCE DOCUMENT:\n{source}\n\nSUMMARY:\n{summary}\n\nFEEDBACK ON FLAGGED SENTENCES:\n" + feedback(fb)
            + "\n\nRevise the summary: fix only the flagged sentences according to the feedback and the source document "
            "(correct or delete them) and keep every other sentence exactly as it is. Output only the revised summary as "
            "continuous prose.")


def sentence_prompt(sentence: str, critique: str) -> str:
    return (f"SUMMARY SENTENCE:\n{sentence}\n\nFEEDBACK:\n{critique}\n\nRevise the sentence according to the feedback "
            "(correct it, or reply DELETE if it should be removed). Output only the revised sentence, or DELETE.")


def windows(pd, s):
    q = set(tokens(s))
    ws = sorted(pd["windows"], key=lambda w: -len(q & set(tokens(pd["source"][w["start"]:w["end"]]))))[:2]
    return "\n\n".join(pd["source"][w["start"]:w["end"]] for w in ws)


def _lst(x):
    return ast.literal_eval(x) if isinstance(x, str) else x


def load_bundles(p):
    bundles = {}
    for r in read_jsonl(DATA / "evidence_bundles" / f"{p}.jsonl"):
        for b in r["bundles"]:
            b = dict(b)
            b["evidence"], b["relations"] = _lst(b["evidence"]), _lst(b["relations"])
            bundles[b["claim_id"]] = b
    return bundles


def claim_bundles(al):
    return {c["text"].strip(): [x["bundle"] for x in sorted(c.get("retrieved", []), key=lambda x: -x["score"])] for c in al["claims"]}


def bundle_text(pd, b):
    from bridgesum.alignment import evidence_context
    q = "; ".join(f"{r.get('relation_type')}: {r.get('relation_value')}" for r in b["relations"] if isinstance(r, dict))
    return f"Fact: {b['proposition']}\n" + (f"Qualifiers: {q}\n" if q else "") + f"Evidence: {evidence_context(pd, b)}"


def host_rows(h, p):
    return shard(read_jsonl(OUTPUTS / p / f"{h}.jsonl"))[0]


def editor(util_default: float):
    from bridgesum.llm import VLLMModel
    return VLLMModel(QWEN[0], gpu=0, max_model_len=DCR_CTX, quantization=None, dtype="bfloat16", revision=QWEN[1],
                     gpu_memory_utilization=float(os.environ.get("DCR_GPU_UTIL", util_default)))


def run_single(hosts: str, p: str, mode: str):
    log = get_logger(f"dcr_{mode}_{p}")
    system = SYSTEMS[mode]
    suf = shard([])[1]
    proc = {d["doc_id"]: d for d in read_jsonl(DATA / "processed" / f"{p}.jsonl")}
    todo = [h for h in hosts.split(",") if not (OUTPUTS / p / f"{system}_{h}{suf}.jsonl").exists()]
    if not todo:
        return
    rows = {h: host_rows(h, p) for h in todo}
    if mode == "bundles":
        bundles = load_bundles(p)
        als = {h: {a["doc_id"]: claim_bundles(a) for a in read_jsonl(DATA / "alignments" / f"{h}_{p}.jsonl")} for h in todo}
    flags = detect_flags(rows, proc)
    llm = editor(0.92)
    tok = llm.llm.get_tokenizer()
    ntok = lambda t: len(tok(t).input_ids)
    nb = {"bundle": 0, "window": 0}

    def crit_prompt(h, r, s):
        pd = proc[r["doc_id"]]
        if mode == "default":
            return critique_prompt(windows(pd, s), s)
        ids = als[h].get(r["doc_id"], {}).get(s.strip(), [])[:2]
        if ids:
            nb["bundle"] += 1
            ev = "\n\n".join(bundle_text(pd, bundles[i]) for i in ids if i in bundles)
        else:
            nb["window"] += 1
            ev = windows(pd, s)
        return critique_prompt_bundles(ev, s)
    for h in todo:
        items = [(r, s) for r in rows[h] for s, _ in flags[h, r["doc_id"]]]
        crit = llm.chat_many([(SYS, crit_prompt(h, r, s)) for r, s in items], 200)
        fb = {}
        for (r, s), c in zip(items, crit):
            fb.setdefault(r["doc_id"], []).append((s, c))
        need, skipped = [], set()
        for r in rows[h]:
            if r["doc_id"] in fb:
                if dcr_fits(ntok, r["summary"], refine_prompt(r["summary"], fb[r["doc_id"]])):
                    need.append(r)
                else:
                    skipped.add(r["doc_id"])
        outs = llm.chat_many([(SYS, refine_prompt(r["summary"], fb[r["doc_id"]])) for r in need], REFINE_MAX)
        new = {r["doc_id"]: o.strip() for r, o in zip(need, outs)}
        out = []
        for r in rows[h]:
            s = new.get(r["doc_id"], r["summary"]) if r["summary"].strip() else r["summary"]
            out.append({"doc_id": r["doc_id"], "system": f"{system}_{h}", "host": h, "summary": s, "words": len(s.split()),
                        "flagged": len(flags[h, r["doc_id"]]), "edited": r["doc_id"] in new,
                        "dcr_skipped_long": r["doc_id"] in skipped})
        write_jsonl(OUTPUTS / p / f"{system}_{h}{suf}.jsonl", out)
        log.info("%s %s %s: %d docs, %d edited, %d skipped (too long), mean flagged %.2f; critique evidence %s", system, h, p,
                 len(out), len(new), len(skipped), sum(x["flagged"] for x in out) / max(1, len(out)), nb)
    llm.close()


def run_budget(hosts: str, p: str):
    from bridgesum.alignment import best_window
    from bridgesum.minicheck import MiniCheck
    log = get_logger(f"dcr_budget_{p}")
    suf = shard([])[1]
    todo = [h for h in hosts.split(",") if not (OUTPUTS / p / f"dcr-budget_{h}{suf}.jsonl").exists()]
    if not todo:
        return
    proc = {d["doc_id"]: d for d in read_jsonl(DATA / "processed" / f"{p}.jsonl")}
    mc = MiniCheck(gpu=0, bf16=True)
    llm = editor(0.45)
    tok = llm.llm.get_tokenizer()
    ntok = lambda t: len(tok(t).input_ids)

    def detect(items):
        pairs, idx = [], []
        for i, (d, s) in enumerate(items):
            for x in (split_sentences(s) if s.strip() else []):
                pairs.append((best_window(proc[d], x), x))
                idx.append((i, x))
        sc = mc.pair_scores(pairs) if pairs else []
        per = [[] for _ in items]
        for (i, x), y in zip(idx, sc):
            per[i].append((x, y))
        out = []
        for v in per:
            fl = sorted([(x, y) for x, y in v if y < TAU], key=lambda z: z[1])
            out.append((len(fl), sum(y for _, y in v) / len(v) if v else 0.0, fl))
        return out

    for h in todo:
        t0 = time.time()
        rows = host_rows(h, p)
        st = {r["doc_id"]: {"cur": r["summary"], "calls": 0, "rounds": 0, "flagged": [], "active": bool(r["summary"].strip()),
                            "r1": r["summary"], "skipped": False, "stop": ""} for r in rows}
        det = dict(zip([r["doc_id"] for r in rows], detect([(r["doc_id"], r["summary"]) for r in rows])))
        for t in range(1, MAX_ROUNDS + 1):
            act = []
            for d, s in st.items():
                if not s["active"]:
                    continue
                nf, _, fl = det[d]
                s["flagged"].append(nf)
                k = min(nf, BUDGET[p] - s["calls"] - N_CAND)
                if nf == 0:
                    s["active"], s["stop"] = False, "no flags"
                elif k < 1:
                    s["active"], s["stop"] = False, "budget"
                else:
                    act.append((d, fl[:k]))
            if not act:
                break
            items = [(d, x) for d, fl in act for x, _ in fl]
            crit = llm.chat_many([(SYS, critique_prompt(windows(proc[d], x), x)) for d, x in items], 200)
            fb = {}
            for (d, x), c in zip(items, crit):
                fb.setdefault(d, []).append((x, c))
            need = []
            for d, fl in act:
                s = st[d]
                s["calls"] += len(fl)
                pr = refine_prompt(s["cur"], fb[d])
                if dcr_fits(ntok, s["cur"], pr):
                    need.append((d, pr))
                else:
                    s["active"], s["skipped"], s["stop"] = False, True, "too long"
            if not need:
                break
            cands = [llm.chat_many([(SYS, pr) for _, pr in need], REFINE_MAX)]
            for seed in range(1, N_CAND):
                cands.append(llm.chat_many([(SYS, pr) for _, pr in need], REFINE_MAX, temperature=0.7, top_p=0.95, seed=seed))
            flat = [(d, c[i].strip()) for i, (d, _) in enumerate(need) for c in cands]
            cdet = detect(flat)
            for i, (d, _) in enumerate(need):
                s = st[d]
                s["calls"] += N_CAND
                s["rounds"] = t
                opts = [(s["cur"], det[d])] + [(flat[i * N_CAND + j][1], cdet[i * N_CAND + j]) for j in range(N_CAND)]
                opts = [o for o in opts if o[0].strip()] or opts[:1]
                best = min(range(len(opts)), key=lambda j: (opts[j][1][0], -opts[j][1][1], j))
                if best == 0:
                    s["active"], s["stop"] = False, "no improvement"
                else:
                    s["cur"], det[d] = opts[best]
                if t == 1:
                    s["r1"] = s["cur"]
        for s in st.values():
            if s["active"]:
                s["stop"] = "max rounds"
        gpu_s = (time.time() - t0) / max(1, len(rows))
        out = []
        for r in rows:
            s = st[r["doc_id"]]
            out.append({"doc_id": r["doc_id"], "system": f"dcr-budget_{h}", "host": h, "summary": s["cur"], "words": len(s["cur"].split()),
                        "summary_r1": s["r1"], "calls": s["calls"], "rounds": s["rounds"], "flagged_per_round": s["flagged"],
                        "stop": s["stop"], "edited": s["cur"] != r["summary"], "dcr_skipped_long": s["skipped"], "gpu_s": gpu_s})
        write_jsonl(OUTPUTS / p / f"dcr-budget_{h}{suf}.jsonl", out)
        log.info("dcrm %s %s: %d docs, edited %d, mean calls %.2f, mean rounds %.2f, %.2f GPU-s/summary", h, p, len(out),
                 sum(x["edited"] for x in out), sum(x["calls"] for x in out) / max(1, len(out)),
                 sum(x["rounds"] for x in out) / max(1, len(out)), gpu_s)
    llm.close()


def detect_flags(rows: dict, proc: dict) -> dict:
    import torch
    from bridgesum.alignment import best_window
    from bridgesum.minicheck import MiniCheck
    mc = MiniCheck(gpu=0, bf16=True)
    flags = {}
    for h, rs in rows.items():
        for r in rs:
            sents = split_sentences(r["summary"]) if r["summary"].strip() else []
            pd = proc[r["doc_id"]]
            sc = mc.pair_scores([(best_window(pd, s), s) for s in sents]) if sents else []
            flags[h, r["doc_id"]] = [(s, x) for s, x in zip(sents, sc) if x < TAU]
    del mc
    torch.cuda.empty_cache()
    return flags


def run_source(hosts: str, p: str):
    log = get_logger(f"dcr_source_{p}")
    suf = shard([])[1]
    todo = [h for h in hosts.split(",") if not (OUTPUTS / p / f"dcr-source_{h}{suf}.jsonl").exists()]
    if not todo:
        return
    proc = {d["doc_id"]: d for d in read_jsonl(DATA / "processed" / f"{p}.jsonl")}
    rows = {h: host_rows(h, p) for h in todo}
    flags = detect_flags(rows, proc)
    llm = editor(0.92)
    tok = llm.llm.get_tokenizer()
    ntok = lambda t: len(tok(t).input_ids)
    fb = {}
    for h in todo:
        items = [(r, s) for r in rows[h] for s, _ in flags[h, r["doc_id"]]]
        crit = llm.chat_many([(SYS, critique_prompt(windows(proc[r["doc_id"]], s), s)) for r, s in items], 200)
        for (r, s), c in zip(items, crit):
            fb.setdefault((h, r["doc_id"]), []).append((s, c))
    plain, srcp, meta = {}, {}, {}
    for h in todo:
        for r in rows[h]:
            k = (h, r["doc_id"])
            src = proc[r["doc_id"]]["source"]
            ids = tok(src).input_ids
            budget = DCR_CTX - REFINE_MAX - MARGIN - ntok(refine_prompt_source("", r["summary"], fb.get(k, [])))
            kept = min(len(ids), max(0, budget))
            meta[k] = {"src_tokens": len(ids), "src_kept": kept, "truncated": kept < len(ids)}
            if k not in fb or not r["summary"].strip() or ntok(r["summary"]) * 1.2 + 256 > REFINE_MAX:
                continue
            if dcr_fits(ntok, r["summary"], refine_prompt(r["summary"], fb[k])):
                plain[k] = refine_prompt(r["summary"], fb[k])
            srcp[k] = refine_prompt_source(src if kept == len(ids) else tok.decode(ids[:kept], skip_special_tokens=True), r["summary"], fb[k])
    new = {}
    for h in todo:
        ks = [k for k in plain if k[0] == h]
        for k, o in zip(ks, llm.chat_many([(SYS, plain[k]) for k in ks], REFINE_MAX)):
            new["dcr-same_critiques", k] = o.strip()
    ks = sorted(srcp, key=lambda k: (k[1], k[0]))
    for k, o in zip(ks, llm.chat_many([(SYS, srcp[k]) for k in ks], REFINE_MAX)):
        new["dcr-source", k] = o.strip()
    for h in todo:
        write_jsonl(OUTPUTS / p / f"dcr-critiques_{h}{suf}.jsonl", [{"doc_id": r["doc_id"], "flags": [[s, x] for s, x in flags[h, r["doc_id"]]],
                                                                      "critiques": fb.get((h, r["doc_id"]), [])} for r in rows[h]])
        for name in ("dcr-same_critiques", "dcr-source"):
            out = []
            for r in rows[h]:
                k = (h, r["doc_id"])
                s = new.get((name, k), r["summary"]) if r["summary"].strip() else r["summary"]
                out.append({"doc_id": r["doc_id"], "system": f"{name}_{h}", "host": h, "summary": s, "words": len(s.split()),
                            "flagged": len(flags[k]), "edited": (name, k) in new, "dcr_skipped_long": k in fb and (name, k) not in new, **meta[k]})
            write_jsonl(OUTPUTS / p / f"{name}_{h}{suf}.jsonl", out)
        log.info("%s %s: %d docs, same-critique refines %d, source refines %d (%d truncated)", h, p, len(rows[h]),
                 sum(("dcr-same_critiques", (h, r["doc_id"])) in new for r in rows[h]), sum(("dcr-source", (h, r["doc_id"])) in new for r in rows[h]),
                 sum(meta[h, r["doc_id"]]["truncated"] for r in rows[h] if (h, r["doc_id"]) in srcp))
    llm.close()


LABEL = re.compile(r"^\W*(revised|corrected|rewritten|updated|edited)( summary)? sentence\W*:\s*", re.I)


def clean_sentence(o: str) -> tuple:
    notes = []
    x = o.strip()
    if LABEL.match(x):
        x = LABEL.sub("", x, count=1)
        notes.append("label")
    paras = [q for q in re.split(r"\n\s*\n", x) if q.strip()]
    if len(paras) > 1:
        notes.append("extra_paragraphs")
    x = " ".join((paras[0] if paras else "").split())
    if len(x) >= 2 and x[0] == x[-1] and x[0] in "\"'`":
        x = x[1:-1].strip()
        notes.append("quotes")
    if re.match(r"^\W*DELETE\b", x):
        return None, notes
    if not x:
        notes.append("empty")
    return x, notes


def splice(summary: str, flagged: list, revisions: list) -> str:
    spans = sentence_spans(summary)
    assert [t for *_, t in spans] == split_sentences(summary)
    out, pos, j = [], 0, 0
    for a, b, t in spans:
        if j < len(flagged) and t == flagged[j]:
            out.append(summary[pos:a])
            if revisions[j] is None:
                pos = b
                while pos < len(summary) and summary[pos] in " \t":
                    pos += 1
            else:
                out.append(revisions[j])
                pos = b
            j += 1
    assert j == len(flagged), "flagged sentences not matched in order"
    out.append(summary[pos:])
    return "".join(out).strip()


def run_sentence_edits(hosts: str, p: str):
    log = get_logger(f"dcr_sentence_edits_{p}")
    suf = shard([])[1]
    todo = [h for h in hosts.split(",") if not (OUTPUTS / p / f"dcr-sentence_edits_{h}{suf}.jsonl").exists()]
    if not todo:
        return
    rows = {h: host_rows(h, p) for h in todo}
    crit = {(h, r["doc_id"]): r for h in todo for r in read_jsonl(OUTPUTS / p / f"dcr-critiques_{h}.jsonl")}
    items = []
    for h in todo:
        for r in rows[h]:
            c = crit[h, r["doc_id"]]
            assert [s for s, _ in c["flags"]] == [s for s, _ in c["critiques"]]
            if r["summary"].strip():
                items += [((h, r["doc_id"]), i, s, fb) for i, (s, fb) in enumerate(c["critiques"])]
    llm = editor(0.90)
    outs = llm.chat_many([(SYS, sentence_prompt(s, fb)) for _, _, s, fb in items], SENT_MAX)
    llm.close()
    rev = {}
    for (k, i, s, _), o in zip(items, outs):
        rev.setdefault(k, {})[i] = (s, o)
    for h in todo:
        out = []
        for r in rows[h]:
            k = (h, r["doc_id"])
            got = rev.get(k, {})
            flagged = [got[i][0] for i in sorted(got)]
            revs, notes, raw = [], [], []
            for i in sorted(got):
                s, o = got[i]
                x, n = clean_sentence(o)
                revs.append(s if x == "" else x)
                notes += n
                raw.append(o)
            summ = splice(r["summary"], flagged, revs) if flagged else r["summary"]
            out.append({"doc_id": r["doc_id"], "system": f"dcr-sentence_edits_{h}", "host": h, "summary": summ, "words": len(summ.split()),
                        "flagged": len(crit[k]["flags"]), "calls_refine": len(flagged), "deleted": sum(x is None for x in revs),
                        "rewritten": sum(x is not None and x != s for x, s in zip(revs, flagged)),
                        "unchanged": sum(x == s for x, s in zip(revs, flagged)), "notes": notes, "raw": raw})
        write_jsonl(OUTPUTS / p / f"dcr-sentence_edits_{h}{suf}.jsonl", out)
        log.info("dcr-sentence_edits %s %s: %d docs, %d sentence refines", h, p, len(out), sum(x["calls_refine"] for x in out))


MERGE = {"default": ["dcr"], "bundles": ["dcr-bundles"], "budget": ["dcr-budget"], "source": ["dcr-critiques", "dcr-same_critiques", "dcr-source"],
         "sentence_edits": ["dcr-sentence_edits"]}


def merge(mode: str, hosts: str, p: str):
    for system in MERGE[mode]:
        for h in hosts.split(","):
            print("merged", system, h, len(merge_shards(OUTPUTS / p / f"{system}_{h}")))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "merge":
        merge(*a[1:4])
    elif a[0] == "budget":
        run_budget(a[1], a[2])
    elif a[0] == "source":
        run_source(a[1], a[2])
    elif a[0] == "sentence_edits":
        run_sentence_edits(a[1], a[2])
    else:
        run_single(a[1], a[2], a[0])
