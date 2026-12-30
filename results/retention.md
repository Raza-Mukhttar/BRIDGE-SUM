# Retention, lost sentences and detection

Edit types with the retention of the sentences they change (Table 4), retention per dataset (Table 10), changed and lost sentences (Table 11, Figure 3) and the detector against AlignScore (Table 14).

## Table 4: the five edit types of Bridge-Sum

| Problem | Edit | Accepted per summary | Accepted (% of planned) | Supported sentences retained (%) |
| --- | --- | --- | --- | --- |
| Unsupported | Replace-Claim | 1.14 | 83.5 | 49.3 / 21.6 |
| Misattached | Rebind-Relation | 0.01 | 34.0 | 91.6 |
| Ambiguous-Reference | Resolve-Reference | 0.07 | 73.0 | 99.0 |
| Underspecified | Attach-Qualifier | 0.32 | 45.7 | 99.1 |
| Missing | Add-Fact | 1.03 | 59.2 | – |
| All |  | 2.57 | 65.3 |  |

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

## Table 14: share of host sentences that AlignScore judges supported, by the detector's decision

| Dataset | Match | Unclear | Flagged | Deleted (%) |
| --- | --- | --- | --- | --- |
| BillSum | 78.5 | 50.3 | 31.8 | 60.7 |
| ECTSum | 94.5 | 85.8 | 72.7 | 37.5 |
| Multi-LexSum | 85.6 | 70.4 | 61.3 | 45.3 |
| All 18 settings | 87.0 | 68.1 | 55.1 | 48.1 |
