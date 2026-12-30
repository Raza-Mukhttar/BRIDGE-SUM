# Variants of Bridge-Sum

Difference from Bridge-Sum, retention and length of each variant (Table 13). The two edit-cap rows come from `experiments/sensitivity.sh`, the others from `experiments/ablations.sh`.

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
