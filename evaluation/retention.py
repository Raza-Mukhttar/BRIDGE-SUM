from __future__ import annotations

import argparse
import random
from collections import defaultdict
from statistics import mean

from bridgesum.io import DATA, OUTPUTS, read_jsonl, shard, write_jsonl
from bridgesum.text import sentence_spans
from evaluation.alignscore import AlignScore, load_cache

TAU = 0.5
PARTS = ("govreport", "pubmed", "billsum", "ectsum", "multilexsum")
NONDEV_PARTS = ("billsum", "ectsum", "multilexsum")
PART_NAMES = {"govreport": "GovReport", "pubmed": "PubMed", "billsum": "BillSum", "ectsum": "ECTSum", "multilexsum": "Multi-LexSum"}
HOSTS = [f"{m}_{w}" for m in ("selfplan", "cahm", "cams") for w in ("qwen2.5-7b", "llama3.1-8b")]
OP_NAMES = {"REPLACE_CLAIM": "Replace-Claim (rewrite)", "REPLACE_CLAIM_DEL": "Replace-Claim (deletion)",
            "ATTACH_QUALIFIER": "Attach-Qualifier", "REBIND_RELATION": "Rebind-Relation", "RESOLVE_REFERENCE": "Resolve-Reference",
            "NOT_TARGETED": "No accepted operation (side effect)"}


def claims_of(s0: str) -> list:
    return [t for _, _, t in sentence_spans(s0) if len(t.split()) >= 4]


def owners(r: dict) -> dict:
    acc = {v["op_index"] for v in r.get("validation", []) if v.get("accepted")}
    out = {}
    for ch in r.get("changes", []):
        if ch["op_index"] in acc:
            for t in ch.get("old", {}).values():
                out.setdefault(t.strip(), ch["op"] + ("_DEL" if ch["op"] == "REPLACE_CLAIM" and not "".join(ch["new"].values()).strip() else ""))
    return out


def run(partition: str, host: str, systems: list, source: str = "processed") -> None:
    docs = {d["doc_id"]: d["source"] for d in read_jsonl(DATA / source / f"{partition}.jsonl")}
    ids, suf = shard(sorted(docs))
    ids = set(ids)
    m = AlignScore()
    cache = load_cache(partition, host)
    s0 = {r["doc_id"]: r["summary"] for r in read_jsonl(OUTPUTS / partition / f"{host}.jsonl")}
    cplus = {}
    for d in sorted(ids & set(s0)):
        cl = claims_of(s0[d])
        c = cache.get(d, {})
        miss = [x for x in dict.fromkeys(cl) if x not in c]
        if miss:
            c = dict(c) | dict(zip(miss, m.sentence_scores(AlignScore.chunks(docs[d]), miss)))
        cplus[d] = [x for x in cl if c[x] >= TAU]
    for system in systems:
        rows = []
        for r in read_jsonl(OUTPUTS / partition / f"{system}.jsonl"):
            d = r["doc_id"]
            if d not in cplus:
                continue
            cp = cplus[d]
            rew = [c for c in cp if c not in r["summary"]]
            ent = m.sentence_scores(AlignScore.chunks(r["summary"]), rew) if rew else []
            own = owners(r)
            ops = [[own.get(c.strip(), "NOT_TARGETED"), bool(x >= TAU and r["summary"].strip())] for c, x in zip(rew, ent)]
            rows.append({"partition": partition, "host": host, "system": system, "doc_id": d, "n_cplus": len(cp),
                         "verbatim": len(cp) - len(rew), "rewritten": len(rew), "rewritten_retained": sum(x >= TAU for x in ent),
                         "rewritten_ops": ops})
        write_jsonl(OUTPUTS / partition / f"retention_{system}{suf}.jsonl", rows)


def load(template: str, parts, hosts=HOSTS) -> list:
    rows = []
    for p in parts:
        for h in hosts:
            name = template.format(host=h)
            f = OUTPUTS / p / f"retention_{name}.jsonl"
            fs = [f] if f.exists() else sorted((OUTPUTS / p).glob(f"retention_{name}.shard*.jsonl"))
            for x in fs:
                rows += [r | {"partition": p} for r in read_jsonl(x)]
    return rows


