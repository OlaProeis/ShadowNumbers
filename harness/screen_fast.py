"""Fast 5-second smoke screen for Track A and Track B research candidates.

Loads a deterministic 30-case slice from the protected benchmark datasets,
runs the AST anti-cheat audit, and executes baseline candidate hooks on that
slice under a strict wall-clock budget.

Runnable as ``python -m harness.screen_fast``.
"""

from __future__ import annotations

import json
import math
import sys
import time
from fractions import Fraction
from pathlib import Path
from typing import Any

from harness.check_invariants import audit_research_ast
from research.track_a_shadow_functional import shadow_functional
from research.track_b_tensor_bound import construct_dyadic_approximation, spectral_functional

_RUNTIME_BUDGET_SEC = 5.0
_ABC_STRATA = (
    "famous_high_q",
    "parametric_families",
    "random_stratified",
    "holdout_adversarial",
)
_ABC_PER_STRATUM = (4, 4, 4, 3)  # 15 Track A cases
_TENSOR_SMOKE_COUNT = 15  # every other row of the 6×5 grid → 15 Track B cases


def _project_root() -> Path:
    return Path(__file__).resolve().parent.parent


def load_abc_smoke_slice(root: Path | None = None) -> list[dict[str, Any]]:
    """Deterministic 15 triples spanning all abc benchmark strata."""
    base = root if root is not None else _project_root()
    path = base / "harness" / "datasets" / "abc_benchmark.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    cases: list[dict[str, Any]] = []
    for stratum, count in zip(_ABC_STRATA, _ABC_PER_STRATUM, strict=True):
        pool = data[stratum]
        for i in range(count):
            idx = (i * 9973 + 42) % len(pool)
            cases.append(pool[idx])
    return cases


def load_tensor_smoke_slice(root: Path | None = None) -> list[tuple[dict[str, Any], dict[str, Any]]]:
    """Deterministic 15 (geometry, test_grid row) pairs from the tensor benchmark."""
    base = root if root is not None else _project_root()
    path = base / "harness" / "datasets" / "tensor_geometries.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    flat: list[tuple[dict[str, Any], dict[str, Any]]] = []
    for geom in data["geometries"]:
        for row in geom["test_grid"]:
            flat.append((geom, row))
    if len(flat) != 30:
        raise ValueError(f"expected 30 tensor grid rows, got {len(flat)}")
    return [flat[i] for i in range(0, 30, 2)]


def _finite_fraction(value: Any) -> bool:
    if isinstance(value, Fraction):
        return True
    if isinstance(value, (int, float)):
        return math.isfinite(float(value)) and not isinstance(value, bool)
    return False


def run_smoke_candidates(
    abc_cases: list[dict[str, Any]],
    tensor_cases: list[tuple[dict[str, Any], dict[str, Any]]],
) -> str | None:
    """Run candidates on the smoke slice. Return an error message or None on success."""
    for case in abc_cases:
        a, b, c = int(case["a"]), int(case["b"]), int(case["c"])
        try:
            value = shadow_functional(a, b, c)
        except Exception as exc:
            return f"Track A smoke failed on triple ({a},{b},{c}): {type(exc).__name__}: {exc}"
        if not _finite_fraction(value):
            return f"Track A smoke non-finite output on triple ({a},{b},{c}): {value!r}"
        sym = shadow_functional(b, a, c)
        if sym != value:
            return f"Track A symmetry failed on triple ({a},{b},{c})"

    for geom, row in tensor_cases:
        n, eps, q = int(row["n"]), row["eps"], int(row["q"])
        geom_id = geom.get("id", "?")
        try:
            built = construct_dyadic_approximation(geom, n, eps, q)
            phi = spectral_functional(built.target_tensor)
        except Exception as exc:
            return (
                f"Track B smoke failed on {geom_id} n={n} eps={eps} q={q}: "
                f"{type(exc).__name__}: {exc}"
            )
        if not _finite_fraction(phi):
            return f"Track B smoke non-finite phi_S on {geom_id} n={n}: {phi!r}"
        if not built.simultaneous_satisfied:
            return f"Track B smoke construction bounds not satisfied on {geom_id} n={n}"

    return None


def screen_fast(project_root: Path | None = None) -> tuple[bool, str]:
    """Run AST audit and smoke execution. Returns (passed, message)."""
    root = project_root if project_root is not None else _project_root()
    deadline = time.perf_counter() + _RUNTIME_BUDGET_SEC

    ast_report = audit_research_ast(root)
    if not ast_report.get("ast_clean"):
        viol = ast_report.get("violations") or []
        first = viol[0] if viol else {}
        detail = first.get("detail") or first.get("rule") or "AST violations"
        return False, f"AST audit failed: {detail}"
    if not ast_report.get("track_a_non_circular"):
        return False, "AST audit failed: Track A circular / forbidden import"

    abc_cases = load_abc_smoke_slice(root)
    tensor_cases = load_tensor_smoke_slice(root)
    if len(abc_cases) + len(tensor_cases) != 30:
        return False, f"smoke slice size mismatch: {len(abc_cases)} + {len(tensor_cases)} != 30"

    err = run_smoke_candidates(abc_cases, tensor_cases)
    if err is not None:
        return False, err

    if time.perf_counter() > deadline:
        return False, f"runtime budget exceeded ({_RUNTIME_BUDGET_SEC}s)"

    return True, f"smoke ok ({len(abc_cases)} abc + {len(tensor_cases)} tensor cases)"


def main() -> int:
    started = time.perf_counter()
    ok, message = screen_fast()
    elapsed = time.perf_counter() - started
    if not ok:
        print(message, file=sys.stderr)
        return 1
    if elapsed >= _RUNTIME_BUDGET_SEC:
        print(
            f"runtime budget exceeded ({elapsed:.2f}s >= {_RUNTIME_BUDGET_SEC}s)",
            file=sys.stderr,
        )
        return 1
    print(message)
    return 0


if __name__ == "__main__":
    sys.exit(main())