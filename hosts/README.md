# hosts/

The three summarizers that write the host summaries, with Qwen2.5-7B-Instruct, Llama-3.1-8B-Instruct or
Llama-3.3-70B-Instruct (AWQ) as the writer. Outputs: `outputs/<p>/<method>_<writer>.jsonl`, for example
`outputs/billsum/cams_qwen2.5-7b.jsonl`.

| File | Purpose |
| --- | --- |
| `common.py` | Shared recipe and runner. |
| `self_planning.py` | Self-Planning. |
| `cahm.py` | Context-Aware Hierarchical Merging (CAHM). |
| `cams.py` | CAMS. |

## Configuration

Shared recipe (`common.py`): system prompt "You are a careful summarizer of U.S. government reports. ...", the instruction
"Summarize the following government report in about 300 words, as continuous prose paragraphs ...", greedy decoding,
repetition penalty 1.05, 800 new tokens, 32,768-token context, deterministic markdown normalization of the output
(`summary`; the raw text is kept as `summary_raw`).

| Host | Configuration |
| --- | --- |
| Self-Planning | stage 1: the numbered source sentences, select 30 (300 new tokens); stage 2: the report + the selected sentences in source order, 300-word summary |
| CAHM | 2,048-token sentence chunks; 150-word chunk summaries (single chunk: directly 300 words); each refined against the 12 chunk sentences with the largest token overlap; merged in groups of 4 (intermediate 300 words, final 300 words), each merge refined against evidence from its span |
| CAMS | per chunk up to 30 claims with verbatim quotes (1,500 new tokens); a claim is kept only if its normalized quote occurs in the chunk and it has >= 4 words; near-duplicates (Jaccard >= 0.7) merged; 25 claims selected (300 new tokens); summary written with [C#] anchors, anchors removed from the evaluated text |

Qwen2.5-7B and Llama-3.1-8B run in bf16 on one GPU. Llama-3.3-70B AWQ (float16 activations) runs with tensor parallelism
over two GPUs and writes only Self-Planning and CAMS summaries. Self-Planning cuts the end of a source that does not fit
the context (`truncated`); CAHM and CAMS read the source in chunks and never cut it.

## Run

Needs `data/splits/<p>.jsonl` and `data/processed/<p>.jsonl` (`python -m data.download all`, then
`python -m bridgesum.extraction prepare <p>`).

```
python -m hosts.common <writer> <p> [selfplan,cahm,cams]
```

`<writer>` is `qwen2.5-7b`, `llama3.1-8b` or `llama3.3-70b`; without a method list the 7–8B writers run all three and the
70B writer runs Self-Planning and CAMS. With `CL_SHARD=k/n`, join the shards with
`python -m hosts.common merge <writer> <p> [methods]`.
