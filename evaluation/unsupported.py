from __future__ import annotations

import argparse
import re
from collections import Counter

from bridgesum.io import OUTPUTS, read_jsonl
from evaluation.alignscore import load_cache
from evaluation.bootstrap import NONDEV_PARTS, boot

TAU = 0.5
HOSTS = [f"{m}_{w}" for m in ("selfplan", "cahm", "cams") for w in ("qwen2.5-7b", "llama3.1-8b")]
_cache, _rows = {}, {}


def cache(p: str, h: str) -> dict:
    if (p, h) not in _cache:
        _cache[p, h] = load_cache(p, h)
    return _cache[p, h]


def summaries(p: str, name: str) -> dict:
    if (p, name) not in _rows:
        _rows[p, name] = {r["doc_id"]: r["summary"] for r in read_jsonl(OUTPUTS / p / f"{name}.jsonl")}
    return _rows[p, name]


def sentences(text: str) -> list:
    from nltk.tokenize import sent_tokenize
    return sent_tokenize(text)


def per_summary(template: str, p: str, h: str, tau: float = TAU) -> dict:
    c = cache(p, h)
    out = {}
    for d, s in summaries(p, template.format(host=h)).items():
        sc = c.get(d, {})
        xs = sentences(s)
        miss = [x for x in xs if x not in sc]
        if miss:
            raise SystemExit(f"{len(miss)} sentences of {template.format(host=h)} ({p}, {d}) are not in the AlignScore cache")
        out[d] = float(sum(sc[x] < tau for x in xs))
    return out


def level(template: str, parts=NONDEV_PARTS, hosts=HOSTS, tau: float = TAU) -> float:
    v = [x for p in parts for h in hosts for x in per_summary(template, p, h, tau).values()]
    return sum(v) / len(v)


def diff(a: str, b: str, parts=NONDEV_PARTS, hosts=HOSTS, tau: float = TAU) -> tuple:
    pr = {p: [(per_summary(a, p, h, tau), per_summary(b, p, h, tau)) for h in hosts] for p in parts}
    return boot(pr)


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def flow(template: str, parts=NONDEV_PARTS, hosts=HOSTS, tau: float = TAU) -> dict:
    f, n = Counter(), 0
    for p in parts:
        for h in hosts:
            c = {d: {norm(x): y for x, y in sc.items()} for d, sc in cache(p, h).items()}
            H = summaries(p, h)
            for d, s in summaries(p, template.format(host=h)).items():
                hs, ss = Counter(norm(x) for x in sentences(H[d])), Counter(norm(x) for x in sentences(s))
                if not hs or not ss:
                    continue
                n += 1
                for x, k in (hs - ss).items():
                    f["removed_unsupported" if c[d][x] < tau else "removed_supported"] += k
                for x, k in (ss - hs).items():
                    f["added_unsupported" if c[d][x] < tau else "added_supported"] += k
    return {k: v / n for k, v in f.items()}


def main():
    ap = argparse.ArgumentParser(description="Unsupported sentences per summary: output sentences that AlignScore scores below the threshold "
                                             "against the source, from the AlignScore sentence cache.")
    ap.add_argument("templates", nargs="+", help='system templates, e.g. "bridgesum_{host}"; "{host}" is the host summary')
    ap.add_argument("--partitions", nargs="+", default=list(NONDEV_PARTS))
    ap.add_argument("--tau", type=float, default=TAU)
    a = ap.parse_args()
    print("| System | Unsupported / summary | Minus host |")
    print("| --- | --- | --- |")
    for t in a.templates:
        pt, lo, hi = diff(t, "{host}", a.partitions, tau=a.tau)
        print(f"| {t} | {level(t, a.partitions, tau=a.tau):.2f} | {pt:+.2f} [{lo:+.2f}, {hi:+.2f}] |")


if __name__ == "__main__":
    main()
