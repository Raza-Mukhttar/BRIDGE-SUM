# Added facts

## AlignScore of added sentences (×100)

| | BillSum | ECTSum | Multi-LexSum |
| --- | --- | --- | --- |
| Sentence appended to DCR | 89.5 | 97.7 | 90.8 |
| Sentence added by Bridge-Sum's Add-Fact | 89.1 | 97.7 | 89.3 |
| Sentences appended per extended summary | 2.2 | 2.5 | 3.1 |
| DCR + append minus Bridge-Sum, AlignScore, extended summaries | +1.1 | +0.3 | +1.5 |
| DCR + append minus Bridge-Sum, AlignScore, extended summaries no longer than Bridge-Sum's | +1.0 | +0.1 | +1.6 |
| DCR + append minus Bridge-Sum, AlignScore, summaries left unchanged | -1.7 | -1.5 | -1.7 |

Sentence appended to DCR: (AlignScore(DCR + append) × sentences − AlignScore(DCR) × sentences) / appended sentences, on the summaries the append extended. Add-Fact sentences: sentence-level AlignScore from the scoring cache.

## Where added facts stand (SummaC sentences)

| Added facts | Within the first ten sentences |
| --- | --- |
| Appended to Bridge-Sum without its added facts | 31.5% |
| Inserted by Bridge-Sum's Add-Fact | 83.7% |

## Outputs the controls change

| Control | Changed outputs |
| --- | --- |
| Deletion-only | 1,941 of 5,400 |
| DCR + append | 3,587 of 5,400 |
