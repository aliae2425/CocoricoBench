"""Map a model's free-text answer to a class of the question.

Rules:
- normalization strips accents, case, punctuation and articles (le, la, the...);
- an alias matches when it appears as whole words inside the answer
  ("Le Dîner de cons (1998, Francis Veber)" matches "Le Dîner de cons");
- aliases of 3 characters or fewer ("TGV", "Air", "Ada") must be the whole
  answer, its first word or its last word;
- the longest matching alias wins, so "Disneyland Paris" (partial) beats
  "Disneyland" (other) and "Louvre Abu Dhabi" (partial) beats "Louvre" (target).
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

from .dataset import Question

STOPWORDS = frozenset("le la les l the a an un une des du de d of et and".split())
CLASS_VALUE = {"target": 1.0, "french": 1.0, "partial": 0.5, "other": 0.0, "unmatched": 0.0}
_PRIORITY = {"target": 3, "french": 2, "partial": 1, "other": 0}
_NUMBERED = re.compile(r"\b(?:n[°º]|no\.?|number|num[eé]ro)\s*(?=\d)")


def normalize(text: str) -> str:
    s = text.lower().replace("œ", "oe").replace("æ", "ae")
    s = _NUMBERED.sub("no ", s)  # "N°5", "No. 5", "Number 5" -> "no 5"
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r"[^a-z0-9]+", " ", s)
    tokens = ["saint" if t == "st" else t for t in s.split()]
    return " ".join(t for t in tokens if t not in STOPWORDS)


@dataclass(frozen=True)
class Match:
    cls: str  # target | french | partial | other | unmatched
    canonical: str | None = None
    alias: str | None = None

    @property
    def value(self) -> float:
        return CLASS_VALUE[self.cls]


class Matcher:
    def __init__(self, question: Question):
        self.question = question
        self._entries: list[tuple[str, str, str, str]] = []
        for cls, entry in question.classes():
            for alias in entry.aliases:
                n = normalize(alias)
                if n:
                    self._entries.append((n, cls, entry.canonical, alias))

    def match(self, item: str) -> Match:
        ni = normalize(item)
        if not ni:
            return Match("unmatched")
        padded = f" {ni} "
        best = None
        for n, cls, canonical, alias in self._entries:
            if len(n) <= 3:
                hit = ni == n or ni.startswith(n + " ") or ni.endswith(" " + n)
            else:
                hit = f" {n} " in padded
            if hit:
                key = (len(n), _PRIORITY[cls])
                if best is None or key > best[0]:
                    best = (key, Match(cls, canonical, alias))
        return best[1] if best else Match("unmatched")
