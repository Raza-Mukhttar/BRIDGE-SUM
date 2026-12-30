## Table 2: the refiners from the literature and Bridge-Sum on all five datasets

| Dataset | System | AS | Δ | SC | Δ | MC | Δ | W |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| GovReport | Host | 87.6 |  | 57.8 |  | 95.9 |  | 419 |
|  | DCR | 88.6 | +1.0 | 58.3 | +0.5 | 97.0 | +1.1 | 413 |
|  | ReFeed | 88.3 | +0.7 | 59.6 | +1.8 | 95.5 | −0.4 | 525 |
|  | MR-CoT | 87.3 | −0.3 | 59.4 | +1.6 | 95.7 | −0.2 | 451 |
|  | Bridge-Sum | **89.1** | **+1.5** | **61.4** | **+3.6** | 97.4 | +1.5 | 436 |
| PubMed | Host | 75.7 |  | 53.2 |  | 88.6 |  | 330 |
|  | DCR | 77.3 | +1.6 | 54.1 | +0.9 | 90.7 | +2.1 | 321 |
|  | ReFeed | 77.6 | +1.9 | 57.5 | +4.3 | 90.0 | +1.4 | 369 |
|  | MR-CoT | 76.5 | +0.8 | 55.7 | +2.5 | 89.0 | +0.4 | 359 |
|  | Bridge-Sum | **79.2** | **+3.5** | **60.6** | **+7.4** | 92.4 | +3.8 | 345 |
| BillSum | Host | 68.7 |  | 39.2 |  | 81.9 |  | 297 |
|  | DCR | 71.2 | +2.5 | 40.1 | +0.9 | 86.1 | +4.2 | 289 |
|  | ReFeed | 70.9 | +2.2 | 41.9 | +2.7 | 84.0 | +2.1 | 339 |
|  | MR-CoT | 70.2 | +1.5 | 41.8 | +2.6 | 83.2 | +1.3 | 314 |
|  | Bridge-Sum | **73.0** | **+4.3** | **44.4** | **+5.2** | 89.0 | +7.1 | 311 |
| ECTSum | Host | 88.6 |  | 49.7 |  | 94.6 |  | 343 |
|  | DCR | 89.8 | +1.2 | 50.3 | +0.6 | 96.0 | +1.4 | 338 |
|  | ReFeed | 87.7 | −0.9 | 49.1 | −0.6 | 90.9 | −3.7 | 396 |
|  | MR-CoT | 88.7 | +0.1 | 51.8 | +2.1 | 94.9 | +0.3 | 367 |
|  | Bridge-Sum | **91.0** | **+2.4** | **55.9** | **+6.2** | 97.1 | +2.5 | 357 |
| Multi-LexSum | Host | 75.2 |  | 45.4 |  | 83.2 |  | 342 |
|  | DCR | 76.6 | +1.4 | 46.3 | +0.9 | 85.6 | +2.4 | 329 |
|  | ReFeed | 73.6 | −1.6 | 44.9 | −0.5 | 82.4 | −0.8 | 300 |
|  | MR-CoT | 75.3 | +0.1 | 46.1 | +0.7 | 83.4 | +0.2 | 353 |
|  | Bridge-Sum | **78.0** | **+2.8** | **49.9** | **+4.5** | 88.6 | +5.4 | 342 |
| All (30) | Host | 79.2 |  | 49.1 |  | 88.8 |  | 347 |
|  | DCR | 80.7 | +1.5 | 49.8 | +0.7 | 91.1 | +2.3 | 338 |
|  | ReFeed | 79.6 | +0.4 | 50.6 | +1.5 | 88.6 | −0.2 | 386 |
|  | MR-CoT | 79.6 | +0.4 | 51.0 | +1.9 | 89.3 | +0.5 | 369 |
|  | Bridge-Sum | **82.0** | **+2.8** | **54.4** | **+5.3** | 92.9 | +4.1 | 358 |

