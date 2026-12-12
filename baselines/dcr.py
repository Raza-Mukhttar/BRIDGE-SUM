from __future__ import annotations

import ast
import os
import sys
import time

from bridgesum.io import DATA, OUTPUTS, get_logger, merge_shards, read_jsonl, shard, write_jsonl
from bridgesum.text import split_sentences, tokens

from .truncation import CTX as DCR_CTX, REFINE_MAX, dcr_fits

QWEN = ("Qwen/Qwen2.5-7B-Instruct", "a09a35458c702b33eeacc393d103063234e8bc28")
SYSTEMS = {"default": "dcr", "bundles": "dcr-bundles", "budget": "dcr-budget"}
TAU = 0.5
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


def refine_prompt(summary: str, fb: list) -> str:
    return (f"SUMMARY:\n{summary}\n\nFEEDBACK ON FLAGGED SENTENCES:\n"
            + "\n\n".join(f"Sentence: {s}\nFeedback: {c}" for s, c in fb)
            + "\n\nRevise the summary: fix only the flagged sentences according to the feedback (correct or "
            "delete them) and keep every other sentence exactly as it is. Output only the revised summary "
            "as continuous prose.")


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
    import torch
    from bridgesum.alignment import best_window
    from bridgesum.minicheck import MiniCheck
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
    mc = MiniCheck(gpu=0, bf16=True)
    flags = {}
    for h in todo:
        for r in rows[h]:
            sents = split_sentences(r["summary"]) if r["summary"].strip() else []
            pd = proc[r["doc_id"]]
            sc = mc.pair_scores([(best_window(pd, s), s) for s in sents]) if sents else []
            flags[h, r["doc_id"]] = [(s, x) for s, x in zip(sents, sc) if x < TAU]
    del mc
    torch.cuda.empty_cache()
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


def merge(mode: str, hosts: str, p: str):
    system = SYSTEMS[mode] if mode in SYSTEMS else SYSTEMS[mode.split("-", 1)[1]] + "-verifier"
    for h in hosts.split(","):
        rows = merge_shards(OUTPUTS / p / f"{system}_{h}")
        if mode == "budget":
            write_jsonl(OUTPUTS / p / f"dcr-budget-one_round_{h}.jsonl", [{"doc_id": r["doc_id"], "system": f"dcr-budget-one_round_{h}", "host": h,
                        "summary": r["summary_r1"], "words": len(r["summary_r1"].split())} for r in rows])
        print("merged", system, h, len(rows))


def verify(src_mode: str, hosts: str, p: str):
    import difflib
    from bridgesum.alignment import best_window, evidence_context
    from bridgesum.io import load_config
    from bridgesum.minicheck import MiniCheck
    v = load_config("default")["verifier"]
    tau, max_op, max_ratio = v["tau_support"], v["max_added_words_op"], v["max_added_ratio"]
    log = get_logger(f"dcr_verify_{src_mode}_{p}")
    proc = {d["doc_id"]: d for d in read_jsonl(DATA / "processed" / f"{p}.jsonl")}
    bundles = load_bundles(p)
    suf = shard([])[1]
    src_sys = SYSTEMS[src_mode]
    outname = f"{src_sys}-verifier"
    todo = [h for h in hosts.split(",") if not (OUTPUTS / p / f"{outname}_{h}{suf}.jsonl").exists()]
    mc = MiniCheck(gpu=0, bf16=True) if todo else None
    for h in todo:
        ed = {r["doc_id"]: r for r in read_jsonl(OUTPUTS / p / f"{src_sys}_{h}.jsonl")}
        als = {a["doc_id"]: claim_bundles(a) for a in read_jsonl(DATA / "alignments" / f"{h}_{p}.jsonl")}
        items = []
        for r in host_rows(h, p):
            s0, s1 = r["summary"], ed[r["doc_id"]]["summary"]
            A, Bs = (split_sentences(s0) if s0.strip() else []), (split_sentences(s1) if s1.strip() else [])
            ops = list(difflib.SequenceMatcher(a=A, b=Bs, autojunk=False).get_opcodes())
            pd, cb = proc[r["doc_id"]], als.get(r["doc_id"], {})
            hunks = []
            for tag, i1, i2, j1, j2 in ops:
                if tag == "equal":
                    continue
                old, new = A[i1:i2], Bs[j1:j2]
                bid = next((cb[o.strip()][0] for o in old if cb.get(o.strip())), None)
                ctx = evidence_context(pd, bundles[bid]) if bid in bundles else None
                pairs = [(prem, x) for x in new for prem in [best_window(pd, x)] + ([ctx] if ctx else [])]
                hunks.append({"i": (i1, i2, j1, j2), "old": old, "new": new, "pairs": pairs})
            items.append((r, s0, s1, A, Bs, ops, hunks))
        flat = [pr for it in items for hk in it[6] for pr in hk["pairs"]]
        sc = iter(mc.pair_scores(flat) if flat else [])
        out, n_h, n_acc, why = [], 0, 0, {}
        for r, s0, s1, A, Bs, ops, hunks in items:
            w0, added = len(s0.split()), 0
            keep = {}
            for hk in hunks:
                ss = [next(sc) for _ in hk["pairs"]]
                per, k = [], 0
                npre = len(hk["pairs"]) // max(1, len(hk["new"])) if hk["new"] else 0
                for _ in hk["new"]:
                    per.append(max(ss[k:k + npre]))
                    k += npre
                add = sum(len(x.split()) for x in hk["new"]) - sum(len(x.split()) for x in hk["old"])
                fails = [f for f, bad in (("support", any(x < tau for x in per)),
                                          ("length", add > max_op or added + max(0, add) > max_ratio * w0)) if bad]
                ok = not fails
                if ok:
                    added += max(0, add)
                keep[hk["i"]] = ok
                n_h += 1
                n_acc += ok
                for f in fails:
                    why[f] = why.get(f, 0) + 1
            if not hunks or all(keep.values()):
                final = s1
            elif not any(keep.values()):
                final = s0
            else:
                parts = []
                for tag, i1, i2, j1, j2 in ops:
                    parts += Bs[j1:j2] if tag == "equal" or keep[(i1, i2, j1, j2)] else A[i1:i2]
                final = " ".join(parts)
            out.append({"doc_id": r["doc_id"], "system": f"{outname}_{h}", "host": h, "summary": final, "words": len(final.split()),
                        "hunks": len(hunks), "accepted": sum(keep.values()), "changed": final.strip() != s0.strip()})
        write_jsonl(OUTPUTS / p / f"{outname}_{h}{suf}.jsonl", out)
        log.info("%s %s %s: %d docs, hunks %d, accepted %d, fails %s", outname, h, p, len(out), n_h, n_acc, why)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "merge":
        merge(*a[1:4])
    elif a[0] == "verify":
        verify(a[1], a[2], a[3])
    elif a[0] == "budget":
        run_budget(a[1], a[2])
    else:
        run_single(a[1], a[2], a[0])
