from __future__ import annotations

import json
import logging
import os
import sys
import time
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
CONFIGS = ROOT / "configs"
DATA = Path(os.environ.get("BRIDGESUM_DATA", ROOT / "data"))
OUTPUTS = Path(os.environ.get("BRIDGESUM_OUTPUTS", ROOT / "outputs"))
LOGS = Path(os.environ.get("BRIDGESUM_LOGS", ROOT / "logs"))


def load_config(name: str) -> dict:
    return yaml.safe_load((CONFIGS / f"{name}.yaml").read_text())


def read_jsonl(path) -> list:
    return [json.loads(l) for l in Path(path).read_text(encoding="utf-8").split("\n") if l.strip()]


def write_jsonl(path, rows) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(str(path) + ".tmp")
    tmp.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    tmp.replace(path)


def get_logger(name: str) -> logging.Logger:
    LOGS.mkdir(parents=True, exist_ok=True)
    log = logging.getLogger(name)
    log.setLevel(logging.INFO)
    if not log.handlers:
        fmt = logging.Formatter("%(asctime)s %(levelname)s %(message)s", "%H:%M:%S")
        for h in (logging.FileHandler(LOGS / f"{name}_{time.strftime('%Y-%m-%d_%H%M%S')}.log", encoding="utf-8"),
                  logging.StreamHandler(sys.stdout)):
            h.setFormatter(fmt)
            log.addHandler(h)
    return log


def shard(items: list):
    v = os.environ.get("CL_SHARD")
    if not v:
        return list(items), ""
    k, n = map(int, v.split("/"))
    return [x for i, x in enumerate(items) if i % n == k], f".shard{k}of{n}"


def merge_shards(path_prefix: Path) -> list:
    rows = [r for p in sorted(path_prefix.parent.glob(path_prefix.name + ".shard*.jsonl")) for r in read_jsonl(p)]
    write_jsonl(Path(str(path_prefix) + ".jsonl"), rows)
    return rows


def base_partition(partition: str) -> str:
    for f in sorted((CONFIGS / "variants").glob("*.yaml")):
        suf = (yaml.safe_load(f.read_text()) or {}).get("partition_suffix")
        if suf and partition.endswith("_" + suf):
            return partition[: -len(suf) - 1]
    return partition
