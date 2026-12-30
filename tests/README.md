# tests/

`python -m pytest`. Replay tests run when `BRIDGESUM_DATA` and `BRIDGESUM_OUTPUTS` point to the released data (with the
downloaded sources) and outputs; the control test also needs `REFERENCE_OUTPUTS`, the end-to-end test a GPU and
`BRIDGESUM_E2E=1`.

| File | Purpose |
| --- | --- |
| `conftest.py` | Import path and the skip marker for replay tests. |
| `test_operations.py` | Local editor round trip and the edit operations. |
| `test_defects.py` | The five defect rules. |
| `test_planner.py` | Planner rules; replay of the released plans. |
| `test_verifier.py` | Check thresholds; replay of every released verifier decision. |
| `test_bootstrap.py` | Headline intervals from the released score files. |
| `test_controls.py` | The CPU controls rebuild byte-identically. |
| `test_end_to_end.py` | One shard through the full pipeline reproduces the released summaries. |
