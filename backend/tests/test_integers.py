"""Tests for exact integer prime checks, factorization, and radical."""

from __future__ import annotations

import pytest

from shadow_math.integers import (
    distinct_prime_factors,
    is_prime,
    prime_factors,
    radical,
)

# Reyssat abc triple: 2 + 3^10 * 109 = 23^5
REYSSAT_A = 2
REYSSAT_B = 3**10 * 109
REYSSAT_C = 23**5


@pytest.mark.parametrize(
    "p",
    [2, 3, 5, 97, 7919],
)
def test_is_prime_true(p: int) -> None:
    assert is_prime(p) is True


@pytest.mark.parametrize(
    "p",
    [-7, 0, 1, 4, 9, 100, 7919 * 7919],
)
def test_is_prime_false(p: int) -> None:
    assert is_prime(p) is False


def test_prime_factors_prime_powers_and_composite() -> None:
    assert prime_factors(12) == {2: 2, 3: 1}
    assert prime_factors(8) == {2: 3}
    assert prime_factors(97) == {97: 1}
    assert prime_factors(1) == {}


def test_distinct_prime_factors() -> None:
    assert distinct_prime_factors(72) == frozenset({2, 3})
    assert distinct_prime_factors(1) == frozenset()


@pytest.mark.parametrize("n", [0, -1, -100])
def test_prime_factors_rejects_non_positive(n: int) -> None:
    with pytest.raises(ValueError, match="positive integer"):
        prime_factors(n)


@pytest.mark.parametrize("n", [0, -1])
def test_radical_rejects_non_positive(n: int) -> None:
    with pytest.raises(ValueError, match="positive integer"):
        radical(n)


def test_radical_unit_and_prime_power() -> None:
    assert radical(1) == 1
    assert radical(8) == 2
    assert radical(12) == 6


def test_radical_reyssat_scale_components() -> None:
    assert radical(REYSSAT_A) == 2
    assert radical(REYSSAT_B) == 3 * 109
    assert radical(REYSSAT_C) == 23
    assert REYSSAT_A + REYSSAT_B == REYSSAT_C
    assert radical(REYSSAT_A * REYSSAT_B * REYSSAT_C) == 2 * 3 * 109 * 23