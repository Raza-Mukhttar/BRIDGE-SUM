import hashlib
import json
import os
import re
import sys
from collections import Counter
from dataclasses import asdict
from statistics import mean

from .bundles import RELATION_TYPES, EvidenceBundle, Relation, Span, confidence, importance
from .io import DATA, get_logger, load_config, merge_shards, read_jsonl, shard, write_jsonl
from .text import sentence_spans, tokens

CFG = load_config("default")
PRE, EX = CFG["preprocess"], CFG["extraction"]
EB = DATA / "evidence_bundles"
EXTRACTOR = {"model": EX["model"], "revision": EX["revision"], "max_model_len": EX["max_model_len"],
             "max_new_tokens": EX["max_new_tokens"], "temperature": EX["temperature"], "max_propositions": EX["max_propositions"]}
FUZZY, JACCARD, ENTAIL, MAX_RUN = EX["fuzzy_quote"], EX["merge_jaccard"], EX["screening_threshold"], EX["max_quote_run"]
DEGEN = re.compile(r"\b(\w+)(?:\s+\1\b){2,}|(\(\s*){3,}")
KEY_HEADING = re.compile(r"summary|found|finding|conclusion|recommend|result|highlights", re.I)
HEADING = re.compile(r"^(?:[A-Z][A-Za-z0-9 ,'&/\-]{2,80}|\d+(\.\d+)*\s+[A-Z].{2,80})$")

SYSTEM = "You extract source-anchored evidence from government reports. Reply with JSON only."
PROMPT = """Below is an excerpt from a government report{section}.

List the salient factual propositions stated in the excerpt: the findings, figures, actions, recommendations and conclusions that a careful summary of the report might need. For each proposition give:
- "proposition": one self-contained sentence restating the fact in plain words; where the excerpt allows, replace pronouns and acronyms with the entity they refer to.
- "evidence": the source sentence(s) that state the fact, copied verbatim from the excerpt (one or two sentences).
- "relations": the qualifiers that bind to this proposition, each with a "type" from the list below and a "value" copied verbatim from the evidence (a short phrase). Use [] if there are none.

Relation types:
SCOPE: the population, program, location or subset the fact is limited to (e.g. "in 4 of the 12 selected sites", "for small businesses").
UNCERTAINTY: hedges and modality (e.g. "may", "could not determine", "likely", "preliminary").
COMPARATOR: a comparison against a baseline or another quantity (e.g. "compared with fiscal year 2016", "more than twice as many").
TEMPORAL: a time point, period or sequence (e.g. "as of March 2019", "since 2010").
ATTRIBUTION: who states, reports, estimates or recommends it (e.g. "according to DOD officials", "GAO recommends").
CONTRAST: a concession or opposing condition (e.g. "although", "however", "despite the increase").
QUANTITY: a number, amount, percentage or unit (e.g. "$1.2 billion", "about 30 percent").
REFERENCE: the full name of an entity the proposition refers to by acronym or description (e.g. "the Department of Veterans Affairs").

Rules: at most {k} propositions, most important first; skip boilerplate (auditing-standards statements, contact information, report structure); never state anything the excerpt does not say; copy evidence and values exactly, character for character.

Excerpt:
<<<
{window}
>>>

Return compact JSON on a single line, without indentation: {{"propositions": [{{"proposition": "...", "evidence": ["..."], "relations": [{{"type": "QUANTITY", "value": "..."}}]}}]}}"""


def prompt_hash() -> str:
    spec = json.dumps({"system": SYSTEM, "prompt": PROMPT, "extractor": EXTRACTOR}, sort_keys=True)
    return hashlib.sha256(spec.encode()).hexdigest()[:16]


def extraction_prompt(window_text: str, section: str) -> str:
    sec = f' (section: "{section}")' if section else ""
    return PROMPT.format(section=sec, k=EXTRACTOR["max_propositions"], window=window_text)


def windows(sents, size, stride):
    out, i, wid = [], 0, 0
    while i < len(sents):
        j, n = i, 0
        while j < len(sents) and n + len(sents[j][2].split()) <= size:
            n += len(sents[j][2].split())
            j += 1
        j = max(j, i + 1)
        out.append({"window_id": wid, "first_sid": i, "last_sid": j - 1, "start": sents[i][0], "end": sents[j - 1][1]})
        wid += 1
        k, adv = i, 0
        while k < j and adv < stride:
            adv += len(sents[k][2].split())
            k += 1
        i = max(k, i + 1)
    return out


