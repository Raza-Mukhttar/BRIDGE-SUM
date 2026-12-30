import json
import os
import shutil
import subprocess
import sys

import pytest

from bridgesum.io import DATA, OUTPUTS, ROOT

from conftest import needs_release


@needs_release
@pytest.mark.skipif(os.environ.get("BRIDGESUM_E2E") != "1", reason="set BRIDGESUM_E2E=1 (needs a GPU)")
def test_shard_reproduces_released_outputs(tmp_path):
    p, h = "billsum", "cams_qwen2.5-7b"
    (tmp_path / p / "_realize_cache").mkdir(parents=True)
    (tmp_path / p / f"{h}.jsonl").symlink_to(OUTPUTS / p / f"{h}.jsonl")
    shutil.copy(OUTPUTS / p / "_realize_cache" / f"{h}.shard0of5.jsonl", tmp_path / p / "_realize_cache")
    env = os.environ | {"CL_SHARD": "0/5", "BRIDGESUM_DATA": str(DATA), "BRIDGESUM_OUTPUTS": str(tmp_path),
                        "BRIDGESUM_LOGS": str(tmp_path / "logs")}
    subprocess.run([sys.executable, "-m", "bridgesum.pipeline", "run", "default", h, p], cwd=ROOT, env=env, check=True)
    stored = {json.loads(l)["doc_id"]: json.loads(l) for l in open(OUTPUTS / p / f"bridgesum_{h}.jsonl")}
    new = [json.loads(l) for l in open(tmp_path / p / f"bridgesum_{h}.shard0of5.jsonl")]
    assert len(new) == 60
    assert all(r["final"] == stored[r["doc_id"]]["final"] for r in new)
