SYSTEM = "You edit single sentences minimally. Reply with the rewritten sentence only."


def prompt(sentence: str, evidence: str) -> str:
    return ("The sentence below comes from a summary of a government report, but the source evidence does not support it "
            "as written. Rewrite it so that it states only what the evidence supports, on the same topic, as one sentence. "
            "If the evidence supports no version of it, reply DELETE.\n\n"
            f"Sentence: {sentence}\nEvidence: \"{evidence}\"")


def apply(doc, op: dict, bundles: dict):
    from . import replace_sentences
    return replace_sentences(doc, op, [("target", "text")])
