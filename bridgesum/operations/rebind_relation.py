import re

def realize_detach(sentence: str, value: str):
    k = sentence.lower().find(value.lower())
    if k < 0:
        return None
    s = sentence[:k] + sentence[k + len(value):]
    s = re.sub(r"\s+([,.;])", r"\1", re.sub(r"\s{2,}", " ", s))
    s = re.sub(r",\s*,", ",", s).replace("()", "").strip()
    return s if len(s.split()) >= 4 else None


def apply(doc, op: dict, bundles: dict):
    from . import replace_sentences
    return replace_sentences(doc, op, [("old_parent", "text_old"), ("new_parent", "text_new")])
