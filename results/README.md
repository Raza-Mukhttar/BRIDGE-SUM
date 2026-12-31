# results/

The paper's numbers as Markdown, one file per group of results. Running the experiments and then `make results` writes
the tables computed from your own outputs to `results/tables/` and the figures to `results/figures/`.

| File | Contents |
| --- | --- |
| `held_out_main.md` | Tables 2, 3, 6, 16 and 17: refiners from the literature, main results, per dataset, Llama-3.3-70B hosts, ReFeed's revised subset. |
| `retention.md` | Tables 4, 10, 11 and 14: edit types, retention, changed and lost sentences, detector against AlignScore. |
| `dcr_configurations.md` | Table 12: strengthened DCR and the direct refiner per dataset. |
| `deletion_and_append.md` | Tables 7–9: deletion-only and append controls. |
| `ablations.md` | Table 13: variants of Bridge-Sum. |
| `sensitivity.md` | Table 13, edit-cap rows. |
| `planted_errors.md` | Table 15: test with removed qualifiers. |
| `cost.md` | Table 18: LLM calls per summary. |
| `numbers_in_text.md` | Numbers stated only in the text, with their section. |
