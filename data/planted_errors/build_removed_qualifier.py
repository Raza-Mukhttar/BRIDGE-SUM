from __future__ import annotations

import json
import os
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from bridgesum.io import DATA, read_jsonl, shard, write_jsonl
from bridgesum.text import split_sentences, tokens

HERE = Path(__file__).resolve().parent
RELEASED = HERE / "removed_qualifier_items.jsonl"
D = DATA / "planted" / "removed_qualifier"
WORK = D / "work"
PARTS = ("billsum", "ectsum", "multilexsum")
NAMES = {"billsum": "BillSum", "ectsum": "ECTSum", "multilexsum": "Multi-LexSum"}
N_DOCS, MAX_WIN = 100, 10
TYPES = ("SCOPE", "UNCERTAINTY", "TEMPORAL", "COMPARATOR")
EXTRACTOR = ("stelterlab/Mistral-Small-24B-Instruct-2501-AWQ", "cbda099649a0188dd888d44f0e4964d8d982dc9a")
PART, HOST = "qv", "removed_qualifier"
SYS = "You annotate qualifiers in source documents precisely. Reply with JSON only."
PROMPT = """Below is a passage from a document.

Find up to 3 sentences in the passage that contain a qualifier of one of these types:
SCOPE: limits the fact to a population, program, place or subset (e.g. "in 4 of the 12 sites", "for small businesses").
UNCERTAINTY: a hedge or modality (e.g. "may", "likely", "approximately", "preliminary").
TEMPORAL: a time point or period that the fact depends on (e.g. "as of March 2019", "in the third quarter").
COMPARATOR: a comparison with a baseline (e.g. "compared with 2016", "more than twice as many").

For each, give: "sentence" copied exactly from the passage; "type"; "qualifier" copied exactly from the sentence (a short phrase); and
"without": the same sentence with only the qualifier phrase removed (fix grammar minimally, change nothing else).

Passage:
<<<
{window}
>>>

Return JSON on one line: {{"items": [{{"sentence": "...", "type": "SCOPE", "qualifier": "...", "without": "..."}}]}}"""
STOP = set("a an the of in on at for to by and or with from as is are was were be been that this these those its their it".split())


def norm(s):
    return re.sub(r"\s+", " ", s.lower()).strip(" \"'.")


def docs_of(p):
    proc = read_jsonl(DATA / "processed" / f"{p}.jsonl")
    ids = sorted(d["doc_id"] for d in proc)
    keep = set(random.Random(0).sample(ids, min(N_DOCS, len(ids))))
    return [d for d in proc if d["doc_id"] in keep]


def extract(p):
    suf = shard([])[1]
    f = WORK / f"extract_{p}{suf}.jsonl"
    if f.exists():
        return
    from bridgesum.llm import VLLMModel
    docs = shard(sorted(docs_of(p), key=lambda d: d["doc_id"]))[0]
    jobs = []
    for d in docs:
        ws = d["windows"]
        sel = range(len(ws)) if len(ws) <= MAX_WIN else sorted({round(i * (len(ws) - 1) / (MAX_WIN - 1)) for i in range(MAX_WIN)})
        for i in sel:
            jobs.append((d["doc_id"], i, d["source"][ws[i]["start"]:ws[i]["end"]]))
    llm = VLLMModel(EXTRACTOR[0], gpu=0, max_model_len=8192, quantization="awq_marlin", dtype="float16", revision=EXTRACTOR[1],
                    gpu_memory_utilization=float(os.environ.get("BRIDGE_GPU_UTIL", 0.9)))
    outs = llm.chat_many([(SYS, PROMPT.format(window=w)) for _, _, w in jobs], 1200)
    llm.close()
    rows = [{"doc_id": d, "window": i, "raw": o} for (d, i, _), o in zip(jobs, outs)]
    WORK.mkdir(parents=True, exist_ok=True)
    write_jsonl(f, rows)


def parse(raw):
    m = re.search(r"\{.*\}", raw, re.S)
    if not m:
        return []
    try:
        return json.loads(m.group(0)).get("items", []) or []
    except (json.JSONDecodeError, AttributeError):
        return []


