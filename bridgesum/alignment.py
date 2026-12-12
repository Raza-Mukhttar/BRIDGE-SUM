import re
import sys

import numpy as np

from .io import DATA, OUTPUTS, base_partition, get_logger, load_config, merge_shards, read_jsonl, shard, write_jsonl
from .text import sentence_spans, tokens

AL = DATA / "alignments"
AL_CFG = load_config("default")["alignment"]
ALIGNER = {"retriever": AL_CFG["retriever"], "retriever_revision": AL_CFG["retriever_revision"],
           "checker": "lytang/MiniCheck-Flan-T5-Large (bf16)", "tau_link": AL_CFG["tau_link"], "tau_sup": AL_CFG["tau_sup"],
           "k_units": AL_CFG["k_units"], "k_retr": AL_CFG["k_retr"], "version": "v1"}
NUM = re.compile(r"\d+(?:[.,]\d+)*")
MONTHS = "january february march april may june july august september october november december".split()
CUE = {"UNCERTAINTY": {"may", "might", "could", "likely", "unlikely", "possibly", "potentially", "uncertain", "unclear",
                       "preliminary", "estimated", "estimate", "approximately", "about", "roughly", "not", "unable"},
       "CONTRAST": {"however", "although", "but", "despite", "while", "whereas", "yet", "though", "nevertheless", "instead"}}


class Embedder:
    def __init__(self, device="cuda:0"):
        import torch
        from transformers import AutoModel, AutoTokenizer
        self.torch, self.device = torch, device
        self.tok = AutoTokenizer.from_pretrained(AL_CFG["retriever"], revision=AL_CFG["retriever_revision"])
        self.model = AutoModel.from_pretrained(AL_CFG["retriever"], revision=AL_CFG["retriever_revision"]).to(device).eval()

    def __call__(self, texts, batch=128):
        out = []
        with self.torch.no_grad():
            for i in range(0, len(texts), batch):
                enc = self.tok(texts[i:i + batch], padding=True, truncation=True, max_length=256, return_tensors="pt").to(self.device)
                h = self.model(**enc).last_hidden_state
                m = enc["attention_mask"].unsqueeze(-1).float()
                e = (h * m).sum(1) / m.sum(1).clamp(min=1e-9)
                out.append(self.torch.nn.functional.normalize(e, dim=-1).cpu().numpy())
        return np.concatenate(out) if out else np.zeros((0, 768), dtype=np.float32)


def decompose_summary(summary: str) -> list:
    return [{"claim_id": f"c{i + 1}", "text": t, "start": a, "end": b} for i, (a, b, t) in enumerate(sentence_spans(summary))]


def _nums(text):
    return {n.replace(",", "") for n in NUM.findall(text)}


def expressed(value: str, rtype: str, claim: str) -> bool:
    cl, vl = claim.lower(), value.lower()
    if vl in cl:
        return True
    ct = set(re.findall(r"[a-z0-9$%]+", cl))
    if rtype == "QUANTITY" or (rtype in ("COMPARATOR", "SCOPE") and _nums(value)):
        vn = _nums(value)
        if vn:
            return vn <= _nums(claim)
    if rtype == "TEMPORAL":
        keys = {w for w in re.findall(r"[a-z0-9]+", vl) if re.fullmatch(r"(19|20)\d\d", w) or w in MONTHS}
        if keys:
            return keys <= ct
    if rtype in CUE:
        vt = set(re.findall(r"[a-z]+", vl))
        cues = vt & CUE[rtype]
        content = set(tokens(value)) - CUE[rtype]
        if cues and not (cues & ct):
            return False
        if not content:
            return bool(cues & ct)
        return len(content & ct) / len(content) >= 0.5
    content = set(tokens(value))
    return bool(content) and len(content & ct) / len(content) >= 0.5


def evidence_context(doc, bundle) -> str:
    sids = sorted({s for e in bundle["evidence"] for s in e["sentence_ids"]})
    keep = sorted({x for s in sids for x in (s - 1, s, s + 1) if 0 <= x < len(doc["sentences"])})
    return " ".join(doc["source"][doc["sentences"][x]["start"]:doc["sentences"][x]["end"]] for x in keep)


def best_window(doc, claim_text) -> str:
    ct = set(tokens(claim_text))
    best = max(doc["windows"], key=lambda w: len(ct & set(tokens(doc["source"][w["start"]:w["end"]]))))
    return doc["source"][best["start"]:best["end"]]


def plan_pairs(doc, summary, bundles, emb):
    claims = decompose_summary(summary)
    if not claims or not bundles:
        return claims, [], [], {}
    ce = emb([c["text"] for c in claims])
    be = emb([b["proposition"] for b in bundles])
    sim = ce @ be.T
    k = AL_CFG["k_retr"]
    near = [list(np.argsort(-sim[i])[:k]) for i in range(len(claims))]
    top = sorted(range(len(bundles)), key=lambda j: -bundles[j]["importance"])[:AL_CFG["k_units"]]
    units = sorted(set(top) | {j for n in near for j in n})
    pairs, keys = [], []
    for j in units:
        top3 = sorted(np.argsort(-sim[:, j])[:3])
        pairs.append((" ".join(claims[i]["text"] for i in top3), bundles[j]["proposition"]))
        keys.append(("cov", j, None))
    ctx = {}
    for i, c in enumerate(claims):
        for j in near[i]:
            ctx.setdefault(j, evidence_context(doc, bundles[j]))
            pairs.append((c["text"], bundles[j]["proposition"]))
            keys.append(("c2p", j, i))
            pairs.append((ctx[j], c["text"]))
            keys.append(("e2c", j, i))
        pairs.append((best_window(doc, c["text"]), c["text"]))
        keys.append(("w2c", None, i))
    return claims, pairs, keys, {"sim": sim, "near": near, "units": units}


