import json
import math

from .io import ROOT

FILE = ROOT / "configs" / "salience.json"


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

