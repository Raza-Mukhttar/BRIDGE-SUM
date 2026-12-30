from bridgesum.verifier import _decide

from conftest import needs_release

LEX = {"length_op": True, "length_total": True}


def test_support_threshold():
    pairs = [("support", "p", "h"), ("support", "p2", "h")]
    assert _decide(pairs, [0.3, 0.6], LEX)["accepted"]
    assert _decide(pairs, [0.3, 0.4], LEX)["reason"] == "support"


def test_redundancy_and_length():
    pairs = [("support", "p", "h"), ("redundancy", "rest", "h")]
    assert _decide(pairs, [0.9, 0.5], LEX)["reason"] == "redundancy"
    assert _decide(pairs, [0.9, 0.2], LEX | {"length_op": False})["reason"] == "length"


def test_binding_and_preservation():
    pairs = [("support", "p", "h"), ("binding", "parent", "prop"), ("preservation", "new", "old")]
    assert _decide(pairs, [0.9, 0.9, 0.4], LEX | {"bind_value_in_parent": True})["reason"] == "preservation"
    assert _decide(pairs, [0.9, 0.9, 0.9], LEX | {"bind_value_in_parent": False})["reason"] == "binding"


@needs_release
def test_replay_released_decisions():
    from bridgesum.io import OUTPUTS, read_jsonl
    from bridgesum.verifier import T
    n = 0
    for r in read_jsonl(OUTPUTS / "billsum" / "bridgesum_cams_qwen2.5-7b.jsonl"):
        for v in r["validation"]:
            if v.get("reason") == "inapplicable":
                continue
            fails = []
            if v["support"] is not None and v["support"] < T["tau_support"]:
                fails.append("support")
            if any(k.startswith("bind_") and x is False for k, x in v.items()) or (v["binding_score"] is not None and v["binding_score"] < T["tau_bind"]):
                fails.append("binding")
            if v["preservation_score"] is not None and v["preservation_score"] < T["tau_preserve"]:
                fails.append("preservation")
            if v["redundancy_score"] is not None and v["redundancy_score"] >= T["tau_redundant"]:
                fails.append("redundancy")
            if not (v["length_op"] and v["length_total"]):
                fails.append("length")
            assert v["accepted"] == (not fails) and v["reason"] == (",".join(fails) or "ok")
            n += 1
    assert n > 0
