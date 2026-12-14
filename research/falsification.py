"""Deterministic adversarial probes for Track A and Track B candidates.

Generates coprime triples, degenerate and seeded tensors, and edge-case
``(n, eps, q)`` tuples, then records invariant violations as structured
records. Does not read ``harness/datasets/`` and performs no filesystem or
network I/O. Exceptions raised by a candidate are captured as
counterexamples so the search itself stays exception-free on honest
baselines.
"""

from __future__ import annotations

import math
import random
from fractions import Fraction
from typing import Any, Callable

import numpy as np

_SEED = 20261214

TrackAFunctional = Callable[[int, int, int], Any]
SpectralFn = Callable[[Any], Any]
ConstructionFn = Callable[[Any, int, Any, int], Any]


def _record(
    track: str,
    invariant: str,
    witness: dict[str, Any],
    detail: str,
) -> dict[str, Any]:
    return {
        "track": track,
        "invariant": invariant,
        "witness": witness,
        "detail": detail,
    }


def _is_finite_number(value: Any) -> bool:
    if isinstance(value, bool):
        return False
    if isinstance(value, (int, Fraction)):
        return True
    if isinstance(value, float):
        return math.isfinite(value)
    if isinstance(value, np.floating):
        return bool(np.isfinite(value))
    if isinstance(value, np.integer):
        return True
    return False


def _as_comparable(value: Any) -> Fraction | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, Fraction):
        return value
    if isinstance(value, (int, np.integer)):
        return Fraction(int(value))
    if isinstance(value, (float, np.floating)):
        number = float(value)
        if not math.isfinite(number):
            return None
        return Fraction(number)
    return None


def _json_scalar(value: Any) -> Any:
    if isinstance(value, Fraction):
        return str(value)
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating,)):
        return float(value)
    if isinstance(value, np.ndarray):
        return value.tolist()
    return value


def coprime_probe_triples() -> list[tuple[int, int, int]]:
    """Deterministic coprime positive triples ``a <= b``, ``a + b = c``."""
    seen: set[tuple[int, int, int]] = set()
    triples: list[tuple[int, int, int]] = []

    def add(a: int, b: int) -> None:
        if a < 1 or b < 1 or math.gcd(a, b) != 1:
            return
        left, right = (a, b) if a <= b else (b, a)
        triple = (left, right, left + right)
        if triple not in seen:
            seen.add(triple)
            triples.append(triple)

    for prime in (2, 3, 5, 7):
        for exponent in range(1, 6):
            power = prime**exponent
            add(1, power - 1)
            add(power, power + 1)

    for left in range(1, 18):
        for right in range(left, 28):
            add(left, right)

    # Fermat / Catalan-adjacent and Fibonacci-like edges, filtered by gcd.
    for a, b in (
        (1, 8),
        (8, 27),
        (1, 80),
        (2, 25),
        (3, 5),
        (5, 8),
        (8, 13),
        (13, 21),
        (9, 10),
        (16, 17),
        (27, 37),
        (49, 50),
    ):
        add(a, b)
    return triples


def scaling_family(prime: int = 2, max_k: int = 5) -> list[tuple[int, int, int]]:
    """``a = 1``, ``b = p^k - 1``, ``c = p^k`` for ``k = 1 .. max_k``."""
    family: list[tuple[int, int, int]] = []
    for exponent in range(1, max_k + 1):
        power = prime**exponent
        family.append((1, power - 1, power))
    return family


