from __future__ import annotations

import os
from pathlib import Path

import pytest

from evaluation.bootstrap import NONDEV_PARTS, boot, fmt, pairs

REPORTED = [("alignscore", "{host}", "+3.1\\* [+3.0, +3.3]"), ("summac", "{host}", "+5.3\\* [+5.1, +5.5]"),
            ("alignscore", "dcr_{host}", "+1.4\\* [+1.3, +1.6]"), ("summac", "dcr_{host}", "+4.5\\* [+4.3, +4.8]")]


def _base(metric):
    out = os.environ.get("BRIDGESUM_OUTPUTS")
    if not out:
        pytest.skip("BRIDGESUM_OUTPUTS not set")
    return Path(os.environ.get("BRIDGESUM_ALIGNSCORE_OUTPUTS", out) if metric == "alignscore" else out)


@pytest.mark.parametrize("metric,other,expected", REPORTED)
def test_reported_interval(metric, other, expected):
    base = _base(metric)
    pr, miss = pairs(NONDEV_PARTS, lambda h: (f"bridgesum_{h}", base), lambda h: (other.format(host=h), base), metric)
    if miss:
        pytest.skip(f"{miss} settings without {metric} score files under {base}")
    assert fmt(boot(pr)) == expected


if __name__ == "__main__":
    for metric, other, expected in REPORTED:
        base = Path(os.environ.get("BRIDGESUM_ALIGNSCORE_OUTPUTS", os.environ["BRIDGESUM_OUTPUTS"]) if metric == "alignscore"
                    else os.environ["BRIDGESUM_OUTPUTS"])
        pr, miss = pairs(NONDEV_PARTS, lambda h: (f"bridgesum_{h}", base), lambda h: (other.format(host=h), base), metric)
        got = "skipped (missing files)" if miss else fmt(boot(pr))
        print(f"{metric:10s} Bridge-Sum - {other:14s} got {got:24s} reported {expected}  {'OK' if got == expected else 'DIFF'}")
