from __future__ import annotations

import sys
from statistics import mean

from bridgesum.io import DATA, OUTPUTS, load_config, read_jsonl, write_jsonl
from bridgesum.planner import select_units

_P = load_config("default")["planner"]
S_TOP = _P["s_top"]
NONDEV_PARTS = ("billsum", "ectsum", "multilexsum")
WRITERS = ("qwen2.5-7b", "llama3.1-8b")
METHODS = ("selfplan", "cahm", "cams")
HOSTS = [f"{m}_{w}" for w in WRITERS for m in METHODS]


def candidates(al, bundles, sal):
    shown = {u["bundle"] for u in select_units(al, _P["n_uncovered"], _P["n_relational"])}
    sc = sal.scores(al, bundles)
    unc = [u for u in al["units"] if not u["covered"] and u["bundle"] in shown]
    unc.sort(key=lambda u: -sc.get(u["bundle"], 0.0))
    return [bundles[u["bundle"]]["proposition"].strip() for u in unc[:S_TOP]]


def append(s0, props, target):
    added, out = 0, []
    for p in props:
        n = len(p.split())
        if target <= 0 or abs(added + n - target) >= abs(added - target):
            continue
        out.append(p if p[-1:] in ".!?" else p + ".")
        added += n
    return (s0.rstrip() + " " + " ".join(out)).strip() if out else s0, added


def load_bundles(p):
    return {b["claim_id"]: b for r in read_jsonl(DATA / "evidence_bundles" / f"{p}.jsonl") for b in r["bundles"]}


def summaries(p, system):
    return {r["doc_id"]: r["summary"] for r in read_jsonl(OUTPUTS / p / f"{system}.jsonl")}


def main(parts):
    from bridgesum.salience import Salience
    sal = Salience()
    print("| Dataset | Host | Docs | Positive target | Docs appended | Target words | Added words |")
    for p in parts:
        bundles = load_bundles(p)
        for h in HOSTS:
            s0, br = summaries(p, h), summaries(p, f"bridgesum_{h}")
            rows, tg, ad, na = [], [], [], []
            for al in read_jsonl(DATA / "alignments" / f"{h}_{p}.jsonl"):
                d = al["doc_id"]
                target = len(br[d].split()) - len(s0[d].split())
                summ, added = append(s0[d], candidates(al, bundles, sal), target)
                rows.append({"doc_id": d, "system": f"host-append_{h}", "host": h, "summary": summ, "target_words": target,
                             "added_words": added, "words": len(summ.split()), "edited": summ != s0[d]})
                tg.append(target)
                ad.append(added)
                na.append(summ != s0[d])
            write_jsonl(OUTPUTS / p / f"host-append_{h}.jsonl", rows)
            pos = [i for i, t in enumerate(tg) if t > 0]
            print(f"| {p} | {h} | {len(rows)} | {len(pos)} | {sum(na)} | {mean(tg[i] for i in pos):.1f} | {mean(ad[i] for i in pos):.1f} |")


if __name__ == "__main__":
    main(sys.argv[1:] or NONDEV_PARTS)
