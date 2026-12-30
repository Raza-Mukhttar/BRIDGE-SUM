# Bridge-Sum

Code, configurations, prompts, outputs and expected numbers for the paper *Consistency Gains Are Not Enough: Content
Retention in Post-Hoc Refinement of Long-Document Summaries* (anonymous submission). Bridge-Sum refines a stored host
summary with typed, evidence-bound edits: it extracts source facts (evidence bundles) from the source, aligns the summary
to them, detects five types of problems, plans at most four typed edits, realises them with a 7B model and accepts each
edit only if it passes its checks. The paper compares it with refiners from the literature, strengthened versions of DCR,
a direct refiner and two controls, and measures how much of the supported content each refiner retains.

## 1. Install

Python 3.11, CUDA 12.x; NVIDIA GPUs with 48 GB for the 7–8B models, two such GPUs for the 70B model (`docs/HARDWARE.md`).

```
pip install -r requirements.txt
python -c "import nltk; nltk.download('punkt'); nltk.download('punkt_tab')"
```

Models are downloaded from the Hugging Face Hub at the revisions in `configs/models.yaml`; Llama models need accepted
licences.

## 2. Data and released outputs

- Source documents are not redistributed: `python -m data.download all` fetches the five datasets at pinned revisions and
  redraws the 300-document samples (`data/README.md`).
- The released archive (`outputs/MANIFEST.md`) has two folders. `data/` holds the evidence bundles, alignments, salience
  weights and the planted-error partition. `outputs/<p>/` holds every host summary, refined summary, score file
  (`alignscore_`, `summac_`, `minicheck_`), retention file (`sp2_`), DCR critiques, ReFeed feedback and raw generations,
  and the realisation cache of Bridge-Sum.
- `outputs/_alignscore_cache/<p>/<host>.json` holds the sentence scores of the first AlignScore run and
  `<host>.added.json` those added by later runs; scoring reads both, Table 14 only the first (Section 5 below).
- ReFeed rows record `source_cut`, whether the tail of the source had to be cut to fit ReFeed-8B's prompt
  (`docs/BASELINES.md`).
- Point the code at the archive with `BRIDGESUM_DATA=<archive>/data` and `BRIDGESUM_OUTPUTS=<archive>/outputs`.

## 3. Reproduce the paper's numbers

**From the released outputs (CPU, no model needed).**

```
export BRIDGESUM_DATA=<archive>/data BRIDGESUM_OUTPUTS=<archive>/outputs
make numbers
```

This writes every table to `results/tables/` (`tableNN.md`, `tableNN.tex`, `all_tables.md`), the numbers stated in the
text to `results/tables/numbers.md`, the reports of the evaluation modules next to them, and Figures 2 and 3 to
`results/figures/`. The expected values are in `results/*.md`.

**From scratch (GPU).** Run the targets in this order; each runs one script in `experiments/`, and `GPUS="1 2 3 4"`
selects GPUs (`PAIRS="1,2 3,4"` the GPU pairs of the 70B stages). Then run `make numbers`.

```
make main dcr ablations controls sensitivity writer planted
```

| Target | Script | Produces |
| --- | --- | --- |
| `make main` | `experiments/held_out_main.sh` | Datasets, source facts, hosts, alignment, Bridge-Sum, DCR, ReFeed and Multi-Round CoT on all five datasets; scores, retention, Tables 2, 4, 6, 14. |
| `make dcr` | `experiments/dcr_configurations.sh` | DCR + evidence, DCR + more calls, DCR + source, DCR + sentence edits, the direct refiner; their scores and retention. |
| `make ablations` | `experiments/ablations.sh` | The variants of Bridge-Sum in Table 13. |
| `make controls` | `experiments/deletion_and_append.sh` | Deletion-only and every append control (needs `main`, `dcr`, `ablations`). |
| `make sensitivity` | `experiments/sensitivity.sh` | Edit caps 2 and 6. |
| `make writer` | `experiments/larger_writer.sh` | Llama-3.3-70B hosts refined by Bridge-Sum, DCR and the two direct refiners. |
| `make planted` | `experiments/planted_errors.sh` | The test with removed qualifiers and the four refiners on it. |
| `make refeed` | `experiments/refeed_revised_subset.sh` | ReFeed's usable revisions and the documents whose source is cut (CPU; also in `make numbers`). |
| `make cost` | `experiments/cost.sh` | LLM calls per summary (CPU; also in `make numbers`). |
| `make numbers` | `experiments/paper_numbers.sh` | Every table, report and figure from the stored outputs (CPU). |
| `make test` | `pytest` | Unit and replay tests (`tests/README.md`). |

## 4. Paper item → command → expected numbers

