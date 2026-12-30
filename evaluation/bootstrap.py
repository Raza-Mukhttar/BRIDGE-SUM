from __future__ import annotations

import argparse
import os
from pathlib import Path

import numpy as np

from bridgesum.io import OUTPUTS, read_jsonl

B, SEED = 2000, 0
PARTS = ("govreport", "pubmed", "billsum", "ectsum", "multilexsum")
NONDEV_PARTS = ("billsum", "ectsum", "multilexsum")
WRITERS = ("qwen2.5-7b", "llama3.1-8b")
METHODS = ("selfplan", "cahm", "cams")
METRICS = {"minicheck": ("minicheck", "minicheck_support"), "summac": ("summac", "summac_all"), "summac10": ("summac", "summac_conv"),
           "alignscore": ("alignscore", "alignscore")}
_cache = {}


def settings(parts=PARTS) -> list:
    return [(p, w, m) for p in parts for w in WRITERS for m in METHODS]


def host(method: str, writer: str) -> str:
    return f"{method}_{writer}"


def alignscore_outputs() -> Path:
    return Path(os.environ.get("BRIDGESUM_ALIGNSCORE_OUTPUTS", OUTPUTS))


def scores(partition: str, system: str, metric: str, base: Path | None = None) -> dict | None:
    pre, key = METRICS[metric]
    base = base or (alignscore_outputs() if metric == "alignscore" else OUTPUTS)
    f = Path(base) / partition / f"{pre}_{system}.jsonl"
    if (f, key) not in _cache:
        _cache[f, key] = {r["doc_id"]: r[key] for r in read_jsonl(f) if isinstance(r.get(key), (int, float))} if f.exists() else None
    return _cache[f, key]


def boot(pairs_by_part: dict) -> tuple:
    rng = np.random.default_rng(SEED)
    per_setting_pt, per_setting_bs = [], []
    for p, pairs in pairs_by_part.items():
        docs = sorted(set.union(*[set(a) & set(b) for a, b in pairs]))
        idx = {d: i for i, d in enumerate(docs)}
        draws = rng.integers(0, len(docs), size=(B, len(docs)))
        for a, b in pairs:
            diff = np.full(len(docs), np.nan)
            for d in set(a) & set(b):
                diff[idx[d]] = a[d] - b[d]
            ok = ~np.isnan(diff)
            per_setting_pt.append(diff[ok].mean())
            x, w = np.nan_to_num(diff)[draws], ok[draws]
            per_setting_bs.append(x.sum(1) / np.maximum(w.sum(1), 1))
    pt, bs = float(np.mean(per_setting_pt)), np.mean(per_setting_bs, axis=0)
    return pt, float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))


def fmt(t: tuple, latex: bool = False) -> str:
    pt, lo, hi = t
    star = ("^\\ast" if latex else "\\*") if lo > 0 or hi < 0 else ""
    return f"{100 * pt:+.1f}{star} [{100 * lo:+.1f}, {100 * hi:+.1f}]"


def pairs(parts, sys_a, sys_b, metric: str, hosts=None) -> tuple:
    sets = [(p, host(m, w)) for p, w, m in settings(parts)] if hosts is None else [(p, h) for p in parts for h in hosts]
    out, miss = {}, 0
    for p, h in sets:
        xa, xb = sys_a(h), sys_b(h)
        xa, xb = (xa, None) if isinstance(xa, str) else xa, (xb, None) if isinstance(xb, str) else xb
        a, b = scores(p, xa[0], metric, xa[1]), scores(p, xb[0], metric, xb[1])
        if a is None or b is None:
            miss += 1
            continue
        out.setdefault(p, []).append((a, b))
    return out, miss


def compare(metric: str, template_a: str, template_b: str, parts=NONDEV_PARTS) -> tuple:
    pr, miss = pairs(parts, lambda h: template_a.format(host=h), lambda h: template_b.format(host=h), metric)
    if miss:
        raise SystemExit(f"{miss} settings without score files for {template_a} / {template_b} ({metric})")
    return boot(pr)


def main():
    ap = argparse.ArgumentParser(description='Document-clustered paired bootstrap for differences between two systems over a set of settings.')
    ap.add_argument("metric", choices=sorted(METRICS))
    ap.add_argument("system_a")
    ap.add_argument("system_b")
    ap.add_argument("--partitions", nargs="+", default=list(NONDEV_PARTS))
    a = ap.parse_args()
    print(f"{a.metric}: {a.system_a} - {a.system_b} over {', '.join(a.partitions)}: {fmt(compare(a.metric, a.system_a, a.system_b, a.partitions))}")


if __name__ == "__main__":
    main()
