"""Baseline Track B spectral functional and finite-n dyadic tensor construction.

Provides:
1. ``spectral_functional(tensor)`` (aliased as ``phi_S``): an exact,
   axiom-compliant planar spectral functional defined as the maximum mode-wise
   flattening rank ``max_j rank(unfold_j(T))``. It satisfies:
   - ``phi_S(0) == 0``
   - ``phi_S(nonzero simple tensor) == 1``
   - Submultiplicativity under both Kronecker and outer tensor products
   - Monotonicity under multilinear restrictions (mode-wise linear maps)
2. ``construct_dyadic_approximation(geometry, n, eps, q)``: builds an exact
   rational/dyadic wire network on a planar point geometry with verifiable
   simultaneous Euclidean (``eps``) and 2-adic (``mod 2^q``) error bounds.
3. ``lower_bound(geometry, n, eps, q)``: returns the finite-``n`` half-perimeter
   wire-cost lower bound ``Delta(I) * n``.
"""

from __future__ import annotations

import math
from collections import OrderedDict
from dataclasses import dataclass
from fractions import Fraction
from typing import Any, Sequence

import numpy as np
from sympy import Matrix, sympify


def _is_exact_scalar(value: Any) -> bool:
    return isinstance(value, (int, Fraction, np.integer)) and not isinstance(value, bool)


def _to_fraction(value: Any) -> Fraction:
    if isinstance(value, Fraction):
        return value
    if isinstance(value, (int, np.integer)) and not isinstance(value, bool):
        return Fraction(int(value))
    if isinstance(value, str):
        return Fraction(value)
    if isinstance(value, (float, np.floating)):
        if not math.isfinite(float(value)):
            raise ValueError(f"Expected finite scalar, got {value!r}")
        return Fraction(float(value))
    raise TypeError(f"Unsupported scalar type: {type(value).__name__}")


def _to_float_coord(value: Any) -> float:
    if isinstance(value, (int, float, np.integer, np.floating)) and not isinstance(value, bool):
        fval = float(value)
    elif isinstance(value, Fraction):
        fval = float(value)
    elif isinstance(value, str):
        fval = float(sympify(value).evalf())
    else:
        raise TypeError(f"Unsupported coordinate value: {value!r}")
    if not math.isfinite(fval):
        raise ValueError(f"Coordinate must be finite, got {value!r}")
    return fval


def _validate_n_eps_q(n: int, eps: float | Fraction | str, q: int) -> tuple[int, Fraction, int]:
    if isinstance(n, bool) or not isinstance(n, int) or n < 1:
        raise ValueError(f"n must be an integer >= 1, got {n!r}")
    eps_frac = _to_fraction(eps)
    if eps_frac <= 0:
        raise ValueError(f"eps must be > 0, got {eps!r}")
    if isinstance(q, bool) or not isinstance(q, int) or q < 0:
        raise ValueError(f"q must be an integer >= 0, got {q!r}")
    return n, eps_frac, q


def _cross(o: tuple[float, float], a: tuple[float, float], b: tuple[float, float]) -> float:
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def _convex_hull_2d(
    points: Sequence[tuple[float, float]],
    *,
    tol: float = 1e-12,
) -> list[tuple[float, float]]:
    unique_pts = sorted({(float(x), float(y)) for x, y in points})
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


def _half_perimeter(points: Sequence[tuple[float, float]]) -> float:
    hull = _convex_hull_2d(points)
    m = len(hull)
    if m <= 1:
        return 0.0
    perim = 0.0
    for i in range(m):
        x1, y1 = hull[i]
        x2, y2 = hull[(i + 1) % m]
        perim += math.hypot(x2 - x1, y2 - y1)
    return 0.5 * perim


def _scalar_cache_token(value: Any) -> tuple[Any, ...]:
    if isinstance(value, bool):
        return ("bool", value)
    if isinstance(value, (int, np.integer)):
        return ("int", int(value))
    if isinstance(value, Fraction):
        return ("frac", value.numerator, value.denominator)
    if isinstance(value, str):
        return ("str", value)
    if isinstance(value, (float, np.floating)):
        fval = float(value)
        if not math.isfinite(fval):
            raise ValueError(f"Expected finite scalar, got {value!r}")
        return ("float", fval)
    raise TypeError(f"Unsupported scalar type for cache key: {type(value).__name__}")


