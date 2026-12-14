# Mason–Stothers Polynomial `abc` & Frobenius Map

Module: `backend/shadow_math/mason_stothers.py`  
Tests: `backend/tests/test_mason_stothers.py`

## Overview

Provides exact symbolic polynomial `abc` analysis over `QQ[t]` and `GF(p)[t]` using `sympy.Poly`, together with a Frobenius endomorphism helper in characteristic `p`.

## Public API

- `parse_polynomial(poly_input, *, var="t", prime=None) -> Poly`  
  Parses string expressions (supporting `^`, `**`, and implicit multiplication), SymPy `Poly`/`Expr`, scalars (`int`, `Fraction`), or descending coefficient sequences `[c_d, ..., c_0]` into `QQ[var]` or `GF(p)[var]`.
- `analyze_mason_stothers(a, b, *, prime=None, var="t") -> MasonStothersResult`  
  Computes `c = a + b`, coprimality `gcd(a, b) == 1`, exact degrees, monic square-free radical `rad(abc)` via `Poly.sqf_part().monic()`, formal derivatives `a'`, `b'`, `c'`, Wronskian `W = a'b - ab'`, and a step-by-step `ProofStep` trace verifying `max(deg a, deg b, deg c) <= deg(rad(abc)) - 1`.
  - Cleanly marks `applicable=False` with `inapplicable_reason` when any polynomial is zero, `gcd(a, b) != 1`, all polynomials are constant in `QQ[t]`, or all formal derivatives vanish in `GF(p)[t]` (the characteristic-`p` Frobenius obstruction).
  - Both `MasonStothersResult` and `ProofStep` expose `.to_dict()` for JSON serialization.
- `frobenius_map(f, prime, *, var="t") -> FrobeniusResult`  
  Computes `f(t)^p` and `f(t^p)` in `GF(p)[t]`, verifying `f(t)^p == f(t^p)` and `(f(t)^p)' == 0`.
- `frobenius_triple(a, b, prime, *, var="t") -> MasonStothersResult`  
  Applies Frobenius to `a, b` and analyzes `a^p + b^p = (a + b)^p` in `GF(p)[t]` to demonstrate Wronskian collapse and the characteristic-`p` obstruction.
