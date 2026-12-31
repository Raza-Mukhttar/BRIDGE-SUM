# baselines/

Refiners compared with Bridge-Sum on the same host summaries. Every LLM runs under vLLM with seed 0; "greedy" means
temperature 0. Model ids and revisions are in `configs/models.yaml`, the prompts in `prompts/`. Outputs:
`outputs/<p>/<system>_<host>.jsonl`.

| File | Purpose |
| --- | --- |
| `dcr.py` | DCR and its four strengthened versions. |
| `direct_refiner.py` | The direct refiner with Qwen2.5-7B or Llama-3.3-70B. |
| `refeed.py` | ReFeed with the authors' checkpoint and its feedback model. |
| `multi_round_cot.py` | Multi-Round CoT. |
| `truncation.py` | The shared context-length rule and DCR's length check. |

## Run

Needs the processed sources and the host summaries (`bridgesum/`, `hosts/`); DCR + evidence also needs the evidence
bundles and alignments. `<hosts>` is a comma-separated list of hosts such as `cams_qwen2.5-7b`.

```
python -m baselines.dcr <mode> <hosts> <p>
python -m baselines.direct_refiner <qwen2.5-7b|llama3.3-70b> <hosts> <p>
python -m baselines.refeed run <hosts> <p>
python -m baselines.refeed resample <hosts> <p>
python -m baselines.multi_round_cot run <hosts> <p>
```

`<mode>` of DCR is `default`, `bundles`, `budget`, `source` or `sentence_edits` (after `source` and, if sharded, its
`merge`, since it reuses the stored critiques). The 70B direct refiner needs two GPUs per process. With `CL_SHARD=k/n`,
join the shards afterwards:

```
python -m baselines.dcr merge <mode> <hosts> <p>
python -m baselines.direct_refiner merge <model> <hosts> <p>
python -m baselines.refeed merge-initial <hosts> <p>
python -m baselines.refeed merge <hosts> <p>
python -m baselines.multi_round_cot merge <hosts> <p>
```

ReFeed's `merge-initial` runs between `run` and `resample`, its `merge` after `resample`.

## DCR (`dcr.py`)

Detect, Critique, Refine (Wadhwa et al., 2024) with Qwen2.5-7B-Instruct as critic and editor:

- **Detect.** MiniCheck-Flan-T5-Large (bf16) scores each summary sentence against its lexically best source window
  (`bridgesum.alignment.best_window`); a score below 0.5 flags the sentence. Summaries with no flagged sentence are
  returned unchanged.
- **Critique.** Qwen2.5-7B-Instruct (bf16, greedy, 200 new tokens), system "You are a careful editor who checks summaries
  against their source documents." The critique prompt receives the flagged sentence and the two source windows
  (400 words, stride 200) that share the most words with it (`prompts/dcr_critique.txt`).
- **Refine.** The same model (greedy, up to 4,096 new tokens) rewrites the whole summary from the summary and all critiques
  (flagged sentence + feedback pairs), without the source (`prompts/dcr_refine.txt`).
- **Long summaries.** A summary is refined only if `1.2 x tokens(summary) + 256 <= 4,096` and the refine prompt plus
  4,096 tokens fits 32,768; otherwise it stays unchanged and the row is flagged `dcr_skipped_long`.

| System | Output | Mode | Difference from DCR |
| --- | --- | --- | --- |
| DCR | `dcr_<host>` | `default` | — |
| DCR + evidence | `dcr-bundles_<host>` | `bundles` | the critique reads the two source facts (evidence bundles of the alignment: proposition, typed qualifiers, supporting text) most similar to the flagged sentence instead of the two windows; windows when the sentence has none |
| DCR + more calls | `dcr-budget_<host>` | `budget` | repeated rounds up to Bridge-Sum's LLM calls per summary (9 / 16 / 46 on BillSum / ECTSum / Multi-LexSum): per round, critique the k worst flagged sentences (k = min(#flagged, budget - calls - 4)), sample 4 revisions (1 greedy + 3 at temperature 0.7, top-p 0.95, seeds 1-3), keep the one with the fewest flagged sentences, then the highest mean MiniCheck score (ties keep the current summary); stop when nothing is flagged, no revision is better, the calls run out, or after 6 rounds |
| DCR + source | `dcr-source_<host>` | `source` | DCR's detection and critiques, stored in `dcr-critiques_<host>`; the refine prompt also receives the source document (`prompts/dcr_refine_source.txt`). The same run refines the same critiques without the source (`dcr-same_critiques_<host>`) |
| DCR + sentence edits | `dcr-sentence_edits_<host>` | `sentence_edits` | reads `dcr-critiques_<host>`; one call per flagged sentence (512 new tokens) returns the revised sentence or DELETE (`prompts/dcr_sentence_edit.txt`), spliced into the summary; every other sentence is copied |

