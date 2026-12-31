from __future__ import annotations

import gc
import json
import os
import re
import subprocess
import time

import torch


def _visible():
    cvd = os.environ.get("CUDA_VISIBLE_DEVICES", "").strip()
    return [int(x) for x in cvd.split(",") if x.strip()] if cvd else None


def physical(logical: int) -> int:
    vis = _visible()
    return vis[logical] if vis else logical


def pick_gpu(need_gb: float, avoid=()) -> int:
    out = subprocess.run(["nvidia-smi", "--query-gpu=index,memory.free", "--format=csv,noheader,nounits"],
                         capture_output=True, text=True, check=True).stdout
    free_gb = {int(i): int(m) / 1024 for i, m in (l.split(",") for l in out.strip().splitlines())}
    vis = _visible()
    allowed = vis if vis is not None else sorted(free_gb)
    ok = {p: free_gb[p] for p in allowed if free_gb.get(p, 0) >= need_gb and p not in avoid}
    if not ok:
        raise RuntimeError(f"no allowed GPU {allowed} with {need_gb} GB free: {free_gb}")
    best = max(ok, key=ok.get)
    return vis.index(best) if vis is not None else best


class VLLMModel:
    def __init__(self, model_id: str, gpu: int | None = None, max_model_len: int = 8192,
                 gpu_memory_utilization: float = 0.92, quantization: str | None = "awq_marlin", dtype: str = "float16",
                 tensor_parallel: int = 1, revision: str | None = None, chat_kwargs: dict | None = None):
        if tensor_parallel == 1:
            os.environ["CUDA_VISIBLE_DEVICES"] = str(physical(pick_gpu(45) if gpu is None else gpu))
        if "VLLM_PORT" not in os.environ:
            gpu0 = int(os.environ.get("CUDA_VISIBLE_DEVICES", "0").split(",")[0] or 0)
            os.environ["VLLM_PORT"] = str(30000 + 1000 * gpu0 + (os.getpid() % 900))
        from vllm import LLM, SamplingParams
        self.model_id = model_id
        self.chat_kwargs = chat_kwargs or {}
        self.llm = LLM(model=model_id, revision=revision, quantization=quantization, dtype=dtype, max_model_len=max_model_len,
                       gpu_memory_utilization=gpu_memory_utilization, enforce_eager=True, seed=0,
                       tensor_parallel_size=tensor_parallel)
        self._params = SamplingParams
        self.n_gpus = tensor_parallel
        self.calls, self.gpu_seconds = 0, 0.0

    def chat_many(self, pairs, max_new_tokens: int = 768, **sampling) -> list:
        msgs = [[{"role": "system", "content": s}] + (u if isinstance(u, list) else [{"role": "user", "content": u}]) for s, u in pairs]
        params = self._params(**({"temperature": 0.0, "max_tokens": max_new_tokens} | sampling))
        t0 = time.time()
        outs = self.llm.chat(msgs, params, use_tqdm=False, chat_template_kwargs=self.chat_kwargs or None)
        self.calls += len(msgs)
        self.gpu_seconds += (time.time() - t0) * self.n_gpus
        return [o.outputs[0].text.strip() for o in outs]

    def chat(self, system: str, user: str, max_new_tokens: int = 768) -> str:
        return self.chat_many([(system, user)], max_new_tokens)[0]

    def chat_json(self, system: str, user: str, max_new_tokens: int = 768):
        raw = self.chat(system, user, max_new_tokens)
        return extract_json(raw), raw

    def chat_json_many(self, system: str, users, max_new_tokens: int = 768, batch_size: int = 0):
        raws = self.chat_many([(system, u) for u in users], max_new_tokens)
        return [(extract_json(r), r) for r in raws]

    def close(self) -> None:
        from vllm.distributed.parallel_state import destroy_distributed_environment, destroy_model_parallel
        try:
            self.llm.llm_engine.engine_core.shutdown()
        except Exception:
            pass
        del self.llm
        destroy_model_parallel()
        destroy_distributed_environment()
        gc.collect()
        torch.cuda.empty_cache()
        try:
            t0 = time.time()
            while time.time() - t0 < 120:
                free, total = torch.cuda.mem_get_info()
                if free > total * 0.85:
                    break
                time.sleep(2)
        except Exception:
            pass


def extract_json(raw: str):
    text = re.sub(r"```(?:json)?", "", raw)
    for open_c, close_c in (("{", "}"), ("[", "]")):
        start = text.find(open_c)
        while start != -1:
            depth = 0
            for i in range(start, len(text)):
                if text[i] == open_c:
                    depth += 1
                elif text[i] == close_c:
                    depth -= 1
                    if depth == 0:
                        try:
                            return json.loads(text[start:i + 1])
                        except json.JSONDecodeError:
                            break
            start = text.find(open_c, start + 1)
    return None


def extract_strings(raw: str) -> list:
    try:
        val = json.loads(re.sub(r"```(?:json)?", "", raw).strip())
        if isinstance(val, list):
            return [s.strip() for s in val if isinstance(s, str) and s.strip()]
    except json.JSONDecodeError:
        pass
    out = []
    for line in re.sub(r"```(?:json)?", "", raw).splitlines():
        line = line.strip().rstrip(",")
        if not line or line in ("[", "]"):
            continue
        try:
            val = json.loads(line)
        except json.JSONDecodeError:
            val = re.sub(r'^(\d+[.)]|[-*•])\s*', "", line).strip().strip('"')
        out += [s.strip() for s in (val if isinstance(val, list) else [val]) if isinstance(s, str) and s.strip()]
    return out
