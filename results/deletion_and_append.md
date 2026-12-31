# Deletion and addition controls

Controls per dataset (Table 7), single actions (Table 8) and the scores behind them, with SummaC over the first ten and over all sentences (Table 9). Command: `bash experiments/deletion_and_append.sh`.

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