## Direct refiner (`direct_refiner.py`)

One greedy call per summary with the source document and the host summary, asking to correct or delete unsupported
statements, to change as little as possible and to keep every other sentence as it is (`prompts/direct_refiner.txt`; up
to 4,096 new tokens). A leading preamble line and trailing notes are removed from the output. The same summary-length
rule as DCR applies.

| Output | Model |
| --- | --- |
| `direct_<host>` | Qwen2.5-7B-Instruct (bf16, one GPU) |
| `direct-70b_<host>` | Llama-3.3-70B-Instruct AWQ (float16 activations, tensor parallel 2) |

## ReFeed (`refeed.py`)

- **Feedback.** Llama-3.1-8B-Instruct (greedy) produces FineSurE-style binary labels: up to 16 key facts from the source
  (never the reference; 800 new tokens), sentence-level fact checking and key-fact alignment (1,200 new tokens each).
  Unparsed labels count as no complaint. The labels become the authors' feedback report (faithfulness, completeness and
  conciseness sections, as in their `src/feedback_mapping.py`).
- **Refinement.** The checkpoint DISLab/ReFeed-8B with the authors' system and user prompt (repository commit a397ee47),
  temperature 0.6, at most 7,000 new tokens. The revision is the `<answer>` text with leading bold headings and LaTeX
  wrappers removed; fewer than 10 words counts as no answer.
- **Re-sampling of unparsed answers.** Rows without a usable answer are re-sampled with the same prompt, feedback,
  truncation, temperature and token cap, up to 3 times, with seed `100000 * attempt + 1000 * shard + row index`; the first
  usable answer is kept, otherwise the host summary. Re-sampling uses CUDA graphs (`enforce_eager=False`). The seeds
  depend on the shard index; the paper's runs used five shards.
- **Source cut.** Each row records `source_cut`, whether the end of the source was cut to fit the prompt.

## Multi-Round CoT (`multi_round_cot.py`)

Qwen2.5-7B-Instruct (bf16, greedy), up to 5 rounds: the critic (8 new tokens) scores faithfulness 1-5; below 5, the
editor (EditorSpan+Type prompt with N = the summary's sentence count, 4,096 new tokens) returns an inconsistent span, its
error types and the post-edited summary. Adaptations: no critic demonstrations; the editor is told to return the complete
summary; an output under 60% of the current length is applied as a span edit to the sentence with the highest token
Jaccard (>= 0.5) with the reported span, or rejected. A document stops when the critic gives 5, a reply is unparsed, or
nothing changes. Each row records `source_cut`.

## Sources longer than the context window (`truncation.py`)

All long-input models are served with a 32,768-token context. When a prompt would not fit, the end of the source document
is cut (in the model's own tokens) so that the rest of the prompt and the generation budget fit; nothing else in the prompt
is shortened, and at least the first 500 source tokens are kept. There is no chunking or retrieval for these models.

| Model | Source budget (tokens) |
| --- | --- |
| Host writers (Self-Planning stage 1 / stage 2) | 32,768 - 800 - 64 - 400 / - (tokens of the highlight block + 200) |
| ReFeed-8B | 32,768 - 7,000 - 256 - tokens(system + user template + summary + feedback report) |
| ReFeed feedback model (Llama-3.1-8B) | 32,768 - 1,400 - tokens(rest of the prompt) |
| Multi-Round CoT critic and editor | 32,768 - 4,096 - 256 - tokens(current summary) |
| DCR + source, direct refiner | 32,768 - 4,096 - 64 - tokens(rest of the prompt) |

DCR, DCR + evidence, DCR + more calls and DCR + sentence edits never read the full source, so they never cut it. In the
paper's runs, cuts occur almost only on Multi-LexSum (rows of 1,800): Self-Planning 40 (`truncated`), ReFeed 318
(`source_cut`), Multi-Round CoT 274 (`source_cut`), direct refiner 269 and DCR + source 295 (`truncated`, set on every row
whose source would be cut, refined or not); ReFeed also cuts 4 GovReport and 6 PubMed rows. `analysis/refeed_subset.py`
reports the documents concerned and the scores without them.
