# Strengthened DCR and the direct refiner

Consistency differences per dataset (Table 12); their levels, retention, counts and unsupported sentences are in Table 3 (held_out_main.md). Command: `bash experiments/dcr_configurations.sh`.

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
