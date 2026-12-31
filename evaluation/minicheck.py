from __future__ import annotations

from statistics import mean

from bridgesum.text import split_sentences
from evaluation.scoring import cli, load_docs, merge, run_metric

PREFIX = "minicheck"
THRESHOLD = 0.5


def score_rows(rows: list, docs: dict, system: str) -> list:
    from bridgesum.minicheck import MiniCheck
    mc = MiniCheck(gpu=0)
    out = []
    for r in rows:
        sents = split_sentences(r["summary"]) or [r["summary"]]
        sc = mc.scores(docs[r["doc_id"]]["source"], sents)
        out.append({"system": system, "doc_id": r["doc_id"], "minicheck_support": mean(s >= THRESHOLD for s in sc)})
    return out


def main():
    a = cli('Summary-level MiniCheck metric, as reported in the paper.').parse_args()
    if a.merge:
        print("merged", len(merge(PREFIX, a.partition, a.system)))
        return
    docs = load_docs(a.partition)
    out = run_metric(PREFIX, a.partition, a.system, lambda rows: score_rows(rows, docs, a.system), a.reuse)
    print(f"{PREFIX} {a.system}: {len(out)} rows")


if __name__ == "__main__":
    main()
