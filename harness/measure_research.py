"""Deterministic composite scorer and experiment telemetry writer.

Runnable as ``python -m harness.measure_research``. Loads invariant flags from
``harness.check_invariants``, scores Track A on ``abc_benchmark.json`` and
Track B on ``tensor_geometries.json``, and writes one attempt artifact plus a
journal line under ``experiments/``.

Stdout is a single JSON object ``{score, valid, constraints, parts}``.
``valid`` is true only when every constraint flag is true. Diagnostics and
counterexamples are still persisted when ``valid`` is false.

The composite is on ``[0, 100]``: 50 points for Track A (holdout Spearman
tightness against abc quality, high-q versus random separation, and an
overfitting-gap penalty) and 50 points for Track B (verified lower-bound
tightness times closeness of the dyadic wire cost to ``Delta(I) * log2(d)``,
scaled by how much of the bond-dimension budget the construction's spectral
functional actually uses). The current baselines sit in the mid-20s because
the valuation functional does not track abc quality and the dyadic copy tensor
uses only a small slice of ``d = 2^n``.
"""

from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path
from typing import Any

from sympy import factorint, sympify

from harness.check_invariants import check_invariants
from research.track_a_shadow_functional import shadow_functional
from research.track_b_tensor_bound import (
    construct_dyadic_approximation,
    lower_bound,
    spectral_functional,
)

_ABC_STRATA = (
    "famous_high_q",
    "parametric_families",
    "random_stratified",
    "holdout_adversarial",
)
_HOLDOUT = "holdout_adversarial"
_HIGH_Q = "famous_high_q"
_RANDOM = "random_stratified"


def _project_root(root: Path | None = None) -> Path:
    if root is not None:
        return Path(root).resolve()
    return Path(__file__).resolve().parent.parent


def _ranks(values: list[float]) -> list[float]:
    order = sorted(range(len(values)), key=lambda i: values[i])
    ranks = [0.0] * len(values)
    i = 0
    while i < len(values):
        j = i
        while j + 1 < len(values) and values[order[j + 1]] == values[order[i]]:
            j += 1
        average = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            ranks[order[k]] = average
        i = j + 1
    return ranks


def _spearman(xs: list[float], ys: list[float]) -> float:
    if len(xs) < 2 or len(xs) != len(ys):
        return 0.0
    rx = _ranks(xs)
    ry = _ranks(ys)
    mean_x = sum(rx) / len(rx)
    mean_y = sum(ry) / len(ry)
    cov = sum((a - mean_x) * (b - mean_y) for a, b in zip(rx, ry))
    var_x = math.sqrt(sum((a - mean_x) ** 2 for a in rx))
    var_y = math.sqrt(sum((b - mean_y) ** 2 for b in ry))
    if var_x == 0.0 or var_y == 0.0:
        return 0.0
    return cov / (var_x * var_y)


def _median(values: list[float]) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    mid = len(ordered) // 2
    if len(ordered) % 2 == 1:
        return ordered[mid]
    return 0.5 * (ordered[mid - 1] + ordered[mid])


def _clamp01(value: float) -> float:
    if not math.isfinite(value):
        return 0.0
    if value < 0.0:
        return 0.0
    if value > 1.0:
        return 1.0
    return value


def _radical(n: int) -> int:
    primes = factorint(n)
    rad = 1
    for prime in primes:
        rad *= int(prime)
    return rad


def _abc_quality(a: int, b: int, c: int) -> float | None:
    # rad(abc) is the square-free kernel of the product, not the product of radicals.
    rad = _radical(a * b * c)
    if rad <= 1 or c <= 1:
        return None
    return math.log(c) / math.log(rad)