def prepare(partition: str):
    out = []
    for r in read_jsonl(DATA / "splits" / f"{partition}.jsonl"):
        text = re.sub(r"[ \t]+", " ", r["source"]).strip()
        text = re.sub(r"\n{3,}", "\n\n", text)
        sents = sentence_spans(text)
        sections, current = [], ""
        sent_rows = []
        for sid, (a, b, s) in enumerate(sents):
            if PRE["keep_section_headings"] and HEADING.match(s) and len(s.split()) <= 12:
                current = s
                sections.append({"heading": s, "first_sid": sid})
            sent_rows.append({"sid": sid, "start": a, "end": b, "section": current})
        out.append({"doc_id": r["doc_id"], "partition": partition, "source": text, "reference": r["reference"],
                    "words": len(text.split()), "sentences": sent_rows, "sections": sections,
                    "windows": windows(sents, PRE["window_words"], PRE["window_stride"])})
    write_jsonl(DATA / "processed" / f"{partition}.jsonl", out)
    print(f"{partition}: {len(out)} documents")


def extract(partition: str):
    from .llm import VLLMModel
    log = get_logger(f"extract_{partition}")
    h = prompt_hash()
    docs, suf = shard(read_jsonl(DATA / "processed" / f"{partition}.jsonl"))
    out_path = EB / "raw" / f"{partition}{suf}.jsonl"
    done = {(r["doc_id"], r["window_id"]) for r in read_jsonl(out_path)} if out_path.exists() else set()
    jobs = [(d, w) for d in docs for w in d["windows"] if (d["doc_id"], w["window_id"]) not in done]
    log.info("%s%s: %d docs, %d windows to extract (%d cached), prompt %s", partition, suf, len(docs), len(jobs), len(done), h)
    if not jobs:
        return
    m = VLLMModel(EX["model"], gpu=0, max_model_len=EX["max_model_len"], quantization=None, dtype="bfloat16",
                  revision=EX["revision"], gpu_memory_utilization=float(os.environ.get("BRIDGE_GPU_UTIL", "0.92")))
    rows = list(read_jsonl(out_path)) if done else []
    for i in range(0, len(jobs), 2000):
        batch = jobs[i:i + 2000]
        prompts = [(SYSTEM, extraction_prompt(d["source"][w["start"]:w["end"]], d["sentences"][w["first_sid"]]["section"]))
                   for d, w in batch]
        raws = m.chat_many(prompts, EX["max_new_tokens"])
        rows += [{"doc_id": d["doc_id"], "window_id": w["window_id"], "prompt_hash": h, "raw": r} for (d, w), r in zip(batch, raws)]
        write_jsonl(out_path, rows)
        log.info("%s%s: %d / %d windows", partition, suf, min(i + 2000, len(jobs)), len(jobs))
    log.info("extractor calls %d, GPU-seconds %.0f", m.calls, m.gpu_seconds)
    m.close()


def parse(raw: str):
    from .llm import extract_json
    obj = extract_json(raw)
    if isinstance(obj, dict) and isinstance(obj.get("propositions"), list):
        return obj["propositions"], "ok"
    s = raw[raw.find("{"):] if "{" in raw else ""
    for cut in [m.end() for m in re.finditer(r"\}\s*\]\s*\}", s)][::-1] + [m.end() for m in re.finditer(r"\}", s)][::-1][:40]:
        try:
            obj = json.loads(s[:cut] + "]}")
            if isinstance(obj, dict) and isinstance(obj.get("propositions"), list):
                return obj["propositions"], "salvaged"
        except json.JSONDecodeError:
            continue
    return [], "failed"


def _norm_map(text: str):
    out, idx, prev_space = [], [], True
    for i, ch in enumerate(text):
        if ch.isspace():
            if not prev_space:
                out.append(" ")
                idx.append(i)
            prev_space = True
        else:
            for c in ch.lower():
                out.append(c)
                idx.append(i)
            prev_space = False
    return "".join(out), idx


def _norm(text: str) -> str:
    return " ".join(text.lower().split())


def _grams(text: str, n: int = 4):
    w = re.findall(r"[a-z0-9$%]+", text.lower())
    return {tuple(w[i:i + n]) for i in range(len(w) - n + 1)}


