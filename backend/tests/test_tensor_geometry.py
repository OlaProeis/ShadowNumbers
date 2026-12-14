"""Tests for the planar arithmetic tensor geometry engine."""

from __future__ import annotations

import json
import math

import numpy as np
import pytest

from shadow_math.tensor_geometry import (
    Point2D,
    SharedIndexHyperedge,
    convex_hull_2d,
    evaluate_dyadic_approximation,
    evaluate_tensor_network,
    half_perimeter,
    polygon_perimeter,
    preset_collinear,
    preset_equilateral_triangle,
    preset_regular_polygon,
    preset_unit_square,
    wire_cost,
)


def test_equilateral_triangle_half_perimeter_and_wire_cost() -> None:
    tri = preset_equilateral_triangle(side=1.0, n_bits=1)
    assert len(tri.hyperedge_costs) == 1
    hc = tri.hyperedge_costs[0]
    assert hc.perimeter == pytest.approx(3.0, rel=1e-12, abs=1e-12)
    assert hc.half_perimeter == pytest.approx(1.5, rel=1e-12, abs=1e-12)
    assert hc.wire_cost == pytest.approx(1.5, rel=1e-12, abs=1e-12)
    assert tri.total_wire_cost == pytest.approx(1.5, rel=1e-12, abs=1e-12)

    for n in (2, 4, 8, 16):
        tri_n = preset_equilateral_triangle(side=1.0, n_bits=n)
        assert tri_n.total_wire_cost == pytest.approx(1.5 * n, rel=1e-12, abs=1e-12)


def test_unit_square_perimeter_and_half_perimeter() -> None:
    sq = preset_unit_square(side=1.0, n_bits=3)
    hc = sq.hyperedge_costs[0]
    assert len(hc.hull) == 4
    assert hc.perimeter == pytest.approx(4.0, rel=1e-12, abs=1e-12)
    assert hc.half_perimeter == pytest.approx(2.0, rel=1e-12, abs=1e-12)
    assert hc.wire_cost == pytest.approx(6.0, rel=1e-12, abs=1e-12)


def test_collinear_degeneracy() -> None:
    col = preset_collinear(length=5.0, num_points=6, n_bits=2)
    hc = col.hyperedge_costs[0]
    assert len(hc.hull) == 2
    assert hc.hull[0].coords() == pytest.approx((0.0, 0.0))
    assert hc.hull[1].coords() == pytest.approx((5.0, 0.0))
    assert hc.perimeter == pytest.approx(10.0, rel=1e-12, abs=1e-12)
    assert hc.half_perimeter == pytest.approx(5.0, rel=1e-12, abs=1e-12)
    assert hc.wire_cost == pytest.approx(10.0, rel=1e-12, abs=1e-12)


def test_regular_k_gon_geometry() -> None:
    for k in (3, 5, 6, 8):
        radius = 2.0
        poly = preset_regular_polygon(k, radius=radius, n_bits=2)
        hc = poly.hyperedge_costs[0]
        expected_perim = 2.0 * k * radius * math.sin(math.pi / k)
        assert len(hc.hull) == k
        assert hc.perimeter == pytest.approx(expected_perim, rel=1e-12, abs=1e-12)
        assert hc.half_perimeter == pytest.approx(0.5 * expected_perim, rel=1e-12, abs=1e-12)
        assert hc.wire_cost == pytest.approx(expected_perim, rel=1e-12, abs=1e-12)


