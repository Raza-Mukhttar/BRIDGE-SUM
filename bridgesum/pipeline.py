import copy
import hashlib
import shutil
import sys
import time
from pathlib import Path

from .alignment import evidence_context
from .bundles import filter_bundles
from .io import DATA, OUTPUTS, base_partition, get_logger, load_config, merge_shards, read_jsonl, shard, write_jsonl
from .operations import attach_qualifier, replace_claim
from .planner import plan


def config(variant: str) -> dict:
    cfg = load_config("default")
    if variant != "default":
        for k, v in load_config(f"variants/{variant}").items():
            cfg[k] = cfg[k] | v if isinstance(v, dict) and isinstance(cfg.get(k), dict) else v
    return cfg


def realize(items, docs, bundles, cache: Path, make_llm, max_new_tokens: int):
    store = {r["key"]: r["out"] for r in read_jsonl(cache)} if cache.exists() else {}
    jobs = []
    for it in items:
        claims = {c["claim_id"]: c["text"] for c in it["al"]["claims"]}
        for o in it["plan"]["operations"]:
            kind = o.get("_realize")
            if kind in ("attach", "rebind"):
                parent = o["parent"] if kind == "attach" else o["new_parent"]
                ev = bundles[o["bundle"]]["evidence"][0]["text"]
                jobs.append((o, "text" if kind == "attach" else "text_new", attach_qualifier.prompt(claims[parent], o["relation"], o["value"], ev)))
            elif kind == "replace":
                ev = " ".join(evidence_context(docs[it["doc_id"]], bundles[b]) for b in o.get("_evidence", []))
                jobs.append((o, "text", replace_claim.prompt(claims[o["target"]], ev)))
    keys = [hashlib.sha1(p.encode()).hexdigest() for _, _, p in jobs]
    miss = sorted({k: p for k, (_, _, p) in zip(keys, jobs) if k not in store}.items())
    if miss:
        llm = make_llm()
        outs = llm.chat_many([(replace_claim.SYSTEM, p) for _, p in miss], max_new_tokens)
        for (k, _), o in zip(miss, outs):
            store[k] = " ".join(o.strip().strip('"').split())
        write_jsonl(cache, [{"key": k, "out": v} for k, v in store.items()])
    for (o, field, _), k in zip(jobs, keys):
        out = store[k]
        o[field] = "" if (o.get("_realize") == "replace" and out.upper().startswith("DELETE")) else out
    for it in items:
        it["plan"]["operations"] = [{k: v for k, v in o.items() if not k.startswith("_")} for o in it["plan"]["operations"]
                                    if all(o.get(f) is not None for f in ("text", "text_new") if f in o)]
    return items


def _cache_path(cfg: dict, partition: str, host: str, suf: str) -> Path:
    main = OUTPUTS / base_partition(partition) / "_realize_cache" / f"{host}{suf}.jsonl"
    if cfg["name"] == "bridgesum" and base_partition(partition) == partition:
        return main
    own = OUTPUTS / partition / "_realize_cache" / cfg["name"] / f"{host}{suf}.jsonl"
    if main.exists() and not own.exists():
        own.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(main, own)
    return own


