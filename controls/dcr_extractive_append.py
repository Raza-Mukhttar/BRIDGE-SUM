from __future__ import annotations

import sys

from bridgesum.io import DATA, OUTPUTS, read_jsonl, write_jsonl

from .deletion_only import HOSTS, NONDEV_PARTS
from .extractive_append import append, candidates, load_bundles, summaries

CONTROLS = {"dcr-append": ("dcr", "bridgesum"),
            "dcr-append-two_operations": ("dcr", "bridgesum-two_operations"),
            "dcr-bundles-append": ("dcr-bundles", "bridgesum"),
            "dcr-budget-append": ("dcr-budget", "bridgesum"),
            "bridgesum-no_add_fact-append": ("bridgesum-no_add_fact", "bridgesum")}


def build(controls=tuple(CONTROLS), parts=NONDEV_PARTS):
    from bridgesum.salience import Salience
    sal = Salience()
    for p in parts:
        bundles = load_bundles(p)
        for h in HOSTS:
            al = {a["doc_id"]: a for a in read_jsonl(DATA / "alignments" / f"{h}_{p}.jsonl")}
            for name in controls:
                base, tgt = CONTROLS[name]
                v, ref = summaries(p, f"{base}_{h}"), summaries(p, f"{tgt}_{h}")
                order = list(summaries(p, h)) if name == "dcr-append" else list(v)
                rows, n = [], 0
                for d in order:
                    s = v[d]
                    target = len(ref[d].split()) - len(s.split())
                    props = candidates(al[d], bundles, sal) if d in al else []
                    t, _ = append(s, props, target)
                    n += t != s
                    rows.append({"doc_id": d, "system": f"{name}_{h}", "host": h, "summary": t, "words": len(t.split()), "target": target})
                write_jsonl(OUTPUTS / p / f"{name}_{h}.jsonl", rows)
                print(f"{p} {h} {name}: extended {n}/{len(rows)}")


if __name__ == "__main__":
    a = sys.argv[1:]
    ctl = tuple(a.pop(0).split(",")) if a and all(x in CONTROLS for x in a[0].split(",")) else tuple(CONTROLS)
    build(ctl, tuple(a) or NONDEV_PARTS)
