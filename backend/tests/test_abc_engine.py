"""Tests for the integer abc engine and notable triples catalog."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from shadow_math.abc_engine import (
    analyze_abc,
    get_notable_triples,
    power_of_two_triple,
)
from shadow_math.integers import distinct_prime_factors, prime_factors, radical

# Reyssat: 2 + 3^10 * 109 = 23^5
REYSSAT_A = 2
REYSSAT_B = 3**10 * 109
REYSSAT_C = 23**5


def _write_index(root: Path, records: list[dict]) -> None:
    index = root / "corpus" / "notes" / "index.json"
    index.parent.mkdir(parents=True, exist_ok=True)
    index.write_text(json.dumps({"records": records}), encoding="utf-8")


def test_reyssat_radical_matches_integers_and_quality() -> None:
    # Isolated root has no corpus, so this also locks the embedded fallback.
    empty = Path(__file__).resolve().parent / "_abc_empty_unused"
    result = analyze_abc(REYSSAT_A, REYSSAT_B, project_root=empty)
    assert result["a"] == REYSSAT_A
    assert result["b"] == REYSSAT_B
    assert result["c"] == REYSSAT_C
    assert result["gcd"] == 1
    assert result["rad_abc"] == radical(REYSSAT_A * REYSSAT_B * REYSSAT_C)
    assert result["rad_abc"] == 2 * 3 * 109 * 23
    assert result["quality"] == pytest.approx(1.6299, abs=1e-4)
    for label, value in ("a", REYSSAT_A), ("b", REYSSAT_B), ("c", REYSSAT_C):
        shadow = result["prime_shadows"][label]
        assert shadow["radical"] == radical(value)
        assert shadow["distinct_primes"] == sorted(distinct_prime_factors(value))
        factors = {int(prime): exp for prime, exp in shadow["prime_factors"].items()}
        assert factors == prime_factors(value)
    comparison = result["alpoge_comparison"]
    assert comparison["comparison_source"] == "embedded-fallback"
    assert comparison["epistemic_status"] == "unverified-announcement"
    assert comparison["multiplier"] == 1
    assert comparison["quality_denominator"] == 1
    assert comparison["bound_holds"] is True


def test_alpoge_comparison_from_offline_index(tmp_path: Path) -> None:
    _write_index(
        tmp_path,
        [
            {
                "record_type": "constant",
                "filename": "statements/Other.lean",
                "name": "ignored",
                "value": "99",
                "epistemic_status": "verified",
            },
            {
                "record_type": "constant",
                "filename": "statements/AbcInequalityRationals.lean",
                "name": "abcRadicalMultiplier",
                "value": "2",
                "epistemic_status": "unverified-announcement",
            },
            {
                "record_type": "constant",
                "filename": "statements/AbcInequalityRationals.lean",
                "name": "abcQualityDenominator",
                "value": 4,
                "epistemic_status": "unverified-announcement",
            },
            {
                "record_type": "theorem",
                "filename": "statements/AbcInequalityRationals.lean",
                "name": "abc_inequality",
                "epistemic_status": "verified",
            },
        ],
    )
    raw = tmp_path / "corpus" / "raw" / "AbcInequalityRationals.lean"
    raw.parent.mkdir(parents=True, exist_ok=True)
    raw.write_text("def abcQualityDenominator : Nat := 9\n", encoding="utf-8")

    result = analyze_abc(1, 8, project_root=tmp_path)
    comparison = result["alpoge_comparison"]
    assert comparison["comparison_source"] == "corpus-index"
    assert comparison["epistemic_status"] == "unverified-announcement"
    assert comparison["filename"] == "AbcInequalityRationals.lean"
    assert comparison["constants"] == [
        {"name": "abcRadicalMultiplier", "value": 2},
        {"name": "abcQualityDenominator", "value": 4},
    ]
    assert comparison["multiplier"] == 2
    assert comparison["quality_denominator"] == 4
    assert comparison["inequality"] == "c**D <= M**D * rad(abc)**(D + 1)"
    assert isinstance(comparison["bound_holds"], bool)
    assert result["c"] == 9
    assert result["rad_abc"] == radical(1 * 8 * 9)


def test_alpoge_comparison_from_raw_lean_when_index_has_no_match(tmp_path: Path) -> None:
    _write_index(
        tmp_path,
        [
            {
                "record_type": "primer",
                "name": "notes",
                "epistemic_status": "classical-theorem",
            }
        ],
    )
    raw_dir = tmp_path / "corpus" / "raw" / "statements"
    raw_dir.mkdir(parents=True)
    (raw_dir / "AbcInequalityRationals.lean").write_text(
        "def abcRadicalMultiplier : Nat := 1\ndef abcQualityDenominator : Nat := 2\n",
        encoding="utf-8",
    )
    result = analyze_abc(2, 3, project_root=tmp_path)
    comparison = result["alpoge_comparison"]
    assert comparison["comparison_source"] == "corpus-raw"
    assert comparison["epistemic_status"] == "unverified-announcement"
    assert comparison["quality_denominator"] == 2
    assert comparison["multiplier"] == 1
    assert "AbcInequalityRationals.lean" in comparison["filename"]


@pytest.mark.parametrize(
    ("a", "b"),
    [(0, 1), (-3, 5), (1, -1), (4, 0)],
)
def test_rejects_non_positive(a: int, b: int) -> None:
    with pytest.raises(ValueError, match="positive integer"):
        analyze_abc(a, b)


@pytest.mark.parametrize(("a", "b"), [(True, 2), (2, False), (1.5, 2), ("2", 3)])
def test_rejects_non_integers(a: object, b: object) -> None:
    with pytest.raises(ValueError, match="positive integer"):
        analyze_abc(a, b)  # type: ignore[arg-type]


def test_rejects_non_coprime() -> None:
    with pytest.raises(ValueError, match="coprime"):
        analyze_abc(4, 6)
    with pytest.raises(ValueError, match="gcd"):
        analyze_abc(9, 15)


def test_notable_triples_catalog() -> None:
    catalog = get_notable_triples()
    by_id = {item["id"]: item for item in catalog}
    assert set(by_id) == {"reyssat", "de-weger", "nitaj", "power-of-two"}

    reyssat = by_id["reyssat"]
    assert reyssat["a"] + reyssat["b"] == reyssat["c"] == REYSSAT_C
    assert reyssat["equation"] == "2 + 3^10 * 109 = 23^5"

    de_weger = by_id["de-weger"]
    assert de_weger["a"] + de_weger["b"] == de_weger["c"]
    assert de_weger["a"] == 11**2
    assert de_weger["c"] == 2**21 * 23

    nitaj = by_id["nitaj"]
    assert nitaj["a"] + nitaj["b"] == nitaj["c"]
    assert nitaj["a"] == 13 * 19**6
    assert nitaj["c"] == 3**13 * 11**2 * 31

    family = by_id["power-of-two"]
    assert family["kind"] == "generator"
    assert family["formula"] == "1 + (2^k - 1) = 2^k"
    assert family["generator"] == "power_of_two_triple"
    for example in family["examples"]:
        assert example["a"] + example["b"] == example["c"]
        analyzed = analyze_abc(example["a"], example["b"], project_root=Path("/no/such/corpus"))
        assert analyzed["gcd"] == 1
        assert analyzed["c"] == example["c"]

    generated = power_of_two_triple(5)
    assert generated == {
        "id": "power-of-two",
        "name": "Power-of-two family",
        "kind": "family-member",
        "k": 5,
        "formula": "1 + (2^k - 1) = 2^k",
        "a": 1,
        "b": 31,
        "c": 32,
    }
    with pytest.raises(ValueError, match="positive integer"):
        power_of_two_triple(0)


def test_concrete_catalog_entries_are_coprime(tmp_path: Path) -> None:
    for item in get_notable_triples():
        if item["kind"] != "triple":
            continue
        result = analyze_abc(item["a"], item["b"], project_root=tmp_path)
        assert result["c"] == item["c"]
        assert result["rad_abc"] == radical(item["a"] * item["b"] * item["c"])
