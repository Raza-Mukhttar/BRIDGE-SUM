# prompts/

Every LLM prompt, verbatim. Each `.txt` file holds a system prompt and a user template separated by `### SYSTEM` and
`### USER`; fields in braces are filled with `str.format`.

| File | Purpose |
| --- | --- |
| `extraction.txt` | Extraction of source facts (evidence bundles), one call per window. |
| `replace_claim.txt` | Replace-Claim realizer. |
| `attach_qualifier.txt` | Attach-Qualifier, and the new parent sentence of Rebind-Relation. |
| `dcr_critique.txt`, `dcr_refine.txt` | DCR critique and refine. |
| `dcr_refine_source.txt` | Refine prompt of DCR + source. |
| `dcr_sentence_edit.txt` | Sentence prompt of DCR + sentence edits. |
| `direct_refiner.txt` | Direct refiner. |
| `multi_round_cot_critic.txt`, `multi_round_cot_editor.txt` | Multi-Round CoT critic and editor. |
| `refeed.md` | Source of the ReFeed prompt and of its key-fact prompt. |