def locate(quote: str, doc: dict, w: dict, wnorm):
    q = _norm(quote.strip().strip('"').strip())
    if len(q) < 8:
        return None
    norm, idx = wnorm
    k = norm.find(q)
    if k >= 0:
        a, b = w["start"] + idx[k], w["start"] + idx[k + len(q) - 1] + 1
        sids = [s["sid"] for s in doc["sentences"][w["first_sid"]:w["last_sid"] + 1] if s["start"] < b and s["end"] > a]
        return Span(a, b, sids, doc["source"][a:b]), True
    qg = _grams(q)
    if len(qg) < 2:
        return None
    sents = doc["sentences"][w["first_sid"]:w["last_sid"] + 1]
    best = (0.0, None)
    for run in range(MAX_RUN):
        for i in range(len(sents) - run):
            sg = _grams(doc["source"][sents[i]["start"]:sents[i + run]["end"]])
            ov = len(qg & sg) / len(qg)
            if ov > best[0] + 1e-9:
                best = (ov, (i, i + run))
    if best[0] >= FUZZY:
        i, j = best[1]
        a, b = sents[i]["start"], sents[j]["end"]
        return Span(a, b, [s["sid"] for s in sents[i:j + 1]], doc["source"][a:b]), False
    return None


def bind_relation(rel, doc, w, wnorm, evidence):
    if not isinstance(rel, dict):
        return None
    rtype, value = str(rel.get("type", "")).strip().upper(), str(rel.get("value", "")).strip().strip('"')
    if rtype not in RELATION_TYPES or not value:
        return None
    v = _norm(value)
    norm, idx = wnorm
    ev_ranges = [(e.start - w["start"], e.end - w["start"]) for e in evidence]
    hits = [m.start() for m in re.finditer(re.escape(v), norm)] if v else []
    if hits:
        inside = [k for k in hits if any(a <= idx[k] < b for a, b in ev_ranges)]
        k = (inside or hits)[0]
        a, b = w["start"] + idx[k], w["start"] + idx[k + len(v) - 1] + 1
        sids = [s["sid"] for s in doc["sentences"][w["first_sid"]:w["last_sid"] + 1] if s["start"] < b and s["end"] > a]
        return Relation(rtype, doc["source"][a:b], [Span(a, b, sids, doc["source"][a:b])], 1.0)
    vt = set(tokens(value)) or set(re.findall(r"[a-z0-9$%]+", v))
    et = set(re.findall(r"[a-z0-9$%]+", " ".join(e.text for e in evidence).lower()))
    if vt and len(vt & et) / len(vt) >= FUZZY:
        return Relation(rtype, value, [Span(e.start, e.end, e.sentence_ids, e.text) for e in evidence], 0.5)
    return None


def dedup_relations(rels):
    kept = []
    for r in rels:
        a, b = r.evidence[0].start, r.evidence[-1].end
        if not any(k.relation_type == r.relation_type and k.evidence[0].start < b and a < k.evidence[-1].end for k in kept):
            kept.append(r)
    return kept


def jaccard(a: set, b: set) -> float:
    return len(a & b) / len(a | b) if a | b else 0.0


def build_doc(doc: dict, raws: dict, h: str):
    stats = Counter()
    cands = []
    for w in doc["windows"]:
        raw = raws.get(w["window_id"])
        if raw is None:
            stats["windows_missing"] += 1
            continue
        props, how = parse(raw)
        stats[f"parse_{how}"] += 1
        wnorm = _norm_map(doc["source"][w["start"]:w["end"]])
        for rank, p in enumerate(props):
            if not isinstance(p, dict) or not str(p.get("proposition", "")).strip() or DEGEN.search(str(p["proposition"])):
                stats["malformed"] += 1
                continue
            stats["raw"] += 1
            quotes = p.get("evidence") or []
            quotes = [quotes] if isinstance(quotes, str) else [q for q in quotes if isinstance(q, str)]
            located = [x for x in (locate(q, doc, w, wnorm) for q in quotes) if x]
            if not located:
                stats["dropped_unverified"] += 1
                continue
            ev = [s for s, _ in located]
            rels = dedup_relations([r for r in (bind_relation(x, doc, w, wnorm, ev) for x in (p.get("relations") or [])) if r])
            stats["relations_raw"] += len(p.get("relations") or [])
            stats["relations_kept"] += len(rels)
            cands.append({"proposition": " ".join(str(p["proposition"]).split()), "evidence": ev, "relations": rels,
                          "exact": mean(e for _, e in located), "rank": 1 - rank / max(1, len(props)),
                          "windows": [w["window_id"]], "toks": set(tokens(str(p["proposition"])))})
    merged = []
    for c in cands:
        tgt = next((m for m in merged if jaccard(c["toks"], m["toks"]) >= JACCARD), None)
        if tgt is None:
            merged.append(c)
            continue
        stats["merged_duplicates"] += 1
        seen = {(e.start, e.end) for e in tgt["evidence"]}
        tgt["evidence"] += [e for e in c["evidence"] if (e.start, e.end) not in seen]
        tgt["relations"] = dedup_relations(tgt["relations"] + c["relations"])
        tgt["windows"] = sorted(set(tgt["windows"] + c["windows"]))
        tgt["rank"], tgt["exact"] = max(tgt["rank"], c["rank"]), max(tgt["exact"], c["exact"])
        if len(c["proposition"]) > len(tgt["proposition"]) and len(c["relations"]) >= len(tgt["relations"]):
            tgt["proposition"], tgt["toks"] = c["proposition"], c["toks"]
    for m in merged:
        m["evidence"].sort(key=lambda e: e.start)
    merged.sort(key=lambda m: m["evidence"][0].start)
    return merged, stats


