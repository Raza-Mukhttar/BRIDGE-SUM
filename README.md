# Bridge-Sum

Code, configurations, prompts and results for the paper *Bridge-Sum* (anonymous submission). Bridge-Sum refines a stored
host summary with typed, evidence-bound edits: it extracts evidence bundles from the source, aligns the summary to them,
detects five defect types, plans at most four typed operations, realises them with a 7B model and admits each edit only if
it passes five checks.

## 1. Install

Python 3.11, CUDA 12.x; NVIDIA GPUs with 48 GB for the 7–8B models (`docs/HARDWARE.md`).

```
pip install -r requirements.txt
python -c "import nltk; nltk.download('punkt'); nltk.download('punkt_tab')"
```

Models are downloaded from the Hugging Face Hub at the revisions in `configs/models.yaml`; Llama models need accepted licences.

## 2. Data and released outputs

- Source documents are not redistributed: `python -m data.download all` fetches the five datasets at pinned revisions and
  redraws the 300-document samples (`data/README.md`).
- The released archive (`outputs/MANIFEST.md`) has two folders. `data/` holds the evidence bundles, alignments, salience
  weights and planted-error inputs. `outputs/` holds every host summary, refined summary, score file, SP2 file, cache and
  the run-log extract used for cost.
- Point the code at them with `BRIDGESUM_DATA=<archive>/data` and `BRIDGESUM_OUTPUTS=<archive>/outputs`.

## 3. Reproduce the paper's numbers

**From the released outputs (CPU, no model needed).**

```
export BRIDGESUM_DATA=<archive>/data BRIDGESUM_OUTPUTS=<archive>/outputs
make numbers
```

This writes every table body to `results/tables/` (LaTeX `.tex`, reports `.md`) and every data figure to `results/figures/`.
The expected values are in `results/*.md`.

**From scratch (GPU).** Run the targets in this order; each runs one script in `experiments/`, and `GPUS="1 2 3"` selects
GPUs. Then run `make numbers`.

```
make main dcr ablations controls sensitivity writer planted
```

| Target | Script | Produces |
| --- | --- | --- |
| `make main` | `experiments/held_out_main.sh` | Datasets, bundles, hosts, alignment, Bridge-Sum, DCR, ReFeed, Multi-Round CoT on all five datasets; scores, SP2, run log. |
| `make dcr` | `experiments/dcr_configurations.sh` | DCR + bundles, DCR with the call allowance, best of 4 one round, DCR with Bridge-Sum's checks. |
| `make ablations` | `experiments/ablations.sh` | Ablations and variants, unstructured editor, free-form repair, Multi-Round CoT + bundles, full-document checks. |
| `make controls` | `experiments/deletion_and_append.sh` | Deletion-only and every extractive-append control (needs `main`, `dcr`, `ablations`). |
| `make sensitivity` | `experiments/sensitivity.sh` | Edit cap 2 and 6, screening threshold 0.9, 15 extraction windows. |
| `make writer` | `experiments/larger_writer.sh` | Llama-3.3-70B hosts refined by Bridge-Sum and DCR. |
| `make planted` | `experiments/planted_errors.sh` | Both planted-error sets, every refiner on them, their scores. |
| `make refeed` | `experiments/refeed_revised_subset.sh` | ReFeed failures and the summaries it revises (CPU; also in `make numbers`). |
| `make cost` | `experiments/cost.sh` | Calls and GPU-seconds per summary (CPU; also in `make numbers`). |
| `make numbers` | `experiments/paper_numbers.sh` | All tables, reports and figures from the score files (CPU). |
| `make test` | `pytest` | Unit and replay tests (`tests/README.md`). |

## 4. Paper item → command → expected numbers

`T:<name>` is `python -m analysis.make_tables --only <name>`; `F:<name>` is `python -m analysis.make_figures --only <name>`.
All of them are run by `make numbers`. The run column names the target that produces the inputs.