def summarize(rows: list) -> tuple:
    x = [r for r in rows if r["n_cplus"]]
    y = [r for r in x if r["rewritten"]]
    a = 100 * mean((r["verbatim"] + r["rewritten_retained"]) / r["n_cplus"] for r in x) if x else None
    b = 100 * mean(r["rewritten_retained"] / r["rewritten"] for r in y) if y else None
    return a, b, sum(r["rewritten"] for r in y)


def counts(rows: list) -> tuple:
    return (mean(r["n_cplus"] for r in rows), mean(r["rewritten"] for r in rows),
            mean(r["rewritten"] - r["rewritten_retained"] for r in rows))


def keyed(template: str, parts, hosts=HOSTS) -> dict:
    return {(r["partition"], r["host"], r["doc_id"]): r for r in load(template, parts, hosts) if r["n_cplus"]}


def share(r: dict) -> float:
    return (r["verbatim"] + r["rewritten_retained"]) / r["n_cplus"]


def boot_diff(xa: dict, xb: dict, parts) -> tuple:
    ks = sorted(k for k in set(xa) & set(xb) if k[0] in parts)
    groups = {}
    for k in ks:
        groups.setdefault((k[0], k[2]), []).append(k)
    g, rng, bs = list(groups.values()), random.Random(0), []
    for _ in range(2000):
        s = [k for _ in g for k in g[rng.randrange(len(g))]]
        bs.append(mean(share(xa[k]) for k in s) - mean(share(xb[k]) for k in s))
    bs.sort()
    return mean(share(xa[k]) for k in ks) - mean(share(xb[k]) for k in ks), bs[50], bs[1949]


def by_op(rows: list) -> dict:
    out = defaultdict(list)
    out["_cplus"] = sum(r["n_cplus"] for r in rows)
    out["_verbatim"] = sum(r["verbatim"] for r in rows)
    for r in rows:
        for op, kept in r.get("rewritten_ops", []):
            out[op].append(bool(kept))
    return out


def report(templates: list, parts) -> list:
    blocks = [(PART_NAMES[p], (p,)) for p in parts] + [("Held-out", tuple(p for p in parts if p in NONDEV_PARTS)), ("All", tuple(parts))]
    L = ["| System | " + " | ".join(b for b, _ in blocks) + " | Rewritten only |", "| --- " * (len(blocks) + 2) + "|"]
    for t in templates:
        rows = load(t, parts)
        cells = []
        for _, ps in blocks:
            v = summarize([r for r in rows if r["partition"] in ps])[0] if ps else None
            cells.append(f"{v:.1f}" if v is not None else "—")
        rw = summarize(rows)
        L.append(f"| {t} | " + " | ".join(cells) + (f" | {rw[1]:.1f} ({rw[2]}) |" if rw[1] is not None else " | — |"))
    return L


def report_by_op(template: str, parts) -> list:
    c = by_op(load(template, parts))
    rw = [k for k in c if not k.startswith("_")]
    n = sum(len(c[k]) for k in rw)
    L = [f"Supported host claims (C+): {c['_cplus']}; kept verbatim: {c['_verbatim']}; not kept verbatim: {n}.", "",
         "| Rewritten by | Claims | % of rewritten | % of all C+ | Retained % |", "| --- " * 5 + "|"]
    for k in sorted(rw, key=lambda k: -len(c[k])):
        v = c[k]
        L.append(f"| {OP_NAMES.get(k, k)} | {len(v)} | {100 * len(v) / n:.1f} | {100 * len(v) / c['_cplus']:.1f} | {100 * sum(v) / len(v):.1f} |")
    return L


def main():
    ap = argparse.ArgumentParser(description='Retention: supported host sentences kept after refinement, overall and per operation, judged by AlignScore.')
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("partition")
    r.add_argument("host")
    r.add_argument("systems", nargs="+")
    r.add_argument("--source", choices=("processed", "splits"), default="processed")
    for name in ("report", "by-op"):
        x = sub.add_parser(name)
        x.add_argument("templates", nargs="+")
        x.add_argument("--partitions", nargs="+", default=list(PARTS))
    a = ap.parse_args()
    if a.cmd == "run":
        run(a.partition, a.host, a.systems, a.source)
    elif a.cmd == "report":
        print("\n".join(report(a.templates, a.partitions)))
    else:
        for t in a.templates:
            print("\n".join([f"## {t}", ""] + report_by_op(t, a.partitions) + [""]))


if __name__ == "__main__":
    main()
