from __future__ import annotations

import os
import re
import sys

from bridgesum.io import DATA, OUTPUTS, get_logger, merge_shards, read_jsonl, shard, write_jsonl

from .truncation import CTX, REFINE_MAX

MARGIN = 64
SYS = "You are a careful editor who checks summaries against their source documents."
MODELS = {"qwen2.5-7b": ("direct", "Qwen/Qwen2.5-7B-Instruct", "a09a35458c702b33eeacc393d103063234e8bc28",
                         {"quantization": None, "dtype": "bfloat16", "tensor_parallel": 1}),
          "llama3.3-70b": ("direct-70b", "casperhansen/llama-3.3-70b-instruct-awq", "64d255621f40b42adaf6d1f32a47e1d4534c0f14",
                           {"quantization": "awq_marlin", "dtype": "float16", "tensor_parallel": 2})}
PRE = re.compile(r"^\W*(here('s| is)|below is|the following is)\b.*:\s*$|^\W*(the )?(revised|corrected) summary\W*:?\s*$", re.I)
POST = re.compile(r"^\W*(note|notes|changes( made)?|explanation|i (made|have made|removed|changed|corrected|revised|deleted|kept))\b", re.I)


def prompt(source: str, summary: str) -> str:
    return (f"SOURCE DOCUMENT:\n{source}\n\nSUMMARY:\n{summary}\n\nRevise the summary so that it states only what the source document "
            "supports: fix the statements that the source does not support (correct or delete them), change as little as possible, and "
            "keep every other sentence exactly as it is. Output only the full revised summary as continuous prose.")


def clean(o: str) -> tuple:
    notes, lines = [], o.strip().split("\n")
    if lines and PRE.match(lines[0].strip()):
        lines = lines[1:]
        notes.append("preamble")
    x = "\n".join(lines).strip()
    paras = re.split(r"\n\s*\n", x)
    for i in range(1, len(paras)):
        if POST.match(paras[i].strip()):
            x = "\n\n".join(paras[:i]).strip()
            notes.append("trailing_note")
            break
    if not x:
        notes.append("empty")
    return x, notes


def run(model: str, hosts: str, p: str):
    from bridgesum.llm import VLLMModel
    system, mid, rev, kw = MODELS[model]
    suf = shard([])[1]
    todo = [h for h in hosts.split(",") if not (OUTPUTS / p / f"{system}_{h}{suf}.jsonl").exists()]
    if not todo:
        return
    log = get_logger(f"{system}_{p}{suf}")
    llm = VLLMModel(mid, gpu=0 if kw["tensor_parallel"] == 1 else None, max_model_len=CTX, revision=rev,
                    gpu_memory_utilization=float(os.environ.get("DIRECT_GPU_UTIL", 0.90)), **kw)
    tok = llm.llm.get_tokenizer()
    ntok = lambda t: len(tok(t, add_special_tokens=False).input_ids)
    proc = {d["doc_id"]: d["source"] for d in read_jsonl(DATA / "processed" / f"{p}.jsonl")}
    rows = {h: shard(read_jsonl(OUTPUTS / p / f"{h}.jsonl"))[0] for h in todo}
    prompts, meta = {}, {}
    for h, rs in rows.items():
        for r in rs:
            k = (h, r["doc_id"])
            src = proc[r["doc_id"]]
            ids = tok(src, add_special_tokens=False).input_ids
            kept = min(len(ids), max(0, CTX - REFINE_MAX - MARGIN - ntok(prompt("", r["summary"]))))
            meta[k] = {"src_tokens": len(ids), "src_kept": kept, "truncated": kept < len(ids)}
            if not r["summary"].strip():
                continue
            if ntok(r["summary"]) * 1.2 + 256 > REFINE_MAX:
                meta[k]["skipped_long"] = True
                continue
            prompts[k] = prompt(src if kept == len(ids) else tok.decode(ids[:kept], skip_special_tokens=True), r["summary"])
    ks = sorted(prompts, key=lambda k: (k[1], k[0]))
    outs = dict(zip(ks, llm.chat_many([(SYS, prompts[k]) for k in ks], REFINE_MAX)))
    llm.close()
    for h, rs in rows.items():
        out = []
        for r in rs:
            k = (h, r["doc_id"])
            raw = outs.get(k)
            summ, notes = clean(raw) if raw is not None else (r["summary"], [])
            summ = summ or r["summary"]
            out.append({"doc_id": r["doc_id"], "system": f"{system}_{h}", "host": h, "summary": summ, "words": len(summ.split()),
                        "called": raw is not None, "notes": notes, "raw": raw, **meta[k]})
        write_jsonl(OUTPUTS / p / f"{system}_{h}{suf}.jsonl", out)
        log.info("%s %s %s: %d docs, %d calls, %d truncated sources", system, h, p, len(out), sum(x["called"] for x in out),
                 sum(meta[h, x["doc_id"]]["truncated"] for x in out if x["called"]))


def merge(model: str, hosts: str, p: str):
    for h in hosts.split(","):
        print("merged", MODELS[model][0], h, len(merge_shards(OUTPUTS / p / f"{MODELS[model][0]}_{h}")))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "merge":
        merge(*a[1:4])
    else:
        run(*a[:3])