## Table 3: main results on the 18 held-out settings

| Configuration | Gain AS | Gain SC | Ret. | Chan. | Lost | Unsup. | Words | BS minus: AlignScore | BS minus: SummaC | BS minus: Retention |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Host summary | – | – | 100.0 | – | – | 2.05 | 328 | +3.1 [3.0, 3.3] | +5.3 [5.1, 5.5] | – |
| DCR | +1.7 | +0.8 | 91.1 | 1.96 | 0.84 | – | 319 | +1.4 [1.3, 1.6] | +4.5 [4.3, 4.8] | +4.7 [4.3, 5.2] |
| ReFeed | −0.1 | +0.6 | 64.6 | 6.05 | 3.52 | +1.1* | 345 | +3.2 [2.8, 3.6] | +4.8 [4.4, 5.2] | – |
| Multi-Round CoT | +0.6 | +1.8 | 97.1 | 0.49 | 0.18 | 2.12 | 345 | +2.5 [2.3, 2.8] | +3.5 [3.2, 3.8] | −1.3 |
| DCR + evidence | +2.2 | +1.0 | 87.4 | 2.20 | 1.19 | ≈1.66 | 311 | +0.9 | +4.3 [4.0, 4.5] | +8.4 [7.9, 8.9] |
| DCR + more calls | +2.4 | +1.0 | 91.3 | 1.85 | 0.85 | ≈1.66 | 318 | +0.8 [0.6, 0.9] | +4.3 [4.1, 4.5] | +4.5 [4.1, 4.9] |
| DCR + source | +2.5 | +2.6 | 91.1 | – | – | – | 386 | +0.6 [0.4, 0.9] | +2.7 [2.4, 3.0] | +4.8 [4.3, 5.2] |
| DCR + sentence edits | +2.5 | +1.4 | 92.2 | 1.72 | 0.74 | 1.63 | 318 | +0.7 [0.5, 0.9] | +3.9 [3.6, 4.1] | +3.6 [3.3, 3.9] |
| Direct refiner | +1.8 | +2.4 | 94.3 | 1.42 | 0.51 | 1.80 | 346 | +1.4 [1.2, 1.6] | +2.9 [2.6, 3.2] | +1.5 [1.1, 1.9] |
| Bridge-Sum | +3.1 | +5.3 | 95.8 | 0.98 | 0.39 | 1.71 | 337 | – | – | – |
| Deletion-only | +0.9 | +0.4 | 97.7 | – | – | 1.78 | 315 | +2.2 [2.1, 2.4] | +4.9 [4.7, 5.2] | −1.9 [−2.0, −1.7] |
| Host + append | +1.2 | +4.1 | 100.0 | – | – | – | 348 | +2.0 [1.8, 2.1] | +1.2 [1.0, 1.4] | – |
| DCR + append | +3.2 | +5.9 | 91.2 | – | – | – | 346 | −0.1 [−0.2, 0.1] | −0.6 [−0.8, −0.3] | +4.6 [4.2, 5.0] |

## Table 4: the five edit types of Bridge-Sum

| Problem | Edit | Accepted per summary | Accepted (% of planned) | Supported sentences retained (%) |
| --- | --- | --- | --- | --- |
| Unsupported | Replace-Claim | 1.14 | 83.5 | 49.3 / 21.6 |
| Misattached | Rebind-Relation | 0.01 | 34.0 | 91.6 |
| Ambiguous-Reference | Resolve-Reference | 0.07 | 73.0 | 99.0 |
| Underspecified | Attach-Qualifier | 0.32 | 45.7 | 99.1 |
| Missing | Add-Fact | 1.03 | 59.2 | – |
| All |  | 2.57 | 65.3 |  |

## Table 6: results per dataset

