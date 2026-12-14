# Integer abc Engine

Module: `backend/shadow_math/abc_engine.py`  
Tests: `backend/tests/test_abc_engine.py`

## Overview

Exact integer abc quality and a catalog of notable triples. Factorization and radicals come from `shadow_math.integers` (`radical`, `prime_factors`, `distinct_prime_factors`). Polynomial abc stays in `shadow_math.mason_stothers`.

## Public API

- `analyze_abc(a, b, *, project_root=None) -> dict`  
  Requires positive coprime integers (`ValueError` otherwise, including `bool`). Returns `c = a + b`, `gcd`, exact `rad_abc`, display quality `log(c) / log(rad(abc))`, `prime_shadows` for `a`, `b`, and `c`, and `alpoge_comparison`.
- `resolve_alpoge_comparison(c, rad_abc, *, project_root=None) -> dict`  
  Integer bound `c**D <= M**D * rad(abc)**(D + 1)`.
- `get_notable_triples() -> list[dict]`  
  Reyssat (`2 + 3^10 * 109 = 23^5`), de Weger (`11^2 + 3^2 * 5^6 * 7^3 = 2^21 * 23`), Nitaj (`13 * 19^6 + 2^30 * 5 = 3^13 * 11^2 * 31`), and the power-of-two family.
- `power_of_two_triple(k) -> dict`  
  Coprime member `1 + (2^k - 1) = 2^k` for integer `k >= 1`.

## Alpöge constants

Constants for `AbcInequalityRationals.lean` resolve in order: `record_type == "constant"` rows in `corpus/notes/index.json` whose filename contains that Lean name (`comparison_source` `corpus-index`), then a matching `.lean` file under `corpus/raw/` (`corpus-raw`), then embedded `abcRadicalMultiplier = 1` and `abcQualityDenominator = 1` (`embedded-fallback`, `epistemic_status` `unverified-announcement`). Names containing `multiplier` and `denominator` select `M` and `D`; a single unnamed positive constant is `D` with `M = 1`. Pass `project_root` to read a fixture corpus instead of the repo root.
