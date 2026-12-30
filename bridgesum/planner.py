import hashlib
import random

from .defects import RULES, classify
from .operations.rebind_relation import realize_detach
from .operations.resolve_reference import realize_resolve


def select_units(al: dict, n_uncovered: int = 14, n_relational: int = 10) -> list:
    units = sorted(al["units"], key=lambda u: -u["importance"])
    unc = [u for u in units if not u["covered"]][:n_uncovered]
    rel = [u for u in units if u["covered"] and any(r["attached_to"] != u["claim"] for r in u["relations"])][:n_relational]
    chosen = {u["bundle"] for u in unc + rel}
    return [u for u in units if u["bundle"] in chosen]


def _shuffle(defects: list, al: dict):
    key = "9b|seed0|" + al["doc_id"] + "|" + "|".join(c["text"] for c in al["claims"])
    random.Random(int(hashlib.sha1(key.encode()).hexdigest(), 16)).shuffle(defects)


def plan(al: dict, bundles: dict, cfg: dict, salience) -> dict:
    priority = {s: i for i, s in enumerate(cfg["priority"])}
    claims = {c["claim_id"]: c for c in al["claims"]}
    units = select_units(al, cfg["n_uncovered"], cfg["n_relational"])
    inv = {u["bundle"]: f"u{i + 1}" for i, u in enumerate(units)}
    defects = [d for d in classify(al, bundles, None) if d["state"] in priority and d["state"] != "MISSING"]
    unc = [u for u in al["units"] if not u["covered"] and u["bundle"] in inv]
    if cfg["salience"] == "fitted":
        sc = salience.scores(al, bundles)
        unc.sort(key=lambda u: -sc.get(u["bundle"], 0.0))
    else:
        unc.sort(key=lambda u: -u["importance"])
    for u in unc[:cfg["s_top"]]:
        defects.append({"state": "MISSING", "unit": u["bundle"], "near_claim": u["near_claim"],
                        "importance": sc[u["bundle"]] if cfg["salience"] == "fitted" else u["importance"]})
    allowed = RULES["required_relations_always"] if cfg["attach"] is None else tuple(cfg["attach"])
    defects = [d for d in defects if d["state"] != "UNDERSPECIFIED" or d["relation_type"] in allowed]
    defects = [d for d in defects if d["state"] == "UNSUPPORTED" or d["unit"] in inv or d["state"] == "AMBIGUOUS_REFERENCE"]
    defects.sort(key=lambda d: (priority[d["state"]], -(d.get("importance") or 0)))
    if cfg.get("defect_order", "priority") == "random":
        _shuffle(defects, al)
    ops, used = [], set()
    for d in defects:
        if len(ops) >= cfg["max_ops"]:
            break
        s = d["state"]
        if s in (cfg.get("skip") or ()):
            continue
        if s == "MISSING":
            ops.append({"op": "ADD_FACT", "unit": inv[d["unit"]], "after": d["near_claim"], "bundle": d["unit"]})
        elif s == "UNDERSPECIFIED" and d["claim"] not in used:
            ops.append({"op": "ATTACH_QUALIFIER", "unit": inv[d["unit"]], "parent": d["claim"], "relation": d["relation_type"],
                        "value": d["qualifier_value"], "text": None, "bundle": d["unit"], "_realize": "attach"})
            used.add(d["claim"])
        elif s == "MISATTACHED" and not ({d["old_parent"], d["new_parent"]} & used):
            t_old = realize_detach(claims[d["old_parent"]]["text"], d["qualifier_value"])
            if t_old is None:
                continue
            ops.append({"op": "REBIND_RELATION", "unit": inv[d["unit"]], "relation": d["relation_type"], "value": d["qualifier_value"],
                        "old_parent": d["old_parent"], "new_parent": d["new_parent"], "text_old": t_old, "text_new": None,
                        "bundle": d["unit"], "_realize": "rebind"})
            used |= {d["old_parent"], d["new_parent"]}
        elif s == "AMBIGUOUS_REFERENCE" and d["claim"] not in used:
            if d["reference"].lower() in ("the report", "this report"):
                continue
            ops.append({"op": "RESOLVE_REFERENCE", "unit": inv.get(d["unit"]), "parent": d["claim"], "reference": d["reference"],
                        "resolved": d["resolved"], "text": realize_resolve(claims[d["claim"]]["text"], d["reference"], d["resolved"]),
                        "bundle": d["unit"]})
            used.add(d["claim"])
        elif s == "UNSUPPORTED" and d["claim"] not in used:
            ev = sorted(claims[d["claim"]]["retrieved"], key=lambda x: -x["cos"])[:2]
            ops.append({"op": "REPLACE_CLAIM", "target": d["claim"], "unit": inv.get(ev[0]["bundle"]) if ev else None,
                        "text": None, "bundle": ev[0]["bundle"] if ev else None, "_realize": "replace",
                        "_evidence": [x["bundle"] for x in ev]})
            used.add(d["claim"])
    seen = {o["bundle"] for o in ops if o["op"] == "REPLACE_CLAIM"}
    ops = [o for o in ops if not (o["op"] == "ADD_FACT" and o["bundle"] in seen)]
    return {"operations": ops, "no_edit": None if ops else "adequate", "invalid": 0, "parse": "rule"}