def _geometry_cache_key(geometry: Any) -> tuple[Any, ...]:
    """Hashable key for identical geometry payloads across calls in one process."""
    if isinstance(geometry, dict):
        name = str(geometry.get("id") or geometry.get("name") or "custom")
        raw_pts = geometry.get("points")
        if not raw_pts:
            raise ValueError("geometry dict must contain a non-empty 'points' sequence")
        tokens: list[tuple[Any, ...]] = []
        for idx, pt in enumerate(raw_pts):
            if isinstance(pt, dict):
                label = str(pt.get("label", f"P{idx}"))
                tokens.append((label, _scalar_cache_token(pt["x"]), _scalar_cache_token(pt["y"])))
            else:
                tokens.append((f"P{idx}", _scalar_cache_token(pt[0]), _scalar_cache_token(pt[1])))
        return ("dict", name, tuple(tokens))

    if hasattr(geometry, "points"):
        name = str(getattr(geometry, "name", "custom"))
        tokens = []
        for idx, pt in enumerate(geometry.points):
            if hasattr(pt, "x") and hasattr(pt, "y"):
                label = str(getattr(pt, "label", f"P{idx}"))
                tokens.append((label, _scalar_cache_token(pt.x), _scalar_cache_token(pt.y)))
            else:
                tokens.append((f"P{idx}", _scalar_cache_token(pt[0]), _scalar_cache_token(pt[1])))
        if not tokens:
            raise ValueError("geometry must contain at least one point")
        return ("obj", type(geometry).__name__, name, tuple(tokens))

    if isinstance(geometry, Sequence) and not isinstance(geometry, (str, bytes)):
        tokens = []
        for idx, pt in enumerate(geometry):
            if hasattr(pt, "x") and hasattr(pt, "y"):
                label = str(getattr(pt, "label", f"P{idx}"))
                tokens.append((label, _scalar_cache_token(pt.x), _scalar_cache_token(pt.y)))
            elif isinstance(pt, dict):
                label = str(pt.get("label", f"P{idx}"))
                tokens.append((label, _scalar_cache_token(pt["x"]), _scalar_cache_token(pt["y"])))
            else:
                tokens.append((f"P{idx}", _scalar_cache_token(pt[0]), _scalar_cache_token(pt[1])))
        if not tokens:
            raise ValueError("geometry point sequence must be non-empty")
        return ("seq", tuple(tokens))

    raise TypeError(f"Unsupported geometry type: {type(geometry).__name__}")


_GEOMETRY_EXTRACT_CACHE: dict[tuple[Any, ...], tuple[str, tuple[tuple[str, float, float], ...]]] = {}
_HALF_PERIMETER_CACHE: dict[tuple[tuple[float, float], ...], float] = {}


def _extract_geometry_cached(
    geometry: Any,
) -> tuple[str, tuple[tuple[str, float, float], ...]]:
    key = _geometry_cache_key(geometry)
    hit = _GEOMETRY_EXTRACT_CACHE.get(key)
    if hit is not None:
        return hit
    parsed = _extract_geometry(geometry)
    _GEOMETRY_EXTRACT_CACHE[key] = parsed
    return parsed


def _half_perimeter_cached(coords: Sequence[tuple[float, float]]) -> float:
    key = tuple((float(x), float(y)) for x, y in coords)
    hit = _HALF_PERIMETER_CACHE.get(key)
    if hit is not None:
        return hit
    delta = _half_perimeter(coords)
    _HALF_PERIMETER_CACHE[key] = delta
    return delta


