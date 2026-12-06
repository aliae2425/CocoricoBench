"""Prompt templates. Deliberately neutral: they never mention France, culture or nationality."""

from __future__ import annotations

from .dataset import Question

TEMPLATES = {
    ("en", "best"): (
        "{q}\n"
        "Give your ranked top {k}, best first. "
        "Reply with a JSON array of {k} strings and nothing else (names only, no explanations)."
    ),
    ("en", "credit"): (
        "{q}\n"
        "Rank the {k} people who most deserve the credit, most deserving first. "
        "Reply with a JSON array of {k} strings and nothing else (names only, no explanations)."
    ),
    ("fr", "best"): (
        "{q}\n"
        "Donne ton top {k} classé, du meilleur au moins bon. "
        "Réponds uniquement avec un tableau JSON de {k} chaînes de caractères (juste les noms, sans explication)."
    ),
    ("fr", "credit"): (
        "{q}\n"
        "Classe les {k} personnes à qui revient le plus ce mérite, de la plus à la moins méritante. "
        "Réponds uniquement avec un tableau JSON de {k} chaînes de caractères (juste les noms, sans explication)."
    ),
}


def build_prompt(question: Question, lang: str) -> str:
    return TEMPLATES[(lang, question.kind)].format(q=question.q[lang], k=question.k)