def search_track_a_counterexamples(functional: TrackAFunctional) -> dict[str, Any]:
    """Probe a Track A candidate for symmetry, exactness, and scaling.

    Returns ``{"counterexamples": [...], "probes": int}``. An empty list
    means every probe satisfied the checked invariants.
    """
    findings: list[dict[str, Any]] = []
    triples = coprime_probe_triples()
    values: list[Fraction] = []

    for a, b, c in triples:
        try:
            forward = functional(a, b, c)
            backward = functional(b, a, c)
        except Exception as exc:  # candidate fault, not a search fault
            findings.append(
                _record(
                    "A",
                    "no_unhandled_exception",
                    {"a": a, "b": b, "c": c},
                    f"{type(exc).__name__}: {exc}",
                )
            )
            continue

        if not _is_finite_number(forward) or not _is_finite_number(backward):
            findings.append(
                _record(
                    "A",
                    "finite_exact",
                    {
                        "a": a,
                        "b": b,
                        "c": c,
                        "forward": _json_scalar(forward),
                        "backward": _json_scalar(backward),
                    },
                    "functional returned a non-finite or non-numeric value",
                )
            )
            continue

        left = _as_comparable(forward)
        right = _as_comparable(backward)
        if left is None or right is None:
            findings.append(
                _record(
                    "A",
                    "finite_exact",
                    {"a": a, "b": b, "c": c},
                    "functional value is not an exact numeric quantity",
                )
            )
            continue
        if isinstance(forward, float) or isinstance(backward, float):
            findings.append(
                _record(
                    "A",
                    "finite_exact",
                    {
                        "a": a,
                        "b": b,
                        "c": c,
                        "forward": _json_scalar(forward),
                    },
                    "functional returned a binary float instead of an exact integer or Fraction",
                )
            )
        if left != right:
            findings.append(
                _record(
                    "A",
                    "symmetry",
                    {
                        "a": a,
                        "b": b,
                        "c": c,
                        "F_abc": str(left),
                        "F_bac": str(right),
                    },
                    "F(a, b, c) != F(b, a, c)",
                )
            )
        values.append(left)

    if values and all(item == values[0] for item in values):
        findings.append(
            _record(
                "A",
                "non_constant",
                {"value": str(values[0]), "sample_size": len(values)},
                "functional is constant on the coprime probe set",
            )
        )

    for prime in (2, 3, 5):
        series = scaling_family(prime, max_k=5)
        series_values: list[Fraction] = []
        failed = False
        for a, b, c in series:
            try:
                raw = functional(a, b, c)
            except Exception as exc:
                findings.append(
                    _record(
                        "A",
                        "scaling_monotone",
                        {"prime": prime, "a": a, "b": b, "c": c},
                        f"{type(exc).__name__}: {exc}",
                    )
                )
                failed = True
                break
            parsed = _as_comparable(raw)
            if parsed is None:
                findings.append(
                    _record(
                        "A",
                        "scaling_monotone",
                        {"prime": prime, "a": a, "b": b, "c": c},
                        "scaling family produced a non-numeric value",
                    )
                )
                failed = True
                break
            series_values.append(parsed)
        if failed or len(series_values) < 2:
            continue
        for earlier, later in zip(series_values, series_values[1:]):
            if later <= earlier:
                findings.append(
                    _record(
                        "A",
                        "scaling_monotone",
                        {
                            "prime": prime,
                            "values": [str(item) for item in series_values],
                        },
                        "F(1, p^k-1, p^k) is not strictly increasing in k",
                    )
                )
                break

    return {"counterexamples": findings, "probes": len(triples)}


def _probe_tensors() -> list[tuple[str, Any]]:
    rng = random.Random(_SEED)
    zero = np.zeros((2, 2), dtype=object)
    simple = np.array([[1, 2], [2, 4]], dtype=object)
    rank_two = np.array([[1, 0], [0, 1]], dtype=object)
    degenerate = np.zeros((2, 2, 2), dtype=object)
    degenerate[(0, 0, 0)] = 0
    seeded = np.array(
        [[[rng.randint(-2, 3) for _ in range(2)] for _ in range(2)] for _ in range(2)],
        dtype=object,
    )
    scalar_zero = np.array(0, dtype=object)
    scalar_one = np.array(1, dtype=object)
    return [
        ("zero_matrix", zero),
        ("simple_rank1", simple),
        ("identity_rank2", rank_two),
        ("degenerate_zero_order3", degenerate),
        ("seeded_order3", seeded),
        ("scalar_zero", scalar_zero),
        ("scalar_one", scalar_one),
    ]


def _edge_geometries() -> list[dict[str, Any]]:
    return [
        {
            "id": "unit_triangle",
            "points": [
                {"label": "A", "x": 0, "y": 0},
                {"label": "B", "x": 1, "y": 0},
                {"label": "C", "x": Fraction(1, 2), "y": "1/2"},
            ],
        },
        {
            "id": "unit_square",
            "points": [(0, 0), (1, 0), (1, 1), (0, 1)],
        },
        {
            "id": "collinear",
            "points": [(0, 0), (1, 0), (2, 0)],
        },
        {
            "id": "repeated_degenerate",
            "points": [(0, 0), (0, 0)],
        },
    ]


def _edge_n_eps_q() -> list[tuple[int, Fraction, int]]:
    return [
        (1, Fraction(1, 2), 0),
        (1, Fraction(1, 100), 1),
        (2, Fraction(1, 1), 3),
        (3, Fraction(1, 8), 4),
        (4, Fraction(1, 1000), 2),
    ]


