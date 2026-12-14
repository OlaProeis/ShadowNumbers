# Exact Integer Primes, Factorization, and Radical

Module: `backend/shadow_math/integers.py`  
Tests: `backend/tests/test_integers.py`

## Overview

Shared exact `int` utilities for prime checks, prime-power factorization, and the radical (product of distinct prime factors). Uses deterministic trial division only—no floats and no probabilistic primality tests. Intended for abc-scale integers (including famous triples such as Reyssat).

## Public API

- `is_prime(p: int) -> bool`  
  Standard primes are integers `>= 2`; smaller or composite values return `False`.
- `prime_factors(n: int) -> dict[int, int]`  
  Maps each prime divisor to its positive exponent. `n == 1` yields `{}`. Raises `ValueError` when `n <= 0`.
- `distinct_prime_factors(n: int) -> frozenset[int]`  
  Frozenset of primes dividing `n`; inherits the same positive-input requirement via `prime_factors`.
- `radical(n: int) -> int`  
  Product of distinct prime factors; `rad(1) == 1`. Raises `ValueError` when `n <= 0`.

## Consumers

The integer abc engine and p-adic valuation layers import `radical`, `prime_factors`, and `distinct_prime_factors` from this module rather than duplicating factorization logic.