def context(doc: dict, ev: list) -> str:
    sids = sorted({s for e in ev for s in e.sentence_ids})
    lo, hi = max(0, sids[0] - 1), min(len(doc["sentences"]) - 1, sids[-1] + 1)
    keep = sorted({x for s in sids for x in (s - 1, s, s + 1) if lo <= x <= hi})
    return " ".join(doc["source"][doc["sentences"][x]["start"]:doc["sentences"][x]["end"]] for x in keep)


def build(partition: str):
    from .minicheck import MiniCheck
    log = get_logger(f"bundle_build_{partition}")
    h = prompt_hash()
    docs, suf = shard(read_jsonl(DATA / "processed" / f"{partition}.jsonl"))
    raw_rows = {}
    for p in sorted((EB / "raw").glob(f"{partition}.shard*.jsonl")) or [EB / "raw" / f"{partition}.jsonl"]:
        for r in read_jsonl(p):
            assert r["prompt_hash"] == h, f"raw reply with a stale prompt hash in {p}"
            raw_rows.setdefault(r["doc_id"], {})[r["window_id"]] = r["raw"]
    built = [(d,) + build_doc(d, raw_rows.get(d["doc_id"], {}), h) for d in docs]
    mc = MiniCheck(gpu=0)
    pairs = [(context(d, m["evidence"]), m["proposition"]) for d, merged, _ in built for m in merged]
    log.info("%s%s: screening %d propositions", partition, suf, len(pairs))
    ent = iter(mc.pair_scores(pairs))
    out, total = [], Counter()
    for d, merged, stats in built:
        scores = [next(ent) for _ in merged]
        keep = [(m, s) for m, s in zip(merged, scores) if s >= ENTAIL]
        stats["dropped_unentailed"] = len(merged) - len(keep)
        imp = importance(d, [m for m, _ in keep], EX["importance_weights"], KEY_HEADING)
        bundles = []
        for i, ((m, s), (sc, parts, heading)) in enumerate(zip(keep, imp)):
            conf = confidence(m["exact"], len(m["windows"]), s)
            b = EvidenceBundle(doc_id=d["doc_id"], claim_id=f"{d['doc_id']}-b{i:04d}", proposition=m["proposition"],
                               relations=m["relations"], evidence=m["evidence"], importance=round(sc, 4),
                               confidence=round(conf, 4), section=heading)
            bundles.append(asdict(b) | {"entailment": round(s, 4), "evidence_exact": round(m["exact"], 3), "windows": m["windows"],
                                        "importance_parts": {k: round(v, 4) for k, v in parts.items()}})
        stats["bundles"] = len(bundles)
        total.update(stats)
        out.append({"doc_id": d["doc_id"], "partition": partition, "prompt_hash": h, "n_windows": len(d["windows"]),
                    "n_sentences": len(d["sentences"]), "stats": dict(stats), "bundles": bundles})
    write_jsonl(EB / f"{partition}{suf}.jsonl", out)
    log.info("%s%s: %s", partition, suf, dict(total))


if __name__ == "__main__":
    cmd, part = sys.argv[1], sys.argv[2]
    if cmd == "prepare":
        prepare(part)
    elif cmd == "extract":
        extract(part)
    elif cmd == "build":
        build(part)
    elif cmd == "merge":
        print("merged", len(merge_shards(EB / part)))
