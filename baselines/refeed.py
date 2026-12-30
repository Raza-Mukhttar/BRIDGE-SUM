from __future__ import annotations

import os
import re
import sys
from collections import Counter

from bridgesum.io import DATA, OUTPUTS, merge_shards, read_jsonl, shard, write_jsonl
from bridgesum.text import split_sentences

from .truncation import CTX, fitter

LLAMA = ("meta-llama/Llama-3.1-8B-Instruct", "0e9e39f249a16976918f6564b8830bc894c89659")
REFEED = ("DISLab/ReFeed-8B", "6c97ff855b8689c4b585127ff7bfd46e5fbfbd4c")
REFEED_COMMIT = "a397ee47540d1292074c6c3315e443bb1471f621"
TEMP, MAXTOK, ATTEMPTS, MIN_ANSWER = 0.6, 7000, 3, 10
TAG = re.compile(r"<answer>\s*(.*?)\s*(?:</answer>|\Z)", re.S)

REFEED_SYSTEM = "Your role as an assistant involves thoroughly exploring questions through a systematic long thinking process before providing the final precise and accurate solutions. This requires engaging in a comprehensive cycle of analysis, summarizing, exploration, reassessment, reflection, backtracing, and iteration to develop well-considered thinking process. Please structure your response into two main sections: Think and Answer. In the Think section, detail your reasoning process using the specified format: <think> {thought with steps separated with '\\n\\n'} </think> Each step should include detailed considerations such as analisying questions, summarizing relevant findings, brainstorming new ideas, verifying the accuracy of the current steps, refining any errors, and revisiting previous steps. In the Answer section, based on various attempts, explorations, and reflections from the Think section, systematically present the final solution that you deem correct. The solution should remain a logical, accurate, concise expression style and detail necessary step needed to reach the conclusion, formatted as follows: <answer> {final formatted, precise, and clear solution} </answer> Now, try to solve the following question through the above guidelines:"
REFEED_USER = "Your goal is to deliberate on the provided feedback and propose actionable and specific aggregated feedback based on it.\n\nInstructions:\n1. Deliberate on the characteristics an ideal summary should achieve.\n2. Assess and choose the validity of the given feedback in improving the summary considering feedback quality criteria:\n- Faithfulness: Out-of-article, Entity, Relation, Sentence errors\n- Completeness: missing key content\n- Conciseness: unnecessary or non-key content\n3. Aggregate the valid feedback and revise the summary by incorporating it.\n4. Check whether revisions harm other quality dimensions.\n\nDocument:\n{doc_}\n\nSummary:\n{whole_summary}\n\nFeedback:\n{report_text}"

JUDGE_SYSTEM = "You are a meticulous evaluator of summaries. Reply with JSON only."
ERROR_TYPES = ["out-of-context error", "entity error", "predicate error", "circumstantial error", "grammatical error",
               "coreference error", "linking error", "no error"]
KEYFACT_SOURCE = ("You will be provided with a document. Decompose its main content into a set of key facts: short, atomic statements, each expressing one piece "
                  "of information, at most 16 in total.\n\nDocument:\n{}\n\nReturn JSON: {{\"key_facts\": [\"...\", \"...\"]}}")


def factcheck_prompt(source, sents):
    numbered = "\n".join(f"[{i + 1}] {s}" for i, s in enumerate(sents))
    return (f"You will be provided with a document and a summary split into numbered sentences. For each sentence, "
            f"decide whether it contains a factual error relative to the document. Error categories: "
            f"{', '.join(ERROR_TYPES)}.\n\nDocument:\n{source}\n\nSummary sentences:\n{numbered}\n\n"
            f'Return JSON: {{"sentences": [{{"id": 1, "category": "<one category>"}}, ...]}} with one entry per sentence.')


def align_prompt(keyfacts, sents):
    numbered = "\n".join(f"[{i + 1}] {s}" for i, s in enumerate(sents))
    kf = "\n".join(f"K{i + 1}: {k}" for i, k in enumerate(keyfacts))
    return (f"You will be provided with key facts and a summary split into numbered sentences. For each key fact, decide "
            f"whether the summary conveys it (Yes/No) and list the sentence ids that convey it.\n\nKey facts:\n{kf}\n\n"
            f"Summary sentences:\n{numbered}\n\n"
            f'Return JSON: {{"alignment": [{{"key_fact": "K1", "covered": "Yes"|"No", "sentences": [1, 3]}}, ...]}}')