def run(variant: str, hosts: str, partition: str):
    from .minicheck import MiniCheck
    from .salience import Salience
    from .verifier import run_batch
    cfg = config(variant)
    base = base_partition(partition)
    docs = {d["doc_id"]: d for d in read_jsonl(DATA / "processed" / f"{base}.jsonl")}
    bundles = {b["claim_id"]: b for r in read_jsonl(DATA / "evidence_bundles" / f"{partition}.jsonl") for b in r["bundles"]}
    sal = Salience() if cfg["planner"]["salience"] == "fitted" else None
    mc = MiniCheck(gpu=0, bf16=True)
    llm = None
    rz = cfg["realizer"]

    def make_llm():
        nonlocal llm
        if llm is None:
            from .llm import VLLMModel
            llm = VLLMModel(rz["model"], gpu=0, max_model_len=rz["max_model_len"], quantization=None, dtype="bfloat16",
                            revision=rz["revision"], gpu_memory_utilization=rz["gpu_memory_utilization"])
        return llm

    for host in hosts.split(","):
        log = get_logger(f"pipeline_{cfg['name']}_{host}_{partition}")
        system = f"{cfg['name']}_{host}"
        host_rows = {r["doc_id"]: r for r in read_jsonl(OUTPUTS / base / f"{host}.jsonl")}
        als, suf = shard(read_jsonl(DATA / "alignments" / f"{host}_{partition}.jsonl"))
        out_path = OUTPUTS / partition / f"{system}{suf}.jsonl"
        if out_path.exists():
            continue
        t0 = time.time()
        plans = [plan(al, bundles, cfg["planner"], sal) for al in als]
        t_plan = time.time() - t0
        items = [{"doc_id": al["doc_id"], "summary": host_rows[al["doc_id"]]["summary"], "plan": pl, "source": docs[al["doc_id"]],
                  "bundles": bundles, "support": {c["claim_id"]: c["support"] for c in al["claims"]}, "al": al}
                 for al, pl in zip(als, plans)]
        calls = 0
        if any(o.get("_realize") for pl in plans for o in pl["operations"]):
            realize(items, docs, bundles, _cache_path(cfg, partition, host, suf), make_llm, rz["max_new_tokens"])
            calls = 1
        veto_log = []
        run_batch(items, mc, cfg["verifier"], cfg["full_document_veto"], veto_log)
        for it in items:
            it.pop("al", None)
        dt = (time.time() - t0) / max(1, len(items))
        rows = [{"doc_id": it["doc_id"], "condition": host, "system": system, "planner": cfg["name"],
                 "s0": it["summary"], "plan": it["plan"], "changes": it["changes"], "validation": it["validation"],
                 "final": it["final"], "summary": it["final"], "claims_final": it["claims_final"],
                 "changed": it["final"] != it["summary"].strip(), "words_s0": len(it["summary"].split()),
                 "words": len(it["final"].split()), "latency_s": round(dt, 3), "llm_calls": calls,
                 "planning_s": round(t_plan / max(1, len(items)), 3)} for it in items]
        write_jsonl(out_path, rows)
        if veto_log:
            write_jsonl(OUTPUTS / partition / f"fulldoc_log_{system}{suf}.jsonl", veto_log)
        acc = sum(1 for r in rows for v in r["validation"] if v.get("accepted"))
        prop = sum(len(r["plan"]["operations"]) for r in rows)
        log.info("%s %s %s%s: %d docs, %d ops proposed, %d accepted, %d summaries changed, %.2fs/doc", cfg["name"], host,
                 partition, suf, len(rows), prop, acc, sum(r["changed"] for r in rows), dt)
    if llm is not None:
        log.info("realizer calls %d, GPU-seconds %.0f", llm.calls, llm.gpu_seconds)
        llm.close()


def derive(variant: str, partition: str):
    cfg = config(variant)
    new = f"{partition}_{cfg['partition_suffix']}"
    ex = cfg["extraction"]
    src = read_jsonl(DATA / "evidence_bundles" / f"{partition}.jsonl")
    rows = [filter_bundles(r, ex["screening_threshold"], ex["max_windows"]) | {"partition": new} for r in src]
    write_jsonl(DATA / "evidence_bundles" / f"{new}.jsonl", rows)
    kept, total = sum(len(r["bundles"]) for r in rows), sum(len(r["bundles"]) for r in src)
    print(f"{new}: {kept} of {total} bundles kept ({100 * kept / max(1, total):.1f}%)")
    if ex["max_windows"]:
        n = sum(int(r["n_windows"]) for r in src)
        w = sum(min(int(r["n_windows"]), ex["max_windows"]) for r in src)
        print(f"{new}: {w} of {n} windows kept ({100 * w / max(1, n):.1f}%)")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "run":
        run(*sys.argv[2:5])
    elif cmd == "derive":
        derive(*sys.argv[2:4])
    else:
        v, hosts, part = sys.argv[2:5]
        name = config(v)["name"]
        for h in hosts.split(","):
            print("merged", h, len(merge_shards(OUTPUTS / part / f"{name}_{h}")))
