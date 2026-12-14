# Planar Arithmetic Tensor Geometry Engine

`backend/shadow_math/tensor_geometry.py` implements planar 2D convex-hull wire-cost geometry and simultaneous Euclidean + 2-adic (`mod 2^q`) dyadic tensor approximation metrics.

## Key APIs

- **Convex Hull & Wire Cost**:
  - `convex_hull_2d(points, tol=1e-12)` / `convex_hull_points(points, tol=1e-12)`: Andrew's monotone chain 2D convex hull in CCW order, collapsing collinear interior points to extreme endpoints.
  - `polygon_perimeter(hull)`: closed hull perimeter (`0.0` for `<= 1` point, `2 * dist(p0, p1)` for degenerate 2-point segments).
  - `half_perimeter(points)`: `Delta(I) = 0.5 * perim(conv(I))`.
  - `wire_cost(points, bond_dim)`: `w(I) = Delta(I) * log2(d_I)`.
  - `evaluate_tensor_network(points, hyperedges, name="custom")`: evaluates per-hyperedge `HyperedgeCost` and total shared-index cost `w(Y) = sum_I w(I)` as a JSON-serializable `TensorNetworkGeometry`.

- **Preset Geometries**:
  - `preset_equilateral_triangle(side=1.0, n_bits=1, bond_dim=None)`: unit side reproduces `Delta = 3/2` and `w = 3n/2`.
  - `preset_unit_square(side=1.0, n_bits=1, bond_dim=None)`: unit side gives perimeter `4` and `Delta = 2`.
  - `preset_regular_polygon(k, radius=1.0, n_bits=1, bond_dim=None)`: regular `k`-gon (`k >= 3`).
  - `preset_collinear(length=1.0, num_points=3, n_bits=1, bond_dim=None)`: collinear degenerate segment with `Delta = length`.

- **Simultaneous Dyadic Approximation**:
  - `evaluate_dyadic_approximation(target, approx, eps=..., q=..., half_perimeter_delta=1.5)`: returns `DyadicApproximationMetrics` with `rel_l2_error`, centered `mod 2^q` residuals (`mod_2q_residual`, `mod_2q_max_residual`), `dyadic_precision_bits = q + max(0, -log2(eps))`, and `wire_capacity_lower_bound = half_perimeter_delta * dyadic_precision_bits`.

## Tests

- `backend/tests/test_tensor_geometry.py`