| Paper item | Command | Run | Expected numbers |
| --- | --- | --- | --- |
| Figure 1 | Diagram of the method | – | – |
| Figure 2 | `F:tradeoff` | main, dcr, controls | `held_out_main.md`, `dcr_configurations.md` |
| Table 1 | `T:lead` | main, dcr, ablations, controls | `held_out_main.md` › Primary evaluation |
| Table 2, Figure 3 | `T:main`, `F:gains_by_dataset` | main | `held_out_main.md` › Refinement layers per dataset |
| Table 3 | `T:ablate` | ablations, controls, sensitivity | `ablations.md` › Controls, ablations and variants |
| Table 4 | `configs/default.yaml` (`verifier`) | – | – |
| Table 5 | `T:summary`; `python -m evaluation.locality` | main | `held_out_main.md` › Layer summary |
| Tables 6–10 | `T:full` | main | `held_out_main.md` › Full results per setting |
| Table 11 | `T:writer` | main | `held_out_main.md` › Average per writer and summarizer |
| Table 12, Figure 4 | `T:controls`, `F:controls` | ablations, controls | `ablations.md` › Differences from Bridge-Sum |
| Table 13 | `T:controls_ds` | ablations, controls | `ablations.md` › Controls, variants and ablations per dataset |
| Table 14 | `T:repair_order_ds` | ablations | `ablations.md` › Free-form repair and random order per dataset |
| Tables 15, 18 | `python -m evaluation.operation_stats` | main | `ablations.md` › Defects, operations and rejected edits |
| Table 16 | `T:detector` | main, ablations | `retention.md` › Detector agreement and deletions |
| Table 17 | `python -m evaluation.detector_agreement` | main | `retention.md` › Detector classes against the AlignScore judge |
| Tables 19–20, Figure 5 | `python -m evaluation.edit_support applied`, `... report`; `F:fig_support_check` | ablations | `ablations.md` › Without the verifier |
| Table 21 | `T:sp2` | main, ablations | `retention.md` › SP2 per dataset |
| Table 22, Figure 6 | `T:sp2_op`, `F:fig_retention_by_op` | main | `retention.md` › Retention by operation |
| Table 23, Figure 7 | `T:fulldoc`, `F:fig_deletion_veto` | ablations | `deletion_and_append.md` › Full-document check before deletion |
| Table 24, Figure 8 | `experiments/paper_numbers.sh planted figures` | planted | `planted_errors.md` › Qualifier-binding set |
| Table 25 | `python -m evaluation.planted_errors qualifiers ...` | planted | `planted_errors.md` › Removed-qualifier set |
| Table 26 | `python -m evaluation.planted_errors funnel ...` | planted | `planted_errors.md` › Attach-Qualifier path |
| Table 27 | `python -m evaluation.cost --logs <outputs>/logs --refeed-outputs <outputs>` | main | `cost.md` |
| Table 28 | `T:ci` | main | `held_out_main.md` › Paired differences with 95% intervals |
| Table 29 | `T:ci_as` | main | `held_out_main.md` › AlignScore differences per dataset |
| Tables 30–31 | `python -m analysis.refeed_subset` | main | `held_out_main.md` › ReFeed failures and the summaries it revises |
| Table 32 | `T:sp2_dcr` | dcr | `dcr_configurations.md` › SP2 of the strengthened configurations |
| Table 33, Figure 9 | `T:dcr_configs` | dcr, controls, ablations | `dcr_configurations.md` › All DCR configurations |
| Table 34 | `T:dcr_budget_ds` | dcr | `dcr_configurations.md` › Call allowance per dataset |
| Table 35 | `T:dcr_hosts` | dcr | `dcr_configurations.md` › Per host condition |
| Appendix I, reference overlap | `T:dcr_reference` | dcr | `dcr_configurations.md` › Reference overlap |
| Table 36 | `T:controls_main` | controls | `deletion_and_append.md` › Differences from Bridge-Sum and from DCR |
| Table 37 | `T:controls_main_ds` | controls | `deletion_and_append.md` › Per dataset |
| Table 38 | `T:append_gain` | controls | `deletion_and_append.md` › Gain from appending |
| Table 39 | `T:sp2_controls` | controls | `deletion_and_append.md` › Retention (SP2) |
| Table 40 | `T:sp2_diffs` | controls | `deletion_and_append.md` › Retention gaps with intervals |
| Table 41, Appendix J overlap | `python -m evaluation.append_analysis` | controls | `deletion_and_append.md` › Appended sentences |
| Table 42 | `T:strong_append` | controls | `deletion_and_append.md` › Append on the strengthened DCR configurations |
| Table 43 | `T:twoop_append` | controls, ablations | `deletion_and_append.md` › Re-matched to the two-operation length |
| Table 44 | `T:sensitivity` | ablations, sensitivity | `sensitivity.md` › Sensitivity analyses and variants |
| Table 45 | `T:twoop_ds` | ablations | `ablations.md` › Two operations per dataset |
| Table 46 | `T:cot_windows` | ablations, sensitivity | `ablations.md` › Multi-Round CoT given the bundles; `sensitivity.md` › 15 windows |
| Table 47, Figure 10 | `T:writer70` | writer | `held_out_main.md` › A 70B writer |
| Appendix M (prompts) | `prompts/` | – | – |

Figures 9 and 10 plot the values of Tables 33 and 47. Bundle shares kept by the screening and window variants (Appendix K)
are printed by `python -m bridgesum.pipeline derive` during `make sensitivity`.

Single comparisons: `python -m evaluation.bootstrap <minicheck|summac|alignscore> "<system A>_{host}" "<system B>_{host}"`.

## 5. Notes on re-running

- **Entity tie-break.** Resolve-Reference picks the longest candidate entity. Ties are now broken alphabetically; the
  reported runs used Python's per-process string hashing. This changes at most 2 of 5,400 plans per configuration.
- **Bit-exactness.** With the released bundles, alignments and realisation cache, the pipeline reproduces the released
  refined summaries and verifier scores exactly (`tests/test_end_to_end.py`). Regenerating bundles, hosts or realisations
  depends on vLLM and CUDA kernels and can differ slightly across GPUs and library versions (`docs/HARDWARE.md`).
- **ReFeed re-sampling** depends on the shard index; run it as five shards to reproduce the released outputs.

## 6. Layout

| Folder | Contents |
| --- | --- |
| `bridgesum/` | The method. |
| `hosts/` | The three host summarizers. |
| `baselines/` | DCR, ReFeed, Multi-Round CoT. |
| `controls/` | Deletion-only, extractive-append controls, unstructured editor, free-form repair, full-document veto. |
| `evaluation/` | Metrics, bootstrap, retention and diagnostics. |
| `analysis/` | Tables and figures. |
| `experiments/` | One script per group of results. |
| `configs/`, `prompts/`, `data/` | Settings, verbatim prompts, dataset download and planted-error sets. |
| `results/` | Expected numbers. |
| `outputs/` | Manifest of the released archive. |
| `docs/` | Baseline configuration and hardware. |
| `tests/` | Unit and replay tests. |

## Licence

MIT (`LICENSE`). Datasets and models keep their own licences (`data/README.md`, `configs/models.yaml`).
