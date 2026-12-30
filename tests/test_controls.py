from __future__ import annotations

import filecmp
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PARTS = ("billsum", "ectsum", "multilexsum")
HOSTS = [f"{m}_{w}" for m in ("selfplan", "cahm", "cams") for w in ("qwen2.5-7b", "llama3.1-8b")]
INPUTS = ("{h}", "bridgesum_{h}", "bridgesum-two_operations_{h}", "bridgesum-no_add_fact_{h}", "dcr_{h}", "dcr-bundles_{h}",
          "dcr-budget_{h}")
CONTROLS = ("deletion_only_{h}", "dcr-append_{h}", "dcr-append-two_operations_{h}", "dcr-bundles-append_{h}", "dcr-budget-append_{h}",
            "host-append_{h}", "bridgesum-no_add_fact-append_{h}", "bridgesum-no_add_fact-dcr-bundles-append_{h}",
            "bridgesum-no_add_fact-dcr-budget-append_{h}")
RUNS = (["controls.deletion_only"], ["controls.dcr_extractive_append"], ["controls.identical_additions"], ["controls.extractive_append"])


def _ref() -> Path | None:
    v = os.environ.get("REFERENCE_OUTPUTS")
    return Path(v) if v and Path(v).is_dir() else None


def _rebuild(ref: Path, out: Path) -> None:
    for p in PARTS:
        (out / p).mkdir(parents=True)
        for h in HOSTS:
            for pat in INPUTS:
                f = f"{pat.format(h=h)}.jsonl"
                (out / p / f).symlink_to((ref / p / f).resolve())
    env = os.environ | {"BRIDGESUM_OUTPUTS": str(out), "BRIDGESUM_LOGS": str(out / "_logs"), "CUDA_VISIBLE_DEVICES": ""}
    for cmd in RUNS:
        subprocess.run([sys.executable, "-m", *cmd, *PARTS], cwd=ROOT, env=env, check=True, stdout=subprocess.DEVNULL)


@pytest.mark.skipif(_ref() is None or not os.environ.get("BRIDGESUM_DATA"), reason="set BRIDGESUM_DATA and REFERENCE_OUTPUTS")
def test_controls_byte_identical():
    ref = _ref()
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "outputs"
        _rebuild(ref, out)
        diff, n = [], 0
        for p in PARTS:
            for h in HOSTS:
                for pat in CONTROLS:
                    f = f"{pat.format(h=h)}.jsonl"
                    n += 1
                    if not filecmp.cmp(out / p / f, ref / p / f, shallow=False):
                        diff.append(f"{p}/{f}")
        print(f"{n - len(diff)} of {n} control files byte-identical")
        assert not diff, f"differing files: {diff}"


if __name__ == "__main__":
    test_controls_byte_identical()
    print("ok")