SEP = "\n\n"


def report(sents, faith, facts, comp, conc):
    bad = [i for i, x in enumerate(faith) if not x]
    f = "***Faithfulness Feedback***\n\n" + ("All sentences are factually consistent with the Document.\n" if not bad else
                                            "These summary sentences are factually inconsistent with the Document: \n" + "".join(f"- Sentence {i + 1}: {sents[i]}\n" for i in bad))
    miss = [i for i, x in enumerate(comp) if not x]
    c = "***Completeness Feedback***\n\n" + ("All key contents are included in the summary.\n" if not miss else
                                            "These key contents are missing in the summary: \n" + "".join(f"Missing key content {i + 1}: {facts[i]}\n" for i in miss))
    un = [i for i, x in enumerate(conc) if not x]
    k = "***Conciseness Feedback***\n\n" + ("All summary sentences contain key content.\n" if not un else
                                           "These summary sentences do not contain key content: \n" + "".join(f"Sentence {i + 1}: {sents[i]}\n" for i in un))
    return SEP.join([f, c, k])


def labels(fo, ao, n, nk):
    faith, comp, conc = [1] * n, [1] * nk, [1] * n
    if isinstance(fo, dict):
        for e in fo.get("sentences", []) or []:
            try:
                i = int(e["id"]) - 1
                if 0 <= i < n and not str(e.get("category", "")).lower().startswith("no error"):
                    faith[i] = 0
            except (KeyError, TypeError, ValueError):
                pass
    if isinstance(ao, dict):
        used, seen = set(), False
        for j, e in enumerate(ao.get("alignment", []) or []):
            if not isinstance(e, dict):
                continue
            seen = True
            yes = str(e.get("covered", "")).lower().startswith("y")
            m = re.search(r"\d+", str(e.get("key_fact", "")))
            i = int(m.group()) - 1 if m else j
            if 0 <= i < nk and not yes:
                comp[i] = 0
            if yes:
                for s in e.get("sentences", []) or []:
                    try:
                        used.add(int(s) - 1)
                    except (TypeError, ValueError):
                        pass
        if seen:
            conc = [int(i in used) for i in range(n)]
    return faith, comp, conc


def clean_answer(t):
    t = re.sub(r"^\s*(?:\*\*[^*\n]*\*\*:?\s*)+", "", t)
    m = re.search(r"\\boxed\{\\text\{(.*)\}\s*\}", t, re.S)
    if m:
        t = m.group(1)
    t = re.sub(r"\\[\[\]]", "", t)
    t = re.sub(r"\\([%$&_#])", r"\1", t).strip()
    return t if len(t.split()) >= MIN_ANSWER else ""


def parse(o):
    m = TAG.search(o)
    return (clean_answer(m.group(1)) if m else ""), (m.group(1) if m else "")


def row(name, h, r, s, **extra):
    return {"doc_id": r["doc_id"], "system": name, "host": h, "summary": s, "words": len(s.split()), "edited": s.strip() != r["summary"].strip()} | extra


def load(partition, hosts):
    docs = {d["doc_id"]: d for d in read_jsonl(DATA / "processed" / f"{partition}.jsonl")}
    return docs, {h: shard(read_jsonl(OUTPUTS / partition / f"{h}.jsonl"))[0] for h in hosts}


def llm_of(model):
    from bridgesum.llm import VLLMModel
    return VLLMModel(model[0], gpu=0, max_model_len=CTX, quantization=None, dtype="bfloat16", revision=model[1])


def prompt_of(r, f, docs, fit):
    rep = report(f["sentences"], f["faith"], f["keyfacts"], f["comp"], f["conc"])
    doc, cut = fit(docs[r["doc_id"]]["source"], REFEED_SYSTEM + REFEED_USER + r["summary"] + rep)
    return REFEED_USER.replace("{doc_}", doc).replace("{whole_summary}", r["summary"]).replace("{report_text}", rep), cut


