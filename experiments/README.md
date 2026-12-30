# experiments/

One script per group of results. GPU stages run as five shards on the GPUs in `GPUS` (default `0 1 2 3 4`); finished
outputs are skipped, so a script can be restarted.

| File | Purpose |
| --- | --- |
| `common.sh` | Shared settings and helpers (`shards`, `score`); sourced by the others. |
| `held_out_main.sh` | Data, source facts, hosts, alignment, Bridge-Sum, DCR, ReFeed and Multi-Round CoT on all five datasets; scores and retention. |
| `dcr_configurations.sh` | DCR + evidence, DCR + more calls, DCR + source (with the DCR rerun), DCR + sentence edits and the direct refiner. |
| `ablations.sh` | The variants of Bridge-Sum in Table 13 except the edit caps. |
| `sensitivity.sh` | Edit caps 2 and 6. |
| `deletion_and_append.sh` | Deletion-only and the append controls. |
| `larger_writer.sh` | Llama-3.3-70B hosts refined by Bridge-Sum, DCR and the direct refiner with Qwen2.5-7B and Llama-3.3-70B (`PAIRS` = GPU pairs). |
| `planted_errors.sh` | Builds the removed-qualifier test and runs Bridge-Sum, DCR, ReFeed and Multi-Round CoT on it. |
| `refeed_revised_subset.sh` | Table 17 and Appendix F (CPU). |
| `cost.sh` | Table 18 (CPU). |
| `paper_numbers.sh` | CPU only: every table, report and figure from the stored outputs (`tables`, `reports`, `figures`). |
