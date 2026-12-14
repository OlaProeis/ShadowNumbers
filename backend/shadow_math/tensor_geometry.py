"""Planar arithmetic tensor geometry engine.

Computes 2D convex hulls (Andrew's monotone chain), half-perimeter wire costs
``Delta(I) = 0.5 * perim(conv(I))``, shared-index wire costs
``w(I) = Delta(I) * log2(d_I)``, total shared-index cost ``w(Y)``, preset
planar geometries, and simultaneous Euclidean + 2-adic (``mod 2^q``) dyadic
tensor approximation metrics.

>>> tri = preset_equilateral_triangle(n_bits=1)
>>> round(tri.hyperedge_costs[0].half_perimeter, 10)
1.5
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Sequence

import numpy as np


@dataclass(frozen=True)
class Point2D:
    """A labeled 2D point in the plane."""

    label: str
    x: float
    y: float

    def coords(self) -> tuple[float, float]:
        return (float(self.x), float(self.y))

    def to_dict(self) -> dict[str, Any]:
        return {
            "label": self.label,
            "x": float(self.x),
            "y": float(self.y),
        }


PointLike = tuple[float, float] | Point2D


@dataclass(frozen=True)
class SharedIndexHyperedge:
    """A shared tensor index connecting a subset of labeled 2D nodes."""

    name: str
    nodes: tuple[str, ...]
    bond_dim: int

    def __post_init__(self) -> None:
        if isinstance(self.bond_dim, bool) or not isinstance(self.bond_dim, int) or self.bond_dim < 1:
            raise ValueError(f"bond_dim must be an integer >= 1, got {self.bond_dim!r}")

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "nodes": list(self.nodes),
            "bond_dim": self.bond_dim,
        }


@dataclass(frozen=True)
class HyperedgeCost:
    """Geometric and wire-cost breakdown for a single shared-index hyperedge."""

    name: str
    nodes: tuple[str, ...]
    bond_dim: int
    hull: tuple[Point2D, ...]
    perimeter: float
    half_perimeter: float
    log2_dim: float
    wire_cost: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "nodes": list(self.nodes),
            "bond_dim": self.bond_dim,
            "hull": [pt.to_dict() for pt in self.hull],
            "perimeter": self.perimeter,
            "half_perimeter": self.half_perimeter,
            "log2_dim": self.log2_dim,
            "wire_cost": self.wire_cost,
        }


@dataclass(frozen=True)
class TensorNetworkGeometry:
    """Complete planar geometry and total shared-index wire cost ``w(Y)``."""

    name: str
    points: tuple[Point2D, ...]
    hyperedges: tuple[SharedIndexHyperedge, ...]
    hyperedge_costs: tuple[HyperedgeCost, ...]
    total_wire_cost: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "points": [pt.to_dict() for pt in self.points],
            "hyperedges": [he.to_dict() for he in self.hyperedges],
            "hyperedge_costs": [hc.to_dict() for hc in self.hyperedge_costs],
            "total_wire_cost": self.total_wire_cost,
        }


@dataclass(frozen=True)
class DyadicApproximationMetrics:
    """Simultaneous Euclidean + 2-adic (``mod 2^q``) tensor approximation metrics."""

    rel_l2_error: float
    eps: float
    euclidean_satisfied: bool
    q: int
    modulus: int
    mod_2q_residual: float
    mod_2q_max_residual: float
    two_adic_satisfied: bool
    simultaneous_satisfied: bool
    euclidean_precision_bits: float
    dyadic_precision_bits: float
    half_perimeter_delta: float
    wire_capacity_lower_bound: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "rel_l2_error": self.rel_l2_error,
            "eps": self.eps,
            "euclidean_satisfied": self.euclidean_satisfied,
            "q": self.q,
            "modulus": self.modulus,
            "mod_2q_residual": self.mod_2q_residual,
            "mod_2q_max_residual": self.mod_2q_max_residual,
            "two_adic_satisfied": self.two_adic_satisfied,
            "simultaneous_satisfied": self.simultaneous_satisfied,
            "euclidean_precision_bits": self.euclidean_precision_bits,
            "dyadic_precision_bits": self.dyadic_precision_bits,
            "half_perimeter_delta": self.half_perimeter_delta,
            "wire_capacity_lower_bound": self.wire_capacity_lower_bound,
        }


def _to_xy(pt: PointLike) -> tuple[float, float]:
    if isinstance(pt, Point2D):
        return (float(pt.x), float(pt.y))
    return (float(pt[0]), float(pt[1]))


def _cross(o: tuple[float, float], a: tuple[float, float], b: tuple[float, float]) -> float:
    """2D cross product ``(a - o) x (b - o)``."""
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def convex_hull_2d(
    points: Sequence[PointLike],
    *,
    tol: float = 1e-12,
) -> list[tuple[float, float]]:
    """Compute the 2D convex hull via Andrew's monotone chain algorithm.

    Returns vertices in counter-clockwise order with collinear interior points
    removed. For collinear point sets, returns the two extreme endpoints; for
    empty or single-point sets, returns the deduplicated points.
    """
    unique_pts = sorted({_to_xy(p) for p in points})
    if len(unique_pts) <= 1:
        return list(unique_pts)

    lower: list[tuple[float, float]] = []
    for p in unique_pts:
        while len(lower) >= 2 and _cross(lower[-2], lower[-1], p) <= tol:
            lower.pop()
        lower.append(p)

    upper: list[tuple[float, float]] = []
    for p in reversed(unique_pts):
        while len(upper) >= 2 and _cross(upper[-2], upper[-1], p) <= tol:
            upper.pop()
        upper.append(p)

    return lower[:-1] + upper[:-1]


def convex_hull_points(
    points: Sequence[Point2D],
    *,
    tol: float = 1e-12,
) -> list[Point2D]:
    """Compute the 2D convex hull preserving ``Point2D`` labels."""
    by_coords: dict[tuple[float, float], Point2D] = {}
    for pt in points:
        xy = pt.coords()
        if xy not in by_coords:
            by_coords[xy] = pt

    hull_xy = convex_hull_2d(list(by_coords.keys()), tol=tol)
    return [by_coords[xy] for xy in hull_xy]


def polygon_perimeter(hull: Sequence[PointLike]) -> float:
    """Compute the closed perimeter of a convex hull vertex sequence.

    For 0 or 1 vertices, returns ``0.0``. For 2 vertices ``(p0, p1)``,
    returns ``2 * dist(p0, p1)`` (the degenerate 2-gon perimeter).
    """
    coords = [_to_xy(p) for p in hull]
    m = len(coords)
    if m <= 1:
        return 0.0
    total = 0.0
    for i in range(m):
        x1, y1 = coords[i]
        x2, y2 = coords[(i + 1) % m]
        total += math.hypot(x2 - x1, y2 - y1)
    return total


def half_perimeter(points: Sequence[PointLike], *, tol: float = 1e-12) -> float:
    """Compute the half-perimeter ``Delta(I) = 0.5 * perim(conv(I))``."""
    hull = convex_hull_2d(points, tol=tol)
    return 0.5 * polygon_perimeter(hull)


def wire_cost(
    points: Sequence[PointLike],
    bond_dim: int,
    *,
    tol: float = 1e-12,
) -> float:
    """Compute the wire cost ``w(I) = Delta(I) * log2(d_I)``."""
    if isinstance(bond_dim, bool) or not isinstance(bond_dim, int) or bond_dim < 1:
        raise ValueError(f"bond_dim must be an integer >= 1, got {bond_dim!r}")
    return half_perimeter(points, tol=tol) * math.log2(bond_dim)


def evaluate_tensor_network(
    points: Sequence[Point2D],
    hyperedges: Sequence[SharedIndexHyperedge],
    *,
    name: str = "custom",
    tol: float = 1e-12,
) -> TensorNetworkGeometry:
    """Evaluate half-perimeter wire costs for all hyperedges and total ``w(Y)``."""
    point_map: dict[str, Point2D] = {}
    for pt in points:
        if pt.label in point_map:
            raise ValueError(f"Duplicate point label: {pt.label!r}")
        point_map[pt.label] = pt

    costs: list[HyperedgeCost] = []
    total = 0.0

    for he in hyperedges:
        missing = [label for label in he.nodes if label not in point_map]
        if missing:
            raise ValueError(f"Hyperedge {he.name!r} references unknown nodes: {missing}")

        he_points = [point_map[label] for label in he.nodes]
        hull = tuple(convex_hull_points(he_points, tol=tol))
        perim = polygon_perimeter(hull)
        delta = 0.5 * perim
        log2_d = math.log2(he.bond_dim)
        cost = delta * log2_d
        total += cost

        costs.append(
            HyperedgeCost(
                name=he.name,
                nodes=he.nodes,
                bond_dim=he.bond_dim,
                hull=hull,
                perimeter=perim,
                half_perimeter=delta,
                log2_dim=log2_d,
                wire_cost=cost,
            )
        )

    return TensorNetworkGeometry(
        name=name,
        points=tuple(points),
        hyperedges=tuple(hyperedges),
        hyperedge_costs=tuple(costs),
        total_wire_cost=total,
    )


def _bond_dim_from_bits(n_bits: int, bond_dim: int | None) -> int:
    if bond_dim is not None:
        if isinstance(bond_dim, bool) or not isinstance(bond_dim, int) or bond_dim < 1:
            raise ValueError(f"bond_dim must be an integer >= 1, got {bond_dim!r}")
        return bond_dim
    if isinstance(n_bits, bool) or not isinstance(n_bits, int) or n_bits < 0:
        raise ValueError(f"n_bits must be an integer >= 0, got {n_bits!r}")
    return 1 << n_bits


def preset_equilateral_triangle(
    side: float = 1.0,
    *,
    n_bits: int = 1,
    bond_dim: int | None = None,
) -> TensorNetworkGeometry:
    """Build an equilateral triangle preset (unit side gives ``Delta = 3/2`` and ``w = 3n/2``)."""
    if side <= 0:
        raise ValueError(f"side must be > 0, got {side!r}")
    d = _bond_dim_from_bits(n_bits, bond_dim)
    pts = (
        Point2D("A", 0.0, 0.0),
        Point2D("B", float(side), 0.0),
        Point2D("C", 0.5 * float(side), 0.5 * math.sqrt(3.0) * float(side)),
    )
    edges = (SharedIndexHyperedge("I_tri", ("A", "B", "C"), d),)
    return evaluate_tensor_network(pts, edges, name="equilateral_triangle")


def preset_unit_square(
    side: float = 1.0,
    *,
    n_bits: int = 1,
    bond_dim: int | None = None,
) -> TensorNetworkGeometry:
    """Build a square preset (unit side gives perimeter ``4`` and ``Delta = 2``)."""
    if side <= 0:
        raise ValueError(f"side must be > 0, got {side!r}")
    d = _bond_dim_from_bits(n_bits, bond_dim)
    s = float(side)
    pts = (
        Point2D("A", 0.0, 0.0),
        Point2D("B", s, 0.0),
        Point2D("C", s, s),
        Point2D("D", 0.0, s),
    )
    edges = (SharedIndexHyperedge("I_square", ("A", "B", "C", "D"), d),)
    return evaluate_tensor_network(pts, edges, name="unit_square")


def preset_regular_polygon(
    k: int,
    *,
    radius: float = 1.0,
    n_bits: int = 1,
    bond_dim: int | None = None,
) -> TensorNetworkGeometry:
    """Build a regular ``k``-gon preset inscribed in a circle of given ``radius``."""
    if isinstance(k, bool) or not isinstance(k, int) or k < 3:
        raise ValueError(f"k must be an integer >= 3, got {k!r}")
    if radius <= 0:
        raise ValueError(f"radius must be > 0, got {radius!r}")
    d = _bond_dim_from_bits(n_bits, bond_dim)
    pts = tuple(
        Point2D(
            f"V{i}",
            float(radius) * math.cos(2.0 * math.pi * i / k),
            float(radius) * math.sin(2.0 * math.pi * i / k),
        )
        for i in range(k)
    )
    edges = (SharedIndexHyperedge(f"I_{k}gon", tuple(p.label for p in pts), d),)
    return evaluate_tensor_network(pts, edges, name=f"regular_{k}_gon")


def preset_collinear(
    length: float = 1.0,
    *,
    num_points: int = 3,
    n_bits: int = 1,
    bond_dim: int | None = None,
) -> TensorNetworkGeometry:
    """Build a collinear degenerate preset on ``[0, length] x {0}``."""
    if length < 0:
        raise ValueError(f"length must be >= 0, got {length!r}")
    if isinstance(num_points, bool) or not isinstance(num_points, int) or num_points < 2:
        raise ValueError(f"num_points must be an integer >= 2, got {num_points!r}")
    d = _bond_dim_from_bits(n_bits, bond_dim)
    pts = tuple(
        Point2D(f"P{i}", float(length) * i / (num_points - 1), 0.0)
        for i in range(num_points)
    )
    edges = (SharedIndexHyperedge("I_collinear", tuple(p.label for p in pts), d),)
    return evaluate_tensor_network(pts, edges, name="collinear")


def evaluate_dyadic_approximation(
    target: np.ndarray | Sequence[Any],
    approx: np.ndarray | Sequence[Any],
    *,
    eps: float,
    q: int,
    half_perimeter_delta: float = 1.5,
    two_adic_atol: float = 1e-12,
) -> DyadicApproximationMetrics:
    """Evaluate simultaneous Euclidean (``eps``) and 2-adic (``mod 2^q``) tensor error.

    Parameters
    ----------
    target:
        Target tensor (array-like).
    approx:
        Approximating tensor of the same shape as ``target``.
    eps:
        Relative Euclidean (L2 / Frobenius) error tolerance ``> 0``.
    q:
        Non-negative integer 2-adic exponent; requires ``target - approx`` to be
        divisible by ``2^q`` (i.e. zero residual modulo ``2^q``).
    half_perimeter_delta:
        Geometric half-perimeter ``Delta(I)`` used to compute the wire-capacity
        lower bound ``Delta(I) * dyadic_precision_bits``.
    two_adic_atol:
        Absolute tolerance when checking whether the centered ``mod 2^q``
        residual vanishes.
    """
    if eps <= 0 or not math.isfinite(eps):
        raise ValueError(f"eps must be a finite positive float, got {eps!r}")
    if isinstance(q, bool) or not isinstance(q, int) or q < 0:
        raise ValueError(f"q must be a non-negative integer, got {q!r}")
    if half_perimeter_delta < 0 or not math.isfinite(half_perimeter_delta):
        raise ValueError(
            f"half_perimeter_delta must be a finite non-negative float, got {half_perimeter_delta!r}"
        )

    t_arr = np.asarray(target, dtype=np.float64)
    a_arr = np.asarray(approx, dtype=np.float64)
    if t_arr.shape != a_arr.shape:
        raise ValueError(f"Shape mismatch: target has {t_arr.shape}, approx has {a_arr.shape}")

    diff = t_arr - a_arr
    diff_norm = float(np.linalg.norm(diff))
    target_norm = float(np.linalg.norm(t_arr))
    if target_norm == 0.0:
        rel_l2 = 0.0 if diff_norm == 0.0 else float("inf")
    else:
        rel_l2 = diff_norm / target_norm

    modulus = 1 << q
    # Centered residual modulo 2^q: distance from each entry of diff to nearest multiple of 2^q
    centered_res = diff - np.round(diff / modulus) * modulus
    mod_2q_res = float(np.linalg.norm(centered_res))
    mod_2q_max = float(np.max(np.abs(centered_res))) if centered_res.size > 0 else 0.0

    euclidean_ok = rel_l2 <= eps
    two_adic_ok = mod_2q_max <= two_adic_atol

    euc_bits = max(0.0, -math.log2(eps))
    dyadic_bits = float(q) + euc_bits
    lower_bound = float(half_perimeter_delta) * dyadic_bits

    return DyadicApproximationMetrics(
        rel_l2_error=rel_l2,
        eps=float(eps),
        euclidean_satisfied=euclidean_ok,
        q=q,
        modulus=modulus,
        mod_2q_residual=mod_2q_res,
        mod_2q_max_residual=mod_2q_max,
        two_adic_satisfied=two_adic_ok,
        simultaneous_satisfied=euclidean_ok and two_adic_ok,
        euclidean_precision_bits=euc_bits,
        dyadic_precision_bits=dyadic_bits,
        half_perimeter_delta=float(half_perimeter_delta),
        wire_capacity_lower_bound=lower_bound,
    )


__all__ = [
    "DyadicApproximationMetrics",
    "HyperedgeCost",
    "Point2D",
    "PointLike",
    "SharedIndexHyperedge",
    "TensorNetworkGeometry",
    "convex_hull_2d",
    "convex_hull_points",
    "evaluate_dyadic_approximation",
    "evaluate_tensor_network",
    "half_perimeter",
    "polygon_perimeter",
    "preset_collinear",
    "preset_equilateral_triangle",
    "preset_regular_polygon",
    "preset_unit_square",
    "wire_cost",
]
