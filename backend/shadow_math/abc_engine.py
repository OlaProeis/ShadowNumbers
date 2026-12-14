"""Exact integer abc quality, prime shadows, and notable triples.

``analyze_abc`` computes ``c = a + b`` for positive coprime integers, the
exact radical ``rad(abc)``, the display quality

``q(a, b, c) = log(c) / log(rad(abc))``,

and a prime-shadow breakdown of each term. The same result compares the
triple with integer constants from Alpöge's ``AbcInequalityRationals.lean``,
resolved in order:

1. ``record_type == "constant"`` rows in ``corpus/notes/index.json`` whose
   filename mentions that Lean file;
2. a matching ``.lean`` file under ``corpus/raw/``;
3. the embedded fallback constants in this module
   (``comparison_source`` ``embedded-fallback``,
   ``epistemic_status`` ``unverified-announcement``).

The explicit comparison is the integer inequality

``c**D <= M**D * rad(abc)**(D + 1)``

where ``M`` is the radical multiplier and ``D`` is the quality denominator.
With ``M = 1`` this is ``q(a, b, c) <= 1 + 1/D``.

Embedded fallback (used when the corpus has no matching constant; offline
clones often have no ``corpus/raw`` yet):

- ``abcRadicalMultiplier = 1``
- ``abcQualityDenominator = 1``

so the fallback bound is ``c <= rad(abc)**2``. These integers are a local
display reference, not a claim that the Lean file proves them.
"""

from __future__ import annotations

import json
import math
import re
from pathlib import Path
from typing import Any

from shadow_math.corpus_sync import project_root_from
from shadow_math.integers import distinct_prime_factors, prime_factors, radical

ABC_LEAN_NAME = "AbcInequalityRationals.lean"

# Documented offline fallback. See module docstring.
EMBEDDED_FALLBACK_CONSTANTS: tuple[tuple[str, int], ...] = (
    ("abcRadicalMultiplier", 1),
    ("abcQualityDenominator", 1),
)
EMBEDDED_FALLBACK_SOURCE = "embedded-fallback"
EMBEDDED_FALLBACK_STATUS = "unverified-announcement"

_EXPLICIT_CONST = re.compile(
    r"^\s*(?:def|abbrev)\s+([A-Za-z_][A-Za-z0-9_']*)\s*(?::[^=]+)?:=\s*(\d+)\b",
    re.MULTILINE,
)
_MULTIPLIER_NAME = re.compile(r"multiplier", re.IGNORECASE)
_DENOMINATOR_NAME = re.compile(r"denominator", re.IGNORECASE)