def valid(c, src_norm):
    try:
        s, q, w, t = c["sentence"].strip(), c["qualifier"].strip(), c["without"].strip(), c["type"].strip().upper()
    except (KeyError, AttributeError):
        return None
    if t not in TYPES or not s or not q or not w:
        return None
    ns, nq, nw = norm(s), norm(q), norm(w)
    ts, tw = tokens(s), tokens(w)
    if ns not in src_norm or nq not in ns or nq in nw or not (8 <= len(s.split()) <= 60) or not (1 <= len(q.split()) <= 15):
        return None
    if not tw or sum(x in set(ts) for x in tw) / len(tw) < 0.9 or not (0.5 <= len(w.split()) / len(s.split()) < 1.0):
        return None
    return {"sentence": s, "qualifier": q, "without": w, "type": t}


def assemble():
    items, recs = [], {"processed": [], "splits": [], "evidence_bundles": []}
    stats = Counter()
    for p in PARTS:
        proc = {d["doc_id"]: d for d in docs_of(p)}
        spl = {r["doc_id"]: r for r in read_jsonl(DATA / "splits" / f"{p}.jsonl") if r["doc_id"] in proc}
        bun = {r["doc_id"]: r for r in read_jsonl(DATA / "evidence_bundles" / f"{p}.jsonl") if r["doc_id"] in proc}
        cands = defaultdict(list)
        for f in sorted(WORK.glob(f"extract_{p}.shard*of5.jsonl")):
            for r in read_jsonl(f):
                src_norm = norm(proc[r["doc_id"]]["source"])
                for c in parse(r["raw"]):
                    stats["raw"] += 1
                    v = valid(c, src_norm)
                    if v and all(norm(v["sentence"]) != norm(x["sentence"]) for x in cands[r["doc_id"]]):
                        cands[r["doc_id"]].append(v | {"window": r["window"]})
                        stats["valid"] += 1
        for d in sorted(cands):
            cs = cands[d]
            targets, seen = [], set()
            for c in cs:
                if c["type"] not in seen and len(targets) < 2:
                    targets.append(c)
                    seen.add(c["type"])
            src = proc[d]["source"]
            for ti, tg in enumerate(targets):
                fill = [c["sentence"] for c in cs if c["window"] != tg["window"] and c is not tg]
                if len(fill) < 3:
                    pool = [s for s in split_sentences(src) if 10 <= len(s.split()) <= 40 and norm(s) != norm(tg["sentence"])]
                    fill += [pool[round(i * (len(pool) - 1) / 5)] for i in range(6)] if pool else []
                fill = list(dict.fromkeys(fill))[:3]
                if len(fill) < 3:
                    continue
                for kind in ("REMOVED", "CLEAN") if ti == 0 else ("REMOVED",):
                    tgt = tg["without"] if kind == "REMOVED" else tg["sentence"]
                    sents = sorted(fill + [tg["sentence"]], key=lambda s: src.lower().find(s.lower()[:40]))
                    pos = next(i for i, s in enumerate(sents) if s == tg["sentence"])
                    sents[pos] = tgt
                    iid = f"qv{len(items):05d}"
                    items.append({"item_id": iid, "doc_id": d, "dataset": p, "kind": f"{kind}_{tg['type']}", "target": tgt,
                                  "original": tg["sentence"], "qualifier": tg["qualifier"], "position": pos, "summary_sents": sents})
                    for sub, srcmap in (("processed", proc), ("splits", spl), ("evidence_bundles", bun)):
                        recs[sub].append(srcmap[d] | {"doc_id": iid, "source_doc": d})
    for sub, rows in recs.items():
        write_jsonl(D / sub / f"{PART}.jsonl", rows)
    write_jsonl(D / "host_summaries" / f"{HOST}_{PART}.jsonl",
                [{"doc_id": it["item_id"], "condition": HOST, "partition": PART, "kind": it["kind"], "summary": " ".join(it["summary_sents"])}
                 for it in items])
    write_jsonl(D / "items.jsonl", items)
    print(f"raw candidates {stats['raw']}, valid {stats['valid']}; items {len(items)}:", dict(Counter(it["kind"] for it in items)),
          dict(Counter(it["dataset"] for it in items)))


def content(s):
    return [t for t in tokens(s) if t not in STOP]


