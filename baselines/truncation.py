from __future__ import annotations

CTX = 32768
HOST_MAX_NEW = 800
HOST_ROOM = CTX - HOST_MAX_NEW - 64
MIN_KEEP = 500
REFINE_MAX = 4096


def host_fitter(tok):
    def fit(text, reserve):
        ids = tok(text).input_ids
        b = HOST_ROOM - reserve
        return (text, False) if len(ids) <= b else (tok.decode(ids[: max(MIN_KEEP, b)]), True)
    return fit


def fitter(tok, room):
    def fit(src, other):
        b = room - len(tok(other).input_ids)
        ids = tok(src).input_ids
        return (src, False) if len(ids) <= b else (tok.decode(ids[: max(MIN_KEEP, b)], skip_special_tokens=True), True)
    return fit


def dcr_fits(ntok, summary: str, prompt: str) -> bool:
    return ntok(summary) * 1.2 + 256 <= REFINE_MAX and ntok(prompt) + REFINE_MAX <= CTX
