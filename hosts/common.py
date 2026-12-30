from __future__ import annotations

import re
import sys

from baselines.truncation import CTX, HOST_MAX_NEW, host_fitter
from bridgesum.io import DATA, OUTPUTS, get_logger, merge_shards, read_jsonl, shard, write_jsonl
from bridgesum.text import tokens

WRITERS = {"qwen2.5-7b": ("Qwen/Qwen2.5-7B-Instruct", "a09a35458c702b33eeacc393d103063234e8bc28", None, 1),
           "llama3.1-8b": ("meta-llama/Llama-3.1-8B-Instruct", "0e9e39f249a16976918f6564b8830bc894c89659", None, 1),
           "llama3.3-70b": ("casperhansen/llama-3.3-70b-instruct-awq", "64d255621f40b42adaf6d1f32a47e1d4534c0f14", "awq_marlin", 2)}
METHODS = ("selfplan", "cahm", "cams")
LARGE_WRITER_METHODS = ("selfplan", "cams")

TARGET_WORDS = 300
MAX_NEW_TOKENS = HOST_MAX_NEW
REPETITION_PENALTY = 1.05
SYSTEM = "You are a careful summarizer of U.S. government reports. You write continuous prose paragraphs only: never headings, bullet points, numbered lists, bold text or markdown."
INSTRUCTION = "Summarize the following government report in about {target_words} words, as continuous prose paragraphs with no headings, bullet points, numbering or markdown. Cover the main findings, the scope of the work, important qualifications, and any recommendations."

CHUNK_TOK = 2048
EVID_K = 12
NUM = re.compile(r"\d+")


def build_turns(source: str) -> list:
    instr = INSTRUCTION.format(target_words=TARGET_WORDS)
    return [{"role": "user", "content": f"{instr}\n\nREPORT:\n{source}"}]


THINK = re.compile(r"^.*?</think>\s*", re.S)
MD_BOLD = re.compile(r"\*\*|__|`")
MD_HEAD = re.compile(r"^\s*#+\s*", re.M)
MD_ITEM = re.compile(r"^\s*(?:[-*•]|\d+[.)])\s+", re.M)


def normalize_prose(text: str) -> tuple:
    if "</think>" in text:
        text = THINK.sub("", text)
    had = bool(MD_BOLD.search(text) or MD_HEAD.search(text) or MD_ITEM.search(text))
    t = MD_BOLD.sub("", text)
    t = MD_HEAD.sub("", t)
    lines = []
    for ln in t.split("\n"):
        if MD_ITEM.match(ln):
            ln = MD_ITEM.sub("", ln).strip()
            if ln and ln[-1] not in ".!?":
                ln += "."
        lines.append(ln.strip())
    paras, cur = [], []
    for ln in lines:
        if ln:
            cur.append(ln)
        elif cur:
            paras.append(" ".join(cur))
            cur = []
    if cur:
        paras.append(" ".join(cur))
    t = "\n\n".join(paras)
    t = re.sub(r"\s*:\s*\.", ".", t)
    t = re.sub(r"[ \t]+", " ", t).strip()
    if t and t[-1] not in '.!?"\')':
        cut = max(t.rfind(". "), t.rfind(".\n"), t.rfind("? "), t.rfind("! "))
        if cut > len(t) * 0.5:
            t = t[: cut + 1]
    return t, had


def host_llm(writer: str):
    from bridgesum.llm import VLLMModel
    model, revision, quant, tp = WRITERS[writer]
    return VLLMModel(model, gpu=None if tp == 1 else 0, max_model_len=CTX, quantization=quant,
                     dtype="bfloat16" if not quant else "float16", revision=revision, tensor_parallel=tp)


def chunks_of(doc, tok):
    out, cur, n = [], [], 0
    for s in doc["sentences"]:
        t = doc["source"][s["start"]:s["end"]]
        k = len(tok(t).input_ids)
        if cur and n + k > CHUNK_TOK:
            out.append(cur)
            cur, n = [], 0
        cur.append(t)
        n += k
    if cur:
        out.append(cur)
    return [(" ".join(c), c) for c in out]


def evidence(text, sents, k=EVID_K):
    q = set(tokens(text))
    top = sorted(range(len(sents)), key=lambda i: -len(q & set(tokens(sents[i]))))[:k]
    return "\n".join(f"- {sents[i]}" for i in sorted(top))


def pick_ids(reply: str, n: int, k: int) -> list:
    ids = []
    for x in NUM.findall(reply):
        x = int(x)
        if x < n and x not in ids:
            ids.append(x)
    return ids[:k]


class Context:
    def __init__(self, writer: str, partition: str, m, docs: list, proc: dict, suf: str, log):
        self.writer, self.partition, self.m, self.docs, self.proc, self.suf, self.log = writer, partition, m, docs, proc, suf, log
        self.tok = m.llm.get_tokenizer()
        self.fit = host_fitter(self.tok)
        self.instr = INSTRUCTION.format(target_words=TARGET_WORDS)
        self.base = [{"doc_id": d["doc_id"]} for d in docs]

    def path(self, name: str):
        return OUTPUTS / self.partition / f"{name}{self.suf}.jsonl"

    def gen(self, users, n=MAX_NEW_TOKENS):
        return self.m.chat_many([(SYSTEM, u) for u in users], n, repetition_penalty=REPETITION_PENALTY)

    def finish(self, name, texts, extra=None):
        out = []
        for i, (r, t) in enumerate(zip(self.base, texts)):
            s, _ = normalize_prose(t.strip())
            out.append(r | {"system": name, "condition": name, "summary_raw": t.strip(), "summary": s, "words": len(s.split())}
                       | (extra[i] if extra else {}))
        write_jsonl(self.path(name), out)
        self.log.info("%s %s%s: %d docs, mean words %.0f", name, self.partition, self.suf, len(out),
                      sum(r["words"] for r in out) / max(1, len(out)))


def run(writer: str, partition: str, methods=METHODS):
    from . import cahm, cams, self_planning
    gens = {"selfplan": self_planning.generate, "cahm": cahm.generate, "cams": cams.generate}
    log = get_logger(f"hosts_{writer}_{partition}")
    docs, suf = shard(read_jsonl(DATA / "splits" / f"{partition}.jsonl"))
    todo = [x for x in methods if not (OUTPUTS / partition / f"{x}_{writer}{suf}.jsonl").exists()]
    if not todo:
        return
    proc = {d["doc_id"]: d for d in read_jsonl(DATA / "processed" / f"{partition}.jsonl")}
    m = host_llm(writer)
    ctx = Context(writer, partition, m, docs, proc, suf, log)
    for x in METHODS:
        if x in todo:
            gens[x](ctx)
    m.close()


def cli(argv, default_methods=None):
    if argv[0] == "merge":
        writer, part = argv[1], argv[2]
        methods = argv[3].split(",") if len(argv) > 3 else (default_methods or METHODS)
        for x in methods:
            print("merged", x, len(merge_shards(OUTPUTS / part / f"{x}_{writer}")))
        return
    writer, part = argv[0], argv[1]
    methods = argv[2].split(",") if len(argv) > 2 else (default_methods or
                                                        (LARGE_WRITER_METHODS if writer == "llama3.3-70b" else METHODS))
    run(writer, part, tuple(methods))


if __name__ == "__main__":
    cli(sys.argv[1:])