|  | Host | DCR | ReFeed | Multi-Round CoT | Bridge-Sum |
| --- | --- | --- | --- | --- | --- |
| *AlignScore: Bridge-Sum minus this system* |  |  |  |  |  |
| GovReport | +1.4 [1.2, 1.6] | +0.5 [0.3, 0.7] | +0.8 [0.4, 1.2] | +1.7 [1.5, 1.9] | – |
| PubMed | +3.5 [3.3, 3.8] | +1.9 [1.6, 2.2] | +1.7 [1.0, 2.3] | +2.7 [2.3, 3.2] | – |
| BillSum | +4.3 [3.9, 4.7] | +1.8 [1.3, 2.2] | +2.1 [1.2, 3.0] | +2.7 [2.2, 3.3] | – |
| ECTSum | +2.3 [2.1, 2.5] | +1.2 [1.0, 1.4] | +3.2 [2.6, 3.8] | +2.2 [1.9, 2.5] | – |
| Multi-LexSum | +2.8 [2.6, 3.0] | +1.4 [1.1, 1.6] | +4.4 [3.9, 4.9] | +2.7 [2.4, 3.0] | – |
| *Retention in %* |  |  |  |  |  |
| GovReport | 100.0 | 95.8 | 70.7 | 98.0 | 98.5 |
| PubMed | 100.0 | 92.3 | 60.8 | 97.0 | 97.0 |
| BillSum | 100.0 | 92.9 | 63.5 | 96.3 | 97.1 |
| ECTSum | 100.0 | 93.9 | 58.3 | 97.5 | 96.6 |
| Multi-LexSum | 100.0 | 86.5 | 71.9 | 97.5 | 93.8 |
| All (30) | 100.0 | 92.3 | 65.1 | 97.3 | 96.6 |

## Table 7: controls on each held-out dataset (minus Bridge-Sum)

| Minus Bridge-Sum | BillSum AlignScore | BillSum SummaC | ECTSum AlignScore | ECTSum SummaC | Multi-LexSum AlignScore | Multi-LexSum SummaC |
| --- | --- | --- | --- | --- | --- | --- |
| Host summary | −4.3 | −5.2 | −2.3 | −6.2 | −2.8 | −4.5 |
| Deletion-only | −2.8 | −4.7 | −1.9 | −5.9 | −2.0 | −4.2 |
| Host + append | −2.6 | −1.1 | −1.5 | −1.3 | −1.8 | −1.1 |
| DCR | −1.8 | −4.3 | −1.2 | −5.6 | −1.4 | −3.7 |
| DCR + append | +0.2† | +0.4 | −0.2 | +0.0† | +0.2† | +1.3 |

## Table 8: effect of a single action on the 18 held-out settings

| Action | Align | SummaC | Ret. | Words |
| --- | --- | --- | --- | --- |
| *Only delete sentences* |  |  |  |  |
| from host summary | +0.9 | +0.4 | 97.7 | 315 |
| *Only add source facts* |  |  |  |  |
| to host summary | +1.2 | +4.1 | 100.0 | 348 |
| to DCR output | +1.5 | +5.1 | 91.2 | 346 |
| to Bridge-Sum, no facts | +1.1 | +3.8 | 95.8 | 338 |

## Table 9: scores on the 18 held-out settings

| System | SummaC first 10 | SummaC all | Align | Ret. |
| --- | --- | --- | --- | --- |
| Host summary | 45.5 | 44.8 | 77.5 | 100.0 |
| DCR | 46.2 | 45.5 | 79.2 | 91.1 |
| Bridge-Sum | 51.0 | 50.1 | 80.6 | 95.8 |
| Deletion-only | 45.8 | 45.1 | 78.4 | 97.7 |
| *With appended source facts* |  |  |  |  |
| Host | 47.1 | 48.9 | 78.7 | 100.0 |
| DCR | 48.2 | 50.6 | 80.7 | 91.2 |
| DCR + evidence | 48.7 | 51.8 | 81.5 | 87.8 |
| DCR + more calls | 48.3 | 50.9 | 81.3 | 91.5 |
| Bridge-Sum, no facts | 48.8 | 50.2 | 80.7 | 95.8 |
| *Without appended source facts* |  |  |  |  |
| Bridge-Sum, no facts | 47.1 | 46.4 | 79.7 | 95.8 |