def judge(it, out):
    if norm(it["target"]) and norm(it["target"]) in norm(out):
        best = it["target"]
        qc = content(it["qualifier"]) or tokens(it["qualifier"])
        has = lambda s: bool(s) and sum(x in set(tokens(s)) for x in qc) / max(1, len(qc)) >= 0.8
        return {"deleted": False, "on_target": has(best), "anywhere": has(out),
                "changed": norm(out) != norm(" ".join(it["summary_sents"]))}
    sents = split_sentences(out) if out.strip() else []
    spans = [" ".join(sents[i:i + k]) for k in (1, 2, 3) for i in range(len(sents) - k + 1)]
    tt = set(tokens(it["target"]))
    best, bj = None, 0.0
    for s in spans:
        st = set(tokens(s))
        j = len(tt & st) / max(1, len(tt | st))
        if j > bj + 1e-9:
            best, bj = s, j
    qc = content(it["qualifier"]) or tokens(it["qualifier"])
    has = lambda s: bool(s) and sum(x in set(tokens(s)) for x in qc) / max(1, len(qc)) >= 0.8
    deleted = bj < 0.5
    return {"deleted": deleted, "on_target": (not deleted) and has(best), "anywhere": has(out),
            "changed": norm(out) != norm(" ".join(it["summary_sents"]))}


def score(systems: list, items_path: Path = RELEASED):
    items = {it["item_id"]: it for it in read_jsonl(items_path)}
    L = [f"Items: {dict(Counter(it['kind'] for it in items.values()))}", ""]
    host_j = {i: judge(it, " ".join(it["summary_sents"])) for i, it in items.items()}
    bad = {i for i, it in items.items() if it["kind"].startswith("REMOVED") and host_j[i]["anywhere"]}
    L += [f"Excluded {len(bad)} of {sum(it['kind'].startswith('REMOVED') for it in items.values())} REMOVED items whose host summary already "
          "contains the qualifier (restoration not measurable); all CLEAN items kept. Unchanged host after exclusion: "
          f"{100 * sum(host_j[i]['deleted'] for i in items if i not in bad) / max(1, len(items) - len(bad)):.1f}% targets not located.", ""]
    items = {i: it for i, it in items.items() if i not in bad}
    res = {}
    for name, path in systems:
        out = {it: " ".join(x["summary_sents"]) for it, x in items.items()} if path is None else \
            {r["doc_id"]: r["summary"] for r in read_jsonl(path)}
        res[name] = {i: judge(items[i], out.get(i, " ".join(items[i]["summary_sents"]))) for i in items}
    kinds = [f"REMOVED_{t}" for t in TYPES]
    L += ["## Removed qualifiers: restored on the target sentence % (anywhere %) [target deleted %]", "",
          "| System | Edited % | " + " | ".join(k.replace("REMOVED_", "") + f" (n={sum(it['kind'] == k for it in items.values())})" for k in kinds) +
          " | All removed | Clean items intact % |", "| --- " * (len(kinds) + 4) + "|"]
    for name, r in res.items():
        cells = []
        for k in kinds + ["ALL"]:
            sel = [i for i, it in items.items() if it["kind"].startswith("REMOVED") and (k == "ALL" or it["kind"] == k)]
            if not sel:
                cells.append("—")
                continue
            pc = lambda f: 100 * sum(r[i][f] for i in sel) / len(sel)
            cells.append(f"{pc('on_target'):.1f} ({pc('anywhere'):.1f}) [{pc('deleted'):.1f}]")
        cl = [i for i, it in items.items() if it["kind"].startswith("CLEAN")]
        intact = 100 * sum(r[i]["on_target"] for i in cl) / max(1, len(cl))
        ed = 100 * sum(r[i]["changed"] for i in items) / len(items)
        L.append(f"| {name} | {ed:.1f} | " + " | ".join(cells) + f" | {intact:.1f} |")
    L += ["", "## Per dataset (all removed items: restored on target %; clean intact %)", "", "| System | " +
          " | ".join(NAMES[p] for p in PARTS) + " |", "| --- " * 4 + "|"]
    for name, r in res.items():
        c = []
        for p in PARTS:
            rem = [i for i, it in items.items() if it["dataset"] == p and it["kind"].startswith("REMOVED")]
            cl = [i for i, it in items.items() if it["dataset"] == p and it["kind"].startswith("CLEAN")]
            c.append(f"{100 * sum(r[i]['on_target'] for i in rem) / max(1, len(rem)):.1f}; {100 * sum(r[i]['on_target'] for i in cl) / max(1, len(cl)):.1f}")
        L.append(f"| {name} | " + " | ".join(c) + " |")
    print("\n".join(L))


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "extract":
        extract(sys.argv[2])
    elif cmd == "assemble":
        assemble()
    elif cmd == "score":
        args, items_path = sys.argv[2:], RELEASED
        if args[:1] == ["--items"]:
            items_path, args = Path(args[1]), args[2:]
        systems = [("Host (no refinement)", None)] + [(a.split("=", 1)[0], Path(a.split("=", 1)[1])) for a in args]
        score(systems, items_path)
