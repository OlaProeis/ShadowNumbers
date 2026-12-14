"""Exact p-adic valuations, ultrametric inequality, and Ostrowski product formula."""

from __future__ import annotations

from fractions import Fraction

import pytest

from shadow_math.padic import adelic_shadows, padic_norm, padic_valuation

def _sample_rationals() -> list[Fraction]:
    """More than 100 nonzero rationals: negatives, units, and prime powers."""
    values: list[Fraction] = [
        Fraction(1),
        Fraction(-1),
        Fraction(23**5),
        Fraction(-(2**10), 3**5),
        Fraction(2**40, 3**15 * 23**5),
        Fraction(-7919**2, 2 * 3),
        Fraction(12, 35),
        Fraction(-12, 35),
    ]
    for numerator in range(-12, 13):
        if numerator == 0:
            continue
        for denominator in (1, 2, 3, 5, 7, 12, 35):
            values.append(Fraction(numerator, denominator))
    unique: dict[Fraction, None] = dict.fromkeys(values)
    return list(unique)


RATIONALS = _sample_rationals()
assert len(RATIONALS) >= 100

TRIANGLE_POINTS = [
    Fraction(0),
    Fraction(1),
    Fraction(-1),
    Fraction(2),
    Fraction(3),
    Fraction(4),
    Fraction(6),
    Fraction(7),
    Fraction(12, 35),
    Fraction(-8, 3),
    Fraction(23**5),
    Fraction(1, 49),
    Fraction(9, 8),
    Fraction(-15, 14),
    Fraction(2**10, 3**5),
]
TRIANGLE_PRIMES = [2, 3, 5, 7]
TRIANGLE_CASES = [
    (x, y, prime)
    for x in TRIANGLE_POINTS
    for y in TRIANGLE_POINTS
    for prime in TRIANGLE_PRIMES
]


def test_sample_covers_at_least_100_rationals() -> None:
    assert len(RATIONALS) >= 100


@pytest.mark.parametrize(
    ("x", "prime", "expected"),
    [
        (Fraction(12, 35), 2, 2),
        (Fraction(12, 35), 3, 1),
        (Fraction(12, 35), 5, -1),
        (Fraction(12, 35), 7, -1),
        (Fraction(1), 2, 0),
        (Fraction(-1), 5, 0),
        (Fraction(-8), 2, 3),
        (Fraction(23**5), 23, 5),
        (Fraction(1, 23**5), 23, -5),
        (Fraction(-(2**10), 3**5), 2, 10),
        (Fraction(-(2**10), 3**5), 3, -5),
        (Fraction(2**40, 3**15 * 23**5), 23, -5),
    ],
)
def test_padic_valuation_exact(x: Fraction, prime: int, expected: int) -> None:
    assert padic_valuation(x, prime) == expected


@pytest.mark.parametrize("prime", [2, 3, 7919])
def test_padic_valuation_zero_is_none(prime: int) -> None:
    assert padic_valuation(Fraction(0), prime) is None
    assert padic_valuation(0, prime) is None


@pytest.mark.parametrize("prime", [-2, 0, 1, 4, 9, 25, 1.5, True])
def test_padic_valuation_rejects_non_prime(prime: object) -> None:
    with pytest.raises(ValueError, match="prime"):
        padic_valuation(Fraction(6), prime)  # type: ignore[arg-type]


def test_padic_valuation_rejects_float() -> None:
    with pytest.raises(TypeError):
        padic_valuation(1.5, 2)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("x", "prime", "expected"),
    [
        (Fraction(12, 35), 2, Fraction(1, 4)),
        (Fraction(12, 35), 3, Fraction(1, 3)),
        (Fraction(12, 35), 5, Fraction(5)),
        (Fraction(12, 35), 7, Fraction(7)),
        (Fraction(0), 2, Fraction(0)),
        (Fraction(1), 11, Fraction(1)),
        (Fraction(-8), 2, Fraction(1, 8)),
        (Fraction(23**5), 23, Fraction(1, 23**5)),
        (Fraction(1, 23**5), 23, Fraction(23**5)),
        (Fraction(-1), 2, Fraction(1)),
    ],
)
def test_padic_norm_exact(x: Fraction, prime: int, expected: Fraction) -> None:
    assert padic_norm(x, prime) == expected
    assert isinstance(padic_norm(x, prime), Fraction)