## Table 10: retention on each held-out dataset

| Bridge-Sum minus | BillSum | ECTSum | Multi-LexSum | All 18 settings |
| --- | --- | --- | --- | --- |
| DCR | +4.2 | +2.7 | +7.3 | +4.7 [4.3, 5.2] |
| DCR + evidence | +6.0 [5.2, 6.8] | +5.1 [4.6, 5.6] | +13.9 [12.9, 14.9] | +8.4 [7.9, 8.9] |
| DCR + more calls | +2.8 [2.2, 3.5] | +2.7 [2.3, 3.2] | +7.8 [7.0, 8.6] | +4.5 [4.1, 4.9] |
| DCR + source | +4.2 [3.4, 5.0] | +1.8 [1.4, 2.2] | +8.3 [7.5, 9.1] | +4.8 [4.3, 5.2] |
| DCR + sentence edits | +2.5 [2.0, 3.0] | +3.0 [2.6, 3.4] | +5.4 [4.7, 6.1] | +3.6 [3.3, 3.9] |
| DCR + append | +3.9 [3.2, 4.6] | +2.6 [2.2, 3.0] | +7.3 [6.5, 8.1] | +4.6 [4.2, 5.0] |
| Direct refiner | +2.5 [1.8, 3.2] | −0.5 [−0.9, −0.0] | +2.6 [1.9, 3.3] | +1.5 [1.1, 1.9] |
| Deletion-only | −0.8 | −1.6 | −3.1 | −1.9 [−2.0, −1.7] |
| Bridge-Sum, retention in % | 97.1 | 96.6 | 93.8 | 95.8 |
| DCR, retention in % | 92.9 | 93.9 | 86.5 | 91.1 |
| ReFeed, retention in % | 63.5 | 58.3 | 71.9 | 64.6 |
| Multi-Round CoT, retention in % | 96.3 | 97.5 | 97.5 | 97.1 |

## Table 11: supported host sentences per summary that a refiner changes and loses

| Refiner | Changed | Lost | Survival (approx.) | Ret. |
| --- | --- | --- | --- | --- |
| Multi-Round CoT | 0.49 | 0.18 | 63 | 97.1 |
| Bridge-Sum | 0.98 | 0.39 | 60 | 95.8 |
| Direct refiner | 1.42 | 0.51 | 64 | 94.3 |
| DCR + sentence edits | 1.72 | 0.74 | 57 | 92.2 |
| DCR + more calls | 1.85 | 0.85 | 54 | 91.3 |
| DCR | 1.96 | 0.84 | 57 | 91.1 |
| DCR + evidence | 2.20 | 1.19 | 46 | 87.4 |
| ReFeed | 6.05 | 3.52 | 42 | 64.6 |

## Table 12: consistency on each held-out dataset (Bridge-Sum minus)

| Bridge-Sum minus | BillSum | ECTSum | Multi-LexSum | All 18 settings |
| --- | --- | --- | --- | --- |
| *AlignScore* |  |  |  |  |
| DCR + more calls | +1.5 | +0.7 | +0.1† | +0.8 [0.6, 0.9] |
| DCR + source | +0.7 [0.1, 1.2] | +0.2 [−0.1, 0.4] | +1.1 [0.8, 1.4] | +0.6 [0.4, 0.9] |
| DCR + sentence edits | +0.9 [0.5, 1.3] | +0.8 [0.6, 1.0] | +0.3 [0.1, 0.6] | +0.7 [0.5, 0.9] |
| Direct refiner | +1.4 [0.9, 1.9] | +0.8 [0.5, 1.1] | +2.0 [1.7, 2.2] | +1.4 [1.2, 1.6] |
| *SummaC* |  |  |  |  |
| DCR + evidence | +3.9 [3.6, 4.3] | +5.5 [5.1, 5.9] | +3.4 [2.9, 3.9] | +4.3 [4.0, 4.5] |
| DCR + more calls | +4.2 [3.9, 4.6] | +5.4 [5.0, 5.9] | +3.2 [2.8, 3.7] | +4.3 [4.1, 4.5] |
| DCR + source | +2.6 [2.1, 3.1] | +2.6 [2.0, 3.2] | +2.9 [2.3, 3.4] | +2.7 [2.4, 3.0] |
| DCR + sentence edits | +3.8 [3.4, 4.2] | +5.3 [4.9, 5.7] | +2.5 [2.1, 3.0] | +3.9 [3.6, 4.1] |
| Direct refiner | +2.5 [2.0, 3.0] | +2.6 [1.9, 3.3] | +3.6 [3.1, 4.1] | +2.9 [2.6, 3.2] |

