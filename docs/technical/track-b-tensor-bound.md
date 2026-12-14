# Track B tensor bound and dyadic construction

Module: `research/track_b_tensor_bound.py`

## Overview

Baseline mutable Track B candidate providing an axiom-compliant planar spectral functional and an exact finite-\(n\) dyadic wire-network construction with simultaneous Euclidean (\(\varepsilon\)) and 2-adic (\(\bmod\, 2^q\)) error verification.

Import from the repository root (`research` is not under `backend/` setuptools discovery):

```bash
python -c "from research.track_b_tensor_bound import spectral_functional, construct_dyadic_approximation, lower_bound"
```

## Public API

- `spectral_functional(tensor) -> int` (aliased as `phi_S`)  
  Computes \(\max_j \operatorname{rank}(\operatorname{unfold}_j(T))\) across all tensor modes. Uses exact `sympy.Matrix.rank()` when all entries are exact integers or `Fraction`s, and `numpy.linalg.matrix_rank` for floating-point arrays. Satisfies the `openai/math` Theorem 1.1 axioms:
  - `phi_S(0) == 0`
  - `phi_S(nonzero simple tensor) == 1`
  - Submultiplicativity under Kronecker and outer tensor products
  - Monotonicity under multilinear restrictions (mode-wise linear maps)

- `construct_dyadic_approximation(geometry, n, eps, q) -> DyadicWireNetwork`  
  Accepts a dataset dict (such as an entry from `harness/datasets/tensor_geometries.json`), a `TensorNetworkGeometry`-like object with `.points`, or a sequence of 2D points. Computes the convex-hull half-perimeter \(\Delta(I)\) via Andrew's monotone chain, builds a shared-index hyperedge of bond dimension \(d_I = 2^n\) and wire cost \(\Delta(I) \cdot n\), and constructs an exact `Fraction` dyadic copy tensor pair whose Euclidean (`rel_l2_error_sq <= eps^2`) and 2-adic (`mod_2q_max_residual == 0`) bounds are verified in exact rational arithmetic.

- `lower_bound(geometry, n, eps, q) -> float`  
  Returns the finite-\(n\) half-perimeter wire-cost lower bound \(\Delta(I) \cdot n\).
