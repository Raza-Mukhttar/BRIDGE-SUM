import copy

from ..text import sentence_spans
from . import add_fact, attach_qualifier, rebind_relation, replace_claim, resolve_reference


class Doc:
    def __init__(self, summary: str):
        spans = sentence_spans(summary)
        self.prefix = summary[:spans[0][0]] if spans else summary
        self.items, self.seps = [], []
        for i, (a, b, t) in enumerate(spans):
            self.items.append([f"c{i + 1}", summary[a:b]])
            nxt = spans[i + 1][0] if i + 1 < len(spans) else len(summary)
            self.seps.append(summary[b:nxt])
        self.n_added = 0

    def text(self) -> str:
        out = self.prefix
        for (_, t), s in zip(self.items, self.seps):
            if t:
                out += t + s
            elif "\n" in s:
                out = out.rstrip(" ") + s
        return out.strip()

    def index(self, cid):
        return next((i for i, (c, _) in enumerate(self.items) if c == cid), None)

    def get(self, cid):
        i = self.index(cid)
        return self.items[i][1] if i is not None else None


def replace_sentences(doc: Doc, op: dict, pairs: list):
    old, new = {}, {}
    for cid_key, text_key in pairs:
        cid = op[cid_key]
        cur = doc.get(cid)
        if cur is None:
            return None
        nt = " ".join(str(op[text_key]).split())
        old[cid], new[cid] = cur, nt
    for cid, nt in new.items():
        doc.items[doc.index(cid)][1] = nt
    return {"op": op["op"], "new": new, "old": old, "touched": list(new)}


MODULES = {"ADD_FACT": add_fact, "ATTACH_QUALIFIER": attach_qualifier, "REBIND_RELATION": rebind_relation,
           "RESOLVE_REFERENCE": resolve_reference, "REPLACE_CLAIM": replace_claim}


def apply_op(doc: Doc, op: dict, bundles: dict):
    return MODULES[op["op"]].apply(doc, op, bundles)


def undo(doc: Doc, snapshot):
    doc.items, doc.seps, doc.n_added, doc.prefix = snapshot


def snap(doc: Doc):
    return copy.deepcopy((doc.items, doc.seps, doc.n_added, doc.prefix))
