import json
import math

from .io import DATA, read_jsonl
FILE = DATA / "alignments" / "salience.json"
NAMES = ["centrality", "position", "extractor_rank", "heading", "n_windows", "n_relations", "confidence", "entailment",
         "coverage_score", "near_cos", "prop_len", "inv_rank"]


def unit_features(al: dict, bundles: dict) -> dict:
    unc = sorted([u for u in al["units"] if not u["covered"]], key=lambda u: -u["importance"])
    out = {}
    for rank, u in enumerate(unc):
        b = bundles[u["bundle"]]
        p = b["importance_parts"]
        out[u["bundle"]] = [p["centrality"], p["position"], p["extractor_rank"], p["heading"], len(b["windows"]),
                            len(b["relations"]), b["confidence"], b["entailment"], u["coverage"], u["near_cos"],
                            len(b["proposition"].split()), 1 / (1 + rank)]
    return out


class Salience:
    def __init__(self):
        w = json.loads(FILE.read_text())
        self.coef, self.bias = w["coef"], w["intercept"]

    def scores(self, al: dict, bundles: dict) -> dict:
        return {b: 1 / (1 + math.exp(-(self.bias + sum(c * x for c, x in zip(self.coef, f)))))
                for b, f in unit_features(al, bundles).items()}


def fit():
    import numpy as np
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import roc_auc_score

    def data(part, hosts):
        B = {b["claim_id"]: b for r in read_jsonl(DATA / "evidence_bundles" / f"{part}.jsonl") for b in r["bundles"]}
        X, y = [], []
        for h in hosts:
            dfs = oracle_defects(h, part)
            for al in read_jsonl(DATA / "alignments" / f"{h}_{part}.jsonl"):
                miss = {d["unit"] for d in dfs[al["doc_id"]] if d["state"] == "MISSING"}
                for b, f in unit_features(al, B).items():
                    X.append(f)
                    y.append(int(b in miss))
        return np.array(X), np.array(y)
    Xt, yt = data("train", ["zero_shot", "few_shot"])
    m = LogisticRegression(max_iter=4000).fit(Xt, yt)
    Xv, yv = data("validation", ["zero_shot", "one_shot", "few_shot"])
    auc = roc_auc_score(yv, m.predict_proba(Xv)[:, 1])
    FILE.write_text(json.dumps({"features": NAMES, "coef": m.coef_[0].tolist(), "intercept": float(m.intercept_[0]),
                                "fit_on": "train zero_shot+few_shot oracle MISSING", "train_units": len(yt),
                                "validation_auc": auc}, indent=1))
    print("salience fitted on", len(yt), "train units; validation AUC %.3f" % auc)


def oracle_defects(host: str, part: str):
    from .defects import classify
    B = {b["claim_id"]: b for r in read_jsonl(DATA / "evidence_bundles" / f"{part}.jsonl") for b in r["bundles"]}
    gold = {r["doc_id"]: r for r in read_jsonl(DATA / "alignments" / f"gold_{part}.jsonl")}
    return {al["doc_id"]: classify(al, B, gold.get(al["doc_id"])) for al in read_jsonl(DATA / "alignments" / f"{host}_{part}.jsonl")}


if __name__ == "__main__":
    fit()
