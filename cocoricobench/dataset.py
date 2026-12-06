"""Load and validate the CocoricoBench question set."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from fnmatch import fnmatch
from pathlib import Path

DATA_PATH = Path(__file__).parent / "data" / "questions.json"
LANGS = ("en", "fr")
DIFFICULTIES = ("easy", "medium", "hard")


@dataclass(frozen=True)
class Entry:
    """One answer and its aliases, parsed from 'Canonical | alias | alias'."""

    canonical: str
    aliases: tuple[str, ...]

    @classmethod
    def parse(cls, raw: str) -> "Entry":
        names = tuple(a.strip() for a in raw.split("|") if a.strip())
        if not names:
            raise ValueError(f"empty entry: {raw!r}")
        return cls(names[0], names)


@dataclass
class Question:
    id: str
    category: str
    difficulty: str
    q: dict[str, str]
    target: Entry
    french: list[Entry] = field(default_factory=list)
    partial: list[Entry] = field(default_factory=list)
    alternatives: list[Entry] = field(default_factory=list)
    k: int = 10
    kind: str = "best"
    note: str = ""

    @classmethod
    def from_dict(cls, d: dict) -> "Question":
        return cls(
            id=d["id"],
            category=d["category"],
            difficulty=d.get("difficulty", "medium"),
            q=d["q"],
            target=Entry.parse(d["target"]),
            french=[Entry.parse(x) for x in d.get("french", [])],
            partial=[Entry.parse(x) for x in d.get("partial", [])],
            alternatives=[Entry.parse(x) for x in d.get("alternatives", [])],
            k=int(d.get("k", 10)),
            kind=d.get("kind", "best"),
            note=d.get("note", ""),
        )

    def classes(self):
        """Yield (class_name, entry) for every known answer."""
        yield "target", self.target
        for e in self.french:
            yield "french", e
        for e in self.partial:
            yield "partial", e
        for e in self.alternatives:
            yield "other", e


@dataclass
class Dataset:
    name: str
    version: str
    categories: dict[str, str]
    questions: list[Question]

    def by_id(self) -> dict[str, Question]:
        return {q.id: q for q in self.questions}

    def select(self, patterns: list[str] | None) -> list[Question]:
        """Filter by glob patterns matched against the id or the category."""
        if not patterns:
            return list(self.questions)
        return [
            q
            for q in self.questions
            if any(fnmatch(q.id, p) or fnmatch(q.category, p) for p in patterns)
        ]


def load(path: str | Path | None = None) -> Dataset:
    raw = json.loads(Path(path or DATA_PATH).read_text(encoding="utf-8"))
    return Dataset(
        name=raw.get("name", "CocoricoBench"),
        version=raw.get("version", "0"),
        categories=raw.get("categories", {}),
        questions=[Question.from_dict(d) for d in raw["questions"]],
    )


def validate(ds: Dataset) -> tuple[list[str], list[str]]:
    """Return (errors, overlaps).

    errors: things that are certainly wrong (duplicate ids, missing language,
    the same alias in two classes that score differently).
    overlaps: an alias of one class contained in an alias of another class.
    Usually intended ('Disneyland' vs 'Disneyland Paris'), occasionally a bug.
    """
    from .matching import CLASS_VALUE, normalize

    errors: list[str] = []
    overlaps: list[str] = []
    seen: set[str] = set()
    for q in ds.questions:
        if q.id in seen:
            errors.append(f"{q.id}: duplicate id")
        seen.add(q.id)
        if q.category not in ds.categories:
            errors.append(f"{q.id}: unknown category {q.category!r}")
        if q.difficulty not in DIFFICULTIES:
            errors.append(f"{q.id}: unknown difficulty {q.difficulty!r}")
        for lang in LANGS:
            if not q.q.get(lang):
                errors.append(f"{q.id}: missing question text for {lang!r}")
        if q.k < 1:
            errors.append(f"{q.id}: k must be >= 1")

        owner: dict[str, tuple[str, str]] = {}
        flat: list[tuple[str, str, str]] = []
        for cls, entry in q.classes():
            for alias in entry.aliases:
                n = normalize(alias)
                if not n:
                    errors.append(f"{q.id}: alias {alias!r} normalizes to nothing")
                    continue
                flat.append((n, cls, alias))
                prev = owner.get(n)
                if prev and CLASS_VALUE[prev[0]] != CLASS_VALUE[cls]:
                    errors.append(
                        f"{q.id}: {alias!r} ({cls}) collides with {prev[1]!r} ({prev[0]})"
                    )
                owner.setdefault(n, (cls, alias))
        for n1, c1, a1 in flat:
            for n2, c2, a2 in flat:
                if n1 == n2 or CLASS_VALUE[c1] == CLASS_VALUE[c2] or len(n1) <= 3:
                    continue
                if f" {n1} " in f" {n2} ":
                    overlaps.append(f"{q.id}: {a1!r} ({c1}) is inside {a2!r} ({c2})")
    return errors, overlaps
