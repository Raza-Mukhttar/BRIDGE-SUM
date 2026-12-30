from __future__ import annotations

import argparse
import re
from pathlib import Path
from statistics import mean

from bridgesum.io import OUTPUTS, read_jsonl
from evaluation.alignscore import load_cache
from evaluation.bootstrap import alignscore_outputs

NONDEV_PARTS = ("billsum", "ectsum", "multilexsum")
PART_NAMES = {"billsum": "BillSum", "ectsum": "ECTSum", "multilexsum": "Multi-LexSum"}
HOSTS = [f"{m}_{w}" for w in ("qwen2.5-7b", "llama3.1-8b") for m in ("selfplan", "cahm", "cams")]
FIRST = 10


def summaries(p, name):
    return {r["doc_id"]: r["summary"] for r in read_jsonl(OUTPUTS / p / f"{name}.jsonl")}


def summac_sentences(text):
    from nltk.tokenize import sent_tokenize
    return [s for s in sent_tokenize(text) if len(s) > 10]


def norm(t):
    return re.sub(r"\s+", " ", t).strip()


def alignscore_rows(p, system):
    return {r["doc_id"]: r for r in read_jsonl(Path(alignscore_outputs()) / p / f"alignscore_{system}.jsonl")}


def added_stats(parts=NONDEV_PARTS):
    res = {}
    for p in parts:
        S = {"implied": [], "k": [], "ext": [], "unch": [], "short": [], "add_fact": [], "missing": 0}
        for h in HOSTS:
            A, D, B = (alignscore_rows(p, f"{s}_{h}") for s in ("dcr-append", "dcr", "bridgesum"))
            dw = {d: len(s.split()) for d, s in summaries(p, f"dcr_{h}").items()}
            bw = {r["doc_id"]: r["words"] for r in read_jsonl(OUTPUTS / p / f"bridgesum_{h}.jsonl")}
            for r in read_jsonl(OUTPUTS / p / f"dcr-append_{h}.jsonl"):
                d = r["doc_id"]
                if d not in A or d not in D or d not in B:
                    continue
                a, x, b = A[d], D[d], B[d]
                k = a["n_sents"] - x["n_sents"]
                gap = a["alignscore"] - b["alignscore"]
                if r["words"] != dw[d] and k > 0:
                    S["implied"].append((a["alignscore"] * a["n_sents"] - x["alignscore"] * x["n_sents"]) / k)
                    S["k"].append(k)
                    S["ext"].append(gap)
                    if r["words"] <= bw[d]:
                        S["short"].append(gap)
                else:
                    S["unch"].append(gap)
            cache = load_cache(p, h)
            for r in read_jsonl(OUTPUTS / p / f"bridgesum_{h}.jsonl"):
                acc = {v["op_index"] for v in r.get("validation", []) if v.get("accepted")}
                cs = cache.get(r["doc_id"], {})
                for ch in r.get("changes", []):
                    if ch["op"] != "ADD_FACT" or ch["op_index"] not in acc:
                        continue
                    for t in (ch["new"].values() if isinstance(ch["new"], dict) else [ch["new"]]):
                        t = str(t).strip()
                        if t and t in cs:
                            S["add_fact"].append(cs[t])
                        elif t:
                            S["missing"] += 1
        res[p] = S
    return res


def added_quality(parts=NONDEV_PARTS):
    res = added_stats(parts)
    f = lambda xs: f"{100 * mean(xs):.1f}"
    g = lambda xs: f"{100 * mean(xs):+.1f}"
    return ["## AlignScore of added sentences (×100)", "",
            "| | " + " | ".join(PART_NAMES[p] for p in parts) + " |", "| --- " * (len(parts) + 1) + "|",
            "| Sentence appended to DCR | " + " | ".join(f(res[p]["implied"]) for p in parts) + " |",
            "| Sentence added by Bridge-Sum's Add-Fact | " + " | ".join(f(res[p]["add_fact"]) for p in parts) + " |",
            "| Sentences appended per extended summary | " + " | ".join(f"{mean(res[p]['k']):.1f}" for p in parts) + " |",
            "| DCR + append minus Bridge-Sum, AlignScore, extended summaries | " + " | ".join(g(res[p]["ext"]) for p in parts) + " |",
            "| DCR + append minus Bridge-Sum, AlignScore, extended summaries no longer than Bridge-Sum's | " +
            " | ".join(g(res[p]["short"]) for p in parts) + " |",
            "| DCR + append minus Bridge-Sum, AlignScore, summaries left unchanged | " + " | ".join(g(res[p]["unch"]) for p in parts) + " |",
            "", "Sentence appended to DCR: (AlignScore(DCR + append) × sentences − AlignScore(DCR) × sentences) / appended sentences, on "
            "the summaries the append extended. Add-Fact sentences: sentence-level AlignScore from the scoring cache.", ""]


def position_shares(parts=NONDEV_PARTS):
    af_in = af_n = app_in = app_n = 0
    for p in parts:
        for h in HOSTS:
            N, NA = summaries(p, f"bridgesum-no_add_fact_{h}"), summaries(p, f"bridgesum-no_add_fact-append_{h}")
            for r in read_jsonl(OUTPUTS / p / f"bridgesum_{h}.jsonl"):
                d = r["doc_id"]
                af = [t for i, t in r["claims_final"] if i.startswith("a")]
                xb = summac_sentences(r["summary"])
                pos = [i for i, s in enumerate(xb) if any(norm(s) in norm(t) or norm(t) in norm(s) for t in af)]
                af_in += sum(i < FIRST for i in pos)
                af_n += len(af)
                if NA[d] != N[d]:
                    xn, xna = summac_sentences(N[d]), summac_sentences(NA[d])
                    app_in += max(0, min(FIRST, len(xna)) - min(FIRST, len(xn)))
                    app_n += len(xna) - len(xn)
    return 100 * app_in / app_n, 100 * af_in / af_n


def positions(parts=NONDEV_PARTS):
    app, af = position_shares(parts)
    return ["## Where added facts stand (SummaC sentences)", "",
            "| Added facts | Within the first ten sentences |", "| --- | --- |",
            f"| Appended to Bridge-Sum without its added facts | {app:.1f}% |",
            f"| Inserted by Bridge-Sum's Add-Fact | {af:.1f}% |", ""]


def changed_counts(parts=NONDEV_PARTS):
    n = dele = ext = 0
    for p in parts:
        for h in HOSTS:
            H, D = summaries(p, h), summaries(p, f"dcr_{h}")
            n += len(H)
            dele += sum(s != H[d] for d, s in summaries(p, f"deletion_only_{h}").items())
            ext += sum(s != D[d] for d, s in summaries(p, f"dcr-append_{h}").items())
    return dele, ext, n


def control_counts(parts=NONDEV_PARTS):
    dele, ext, n = changed_counts(parts)
    return ["## Outputs the controls change", "", "| Control | Changed outputs |", "| --- | --- |",
            f"| Deletion-only | {dele:,} of {n:,} |", f"| DCR + append | {ext:,} of {n:,} |", ""]


def main():
    ap = argparse.ArgumentParser(description="Analyses of the added facts: their AlignScore, their position, and the outputs the controls change.")
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    text = "\n".join(["# Added facts", ""] + added_quality() + positions() + control_counts())
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(text)
    print(text)


if __name__ == "__main__":
    main()
