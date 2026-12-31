# bridgesum/

The Bridge-Sum method. Settings come from `configs/default.yaml`; a variant in `configs/variants/` overrides the keys it
lists.

| File | Purpose |
| --- | --- |
| `extraction.py` | Builds the evidence bundles of a dataset: `prepare`, `extract` (GPU), `build` (GPU), `merge`. |
| `bundles.py` | Bundle record, importance and confidence. |
| `alignment.py` | Aligns a host summary to the bundles (retrieval, linking, coverage, support): `align` (GPU), `merge`. |
| `defects.py` | The five defect rules over an alignment. |
| `salience.py` | Salience ranker for Add-Fact candidates (weights in `configs/salience.json`). |
| `planner.py` | Turns defects into at most four typed operations (priority order, one edit per sentence). |
| `operations/` | The local editor and the five operations. |
| `verifier.py` | The five admission checks, rollback, and the no-verifier switch. |
| `pipeline.py` | Runs Bridge-Sum or a variant on host summaries: `run` (GPU), `merge`. |
| `llm.py` | vLLM wrapper with call and GPU-time counters. |
| `minicheck.py` | MiniCheck-Flan-T5-Large checker used inside the method. |
| `io.py` | Paths (`BRIDGESUM_DATA`, `BRIDGESUM_OUTPUTS`, `BRIDGESUM_LOGS`), JSONL I/O, sharding (`CL_SHARD=k/n`), logging. |
| `text.py` | Sentence splitting and tokens. |

## Run

Inputs: the dataset sample in `data/splits/<p>.jsonl` (`python -m data.download all`) and, for alignment and refinement,
host summaries in `outputs/<p>/<host>.jsonl` (`hosts/`). `<hosts>` is a comma-separated list such as
`selfplan_qwen2.5-7b,cams_llama3.1-8b`.

```
python -m bridgesum.extraction prepare <p>
python -m bridgesum.extraction extract <p>
python -m bridgesum.extraction build <p>
python -m bridgesum.alignment align <hosts> <p>
python -m bridgesum.pipeline run <variant> <hosts> <p>
```

| Step | Writes |
| --- | --- |
| `prepare` | `data/processed/<p>.jsonl`: sentences and 400-word source windows. |
| `extract` | `data/evidence_bundles/raw/<p>.jsonl`: one extractor reply per window. |
| `build` | `data/evidence_bundles/<p>.jsonl`: the screened evidence bundles. |
| `align` | `data/alignments/<host>_<p>.jsonl`. |
| `run` | `outputs/<p>/<name>_<host>.jsonl` with plan, edits, check decisions and final summary; `<variant>` is `default` or a file name in `configs/variants/`, `<name>` its `name` (`bridgesum` for `default`). |

To spread a step over GPUs, run one process per shard with `CL_SHARD=k/n` and `CUDA_VISIBLE_DEVICES`, then join the shards:
`python -m bridgesum.extraction merge <p>` after `build`, `python -m bridgesum.alignment merge <hosts> <p>` and
`python -m bridgesum.pipeline merge <variant> <hosts> <p>`. `extract` needs no merge: `build` reads the replies of every
`extract` shard.
