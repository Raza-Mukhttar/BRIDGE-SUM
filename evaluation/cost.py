from __future__ import annotations

import argparse
from collections import defaultdict
from pathlib import Path
from statistics import mean

from bridgesum.io import DATA, OUTPUTS, read_jsonl

NONDEV_PARTS = ("billsum", "ectsum", "multilexsum")
PART_NAMES = {"govreport": "GovReport", "pubmed": "PubMed", "billsum": "BillSum", "ectsum": "ECTSum", "multilexsum": "Multi-LexSum"}
HOSTS = [f"{m}_{w}" for w in ("qwen2.5-7b", "llama3.1-8b") for m in ("selfplan", "cahm", "cams")]
LAYERS = (("DCR", "dcr"), ("ReFeed", "refeed"), ("Multi-Round CoT", "cot"), ("Bridge-Sum, editing", "bridgesum"),
          ("DCR + more calls", "dcr-budget"), ("DCR + sentence edits", "dcr-sentence_edits"))
ALLOWED = {"billsum": 9, "ectsum": 16, "multilexsum": 46}


def calls(layer: str, r: dict) -> int:
    if layer == "Bridge-Sum, editing":
        return sum(o["op"] in ("REPLACE_CLAIM", "ATTACH_QUALIFIER", "REBIND_RELATION") for o in r["plan"]["operations"])
    if layer == "DCR":
        return int(r.get("flagged", 0)) + int(bool(r.get("edited")))
    if layer == "DCR + more calls":
        return int(r["calls"])
    if layer == "DCR + sentence edits":
        return int(r["flagged"]) + int(r["calls_refine"])
    if layer == "ReFeed":
        return 1 + int(r.get("attempts", 0))
    k = int(r.get("rounds", 0))
    return 2 * k + (0 if r.get("stop") == "max_rounds" else 1)


def windows_per_doc(partition: str) -> list:
    win = defaultdict(int)
    for f in (DATA / "evidence_bundles" / "raw").glob(f"{partition}.shard*of5.jsonl"):
        for r in read_jsonl(f):
            win[r["doc_id"]] += 1
    if not win:
        return [int(r["n_windows"]) for r in read_jsonl(DATA / "evidence_bundles" / f"{partition}.jsonl")]
    return list(win.values())


def table(parts=NONDEV_PARTS, refeed_outputs: Path | None = None) -> dict:
    res = {}
    for p in parts:
        res[p] = {}
        for layer, name in LAYERS:
            base = refeed_outputs if (layer == "ReFeed" and refeed_outputs) else OUTPUTS
            res[p][layer] = mean(calls(layer, r) for h in HOSTS for r in read_jsonl(Path(base) / p / f"{name}_{h}.jsonl"))
        win = mean(windows_per_doc(p))
        res[p]["Bridge-Sum, total"] = res[p]["Bridge-Sum, editing"] + win
        res[p]["Bridge-Sum, shared"] = res[p]["Bridge-Sum, editing"] + win / 6
    return res


def report(parts=NONDEV_PARTS, refeed_outputs: Path | None = None) -> list:
    res = table(parts, refeed_outputs)
    cols = ["DCR", "ReFeed", "Multi-Round CoT", "Bridge-Sum, editing", "Bridge-Sum, total", "Bridge-Sum, shared", "DCR + more calls",
            "DCR + sentence edits"]
    L = ["| Dataset | " + " | ".join(cols) + " |", "| --- " * (len(cols) + 1) + "|"]
    for p in parts:
        L.append(f"| {PART_NAMES[p]} | " + " | ".join(f"{res[p][k]:.1f}" for k in cols) + " |")
    L.append("| Mean | " + " | ".join(f"{mean(res[p][k] for p in parts):.1f}" for k in cols) + " |")
    L += ["", "LLM calls per summary. Bridge-Sum, editing: the realised Replace-Claim, Attach-Qualifier and Rebind-Relation edits; "
          "total: editing plus one extraction call per source window, charged in full to every summary; shared: the extraction calls "
          "divided among the six summaries of a document.", "",
          "DCR + more calls, calls used of allowed: " + ", ".join(f"{PART_NAMES[p]} {res[p]['DCR + more calls']:.1f} of {ALLOWED[p]}"
                                                               for p in parts if p in ALLOWED)]
    return L


def main():
    ap = argparse.ArgumentParser(description="LLM calls per summary for each refiner, counted from the outputs (no generation).")
    ap.add_argument("--partitions", nargs="+", default=list(NONDEV_PARTS))
    ap.add_argument("--refeed-outputs", type=Path, default=None,
                    help="directory of the ReFeed outputs (with re-sampling attempts) used for ReFeed's call count")
    a = ap.parse_args()
    print("\n".join(report(a.partitions, a.refeed_outputs)))


if __name__ == "__main__":
    main()
