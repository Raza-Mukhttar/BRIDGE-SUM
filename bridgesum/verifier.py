from .alignment import best_window, evidence_context, expressed
from .io import load_config
from .operations import Doc, apply_op, snap, undo

_C = load_config("default")
T = {k: v for k, v in _C["verifier"].items() if k.startswith(("tau_", "max_added"))}


def _words(t):
    return len(t.split())


def _checks(item, op, change):
    doc, src, bundles = item["doc"], item["source"], item["bundles"]
    b = bundles.get(op.get("bundle")) if op.get("bundle") else None
    pairs, lex = [], {}
    for cid, new in change["new"].items():
        if not new:
            continue
        prem = [best_window(src, new)] + ([evidence_context(src, b)] if b else [])
        pairs += [("support", p, new) for p in prem]
    t = op["op"]
    if t in ("ATTACH_QUALIFIER", "REBIND_RELATION"):
        parent = op["parent"] if t == "ATTACH_QUALIFIER" else op["new_parent"]
        ptxt = change["new"][parent]
        lex["bind_value_in_parent"] = expressed(op["value"], op["relation"], ptxt)
        if t == "REBIND_RELATION":
            lex["bind_value_left_old"] = not expressed(op["value"], op["relation"], change["new"][op["old_parent"]])
        if b:
            pairs.append(("binding", ptxt, b["proposition"]))
        old = change["old"][parent]
        if item["support"].get(parent, 1.0) >= T["tau_preserve"]:
            pairs.append(("preservation", ptxt, old))
    if t == "RESOLVE_REFERENCE":
        new = change["new"][op["parent"]]
        lex["bind_resolved_present"] = op["resolved"].lower() in new.lower()
        ref = (op.get("reference") or "").lower()
        lex["bind_reference_gone"] = not (ref and new.lower().startswith(ref + " "))
        if item["support"].get(op["parent"], 1.0) >= T["tau_preserve"]:
            pairs.append(("preservation", new, change["old"][op["parent"]]))
    if t == "ADD_FACT":
        nid, new = next(iter(change["new"].items()))
        rest = " ".join(x for c, x in doc.items if c != nid and x)
        pairs.append(("redundancy", rest, new))
    added = sum(_words(v) for v in change["new"].values()) - sum(_words(v) for v in change["old"].values())
    lex["length_op"] = added <= T["max_added_words_op"]
    lex["length_total"] = (item["added"] + max(0, added)) <= T["max_added_ratio"] * item["s0_words"]
    return pairs, lex, added


def _decide(pairs, scores, lex):
    by = {}
    for (name, _, _), s in zip(pairs, scores):
        by.setdefault(name, []).append(s)
    sup = max(by["support"]) if "support" in by else None
    res = {"support": round(sup, 4) if sup is not None else None,
           "binding_score": round(max(by["binding"]), 4) if "binding" in by else None,
           "preservation_score": round(min(by["preservation"]), 4) if "preservation" in by else None,
           "redundancy_score": round(max(by["redundancy"]), 4) if "redundancy" in by else None} | lex
    fails = []
    if sup is not None and sup < T["tau_support"]:
        fails.append("support")
    if any(k.startswith("bind_") and v is False for k, v in lex.items()) or (res["binding_score"] is not None and res["binding_score"] < T["tau_bind"]):
        fails.append("binding")
    if res["preservation_score"] is not None and res["preservation_score"] < T["tau_preserve"]:
        fails.append("preservation")
    if res["redundancy_score"] is not None and res["redundancy_score"] >= T["tau_redundant"]:
        fails.append("redundancy")
    if not (lex["length_op"] and lex["length_total"]):
        fails.append("length")
    return res | {"accepted": not fails, "reason": ",".join(fails) or "ok"}


def run_batch(items, mc, cfg: dict | None = None):
    cfg = cfg or _C["verifier"]
    max_rounds = cfg["max_rounds"]
    for it in items:
        it["doc"] = Doc(it["summary"])
        it["s0_words"], it["added"] = _words(it["summary"]), 0
        it["changes"], it["validation"] = [], []
    for r in range(max_rounds):
        pending = []
        for it in items:
            ops = it["plan"]["operations"]
            if r >= len(ops):
                continue
            op = ops[r]
            sn = snap(it["doc"])
            try:
                ch = apply_op(it["doc"], op, it["bundles"])
            except (KeyError, TypeError, ValueError):
                ch = None
            if ch is None:
                it["validation"].append({"op_index": r, "accepted": False, "reason": "inapplicable"})
                continue
            pairs, lex, added = _checks(it, op, ch)
            pending.append((it, r, sn, ch, pairs, lex, added))
        if not pending:
            break
        flat = [(p, h) for x in pending for (_, p, h) in x[4]]
        scores = iter(mc.pair_scores(flat) if flat else [])
        for it, r, sn, ch, pairs, lex, added in pending:
            sc = [next(scores) for _ in pairs]
            res = {"op_index": r} | _decide(pairs, sc, lex)
            if not cfg["enabled"]:
                res |= {"accepted": True, "reason": "no_verifier"}
            if res["accepted"]:
                it["added"] += max(0, added)
                it["changes"].append({"op_index": r} | ch)
                for cid in ch["new"]:
                    it["support"][cid] = res["support"] if res["support"] is not None else 1.0
            else:
                undo(it["doc"], sn)
            it["validation"].append(res)
    for it in items:
        it["final"] = it["doc"].text()
        it["claims_final"] = [[c, t] for c, t in it["doc"].items]
        del it["doc"]
    return items
