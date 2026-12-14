# Track A shadow functional

Module: `research/track_a_shadow_functional.py`

## Overview

Baseline computable invariant for coprime positive integer triples. It is an adelic valuation balance, not abc quality and not `rad(abc)`. Factorization uses SymPy `factorint`. The module does not import `radical` or `abc_engine`, does not read `harness/datasets/`, and has no triple lookup table.

Import from the repository root (`research` is not under `backend/` setuptools discovery):

```bash
python -c "from research.track_a_shadow_functional import shadow_functional"
```

## Public API

- `shadow_functional(a, b, c) -> Fraction`  
  Requires positive integers (`ValueError` on `bool`, non-integers, and values `< 1`). Returns

  \[
  F(a,b,c) = \sum_p p\, v_p(c) + \frac{\Omega(a)+\Omega(b)}{\Omega(a)+\Omega(b)+1}
  \]

  where \(v_p\) is the \(p\)-adic valuation and \(\Omega\) counts prime factors with multiplicity. The second term lies in \([0, 1)\). \(F(a,b,c) = F(b,a,c)\). The value is a finite `fractions.Fraction`.

## Scaling

On \(a = 1\), \(b = p^k - 1\), \(c = p^k\), the weighted mass of \(c\) is \(p \cdot k\). Increasing \(k\) by one raises that term by \(p \ge 2\), which the bounded side term cannot cancel, so \(F\) increases strictly with \(k\) for fixed \(p\).
