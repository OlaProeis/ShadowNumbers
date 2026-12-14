"""Exact integer primes, factorization, and radical helpers."""

from __future__ import annotations

import math


def is_prime(p: int) -> bool:
    """Return True if ``p`` is a prime integer (standard primes are >= 2)."""
    if p < 2:
        return False
    if p == 2:
        return True
    if p % 2 == 0:
        return False
    d = 3
    while d * d <= p:
        if p % d == 0:
            return False
        d += 2
    return True


def _factor_positive(n: int) -> dict[int, int]:
    """Prime exponent map for ``n >= 1``."""
    if n == 1:
        return {}
    factors: dict[int, int] = {}
    while n % 2 == 0:
        factors[2] = factors.get(2, 0) + 1
        n //= 2
    d = 3
    while d * d <= n:
        if n % d == 0:
            while n % d == 0:
                factors[d] = factors.get(d, 0) + 1
                n //= d
        d += 2
    if n > 1:
        factors[n] = factors.get(n, 0) + 1
    return factors


def prime_factors(n: int) -> dict[int, int]:
    """Distinct primes to positive exponents; ``n`` must be positive."""
    if n <= 0:
        raise ValueError(f"n must be a positive integer, got {n}")
    return _factor_positive(n)


def distinct_prime_factors(n: int) -> frozenset[int]:
    """Frozenset of primes dividing ``n``; ``n`` must be positive."""
    return frozenset(prime_factors(n))


def radical(n: int) -> int:
    """Product of distinct prime factors of positive ``n`` (``rad(1) == 1``)."""
    if n <= 0:
        raise ValueError(f"n must be a positive integer, got {n}")
    return math.prod(prime_factors(n), start=1)