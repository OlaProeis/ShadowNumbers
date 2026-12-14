"""Read Cyclopsctl research-lab objectives, ledgers, and experiment artifacts.

Live data is used only when ``.cyclopsctl/tasks/objectives.json`` exists, the
iteration ledger is non-empty, and the combined records yield attempts.
Otherwise the reader returns ``experiments/demo_run.json``.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from shadow_math.corpus_sync import project_root_from

OBJECTIVES_REL = Path(".cyclopsctl/tasks/objectives.json")
LEDGER_REL = Path(".cyclopsctl/logs/iteration-ledger.jsonl")
DEMO_REL = Path("experiments/demo_run.json")
EXPERIMENTS_DIR = Path("experiments")

_LEAN_KEYS = ("targets_proved", "lemmas_proved", "sorry_count")
_STRATEGIES = frozenset({"exploit", "explore", "falsify", "formalize"})


def read_lab(root: Path | None = None) -> dict[str, Any]:
    """Return ``{"source", "summary", "attempts"}`` for the research lab.

    ``root`` is a project root or any path under it. Discovery matches
    :func:`shadow_math.corpus_sync.project_root_from`.
    """
    resolved = project_root_from(root)
    live = _try_live(resolved)
    if live is not None:
        return live
    return _load_demo(resolved)


def _try_live(root: Path) -> dict[str, Any] | None:
    objectives_path = root / OBJECTIVES_REL
    if not objectives_path.is_file():
        return None
    document = _read_json_object(objectives_path)
    tags = document.get("tags") if document else None
    if not isinstance(tags, dict) or not tags:
        return None

    ledger_path = root / LEDGER_REL
    if not ledger_path.is_file():
        return None
    ledger_rows = _read_jsonl(ledger_path)
    if not ledger_rows:
        return None

    experiment_rows = _read_experiment_records(root)
    attempts = _attempts_from_live(tags, ledger_rows, experiment_rows)
    if not attempts:
        return None
    return {
        "source": "live",
        "summary": _summarize(attempts, tags),
        "attempts": attempts,
    }


def _load_demo(root: Path) -> dict[str, Any]:
    path = root / DEMO_REL
    document = _read_json_object(path)
    raw_attempts = document.get("attempts") if document else None
    if not isinstance(raw_attempts, list):
        return {
            "source": "demo",
            "summary": _summarize([], None),
            "attempts": [],
        }
    attempts = [_normalize_attempt(item, is_best=_as_bool(item.get("is_best"))) for item in raw_attempts if isinstance(item, dict)]
    summary = document.get("summary") if isinstance(document.get("summary"), dict) else None
    if summary is None:
        summary = _summarize(attempts, None)
    else:
        summary = dict(summary)
        summary.setdefault("attempt_count", len(attempts))
    return {"source": "demo", "summary": summary, "attempts": attempts}


def _attempts_from_live(
    tags: dict[str, Any],
    ledger_rows: list[dict[str, Any]],
    experiment_rows: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    by_key: dict[tuple[str, int], dict[str, Any]] = {}
    order: list[tuple[str, int]] = []

    for tag, objective in tags.items():
        if not isinstance(tag, str) or not isinstance(objective, dict):
            continue
        best = objective.get("best")
        best_n = best.get("n") if isinstance(best, dict) else None
        measurements = objective.get("measurements")
        if not isinstance(measurements, list):
            continue
        for item in measurements:
            if not isinstance(item, dict) or not isinstance(item.get("n"), int) or isinstance(item.get("n"), bool):
                continue
            key = (tag, item["n"])
            row = _normalize_attempt(item, is_best=item["n"] == best_n, tag=tag)
            by_key[key] = row
            order.append(key)

    for record in ledger_rows:
        _merge_ledger(by_key, order, record)
    for record in experiment_rows:
        _merge_experiment(by_key, order, record)

    return [by_key[key] for key in order]


def _merge_ledger(
    by_key: dict[tuple[str, int], dict[str, Any]],
    order: list[tuple[str, int]],
    record: dict[str, Any],
) -> None:
    tag = record.get("tag")
    if not isinstance(tag, str) or not tag:
        tag = ""
    n = record.get("n")
    if isinstance(n, bool) or not isinstance(n, int):
        attempt_num = record.get("attempt")
        if isinstance(attempt_num, bool) or not isinstance(attempt_num, int):
            return
        matches = [key for key in order if key[0] == tag and by_key[key].get("attempt") == attempt_num]
        if len(matches) != 1:
            return
        _overlay_research(by_key[matches[0]], record)
        return
    key = (tag, n)
    if key not in by_key:
        by_key[key] = _normalize_attempt(record, is_best=False, tag=tag or None)
        order.append(key)
    else:
        _overlay_research(by_key[key], record)
        if isinstance(record.get("attempt"), int) and not isinstance(record.get("attempt"), bool):
            by_key[key]["attempt"] = record["attempt"]
        diffstat = record.get("diffstat")
        if isinstance(diffstat, str) and diffstat.strip():
            by_key[key]["diffstat"] = diffstat.strip()


def _merge_experiment(
    by_key: dict[tuple[str, int], dict[str, Any]],
    order: list[tuple[str, int]],
    record: dict[str, Any],
) -> None:
    if "attempts" in record and isinstance(record["attempts"], list):
        for item in record["attempts"]:
            if isinstance(item, dict):
                _merge_experiment(by_key, order, item)
        return
    n = record.get("n")
    if isinstance(n, bool) or not isinstance(n, int):
        n = record.get("attempt")
    if isinstance(n, bool) or not isinstance(n, int):
        return
    tag = record.get("tag") if isinstance(record.get("tag"), str) else ""
    key = (tag, n)
    # Prefer an existing measurement on the same n even if the experiment omitted tag.
    if key not in by_key and tag == "":
        bare = [existing for existing in order if existing[1] == n]
        if len(bare) == 1:
            key = bare[0]
    if key not in by_key:
        by_key[key] = _normalize_attempt(record, is_best=_as_bool(record.get("is_best")), tag=tag or None)
        order.append(key)
        return
    target = by_key[key]
    _overlay_research(target, record)
    examples = record.get("counterexamples")
    if isinstance(examples, list):
        target["counterexamples"] = examples
    diffstat = record.get("diffstat")
    if isinstance(diffstat, str) and diffstat.strip() and not target.get("diffstat"):
        target["diffstat"] = diffstat.strip()
    _apply_lean(target, record.get("parts") if isinstance(record.get("parts"), dict) else record)


def _normalize_attempt(
    item: dict[str, Any],
    *,
    is_best: bool,
    tag: str | None = None,
) -> dict[str, Any]:
    parts = item.get("parts") if isinstance(item.get("parts"), dict) else {}
    n = item.get("n")
    if isinstance(n, bool) or not isinstance(n, int):
        n = item.get("attempt") if isinstance(item.get("attempt"), int) and not isinstance(item.get("attempt"), bool) else None
    attempt_num = item.get("attempt")
    if isinstance(attempt_num, bool) or not isinstance(attempt_num, int):
        attempt_num = n
    valid = item.get("valid")
    if not isinstance(valid, bool):
        valid = True
    strategy = item.get("strategy") if item.get("strategy") in _STRATEGIES else None
    hypothesis = item.get("hypothesis")
    if not isinstance(hypothesis, str) or not hypothesis.strip():
        hypothesis = None
    else:
        hypothesis = hypothesis.strip()
    constraints = item.get("constraints") if isinstance(item.get("constraints"), dict) else {}
    diffstat = item.get("diffstat")
    if not isinstance(diffstat, str) or not diffstat.strip():
        diffstat = None
    else:
        diffstat = diffstat.strip()
    examples = item.get("counterexamples") if isinstance(item.get("counterexamples"), list) else []
    score = item.get("score")
    if isinstance(score, bool) or not isinstance(score, (int, float)):
        score = None
    ok = item.get("ok")
    if not isinstance(ok, bool):
        ok = score is not None and item.get("error") in (None, "")
    error = item.get("error") if isinstance(item.get("error"), str) else None
    row: dict[str, Any] = {
        "n": n,
        "attempt": attempt_num,
        "tag": tag if tag is not None else (item.get("tag") if isinstance(item.get("tag"), str) else None),
        "ok": ok,
        "score": score,
        "valid": valid,
        "constraints": {str(k): bool(v) for k, v in constraints.items() if isinstance(v, bool)},
        "parts": dict(parts),
        "hypothesis": hypothesis,
        "strategy": strategy,
        "is_best": bool(is_best),
        "diffstat": diffstat,
        "counterexamples": examples,
        "error": error,
    }
    _apply_lean(row, parts)
    _apply_lean(row, item)
    return row


def _overlay_research(row: dict[str, Any], source: dict[str, Any]) -> None:
    if source.get("valid") is False:
        row["valid"] = False
    elif source.get("valid") is True and row.get("valid") is not False:
        row["valid"] = True
    constraints = source.get("constraints")
    if isinstance(constraints, dict) and constraints and not row.get("constraints"):
        row["constraints"] = {str(k): bool(v) for k, v in constraints.items() if isinstance(v, bool)}
    hypothesis = source.get("hypothesis")
    if isinstance(hypothesis, str) and hypothesis.strip() and not row.get("hypothesis"):
        row["hypothesis"] = hypothesis.strip()
    strategy = source.get("strategy")
    if strategy in _STRATEGIES and not row.get("strategy"):
        row["strategy"] = strategy
    examples = source.get("counterexamples")
    if isinstance(examples, list) and examples and not row.get("counterexamples"):
        row["counterexamples"] = examples
    parts = source.get("parts")
    if isinstance(parts, dict) and parts and not row.get("parts"):
        row["parts"] = dict(parts)
        _apply_lean(row, parts)


def _apply_lean(row: dict[str, Any], source: dict[str, Any]) -> None:
    for key in _LEAN_KEYS:
        value = source.get(key)
        if isinstance(value, bool) or not isinstance(value, int):
            continue
        if row.get(key) is None:
            row[key] = value


def _summarize(attempts: list[dict[str, Any]], tags: dict[str, Any] | None) -> dict[str, Any]:
    best = next((item for item in attempts if item.get("is_best")), None)
    latest = attempts[-1] if attempts else None
    tag_names = [name for name in (tags or {}) if isinstance(name, str)]
    objective = None
    if tags and len(tag_names) == 1 and isinstance(tags.get(tag_names[0]), dict):
        objective = tags[tag_names[0]]
    elif tags and best and best.get("tag") in tags and isinstance(tags.get(best["tag"]), dict):
        objective = tags[best["tag"]]
    return {
        "tag": (best or latest or {}).get("tag") if attempts else (tag_names[0] if len(tag_names) == 1 else None),
        "tags": tag_names,
        "status": objective.get("status") if isinstance(objective, dict) else None,
        "direction": objective.get("direction") if isinstance(objective, dict) else None,
        "measure": objective.get("measure") if isinstance(objective, dict) else None,
        "target": objective.get("target") if isinstance(objective, dict) else None,
        "attempt_count": len(attempts),
        "best_n": None if best is None else best.get("n"),
        "best_score": None if best is None else best.get("score"),
        "valid_count": sum(1 for item in attempts if item.get("valid") is True and item.get("ok") is not False),
        "invalid_count": sum(1 for item in attempts if item.get("valid") is False),
        "targets_proved": None if latest is None else latest.get("targets_proved"),
        "lemmas_proved": None if latest is None else latest.get("lemmas_proved"),
        "sorry_count": None if latest is None else latest.get("sorry_count"),
        "strategies": [item.get("strategy") for item in attempts if item.get("strategy")],
    }


def _read_experiment_records(root: Path) -> list[dict[str, Any]]:
    directory = root / EXPERIMENTS_DIR
    if not directory.is_dir():
        return []
    records: list[dict[str, Any]] = []
    demo = (root / DEMO_REL).resolve()
    paths = sorted(directory.rglob("*"))
    for path in paths:
        if not path.is_file():
            continue
        if path.resolve() == demo:
            continue
        suffix = path.suffix.lower()
        if suffix == ".jsonl":
            records.extend(_read_jsonl(path))
        elif suffix == ".json":
            payload = _read_json_value(path)
            if isinstance(payload, dict):
                records.append(payload)
            elif isinstance(payload, list):
                records.extend(item for item in payload if isinstance(item, dict))
    return records


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return []
    rows: list[dict[str, Any]] = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        try:
            payload = json.loads(stripped)
        except json.JSONDecodeError:
            continue
        if isinstance(payload, dict):
            rows.append(payload)
    return rows


def _read_json_object(path: Path) -> dict[str, Any] | None:
    payload = _read_json_value(path)
    return payload if isinstance(payload, dict) else None


def _read_json_value(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def _as_bool(value: Any) -> bool:
    return value is True


__all__ = ["DEMO_REL", "LEDGER_REL", "OBJECTIVES_REL", "project_root_from", "read_lab"]
