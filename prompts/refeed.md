# ReFeed prompt (pointer)

ReFeed is run with the authors' released checkpoint and their own system and user prompts, unchanged. The prompt text is not
copied into this repository because its licence is not stated; take it from the authors' code repository (linked from the
ReFeed paper, Yun et al., COLM 2025, and from the `DISLab/ReFeed-8B` model card) at commit
`a397ee47540d1292074c6c3315e443bb1471f621`.

- Model: `DISLab/ReFeed-8B`, revision `6c97ff855b8689c4b585127ff7bfd46e5fbfbd4c`; temperature 0.6, at most 7,000 new tokens;
  an answer without a usable `<answer>` block is re-sampled up to 3 times with the same prompt and feedback.
- The ReFeed code expects the prompt as a JSON file with keys `system` and `user` (plus `commit`); the user template has three
  fields, filled by plain string replacement: `{doc_}` (the source document, its tail cut when the prompt would exceed the
  32,768-token context minus 7,256 tokens), `{whole_summary}` (the host summary) and `{report_text}` (the feedback report).
- The feedback report follows the format of the authors' feedback mapping (faithfulness, completeness and conciseness
  sections built from binary labels). The labels come from Llama-3.1-8B-Instruct with FineSurE-style fact-checking and
  key-fact alignment prompts (the low-quality feedback setting of the ReFeed paper). Key facts are extracted from the
  source, not from the reference, with this prompt (system prompt: `You are a meticulous evaluator of summaries. Reply with
  JSON only.`; `{}` is the source document):

```
You will be provided with a document. Decompose its main content into a set of key facts: short, atomic statements, each expressing one piece of information, at most 16 in total.

Document:
{}

Return JSON: {"key_facts": ["...", "..."]}
```
