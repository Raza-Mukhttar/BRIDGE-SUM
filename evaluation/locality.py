from __future__ import annotations

import argparse
import re
from statistics import mean

from bridgesum.io import OUTPUTS, read_jsonl
from bridgesum.text import split_sentences
from evaluation.bootstrap import PARTS, host, settings

LAYERS = [("DCR", "dcr_{host}"), ("ReFeed", "refeed_{host}"), ("Multi-Round CoT", "cot_{host}"), ("Bridge-Sum", "bridgesum_{host}")]


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def locality(s0: str, s: str) -> dict:
    a = [norm(x) for x in split_sentences(s0)] or [norm(s0)]
    b = {norm(x) for x in split_sentences(s)}
    return {"kept": mean(x in b for x in a), "edited": norm(s0) != norm(s)}


def rows(template: str, parts=PARTS) -> list:
    out = []
    for p, w, m in settings(parts):
        h = host(m, w)
        s0 = {r["doc_id"]: r["summary"] for r in read_jsonl(OUTPUTS / p / f"{h}.jsonl")}
        out += [locality(s0[r["doc_id"]], r["summary"]) for r in read_jsonl(OUTPUTS / p / f"{template.format(host=h)}.jsonl")]
    return out


def shares(template: str, parts=PARTS) -> tuple:
    rs = rows(template, parts)
    return 100 * mean(r["kept"] for r in rs), 100 * mean(r["edited"] for r in rs)


def main():
    ap = argparse.ArgumentParser(description="Host sentences kept verbatim and summaries edited, per refinement layer.")
    ap.add_argument("--partitions", nargs="+", default=list(PARTS))
    a = ap.parse_args()
    print("| Layer | Host sentences kept verbatim % | Summaries edited % |")
    print("| --- | --- | --- |")
    for name, t in LAYERS:
        k, e = shares(t, a.partitions)
        print(f"| {name} | {k:.1f} | {e:.1f} |")


if __name__ == "__main__":
    main()
