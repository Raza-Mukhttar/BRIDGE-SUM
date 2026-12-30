import sys

from .common import MAX_NEW_TOKENS, REPETITION_PENALTY, SYSTEM, build_turns, cli, pick_ids

K_HL = 30


def generate(ctx):
    name = f"selfplan_{ctx.writer}"
    tok, fit = ctx.tok, ctx.fit
    p1 = []
    for d in ctx.docs:
        pd = ctx.proc[d["doc_id"]]
        numbered, _ = fit("\n".join(f"[{i}] {pd['source'][s['start']:s['end']]}" for i, s in enumerate(pd["sentences"])), 400)
        p1.append(f"Below is a report split into numbered sentences. Select the {K_HL} sentences that are most important "
                  f"for a summary of the whole report (main findings, scope, important qualifications, recommendations). "
                  f"Answer only with the sentence numbers, separated by commas.\n\n{numbered}")
    hl = [sorted(pick_ids(o, len(ctx.proc[d["doc_id"]]["sentences"]), K_HL)) for d, o in zip(ctx.docs, ctx.gen(p1, 300))]
    p2, extra = [], []
    for d, ids in zip(ctx.docs, hl):
        pd = ctx.proc[d["doc_id"]]
        plan = "\n".join(f"- {pd['source'][pd['sentences'][i]['start']:pd['sentences'][i]['end']]}" for i in ids)
        add = ("\n\nHighlighted sentences from this report (its most important content). Base the summary on them and use "
               "the report for context and connections; do not copy them as a list.\n" + plan)
        src, tr = fit(d["source"], len(tok(add).input_ids) + 200)
        t = build_turns(src)
        t[-1]["content"] += add
        p2.append(t)
        extra.append({"highlights": ids, "truncated": tr})
    ctx.finish(name, ctx.m.chat_many([(SYSTEM, t) for t in p2], MAX_NEW_TOKENS, repetition_penalty=REPETITION_PENALTY), extra)


if __name__ == "__main__":
    cli(sys.argv[1:], ("selfplan",))
