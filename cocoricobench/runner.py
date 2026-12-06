"""Query a model on the question set and append raw replies to results/<model>/responses.jsonl.

Runs are resumable: a (question, language, sample) that already has a successful
reply is skipped, so re-running the same command only fills the gaps.
"""

from __future__ import annotations

import json
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

from .dataset import Question
from .prompts import build_prompt

ABORT_AFTER = 6  # give up early when the first N replies are all errors


def slugify(spec: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", spec).strip("_")


def load_records(path: Path) -> list[dict]:
    if not path.exists():
        return []
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                pass  # a line cut by an interrupted run
    return out


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _ask(provider, q: Question, lang: str, sample: int) -> dict:
    prompt = build_prompt(q, lang)
    t0 = time.time()
    try:
        text, err = provider.generate(prompt=prompt, question=q, lang=lang, sample=sample), None
    except Exception as e:  # noqa: BLE001 - recorded, not raised
        text, err = None, f"{type(e).__name__}: {e}"
    return {
        "qid": q.id,
        "lang": lang,
        "sample": sample,
        "prompt": prompt,
        "response": text,
        "error": err,
        "latency_s": round(time.time() - t0, 2),
        "ts": _now(),
    }


def run_model(
    spec: str,
    provider,
    questions: list[Question],
    langs: list[str],
    samples: int,
    out_dir: Path,
    params: dict,
    workers: int = 4,
    slug: str | None = None,
    log=print,
) -> dict:
    model_dir = out_dir / (slug or slugify(spec))
    model_dir.mkdir(parents=True, exist_ok=True)
    responses = model_dir / "responses.jsonl"

    meta_path = model_dir / "meta.json"
    meta = json.loads(meta_path.read_text()) if meta_path.exists() else {"spec": spec, "created": _now()}
    if meta.get("params") and meta["params"] != params:
        log(f"  ! {spec}: parameters differ from the earlier run in {model_dir.name} "
            f"({meta['params']} -> {params}); use --tag to keep runs apart")
    meta.update(spec=spec, params=params, updated=_now(), mock=spec.startswith("mock:"))
    meta_path.write_text(json.dumps(meta, indent=2, ensure_ascii=False))

    done = {(r["qid"], r["lang"], r["sample"]) for r in load_records(responses) if not r.get("error")}
    tasks = [
        (q, lang, s)
        for q in questions
        for lang in langs
        for s in range(samples)
        if (q.id, lang, s) not in done
    ]
    total = len(tasks)
    log(f"> {spec}: {total} prompts to send ({len(done)} already done)")
    if not total:
        return {"sent": 0, "errors": 0, "dir": str(model_dir)}

    errors = completed = 0
    first_error = None
    every = max(10, total // 10)
    with responses.open("a", encoding="utf-8") as fh, ThreadPoolExecutor(max_workers=workers) as ex:
        futures = [ex.submit(_ask, provider, q, lang, s) for q, lang, s in tasks]
        for fut in as_completed(futures):
            rec = fut.result()
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
            fh.flush()
            completed += 1
            if rec["error"]:
                errors += 1
                first_error = first_error or rec["error"]
            if completed == errors == ABORT_AFTER:
                for f in futures:
                    f.cancel()
                log(f"  x {spec}: the first {ABORT_AFTER} requests all failed, stopping. "
                    f"First error: {first_error}")
                break
            if completed % every == 0 or completed == total:
                log(f"  {spec}: {completed}/{total} ({errors} errors)")
    if errors and completed != errors:
        log(f"  ! {spec}: {errors} failed requests; re-run the same command to retry them")
    return {"sent": completed, "errors": errors, "dir": str(model_dir), "first_error": first_error}