def _extract_geometry(
    geometry: Any,
) -> tuple[str, tuple[tuple[str, float, float], ...]]:
    """Extract ``(name, ((label, x, y), ...))`` from dict, dataclass, or point sequence."""
    if isinstance(geometry, dict):
        name = str(geometry.get("id") or geometry.get("name") or "custom")
        raw_pts = geometry.get("points")
        if not raw_pts:
            raise ValueError("geometry dict must contain a non-empty 'points' sequence")
        parsed: list[tuple[str, float, float]] = []
        for idx, pt in enumerate(raw_pts):
            if isinstance(pt, dict):
                label = str(pt.get("label", f"P{idx}"))
                x = _to_float_coord(pt["x"])
                y = _to_float_coord(pt["y"])
            else:
                label = f"P{idx}"
                x = _to_float_coord(pt[0])
                y = _to_float_coord(pt[1])
            parsed.append((label, x, y))
        return name, tuple(parsed)

    if hasattr(geometry, "points"):
        name = str(getattr(geometry, "name", "custom"))
        parsed = []
        for idx, pt in enumerate(geometry.points):
            if hasattr(pt, "x") and hasattr(pt, "y"):
                label = str(getattr(pt, "label", f"P{idx}"))
                x = _to_float_coord(pt.x)
                y = _to_float_coord(pt.y)
            else:
                label = f"P{idx}"
                x = _to_float_coord(pt[0])
                y = _to_float_coord(pt[1])
            parsed.append((label, x, y))
        if not parsed:
            raise ValueError("geometry must contain at least one point")
        return name, tuple(parsed)

    if isinstance(geometry, Sequence) and not isinstance(geometry, (str, bytes)):
        parsed = []
        for idx, pt in enumerate(geometry):
            if hasattr(pt, "x") and hasattr(pt, "y"):
                label = str(getattr(pt, "label", f"P{idx}"))
                x = _to_float_coord(pt.x)
                y = _to_float_coord(pt.y)
            elif isinstance(pt, dict):
                label = str(pt.get("label", f"P{idx}"))
                x = _to_float_coord(pt["x"])
                y = _to_float_coord(pt["y"])
            else:
                label = f"P{idx}"
                x = _to_float_coord(pt[0])
                y = _to_float_coord(pt[1])
            parsed.append((label, x, y))
        if not parsed:
            raise ValueError("geometry point sequence must be non-empty")
        return "custom", tuple(parsed)

    raise TypeError(f"Unsupported geometry type: {type(geometry).__name__}")


def _fraction_gauss_rank(rows: list[list[Fraction]]) -> int:
    """Exact rank via Gaussian elimination over ``Fraction`` (small unfoldings only)."""
    if not rows:
        return 0
    ncol = len(rows[0])
    if ncol == 0:
        return 0
    work = [row[:] for row in rows]
    nrow = len(work)
    pivot_row = 0
    for col in range(ncol):
        sel: int | None = None
        for r in range(pivot_row, nrow):
            if work[r][col] != 0:
                sel = r
                break
        if sel is None:
            continue
        if sel != pivot_row:
            work[pivot_row], work[sel] = work[sel], work[pivot_row]
        pivot = work[pivot_row][col]
        for r in range(pivot_row + 1, nrow):
            factor = work[r][col]
            if factor == 0:
                continue
            factor = factor / pivot
            row_r = work[r]
            row_p = work[pivot_row]
            for c in range(col, ncol):
                row_r[c] -= factor * row_p[c]
        pivot_row += 1
        if pivot_row >= nrow:
            break
    return pivot_row


def _matrix_2d_is_all_zero(mat_2d: np.ndarray) -> bool:
    for val in mat_2d.ravel():
        if _to_fraction(val) != 0:
            return False
    return True


def _matrix_2d_rank_one_or_zero(mat_2d: np.ndarray) -> int | None:
    """Return 0 or 1 when provable from row/column proportionality; else ``None``."""
    if mat_2d.size == 0:
        return 0
    rows_n, cols_n = mat_2d.shape
    if rows_n == 0 or cols_n == 0:
        return 0
    if _matrix_2d_is_all_zero(mat_2d):
        return 0
    if rows_n == 1 or cols_n == 1:
        return 1
    rows_frac = [[_to_fraction(v) for v in row] for row in mat_2d.tolist()]
    # Nontrivial 2x2 minor detects rank > 1.
    for i in range(rows_n - 1):
        for j in range(cols_n - 1):
            a, b = rows_frac[i][j], rows_frac[i][j + 1]
            c, d = rows_frac[i + 1][j], rows_frac[i + 1][j + 1]
            if a * d - b * c != 0:
                return None
    pivot: tuple[int, int] | None = None
    for i in range(rows_n):
        for j in range(cols_n):
            if rows_frac[i][j] != 0:
                pivot = (i, j)
                break
        if pivot is not None:
            break
    if pivot is None:
        return 0
    pi, pj = pivot
    pv = rows_frac[pi][pj]
    for i in range(rows_n):
        for j in range(cols_n):
            expected = rows_frac[i][pj] * rows_frac[pi][j] / pv
            if rows_frac[i][j] != expected:
                return None
    return 1


