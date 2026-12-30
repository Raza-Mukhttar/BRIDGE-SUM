from __future__ import annotations

import json
import re
import os
import sys
from pathlib import Path
from statistics import mean

from bridgesum.io import OUTPUTS, read_jsonl, write_jsonl
from evaluation.scoring import load_docs, merge, split_reused, score_path, system_path

PREFIX = "alignscore"
CKPT_REPO, CKPT_FILE, CKPT_REVISION = "yzha/AlignScore", "AlignScore-large.ckpt", "8509e78d25bb914939fc585c626500c9b2944249"
ENCODER, ENCODER_REVISION = "FacebookAI/roberta-large", "722cf37b1afa9454edce342e7895e588b6ff1d59"
CACHE = Path(os.environ.get("BRIDGESUM_ALIGNSCORE_CACHE", OUTPUTS / "_alignscore_cache"))


def checkpoint_path() -> str:
    if os.environ.get("BRIDGESUM_ALIGNSCORE_CKPT"):
        return os.environ["BRIDGESUM_ALIGNSCORE_CKPT"]
    from huggingface_hub import hf_hub_download
    return hf_hub_download(CKPT_REPO, CKPT_FILE, revision=CKPT_REVISION)


class AlignScore:
    def __init__(self, device="cuda", batch_size=32):
        import torch
        from torch import nn
        from transformers import AutoConfig, AutoTokenizer, RobertaModel
        self.torch, self.device, self.bs = torch, device, batch_size
        self.tok = AutoTokenizer.from_pretrained(ENCODER, revision=ENCODER_REVISION)
        self.base = RobertaModel(AutoConfig.from_pretrained(ENCODER, revision=ENCODER_REVISION))
        self.tri = nn.Linear(self.base.config.hidden_size, 3)
        sd = torch.load(checkpoint_path(), map_location="cpu", weights_only=False)["state_dict"]
        base = {k[len("base_model."):]: v for k, v in sd.items() if k.startswith("base_model.")}
        miss, _ = self.base.load_state_dict(base, strict=False)
        miss = [k for k in miss if "position_ids" not in k]
        if miss:
            raise RuntimeError(f"AlignScore checkpoint: missing base weights {miss[:5]}")
        self.tri.load_state_dict({"weight": sd["tri_layer.weight"], "bias": sd["tri_layer.bias"]})
        self.base.to(device).eval()
        self.tri.to(device).eval()

    def _aligned(self, prem, hyp):
        out, ml = [], self.tok.model_max_length if self.tok.model_max_length < 10 ** 6 else 512
        for i in range(0, len(prem), self.bs):
            try:
                b = self.tok(prem[i:i + self.bs], hyp[i:i + self.bs], truncation="only_first", padding="max_length", max_length=ml,
                             return_tensors="pt")
            except Exception:
                print(f"ALIGNSCORE_FALLBACK longest_first batch of {len(prem[i:i + self.bs])} pairs", file=sys.stderr)
                b = self.tok(prem[i:i + self.bs], hyp[i:i + self.bs], truncation="longest_first", padding="max_length", max_length=ml,
                             return_tensors="pt")
            b = {k: v.to(self.device) for k, v in b.items()}
            with self.torch.no_grad():
                p = self.base(input_ids=b["input_ids"], attention_mask=b["attention_mask"]).pooler_output
                out += self.torch.softmax(self.tri(p), -1)[:, 0].float().cpu().tolist()
        return out

    @staticmethod
    def chunks(premise):
        from nltk.tokenize import sent_tokenize
        sents = sent_tokenize(premise) or [""]
        n = len(premise.strip().split()) // 350 + 1
        n = max(len(sents) // n, 1)
        return [" ".join(sents[i:i + n]) for i in range(0, len(sents), n)]

    def sentence_scores(self, chunks, sents):
        prem = [c for c in chunks for _ in sents]
        hyp = [s for _ in chunks for s in sents]
        sc = self._aligned(prem, hyp)
        return [max(sc[i * len(sents) + j] for i in range(len(chunks))) for j in range(len(sents))]

    def score(self, premise, hypo):
        from nltk.tokenize import sent_tokenize
        s = sent_tokenize(hypo)
        return mean(self.sentence_scores(self.chunks(premise), s)) if s else 0.0


HOST_SUFFIX = re.compile(r"(selfplan|cahm|cams)_(qwen2\.5-7b|llama3\.1-8b|llama3\.3-70b)$")


def host_of(system: str) -> str:
    m = HOST_SUFFIX.search(system)
    return m.group(0) if m else system


def load_cache(partition: str, group: str, added: bool = True) -> dict:
    out = {}
    d = CACHE / partition
    for f in sorted(d.glob(f"{group}.json")) + sorted(d.glob(f"{group}.shard*.json")) + (sorted(d.glob(f"{group}.added.json")) if added else []):
        for doc, sc in json.loads(f.read_text()).items():
            out.setdefault(doc, {}).update(sc)
    return out


def save_cache(partition: str, group: str, suffix: str, cache: dict) -> None:
    f = CACHE / partition / f"{group}{suffix.replace('.jsonl', '')}.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(cache))


def source_scores(model, source: str, sents: list, cache: dict, chunks: dict | None = None, key=None) -> list:
    miss = list(dict.fromkeys(s for s in sents if s not in cache))
    if miss:
        ch = chunks.setdefault(key, AlignScore.chunks(source)) if chunks is not None else AlignScore.chunks(source)
        for s, x in zip(miss, model.sentence_scores(ch, miss)):
            cache[s] = x
    return [cache[s] for s in sents]


def shard_ids(docs: dict) -> tuple:
    v = os.environ.get("CL_SHARD")
    k, n = map(int, v.split("/")) if v else (0, 1)
    return {d for i, d in enumerate(sorted(docs)) if i % n == k}, (f".shard{k}of{n}" if v else "")


def run(partition: str, system: str, reuse=None) -> list:
    from nltk.tokenize import sent_tokenize
    docs = {d: r["source"] for d, r in load_docs(partition).items()}
    ids, suf = shard_ids(docs)
    rows = [r for r in read_jsonl(system_path(partition, system)) if r["doc_id"] in ids]
    todo, copied = split_reused(partition, system, rows, PREFIX, reuse or [])
    group = host_of(system)
    cache, chunks, new = load_cache(partition, group), {}, {}
    m = AlignScore() if todo else None
    for r in todo:
        d = r["doc_id"]
        sents = sent_tokenize(r["summary"])
        c = cache.setdefault(d, {})
        source_scores(m, docs[d], sents, c, chunks, d)
        new[d] = {"doc_id": d, "alignscore": mean(c[s] for s in sents) if sents else 0.0, "n_sents": len(sents)}
    if todo:
        save_cache(partition, group, suf, {d: cache[d] for d in cache if d in ids})
    out = [copied.get(r["doc_id"]) or new[r["doc_id"]] for r in rows]
    write_jsonl(score_path(partition, PREFIX, system, suf), out)
    return out


def selftest():
    from nltk.tokenize import sent_tokenize
    m = AlignScore()
    src = ("The agency reviewed 120 contracts in 2018. It found that 30 contracts lacked required documentation. "
           "The report recommends that the agency update its guidance.")
    pairs = [("The agency reviewed 120 contracts in 2018.", "high"), ("The agency reviewed 500 contracts in 2010.", "low"),
             ("The report recommends that the agency update its guidance.", "high"), ("The report found no documentation problems.", "low")]
    for claim, want in pairs:
        print(f"{m.score(src, claim):.3f}  expected {want}: {claim}")
    summ = " ".join(c for c, _ in pairs)
    print(f"full {m.score(src, summ):.6f} vs per-sentence {mean(m.sentence_scores(AlignScore.chunks(src), sent_tokenize(summ))):.6f}")


def main():
    import argparse
    if sys.argv[1:] == ["--selftest"]:
        selftest()
        return
    ap = argparse.ArgumentParser(description='AlignScore (Zha et al., 2023): an independent faithfulness metric, never used inside Bridge-Sum.')
    ap.add_argument("partition")
    ap.add_argument("system")
    ap.add_argument("--reuse", nargs="*", default=[])
    ap.add_argument("--merge", action="store_true")
    a = ap.parse_args()
    if a.merge:
        print("merged", len(merge(PREFIX, a.partition, a.system)))
        return
    print(f"{PREFIX} {a.system}: {len(run(a.partition, a.system, a.reuse))} rows")


if __name__ == "__main__":
    main()
