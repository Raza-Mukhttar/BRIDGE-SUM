# data/planted_errors/

Builds the test with removed qualifiers: short summaries of held-out documents in which one qualifier has been removed
from a sentence, or left in place. A refiner passes an item if it puts the qualifier back into that sentence, and keeps
the correct items unchanged.

| File | Purpose |
| --- | --- |
| `build_removed_qualifier.py` | `extract <p>` (GPU) and `assemble`. |

## How the items are generated

1. **Documents.** 100 documents are drawn (seed 0) from each held-out dataset (BillSum, ECTSum, Multi-LexSum), with at
   most 10 source windows per document.
2. **Qualifiers** (`extract <p>`). An extractor independent of Bridge-Sum, Mistral-Small-24B-Instruct AWQ (greedy), finds
   up to 3 sentences per window that contain a SCOPE, UNCERTAINTY, TEMPORAL or COMPARATOR qualifier. For each it returns
   the sentence, the qualifier phrase and the sentence without the qualifier. A candidate is kept only if the sentence
   occurs in the source and has 8–60 words, the qualifier (1–15 words) occurs in it and not in the shortened sentence, at
   least 90% of the shortened sentence's tokens come from the original, and the shortened sentence has 50–100% of its
   words.
3. **Items** (`assemble`). Per document, up to two target sentences with different qualifier types are chosen. Each
   item summary is the target sentence plus three other sentences of the same document (candidates from other windows,
   else evenly spaced source sentences of 10–40 words), in source order. For the first target, two items are made: one
   with the qualifier removed (REMOVED) and one left correct (CLEAN); the second target gives one REMOVED item.
4. **Partition.** The items become the partition `qv` with the host `removed_qualifier`: every item is one document whose
   host summary is the item summary, so every refiner runs on it unchanged.

`assemble` writes the items to `data/planted/removed_qualifier/items.jsonl` and the partition files next to them. The
paper's run gave 893 items, 593 REMOVED and 300 CLEAN. Scoring (`evaluation/planted_errors.py`) drops the REMOVED items
whose qualifier still occurs elsewhere in the item summary (92 in the paper's run), which left 501.

## Run

Needs the processed held-out datasets and their evidence bundles (`experiments/held_out_main.sh`).

```
python -m data.planted_errors.build_removed_qualifier extract <p>
python -m data.planted_errors.build_removed_qualifier assemble
```

`extract` can run as shards (`CL_SHARD=k/n`); `assemble` reads every shard and gives the same items either way.

`experiments/planted_errors.sh` runs both steps for the three held-out datasets, then Bridge-Sum, DCR, ReFeed and
Multi-Round CoT on the items, and scores them.
