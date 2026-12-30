from __future__ import annotations

import argparse
from pathlib import Path

from bridgesum.io import DATA, OUTPUTS, merge_shards, read_jsonl, shard, write_jsonl


def load_docs(partition: str) -> dict:
    return {r["doc_id"]: r for r in read_jsonl(DATA / "splits" / f"{partition}.jsonl")}


def system_path(partition: str, system: str) -> Path:
    return OUTPUTS / partition / f"{system}.jsonl"


def score_path(partition: str, prefix: str, system: str, suffix: str = "") -> Path:
    return OUTPUTS / partition / f"{prefix}_{system}{suffix}.jsonl"


def split_reused(partition: str, system: str, rows: list, prefix: str, reuse: list) -> tuple:
    if not reuse:
        return rows, {}
    refs = []
    for name in reuse:
        summ = {r["doc_id"]: r["summary"] for r in read_jsonl(system_path(partition, name))}
        sc = {r["doc_id"]: r for r in read_jsonl(score_path(partition, prefix, name))}
        refs.append((summ, sc))
    todo, copied = [], {}
    for r in rows:
        hit = next((sc for summ, sc in refs if summ.get(r["doc_id"]) == r["summary"] and r["doc_id"] in sc), None)
        if hit is None:
            todo.append(r)
        else:
            x = dict(hit[r["doc_id"]])
            if "system" in x:
                x["system"] = system
            copied[r["doc_id"]] = x
    return todo, copied


def run_metric(prefix: str, partition: str, system: str, score_fn, reuse=None, shard_rows: bool = True) -> list:
    rows = read_jsonl(system_path(partition, system))
    rows, suf = shard(rows) if shard_rows else (rows, "")
    todo, copied = split_reused(partition, system, rows, prefix, reuse or [])
    new = {o["doc_id"]: o for o in score_fn(todo)} if todo else {}
    out = [copied[r["doc_id"]] if r["doc_id"] in copied else new[r["doc_id"]] for r in rows]
    write_jsonl(score_path(partition, prefix, system, suf), out)
    return out


def merge(prefix: str, partition: str, system: str) -> list:
    return merge_shards(OUTPUTS / partition / f"{prefix}_{system}")


def cli(description: str) -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=description)
    ap.add_argument("partition", help="partition name, e.g. billsum")
    ap.add_argument("system", help="system file stem under OUTPUTS/<partition>/")
    ap.add_argument("--reuse", nargs="*", default=[], help="already-scored systems whose identical rows are copied (delta scoring)")
    ap.add_argument("--merge", action="store_true", help="merge the shard files of this system instead of scoring")
    return ap