def test_convex_hull_interior_duplicates_and_edge_cases() -> None:
    assert convex_hull_2d([]) == []
    assert polygon_perimeter([]) == 0.0
    assert half_perimeter([]) == 0.0

    assert convex_hull_2d([(1.0, 2.0), (1.0, 2.0)]) == [(1.0, 2.0)]
    assert half_perimeter([(1.0, 2.0)]) == 0.0

    # Square with interior points and duplicates
    pts = [
        (0.0, 0.0),
        (1.0, 0.0),
        (1.0, 1.0),
        (0.0, 1.0),
        (0.5, 0.5),
        (0.25, 0.75),
        (0.5, 0.0),
        (1.0, 1.0),
    ]
    hull = convex_hull_2d(pts)
    assert hull == [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    assert wire_cost(pts, bond_dim=16) == pytest.approx(2.0 * 4.0, rel=1e-12)


def test_multi_hyperedge_total_wire_cost_and_serialization() -> None:
    pts = [
        Point2D("A", 0.0, 0.0),
        Point2D("B", 1.0, 0.0),
        Point2D("C", 0.5, math.sqrt(3.0) / 2.0),
        Point2D("D", 1.0, 1.0),
    ]
    edges = [
        SharedIndexHyperedge("I_tri", ("A", "B", "C"), bond_dim=4),  # Delta=1.5, log2=2 -> 3.0
        SharedIndexHyperedge("I_seg", ("A", "B"), bond_dim=8),  # Delta=1.0, log2=3 -> 3.0
    ]
    net = evaluate_tensor_network(pts, edges, name="composite")
    assert net.total_wire_cost == pytest.approx(6.0, rel=1e-12, abs=1e-12)

    payload = net.to_dict()
    encoded = json.dumps(payload)
    decoded = json.loads(encoded)
    assert decoded["name"] == "composite"
    assert decoded["total_wire_cost"] == pytest.approx(6.0)
    assert len(decoded["hyperedge_costs"]) == 2


def test_dyadic_approximation_simultaneous_satisfied() -> None:
    # Target tensor scaled large enough that a 2^q = 16 perturbation is within eps = 0.0625 (4 bits)
    target = np.array([[1024, 0], [0, 1024]], dtype=np.int64)
    approx = np.array([[1024 + 16, 0], [0, 1024]], dtype=np.int64)

    metrics = evaluate_dyadic_approximation(
        target,
        approx,
        eps=0.0625,  # 2^-4 -> 4 Euclidean bits
        q=4,  # 2^4 = 16 -> 4 2-adic bits
        half_perimeter_delta=1.5,
    )

    expected_rel_l2 = 16.0 / math.hypot(1024.0, 1024.0)
    assert metrics.rel_l2_error == pytest.approx(expected_rel_l2, rel=1e-12)
    assert metrics.euclidean_satisfied is True
    assert metrics.modulus == 16
    assert metrics.mod_2q_residual == pytest.approx(0.0, abs=1e-12)
    assert metrics.mod_2q_max_residual == pytest.approx(0.0, abs=1e-12)
    assert metrics.two_adic_satisfied is True
    assert metrics.simultaneous_satisfied is True
    assert metrics.euclidean_precision_bits == pytest.approx(4.0, rel=1e-12)
    assert metrics.dyadic_precision_bits == pytest.approx(8.0, rel=1e-12)
    assert metrics.wire_capacity_lower_bound == pytest.approx(12.0, rel=1e-12)

    # Ensure JSON serializability
    as_dict = metrics.to_dict()
    assert json.loads(json.dumps(as_dict))["simultaneous_satisfied"] is True


def test_dyadic_approximation_euclidean_only_fails_2adic() -> None:
    target = np.array([1000, 0, 0], dtype=np.int64)
    approx = np.array([1001, 0, 0], dtype=np.int64)  # diff = -1, not divisible by 2^3 = 8

    metrics = evaluate_dyadic_approximation(target, approx, eps=0.01, q=3)
    assert metrics.rel_l2_error == pytest.approx(0.001, rel=1e-12)
    assert metrics.euclidean_satisfied is True
    assert metrics.mod_2q_residual == pytest.approx(1.0, rel=1e-12)
    assert metrics.two_adic_satisfied is False
    assert metrics.simultaneous_satisfied is False


def test_dyadic_approximation_2adic_only_fails_euclidean() -> None:
    target = np.array([16, 0], dtype=np.int64)
    approx = np.array([32, 0], dtype=np.int64)  # diff = -16, divisible by 2^4 = 16, but rel_l2 = 1.0

    metrics = evaluate_dyadic_approximation(target, approx, eps=0.1, q=4)
    assert metrics.rel_l2_error == pytest.approx(1.0, rel=1e-12)
    assert metrics.euclidean_satisfied is False
    assert metrics.mod_2q_residual == pytest.approx(0.0, abs=1e-12)
    assert metrics.two_adic_satisfied is True
    assert metrics.simultaneous_satisfied is False


def test_validation_errors() -> None:
    with pytest.raises(ValueError):
        SharedIndexHyperedge("bad", ("A",), bond_dim=0)
    with pytest.raises(ValueError):
        preset_regular_polygon(2)
    with pytest.raises(ValueError):
        preset_collinear(1.0, num_points=1)
    with pytest.raises(ValueError):
        evaluate_tensor_network(
            [Point2D("A", 0.0, 0.0)],
            [SharedIndexHyperedge("missing", ("A", "Z"), bond_dim=2)],
        )
    with pytest.raises(ValueError):
        evaluate_dyadic_approximation([1, 2], [1], eps=0.1, q=2)
    with pytest.raises(ValueError):
        evaluate_dyadic_approximation([1, 2], [1, 2], eps=0.0, q=2)
    with pytest.raises(ValueError):
        evaluate_dyadic_approximation([1, 2], [1, 2], eps=0.1, q=-1)
