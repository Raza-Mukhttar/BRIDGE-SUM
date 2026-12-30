import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from bridgesum.io import DATA, OUTPUTS

HOSTS = [f"{m}_{w}" for m in ("selfplan", "cahm", "cams") for w in ("qwen2.5-7b", "llama3.1-8b")]


def released(partition="billsum", host="cams_qwen2.5-7b"):
    need = [DATA / "alignments" / f"{host}_{partition}.jsonl", DATA / "evidence_bundles" / f"{partition}.jsonl",
            DATA / "processed" / f"{partition}.jsonl", OUTPUTS / partition / f"bridgesum_{host}.jsonl"]
    return all(p.exists() for p in need)


needs_release = pytest.mark.skipif(not released(), reason="released data/outputs not found (set BRIDGESUM_DATA / BRIDGESUM_OUTPUTS)")