@pytest.mark.parametrize("x", RATIONALS)
def test_product_formula_exact(x: Fraction) -> None:
    shadow = adelic_shadows(x)
    assert shadow["product_exact"] == "1/1"
    assert shadow["product_holds"] is True
    assert shadow["infinity_norm"] == f"{abs(x).numerator}/{abs(x).denominator}"
    product = abs(x)
    for place in shadow["padic"]:
        prime = place["prime"]
        norm = padic_norm(x, prime)
        assert place["norm"] == f"{norm.numerator}/{norm.denominator}"
        assert place["valuation"] == padic_valuation(x, prime)
        product *= norm
    assert product == 1
    for place in shadow["padic"]:
        if place["valuation"] != 0:
            assert place["nontrivial"] is True


def test_product_formula_includes_trivial_requested_primes() -> None:
    x = Fraction(12, 35)
    shadow = adelic_shadows(x, primes=[11, 2, 11], depth=4)
    primes = [place["prime"] for place in shadow["padic"]]
    assert primes == sorted(primes)
    assert 11 in primes
    eleven = next(place for place in shadow["padic"] if place["prime"] == 11)
    assert eleven["valuation"] == 0
    assert eleven["norm"] == "1/1"
    assert eleven["nontrivial"] is False
    assert shadow["product_exact"] == "1/1"
    assert shadow["product_holds"] is True
    assert len(eleven["digits"]) == 4


def test_zero_has_no_product_formula() -> None:
    shadow = adelic_shadows(Fraction(0), primes=[2, 3], depth=3)
    assert shadow["product_holds"] is False
    assert shadow["product_exact"] == "0/1"
    assert shadow["infinity_norm"] == "0/1"
    assert shadow["sign"] == 0
    for place in shadow["padic"]:
        assert place["valuation"] is None
        assert place["norm"] == "0/1"
        assert place["digits"] == [0, 0, 0]


def test_unit_has_empty_default_places() -> None:
    shadow = adelic_shadows(Fraction(-1))
    assert shadow["padic"] == []
    assert shadow["infinity_norm"] == "1/1"
    assert shadow["product_exact"] == "1/1"
    assert shadow["sign"] == -1
    assert shadow["x"] == "-1/1"


@pytest.mark.parametrize(("x", "y", "prime"), TRIANGLE_CASES)
def test_ultrametric_triangle_inequality(x: Fraction, y: Fraction, prime: int) -> None:
    left = padic_norm(x + y, prime)
    right = max(padic_norm(x, prime), padic_norm(y, prime))
    assert left <= right


def test_ultrametric_strict_when_leading_digits_cancel() -> None:
    # |1 + 1|_2 = 1/2 < max(|1|_2, |1|_2) = 1
    assert padic_norm(Fraction(1) + Fraction(1), 2) < max(
        padic_norm(Fraction(1), 2),
        padic_norm(Fraction(1), 2),
    )
    # Distinct valuations: equality with the larger norm.
    assert padic_norm(Fraction(1) + Fraction(2), 2) == max(
        padic_norm(Fraction(1), 2),
        padic_norm(Fraction(2), 2),
    )


def test_digits_reconstruct_rational_mod_p_power() -> None:
    x = Fraction(-12, 35)
    depth = 6
    shadow = adelic_shadows(x, primes=[2, 3, 5, 7], depth=depth)
    for place in shadow["padic"]:
        prime = place["prime"]
        valuation = place["valuation"]
        assert valuation is not None
        digits = place["digits"]
        assert len(digits) == depth
        assert all(0 <= digit < prime for digit in digits)
        residue = sum(digit * prime**i for i, digit in enumerate(digits))
        unit = x / Fraction(prime**valuation if valuation >= 0 else 1, 1 if valuation >= 0 else prime ** (-valuation))
        modulus = prime**depth
        expected = (unit.numerator % modulus) * pow(unit.denominator % modulus, -1, modulus) % modulus
        assert residue == expected
        assert len(place["balls"]) == depth
        if depth:
            last = place["balls"][-1]
            assert last["residue"] == str(residue)
            assert last["digit"] == digits[-1]
            center = Fraction(last["center"])
            radius = Fraction(last["radius"])
            assert padic_norm(x - center, prime) <= radius


def test_negative_depth_rejected() -> None:
    with pytest.raises(ValueError, match="depth"):
        adelic_shadows(Fraction(1), depth=-1)


def test_requested_composite_rejected() -> None:
    with pytest.raises(ValueError, match="prime"):
        adelic_shadows(Fraction(6), primes=[4])
