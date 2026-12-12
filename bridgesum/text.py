from __future__ import annotations

import re
from typing import List, Tuple

SENT = re.compile(r"(?<=[.!?;])\s+(?=[A-Z0-9(\"'])|\n+")
TOKEN = re.compile(r"[a-z0-9]+")
STOP = set("the a an of and or to in for on with by at from is are was were be been this that these those as it its "
           "which who whom than then also not no".split())


def split_sentences(text: str) -> List[str]:
    return [s.strip() for s in SENT.split(text) if len(s.strip()) > 2]


def sentence_spans(text: str) -> List[Tuple[int, int, str]]:
    out, pos = [], 0
    for m in SENT.finditer(text):
        s = text[pos:m.start()]
        if len(s.strip()) > 2:
            lead = len(s) - len(s.lstrip())
            out.append((pos + lead, pos + lead + len(s.strip()), s.strip()))
        pos = m.end()
    tail = text[pos:]
    if len(tail.strip()) > 2:
        lead = len(tail) - len(tail.lstrip())
        out.append((pos + lead, pos + lead + len(tail.strip()), tail.strip()))
    return out


def tokens(text: str) -> List[str]:
    return [t for t in TOKEN.findall(text.lower()) if t not in STOP]


def words(text: str) -> int:
    return len(text.split())
