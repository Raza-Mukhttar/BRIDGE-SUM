from bridgesum.defects import classify


def claim(cid, text, support, linked=(), retrieved=None):
    return {"claim_id": cid, "text": text, "support": support,
            "retrieved": retrieved if retrieved is not None else [{"bundle": b, "linked": True, "score": 0.9, "cos": 0.8} for b in linked]}


def bundle(bid, prop, relations=()):
    return {"claim_id": bid, "proposition": prop, "evidence": [{"start": 0, "end": 1, "sentence_ids": [0]}],
            "relations": [{"relation_type": t, "relation_value": v} for t, v in relations]}


def unit(bid, claim_id, covered=True, relations=(), importance=0.5):
    return {"bundle": bid, "covered": covered, "claim": claim_id, "near_claim": claim_id or "c1", "importance": importance,
            "relations": [{"relation_type": t, "relation_value": v, "attached_to": a} for t, v, a in relations]}


def states(al, B):
    return sorted(d["state"] for d in classify(al, B) if d["state"] not in ("ADEQUATE",))


def test_unsupported_and_uncertain():
    B = {"b1": bundle("b1", "Costs rose.")}
    al = {"claims": [claim("c1", "Costs fell sharply.", 0.1, retrieved=[{"bundle": "b1", "linked": False, "score": 0.2, "cos": 0.7}]),
                     claim("c2", "Costs were stable.", 0.4, retrieved=[])], "units": []}
    d = {x["claim"]: x for x in classify(al, B)}
    assert d["c1"]["state"] == "UNSUPPORTED" and d["c1"]["replacement"] == "Costs rose."
    assert d["c2"]["state"] == "UNCERTAIN"


def test_underspecified_and_misattached():
    B = {"b1": bundle("b1", "Spending rose in 2019.", [("TEMPORAL", "in 2019")]),
         "b2": bundle("b2", "Staff fell.", [("SCOPE", "in 4 of 12 sites")])}
    al = {"claims": [claim("c1", "Spending rose.", 0.9, ["b1"]), claim("c2", "Staff fell in 4 of 12 sites.", 0.2, ["b2"]),
                     claim("c3", "Staff fell.", 0.9, ["b2"])],
          "units": [unit("b1", "c1", relations=[("TEMPORAL", "in 2019", None)]),
                    unit("b2", "c3", relations=[("SCOPE", "in 4 of 12 sites", "c2")])]}
    got = {d["state"]: d for d in classify(al, B)}
    assert got["UNDERSPECIFIED"]["relation_type"] == "TEMPORAL" and got["UNDERSPECIFIED"]["claim"] == "c1"
    assert got["MISATTACHED"]["old_parent"] == "c2" and got["MISATTACHED"]["new_parent"] == "c3"


def test_missing_needs_importance_rank_only_in_classify():
    B = {"b1": bundle("b1", "A fact.")}
    al = {"claims": [claim("c1", "Something else.", 0.9, ["b1"])], "units": [unit("b1", None, covered=False)]}
    assert states(al, B) == ["MISSING"]


def test_ambiguous_reference():
    B = {"b1": bundle("b1", "The Department of Energy delayed the Clean Water Program.", [("REFERENCE", "the Department of Energy")])}
    al = {"claims": [claim("c1", "The Department of Energy and the Clean Water Program met.", 0.9, ["b1"]),
                     claim("c2", "It delayed the work.", 0.9, ["b1"])], "units": [unit("b1", "c2")]}
    amb = [d for d in classify(al, B) if d["state"] == "AMBIGUOUS_REFERENCE"]
    assert amb and amb[0]["reference"] == "It" and amb[0]["resolved"] == "the Department of Energy"
