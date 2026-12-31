from __future__ import annotations

import sys

from bridgesum.io import OUTPUTS, read_jsonl, write_jsonl

from .deletion_only import HOSTS, NONDEV_PARTS

BASE = "bridgesum-no_add_fact"
COMPOSITES = {"dcr-bundles-append": "dcr-bundles", "dcr-budget-append": "dcr-budget"}


def suffix(before: str, after: str) -> str:
    if after == before:
        return ""
    b = before.rstrip()
    if not b:
        return after
    if not after.startswith(b + " "):
        raise ValueError("the composite output does not extend its pre-append output")
    return after[len(b) + 1:]


def rows_of(p, system):
    return {r["doc_id"]: r["summary"] for r in read_jsonl(OUTPUTS / p / f"{system}.jsonl")}


def build(parts=NONDEV_PARTS):
    for p in parts:
        for h in HOSTS:
            base = rows_of(p, f"{BASE}_{h}")
            for comp, pre in COMPOSITES.items():
                before, after = rows_of(p, f"{pre}_{h}"), rows_of(p, f"{comp}_{h}")
                rows, n = [], 0
                for d, s in base.items():
                    suf = suffix(before[d], after[d])
                    out = (s.rstrip() + " " + suf).strip() if suf else s
                    n += out != s
                    rows.append({"doc_id": d, "system": f"{BASE}-{comp}_{h}", "host": h, "summary": out,
                                 "words": len(out.split()), "appended_words": len(suf.split())})
                write_jsonl(OUTPUTS / p / f"{BASE}-{comp}_{h}.jsonl", rows)
                print(f"{p} {h} {BASE}-{comp}: extended {n}/{len(rows)}")


if __name__ == "__main__":
    build(tuple(sys.argv[1:]) or NONDEV_PARTS)