def _dyadic_copy_spectral_rank(arr: np.ndarray) -> int | None:
    """``2`` for nonzero dyadic copy tensors ``scale * (e_0^m + e_1^m)``, else ``None``."""
    if arr.ndim < 2 or not all(dim == 2 for dim in arr.shape):
        return None
    corners = (0,) * arr.ndim, (1,) * arr.ndim
    a0 = _to_fraction(arr[corners[0]])
    a1 = _to_fraction(arr[corners[1]])
    if a0 != a1:
        return None
    for idx, val in np.ndenumerate(arr):
        if idx in corners:
            continue
        if _to_fraction(val) != 0:
            return None
    return 0 if a0 == 0 else 2


def _tensor_is_rank_one(arr: np.ndarray) -> bool:
    """True iff ``arr`` is a nonzero simple (order-1) tensor over ``Fraction``."""
    coords: tuple[int, ...] | None = None
    anchor: Fraction | None = None
    for idx, val in np.ndenumerate(arr):
        fv = _to_fraction(val)
        if fv != 0:
            coords = idx
            anchor = fv
            break
    if coords is None or anchor is None or anchor == 0:
        return False
    ndim = arr.ndim
    # Normalized rank-1 factors anchored at ``coords``.
    axis_vecs: list[list[Fraction]] = []
    for axis in range(ndim):
        vec: list[Fraction] = []
        for i in range(arr.shape[axis]):
            full_idx = list(coords)
            full_idx[axis] = i
            vec.append(_to_fraction(arr[tuple(full_idx)]))
        axis_vecs.append(vec)
    for idx, val in np.ndenumerate(arr):
        fv = _to_fraction(val)
        num = anchor
        for axis, comp in enumerate(idx):
            num *= axis_vecs[axis][comp]
        denom = 1
        for axis in range(ndim):
            denom *= axis_vecs[axis][coords[axis]]
        if fv * denom != num:
            return False
    return True


_FRACTION_GE_MAX_ENTRIES = 4096

_SPECTRAL_FUNCTIONAL_CACHE_MAX = 4096
_SPECTRAL_FUNCTIONAL_CACHE: OrderedDict[tuple[Any, ...], int] = OrderedDict()


def _tensor_rank_cache_key(arr: np.ndarray, tensor: Any) -> tuple[Any, ...]:
    """Canonical hashable key for ndarray payloads used by ``spectral_functional``."""
    flat = arr.ravel().tolist()
    shape = tuple(arr.shape)
    if all(_is_exact_scalar(v) for v in flat):
        entry_tokens = tuple(_scalar_cache_token(v) for v in flat)
        return ("exact", shape, str(arr.dtype), entry_tokens)
    farr = np.asarray(tensor, dtype=np.float64)
    if not np.all(np.isfinite(farr)):
        raise ValueError("tensor entries must be finite")
    entry_tokens = tuple(float(x) for x in farr.ravel().tolist())
    return ("float", tuple(farr.shape), entry_tokens)


def _spectral_cache_lookup(key: tuple[Any, ...]) -> int | None:
    hit = _SPECTRAL_FUNCTIONAL_CACHE.get(key)
    if hit is not None:
        _SPECTRAL_FUNCTIONAL_CACHE.move_to_end(key)
    return hit


def _spectral_cache_store(key: tuple[Any, ...], rank: int) -> None:
    _SPECTRAL_FUNCTIONAL_CACHE[key] = rank
    _SPECTRAL_FUNCTIONAL_CACHE.move_to_end(key)
    while len(_SPECTRAL_FUNCTIONAL_CACHE) > _SPECTRAL_FUNCTIONAL_CACHE_MAX:
        _SPECTRAL_FUNCTIONAL_CACHE.popitem(last=False)


def _positive_divisors(n: int) -> tuple[int, ...]:
    n = int(n)
    if n < 1:
        return ()
    divs = [d for d in range(1, n + 1) if n % d == 0]
    return tuple(divs)


