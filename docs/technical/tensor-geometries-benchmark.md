# Track B planar tensor geometry benchmark

`harness/datasets/tensor_geometries.json` is the protected Track B set of planar point sets and small `(n, eps, q)` grids. It is data only: no candidate implementations and no spectral-axiom checks.

## Shape

Top-level metadata (`schema` `shadownumbers.tensor_geometries.v1`, `track` `B`) plus a `geometries` list. Coordinates and `reference.delta_I` are exact rational or algebraic strings (SymPy-compatible). `Delta(I)` is half the perimeter of the convex hull. A collinear segment of length `L` has degenerate perimeter `2L`, so `Delta(I) = L`.

The reference wire-cost scale is `w(I) = Delta(I) * log2(d_I)`. Grids use bond dimension `d_I = 2^n`, so that scale is `Delta(I) * n`.

| `family` | Placement | `Delta(I)` |
|----------|-----------|------------|
| `K_3` | Unit equilateral triangle `(0,0)`, `(1,0)`, `(1/2, sqrt(3)/2)` | `3/2` |
| `acute_asymmetric_triangle` | Scalene acute `(0,0)`, `(4,0)`, `(1,2)` | `(4 + sqrt(5) + sqrt(13))/2` |
| `obtuse_asymmetric_triangle` | Scalene obtuse `(0,0)`, `(4,0)`, `(1,1)` (obtuse at `C`) | `(4 + sqrt(2) + sqrt(10))/2` |
| `K_4` | Unit square | `2` |
| `regular_pentagon` | Unit circumradius; exact `cos`/`sin` of `2πk/5` | `(5/2)*sqrt((5 - sqrt(5))/2)` |
| `collinear_degenerate` | `(0,0)`, `(1/2,0)`, `(1,0)` | `1` |

Each geometry has five grid rows. `n` and `q` are positive integers; `eps` is a positive rational string. Thirty cases in total.

## Check

From the project root (needs SymPy):

```bash
python -c "import json; from sympy import sympify; d=json.load(open('harness/datasets/tensor_geometries.json',encoding='utf-8')); fam={g['family'] for g in d['geometries']}; assert {'K_3','acute_asymmetric_triangle','obtuse_asymmetric_triangle','K_4','regular_pentagon','collinear_degenerate'}<=fam
for g in d['geometries']:
 assert len(g['points'])>=2 and sympify(g['reference']['delta_I']).is_positive
 for pt in g['points']:
  assert sympify(pt['x']).is_real and sympify(pt['y']).is_real
 for c in g['test_grid']:
  assert isinstance(c['n'], int) and c['n']>=1 and isinstance(c['q'], int) and c['q']>=1 and sympify(c['eps'])>0"
```
