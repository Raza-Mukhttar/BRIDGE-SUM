def prompt(sentence: str, rtype: str, value: str, evidence: str) -> str:
    return (f"Rewrite the sentence so that it also states the {rtype.lower()} qualifier below, attached to the claim it "
            f"qualifies. Keep every other word of the sentence unless grammar requires a change.\n\nSentence: {sentence}\n"
            f'Qualifier: "{value}"\nSource evidence: "{evidence}"')


def apply(doc, op: dict, bundles: dict):
    from . import replace_sentences
    return replace_sentences(doc, op, [("parent", "text")])
