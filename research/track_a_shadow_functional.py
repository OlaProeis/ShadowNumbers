"""Baseline Track A shadow functional.

Exact, symmetric, non-circular invariant on coprime positive integer triples.
The value is an adelic valuation balance: the prime-weighted total
``p``-adic mass of ``c``, plus a bounded symmetric contribution from the
exponent sums of ``a`` and ``b``. It does not use the radical, dataset
files, or triple lookup tables.

On the family ``a = 1``, ``b = p^k - 1``, ``c = p^k`` the weighted mass of
``c`` is ``p * k``. That term increases by ``p >= 2`` when ``k`` increases
by one, while the ``a, b`` term stays in ``[0, 1)``, so the functional
scales strictly with ``k``.
"""

from __future__ import annotations

from functools import lru_cache

from fractions import Fraction

from sympy import factorint


def _positive_int(name: str, value: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{name} must be a positive integer, got {value!r}")
    return value


@lru_cache(maxsize=None)
def _exponents(n: int) -> dict[int, int]:
    """Prime-exponent map via SymPy. ``1`` has no prime factors."""
    return {int(p): int(e) for p, e in factorint(n).items()}


@lru_cache(maxsize=None)
def _exponent_sum(n: int) -> int:
    """``Ω(n)``, the total number of prime factors counted with multiplicity."""
    return sum(_exponents(n).values())


@lru_cache(maxsize=None)
def _weighted_padic_mass(n: int) -> int:
    """``sum_p p * v_p(n)``."""
    return sum(prime * exponent for prime, exponent in _exponents(n).items())


def shadow_functional(a: int, b: int, c: int) -> Fraction:
    """Symmetric adelic valuation balance of a coprime triple.

    Returns an exact finite ``Fraction``. ``F(a, b, c) == F(b, a, c)``.
    """
    left = _positive_int("a", a)
    right = _positive_int("b", b)
    total = _positive_int("c", c)
    mass = _weighted_padic_mass(total)
    # Symmetric in a and b, and strictly inside [0, 1), so it cannot cancel
    # the jump of ``mass`` along a = 1, b = p^k - 1, c = p^k.
    side_exponents = _exponent_sum(left) + _exponent_sum(right)
    side = Fraction(side_exponents, side_exponents + 1)
    return Fraction(mass) + side
