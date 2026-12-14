"""Targeted regression tests for fast exact rank paths in ``spectral_functional``."""

from __future__ import annotations

import time
from fractions import Fraction

import numpy as np
import pytest
from sympy import Matrix

from research.falsification import _probe_tensors
from research.track_b_tensor_bound import (
    _build_dyadic_copy_tensor,
    spectral_functional,
)


def _reference_spectral_functional(tensor) -> int:
    """SymPy-only reference matching the pre-optimization exact path."""
    arr = np.asarray(tensor, dtype=object)
    if arr.size == 0:
        return 0
    flat = arr.ravel().tolist()
    if arr.ndim == 0:
        return 0 if flat[0] == 0 else 1
    if all(v == 0 for v in flat):
        return 0
    max_rank = 0
    for axis in range(arr.ndim):
        unfolded = np.moveaxis(arr, axis, 0).reshape(arr.shape[axis], -1)
        rows = [[Fraction(v) for v in row] for row in unfolded.tolist()]
        r = int(Matrix(rows).rank())
        max_rank = max(max_rank, r)
    return max_rank


@pytest.mark.parametrize("name,tensor", _probe_tensors())
def test_spectral_matches_reference_on_probe_tensors(name: str, tensor) -> None:
    assert spectral_functional(tensor) == _reference_spectral_functional(tensor)


def test_zero_simple_and_copy_tensors() -> None:
    zero = np.zeros((2, 2), dtype=object)
    assert spectral_functional(zero) == 0
    simple = np.array([[1, 2], [2, 4]], dtype=object)
    assert spectral_functional(simple) == 1
    copy = _build_dyadic_copy_tensor(3, Fraction(1))
    assert spectral_functional(copy) == 2


def test_submultiplicativity_witness_tensors() -> None:
    u = np.array([Fraction(1), Fraction(2)], dtype=object)
    v = np.array([Fraction(3), Fraction(-1), Fraction(2)], dtype=object)
    simple_2d = np.multiply.outer(u, v)
    eye2 = np.array(
        [[Fraction(1), Fraction(0)], [Fraction(0), Fraction(1)]],
        dtype=object,
    )
    copy3 = np.full((2, 2, 2), Fraction(0), dtype=object)
    copy3[(0, 0, 0)] = Fraction(1)
    copy3[(1, 1, 1)] = Fraction(1)

    phi_l = spectral_functional(simple_2d)
    phi_r = spectral_functional(copy3)
    phi_outer = spectral_functional(np.multiply.outer(simple_2d, copy3))
    assert phi_outer <= phi_l * phi_r
    assert phi_l == 1 and phi_r == 2

    kron = np.kron(simple_2d.reshape(2, 3, 1), copy3)
    phi_kron = spectral_functional(kron)
    assert phi_kron <= phi_l * phi_r


def test_kron_and_outer_axiom_product_baselines() -> None:
    u = np.array([Fraction(1), Fraction(2)], dtype=object)
    v = np.array([Fraction(3), Fraction(-1), Fraction(2)], dtype=object)
    simple_2d = np.multiply.outer(u, v)
    eye2 = np.array(
        [[Fraction(1), Fraction(0)], [Fraction(0), Fraction(1)]],
        dtype=object,
    )
    copy3 = np.full((2, 2, 2), Fraction(0), dtype=object)
    copy3[(0, 0, 0)] = Fraction(1)
    copy3[(1, 1, 1)] = Fraction(1)

    assert spectral_functional(np.kron(copy3, eye2)) == 4
    assert spectral_functional(np.multiply.outer(simple_2d, eye2)) == 2


def test_kron_simple_copy3_rank_path_under_one_second() -> None:
    u = np.array([Fraction(1), Fraction(2)], dtype=object)
    v = np.array([Fraction(3), Fraction(-1), Fraction(2)], dtype=object)
    simple_2d = np.multiply.outer(u, v)
    copy3 = np.full((2, 2, 2), Fraction(0), dtype=object)
    copy3[(0, 0, 0)] = Fraction(1)
    copy3[(1, 1, 1)] = Fraction(1)
    tensor = np.kron(simple_2d.reshape(2, 3, 1), copy3)
    t0 = time.perf_counter()
    spectral_functional(tensor)
    elapsed = time.perf_counter() - t0
    assert elapsed < 1.0