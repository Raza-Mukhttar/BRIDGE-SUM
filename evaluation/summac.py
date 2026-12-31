from __future__ import annotations

from evaluation.scoring import cli, load_docs, merge, run_metric

PREFIX = "summac"
FIRST = 10


def _without_truncation_strategy(encode):
    return lambda *a, **k: encode(*a, **{x: v for x, v in k.items() if x != "truncation_strategy"})


def load_model():
    from summac.model_summac import SummaCConv
    m = SummaCConv(models=["vitc"], bins="percentile", granularity="sentence", nli_labels="e", device="cuda",
                   start_file="default", agg="mean")
    for im in m.imagers:
        im.load_nli()
        im.tokenizer.batch_encode_plus = _without_truncation_strategy(im.tokenizer.batch_encode_plus)
    return m


def both_scores(m, source: str, summary: str) -> tuple:
    import numpy as np
    import torch
    image = m.build_image(source, summary)
    rows = np.array([np.histogram(image[0, :, j], range=(0, 1), bins=m.bins)[0] for j in range(image.shape[2])], dtype=np.float32)
    with torch.no_grad():
        r = m.mlp(torch.from_numpy(rows).to(m.device)).reshape(-1)

        def conv(x):
            return float(torch.softmax(m.layer_final(x.mean().repeat(3).unsqueeze(0)), dim=-1)[0, 1])
        return conv(r[:FIRST]), conv(r), len(rows)


def score_rows(rows: list, docs: dict, system: str) -> list:
    m = load_model()
    out = []
    for r in rows:
        first, every, n = both_scores(m, docs[r["doc_id"]]["source"], r["summary"])
        out.append({"system": system, "doc_id": r["doc_id"], "summac_conv": first, "summac_all": every, "n_sents": n})
    return out


def main():
    a = cli("SummaC-Conv (vitc NLI model, sentence granularity, percentile bins, entailment label, mean aggregation): summac_conv over "
            "the first ten summary sentences, as packaged, and summac_all over every summary sentence.").parse_args()
    if a.merge:
        print("merged", len(merge(PREFIX, a.partition, a.system)))
        return
    docs = load_docs(a.partition)
    out = run_metric(PREFIX, a.partition, a.system, lambda rows: score_rows(rows, docs, a.system), a.reuse)
    print(f"{PREFIX} {a.system}: {len(out)} rows")


if __name__ == "__main__":
    main()
