"""Targeted tests for dyadic construction and lower_bound LRU caches."""

from __future__ import annotations

from fractions import Fraction

from research.track_b_tensor_bound import construct_dyadic_approximation, lower_bound

UNIT_SQUARE = {
    "id": "unit_square",
    "points": [(0, 0), (1, 0), (1, 1), (0, 1)],
}


def test_construct_dyadic_approximation_cache_hit_returns_same_instance() -> None:
    first = construct_dyadic_approximation(UNIT_SQUARE, 2, Fraction(1, 8), 3)
    second = construct_dyadic_approximation(UNIT_SQUARE, 2, Fraction(1, 8), 3)
    assert first is second
    assert first.to_dict() == second.to_dict()
    assert first.rel_l2_error_sq == second.rel_l2_error_sq
    assert first.mod_2q_max_residual == second.mod_2q_max_residual
    assert first.simultaneous_satisfied == second.simultaneous_satisfied


def test_lower_bound_cache_hit_returns_same_float() -> None:
    first = lower_bound(UNIT_SQUARE, 2, Fraction(1, 8), 3)
    second = lower_bound(UNIT_SQUARE, 2, Fraction(1, 8), 3)
    assert first == second
    assert first == 4.0