def _require_positive_int(name: str, value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be a positive integer, got {value!r}")
    if value <= 0:
        raise ValueError(f"{name} must be a positive integer, got {value}")
    return value


def _prime_shadow(n: int) -> dict[str, Any]:
    factors = prime_factors(n)
    distinct = sorted(distinct_prime_factors(n))
    return {
        "n": n,
        "radical": radical(n),
        "prime_factors": {str(prime): exp for prime, exp in sorted(factors.items())},
        "distinct_primes": distinct,
    }


def _constants_from_pairs(pairs: list[tuple[str, int]]) -> dict[str, int]:
    """Map parsed ``(name, value)`` pairs onto multiplier ``M`` and denominator ``D``."""
    multiplier: int | None = None
    denominator: int | None = None
    for name, value in pairs:
        if value < 1:
            continue
        if multiplier is None and _MULTIPLIER_NAME.search(name):
            multiplier = value
        elif denominator is None and _DENOMINATOR_NAME.search(name):
            denominator = value
    positive = [(name, value) for name, value in pairs if value >= 1]
    if multiplier is None or denominator is None:
        unnamed = [
            value
            for name, value in positive
            if not _MULTIPLIER_NAME.search(name) and not _DENOMINATOR_NAME.search(name)
        ]
        if multiplier is None and denominator is None:
            if len(positive) == 1:
                denominator = positive[0][1]
                multiplier = 1
            elif len(unnamed) >= 2:
                multiplier, denominator = unnamed[0], unnamed[1]
            elif len(positive) >= 2:
                multiplier, denominator = positive[0][1], positive[1][1]
        elif multiplier is None:
            multiplier = unnamed[0] if unnamed else 1
        elif denominator is None:
            denominator = unnamed[0] if unnamed else None
    if multiplier is None or denominator is None or multiplier < 1 or denominator < 1:
        raise ValueError("Alpöge constants need a positive multiplier and quality denominator")
    return {"multiplier": multiplier, "quality_denominator": denominator}


def _bound_holds(c: int, rad_abc: int, multiplier: int, denominator: int) -> bool:
    """Exact check of ``c**D <= M**D * rad**(D + 1)``."""
    left = c**denominator
    right = (multiplier**denominator) * (rad_abc ** (denominator + 1))
    return left <= right


def _comparison_payload(
    *,
    c: int,
    rad_abc: int,
    source: str,
    epistemic_status: str,
    constants: list[dict[str, Any]],
    filename: str | None,
) -> dict[str, Any]:
    pairs = [(str(item["name"]), int(item["value"])) for item in constants]
    roles = _constants_from_pairs(pairs)
    multiplier = roles["multiplier"]
    denominator = roles["quality_denominator"]
    return {
        "comparison_source": source,
        "epistemic_status": epistemic_status,
        "filename": filename,
        "constants": [{"name": name, "value": value} for name, value in pairs],
        "multiplier": multiplier,
        "quality_denominator": denominator,
        "inequality": "c**D <= M**D * rad(abc)**(D + 1)",
        "bound_holds": _bound_holds(c, rad_abc, multiplier, denominator),
    }


def _index_constants(index_path: Path) -> tuple[list[dict[str, Any]], str] | None:
    if not index_path.is_file():
        return None
    try:
        payload = json.loads(index_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    records = payload.get("records") if isinstance(payload, dict) else None
    if not isinstance(records, list):
        return None
    matched: list[dict[str, Any]] = []
    statuses: list[str] = []
    filename: str | None = None
    for record in records:
        if not isinstance(record, dict) or record.get("record_type") != "constant":
            continue
        record_file = str(record.get("filename") or "").replace("\\", "/")
        if ABC_LEAN_NAME not in record_file:
            continue
        name = record.get("name")
        value = record.get("value")
        if not isinstance(name, str):
            continue
        try:
            parsed = int(value)
        except (TypeError, ValueError):
            continue
        if filename is None:
            filename = record_file
        if record_file != filename:
            continue
        matched.append({"name": name, "value": parsed})
        status = record.get("epistemic_status")
        if isinstance(status, str) and status:
            statuses.append(status)
    if not matched or filename is None:
        return None
    unique_status = set(statuses)
    if len(unique_status) == 1:
        status = statuses[0]
    elif not unique_status:
        status = EMBEDDED_FALLBACK_STATUS
    else:
        status = "mixed"
    return matched, status


def _raw_lean_constants(raw_root: Path) -> tuple[list[dict[str, Any]], str] | None:
    if not raw_root.is_dir():
        return None
    matches = sorted(
        path
        for path in raw_root.rglob("*.lean")
        if path.is_file() and ABC_LEAN_NAME in path.name
    )
    for path in matches:
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        constants = [
            {"name": name, "value": int(value)}
            for name, value in _EXPLICIT_CONST.findall(text)
        ]
        if constants:
            return constants, str(path).replace("\\", "/")
    return None


def resolve_alpoge_comparison(
    c: int,
    rad_abc: int,
    *,
    project_root: Path | None = None,
) -> dict[str, Any]:
    """Resolve Alpöge constants and compare ``c`` with ``rad_abc``.

    Search order is corpus index, then ``corpus/raw`` Lean text, then the
    embedded fallback.
    """
    root = project_root if project_root is not None else project_root_from()
    indexed = _index_constants(root / "corpus" / "notes" / "index.json")
    if indexed is not None:
        constants, status = indexed
        return _comparison_payload(
            c=c,
            rad_abc=rad_abc,
            source="corpus-index",
            epistemic_status=status,
            constants=constants,
            filename=ABC_LEAN_NAME,
        )
    raw = _raw_lean_constants(root / "corpus" / "raw")
    if raw is not None:
        constants, filename = raw
        return _comparison_payload(
            c=c,
            rad_abc=rad_abc,
            source="corpus-raw",
            epistemic_status=EMBEDDED_FALLBACK_STATUS,
            constants=constants,
            filename=filename,
        )
    fallback = [{"name": name, "value": value} for name, value in EMBEDDED_FALLBACK_CONSTANTS]
    return _comparison_payload(
        c=c,
        rad_abc=rad_abc,
        source=EMBEDDED_FALLBACK_SOURCE,
        epistemic_status=EMBEDDED_FALLBACK_STATUS,
        constants=fallback,
        filename=ABC_LEAN_NAME,
    )


def analyze_abc(a: int, b: int, *, project_root: Path | None = None) -> dict[str, Any]:
    """Analyze a positive coprime integer pair ``a``, ``b`` with ``c = a + b``.

    Raises
    ------
    ValueError
        If ``a`` or ``b`` is not a positive integer, or if ``gcd(a, b) != 1``.
    """
    a = _require_positive_int("a", a)
    b = _require_positive_int("b", b)
    gcd = math.gcd(a, b)
    if gcd != 1:
        raise ValueError(f"a and b must be coprime, got gcd(a, b) = {gcd}")
    c = a + b
    rad_abc = radical(a * b * c)
    if rad_abc <= 1:
        raise ValueError(f"rad(abc) must exceed 1 to define quality, got {rad_abc}")
    quality = math.log(c) / math.log(rad_abc)
    return {
        "a": a,
        "b": b,
        "c": c,
        "gcd": gcd,
        "rad_abc": rad_abc,
        "quality": quality,
        "prime_shadows": {
            "a": _prime_shadow(a),
            "b": _prime_shadow(b),
            "c": _prime_shadow(c),
        },
        "alpoge_comparison": resolve_alpoge_comparison(
            c,
            rad_abc,
            project_root=project_root,
        ),
    }


def power_of_two_triple(k: int) -> dict[str, Any]:
    """Return the coprime triple ``1 + (2**k - 1) = 2**k`` for integer ``k >= 1``."""
    k = _require_positive_int("k", k)
    return {
        "id": "power-of-two",
        "name": "Power-of-two family",
        "kind": "family-member",
        "k": k,
        "formula": "1 + (2^k - 1) = 2^k",
        "a": 1,
        "b": 2**k - 1,
        "c": 2**k,
    }


def get_notable_triples() -> list[dict[str, Any]]:
    """Curated abc triples: Reyssat, de Weger, Nitaj, and the power-of-two family.

    The family entry is controllable through ``power_of_two_triple(k)`` and
    includes explicit members for ``k = 1, 2, 8``.
    """
    reyssat_b = 3**10 * 109
    reyssat_c = 23**5
    de_weger_a = 11**2
    de_weger_b = 3**2 * 5**6 * 7**3
    de_weger_c = 2**21 * 23
    nitaj_a = 13 * 19**6
    nitaj_b = 2**30 * 5
    nitaj_c = 3**13 * 11**2 * 31
    return [
        {
            "id": "reyssat",
            "name": "Reyssat",
            "kind": "triple",
            "equation": "2 + 3^10 * 109 = 23^5",
            "a": 2,
            "b": reyssat_b,
            "c": reyssat_c,
        },
        {
            "id": "de-weger",
            "name": "de Weger",
            "kind": "triple",
            "equation": "11^2 + 3^2 * 5^6 * 7^3 = 2^21 * 23",
            "a": de_weger_a,
            "b": de_weger_b,
            "c": de_weger_c,
        },
        {
            "id": "nitaj",
            "name": "Nitaj",
            "kind": "triple",
            "equation": "13 * 19^6 + 2^30 * 5 = 3^13 * 11^2 * 31",
            "a": nitaj_a,
            "b": nitaj_b,
            "c": nitaj_c,
        },
        {
            "id": "power-of-two",
            "name": "Power-of-two family",
            "kind": "generator",
            "formula": "1 + (2^k - 1) = 2^k",
            "generator": "power_of_two_triple",
            "parameter": "k",
            "min_k": 1,
            "examples": [power_of_two_triple(k) for k in (1, 2, 8)],
        },
    ]
