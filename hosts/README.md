# hosts/

The three summarizers that write the host summaries, with Qwen2.5-7B, Llama-3.1-8B or Llama-3.3-70B (AWQ) as the writer.
Outputs: `OUTPUTS/<p>/<method>_<writer>.jsonl`.

| File | Purpose |
| --- | --- |
| `common.py` | Shared recipe and runner: `<writer> <p> [selfplan,cahm,cams]` (GPU, sharded), `merge`. |
| `self_planning.py` | Self-Planning. |
| `cahm.py` | Context-Aware Hierarchical Merging. |
| `cams.py` | CAMS. |
