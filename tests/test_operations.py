from bridgesum.operations import Doc, apply_op, snap, undo

S0 = "The agency spent $5 million in 2019. It hired 30 staff.\n\nThe program ended in 2021."


def test_roundtrip_is_byte_identical():
    assert Doc(S0).text() == S0


def test_replace_and_delete():
    d = Doc(S0)
    ch = apply_op(d, {"op": "REPLACE_CLAIM", "target": "c2", "text": "The agency hired 30 staff."}, {})
    assert ch["old"] == {"c2": "It hired 30 staff."}
    assert d.text() == "The agency spent $5 million in 2019. The agency hired 30 staff.\n\nThe program ended in 2021."
    apply_op(d, {"op": "REPLACE_CLAIM", "target": "c2", "text": ""}, {})
    assert d.text() == "The agency spent $5 million in 2019.\n\nThe program ended in 2021."


def test_add_fact_inserts_after_and_undo():
    d = Doc(S0)
    before = snap(d)
    ch = apply_op(d, {"op": "ADD_FACT", "after": "c1", "bundle": "b1"}, {"b1": {"proposition": "Costs rose by 10 percent"}})
    assert ch["new"] == {"a1": "Costs rose by 10 percent."}
    assert d.text() == "The agency spent $5 million in 2019. Costs rose by 10 percent. It hired 30 staff.\n\nThe program ended in 2021."
    undo(d, before)
    assert d.text() == S0


def test_inapplicable_operation():
    assert apply_op(Doc(S0), {"op": "REPLACE_CLAIM", "target": "c9", "text": "x"}, {}) is None