def run(hosts, partition):
    suf = shard([])[1]
    out = OUTPUTS / partition
    todo = [h for h in hosts.split(",") if not (out / f"refeed-initial_{h}{suf}.jsonl").exists()]
    if not todo:
        return
    docs, rows = load(partition, todo)
    out.mkdir(parents=True, exist_ok=True)
    fb_file = {h: out / f"refeed_feedback_{h}{suf}.jsonl" for h in todo}
    if not all(f.exists() for f in fb_file.values()):
        m = llm_of(LLAMA)
        tok = m.llm.get_tokenizer()
        fit = fitter(tok, CTX - 1400)
        kf_file = out / f"keyfacts_source{suf}.jsonl"
        ids = sorted({r["doc_id"] for h in todo for r in rows[h]})
        if kf_file.exists():
            kf = {r["doc_id"]: r["key_facts"] for r in read_jsonl(kf_file)}
        else:
            P = KEYFACT_SOURCE
            got = m.chat_json_many(JUDGE_SYSTEM, [P.format(fit(docs[d]["source"], P)[0]) for d in ids], 800)
            kf = {d: [k for k in (o or {}).get("key_facts", []) if isinstance(k, str)][:16] if isinstance(o, dict) else [] for d, (o, _) in zip(ids, got)}
            write_jsonl(kf_file, [{"doc_id": d, "key_facts": kf[d]} for d in ids])
        for h in todo:
            if fb_file[h].exists():
                continue
            S = {r["doc_id"]: split_sentences(r["summary"]) or [r["summary"]] for r in rows[h]}
            fc = m.chat_json_many(JUDGE_SYSTEM, [factcheck_prompt(fit(docs[r["doc_id"]]["source"], " ".join(S[r["doc_id"]]))[0], S[r["doc_id"]]) for r in rows[h]], 1200)
            al = m.chat_json_many(JUDGE_SYSTEM, [align_prompt(kf[r["doc_id"]], S[r["doc_id"]]) for r in rows[h]], 1200)
            res = []
            for r, (fo, _), (ao, _) in zip(rows[h], fc, al):
                d = r["doc_id"]
                fa, co, cn = labels(fo, ao, len(S[d]), len(kf[d]))
                res.append({"doc_id": d, "sentences": S[d], "keyfacts": kf[d], "faith": fa, "comp": co, "conc": cn,
                            "parsed": isinstance(fo, dict) and isinstance(ao, dict)})
            write_jsonl(fb_file[h], res)
        m.close()
    llm = llm_of(REFEED)
    tok = llm.llm.get_tokenizer()
    fit = fitter(tok, CTX - MAXTOK - 256)
    for h in todo:
        fb = {r["doc_id"]: r for r in read_jsonl(fb_file[h])}
        Q = [prompt_of(r, fb[r["doc_id"]], docs, fit) for r in rows[h]]
        outs = llm.chat_many([(REFEED_SYSTEM, q) for q, _ in Q], MAXTOK, temperature=TEMP)
        res = []
        for r, o, (_, cut) in zip(rows[h], outs, Q):
            s, ans = parse(o)
            res.append(row(f"refeed_{h}", h, r, s or r["summary"], answer_parsed=bool(s), feedback_parsed=fb[r["doc_id"]]["parsed"], answer_text=ans,
                           source_cut=cut))
        write_jsonl(out / f"refeed-initial_{h}{suf}.jsonl", res)
    llm.close()


def feedback(p, h):
    fb = {}
    for f in sorted((OUTPUTS / p).glob(f"refeed_feedback_{h}.shard*of5.jsonl")) or [OUTPUTS / p / f"refeed_feedback_{h}.jsonl"]:
        fb.update({r["doc_id"]: r for r in read_jsonl(f)})
    return fb


def make_llm():
    os.environ.setdefault("VLLM_PORT", str(30000 + 1000 * int(os.environ.get("CUDA_VISIBLE_DEVICES", "0").split(",")[0] or 0) + os.getpid() % 900))
    from vllm import LLM
    return LLM(model=REFEED[0], revision=REFEED[1], dtype="bfloat16", max_model_len=CTX, seed=0, enforce_eager=False,
               gpu_memory_utilization=float(os.environ.get("BRIDGE_GPU_UTIL", "0.9")))