def _load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _score_track_a(benchmark: dict[str, Any]) -> dict[str, Any]:
    by_stratum: dict[str, list[tuple[float, float]]] = {name: [] for name in _ABC_STRATA}
    failures: list[dict[str, Any]] = []
    for stratum in _ABC_STRATA:
        for record in benchmark[stratum]:
            a = int(record["a"])
            b = int(record["b"])
            c = int(record["c"])
            ident = record.get("id")
            try:
                functional = float(shadow_functional(a, b, c))
                quality = _abc_quality(a, b, c)
            except Exception as exc:
                failures.append(
                    {
                        "id": ident,
                        "stratum": stratum,
                        "error": f"{type(exc).__name__}: {exc}",
                    }
                )
                continue
            if quality is None or not math.isfinite(functional) or not math.isfinite(quality):
                failures.append({"id": ident, "stratum": stratum, "error": "non-finite"})
                continue
            by_stratum[stratum].append((functional, quality))

    def _pairs(names: tuple[str, ...] | list[str]) -> tuple[list[float], list[float]]:
        funcs: list[float] = []
        quals: list[float] = []
        for name in names:
            for functional, quality in by_stratum[name]:
                funcs.append(functional)
                quals.append(quality)
        return funcs, quals

    hold_f, hold_q = _pairs((_HOLDOUT,))
    train_names = tuple(name for name in _ABC_STRATA if name != _HOLDOUT)
    train_f, train_q = _pairs(train_names)
    hold_rho = _spearman(hold_f, hold_q)
    train_rho = _spearman(train_f, train_q)
    tightness = _clamp01(hold_rho)
    famous = [functional for functional, _quality in by_stratum[_HIGH_Q]]
    random_vals = [functional for functional, _quality in by_stratum[_RANDOM]]
    med_high = _median(famous)
    med_random = _median(random_vals)
    scale = abs(med_high) + abs(med_random)
    separation = 0.0 if scale == 0.0 else _clamp01((med_high - med_random) / scale)
    gap = _clamp01(abs(train_rho - hold_rho) / 2.0)
    # Signal is predictive tightness and high-q separation. A train/holdout
    # disagreement scales that signal down; a flat functional earns neither.
    unit = (0.5 * tightness + 0.5 * separation) * (1.0 - gap)
    points = 50.0 * unit
    return {
        "points": points,
        "holdout_predictive_tightness": tightness,
        "high_q_separation": separation,
        "overfitting_gap": gap,
        "holdout_spearman": hold_rho,
        "train_spearman": train_rho,
        "median_famous": med_high,
        "median_random": med_random,
        "counts": {name: len(by_stratum[name]) for name in _ABC_STRATA},
        "failures": failures,
    }


def _reference_delta(geometry: dict[str, Any]) -> float:
    reference = geometry.get("reference")
    raw = reference.get("delta_I") if isinstance(reference, dict) else None
    if isinstance(raw, str) and raw.strip():
        value = float(sympify(raw))
        if math.isfinite(value) and value >= 0.0:
            return value
    return 0.0


def _score_track_b(dataset: dict[str, Any]) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []
    for geometry in dataset["geometries"]:
        delta = _reference_delta(geometry)
        for grid in geometry["test_grid"]:
            n = int(grid["n"])
            eps = grid["eps"]
            q = int(grid["q"])
            ident = f"{geometry.get('id')}:n={n}:q={q}:eps={eps}"
            try:
                built = construct_dyadic_approximation(geometry, n, eps, q)
                bound = float(lower_bound(geometry, n, eps, q))
                cost = float(built.wire_cost)
                phi = float(spectral_functional(built.approx_tensor))
            except Exception as exc:
                failures.append({"id": ident, "error": f"{type(exc).__name__}: {exc}"})
                rows.append({"id": ident, "row_score": 0.0})
                continue
            verified = bool(
                built.simultaneous_satisfied
                and built.euclidean_satisfied
                and built.two_adic_satisfied
                and math.isfinite(bound)
                and math.isfinite(cost)
                and math.isfinite(phi)
            )
            reference = delta * n  # Delta(I) * log2(d) with d = 2^n
            if not verified or cost <= 0.0 or reference < 0.0:
                tightness = 0.0
                closeness = 0.0
            else:
                tightness = _clamp01(bound / cost) if bound <= cost * (1.0 + 1e-6) else 0.0
                if reference == 0.0:
                    closeness = 1.0 if cost == 0.0 else 0.0
                else:
                    closeness = _clamp01(1.0 - abs(cost - reference) / reference)
            utilization = 0.0 if n <= 0 else _clamp01(phi / float(n))
            # Squaring utilization keeps a rank-2 copy on a 2^n bond from
            # saturating the track while still scoring exact verified bounds.
            row_score = tightness * closeness * utilization * utilization
            rows.append(
                {
                    "id": ident,
                    "tightness": tightness,
                    "closeness": closeness,
                    "utilization": utilization,
                    "row_score": row_score,
                    "verified": verified,
                }
            )
    mean_score = sum(row["row_score"] for row in rows) / len(rows) if rows else 0.0
    verified_tight = [
        row["tightness"] for row in rows if "tightness" in row
    ]
    verified_close = [
        row["closeness"] for row in rows if "closeness" in row
    ]
    return {
        "points": 50.0 * mean_score,
        "wire_lower_bound_tightness": (
            sum(verified_tight) / len(verified_tight) if verified_tight else 0.0
        ),
        "dyadic_approach": (
            sum(verified_close) / len(verified_close) if verified_close else 0.0
        ),
        "mean_row_score": mean_score,
        "cases": len(rows),
        "failures": failures,
        "rows": rows,
    }


