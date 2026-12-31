from __future__ import annotations

import sys

from bridgesum.io import OUTPUTS, read_jsonl, write_jsonl
from bridgesum.operations import Doc

NONDEV_PARTS = ("billsum", "ectsum", "multilexsum")
HOSTS = [f"{m}_{w}" for m in ("selfplan", "cahm", "cams") for w in ("qwen2.5-7b", "llama3.1-8b")]


def deleted_claims(bridge_row: dict) -> set:
    acc = {v["op_index"] for v in bridge_row.get("validation", []) if v.get("accepted")}
    return {cid for ch in bridge_row.get("changes", []) if ch["op"] == "REPLACE_CLAIM" and ch["op_index"] in acc
            for cid, new in ch["new"].items() if not str(new).strip()}


def delete_only(summary: str, gone: set) -> str:
    doc = Doc(summary)
    for it in doc.items:
        if it[0] in gone:
            it[1] = ""
    return doc.text() if gone else summary


def build(parts=NONDEV_PARTS):
    for p in parts:
        for h in HOSTS:
            s0 = {r["doc_id"]: r["summary"] for r in read_jsonl(OUTPUTS / p / f"{h}.jsonl")}
            br = {r["doc_id"]: r for r in read_jsonl(OUTPUTS / p / f"bridgesum_{h}.jsonl")}
            rows, nd = [], 0
            for d, s in s0.items():
                gone = deleted_claims(br[d])
                t = delete_only(s, gone)
                nd += bool(gone)
                rows.append({"doc_id": d, "system": f"deletion_only_{h}", "host": h, "summary": t, "words": len(t.split()), "deleted": len(gone)})
            write_jsonl(OUTPUTS / p / f"deletion_only_{h}.jsonl", rows)
            print(f"{p} {h}: deletion-only changes {nd}/{len(rows)}")


if __name__ == "__main__":
    build(sys.argv[1:] or NONDEV_PARTS)
