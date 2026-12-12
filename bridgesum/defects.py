import re

from .bundles import RELATION_TYPES
from .io import load_config

_D = load_config("default")["defects"]
RULES = {"tau_sup": _D["tau_sup"], "tau_uncertain": _D["tau_uncertain"], "replace_min_cos": _D["replace_min_cos"], "s_top": 10,
         "required_relations_always": tuple(_D["required_relations"]),
         "required_relations_oracle": tuple(t for t in RELATION_TYPES if t != "REFERENCE")}
PRONOUN = re.compile(r"^(it|they|this|these|that|those|its|their|the (agency|agencies|department|program|programs|office|"
                     r"offices|report|committee|organization|entity|plan|law|act|bill|service|administration|board|"
                     r"commission|council|bureau|component|initiative|effort|project|system|fund))\b", re.I)
ENTITY = re.compile(r"\b(?:[A-Z]{2,}[a-z]?s?|(?:[A-Z][a-z]+\s+(?:of\s+(?:the\s+)?)?){1,4}[A-Z][a-z]+)\b")
ENTITY_STOP = {"The", "This", "These", "That", "It", "In", "For", "However", "Although", "According", "As", "GAO"}


def entities(text: str) -> set:
    return {e.strip() for e in ENTITY.findall(text) if e.strip() not in ENTITY_STOP and len(e.strip()) > 2}


def classify(al: dict, bundles: dict, gold: dict = None) -> list:
    claims = {c["claim_id"]: c for c in al["claims"]}
    order = [c["claim_id"] for c in al["claims"]]
    gold_units = {u["bundle"]: u for u in (gold or {}).get("units", [])}
    imp_rank = {u["bundle"]: r for r, u in enumerate(sorted(al["units"], key=lambda u: -u["importance"]))}
    out = []

    def rec(state, unit=None, claim=None, **kw):
        out.append({"state": state, "unit": unit, "claim": claim} | kw)

    for u in al["units"]:
        b = bundles[u["bundle"]]
        ev = [{"start": e["start"], "end": e["end"], "sentence_ids": e["sentence_ids"]} for e in b["evidence"]]
        if not u["covered"]:
            g = gold_units.get(u["bundle"])
            if gold is not None:
                missing = bool(g and g["covered"])
            else:
                missing = imp_rank[u["bundle"]] < RULES["s_top"]
            rec("MISSING" if missing else "ADEQUATE", u["bundle"], None, near_claim=u["near_claim"], evidence=ev,
                importance=u["importance"], reason=None if missing else "low-value")
            continue
        parent = u["claim"]
        flagged = False
        g = gold_units.get(u["bundle"])
        g_rel = {(r["relation_type"], r["relation_value"]): r["attached_to"] for r in (g or {}).get("relations", [])}
        for r in u["relations"]:
            key = (r["relation_type"], r["relation_value"])
            if gold is not None:
                required = r["relation_type"] in RULES["required_relations_oracle"] and g is not None and g["covered"] and g_rel.get(key) is not None
            else:
                required = r["relation_type"] in RULES["required_relations_always"]
            at = r["attached_to"]
            if at is None and required:
                rec("UNDERSPECIFIED", u["bundle"], parent, relation_type=r["relation_type"], qualifier_value=r["relation_value"],
                    evidence=ev, importance=u["importance"])
                flagged = True
            elif at is not None and at != parent and claims[at]["support"] < RULES["tau_sup"] and parent is not None:
                rec("MISATTACHED", u["bundle"], parent, relation_type=r["relation_type"], qualifier_value=r["relation_value"],
                    old_parent=at, new_parent=parent, evidence=ev, importance=u["importance"])
                flagged = True
        if not flagged:
            rec("ADEQUATE", u["bundle"], parent, reason="adequate", importance=u["importance"])

    unit_rel = {u["bundle"]: u for u in al["units"]}
    for k, cid in enumerate(order):
        c = claims[cid]
        linked = [x for x in c["retrieved"] if x["linked"]]
        if not linked:
            if c["support"] < RULES["tau_uncertain"]:
                near = max(c["retrieved"], key=lambda x: x["cos"]) if c["retrieved"] else None
                repl = bundles[near["bundle"]]["proposition"] if near and near["cos"] >= RULES["replace_min_cos"] else ""
                rec("UNSUPPORTED", near["bundle"] if repl else None, cid, replacement=repl, support=c["support"])
            elif c["support"] < RULES["tau_sup"]:
                rec("UNCERTAIN", None, cid, reason="uncertain", support=c["support"])
            continue
        m = PRONOUN.match(c["text"])
        if m and k > 0:
            prev = " ".join(claims[x]["text"] for x in order[max(0, k - 2):k])
            cands = entities(prev)
            if len(cands) >= 2:
                best = max(linked, key=lambda x: x["score"])
                b = bundles[best["bundle"]]
                refs = [r["relation_value"] for r in b["relations"] if r["relation_type"] == "REFERENCE"]
                ents = refs or sorted(entities(b["proposition"]) & cands, key=lambda e: (-len(e), e))
                ents = [e for e in ents if e.lower() not in c["text"].lower()]
                if ents:
                    rec("AMBIGUOUS_REFERENCE", best["bundle"], cid, reference=m.group(0), resolved=ents[0],
                        candidates=sorted(cands))
    return out
