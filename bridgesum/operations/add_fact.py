def apply(doc, op: dict, bundles: dict):
    i = doc.index(op["after"])
    prop = (op.get("text") or (bundles[op["bundle"]]["proposition"] if op.get("bundle") in bundles else "")).strip() or None
    if i is None or not prop:
        return None
    if prop[-1] not in ".!?":
        prop += "."
    doc.n_added += 1
    new_id = f"a{doc.n_added}"
    doc.items.insert(i + 1, [new_id, prop])
    doc.seps.insert(i + 1, doc.seps[i])
    doc.seps[i] = " "
    return {"op": "ADD_FACT", "new": {new_id: prop}, "old": {}, "touched": [new_id]}
