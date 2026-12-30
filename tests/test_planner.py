import json

from bridgesum.pipeline import config
from bridgesum.planner import plan

from conftest import needs_release

CFG = config("default")["planner"] | {"salience": "importance"}


def _al():
    claims = [{"claim_id": f"c{i}", "text": f"Claim {i} text here.", "support": 0.1 if i <= 2 else 0.9,
               "retrieved": [] if i <= 2 else [{"bundle": f"b{i}", "linked": True, "score": 0.9, "cos": 0.8}]} for i in range(1, 6)]
    units = [{"bundle": f"m{j}", "covered": False, "claim": None, "near_claim": "c3", "importance": 1 - j / 10, "relations": []}
             for j in range(6)]
    return {"doc_id": "d", "claims": claims, "units": units}


def _bundles():
    return {f"m{j}": {"claim_id": f"m{j}", "proposition": f"Fact {j}.", "evidence": [], "relations": []} for j in range(6)}


def test_priority_and_cap():
    ops = plan(_al(), _bundles(), CFG, None)["operations"]
    assert len(ops) == 4
    assert [o["op"] for o in ops] == ["REPLACE_CLAIM", "REPLACE_CLAIM", "ADD_FACT", "ADD_FACT"]
    assert [o["bundle"] for o in ops[2:]] == ["m0", "m1"]


def test_skip_and_cap_variants():
    ops = plan(_al(), _bundles(), CFG | {"skip": ["UNSUPPORTED"], "max_ops": 2}, None)["operations"]
    assert [o["op"] for o in ops] == ["ADD_FACT", "ADD_FACT"]


def test_one_edit_per_sentence():
    al = _al()
    al["claims"][0]["retrieved"] = []
    ops = plan(al, _bundles(), CFG, None)["operations"]
    targets = [o.get("target") or o.get("parent") for o in ops if o["op"] != "ADD_FACT"]
    assert len(targets) == len(set(targets))


@needs_release
def test_replay_released_plans():
    from pathlib import Path
    from bridgesum.io import DATA, OUTPUTS, read_jsonl
    from bridgesum.pipeline import realize
    from bridgesum.salience import Salience
    p, h = "billsum", "cams_qwen2.5-7b"
    cfg, sal = config("default"), Salience()
    docs = {d["doc_id"]: d for d in read_jsonl(DATA / "processed" / f"{p}.jsonl")}
    B = {b["claim_id"]: b for r in read_jsonl(DATA / "evidence_bundles" / f"{p}.jsonl") for b in r["bundles"]}
    stored = {r["doc_id"]: r["plan"] for r in read_jsonl(OUTPUTS / p / f"bridgesum_{h}.jsonl")}
    als = read_jsonl(DATA / "alignments" / f"{h}_{p}.jsonl")
    same = n = 0
    for k in range(5):
        sub = [a for i, a in enumerate(als) if i % 5 == k]
        items = [{"doc_id": a["doc_id"], "plan": plan(a, B, cfg["planner"], sal), "al": a} for a in sub]
        cache = Path(OUTPUTS / p / "_realize_cache" / f"{h}.shard{k}of5.jsonl")
        realize(items, docs, B, cache, lambda: (_ for _ in ()).throw(RuntimeError("realisation not cached")), 200)
        for it in items:
            n += 1
            same += json.dumps(it["plan"], sort_keys=True) == json.dumps(stored[it["doc_id"]], sort_keys=True)
    assert n == 300 and same >= 298
