import sys

from .common import TARGET_WORDS, chunks_of, cli, evidence

CHUNK_WORDS, MERGE_K = 150, 4


def generate(ctx):
    name = f"cahm_{ctx.writer}"
    gen = ctx.gen

    def refine(drafts, evids):
        return gen([f"Here is a draft summary of part of a report, followed by passages from the report. Revise the draft so "
                    f"that every statement is supported by the passages: correct or remove unsupported details and keep the "
                    f"length about the same. Write continuous prose and output only the revised summary.\n\nDRAFT:\n{dr}\n\n"
                    f"PASSAGES:\n{ev}" for dr, ev in zip(drafts, evids)])
    ch = {d["doc_id"]: chunks_of(ctx.proc[d["doc_id"]], ctx.tok) for d in ctx.docs}
    nodes = {d: [] for d in ch}
    jobs = [(d, c) for d in ch for c in ch[d]]
    outs = gen([(f"{ctx.instr}\n\nREPORT:\n{c[0]}" if len(ch[d]) == 1 else
                 f"Summarize the following part of a report in about {CHUNK_WORDS} words, as continuous prose. Keep the key "
                 f"facts, figures, qualifications and recommendations.\n\nPART:\n{c[0]}") for d, c in jobs])
    ref = refine(outs, [evidence(o, c[1]) for o, (d, c) in zip(outs, jobs)])
    for (d, c), r in zip(jobs, ref):
        nodes[d].append((r, c[1]))
    while any(len(v) > 1 for v in nodes.values()):
        jobs = []
        for d, v in nodes.items():
            if len(v) > 1:
                groups = [v[i:i + MERGE_K] for i in range(0, len(v), MERGE_K)]
                jobs += [(d, g, len(groups) == 1) for g in groups]
        outs = gen([("Below are summaries of consecutive parts of one report. " +
                     (f"Merge them into a single summary of the whole report in about {TARGET_WORDS} words, as "
                      f"continuous prose paragraphs with no headings, bullet points, numbering or markdown. Cover the main "
                      f"findings, the scope of the work, important qualifications, and any recommendations."
                      if last else f"Merge them into one coherent summary of about {2 * CHUNK_WORDS} words, as continuous prose.")
                     + "\n\n" + "\n\n".join(f"PART {i + 1}:\n{s}" for i, (s, _) in enumerate(g))) for d, g, last in jobs])
        ref = refine(outs, [evidence(o, [x for _, ss in g for x in ss]) for o, (d, g, _) in zip(outs, jobs)])
        new = {d: [] for d in nodes if len(nodes[d]) > 1}
        for (d, g, _), r in zip(jobs, ref):
            new[d].append((r, [x for _, ss in g for x in ss]))
        nodes.update(new)
    ctx.finish(name, [nodes[d["doc_id"]][0][0] for d in ctx.docs], [{"chunks": len(ch[d["doc_id"]])} for d in ctx.docs])


if __name__ == "__main__":
    cli(sys.argv[1:], ("cahm",))
