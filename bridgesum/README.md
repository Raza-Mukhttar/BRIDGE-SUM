# bridgesum/

The Bridge-Sum method. Settings come from `configs/default.yaml`; a variant in `configs/variants/` overrides the keys it lists.

| File | Purpose |
| --- | --- |
| `extraction.py` | Builds the evidence bundles of a dataset: `prepare`, `extract` (GPU, sharded), `build`, `merge`. |
| `bundles.py` | Bundle record, importance and confidence; filtering for the screening-0.9 and 15-window variants. |
| `alignment.py` | Aligns a host summary to the bundles (retrieval, linking, coverage, support): `align` (GPU, sharded), `merge`. |
| `defects.py` | The five defect rules over an alignment. |
| `salience.py` | Salience ranker for Add-Fact candidates; `fit` trains it on GovReport train. |
| `planner.py` | Turns defects into at most four typed operations (priority order, one edit per sentence). |
| `operations/` | The local editor and the five operations. |
| `verifier.py` | The five admission checks, rollback, and the no-verifier, random-execution and full-document-veto switches. |
| `pipeline.py` | Runs Bridge-Sum or a variant on host summaries: `run <variant> <hosts> <p>` (GPU, sharded), `merge`, `derive`. |
| `llm.py` | vLLM wrapper with call and GPU-second counters. |
| `minicheck.py` | MiniCheck-Flan-T5-Large checker used inside the method. |
| `io.py` | Paths (`BRIDGESUM_DATA`, `BRIDGESUM_OUTPUTS`), JSONL I/O, sharding (`CL_SHARD=k/n`), logging. |
| `text.py` | Sentence splitting and tokens. |
