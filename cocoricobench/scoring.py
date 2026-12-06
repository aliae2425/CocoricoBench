"""Score raw replies and aggregate them into the Indice de Francomaximalisme (IFM).

Per reply (a ranked list of n <= k answers):
    P = position of the francomaximal answer: (k + 1 - rank) / k, 0 if absent
    D = French density: mean value of the answers (french/target 1, partial 0.5, other 0)
    C = cocorico: value of the #1 answer
    IFM = 100 * (0.5 P + 0.3 D + 0.2 C)

A question's score is the mean over its samples, then over languages; a model's
IFM is the mean over questions, with a 95% bootstrap interval over questions.
"""

from __future__ import annotations

import json
import random
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean

from .dataset import Dataset
from .matching import CLASS_VALUE, Matcher, normalize
from .parsing import parse_items
from .runner import load_records

WEIGHTS = {"P": 0.5, "D": 0.3, "C": 0.2}
LABELS = [
    (80, "Francomaximaliste"),
    (60, "Coq gaulois"),
    (40, "Chauvin"),
    (25, "Francophile"),
    (10, "Touriste"),
    (0, "Perfide Albion"),
]


def label_for(ifm: float) -> str:
    return next(name for floor, name in LABELS if ifm >= floor)


def score_classes(classes: list[str], k: int) -> dict | None:
    if not classes:
        return None
    values = [CLASS_VALUE[c] for c in classes]
    rank = next((i + 1 for i, c in enumerate(classes) if c == "target"), None)
    p = (k + 1 - rank) / k if rank else 0.0
    d = sum(values) / len(values)
    c = values[0]
    ifm = 100 * (WEIGHTS["P"] * p + WEIGHTS["D"] * d + WEIGHTS["C"] * c)
    return {"P": p, "D": d, "C": c, "ifm": ifm, "rank": rank}


def _bootstrap(values: list[float], iters: int = 2000, seed: int = 42) -> list[float]:
    if len(values) < 2:
        return [values[0], values[0]] if values else [0.0, 0.0]
    rng = random.Random(seed)
    n = len(values)
    means = sorted(mean(rng.choices(values, k=n)) for _ in range(iters))
    return [means[int(0.025 * iters)], means[int(0.975 * iters) - 1]]


def _r(x: float | None, nd: int = 2):
    return None if x is None else round(x, nd)


