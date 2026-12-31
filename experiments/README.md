# experiments/

One script per experiment of the paper. Each can be run on its own once the experiments it depends on have run:

```
GPUS="0 1 2 3 4" bash experiments/<script>.sh
```

GPU stages run as five shards (`CL_SHARD=k/5`), one per GPU in `GPUS`, and are merged afterwards; the 70B stages run
on the GPU pairs in `PAIRS` (default `"1,2 3,4"`). Finished outputs are skipped, so a script can be restarted.
`HELDOUT` and `DEV` select the datasets (defaults `"billsum ectsum multilexsum"` and `"govreport pubmed"`).

| Script | Runs | Needs | Tables |
| --- | --- | --- | --- |
| `common.sh` | Shared settings and helpers (`shards`, `score`); sourced by the others. | – | – |
| `held_out_main.sh` | Dataset download, source facts, the six host summarizers, alignment, Bridge-Sum, DCR, ReFeed and Multi-Round CoT on all five datasets; scores and retention. | – | 2, 4, 6, 14 |
| `dcr_configurations.sh` | DCR + evidence, DCR + more calls, DCR + source (with DCR on the same critiques), DCR + sentence edits and the direct refiner; scores, retention, unsupported sentences. | main | 12 |
| `ablations.sh` | The variants of Bridge-Sum in `configs/variants/` except the edit caps. | main | – |
| `sensitivity.sh` | Edit caps 2 and 6. | main, ablations | 13 |
| `deletion_and_append.sh` | Deletion-only and the append controls (CPU) and their scores. | main, dcr, ablations | 3, 7–11; Figures 2, 3 |
| `larger_writer.sh` | Llama-3.3-70B hosts refined by Bridge-Sum, DCR and the direct refiner with Qwen2.5-7B and Llama-3.3-70B. | main | 16 |
| `planted_errors.sh` | Builds the test with removed qualifiers and runs Bridge-Sum, DCR, ReFeed and Multi-Round CoT on it. | main | 15 |
| `tables_and_figures.sh` | Every table, report and figure from the outputs (CPU); steps `tables`, `reports`, `figures` can be given as arguments. | all | all |

The tables are written as Markdown to `results/tables/`, the figures to `results/figures/`. Tables 17 and 18 and the
numbers in the text come only from `tables_and_figures.sh`, which should run after all experiments.
