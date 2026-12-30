from __future__ import annotations

import argparse
from collections import Counter

from bridgesum.io import DATA, OUTPUTS, read_jsonl
from evaluation.alignscore import load_cache

TAU_UNC, TAU = 0.3, 0.5
PARTS = ("govreport", "pubmed", "billsum", "ectsum", "multilexsum")
NONDEV_PARTS = ("billsum", "ectsum", "multilexsum")
PART_NAMES = {"govreport": "GovReport", "pubmed": "PubMed", "billsum": "BillSum", "ectsum": "ECTSum", "multilexsum": "Multi-LexSum"}
HOSTS = [f"{m}_{w}" for m in ("selfplan", "cahm", "cams") for w in ("qwen2.5-7b", "llama3.1-8b")]


def state(claim: dict) -> str:
    if any(x["linked"] for x in claim["retrieved"]):
        return "sup"
    if claim["support"] < TAU_UNC:
        return "uns"
    if claim["support"] < TAU:
        return "unc"
    return "sup"


def count(partition: str, host: str, prefix: str = "bridgesum_") -> Counter:
    c = Counter()
    cache = load_cache(partition, host, added=False)
    out = {r["doc_id"]: r for r in read_jsonl(OUTPUTS / partition / f"{prefix}{host}.jsonl")}
    for r in out.values():
        acc = {v["op_index"] for v in r.get("validation", []) if v.get("accepted")}
        for ch in r.get("changes", []):
            if ch["op"] == "REPLACE_CLAIM" and ch["op_index"] in acc:
                c["rc"] += 1
                c["rc_del"] += not "".join(str(v) for v in ch["new"].values()).strip()
    for a in read_jsonl(DATA / "alignments" / f"{host}_{partition}.jsonl"):
        d = a["doc_id"]
        cs = cache.get(d, {})
        r = out.get(d) or {}
        acc = {v["op_index"] for v in r.get("validation", []) if v.get("accepted")}
        dele, repl = set(), set()
        for ch in r.get("changes", []):
            if ch["op"] == "REPLACE_CLAIM" and ch["op_index"] in acc:
                for cid, new in ch["new"].items():
                    (dele if not str(new).strip() else repl).add(cid)
        for cl in a["claims"]:
            k = state(cl)
            c["n"] += 1
            c[k + "_all"] += 1
            s = cs.get(cl["text"].strip())
            if s is None:
                continue
            ok = s >= TAU
            c["m"] += 1
            c[k] += 1
            c[k + "_ok"] += ok
            if cl["claim_id"] in dele:
                c["del"] += 1
                c["del_ok"] += ok
            if cl["claim_id"] in repl:
                c["rep"] += 1
                c["rep_ok"] += ok
    return c


def cells(c: Counter) -> list:
    return [100 * c[k + "_ok"] / max(1, c[k]) for k in ("sup", "unc", "uns")] + [100 * c["rc_del"] / max(1, c["rc"])]


def per_dataset(parts=NONDEV_PARTS, prefix: str = "bridgesum_") -> dict:
    per = {PART_NAMES[p]: sum((count(p, h, prefix) for h in HOSTS), Counter()) for p in parts}
    per[f"All {6 * len(parts)} settings"] = sum(per.values(), Counter())
    return per


def report(parts=NONDEV_PARTS, prefix: str = "bridgesum_") -> list:
    L = ["| Dataset | Match: judged supported % | Unclear: judged supported % | Flagged: judged supported % | Accepted edits to flagged sentences that delete % |",
         "| --- " * 5 + "|"]
    return L + [f"| {name} | " + " | ".join(f"{x:.1f}" for x in cells(c)) + " |" for name, c in per_dataset(parts, prefix).items()]


def main():
    ap = argparse.ArgumentParser(description="Detector agreement and deletions: host sentences Bridge-Sum's detector flags against the full-document AlignScore judgment.")
    ap.add_argument("--partitions", nargs="+", default=list(NONDEV_PARTS))
    ap.add_argument("--system-prefix", default="bridgesum_")
    a = ap.parse_args()
    print("\n".join(report(a.partitions, a.system_prefix)))


if __name__ == "__main__":
    main()
