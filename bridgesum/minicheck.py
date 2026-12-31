from __future__ import annotations

import os
from typing import List

import torch
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

from .text import split_sentences
from .llm import pick_gpu

MODEL_ID = "lytang/MiniCheck-Flan-T5-Large"
REVISION = "96eafd01cee2d16cf81aaa2fb226b14f422a37b3"
THRESHOLD = 0.5
CHUNK_TOKENS = 1500
MAX_LEN = 2048


class MiniCheck:
    def __init__(self, gpu: int | None = None, batch_size: int | None = None, bf16: bool = False):
        batch_size = batch_size or int(os.environ.get("CL_MINICHECK_BATCH", "16"))
        self.device = f"cuda:{pick_gpu(4) if gpu is None else gpu}"
        self.tok = AutoTokenizer.from_pretrained(MODEL_ID, revision=REVISION)
        self.model = AutoModelForSeq2SeqLM.from_pretrained(MODEL_ID, revision=REVISION, dtype=torch.bfloat16 if bf16 else torch.float32).to(self.device).eval()
        self.batch_size = batch_size
        self.calls = 0
        self._chunks = {}

    def _pieces(self, sentence: str) -> List[tuple]:
        ids = self.tok(sentence, add_special_tokens=False).input_ids
        if len(ids) <= CHUNK_TOKENS:
            return [(sentence, len(ids))]
        return [(self.tok.decode(ids[i:i + CHUNK_TOKENS]), len(ids[i:i + CHUNK_TOKENS]))
                for i in range(0, len(ids), CHUNK_TOKENS)]

    def chunks(self, doc: str) -> List[str]:
        if doc not in self._chunks:
            out, cur, n = [], [], 0
            for s in split_sentences(doc):
                for piece, k in self._pieces(s):
                    if cur and n + k > CHUNK_TOKENS:
                        out.append(" ".join(cur))
                        cur, n = [], 0
                    cur.append(piece)
                    n += k
            if cur:
                out.append(" ".join(cur))
            self._chunks[doc] = out or [doc]
        return self._chunks[doc]

    @torch.no_grad()
    def scores(self, doc: str, claims: List[str]) -> List[float]:
        if not claims:
            return []
        chunks = self.chunks(doc)
        pairs = [(ci, ch) for ci in range(len(claims)) for ch in chunks]
        probs = []
        for i in range(0, len(pairs), self.batch_size):
            batch = pairs[i:i + self.batch_size]
            texts = ["predict: " + ch + self.tok.eos_token + claims[ci] for ci, ch in batch]
            enc = self.tok(texts, max_length=MAX_LEN, truncation=True, padding=True, return_tensors="pt").to(self.device)
            dec = torch.zeros((enc["input_ids"].size(0), 1), dtype=torch.long, device=self.device)
            logits = self.model(**enc, decoder_input_ids=dec).logits.squeeze(1)
            p = torch.softmax(logits[:, [3, 209]].float(), dim=-1)[:, 1].cpu().tolist()
            probs += p
        self.calls += len(pairs)
        if os.environ.get("CL_MINICHECK_BATCH"):
            torch.cuda.empty_cache()
        best = [0.0] * len(claims)
        for (ci, _), p in zip(pairs, probs):
            best[ci] = max(best[ci], p)
        return best

    @torch.no_grad()
    def pair_scores(self, pairs: List[tuple], token_budget: int = 24576, max_batch: int = 128) -> List[float]:
        texts = ["predict: " + p + self.tok.eos_token + c for p, c in pairs]
        lens = [min(MAX_LEN, len(self.tok(t, add_special_tokens=False).input_ids) + 1) for t in texts]
        order = sorted(range(len(pairs)), key=lambda i: lens[i])
        out = [0.0] * len(pairs)
        i = 0
        while i < len(order):
            n = 1
            while i + n < len(order) and n < max_batch and lens[order[i + n]] * (n + 1) <= token_budget:
                n += 1
            idx = order[i:i + n]
            enc = self.tok([texts[j] for j in idx], max_length=MAX_LEN, truncation=True, padding=True, return_tensors="pt").to(self.device)
            dec = torch.zeros((enc["input_ids"].size(0), 1), dtype=torch.long, device=self.device)
            logits = self.model(**enc, decoder_input_ids=dec).logits.squeeze(1)
            for j, p in zip(idx, torch.softmax(logits[:, [3, 209]].float(), dim=-1)[:, 1].cpu().tolist()):
                out[j] = p
            i += n
        self.calls += len(pairs)
        torch.cuda.empty_cache()
        return out