`T:<name>` is `python -m analysis.make_tables --only <name>`; `F:<name>` is `python -m analysis.make_figures --only <name>`.
All of them are run by `make numbers`. The run column names the targets that produce the inputs.

| Paper item | Command | Run | Expected numbers (`results/`) |
| --- | --- | --- | --- |
| Table 1 | Constructed example | – | – |
| Figure 1 | Diagram of the method | – | – |
| Table 2 | `T:table02` | main | `held_out_main.md` › Table 2 |
| Table 3 | `T:table03` | main, dcr, controls | `held_out_main.md` › Table 3 |
| Figure 2 | `F:figure2_tradeoff` | main, dcr, controls | values of Table 3 |
| Table 4 | `T:table04`; `python -m evaluation.operation_stats` | main | `retention.md` › Table 4 |
| Table 5 | Configurations (`docs/BASELINES.md`) | – | – |
| Table 6 | `T:table06` | main | `held_out_main.md` › Table 6 |
| Tables 7–9 | `T:table07`, `T:table08`, `T:table09`; `python -m evaluation.append_analysis` | main, dcr, ablations, controls | `deletion_and_append.md` |
| Table 10 | `T:table10`; `python -m evaluation.retention report ...` | main, dcr, controls | `retention.md` › Table 10 |
| Table 11, Figure 3 | `T:table11`, `F:figure3_changed_lost` | main, dcr, controls | `retention.md` › Table 11 |
| Table 12 | `T:table12` | main, dcr | `dcr_configurations.md` › Table 12 |
| Table 13 | `T:table13` | ablations, sensitivity | `ablations.md`, `sensitivity.md` |
| Table 14 | `T:table14`; `python -m evaluation.detector_agreement` | main | `retention.md` › Table 14 |
| Table 15 | `T:table15`; `python -m evaluation.planted_errors --items ...` | planted | `planted_errors.md` |
| Table 16 | `T:table16` | writer | `held_out_main.md` › Table 16 |
| Table 17, Appendix F | `T:table17`; `python -m analysis.refeed_subset` | main, dcr | `held_out_main.md` › Table 17 |
| Table 18, Appendix G | `T:table18`; `python -m evaluation.cost` | main, dcr | `cost.md` |
| Numbers in the text | `T:numbers` | all | `numbers_in_text.md` |

Unsupported sentences per summary (Table 3, Section 6): `python -m evaluation.unsupported "{host}" "<system>_{host}" ...`.
Single comparisons: `python -m evaluation.bootstrap <alignscore|summac|summac10|minicheck> "<system A>_{host}" "<system B>_{host}"`.

## 5. Notes on re-running

- **Gains and differences** are averages of paired per-summary differences, computed before rounding; they can differ by
  0.1 from the difference of two rounded levels.
- **SummaC.** The reported score is SummaC-Conv over every sentence of a summary (`summac_all`); `summac_conv`, over the
  first ten sentences, appears only in Table 9 and Section 6.2.
- **Retention** is averaged over the 5,355 of 5,400 summaries whose host summary has at least one supported sentence; the
  same summaries enter for every system.
- **Detector agreement (Table 14)** uses the host sentences scored in the first AlignScore run (`<host>.json`, 63,158 of
  66,793 sentences), as in the paper.
- **Entity tie-break.** Resolve-Reference picks the longest candidate entity. Ties are now broken alphabetically; the
  reported runs used Python's per-process string hashing. This changes at most 2 of 5,400 plans per configuration.
- **Bit-exactness.** With the released source facts, alignments and realisation cache, the pipeline reproduces the
  released refined summaries and check scores exactly (`tests/test_end_to_end.py`). Regenerating source facts, hosts or
  realisations depends on vLLM and CUDA kernels and can differ slightly across GPUs and library versions
  (`docs/HARDWARE.md`).
- **ReFeed re-sampling** depends on the shard index; run it as five shards to reproduce the released outputs.

## 6. Layout

| Folder | Contents |
| --- | --- |
| `bridgesum/` | The method. |
| `hosts/` | The three host summarizers. |
| `baselines/` | DCR and its strengthened versions, the direct refiner, ReFeed, Multi-Round CoT. |
| `controls/` | Deletion-only and the append controls. |
| `evaluation/` | Metrics, bootstrap, retention and diagnostics. |
| `analysis/` | Tables, figures and in-text numbers. |
| `experiments/` | One script per group of results. |
| `configs/`, `prompts/`, `data/` | Settings, verbatim prompts, dataset download and the planted-error set. |
| `results/` | Expected numbers. |
| `outputs/` | Manifest of the released archive. |
| `docs/` | Configuration of hosts, refiners and controls; hardware and cost accounting. |
| `tests/` | Unit and replay tests. |

## Licence

MIT (`LICENSE`). Datasets and models keep their own licences (`data/README.md`, `configs/models.yaml`).