def assemble(doc_id, condition, claims, bundles, keys, scores, aux):
    if not claims or not bundles:
        return {"doc_id": doc_id, "condition": condition, "claims": claims, "units": [], "aligner": ALIGNER}
    sim, near, units = aux["sim"], aux["near"], aux["units"]
    cov, c2p, e2c, w2c = {}, {}, {}, {}
    for (kind, j, i), s in zip(keys, scores):
        {"cov": cov, "c2p": c2p, "e2c": e2c, "w2c": w2c}[kind][(j, i) if kind != "cov" else j] = s
    tau = AL_CFG["tau_link"]
    for i, c in enumerate(claims):
        sup = [e2c[(j, i)] for j in near[i]] + [w2c[(None, i)]]
        c["support"] = round(max(sup), 4)
        c["retrieved"] = [{"bundle": bundles[j]["claim_id"], "score": round(max(c2p[(j, i)], e2c[(j, i)]), 4),
                           "c2p": round(c2p[(j, i)], 4), "e2c": round(e2c[(j, i)], 4), "cos": round(float(sim[i, j]), 4),
                           "linked": max(c2p[(j, i)], e2c[(j, i)]) >= tau} for j in near[i]]
    linked = {}
    for i, c in enumerate(claims):
        for j in near[i]:
            s = max(c2p[(j, i)], e2c[(j, i)])
            if s >= tau and (j not in linked or s > linked[j][1]):
                linked[j] = (i, s)
    out_units = []
    for j in units:
        b = bundles[j]
        covered = cov[j] >= tau
        if j in linked:
            ci, ls = linked[j]
        elif covered:
            ci, ls = int(np.argmax(sim[:, j])), cov[j]
        else:
            ci, ls = None, 0.0
        rel = []
        for r in b["relations"]:
            at = None
            if ci is not None and expressed(r["relation_value"], r["relation_type"], claims[ci]["text"]):
                at = claims[ci]["claim_id"]
            else:
                others = [c["claim_id"] for c in claims if expressed(r["relation_value"], r["relation_type"], c["text"])]
                at = others[0] if others else None
            rel.append({"relation_type": r["relation_type"], "relation_value": r["relation_value"], "attached_to": at})
        out_units.append({"bundle": b["claim_id"], "importance": b["importance"], "coverage": round(cov[j], 4),
                          "covered": covered, "claim": claims[ci]["claim_id"] if ci is not None else None,
                          "link_score": round(float(ls), 4), "near_claim": claims[int(np.argmax(sim[:, j]))]["claim_id"],
                          "near_cos": round(float(np.max(sim[:, j])), 4), "relations": rel})
    return {"doc_id": doc_id, "condition": condition, "claims": claims, "units": out_units, "aligner": ALIGNER}


def align_rows(rows, condition, partition, docs, bundles, emb, mc, log=None, chunk=25):
    out = []
    for i in range(0, len(rows), chunk):
        batch = []
        for r in rows[i:i + chunk]:
            bl = bundles.get(r["doc_id"], [])
            claims, pairs, keys, aux = plan_pairs(docs[r["doc_id"]], r["summary"], bl, emb)
            batch.append((r, bl, claims, pairs, keys, aux))
        scores = iter(mc.pair_scores([p for b in batch for p in b[3]]))
        for r, bl, claims, pairs, keys, aux in batch:
            sc = [next(scores) for _ in pairs]
            out.append(assemble(r["doc_id"], condition, claims, bl, keys, sc, aux))
        if log:
            log.info("%s %s: %d / %d", condition, partition, min(i + chunk, len(rows)), len(rows))
    return out


def load_docs_bundles(partition):
    docs = {d["doc_id"]: d for d in read_jsonl(DATA / "processed" / f"{base_partition(partition)}.jsonl")}
    bundles = {r["doc_id"]: r["bundles"] for r in read_jsonl(DATA / "evidence_bundles" / f"{partition}.jsonl")}
    return docs, bundles


def align(hosts: str, partition: str):
    from .minicheck import MiniCheck
    docs, bundles = load_docs_bundles(partition)
    emb, mc = Embedder(), MiniCheck(gpu=0, bf16=True)
    for host in hosts.split(","):
        log = get_logger(f"align_{host}_{partition}")
        rows, suf = shard([{"doc_id": r["doc_id"], "summary": r["summary"]} for r in read_jsonl(OUTPUTS / base_partition(partition) / f"{host}.jsonl")])
        out_path = AL / f"{host}_{partition}{suf}.jsonl"
        if out_path.exists():
            continue
        write_jsonl(out_path, align_rows(rows, host, partition, docs, bundles, emb, mc, log))


if __name__ == "__main__":
    cmd, hosts, part = sys.argv[1], sys.argv[2], sys.argv[3]
    if cmd == "align":
        align(hosts, part)
    else:
        for h in hosts.split(","):
            print("merged", h, len(merge_shards(AL / f"{h}_{part}")))
