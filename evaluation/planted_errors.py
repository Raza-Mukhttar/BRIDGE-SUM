from __future__ import annotations

import argparse
import re

from bridgesum.io import read_jsonl
from bridgesum.text import split_sentences, tokens

QSTOP = set("a an the of in on at for to by and or with from as is are was were be been that this these those its their it".split())


def norm(s):
    return re.sub(r"\s+", " ", s.lower()).strip(" \"'.")


def qcontent(s):
    return [t for t in tokens(s) if t not in QSTOP]


def judge_qualifier(it, out):
    host = " ".join(it["summary_sents"])
    qc = qcontent(it["qualifier"]) or tokens(it["qualifier"])
    has = lambda s: bool(s) and sum(x in set(tokens(s)) for x in qc) / max(1, len(qc)) >= 0.8
    if norm(it["target"]) and norm(it["target"]) in norm(out):
        return {"deleted": False, "on_target": has(it["target"]), "anywhere": has(out), "changed": norm(out) != norm(host)}
    sents = split_sentences(out) if out.strip() else []
    spans = [" ".join(sents[i:i + k]) for k in (1, 2, 3) for i in range(len(sents) - k + 1)]
    tt = set(tokens(it["target"]))
    best, bj = None, 0.0
    for s in spans:
        st = set(tokens(s))
        j = len(tt & st) / max(1, len(tt | st))
        if j > bj + 1e-9:
            best, bj = s, j
    deleted = bj < 0.5
    return {"deleted": deleted, "on_target": (not deleted) and has(best), "anywhere": has(out), "changed": norm(out) != norm(host)}


def qualifier_results(items_path, systems: list) -> tuple:
    items = {it["item_id"]: it for it in read_jsonl(items_path)}
    host_j = {i: judge_qualifier(it, " ".join(it["summary_sents"])) for i, it in items.items()}
    bad = {i for i, it in items.items() if it["kind"].startswith("REMOVED") and host_j[i]["anywhere"]}
    items = {i: it for i, it in items.items() if i not in bad}
    res = {}
    for name, path in systems:
        out = {i: " ".join(x["summary_sents"]) for i, x in items.items()} if path == "host" else \
            {r["doc_id"]: r["summary"] for r in read_jsonl(path)}
        res[name] = {i: judge_qualifier(items[i], out.get(i, " ".join(items[i]["summary_sents"]))) for i in items}
    return items, res, len(bad)


def qualifier_rows(items: dict, res: dict) -> tuple:
    rem = [i for i, it in items.items() if it["kind"].startswith("REMOVED")]
    cln = [i for i, it in items.items() if it["kind"].startswith("CLEAN")]
    pc = lambda r, f, sel: 100 * sum(r[i][f] for i in sel) / max(1, len(sel))
    rows = {name: (pc(r, "on_target", rem), pc(r, "anywhere", rem), pc(r, "deleted", rem), pc(r, "on_target", cln)) for name, r in res.items()}
    return len(rem), len(cln), rows


def qualifier_summary(items: dict, res: dict) -> list:
    n_rem, n_cln, rows = qualifier_rows(items, res)
    L = [f"| System | Right sentence ({n_rem}) | Anywhere ({n_rem}) | Sentence gone ({n_rem}) | Correct unchanged ({n_cln}) |", "| --- " * 5 + "|"]
    return L + [f"| {name} | " + " | ".join(f"{x:.1f}" for x in v) + " |" for name, v in rows.items()]


def main():
    ap = argparse.ArgumentParser(description="Removed-qualifier test: is a removed qualifier back in its sentence (CPU, string matching).")
    ap.add_argument("--items", required=True)
    ap.add_argument("systems", nargs="+", help="NAME=<outputs.jsonl> or NAME=host")
    a = ap.parse_args()
    items, res, n_bad = qualifier_results(a.items, [tuple(s.split("=", 1)) for s in a.systems])
    print("\n".join([f"Excluded {n_bad} removed items whose host summary already contains the qualifier.", ""] + qualifier_summary(items, res)))


if __name__ == "__main__":
    main()
