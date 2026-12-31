# Bridge-Sum

Code, configurations and prompts for the paper *Consistency Gains Are Not Enough: Content Retention in Post-Hoc
Refinement of Long-Document Summaries* (anonymous submission). Bridge-Sum refines a stored host summary with typed,
evidence-bound edits: it extracts source facts (evidence bundles) from the source, aligns the summary to them, detects
five types of problems, plans at most four typed edits, realises them with a 7B model and accepts each edit only if it
passes its checks. The paper compares it with refiners from the literature, strengthened versions of DCR, a direct refiner
and two controls, and measures how much of the supported content each refiner retains.

## 1. Install

Python 3.11 and CUDA 12.x. The 7–8B models need one 48 GB GPU each (the paper used NVIDIA RTX A6000s); Llama-3.3-70B
(AWQ) needs two.

```
pip install -r requirements.txt
python -c "import nltk; nltk.download('punkt'); nltk.download('punkt_tab')"
```

Models are downloaded from the Hugging Face Hub at the revisions in `configs/models.yaml`; the Llama models need accepted
licences. The paper's runs used vLLM 0.10.2, PyTorch 2.8.0 (CUDA 12.8 build), transformers 4.56.2 and summac 0.0.4.

## 2. Data

```
make data
```

This runs `python -m data.download all`: it fetches GovReport, PubMed, BillSum, ECTSum and Multi-LexSum at pinned
revisions, draws the 300-document sample of each dataset with fixed seeds and checks the sample sizes (`data/README.md`).
No document text is distributed with the code. Every later stage writes its files to `data/` and `outputs/`; set
`BRIDGESUM_DATA` and `BRIDGESUM_OUTPUTS` to use other locations.

## 3. Run the system and the experiments

Each experiment is one script in `experiments/` and one `make` target. Run them in this order; `make all` runs all of them.

```
make main dcr ablations sensitivity controls writer planted results
```

| Target | Script | Runs |
| --- | --- | --- |
| `make main` | `held_out_main.sh` | Data, source facts, the six host summarizers, alignment, Bridge-Sum, DCR, ReFeed and Multi-Round CoT on all five datasets; scores and retention. |
| `make dcr` | `dcr_configurations.sh` | DCR + evidence, DCR + more calls, DCR + source, DCR + sentence edits and the direct refiner on the three held-out datasets. |
| `make ablations` | `ablations.sh` | The variants of Bridge-Sum in `configs/variants/` except the edit caps. |
| `make sensitivity` | `sensitivity.sh` | Edit caps 2 and 6. |
| `make controls` | `deletion_and_append.sh` | Deletion-only and the append controls (CPU, after `main`, `dcr` and `ablations`). |
| `make writer` | `larger_writer.sh` | Llama-3.3-70B host summaries refined by Bridge-Sum, DCR and the direct refiner with a 7B and a 70B model. |
| `make planted` | `planted_errors.sh` | Builds the test with removed qualifiers and runs Bridge-Sum, DCR, ReFeed and Multi-Round CoT on it (after `main`). |
| `make results` | `tables_and_figures.sh` | Every table, report and figure from the outputs (CPU). |

GPU stages run as five shards, one per GPU in `GPUS` (default `GPUS="0 1 2 3 4"`), and are merged afterwards; the 70B
stages run on the GPU pairs in `PAIRS` (default `PAIRS="1,2 3,4"`). A script skips outputs that already exist, so it can
be restarted.

To run Bridge-Sum alone on one dataset, after `python -m data.download all`, with `<p>` one of `govreport`, `pubmed`,
`billsum`, `ectsum`, `multilexsum`:

```
python -m bridgesum.extraction prepare <p>
python -m bridgesum.extraction extract <p>
python -m bridgesum.extraction build <p>
python -m hosts.common qwen2.5-7b <p> cams
python -m bridgesum.alignment align cams_qwen2.5-7b <p>
python -m bridgesum.pipeline run default cams_qwen2.5-7b <p>
```

This writes the refined summaries to `outputs/<p>/bridgesum_cams_qwen2.5-7b.jsonl`. Without `CL_SHARD` every command
runs as one process and writes its final file directly. With `CL_SHARD=k/n` it processes shard `k` of `n`, and the `merge`
command of the module joins the shards afterwards (as in `experiments/common.sh`); run `merge` only after sharded runs.
The README of each folder lists its commands.

Outputs are JSONL files in `outputs/<p>/`: `<system>_<host>.jsonl` holds the summaries of one system on one host,
`alignscore_`, `summac_` and `minicheck_` files hold their scores, and `retention_` files the retention of the supported
host sentences. `make results` writes the tables as Markdown to `results/tables/` and the figures as PDF to
`results/figures/`. GPU stages use vLLM with greedy decoding and seed 0, but their outputs can still differ slightly
across GPUs and library versions.

## 4. Layout

| Folder | Contents |
| --- | --- |
| `bridgesum/` | The method: extraction of source facts, alignment, problem detection, planning, edit operations, checks. |
| `hosts/` | The three host summarizers. |
| `baselines/` | DCR and its strengthened versions, the direct refiner, ReFeed and Multi-Round CoT. |
| `controls/` | Deletion-only and the append controls. |
| `evaluation/` | Metrics, retention, bootstrap and diagnostics. |
| `analysis/` | Tables, figures and the numbers in the text. |
| `experiments/` | One script per experiment. |
| `configs/` | Settings of Bridge-Sum and its variants, models, datasets, salience weights. |
| `prompts/` | Every LLM prompt, verbatim. |
| `data/` | Dataset download and the builder of the test with removed qualifiers. |
| `results/` | The paper's numbers as Markdown. |

## Licence

MIT (`LICENSE`). Datasets and models keep their own licences (`data/README.md`, `configs/models.yaml`).
