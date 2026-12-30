# evaluation/

Metrics, statistics and diagnostics. Metric modules score `OUTPUTS/<p>/<system>.jsonl` and write
`OUTPUTS/<p>/<metric>_<system>.jsonl`; `--reuse SYSTEM ...` copies the scores of identical summaries.

| File | Purpose |
| --- | --- |
| `alignscore.py` | AlignScore per summary, with a per-sentence cache. |
| `summac.py` | SummaC-Conv per summary: `summac_all` over every sentence (reported) and `summac_conv` over the first ten. |
| `minicheck.py` | MiniCheck per summary (Table 2 only). |
| `scoring.py` | Shared command line, sharding and delta scoring of the metric modules. |
| `bootstrap.py` | Document-clustered paired bootstrap (2,000 resamples, seed 0): `<metric> <system A> <system B>`. |
| `retention.py` | Retention of supported host sentences: `run <p> <host> <systems>` (GPU), `report`, `by-op`; changed and lost counts. |
| `unsupported.py` | Unsupported sentences per summary (AlignScore below 0.5 against the source) and their paired differences. |
| `detector_agreement.py` | Table 14: the detector's decisions against AlignScore, and the share of error edits that delete. |
| `operation_stats.py` | Table 4: planned and accepted edits per type. |
| `locality.py` | Summaries edited and host sentences copied word for word. |
| `append_analysis.py` | AlignScore and position of appended and added facts; outputs changed by the controls. |
| `cost.py` | Table 18: LLM calls per summary. |
| `planted_errors.py` | Table 15: the test with removed qualifiers. |
