# Exact p-adic Valuations and Adelic Shadows

Module: `backend/shadow_math/padic.py`  
Tests: `backend/tests/test_padic.py`

## Overview

Exact rational p-adic valuations, norms, Ostrowski product-formula checks, and base-p ultrametric digit/ball coordinates. Arithmetic uses `int` and `fractions.Fraction` only. Prime checks and factorization come from `shadow_math.integers` (`is_prime`, `prime_factors`).

## Public API

- `padic_valuation(x, p) -> int | None`  
  Exact `v_p(x)` for an `int` or `Fraction`. Returns `None` when `x == 0`. Raises `ValueError` when `p` is not prime.
- `padic_norm(x, p) -> Fraction`  
  `|x|_p = p^{-v_p(x)}`. Returns `Fraction(0)` when `x == 0`.
- `adelic_shadows(x, primes=None, *, depth=6) -> dict`  
  JSON-safe payload: canonical `x` as `numerator/denominator` (so `1` is `"1/1"`), sign, archimedean `infinity_norm` (`|x|`), and a `padic` list. Each place has `prime`, `valuation`, `norm`, `nontrivial`, base-p `digits` (least-significant first, length `depth`, starting at `p^{v_p(x)}`), and nested `balls` (`center`, `radius`, residue) for tree rendering.

## Places and the product formula

Default places are the primes dividing the numerator or denominator. `primes` adds further primes (norm `1` when they do not divide `x`); duplicates are ignored and the list is sorted. Nontrivial places are always included, so for nonzero `x` the product `|x|_inf * prod_p |x|_p` is exactly 1: `product_exact` is `"1/1"` and `product_holds` is true. For `x == 0`, norms are zero and `product_holds` is false (`product_exact` is `"0/1"`).