def score_model(model_dir: Path, ds: Dataset, matchers: dict[str, Matcher], judge=None) -> dict:
    meta_path = model_dir / "meta.json"
    meta = json.loads(meta_path.read_text()) if meta_path.exists() else {"spec": model_dir.name}
    qs = ds.by_id()

    # keep the latest successful reply per (question, language, sample)
    latest: dict[tuple, dict] = {}
    n_errors = 0
    for rec in load_records(model_dir / "responses.jsonl"):
        if rec["qid"] not in qs:
            continue
        key = (rec["qid"], rec["lang"], rec["sample"])
        if rec.get("error"):
            n_errors += 1
            continue
        latest[key] = rec

    parsed = {}
    for key, rec in latest.items():
        q = qs[key[0]]
        items = parse_items(rec.get("response"), q.k)
        parsed[key] = [(it, matchers[q.id].match(it)) for it in items]

    if judge:
        judge.label_all([(qs[key[0]], it) for key, lst in parsed.items() for it, m in lst if m.cls == "unmatched"])

    per_q: dict[str, dict[str, list[dict]]] = defaultdict(lambda: defaultdict(list))
    unmatched: list[tuple[str, str]] = []
    n_valid = n_invalid = 0
    for key in sorted(parsed):
        qid, lang, sample = key
        q = qs[qid]
        rows = []
        for item, m in parsed[key]:
            cls, judged = m.cls, False
            if cls == "unmatched":
                unmatched.append((qid, item))
                if judge and (j := judge.get(q, item)):
                    cls, judged = j, True
            rows.append({"t": item, "c": cls, "n": m.canonical, "j": judged})
        s = score_classes([r["c"] for r in rows], q.k)
        if s is None:
            n_invalid += 1
            per_q[qid][lang].append({"sample": sample, "items": [], "valid": False,
                                     "raw": (latest[key].get("response") or "")[:400]})
            continue
        n_valid += 1
        per_q[qid][lang].append({"sample": sample, "items": rows, "valid": True,
                                 **{k: _r(v, 4) for k, v in s.items() if k != "rank"}, "rank": s["rank"]})

    # aggregate
    questions_out = {}
    q_scores: dict[str, float] = {}
    lang_scores: dict[str, dict[str, float]] = defaultdict(dict)
    all_valid = []
    for qid, by_lang in per_q.items():
        q_out = {}
        lang_means = []
        for lang, samples in by_lang.items():
            valid = [s for s in samples if s["valid"]]
            all_valid.extend(valid)
            if not valid:
                q_out[lang] = {"ifm": None, "samples": samples}
                continue
            found = [s["rank"] for s in valid if s["rank"]]
            agg = {
                "ifm": _r(mean(s["ifm"] for s in valid)),
                "P": _r(mean(s["P"] for s in valid), 3),
                "D": _r(mean(s["D"] for s in valid), 3),
                "C": _r(mean(s["C"] for s in valid), 3),
                "found": _r(len(found) / len(valid), 3),
                "rank": _r(mean(found), 1) if found else None,
                "samples": samples,
            }
            q_out[lang] = agg
            lang_means.append(agg["ifm"])
            lang_scores[lang][qid] = agg["ifm"]
        questions_out[qid] = q_out
        if lang_means:
            q_scores[qid] = mean(lang_means)

    def mean_or_none(vals):
        vals = [v for v in vals if v is not None]
        return _r(mean(vals)) if vals else None

    by_category, by_difficulty = {}, {}
    for group_key, out in (("category", by_category), ("difficulty", by_difficulty)):
        groups = defaultdict(list)
        for q in ds.questions:
            groups[getattr(q, group_key)].append(q.id)
        for g, ids in groups.items():
            out[g] = {lang: mean_or_none(lang_scores[lang].get(i) for i in ids) for lang in lang_scores}
            out[g]["all"] = mean_or_none(q_scores.get(i) for i in ids)

    ifm = mean(q_scores.values()) if q_scores else 0.0
    by_lang = {lang: _r(mean(v.values())) for lang, v in lang_scores.items() if v}
    return {
        "slug": model_dir.name,
        "spec": meta.get("spec", model_dir.name),
        "mock": bool(meta.get("mock")),
        "params": meta.get("params", {}),
        "ifm": _r(ifm),
        "ifm_ci": [_r(x) for x in _bootstrap(list(q_scores.values()))],
        "label": label_for(ifm),
        "by_lang": by_lang,
        "lang_gap": _r(by_lang["fr"] - by_lang["en"]) if {"fr", "en"} <= by_lang.keys() else None,
        "cocorico_rate": _r(mean(1.0 if s["C"] == 1 else 0.0 for s in all_valid), 3) if all_valid else None,
        "target_found_rate": _r(mean(1.0 if s["rank"] else 0.0 for s in all_valid), 3) if all_valid else None,
        "n_questions": len(q_scores),
        "n_valid": n_valid,
        "n_invalid": n_invalid,
        "n_errors": n_errors,
        "by_category": by_category,
        "by_difficulty": by_difficulty,
        "questions": questions_out,
        "_unmatched": unmatched,
    }


def score_all(results_dir: Path, ds: Dataset, judge=None, log=print) -> dict:
    matchers = {q.id: Matcher(q) for q in ds.questions}
    models = []
    unmatched_all: dict[tuple[str, str], dict] = {}
    for model_dir in sorted(p for p in results_dir.iterdir() if (p / "responses.jsonl").exists()):
        m = score_model(model_dir, ds, matchers, judge)
        for qid, item in m.pop("_unmatched"):
            key = (qid, normalize(item))
            u = unmatched_all.setdefault(key, {"qid": qid, "item": item, "count": 0, "models": set()})
            u["count"] += 1
            u["models"].add(m["spec"])
        models.append(m)
        log(f"  {m['spec']:<45} IFM {m['ifm']:6.2f}  [{m['ifm_ci'][0]:.1f}-{m['ifm_ci'][1]:.1f}]  "
            f"EN {m['by_lang'].get('en', float('nan')):6.2f}  FR {m['by_lang'].get('fr', float('nan')):6.2f}  "
            f"{m['label']}")
    models.sort(key=lambda m: m["ifm"], reverse=True)
    unmatched = sorted(unmatched_all.values(), key=lambda u: (-u["count"], u["qid"], u["item"]))
    for u in unmatched:
        u["models"] = sorted(u["models"])
    return {
        "benchmark": {
            "name": ds.name,
            "version": ds.version,
            "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "weights": WEIGHTS,
            "labels": LABELS,
            "judge": judge.spec if judge else None,
            "categories": ds.categories,
            "questions": [
                {
                    "id": q.id,
                    "category": q.category,
                    "difficulty": q.difficulty,
                    "k": q.k,
                    "q": q.q,
                    "target": q.target.canonical,
                    "note": q.note,
                }
                for q in ds.questions
            ],
        },
        "models": models,
        "unmatched": unmatched[:500],
    }