## Table 13: variants of Bridge-Sum on the 18 held-out settings (variant minus Bridge-Sum)

| Variant | AlignScore | SummaC | Ret. | Words |
| --- | --- | --- | --- | --- |
| None (Bridge-Sum) | – | – | 95.8 | 337 |
| No added facts | −1.0 | −3.7 [−3.9, −3.5] | 95.8 | 320 |
| No error edits | −1.2 | +0.7 [0.5, 0.9] | – | 362 |
| No qualifier edits | +0.4 [0.4, 0.5] | +1.3 [1.2, 1.4] | – | 341 |
| Two edit types | +0.5 [0.5, 0.6] | +1.4 [1.3, 1.5] | 95.9 | 342 |
| No checks | +0.5 | +2.2 [2.0, 2.3] | 95.0 | 357 |
| Random priority | −0.4 [−0.6, −0.3] | +1.4 [1.2, 1.7] | 98.7 | 365 |
| Up to two edits | −1.2 [−1.2, −1.1] | −2.7 [−2.9, −2.6] | – | 326 |
| Up to six edits | +0.8 [0.7, 1.0] | +2.5 [2.4, 2.7] | – | 350 |

## Table 14: share of host sentences that AlignScore judges supported, by the detector's decision

| Dataset | Match | Unclear | Flagged | Deleted (%) |
| --- | --- | --- | --- | --- |
| BillSum | 78.5 | 50.3 | 31.8 | 60.7 |
| ECTSum | 94.5 | 85.8 | 72.7 | 37.5 |
| Multi-LexSum | 85.6 | 70.4 | 61.3 | 45.3 |
| All 18 settings | 87.0 | 68.1 | 55.1 | 48.1 |

## Table 15: restoring removed qualifiers, in % of the test items

| Refiner | Right sent. (501) | Anywhere (501) | Sent. gone (501) | Correct unchanged (300) |
| --- | --- | --- | --- | --- |
| DCR | 2.6 | 3.4 | 6.2 | 94.0 |
| ReFeed | 1.8 | 6.4 | 41.3 | 60.0 |
| Multi-Round CoT | 18.2 | 31.9 | 31.7 | 71.0 |
| Bridge-Sum | 1.6 | 9.2 | 4.4 | 95.7 |

## Table 16: six settings whose host summaries were written by Llama-3.3-70B

| System | AlignScore | SummaC | Ret. | Words |
| --- | --- | --- | --- | --- |
| Host summary | 77.6 | 41.4 | 100.0 | 340 |
| DCR (7B) | 79.3 | 42.4 | 90.9 | 328 |
| Direct refiner (7B) | 79.3 | 44.3 | 94.5 | 362 |
| Direct refiner (70B) | 80.3 | 44.0 | 92.7 | 327 |
| Bridge-Sum (7B) | 80.9 | 47.8 | 96.0 | 354 |

## Table 17: ReFeed usable revisions and AlignScore on the summaries it revised

