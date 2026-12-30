# data/planted_errors/

The test with removed qualifiers (Table 15). The set becomes a partition in which every item is one document whose host
summary is the item summary.

| File | Purpose |
| --- | --- |
| `removed_qualifier_items.jsonl` | 893 items from held-out documents: 593 with one qualifier removed, 300 left correct. Scoring (`evaluation/planted_errors.py`) drops the 92 removed items whose qualifier still occurs in the item summary, which leaves the 501 of Table 15. |
| `build_removed_qualifier.py` | Builds those items with an independent extractor (`extract <p>`, GPU) and the partition `qv`, host `removed_qualifier` (`assemble`). |
