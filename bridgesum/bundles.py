from __future__ import annotations

import ast
import math
from collections import Counter
from dataclasses import dataclass, field
from statistics import mean
from typing import List

from .text import tokens

STATES = ("ADEQUATE", "MISSING", "UNDERSPECIFIED", "MISATTACHED", "AMBIGUOUS_REFERENCE", "UNSUPPORTED", "UNCERTAIN")
RELATION_TYPES = ("SCOPE", "UNCERTAINTY", "COMPARATOR", "TEMPORAL", "ATTRIBUTION", "CONTRAST", "QUANTITY", "REFERENCE")
OPERATIONS = ("ADD_FACT", "ATTACH_QUALIFIER", "REBIND_RELATION", "RESOLVE_REFERENCE", "REPLACE_CLAIM")


@dataclass
class Span:
    start: int
    end: int
    sentence_ids: List[int] = field(default_factory=list)
    text: str = ""


@dataclass
class Relation:
    relation_type: str
    relation_value: str
    evidence: List[Span] = field(default_factory=list)
    confidence: float = 1.0


@dataclass
class EvidenceBundle:
    doc_id: str
    claim_id: str
    proposition: str
    relations: List[Relation] = field(default_factory=list)
    evidence: List[Span] = field(default_factory=list)
    importance: float = 0.0
    confidence: float = 1.0
    section: str = ""


def importance(doc: dict, merged: list, weights: dict, key_heading) -> list:
    tf = Counter(tokens(doc["source"]))
    n = max(1, len(doc["sentences"]))
    cent = [mean(math.log1p(tf[t]) for t in m["toks"]) if m["toks"] else 0.0 for m in merged]
    order = sorted(range(len(merged)), key=lambda i: cent[i])
    pct = [0.0] * len(merged)
    for r, i in enumerate(order):
        pct[i] = r / max(1, len(merged) - 1)
    out = []
    for m, c in zip(merged, pct):
        sid = m["evidence"][0].sentence_ids[0] if m["evidence"][0].sentence_ids else 0
        heading = doc["sentences"][sid]["section"]
        parts = {"centrality": c, "position": 1 - sid / n, "extractor_rank": m["rank"],
                 "heading": 1.0 if heading and key_heading.search(heading) else 0.0}
        out.append((weights["centrality"] * parts["centrality"] + weights["position"] * parts["position"]
                    + weights["extractor_rank"] * parts["extractor_rank"] + weights["heading"] * parts["heading"], parts, heading))
    return out


def confidence(exact: float, n_windows: int, entailment: float) -> float:
    return mean([exact, min(1.0, n_windows / 2), entailment])


def _ids(x):
    return ast.literal_eval(x) if isinstance(x, str) else x


def filter_bundles(row: dict, screening_threshold: float = 0.5, max_windows: int | None = None) -> dict:
    bs = row["bundles"]
    if screening_threshold > 0.5:
        bs = [b for b in bs if float(b["entailment"]) >= screening_threshold]
    if max_windows:
        n = int(row["n_windows"])
        win = set(range(n)) if n <= max_windows else {round(i * (n - 1) / (max_windows - 1)) for i in range(max_windows)}
        bs = [b for b in bs if set(map(int, _ids(b["windows"]))) & win]
    return row | {"bundles": bs}
