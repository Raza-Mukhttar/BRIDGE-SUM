# baselines/

Refinement layers compared with Bridge-Sum on the same host summaries. GPU commands run as shards (`CL_SHARD=k/5`) and are
followed by `merge`. Configuration details: `docs/BASELINES.md`.

| File | Purpose |
| --- | --- |
| `dcr.py` | DCR: `default`, `bundles` (critique from the evidence bundles), `budget` (call allowance); `verify <default\|bundles>` passes DCR edits through Bridge-Sum's checks. |
| `refeed.py` | ReFeed with the released checkpoint: `run`, `merge-initial`, `resample`, `merge`. |
| `multi_round_cot.py` | Multi-Round CoT: `run`, `merge`; `--bundles` gives it Bridge-Sum's bundles. |
| `truncation.py` | The shared context-length rule and DCR's re-emission check. |
