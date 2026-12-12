# bridgesum/operations/

| File | Purpose |
| --- | --- |
| `__init__.py` | Local editor: summary as sentences, `apply_op`, snapshot and undo. |
| `replace_claim.py` | Replace-Claim: rewrite a sentence from its evidence, or delete it. |
| `add_fact.py` | Add-Fact: insert the bundle proposition word for word after the nearest sentence (no LLM call). |
| `attach_qualifier.py` | Attach-Qualifier: rewrite the parent sentence with the missing qualifier. |
| `rebind_relation.py` | Rebind-Relation: remove the qualifier from the wrong sentence and attach it to the right one. |
| `resolve_reference.py` | Resolve-Reference: replace an ambiguous leading reference by its entity (template, no LLM call). |
