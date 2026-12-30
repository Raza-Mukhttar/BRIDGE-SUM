def realize_resolve(sentence: str, reference: str, resolved: str):
    rest = sentence[len(reference):] if sentence.lower().startswith(reference.lower()) else sentence
    ent = resolved.strip()
    if reference.lower() in ("its", "their"):
        ent = ent + "'s" if not ent.endswith("s") else ent + "'"
    return (ent[0].upper() + ent[1:] + rest) if rest != sentence else sentence


def apply(doc, op: dict, bundles: dict):
    from . import replace_sentences
    return replace_sentences(doc, op, [("parent", "text")])
