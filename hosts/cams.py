import re
import sys

from bridgesum.text import tokens

from .common import TARGET_WORDS, chunks_of, cli, pick_ids

MAX_CLAIMS_CHUNK, MAX_SELECT = 30, 25
ANCHOR = re.compile(r"\s*\[(?:C\d+(?:\s*,\s*C?\d+)*)\]")


def generate(ctx):
    name = f"cams_{ctx.writer}"
    gen, docs = ctx.gen, ctx.docs
    ch = {d["doc_id"]: chunks_of(ctx.proc[d["doc_id"]], ctx.tok) for d in docs}
    jobs = [(d, c) for d in ch for c in ch[d]]
    outs = gen([f"List the atomic factual claims stated in this passage (at most {MAX_CLAIMS_CHUNK}, the most informative "
                f"first). Write one claim per line in the form: claim ||| exact quote from the passage that states it.\n\n"
                f"PASSAGE:\n{c[0]}" for d, c in jobs], 1500)
    claims = {d: [] for d in ch}
    norm = lambda s: re.sub(r"\s+", " ", s.lower()).strip(" \"'.")
    for (d, c), o in zip(jobs, outs):
        src = norm(c[0])
        for ln in o.split("\n"):
            if "|||" not in ln:
                continue
            cl, q = (x.strip(" -*0123456789.)\t") for x in ln.split("|||", 1))
            if len(cl.split()) < 4 or len(norm(q)) < 8 or norm(q) not in src:
                continue
            ct = set(tokens(cl))
            dup = next((x for x in claims[d] if len(ct & x["t"]) / max(1, len(ct | x["t"])) >= 0.7), None)
            if dup:
                dup["support"] += 1
            else:
                claims[d].append({"claim": cl, "quote": q, "t": ct, "support": 1})
    sel_out = gen([("Below are numbered claims extracted from a report, each verified against the report text. Select the "
                    f"{MAX_SELECT} claims that matter most for a summary of the whole report (main findings, scope, important "
                    "qualifications, recommendations). Answer only with the claim numbers, separated by commas.\n\n"
                    + "\n".join(f"C{i}: {x['claim']}" for i, x in enumerate(claims[d["doc_id"]])))
                   if claims[d["doc_id"]] else "Answer with: none" for d in docs], 300)
    prompts, extra = [], []
    for d, o in zip(docs, sel_out):
        cl = claims[d["doc_id"]]
        ids = sorted(pick_ids(o, len(cl), MAX_SELECT)) or list(range(min(MAX_SELECT, len(cl))))
        extra.append({"claims_extracted": len(cl), "claims_selected": ids, "anchored": [cl[i]["claim"] for i in ids]})
        prompts.append(f"Write a summary of a report in about {TARGET_WORDS} words, as continuous prose paragraphs with "
                       f"no headings, bullet points, numbering or markdown, using only the verified claims below. End every "
                       f"sentence with the numbers of the claims it uses, in brackets, for example [C3, C7].\n\n"
                       + "\n".join(f"C{i}: {cl[i]['claim']}" for i in ids))
    outs = gen(prompts)
    for e, o in zip(extra, outs):
        e["summary_anchored"] = o
    ctx.finish(name, [ANCHOR.sub("", o) for o in outs], extra)


if __name__ == "__main__":
    cli(sys.argv[1:], ("cams",))