def resample(hosts, p):
    from vllm import SamplingParams
    suf = shard([])[1]
    k = int(os.environ["CL_SHARD"].split("/")[0]) if os.environ.get("CL_SHARD") else 0
    out = OUTPUTS / p
    todo = [h for h in hosts.split(",") if not (out / f"refeed_{h}{suf}.jsonl").exists()]
    if not todo:
        return
    docs = {d["doc_id"]: d for d in read_jsonl(DATA / "processed" / f"{p}.jsonl")}
    llm, fit = None, None
    for h in todo:
        rows = shard(read_jsonl(out / f"{h}.jsonl"))[0]
        stored = {r["doc_id"]: r for r in read_jsonl(out / f"refeed-initial_{h}.jsonl")}
        fb = feedback(p, h)
        bad = [r for r in rows if not stored[r["doc_id"]]["answer_parsed"]]
        rawf = out / f"refeed_raw_{h}{suf}.jsonl"
        raws = read_jsonl(rawf) if rawf.exists() else []
        got = {}
        for x in raws:
            if x["usable"] and x["doc_id"] not in got:
                got[x["doc_id"]] = x
        done_att = Counter(x["doc_id"] for x in raws)
        if bad and llm is None:
            llm = make_llm()
            fit = fitter(llm.get_tokenizer(), CTX - MAXTOK - 256)
        prompts = {r["doc_id"]: prompt_of(r, fb[r["doc_id"]], docs, fit) for r in bad}
        for a in range(1, ATTEMPTS + 1):
            need = [r for r in bad if r["doc_id"] not in got and done_att[r["doc_id"]] < a]
            if not need:
                continue
            msgs = [[{"role": "system", "content": REFEED_SYSTEM}, {"role": "user", "content": prompts[r["doc_id"]][0]}] for r in need]
            params = [SamplingParams(temperature=TEMP, max_tokens=MAXTOK, seed=100000 * a + 1000 * k + i) for i in range(len(need))]
            outs = llm.chat(msgs, params, use_tqdm=False)
            new = []
            for r, o in zip(need, outs):
                c = o.outputs[0]
                s, ans = parse(c.text.strip())
                x = {"doc_id": r["doc_id"], "attempt": a, "raw": c.text, "finish_reason": c.finish_reason, "n_tokens": len(c.token_ids),
                     "has_tag": "<answer>" in c.text, "answer_text": ans, "usable": bool(s), "source_cut": prompts[r["doc_id"]][1]}
                new.append(x)
                if x["usable"]:
                    got[r["doc_id"]] = x
            raws += new
            write_jsonl(rawf, raws)
            print(h, "attempt", a, "sampled", len(need), "usable", sum(x["usable"] for x in new), flush=True)
        res = []
        for r in rows:
            st = stored[r["doc_id"]]
            if st["answer_parsed"]:
                res.append({k: v for k, v in st.items() if k != "source_cut"} | {"resampled": False, "attempts": 0, "source_cut": st["source_cut"]})
                continue
            x = got.get(r["doc_id"])
            s = clean_answer(x["answer_text"]) if x else ""
            n = sum(1 for y in raws if y["doc_id"] == r["doc_id"])
            res.append(row(f"refeed_{h}", h, r, s or r["summary"], answer_parsed=bool(s), feedback_parsed=st.get("feedback_parsed"),
                           answer_text=x["answer_text"] if x else "", resampled=True, attempts=n, source_cut=prompts[r["doc_id"]][1]))
        write_jsonl(out / f"refeed_{h}{suf}.jsonl", res)


if __name__ == "__main__":
    cmd, hs, part = sys.argv[1:4]
    if cmd == "run":
        run(hs, part)
    elif cmd == "resample":
        resample(hs, part)
    else:
        name = "refeed-initial" if cmd == "merge-initial" else "refeed"
        for h in hs.split(","):
            print("merged", h, len(merge_shards(OUTPUTS / part / f"{name}_{h}")))