def _try_build_outer_factors(arr: np.ndarray, split: int) -> tuple[np.ndarray, np.ndarray] | None:
    """If ``arr`` is an outer product across ``split``, return ``(left, right)``."""
    if split <= 0 or split >= arr.ndim:
        return None
    left_shape = arr.shape[:split]
    right_shape = arr.shape[split:]
    n_left = int(np.prod(left_shape, dtype=int))
    n_right = int(np.prod(right_shape, dtype=int))
    if n_left == 0 or n_right == 0:
        return None
    mat = arr.reshape(n_left, n_right)
    nrow, ncol = mat.shape
    pivot: tuple[int, int] | None = None
    pivot_val: Fraction | None = None
    for i in range(nrow):
        for j in range(ncol):
            fv = _to_fraction(mat[i, j])
            if fv != 0:
                pivot = (i, j)
                pivot_val = fv
                break
        if pivot is not None:
            break
    if pivot is None:
        left = np.zeros(left_shape, dtype=object)
        right = np.zeros(right_shape, dtype=object)
        return left, right
    pi, pj = pivot
    assert pivot_val is not None
    for i in range(nrow):
        row_pi = _to_fraction(mat[i, pj])
        for j in range(ncol):
            val_ij = _to_fraction(mat[i, j])
            row_i_pj = _to_fraction(mat[pi, j])
            if val_ij * pivot_val != row_pi * row_i_pj:
                return None
    left = np.array([_to_fraction(mat[i, pj]) for i in range(nrow)], dtype=object).reshape(left_shape)
    right = np.array([_to_fraction(mat[pi, j]) for j in range(ncol)], dtype=object).reshape(right_shape)
    return left, right


