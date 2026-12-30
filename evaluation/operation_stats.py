from collections import Counter

from bridgesum.defects import RULES, classify
from bridgesum.io import DATA, OUTPUTS, ROOT, read_jsonl
from bridgesum.planner import select_units
from bridgesum.salience import Salience
from evaluation.bootstrap import NONDEV_PARTS, host, settings

OPS = ("REPLACE_CLAIM", "REBIND_RELATION", "RESOLVE_REFERENCE", "ATTACH_QUALIFIER", "ADD_FACT")
OPNAME = {"REPLACE_CLAIM": "Replace-Claim", "REBIND_RELATION": "Rebind-Relation", "RESOLVE_REFERENCE": "Resolve-Reference",
          "ATTACH_QUALIFIER": "Attach-Qualifier", "ADD_FACT": "Add-Fact"}
STATE_OP = {"UNSUPPORTED": "REPLACE_CLAIM", "MISATTACHED": "REBIND_RELATION", "AMBIGUOUS_REFERENCE": "RESOLVE_REFERENCE",
            "UNDERSPECIFIED": "ATTACH_QUALIFIER", "MISSING": "ADD_FACT"}


def detected(al, bundles, sal):
    units = select_units(al)
    inv = {u["bundle"] for u in units}
    d = [x for x in classify(al, bundles, None) if x["state"] in STATE_OP and x["state"] != "MISSING"]
    unc = [u for u in al["units"] if not u["covered"] and u["bundle"] in inv]
    sc = sal.scores(al, bundles)
    unc.sort(key=lambda u: -sc.get(u["bundle"], 0.0))
    d += [{"state": "MISSING", "unit": u["bundle"]} for u in unc[:10]]
    d = [x for x in d if x["state"] != "UNDERSPECIFIED" or x["relation_type"] in RULES["required_relations_always"]]
    d = [x for x in d if x["state"] == "UNSUPPORTED" or x["unit"] in inv or x["state"] == "AMBIGUOUS_REFERENCE"]
    return Counter(x["state"] for x in d)


def collect(parts=NONDEV_PARTS, system="bridgesum_{host}", detect=True):
    sal = Salience() if detect else None
    det, plan, acc = Counter(), Counter(), Counter()
    n = 0
    for p in parts:
        bundles = {b["claim_id"]: b for r in read_jsonl(DATA / "evidence_bundles" / f"{p}.jsonl") for b in r["bundles"]} if detect else {}
        for _, w, m in settings((p,)):
            h = host(m, w)
            als = {a["doc_id"]: a for a in read_jsonl(DATA / "alignments" / f"{h}_{p}.jsonl")} if detect else {}
            for r in read_jsonl(OUTPUTS / p / f"{system.format(host=h)}.jsonl"):
                n += 1
                if detect:
                    det.update(detected(als[r["doc_id"]], bundles, sal))
                val = {v["op_index"]: v for v in r["validation"]}
                for i, o in enumerate(r["plan"]["operations"]):
                    plan[o["op"]] += 1
                    acc[o["op"]] += bool(val.get(i, {}).get("accepted"))
    return n, det, plan, acc


def report(parts=NONDEV_PARTS):
    n, det, plan, acc = collect(parts)
    L = [f"{n} summaries. Sentences flagged as unsupported per summary: {det['UNSUPPORTED'] / n:.2f}; Replace-Claim edits planned for them: "
         f"{plan['REPLACE_CLAIM'] / n:.2f}.", "",
         "| Problem | Edit | Detected per summary | Planned per summary | Accepted per summary | Accepted % of planned |", "| --- " * 6 + "|"]
    for s, t in STATE_OP.items():
        L.append(f"| {s.title().replace('_', '-')} | {OPNAME[t]} | {det[s] / n:.2f} | {plan[t] / n:.2f} | {acc[t] / n:.2f} | "
                 f"{100 * acc[t] / max(1, plan[t]):.1f} |")
    L.append(f"| All | | {sum(det.values()) / n:.2f} | {sum(plan.values()) / n:.2f} | {sum(acc.values()) / n:.2f} | "
             f"{100 * sum(acc.values()) / sum(plan.values()):.1f} |")
    return L


def main():
    L = ["# Bridge-Sum edits on the 18 held-out settings", ""] + report()
    out = ROOT / "results" / "tables" / "operation_stats.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
