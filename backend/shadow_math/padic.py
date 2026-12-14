"""Exact p-adic valuations, norms, and adelic (Ostrowski) shadows.

All valuations, norms, and product-formula checks use ``int`` and
``fractions.Fraction``. Prime checks and factorization come from
``shadow_math.integers``.

>>> from fractions import Fraction
>>> padic_valuation(Fraction(12, 35), 2)
2
>>> padic_norm(Fraction(12, 35), 5)
Fraction(5, 1)
>>> adelic_shadows(Fraction(1))["product_exact"]
'1/1'
>>> adelic_shadows(Fraction(1))["product_holds"]
True
"""

from __future__ import annotations

from fractions import Fraction
from typing import Any

from shadow_math.integers import is_prime, prime_factors


def _require_rational(x: Fraction | int) -> Fraction:
    """Coerce an exact rational; reject bools and non-exact types."""
    if isinstance(x, bool) or isinstance(x, float):
        raise TypeError(f"x must be an int or Fraction, got {type(x).__name__}")
    if isinstance(x, Fraction):
        return x
    if isinstance(x, int):
        return Fraction(x)
    raise TypeError(f"x must be an int or Fraction, got {type(x).__name__}")


def _require_prime(p: int) -> int:
    if isinstance(p, bool) or not isinstance(p, int) or not is_prime(p):
        raise ValueError(f"p must be a prime integer, got {p!r}")
    return p


def _require_depth(depth: int) -> int:
    if isinstance(depth, bool) or not isinstance(depth, int) or depth < 0:
        raise ValueError(f"depth must be a non-negative integer, got {depth!r}")
    return depth


def _fraction_str(x: Fraction) -> str:
    """Canonical ``numerator/denominator`` text (``1`` is ``1/1``)."""
    return f"{x.numerator}/{x.denominator}"


def _pow_fraction(base: int, exp: int) -> Fraction:
    """Exact ``base**exp`` as a Fraction, including negative exponents."""
    if exp >= 0:
        return Fraction(base**exp, 1)
    return Fraction(1, base ** (-exp))


def padic_valuation(x: Fraction, p: int) -> int | None:
    """Exact ``v_p(x)`` for a rational ``x``.

    Returns ``None`` when ``x == 0`` (the valuation is infinite).
    ``p`` must be prime (``is_prime``).
    """
    prime = _require_prime(p)
    rational = _require_rational(x)
    if rational == 0:
        return None
    num_exp = prime_factors(abs(rational.numerator)).get(prime, 0)
    den_exp = prime_factors(rational.denominator).get(prime, 0)
    return num_exp - den_exp


def padic_norm(x: Fraction, p: int) -> Fraction:
    """Exact ``|x|_p = p^{-v_p(x)}``. Returns ``Fraction(0)`` when ``x == 0``."""
    valuation = padic_valuation(x, p)
    if valuation is None:
        return Fraction(0)
    return _pow_fraction(p, -valuation)


def _unit_residue(unit: Fraction, modulus: int) -> int:
    """Representative of a ``p``-adic unit in ``0 .. modulus-1``."""
    numerator = unit.numerator % modulus
    denominator = unit.denominator % modulus
    return (numerator * pow(denominator, -1, modulus)) % modulus


def _ultrametric_tree(x: Fraction, p: int, depth: int, valuation: int | None) -> dict[str, Any]:
    """Base-``p`` digits and nested balls of ``x`` up to ``depth`` places.

    Digits are least-significant first, starting at ``p^{valuation}``
    (the first nonzero place when ``x != 0``). Each ball is the residue
    class fixed by the first ``level + 1`` digits:
    ``|x - center|_p <= radius``.
    """
    if x == 0 or valuation is None:
        digits = [0] * depth
        balls: list[dict[str, Any]] = []
        for level in range(depth):
            modulus = p ** (level + 1)
            balls.append(
                {
                    "level": level,
                    "digit": 0,
                    "power": level,
                    "residue": "0",
                    "modulus": str(modulus),
                    "center": "0/1",
                    "radius": _fraction_str(_pow_fraction(p, -(level + 1))),
                }
            )
        return {"digits": digits, "balls": balls}

    unit = x / _pow_fraction(p, valuation)
    modulus = p**depth if depth else 1
    residue = _unit_residue(unit, modulus) if depth else 0
    digits: list[int] = []
    value = residue
    for _ in range(depth):
        digits.append(value % p)
        value //= p

    balls = []
    partial = 0
    place = 1
    for level, digit in enumerate(digits):
        partial += digit * place
        place *= p
        center = Fraction(partial) * _pow_fraction(p, valuation)
        radius_exp = -(valuation + level + 1)
        balls.append(
            {
                "level": level,
                "digit": digit,
                "power": valuation + level,
                "residue": str(partial),
                "modulus": str(place),
                "center": _fraction_str(center),
                "radius": _fraction_str(_pow_fraction(p, radius_exp)),
            }
        )
    return {"digits": digits, "balls": balls}


def _primes_for(x: Fraction, primes: list[int] | None) -> list[int]:
    """Nontrivial prime places of ``x``, plus any requested primes."""
    selected: set[int] = set()
    if x != 0:
        selected.update(prime_factors(abs(x.numerator)))
        selected.update(prime_factors(x.denominator))
    if primes is not None:
        if isinstance(primes, bool) or not isinstance(primes, list):
            raise TypeError(f"primes must be a list of primes or None, got {type(primes).__name__}")
        for prime in primes:
            selected.add(_require_prime(prime))
    return sorted(selected)


def adelic_shadows(
    x: Fraction,
    primes: list[int] | None = None,
    *,
    depth: int = 6,
) -> dict[str, Any]:
    """Archimedean and ``p``-adic shadows of a rational, plus ultrametric trees.

    ``|x|_inf`` is the usual absolute value. Every prime dividing the numerator
    or denominator is included, together with ``primes`` when given (default:
    only those nontrivial places). For nonzero ``x`` the Ostrowski product
    ``|x|_inf * prod_p |x|_p`` is exactly ``1`` (``product_exact == "1/1"``).
    For ``x == 0`` every finite norm is ``0`` and ``product_holds`` is false.

    Each prime place carries base-``p`` digits and nested ball coordinates of
    length ``depth`` (default 6) for tree rendering. Fraction fields are
    ``numerator/denominator`` strings so the payload is JSON-safe.
    """
    rational = _require_rational(x)
    place_depth = _require_depth(depth)
    places = _primes_for(rational, primes)
    infinity = abs(rational)
    product = infinity
    padic: list[dict[str, Any]] = []
    for prime in places:
        valuation = padic_valuation(rational, prime)
        norm = padic_norm(rational, prime)
        product *= norm
        tree = _ultrametric_tree(rational, prime, place_depth, valuation)
        padic.append(
            {
                "prime": prime,
                "valuation": valuation,
                "norm": _fraction_str(norm),
                "nontrivial": valuation not in (None, 0),
                "digits": tree["digits"],
                "balls": tree["balls"],
            }
        )
    if rational > 0:
        sign = 1
    elif rational < 0:
        sign = -1
    else:
        sign = 0
    return {
        "x": _fraction_str(rational),
        "sign": sign,
        "depth": place_depth,
        "infinity_norm": _fraction_str(infinity),
        "padic": padic,
        "product_exact": _fraction_str(product),
        "product_holds": rational != 0 and product == 1,
    }
