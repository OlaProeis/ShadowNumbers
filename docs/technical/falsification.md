# Adversarial counterexample search

Module: `research/falsification.py`

## Overview

Deterministic probes for Track A and Track B candidates. The helpers generate coprime triples, degenerate and seeded tensors, and edge-case `(n, eps, q)` tuples, then record invariant violations. They do not read `harness/datasets/` and perform no filesystem or network I/O. Exceptions raised by a candidate are stored as counterexamples so the search itself stays exception-free.

Import from the repository root:

```bash
python -c "from research.falsification import search_track_a_counterexamples, search_track_b_counterexamples"
```

## Public API

- `search_track_a_counterexamples(functional) -> dict`  
  Calls `functional(a, b, c)` on generated coprime triples with `a + b = c`. Checks symmetry `F(a, b, c) = F(b, a, c)`, finite exact numeric output (integer or `Fraction`, not a binary float), a non-constant result on the probe set, and strict increase of `F(1, p^k - 1, p^k)` in `k` for `p` in `{2, 3, 5}`.

- `search_track_b_counterexamples(spectral_fn, construction_fn) -> dict`  
  Calls `spectral_fn` on zero, simple, degenerate, and seeded tensors. Checks `phi_S(0) = 0`, `phi_S(nonzero simple tensor) = 1`, outer-product submultiplicativity, and monotonicity under a coordinate restriction. Calls `construction_fn(geometry, n, eps, q)` on small planar geometries and edge `(n, eps, q)` rows, and records a hit when `euclidean_satisfied` or `two_adic_satisfied` is false.

Both functions return:

```python
{"counterexamples": [...], "probes": int}
```

Each counterexample is `{"track", "invariant", "witness", "detail"}`. An empty `counterexamples` list means every probe passed. The honest baselines in `research/track_a_shadow_functional.py` and `research/track_b_tensor_bound.py` produce an empty list.
