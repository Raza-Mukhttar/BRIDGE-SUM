# evaluation/

Metrics, statistics and diagnostics. The metric modules score `outputs/<p>/<system>.jsonl` and write
`outputs/<p>/<metric>_<system>.jsonl`. AlignScore keeps a per-sentence cache in `outputs/_alignscore_cache/<p>/<host>.json`,
shared by all systems of one host.

| File | Purpose |
| --- | --- |
| `alignscore.py` | AlignScore per summary (GPU). |
| `summac.py` | SummaC-Conv per summary (GPU): `summac_all` over every sentence (reported) and `summac_conv` over the first ten. |
| `minicheck.py` | MiniCheck per summary (GPU). |
| `scoring.py` | Shared command line, sharding and delta scoring of the metric modules. |
| `retention.py` | Retention of the supported host sentences (GPU for `run`); changed and lost sentences. |
| `bootstrap.py` | Document-clustered paired bootstrap (2,000 resamples, seed 0). |
| `unsupported.py` | Unsupported sentences per summary (AlignScore below 0.5 against the source) and their paired differences. |
| `detector_agreement.py` | Bridge-Sum's detector decisions against AlignScore, and the share of error edits that delete. |
| `operation_stats.py` | Planned and accepted edits per type. |
| `locality.py` | Summaries edited and host sentences copied word for word. |
| `append_analysis.py` | AlignScore and position of appended and added facts; outputs changed by the controls. |
| `cost.py` | LLM calls per summary. |
| `planted_errors.py` | Scores the refiners on the test with removed qualifiers. |

## Run

Score one system on one dataset; `--reuse` copies the scores of rows identical to an already scored system, and the host
summary itself is scored as system `<host>`:

```
python -m evaluation.minicheck <p> <system> [--reuse <system> ...]
python -m evaluation.summac <p> <system> [--reuse <system> ...]
python -m evaluation.alignscore <p> <system> [--reuse <system> ...]
python -m evaluation.retention run <p> <host> <system> [<system> ...]
```

With `CL_SHARD=k/n`, join the shards with `python -m evaluation.<metric> <p> <system> --merge`. The remaining commands
read the score files and run on CPU. A system template contains `{host}`, as in `"bridgesum_{host}"`, and is averaged over
the six hosts; `"{host}"` alone is the host summary.

```
python -m evaluation.bootstrap <alignscore|summac|summac10|minicheck> "<template A>" "<template B>"
python -m evaluation.retention report "<template>" [...]
python -m evaluation.retention by-op "bridgesum_{host}"
python -m evaluation.unsupported "{host}" "<template>" [...]
python -m evaluation.detector_agreement
python -m evaluation.operation_stats
python -m evaluation.locality
python -m evaluation.append_analysis [--out <file.md>]
python -m evaluation.cost
python -m evaluation.planted_errors --items data/planted/removed_qualifier/items.jsonl "<name>=<outputs.jsonl>" [...]
```

Commands with `--partitions` default to the three held-out datasets (`retention` and `locality`: all five).

## LLM calls per summary (`cost.py`)

Calls count generation requests to an LLM; MiniCheck, AlignScore and SummaC scoring is not counted.

- **Bridge-Sum, editing:** one Qwen2.5-7B call per planned Replace-Claim, Attach-Qualifier or Rebind-Relation; Add-Fact and
  Resolve-Reference make no call.
- **Bridge-Sum, total:** editing plus one extraction call per 400-word source window, charged in full to every summary.
  Shared among the six host summaries of a document, the extraction adds one sixth of that.
- **DCR:** one critique call per flagged sentence plus one refine call per summary with at least one flagged sentence.
  DCR + more calls counts its own calls (`calls`); DCR + sentence edits one critique and one sentence call per flagged
  sentence.
- **ReFeed:** one ReFeed-8B generation per summary plus the re-samples of unparsed answers (up to three).
- **Multi-Round CoT:** one critic call per round reached plus one editor call per completed round (at most five rounds).