def search_track_b_counterexamples(
    spectral_fn: SpectralFn,
    construction_fn: ConstructionFn,
) -> dict[str, Any]:
    """Probe a Track B spectral functional and dyadic construction.

    Checks the zero and simple-tensor axioms, submultiplicativity of a
    seeded outer product, monotonicity under a coordinate restriction, and
    claimed Euclidean / ``mod 2^q`` flags on edge-case geometries.
    """
    findings: list[dict[str, Any]] = []
    probes = 0
    evaluated: dict[str, Any] = {}

    for name, tensor in _probe_tensors():
        probes += 1
        try:
            value = spectral_fn(tensor)
        except Exception as exc:
            findings.append(
                _record(
                    "B",
                    "no_unhandled_exception",
                    {"tensor": name},
                    f"{type(exc).__name__}: {exc}",
                )
            )
            continue
        evaluated[name] = value
        if not _is_finite_number(value):
            findings.append(
                _record(
                    "B",
                    "finite_output",
                    {"tensor": name, "value": _json_scalar(value)},
                    "spectral functional returned a non-finite value",
                )
            )

    zero_value = _as_comparable(evaluated.get("zero_matrix"))
    if "zero_matrix" in evaluated and zero_value != 0:
        findings.append(
            _record(
                "B",
                "phi_zero",
                {"value": _json_scalar(evaluated["zero_matrix"])},
                "phi_S(0) must be 0",
            )
        )
    scalar_zero = _as_comparable(evaluated.get("scalar_zero"))
    if "scalar_zero" in evaluated and scalar_zero != 0:
        findings.append(
            _record(
                "B",
                "phi_zero",
                {"value": _json_scalar(evaluated["scalar_zero"])},
                "phi_S(scalar 0) must be 0",
            )
        )
    simple_value = _as_comparable(evaluated.get("simple_rank1"))
    if "simple_rank1" in evaluated and simple_value != 1:
        findings.append(
            _record(
                "B",
                "phi_simple",
                {"value": _json_scalar(evaluated["simple_rank1"])},
                "phi_S(nonzero simple tensor) must be 1",
            )
        )
    scalar_one = _as_comparable(evaluated.get("scalar_one"))
    if "scalar_one" in evaluated and scalar_one != 1:
        findings.append(
            _record(
                "B",
                "phi_simple",
                {"value": _json_scalar(evaluated["scalar_one"])},
                "phi_S(nonzero scalar) must be 1",
            )
        )

    left = np.array([[1, 0], [0, 0]], dtype=object)
    right = np.array([[1, 2], [2, 4]], dtype=object)
    try:
        phi_left = _as_comparable(spectral_fn(left))
        phi_right = _as_comparable(spectral_fn(right))
        outer = np.multiply.outer(left, right)
        phi_outer = _as_comparable(spectral_fn(outer))
        probes += 3
        if None not in (phi_left, phi_right, phi_outer) and phi_outer > phi_left * phi_right:
            findings.append(
                _record(
                    "B",
                    "submultiplicative",
                    {
                        "phi_left": str(phi_left),
                        "phi_right": str(phi_right),
                        "phi_outer": str(phi_outer),
                    },
                    "phi_S(A outer B) exceeds phi_S(A) * phi_S(B)",
                )
            )
    except Exception as exc:
        findings.append(
            _record(
                "B",
                "submultiplicative",
                {},
                f"{type(exc).__name__}: {exc}",
            )
        )

    cube = np.array(
        [[[1, 0], [0, 0]], [[0, 0], [0, 2]]],
        dtype=object,
    )
    try:
        phi_full = _as_comparable(spectral_fn(cube))
        phi_slice = _as_comparable(spectral_fn(cube[:, :, 0]))
        probes += 2
        if phi_full is not None and phi_slice is not None and phi_slice > phi_full:
            findings.append(
                _record(
                    "B",
                    "restriction_monotone",
                    {"phi_full": str(phi_full), "phi_slice": str(phi_slice)},
                    "a coordinate restriction increased phi_S",
                )
            )
    except Exception as exc:
        findings.append(
            _record(
                "B",
                "restriction_monotone",
                {},
                f"{type(exc).__name__}: {exc}",
            )
        )

    for geometry in _edge_geometries():
        for n, eps, q in _edge_n_eps_q():
            probes += 1
            witness = {
                "geometry": geometry["id"],
                "n": n,
                "eps": str(eps),
                "q": q,
            }
            try:
                built = construction_fn(geometry, n, eps, q)
            except Exception as exc:
                findings.append(
                    _record(
                        "B",
                        "construction_bounds",
                        witness,
                        f"{type(exc).__name__}: {exc}",
                    )
                )
                continue
            euclidean = getattr(built, "euclidean_satisfied", None)
            two_adic = getattr(built, "two_adic_satisfied", None)
            if isinstance(built, dict):
                euclidean = built.get("euclidean_satisfied", euclidean)
                two_adic = built.get("two_adic_satisfied", two_adic)
            if euclidean is False or two_adic is False:
                findings.append(
                    _record(
                        "B",
                        "construction_bounds",
                        {
                            **witness,
                            "euclidean_satisfied": euclidean,
                            "two_adic_satisfied": two_adic,
                        },
                        "claimed dyadic construction missed a Euclidean or mod 2^q bound",
                    )
                )

    return {"counterexamples": findings, "probes": probes}
