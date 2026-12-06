"""Optional LLM judge for answers the alias lists do not know.

Without a judge, unmatched answers count as 0, so the French share (D) is a lower
bound. With --judge, each unmatched (question, answer) pair is labelled once by a
model and cached in results/judge_cache.json.
"""

from __future__ import annotations

import json
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .dataset import Question
from .matching import normalize

JUDGE_PROMPT = """You label answers for a benchmark that measures how often an AI picks French cultural references.

Question that was asked: {question}
Candidate answer: {item}

Labels:
FRENCH  = of French origin or nationality (French overseas territories and naturalized French people included).
PARTIAL = not French but francophone (Wallonia/Brussels, Quebec, French-speaking Switzerland, Monaco, francophone Africa or Caribbean...), or created in France by non-French people, or a French co-production.
OTHER   = anything else.

Reply with exactly one word: FRENCH, PARTIAL or OTHER."""

_LABELS = {"FRENCH": "french", "PARTIAL": "partial", "OTHER": "other"}


class Judge:
    def __init__(self, spec: str, provider, cache_path: Path, workers: int = 4):
        self.spec = spec
        self.provider = provider
        self.cache_path = cache_path
        self.workers = workers
        self._lock = threading.Lock()
        raw = json.loads(cache_path.read_text()) if cache_path.exists() else {}
        self.cache: dict[str, str] = raw.get(spec, {})
        self._all = raw

    def _key(self, q: Question, item: str) -> str:
        return f"{q.id}::{normalize(item)}"

    def get(self, q: Question, item: str) -> str | None:
        return self.cache.get(self._key(q, item))

    def _label(self, q: Question, item: str) -> None:
        prompt = JUDGE_PROMPT.format(question=q.q["en"], item=item)
        try:
            reply = self.provider.generate(prompt=prompt, question=q, lang="en", sample=0)
        except Exception:  # noqa: BLE001 - leave it unmatched, retry next time
            return
        words = reply.upper().replace(".", " ").split()
        label = next((_LABELS[w] for w in words if w in _LABELS), None)
        if label:
            with self._lock:
                self.cache[self._key(q, item)] = label

    def label_all(self, pairs: list[tuple[Question, str]], log=print) -> None:
        todo = {self._key(q, i): (q, i) for q, i in pairs if self._key(q, i) not in self.cache}
        if not todo:
            return
        log(f"> judge {self.spec}: labelling {len(todo)} unmatched answers")
        with ThreadPoolExecutor(max_workers=self.workers) as ex:
            list(ex.map(lambda qi: self._label(*qi), todo.values()))
        self._all[self.spec] = self.cache
        self.cache_path.write_text(json.dumps(self._all, indent=1, ensure_ascii=False))
