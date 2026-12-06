"""Turn a raw model reply into a ranked list of answer strings."""

from __future__ import annotations

import json
import re

_THINK = re.compile(r"<(think|thinking|reasoning)>.*?</\1>", re.S | re.I)
_LIST_LINE = re.compile(r"^\s*(?:#{1,6}\s*)?(?:\*\*)?\s*(?:\d{1,2}\s*[.)\]:-]|[-*•])\s+(.+?)\s*$", re.M)
_LEADING_RANK = re.compile(r"^\s*(?:#?\d{1,2}\s*[.):\-–—]\s+)")
_EXPLANATION = re.compile(r"\s+[—–-]\s+|:\s+")
_NAME_KEYS = ("name", "title", "item", "answer", "nom", "titre", "film", "person", "label")


def strip_reasoning(text: str) -> str:
    text = _THINK.sub("", text)
    for tag in ("</think>", "</thinking>", "</reasoning>"):
        if tag in text:  # an unclosed opening tag was cut by the template
            text = text.split(tag)[-1]
    return text


def _to_str(x) -> str | None:
    if isinstance(x, str):
        return x
    if isinstance(x, dict):
        for key in _NAME_KEYS:
            if isinstance(x.get(key), str):
                return x[key]
        for v in x.values():
            if isinstance(v, str):
                return v
    return None


def _strings(obj) -> list[str] | None:
    if isinstance(obj, list):
        out = [s for s in (_to_str(x) for x in obj) if s and s.strip()]
        return out or None
    if isinstance(obj, dict):  # {"top10": [...]} and similar wrappers
        for v in obj.values():
            found = _strings(v)
            if found:
                return found
    return None


def _from_json(text: str) -> list[str] | None:
    decoder = json.JSONDecoder()
    for m in re.finditer(r"[\[{]", text):
        try:
            obj, _ = decoder.raw_decode(text, m.start())
        except ValueError:
            continue
        found = _strings(obj)
        if found:
            return found
    return None


def _clean(item: str, cut_explanation: bool) -> str:
    s = item.strip().strip("*_`\"'“”«» ").strip()
    s = _LEADING_RANK.sub("", s)
    s = s.replace("**", "").replace("__", "").strip()
    if cut_explanation:
        s = _EXPLANATION.split(s, maxsplit=1)[0]
    return s.strip().strip("*_`\"'“”«» .,;").strip()


def parse_items(text: str | None, k: int | None = None) -> list[str]:
    """Extract the ranked answers. JSON first, numbered or bulleted list as fallback."""
    if not text:
        return []
    t = strip_reasoning(text)
    items = _from_json(t)
    cut = False
    if items is None:
        items = _LIST_LINE.findall(t)
        cut = True
    out = [c for c in (_clean(i, cut) for i in items) if c]
    return out[:k] if k else out