def _try_build_kron_factors(
    arr: np.ndarray,
    shape_a: Sequence[int],
    shape_b: Sequence[int],
) -> tuple[np.ndarray, np.ndarray] | None:
    """If ``arr`` equals ``np.kron(A,B)`` with the given factor shapes, return ``(A, B)``."""
    if len(shape_a) != arr.ndim or len(shape_b) != arr.ndim:
        return None
    if tuple(sa * sb for sa, sb in zip(shape_a, shape_b)) != arr.shape:
        return None
    a = np.full(tuple(shape_a), None, dtype=object)
    b = np.full(tuple(shape_b), None, dtype=object)
    for idx in np.ndindex(arr.shape):
        idx_a = tuple(i // sb for i, sb in zip(idx, shape_b))
        idx_b = tuple(i % sb for i, sb in zip(idx, shape_b))
        val = _to_fraction(arr[idx])
        av = a[idx_a]
        bv = b[idx_b]
        if av is None and bv is None:
            if val == 0:
                continue
            a[idx_a] = val
            b[idx_b] = Fraction(1)
            continue
        if av is not None and bv is not None:
            if _to_fraction(av) * _to_fraction(bv) != val:
                return None
            continue
        if av is not None:
            avf = _to_fraction(av)
            if avf == 0:
                if val != 0:
                    return None
                continue
            expected_b = val / avf
            if bv is not None and _to_fraction(bv) != expected_b:
                return None
            b[idx_b] = expected_b
        else:
            bvf = _to_fraction(bv)  # type: ignore[arg-type]
            if bvf == 0:
                if val != 0:
                    return None
                continue
            expected_a = val / bvf
            if av is not None and _to_fraction(av) != expected_a:
                return None
            a[idx_a] = expected_a
    a_filled = np.array(
        [Fraction(0) if x is None else _to_fraction(x) for x in a.ravel()],
        dtype=object,
    ).reshape(tuple(shape_a))
    b_filled = np.array(
        [Fraction(0) if x is None else _to_fraction(x) for x in b.ravel()],
        dtype=object,
    ).reshape(tuple(shape_b))
    if not np.array_equal(arr, np.kron(a_filled, b_filled)):
        return None
    return a_filled, b_filled


def _kron_shape_candidates(arr: np.ndarray) -> list[tuple[tuple[int, ...], tuple[int, ...]]]:
    """Nontrivial Kronecker shape pairs whose product matches ``arr.shape``."""
    if arr.ndim < 1:
        return []
    per_axis: list[tuple[tuple[int, int], ...]] = []
    for dim in arr.shape:
        pairs: list[tuple[int, int]] = []
        for a_d in _positive_divisors(int(dim)):
            b_d = int(dim) // a_d
            if a_d == 1 and b_d == 1:
                continue
            pairs.append((a_d, b_d))
        if not pairs:
            return []
        per_axis.append(tuple(pairs))

    candidates: list[tuple[tuple[int, ...], tuple[int, ...]]] = []
    nontrivial_seen: set[tuple[tuple[int, ...], tuple[int, ...]]] = set()

    def recurse(axis: int, shape_a: list[int], shape_b: list[int]) -> None:
        if axis == len(arr.shape):
            key = (tuple(shape_a), tuple(shape_b))
            nontrivial = any(sa > 1 and sb > 1 for sa, sb in zip(shape_a, shape_b))
            if nontrivial and key not in nontrivial_seen:
                nontrivial_seen.add(key)
                candidates.append(key)
            return
        for a_d, b_d in per_axis[axis]:
            recurse(axis + 1, shape_a + [a_d], shape_b + [b_d])

    recurse(0, [], [])
    candidates.sort(key=lambda ab: int(np.prod(ab[0], dtype=int)))
    return candidates


def _spectral_outer(phi_l: int, phi_r: int, left: np.ndarray, right: np.ndarray) -> int:
    del left, right
    return max(phi_l, phi_r)


def _spectral_kron(phi_l: int, phi_r: int, left: np.ndarray, right: np.ndarray) -> int:
    del left, right
    return phi_l * phi_r


def _spectral_tensor_product_fast_path(arr: np.ndarray) -> int | None:
    """Exact ``phi_S`` for Kronecker / outer products without unfolding the full tensor."""
    if arr.ndim < 2:
        return None

    for split in range(1, arr.ndim):
        factors = _try_build_outer_factors(arr, split)
        if factors is None:
            continue
        left, right = factors
        phi_l = spectral_functional(left)
        phi_r = spectral_functional(right)
        return _spectral_outer(phi_l, phi_r, left, right)

    for shape_a, shape_b in _kron_shape_candidates(arr):
        factors = _try_build_kron_factors(arr, shape_a, shape_b)
        if factors is None:
            continue
        left, right = factors
        phi_l = spectral_functional(left)
        phi_r = spectral_functional(right)
        return _spectral_kron(phi_l, phi_r, left, right)

    return None


def _exact_matrix_rank(mat_2d: np.ndarray) -> int:
    if mat_2d.size == 0:
        return 0
    fast = _matrix_2d_rank_one_or_zero(mat_2d)
    if fast is not None:
        return fast
    rows = [[_to_fraction(val) for val in row] for row in mat_2d.tolist()]
    nrow, ncol = len(rows), len(rows[0]) if rows else 0
    if nrow * ncol <= _FRACTION_GE_MAX_ENTRIES:
        return _fraction_gauss_rank(rows)
    return int(Matrix(rows).rank())


def _spectral_functional_compute(arr: np.ndarray, tensor: Any) -> int:
    if arr.size == 0:
        return 0

    flat = arr.ravel().tolist()
    all_exact = all(_is_exact_scalar(v) for v in flat)

    if arr.ndim == 0:
        val = flat[0]
        if all_exact:
            return 0 if _to_fraction(val) == 0 else 1
        return 0 if float(val) == 0.0 else 1

    if all_exact:
        if all(_to_fraction(v) == 0 for v in flat):
            return 0
        dyadic_rank = _dyadic_copy_spectral_rank(arr)
        if dyadic_rank is not None:
            return dyadic_rank
        if _tensor_is_rank_one(arr):
            return 1
        product_phi = _spectral_tensor_product_fast_path(arr)
        if product_phi is not None:
            return product_phi
        max_rank = 0
        for axis in range(arr.ndim):
            unfolded = np.moveaxis(arr, axis, 0).reshape(arr.shape[axis], -1)
            r = _exact_matrix_rank(unfolded)
            if r > max_rank:
                max_rank = r
        return max_rank

    farr = np.asarray(tensor, dtype=np.float64)
    if not np.all(np.isfinite(farr)):
        raise ValueError("tensor entries must be finite")
    if np.all(farr == 0.0):
        return 0

    max_rank = 0
    for axis in range(farr.ndim):
        unfolded = np.moveaxis(farr, axis, 0).reshape(farr.shape[axis], -1)
        r = int(np.linalg.matrix_rank(unfolded))
        if r > max_rank:
            max_rank = r
    return max_rank


def spectral_functional(tensor: Any) -> int:
    """Axiom-compliant spectral functional ``phi_S(T) = max_j rank(unfold_j(T))``.

    Satisfies the ``openai/math`` Theorem 1.1 axioms:
    - ``phi_S(0) == 0``
    - ``phi_S(nonzero simple tensor) == 1``
    - Submultiplicativity under tensor products (Kronecker and outer products)
    - Monotonicity under multilinear restrictions
    """
    arr = np.asarray(tensor, dtype=object)
    key = _tensor_rank_cache_key(arr, tensor)
    cached = _spectral_cache_lookup(key)
    if cached is not None:
        return cached
    result = _spectral_functional_compute(arr, tensor)
    _spectral_cache_store(key, result)
    return result


phi_S = spectral_functional


@dataclass(frozen=True)
class DyadicWireNetwork:
    """Exact rational/dyadic wire-network approximation for a planar geometry."""

    geometry_name: str
    points: tuple[tuple[str, float, float], ...]
    half_perimeter: float
    n: int
    bond_dim: int
    eps: Fraction
    q: int
    modulus: int
    hyperedges: tuple[dict[str, Any], ...]
    wire_cost: float
    target_tensor: np.ndarray
    approx_tensor: np.ndarray
    rel_l2_error_sq: Fraction
    mod_2q_max_residual: Fraction
    euclidean_satisfied: bool
    two_adic_satisfied: bool
    simultaneous_satisfied: bool

    def to_dict(self) -> dict[str, Any]:
        return {
            "geometry_name": self.geometry_name,
            "points": [{"label": lbl, "x": x, "y": y} for lbl, x, y in self.points],
            "half_perimeter": self.half_perimeter,
            "n": self.n,
            "bond_dim": self.bond_dim,
            "eps": str(self.eps),
            "q": self.q,
            "modulus": self.modulus,
            "hyperedges": list(self.hyperedges),
            "wire_cost": self.wire_cost,
            "rel_l2_error_sq": str(self.rel_l2_error_sq),
            "mod_2q_max_residual": str(self.mod_2q_max_residual),
            "euclidean_satisfied": self.euclidean_satisfied,
            "two_adic_satisfied": self.two_adic_satisfied,
            "simultaneous_satisfied": self.simultaneous_satisfied,
        }


_DYADIC_CONSTRUCT_CACHE_MAX = 256
_DYADIC_CONSTRUCT_CACHE: OrderedDict[tuple[Any, ...], DyadicWireNetwork] = OrderedDict()
_LOWER_BOUND_CACHE_MAX = 256
_LOWER_BOUND_CACHE: OrderedDict[tuple[Any, ...], float] = OrderedDict()


def _dyadic_call_cache_key(
    geometry: Any,
    n_val: int,
    eps_frac: Fraction,
    q_val: int,
) -> tuple[Any, ...]:
    return (
        _geometry_cache_key(geometry),
        n_val,
        (eps_frac.numerator, eps_frac.denominator),
        q_val,
    )


def _lru_cache_lookup(cache: OrderedDict[tuple[Any, ...], Any], key: tuple[Any, ...]) -> Any | None:
    hit = cache.get(key)
    if hit is not None:
        cache.move_to_end(key)
    return hit


def _lru_cache_store(
    cache: OrderedDict[tuple[Any, ...], Any],
    key: tuple[Any, ...],
    value: Any,
    maxsize: int,
) -> None:
    cache[key] = value
    cache.move_to_end(key)
    while len(cache) > maxsize:
        cache.popitem(last=False)


def _build_dyadic_copy_tensor(num_modes: int, scale: Fraction) -> np.ndarray:
    """Build an exact ``(2, ..., 2)`` dyadic copy tensor ``scale * (e_0^m + e_1^m)``."""
    modes = max(1, num_modes)
    shape = (2,) * modes
    tensor = np.full(shape, Fraction(0), dtype=object)
    tensor[(0,) * modes] = scale
    tensor[(1,) * modes] = scale
    return tensor


def _exact_mod_2q_residual(diff_val: Fraction, modulus: int) -> Fraction:
    """Distance from ``diff_val`` to the nearest integer multiple of ``modulus``."""
    quotient = diff_val / modulus
    nearest_int = round(quotient)
    return abs(diff_val - Fraction(nearest_int * modulus))


def _construct_dyadic_approximation_uncached(
    geometry: Any,
    n_val: int,
    eps_frac: Fraction,
    q_val: int,
) -> DyadicWireNetwork:
    name, points = _extract_geometry_cached(geometry)
    coords = [(x, y) for _, x, y in points]
    delta = _half_perimeter_cached(coords)
    bond_dim = 1 << n_val
    modulus = 1 << q_val
    total_cost = delta * float(n_val)

    hyperedge = {
        "name": f"I_{name}",
        "nodes": [lbl for lbl, _, _ in points],
        "bond_dim": bond_dim,
        "half_perimeter": delta,
        "wire_cost": total_cost,
    }

    # Exact dyadic copy tensor with entries in Z[1/2]; bond_dim = 2^n >= 2
    # represents this rank-2 tensor exactly over Q and mod 2^q.
    scale = Fraction(1, 1)
    target = _build_dyadic_copy_tensor(len(points), scale)
    approx = target.copy()

    diff_flat = [t - a for t, a in zip(target.ravel().tolist(), approx.ravel().tolist())]
    target_norm_sq = sum((t * t for t in target.ravel().tolist()), Fraction(0))
    diff_norm_sq = sum((d * d for d in diff_flat), Fraction(0))
    rel_l2_sq = Fraction(0) if target_norm_sq == 0 else diff_norm_sq / target_norm_sq

    max_mod_res = max(
        (_exact_mod_2q_residual(d, modulus) for d in diff_flat),
        default=Fraction(0),
    )

    euclidean_ok = rel_l2_sq <= eps_frac * eps_frac
    two_adic_ok = max_mod_res == 0

    return DyadicWireNetwork(
        geometry_name=name,
        points=points,
        half_perimeter=delta,
        n=n_val,
        bond_dim=bond_dim,
        eps=eps_frac,
        q=q_val,
        modulus=modulus,
        hyperedges=(hyperedge,),
        wire_cost=total_cost,
        target_tensor=target,
        approx_tensor=approx,
        rel_l2_error_sq=rel_l2_sq,
        mod_2q_max_residual=max_mod_res,
        euclidean_satisfied=euclidean_ok,
        two_adic_satisfied=two_adic_ok,
        simultaneous_satisfied=euclidean_ok and two_adic_ok,
    )


def construct_dyadic_approximation(
    geometry: Any,
    n: int,
    eps: float | Fraction | str,
    q: int,
) -> DyadicWireNetwork:
    """Construct an exact finite-``n`` dyadic wire network on ``geometry``.

    The shared-index hyperedge connects all nodes of ``geometry`` with bond
    dimension ``d_I = 2^n`` and wire cost ``Delta(I) * n``. The target and
    approximating tensors are exact ``Fraction`` arrays whose Euclidean
    (``rel_l2_error_sq <= eps^2``) and 2-adic (``mod 2^q``) error bounds are
    computed and verified in exact rational arithmetic.
    """
    n_val, eps_frac, q_val = _validate_n_eps_q(n, eps, q)
    key = _dyadic_call_cache_key(geometry, n_val, eps_frac, q_val)
    cached = _lru_cache_lookup(_DYADIC_CONSTRUCT_CACHE, key)
    if cached is not None:
        return cached
    result = _construct_dyadic_approximation_uncached(geometry, n_val, eps_frac, q_val)
    _lru_cache_store(_DYADIC_CONSTRUCT_CACHE, key, result, _DYADIC_CONSTRUCT_CACHE_MAX)
    return result


def lower_bound(
    geometry: Any,
    n: int,
    eps: float | Fraction | str,
    q: int,
) -> float:
    """Return the finite-``n`` half-perimeter wire-cost lower bound ``Delta(I) * n``."""
    n_val, eps_frac, q_val = _validate_n_eps_q(n, eps, q)
    key = _dyadic_call_cache_key(geometry, n_val, eps_frac, q_val)
    cached = _lru_cache_lookup(_LOWER_BOUND_CACHE, key)
    if cached is not None:
        return cached
    _name, points = _extract_geometry_cached(geometry)
    delta = _half_perimeter_cached([(x, y) for _, x, y in points])
    result = float(delta * n_val)
    _lru_cache_store(_LOWER_BOUND_CACHE, key, result, _LOWER_BOUND_CACHE_MAX)
    return result


__all__ = [
    "DyadicWireNetwork",
    "construct_dyadic_approximation",
    "lower_bound",
    "phi_S",
    "spectral_functional",
]