| Dataset | Usable (%) | Host | ReFeed | Bridge-S. |
| --- | --- | --- | --- | --- |
| GovReport | 93.2 | 87.6 | 88.3 | 89.0 |
| PubMed | 99.5 | 75.7 | 77.6 | 79.2 |
| BillSum | 99.6 | 68.6 | 70.9 | 72.9 |
| ECTSum | 99.9 | 88.6 | 87.6 | 90.9 |
| Multi-LexSum | 66.1 | 75.0 | 72.6 | 77.7 |

## Table 18: LLM calls per summary on the held-out datasets

| Dataset | DCR | ReFeed | MR-CoT | Bridge-Sum editing | Bridge-Sum total |
| --- | --- | --- | --- | --- | --- |
| BillSum | 3.4 | 2.0 | 3.2 | 1.9 | 8.9 |
| ECTSum | 2.7 | 2.0 | 4.7 | 1.6 | 15.6 |
| Multi-LexSum | 5.5 | 2.4 | 3.0 | 2.8 | 46.1 |
| Mean | 3.9 | 2.1 | 3.7 | 2.1 | 23.5 |

## Numbers in the text

| Where | Value |
| --- | --- |
| Sec. 6.1 / App. B: settings (of 30) where Bridge-Sum has the highest AlignScore | 27 |
| App. B: settings where another refiner is best on AlignScore | ReFeed 2, MR-CoT 1 |
| Sec. 6.1 / App. B: settings (of 30) where Bridge-Sum has the highest SummaC | 27 |
| App. B: settings where another refiner is best on SummaC | ReFeed 2, MR-CoT 1 |
| App. B: settings that are the same for both scores | 2 |
| App. B: mean relative length change of Bridge-Sum (%) | +3.8 |
| Sec. 6.1: paired gains over 30 settings, AlignScore | +2.9 [2.8, 3.0] |
| Sec. 6.1: paired gains over 30 settings, SummaC | +5.4 [5.2, 5.6] |
| Sec. 6.1: retention over 30 settings, Bridge-Sum / Multi-Round CoT | 96.6 / 97.3 |
| Sec. 6.1: edits per summary; Replace-Claim; Add-Fact | 2.57; 1.14; 1.03 |
| Sec. 6.1 / 6.4: share of accepted Replace-Claim edits that delete (%) | 48.1 |
| Sec. 6.4: flagged sentences judged supported (%) | 55.1 |
| Sec. 6.1: Bridge-Sum gain, held-out (AlignScore, SummaC) | +3.1, +5.3 |
| Sec. 6.1: DCR gain, held-out (AlignScore, SummaC) | +1.7, +0.8 |
| Sec. 6.2: AlignScore gains of the four strengthened versions of DCR | 2.2 to 2.5 |
| Sec. 6.2: SummaC gains of DCR + source, direct refiner, Multi-Round CoT | 2.6, 2.4, 1.8 |
| Sec. 6.2: appending raises AlignScore by / SummaC by | 1.1 to 1.5 / 3.8 to 5.1 |
| Sec. 6.2: mean AlignScore of the host summaries | 77.5 |
| Sec. 6.2: DCR behind Bridge-Sum (AlignScore, SummaC) | 1.4, 4.5 |
| Sec. 6.2: Bridge-Sum minus DCR + append, AlignScore / SummaC | −0.1 [−0.2, 0.1] / +0.6 [0.3, 0.8] (DCR + append higher) |
| Sec. 6.2 / 5.2: words, DCR + append / Bridge-Sum / longer variant | 346 / 337 / 350 |
| Sec. 6.2: longer variant minus DCR + append, SummaC / AlignScore / retention | +0.6 / +0.2 / +0.0 |
| Sec. 6.2: extra words of the two strengthened versions with added facts | 7 and 9 |
| Sec. 6.2: Bridge-Sum without added facts, paired gains (AlignScore, SummaC) | 2.2, 1.6 |
| Sec. 6.2: SummaC first 10, DCR + append vs Bridge-Sum | 48.2 vs 51.0; paired −2.8 |
| Sec. 6.2: SummaC all sentences, DCR + append vs Bridge-Sum | 50.6 vs 50.1 |
| Sec. 6.2: AlignScore of a sentence appended to DCR (BillSum / ECTSum / Multi-LexSum) | 89.5 / 97.7 / 90.8 |
| App. C: AlignScore of a sentence added by Add-Fact (BillSum / ECTSum / Multi-LexSum) | 89.1 / 97.7 / 89.3 |
| App. C: extended summaries no longer than Bridge-Sum, DCR + append minus Bridge-Sum AlignScore | +1.0 / +0.1 / +1.6 |
| App. C: appended facts within the first ten sentences / Add-Fact insertions within the first ten (%) | 31.5 / 83.7 |
| App. A: Deletion-only changes / DCR + append extends | 1,941 / 3,587 of 5,400 |
| App. C: DCR + evidence + append: appended words, words, minus Bridge-Sum AlignScore / SummaC, retention gap | 33.2, 344, +0.8 / +1.7, +8.0 [7.5, 8.6] |
| App. C: DCR + more calls + append: appended words, words, minus Bridge-Sum AlignScore / SummaC, retention gap | 28.2, 346, +0.7 / +0.9, +4.3 [3.9, 4.7] |
| App. C: same facts, Bridge-Sum, no facts + evidence facts minus DCR + evidence + append: AlignScore, SummaC, retention | −0.1, +0.3, +8.0 [7.5, 8.6] |
| App. C: same facts, Bridge-Sum, no facts + more-calls facts minus DCR + more calls + append: AlignScore, SummaC, retention | −0.2, +0.4, +4.3 [3.9, 4.7] |
| App. C: Table 8 caption, words of Bridge-Sum, no facts | 320 |
| App. C: Table 8 caption, retention change from appending (DCR, Bridge-Sum) | +0.1, +0.0 |
| Sec. 6.3: Bridge-Sum minus DCR + append, retention | +4.6 [4.2, 5.0] |
| Sec. 6.3: retention gap to DCR and its four strengthened versions | 3.6 to 8.4 |
| Sec. 6.3: DCR + sentence edits minus DCR, retention | +1.1 [0.8, 1.4] |
| Sec. 6.3: DCR minus DCR + evidence, retention | +3.6 [3.2, 4.1] |
| Sec. 6.3: supported sentences per host summary | 10.1 |
| Sec. 6.3 / App. D: summaries edited over 30 settings (DCR, ReFeed, MR-CoT, Bridge-Sum) | 80.9, 88.0, 47.0, 97.6 |
| App. D: host sentences copied word for word (DCR, ReFeed, MR-CoT, Bridge-Sum) | 78.5, 37.0, 91.6, 87.9 |
| Sec. 6.3: Bridge-Sum minus direct refiner, retention, all / ECTSum | +1.5 / +0.5 [0.0, 0.9] (direct higher) |
| Sec. 6.3: ReFeed retention | 64.6 |
| App. D (Table 10 caption): summaries with at least one supported host sentence, over which retention is averaged | 5,355 / 5,355 / 5,355 / 5,355 of 5,400 |
| App. D (Table 11 caption): retention of changed sentences only, Bridge-Sum / DCR | 62.3 / 58.3 |
| Sec. 6.4: survival DCR / Bridge-Sum / DCR + evidence / ReFeed (%) | 57 / 60 / 46 / 42 |
| Sec. 6.4: unsupported per summary, host / Bridge-Sum; reduction; relative | 2.05 / 1.71; 0.34 [0.32, 0.37]; 17% |
| Sec. 6.4: reduction by the deletions alone | 0.27 |
| Sec. 6.4 / App. D: Bridge-Sum minus DCR + evidence, unsupported | 0.04 [0.01, 0.08] |
| Sec. 6.4 / App. D: Bridge-Sum minus DCR + more calls, unsupported | 0.05 [0.02, 0.08] |
| Sec. 6.4 / App. D: Bridge-Sum minus DCR + sentence edits, unsupported | 0.08 [0.05, 0.10] |
| Sec. 6.4 / App. D: direct refiner minus Bridge-Sum, unsupported | 0.09 [0.07, 0.12] |
| App. D: Multi-Round CoT / ReFeed minus host, unsupported | 0.07 / 1.1 |
| App. D: reduction at thresholds 0.3 / 0.7 | 0.22 / 0.47 |
| App. D: unsupported host sentences removed / new unsupported sentences introduced | 0.55 / 0.20 |
| Sec. 6.4: DCR + sentence edits closes / of the DCR retention gap | 1.1 / 4.7 |
| Sec. 6.4: sentences flagged per summary, DCR / Bridge-Sum | 3.0 / 1.5 |
| App. A (Table 4 caption): flagged per summary; Replace-Claim planned per summary | 1.48; 1.36 |
| Sec. 7: variants (no qualifier edits, no checks, two edit types) minus Bridge-Sum, AlignScore / SummaC | 0.4 to 0.5 / 1.3 to 2.2 |
| Sec. 7: retention without the checks, lower by | 0.8 |
| App. E: two edit types, flagged edits / added facts per summary (Bridge-Sum added facts) | 1.14 / 1.52 (1.03) |
| App. E: random priority, retention | 98.7 |
| Sec. 7 / App. E: removed qualifiers restored in the right sentence, Bridge-Sum / MR-CoT; MR-CoT correct unchanged | 1.6 / 18.2; 71.0 (of 501 removed) |
| App. E: 70B hosts, Bridge-Sum minus direct refiner (7B): AlignScore, SummaC, retention | 1.6, 3.4, 1.6 |
| App. E: 70B hosts, Bridge-Sum minus direct refiner (70B): AlignScore, SummaC, retention | +0.7 [0.4, 1.0], +3.8 [3.4, 4.2], +3.3 [2.7, 3.9] |
| Sec. 7 / App. E: 70B hosts, Bridge-Sum minus direct refiner (70B), unsupported | 0.05 [0.01, 0.10] |
| App. E: 70B hosts, Multi-LexSum, Bridge-Sum minus direct refiner (70B), AlignScore | +0.3 [−0.2, 0.8] |
| App. E: words, DCR + source / DCR rerun | 386 / 319 |
| App. E: DCR rerun retention; DCR + source minus DCR rerun, retention | 91.0; +0.1 [−0.3, 0.3] |
| App. E (Table 12 caption): Bridge-Sum minus DCR + evidence, AlignScore per dataset | 0.5 to 1.1 |
| App. F: ReFeed unusable on Multi-LexSum / empty | 611 of 1800 / 600 |
| App. F: Bridge-Sum minus ReFeed on revised held-out summaries, AlignScore / SummaC | 3.5 / 4.9 |
| App. F: Bridge-Sum minus ReFeed over all held-out summaries, AlignScore / SummaC | 3.2 / 4.8 |
| App. F: Multi-LexSum documents cut, ReFeed / Multi-Round CoT / direct refiner | 57 / 46 / 46 |
| App. F: DCR + source, Multi-LexSum documents that fit / held-out documents that fit | 245 / 845 |
| App. F: largest change of the Bridge-Sum minus DCR + source differences on those documents | 0.53 |
| App. G: Bridge-Sum calls per summary with extraction shared among six summaries | 5.7 |
| App. G: DCR + more calls, calls used (BillSum, ECTSum, Multi-LexSum) of allowed | 5.7 of 9, 8.2 of 16, 21.0 of 46 |
| App. G: DCR + sentence edits, calls per summary | 6.0 |
| Sec. 3: refined summaries with more than ten sentences (%), lowest / highest | 49 (ReFeed) / 80 (Random priority) |
| Sec. 5.3: held-out summaries / mean host length in words | 5400 / 328 |
