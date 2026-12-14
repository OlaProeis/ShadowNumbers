"""Tests for exact Mason-Stothers polynomial abc analysis and Frobenius map."""

from __future__ import annotations

import json
from fractions import Fraction

import pytest
import sympy as sp

from shadow_math.mason_stothers import (
    analyze_mason_stothers,
    frobenius_map,
    frobenius_triple,
    parse_polynomial,
)


def _assert_wronskian_identities(res) -> None:
    """Verify W = a'b - ab' = a'c - ac' = c'b - cb'."""
    w = res.wronskian_poly
    assert w == res.a_prime_poly * res.b_poly - res.a_poly * res.b_prime_poly
    assert w == res.a_prime_poly * res.c_poly - res.a_poly * res.c_prime_poly
    assert w == res.c_prime_poly * res.b_poly - res.c_poly * res.b_prime_poly


def test_mason_stothers_sharp_equality_over_qq() -> None:
    # a = (t - 1)^2 * (t + 2) = t^3 - 3*t + 2, b = -t^3 => c = -3*t + 2
    # deg(a) = 3, deg(b) = 3, deg(c) = 1 => max_deg = 3
    # rad(abc) = t*(t - 1)*(t + 2)*(t - 2/3) => deg(rad(abc)) = 4
    # Sharp Mason-Stothers equality: 3 <= 4 - 1 = 3
    res = analyze_mason_stothers("(t - 1)^2 * (t + 2)", "-t^3")

    assert res.domain == "QQ"
    assert res.prime is None
    assert res.is_coprime is True
    assert res.applicable is True
    assert res.inapplicable_reason is None
    assert (res.deg_a, res.deg_b, res.deg_c) == (3, 3, 1)
    assert res.max_deg == 3
    assert res.deg_rad_abc == 4
    assert res.lhs == 3
    assert res.rhs == 3
    assert res.inequality_holds is True
    assert not res.wronskian_poly.is_zero
    _assert_wronskian_identities(res)
    assert all(step.passed is True for step in res.steps)

    # Ensure to_dict() is JSON-serializable.
    payload = res.to_dict()
    assert json.loads(json.dumps(payload))["inequality_holds"] is True


def test_mason_stothers_coefficient_lists_and_rationals_over_qq() -> None:
    # a = (1/2)t^2 + 1, b = t^3 - (1/2)t^2 => c = t^3 + 1
    res = analyze_mason_stothers(
        [Fraction(1, 2), 0, 1],
        [1, Fraction(-1, 2), 0, 0],
    )
    assert res.is_coprime is True
    assert res.applicable is True
    assert res.max_deg == 3
    assert res.inequality_holds is True
    _assert_wronskian_identities(res)


@pytest.mark.parametrize(
    ("a_in", "b_in", "prime"),
    [
        ("t^3 + 1", "2*t^2 + t + 3", 5),
        ("t^3", "t + 1", 3),  # a' == 0 in GF(3), but b' == 1 != 0 so W != 0
        ("t^3", "t + 1", 2),  # over GF(2)
        ("t^4 + t + 1", "t^2 + 2", 7),
    ],
)
def test_mason_stothers_over_fp(a_in: str, b_in: str, prime: int) -> None:
    res = analyze_mason_stothers(a_in, b_in, prime=prime)

    assert res.domain == f"GF({prime})"
    assert res.prime == prime
    assert res.is_coprime is True
    assert res.applicable is True
    assert res.all_derivatives_zero is False
    assert not res.wronskian_poly.is_zero
    assert res.inequality_holds is True
    assert res.lhs is not None and res.rhs is not None
    assert res.lhs <= res.rhs
    _assert_wronskian_identities(res)
    assert all(step.passed is True for step in res.steps)


def test_constant_polynomials_over_qq_handled_cleanly() -> None:
    res = analyze_mason_stothers(2, 3)

    assert res.is_coprime is True
    assert res.all_derivatives_zero is True
    assert res.wronskian_poly.is_zero
    assert res.applicable is False
    assert res.inapplicable_reason is not None
    assert "non-constant" in res.inapplicable_reason


def test_non_coprime_polynomials_handled_cleanly() -> None:
    res = analyze_mason_stothers("t^2 - 1", "t - 1")

    assert res.is_coprime is False
    assert res.applicable is False
    assert res.inapplicable_reason is not None
    assert "coprime" in res.inapplicable_reason.lower()


def test_zero_sum_handled_cleanly() -> None:
    res = analyze_mason_stothers("t^2 + 1", "-t^2 - 1")

    assert res.c_poly.is_zero
    assert res.applicable is False
    assert res.max_deg is None
    assert res.rad_abc is None
    assert res.deg_rad_abc is None
    assert res.inequality_holds is None


@pytest.mark.parametrize("prime", [2, 3, 5, 7])
def test_frobenius_map_identities(prime: int) -> None:
    frob = frobenius_map("2*t^2 + 3*t + 1", prime)

    assert frob.prime == prime
    assert frob.matches_t_pow_p is True
    assert frob.derivative_is_zero is True
    assert frob.f_pow_p_poly == frob.f_of_t_pow_p_poly
    assert frob.to_dict()["matches_t_pow_p"] is True


@pytest.mark.parametrize("prime", [2, 3, 5])
def test_frobenius_triple_obstruction_in_char_p(prime: int) -> None:
    # (t)^p + 1^p = (t + 1)^p in F_p[t]:
    # max_deg = p, rad(abc) = t*(t + 1) has deg 2, so p <= 2 - 1 = 1 is FALSE!
    res = frobenius_triple("t", "1", prime=prime)

    assert res.is_coprime is True
    assert res.all_derivatives_zero is True
    assert res.wronskian_poly.is_zero
    assert res.applicable is False
    assert res.inapplicable_reason is not None
    assert "Frobenius" in res.inapplicable_reason
    assert res.max_deg == prime
    assert res.deg_rad_abc == 2
    assert res.inequality_holds is False


def test_validation_errors() -> None:
    with pytest.raises(ValueError, match="prime"):
        analyze_mason_stothers("t", "1", prime=4)
    with pytest.raises(ValueError, match="prime"):
        frobenius_map("t + 1", prime=1)
    with pytest.raises(ValueError, match="unexpected symbols"):
        parse_polynomial("x^2 + 1", var="t")
    with pytest.raises(ValueError, match="empty"):
        parse_polynomial("   ")