def _json_ready(value: Any) -> Any:
    if isinstance(value, Fraction):
        return str(value)
    if isinstance(value, dict):
        return {str(k): _json_ready(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_ready(item) for item in value]
    if isinstance(value, float):
        if math.isfinite(value):
            return value
        return None
    if isinstance(value, (str, int, bool)) or value is None:
        return value
    return str(value)


def _counterexamples(report: dict[str, Any]) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = []
    for item in report.get("violations") or []:
        if isinstance(item, dict) and "invariant" in item:
            found.append(item)
    return found


def _next_attempt_index(runs_dir: Path) -> int:
    existing = [
        path
        for path in runs_dir.glob("attempt-*.json")
        if path.is_file()
    ]
    return len(existing) + 1


def _finite_score(value: float) -> float:
    if not math.isfinite(value):
        return 0.0
    return round(value, 6)


def measure(project_root: Path | None = None) -> dict[str, Any]:
    """Score both tracks, persist telemetry, and return the stdout payload."""
    root = _project_root(project_root)
    report = check_invariants(root)
    constraints = {
        str(key): bool(value)
        for key, value in dict(report.get("constraints") or {}).items()
    }
    valid = bool(constraints) and all(flag is True for flag in constraints.values())
    examples = _counterexamples(report)

    abc = _load_json(root / "harness" / "datasets" / "abc_benchmark.json")
    tensors = _load_json(root / "harness" / "datasets" / "tensor_geometries.json")
    track_a = _score_track_a(abc)
    track_b = _score_track_b(tensors)
    score = _finite_score(float(track_a["points"]) + float(track_b["points"]))

    parts = {
        "track_a": _finite_score(float(track_a["points"])),
        "track_b": _finite_score(float(track_b["points"])),
        "holdout_predictive_tightness": _finite_score(float(track_a["holdout_predictive_tightness"])),
        "high_q_separation": _finite_score(float(track_a["high_q_separation"])),
        "overfitting_gap": _finite_score(float(track_a["overfitting_gap"])),
        "wire_lower_bound_tightness": _finite_score(float(track_b["wire_lower_bound_tightness"])),
        "dyadic_approach": _finite_score(float(track_b["dyadic_approach"])),
        "counterexample_count": len(examples),
    }

    runs_dir = root / "experiments" / "runs"
    runs_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    attempt_n = _next_attempt_index(runs_dir)
    filename = f"attempt-{stamp}.json"
    artifact = {
        "n": attempt_n,
        "attempt": attempt_n,
        "tag": "phase-2",
        "ok": True,
        "score": score,
        "valid": valid,
        "is_best": False,
        "hypothesis": (
            "Score holdout abc quality prediction and high-q separation against "
            "verified dyadic wire networks approaching Delta(I) log2(d)."
        ),
        "strategy": "explore",
        "constraints": constraints,
        "parts": parts,
        "counterexamples": examples,
        "timestamp": stamp,
        "diagnostics": {
            "track_a": {key: value for key, value in track_a.items() if key != "failures"},
            "track_a_failures": track_a["failures"],
            "track_b": {
                key: value
                for key, value in track_b.items()
                if key not in {"failures", "rows"}
            },
            "track_b_failures": track_b["failures"],
            "invariant_details": report.get("details"),
            "violation_count": len(report.get("violations") or []),
        },
    }
    (runs_dir / filename).write_text(
        json.dumps(_json_ready(artifact), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    journal_path = root / "experiments" / "journal.jsonl"
    summary = {
        "timestamp": stamp,
        "n": attempt_n,
        "attempt": attempt_n,
        "tag": "phase-2",
        "score": score,
        "valid": valid,
        "constraints": constraints,
        "parts": parts,
        "counterexample_count": len(examples),
        "run": f"experiments/runs/{filename}",
    }
    with journal_path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(summary, sort_keys=True) + "\n")

    return {
        "score": score,
        "valid": valid,
        "constraints": constraints,
        "parts": parts,
    }


def main() -> int:
    payload = measure()
    print(json.dumps(payload, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
