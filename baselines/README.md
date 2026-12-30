# baselines/

Refiners compared with Bridge-Sum on the same host summaries. GPU commands run as shards (`CL_SHARD=k/5`) and are followed
by `merge`. Configuration details: `docs/BASELINES.md`.

| File | Purpose |
| --- | --- |
| `dcr.py` | DCR: `default`; `bundles` (DCR + evidence), `budget` (DCR + more calls), `source` (DCR + source, with the DCR rerun on the same critiques and the stored critiques), `sentence_edits` (DCR + sentence edits; run after `source`); then `merge <mode> <hosts> <p>`. |
| `direct_refiner.py` | Direct refiner: `<qwen2.5-7b\|llama3.3-70b> <hosts> <p>`, then `merge <model> <hosts> <p>`; the 70B model needs two GPUs per process. |
| `refeed.py` | ReFeed with the released checkpoint: `run`, `merge-initial`, `resample`, `merge`. |
| `multi_round_cot.py` | Multi-Round CoT: `run`, `merge`. |
| `truncation.py` | The shared context-length rule and DCR's re-emission check. |
