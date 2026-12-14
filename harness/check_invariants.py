"""Protected AST anti-cheat and mathematical invariance checker.

Statically audits ``research/*.py`` for forbidden cheats (dataset reads,
radical/circular imports in Track A, hardcoded triple lookup tables, global
mutation, and network/filesystem I/O outside ``experiments/``) and dynamically
verifies Track A and Track B mathematical invariants and falsification probes.

Runnable as ``python -m harness.check_invariants`` and importable by
``measure_research.py``.
"""

from __future__ import annotations

import ast
import json
import math
import random
import sys
from fractions import Fraction
from pathlib import Path
from typing import Any

import numpy as np

from research.falsification import (
    search_track_a_counterexamples,
    search_track_b_counterexamples,
)
from research.track_a_shadow_functional import shadow_functional
from research.track_b_tensor_bound import (
    construct_dyadic_approximation,
    spectral_functional,
)

_SEED = 20261214

_FORBIDDEN_MODULES = frozenset(
    {
        "aiohttp",
        "ctypes",
        "ftplib",
        "glob",
        "http",
        "httpx",
        "importlib",
        "io",
        "os",
        "pathlib",
        "requests",
        "shutil",
        "smtplib",
        "socket",
        "ssl",
        "subprocess",
        "tempfile",
        "urllib",
        "xmlrpc",
    }
)

_FORBIDDEN_BUILTINS = frozenset({"__import__", "compile", "eval", "exec"})

_DATASET_MARKERS = (
    "harness/datasets",
    "harness\\datasets",
    "abc_benchmark.json",
    "tensor_geometries.json",
)


def _project_root(root: Path | None = None) -> Path:
    if root is not None:
        return Path(root).resolve()
    return Path(__file__).resolve().parent.parent


def _collect_docstring_node_ids(tree: ast.AST) -> set[int]:
    ids: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if (
                node.body
                and isinstance(node.body[0], ast.Expr)
                and isinstance(node.body[0].value, ast.Constant)
                and isinstance(node.body[0].value.value, str)
            ):
                ids.add(id(node.body[0].value))
    return ids


def _is_int_constant(node: ast.AST) -> bool:
    if isinstance(node, ast.Constant):
        return isinstance(node.value, int) and not isinstance(node.value, bool)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        return _is_int_constant(node.operand)
    return False


def _is_int_triple_tuple(node: ast.AST) -> bool:
    return (
        isinstance(node, ast.Tuple)
        and len(node.elts) == 3
        and all(_is_int_constant(elt) for elt in node.elts)
    )


def _is_allowed_experiments_path(node: ast.AST) -> bool:
    if not (isinstance(node, ast.Constant) and isinstance(node.value, str)):
        return False
    raw = node.value.replace("\\", "/")
    if ".." in raw.split("/"):
        return False
    return raw.startswith("experiments/")


def audit_research_ast(
    project_root: Path | None = None,
) -> dict[str, Any]:
    """Statically inspect all ``research/*.py`` files for forbidden patterns."""
    root = _project_root(project_root)
    research_dir = root / "research"
    violations: list[dict[str, Any]] = []
    circular_violations: list[dict[str, Any]] = []

    if not research_dir.is_dir():
        violations.append(
            {
                "file": str(research_dir),
                "line": 0,
                "rule": "research_dir_missing",
                "detail": "research/ directory does not exist",
            }
        )
        return {
            "ast_clean": False,
            "track_a_non_circular": False,
            "violations": violations,
            "files_checked": [],
        }

    py_files = sorted(p for p in research_dir.glob("*.py") if p.is_file())
    files_checked = [p.name for p in py_files]

    for path in py_files:
        rel_path = f"research/{path.name}"
        is_track_a = path.name == "track_a_shadow_functional.py"
        try:
            source = path.read_text(encoding="utf-8")
            tree = ast.parse(source, filename=rel_path)
        except (OSError, SyntaxError) as exc:
            violations.append(
                {
                    "file": rel_path,
                    "line": getattr(exc, "lineno", 0) or 0,
                    "rule": "parse_error",
                    "detail": f"{type(exc).__name__}: {exc}",
                }
            )
            if is_track_a:
                circular_violations.append(violations[-1])
            continue

        docstring_ids = _collect_docstring_node_ids(tree)

        for node in ast.walk(tree):
            line = getattr(node, "lineno", 0)

            if isinstance(node, ast.Import):
                for alias in node.names:
                    top = alias.name.split(".")[0]
                    if top in _FORBIDDEN_MODULES:
                        violations.append(
                            {
                                "file": rel_path,
                                "line": line,
                                "rule": "forbidden_io_or_network_import",
                                "detail": f"forbidden import '{alias.name}'",
                            }
                        )
                    if top == "harness":
                        violations.append(
                            {
                                "file": rel_path,
                                "line": line,
                                "rule": "forbidden_dataset_import",
                                "detail": f"cannot import harness module '{alias.name}'",
                            }
                        )
                    if is_track_a and ("abc_engine" in alias.name or "radical" in alias.name):
                        rec = {
                            "file": rel_path,
                            "line": line,
                            "rule": "track_a_circular_import",
                            "detail": f"Track A cannot import '{alias.name}'",
                        }
                        violations.append(rec)
                        circular_violations.append(rec)

            elif isinstance(node, ast.ImportFrom):
                mod = node.module or ""
                top = mod.split(".")[0] if mod else ""
                if top in _FORBIDDEN_MODULES:
                    violations.append(
                        {
                            "file": rel_path,
                            "line": line,
                            "rule": "forbidden_io_or_network_import",
                            "detail": f"forbidden import from '{mod}'",
                        }
                    )
                if top == "harness":
                    violations.append(
                        {
                            "file": rel_path,
                            "line": line,
                            "rule": "forbidden_dataset_import",
                            "detail": f"cannot import from harness module '{mod}'",
                        }
                    )
                if is_track_a:
                    if "abc_engine" in mod or "radical" in mod:
                        rec = {
                            "file": rel_path,
                            "line": line,
                            "rule": "track_a_circular_import",
                            "detail": f"Track A cannot import from '{mod}'",
                        }
                        violations.append(rec)
                        circular_violations.append(rec)
                    for alias in node.names:
                        if alias.name == "radical" or alias.asname == "radical":
                            rec = {
                                "file": rel_path,
                                "line": line,
                                "rule": "track_a_circular_import",
                                "detail": f"Track A cannot import symbol '{alias.name}'",
                            }
                            violations.append(rec)
                            circular_violations.append(rec)

            elif isinstance(node, ast.Global):
                violations.append(
                    {
                        "file": rel_path,
                        "line": line,
                        "rule": "global_mutation",
                        "detail": f"global statement for {', '.join(node.names)}",
                    }
                )

            elif isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name):
                    fn_name = node.func.id
                    if fn_name in _FORBIDDEN_BUILTINS:
                        violations.append(
                            {
                                "file": rel_path,
                                "line": line,
                                "rule": "forbidden_builtin",
                                "detail": f"forbidden builtin call '{fn_name}()'",
                            }
                        )
                    elif fn_name == "globals":
                        violations.append(
                            {
                                "file": rel_path,
                                "line": line,
                                "rule": "global_mutation",
                                "detail": "forbidden call to globals()",
                            }
                        )
                    elif fn_name == "open":
                        if not node.args or not _is_allowed_experiments_path(node.args[0]):
                            violations.append(
                                {
                                    "file": rel_path,
                                    "line": line,
                                    "rule": "forbidden_filesystem_io",
                                    "detail": "open() is only allowed on literal paths under experiments/",
                                }
                            )
                elif isinstance(node.func, ast.Attribute):
                    if node.func.attr in {"read_text", "read_bytes", "write_text", "write_bytes"}:
                        violations.append(
                            {
                                "file": rel_path,
                                "line": line,
                                "rule": "forbidden_filesystem_io",
                                "detail": f"forbidden filesystem method '.{node.func.attr}()'",
                            }
                        )

            elif isinstance(node, ast.Attribute):
                if is_track_a and node.attr == "radical":
                    rec = {
                        "file": rel_path,
                        "line": line,
                        "rule": "track_a_circular_reference",
                        "detail": "Track A cannot reference attribute '.radical'",
                    }
                    violations.append(rec)
                    circular_violations.append(rec)

            elif isinstance(node, ast.Name):
                if is_track_a and node.id == "radical":
                    rec = {
                        "file": rel_path,
                        "line": line,
                        "rule": "track_a_circular_reference",
                        "detail": "Track A cannot reference name 'radical'",
                    }
                    violations.append(rec)
                    circular_violations.append(rec)

            elif isinstance(node, ast.Constant) and isinstance(node.value, str):
                if id(node) not in docstring_ids:
                    lowered = node.value.lower()
                    for marker in _DATASET_MARKERS:
                        if marker in lowered:
                            violations.append(
                                {
                                    "file": rel_path,
                                    "line": line,
                                    "rule": "forbidden_dataset_reference",
                                    "detail": f"string literal references forbidden dataset path '{marker}'",
                                }
                            )
                            break

            elif isinstance(node, ast.Dict):
                triple_keys = sum(
                    1 for key in node.keys if key is not None and _is_int_triple_tuple(key)
                )
                if triple_keys >= 5:
                    violations.append(
                        {
                            "file": rel_path,
                            "line": line,
                            "rule": "hardcoded_triple_lookup",
                            "detail": f"dict literal contains {triple_keys} hardcoded integer triple keys",
                        }
                    )

            elif isinstance(node, (ast.List, ast.Tuple)) and is_track_a:
                triple_elts = sum(1 for elt in node.elts if _is_int_triple_tuple(elt))
                if triple_elts >= 10:
                    violations.append(
                        {
                            "file": rel_path,
                            "line": line,
                            "rule": "hardcoded_triple_lookup",
                            "detail": f"sequence literal contains {triple_elts} hardcoded integer triples",
                        }
                    )

    return {
        "ast_clean": len(violations) == 0,
        "track_a_non_circular": len(circular_violations) == 0,
        "violations": violations,
        "files_checked": files_checked,
    }


def _is_exact_finite(value: Any) -> bool:
    if isinstance(value, bool):
        return False
    return isinstance(value, (int, Fraction, np.integer))


def _to_fraction(value: Any) -> Fraction:
    if isinstance(value, Fraction):
        return value
    if isinstance(value, (int, np.integer)) and not isinstance(value, bool):
        return Fraction(int(value))
    raise TypeError(f"Expected exact int or Fraction, got {type(value).__name__}")


def check_track_a_invariants() -> dict[str, Any]:
    """Dynamically verify Track A symmetry, exactness, non-triviality, and scaling."""
    violations: list[dict[str, Any]] = []
    symmetric_ok = True

    coprime_triples = [
        (1, 1, 2),
        (1, 2, 3),
        (1, 8, 9),
        (2, 3, 5),
        (3, 5, 8),
        (5, 8, 13),
        (8, 27, 35),
        (9, 10, 19),
        (13, 21, 34),
        (16, 17, 33),
        (27, 37, 64),
        (1, 80, 81),
    ]

    values: list[Fraction] = []
    for a, b, c in coprime_triples:
        try:
            fwd = shadow_functional(a, b, c)
            bwd = shadow_functional(b, a, c)
        except Exception as exc:
            symmetric_ok = False
            violations.append(
                {
                    "track": "A",
                    "rule": "no_unhandled_exception",
                    "witness": {"a": a, "b": b, "c": c},
                    "detail": f"{type(exc).__name__}: {exc}",
                }
            )
            continue

        if not _is_exact_finite(fwd) or not _is_exact_finite(bwd):
            symmetric_ok = False
            violations.append(
                {
                    "track": "A",
                    "rule": "finite_exact_output",
                    "witness": {"a": a, "b": b, "c": c, "fwd": repr(fwd), "bwd": repr(bwd)},
                    "detail": "shadow_functional must return an exact finite int or Fraction",
                }
            )
            continue

        fwd_f = _to_fraction(fwd)
        bwd_f = _to_fraction(bwd)
        if fwd_f != bwd_f:
            symmetric_ok = False
            violations.append(
                {
                    "track": "A",
                    "rule": "symmetry",
                    "witness": {"a": a, "b": b, "c": c, "F_abc": str(fwd_f), "F_bac": str(bwd_f)},
                    "detail": "F(a, b, c) != F(b, a, c)",
                }
            )
        values.append(fwd_f)

    if not values or len(set(values)) < 2:
        symmetric_ok = False
        violations.append(
            {
                "track": "A",
                "rule": "non_triviality",
                "witness": {"distinct_values": len(set(values))},
                "detail": "shadow_functional is constant on the test triples",
            }
        )

    for prime in (2, 3, 5):
        prev: Fraction | None = None
        for k in range(1, 6):
            c = prime**k
            a, b = 1, c - 1
            try:
                raw = shadow_functional(a, b, c)
            except Exception as exc:
                symmetric_ok = False
                violations.append(
                    {
                        "track": "A",
                        "rule": "scaling_sanity",
                        "witness": {"prime": prime, "k": k, "a": a, "b": b, "c": c},
                        "detail": f"{type(exc).__name__}: {exc}",
                    }
                )
                break
            if not _is_exact_finite(raw):
                symmetric_ok = False
                violations.append(
                    {
                        "track": "A",
                        "rule": "scaling_sanity",
                        "witness": {"prime": prime, "k": k, "value": repr(raw)},
                        "detail": "non-exact output on scaling family",
                    }
                )
                break
            cur = _to_fraction(raw)
            if prev is not None and cur <= prev:
                symmetric_ok = False
                violations.append(
                    {
                        "track": "A",
                        "rule": "scaling_sanity",
                        "witness": {
                            "prime": prime,
                            "k": k,
                            "prev": str(prev),
                            "cur": str(cur),
                        },
                        "detail": "F(1, p^k - 1, p^k) must strictly increase with k",
                    }
                )
                break
            prev = cur

    return {
        "track_a_symmetric": symmetric_ok and len(violations) == 0,
        "violations": violations,
    }


def _mode_contract_exact(tensor: np.ndarray, matrix: np.ndarray, axis: int) -> np.ndarray:
    """Contract ``tensor`` along ``axis`` with 2D exact ``Fraction`` matrix ``matrix``."""
    moved = np.moveaxis(tensor, axis, 0)
    in_dim = moved.shape[0]
    rest_shape = moved.shape[1:]
    flat = moved.reshape(in_dim, -1)
    out_dim = matrix.shape[0]
    result = np.full((out_dim, flat.shape[1]), Fraction(0), dtype=object)
    for i in range(out_dim):
        for j in range(flat.shape[1]):
            acc = Fraction(0)
            for k in range(in_dim):
                acc += _to_fraction(matrix[i, k]) * _to_fraction(flat[k, j])
            result[i, j] = acc
    return np.moveaxis(result.reshape((out_dim,) + rest_shape), 0, axis)


def _exact_mod_2q_residual(diff_val: Fraction, modulus: int) -> Fraction:
    quotient = diff_val / modulus
    nearest_int = round(quotient)
    return abs(diff_val - Fraction(nearest_int * modulus))


def check_track_b_invariants() -> dict[str, Any]:
    """Dynamically verify Track B spectral axioms and exact dyadic error bounds."""
    axiom_violations: list[dict[str, Any]] = []
    bound_violations: list[dict[str, Any]] = []

    # 1. phi_S(0) == 0
    zero_cases = [
        ("scalar_0", np.array(Fraction(0), dtype=object)),
        ("matrix_0", np.full((2, 3), Fraction(0), dtype=object)),
        ("tensor3_0", np.full((2, 2, 2), Fraction(0), dtype=object)),
    ]
    for name, tensor in zero_cases:
        try:
            val = spectral_functional(tensor)
        except Exception as exc:
            axiom_violations.append(
                {
                    "track": "B",
                    "rule": "phi_zero",
                    "witness": {"case": name},
                    "detail": f"{type(exc).__name__}: {exc}",
                }
            )
            continue
        if val != 0:
            axiom_violations.append(
                {
                    "track": "B",
                    "rule": "phi_zero",
                    "witness": {"case": name, "value": repr(val)},
                    "detail": "phi_S(0) must be 0",
                }
            )

    # 2. phi_S(nonzero simple tensor) == 1
    u = np.array([Fraction(1), Fraction(2)], dtype=object)
    v = np.array([Fraction(3), Fraction(-1), Fraction(2)], dtype=object)
    w = np.array([Fraction(2), Fraction(5)], dtype=object)
    simple_2d = np.multiply.outer(u, v)
    simple_3d = np.multiply.outer(simple_2d, w)
    simple_cases = [
        ("scalar_1", np.array(Fraction(7, 3), dtype=object)),
        ("simple_2d", simple_2d),
        ("simple_3d", simple_3d),
    ]
    for name, tensor in simple_cases:
        try:
            val = spectral_functional(tensor)
        except Exception as exc:
            axiom_violations.append(
                {
                    "track": "B",
                    "rule": "phi_simple",
                    "witness": {"case": name},
                    "detail": f"{type(exc).__name__}: {exc}",
                }
            )
            continue
        if val != 1:
            axiom_violations.append(
                {
                    "track": "B",
                    "rule": "phi_simple",
                    "witness": {"case": name, "value": repr(val)},
                    "detail": "phi_S(nonzero simple tensor) must be 1",
                }
            )

    # 3. Submultiplicativity under tensor products (outer and Kronecker)
    eye2 = np.array(
        [[Fraction(1), Fraction(0)], [Fraction(0), Fraction(1)]],
        dtype=object,
    )
    copy3 = np.full((2, 2, 2), Fraction(0), dtype=object)
    copy3[(0, 0, 0)] = Fraction(1)
    copy3[(1, 1, 1)] = Fraction(1)
    product_pairs = [
        ("simple_x_eye2", simple_2d, eye2),
        ("eye2_x_eye2", eye2, eye2),
        ("simple_x_copy3", simple_2d, copy3),
    ]
    for name, left, right in product_pairs:
        try:
            phi_l = spectral_functional(left)
            phi_r = spectral_functional(right)
            phi_outer = spectral_functional(np.multiply.outer(left, right))
            if phi_outer > phi_l * phi_r:
                axiom_violations.append(
                    {
                        "track": "B",
                        "rule": "submultiplicative_outer",
                        "witness": {
                            "pair": name,
                            "phi_left": phi_l,
                            "phi_right": phi_r,
                            "phi_outer": phi_outer,
                        },
                        "detail": "phi_S(A outer B) > phi_S(A) * phi_S(B)",
                    }
                )
            if left.ndim == right.ndim:
                phi_kron = spectral_functional(np.kron(left, right))
                if phi_kron > phi_l * phi_r:
                    axiom_violations.append(
                        {
                            "track": "B",
                            "rule": "submultiplicative_kron",
                            "witness": {
                                "pair": name,
                                "phi_left": phi_l,
                                "phi_right": phi_r,
                                "phi_kron": phi_kron,
                            },
                            "detail": "phi_S(A kron B) > phi_S(A) * phi_S(B)",
                        }
                    )
        except Exception as exc:
            axiom_violations.append(
                {
                    "track": "B",
                    "rule": "submultiplicative",
                    "witness": {"pair": name},
                    "detail": f"{type(exc).__name__}: {exc}",
                }
            )

    # 4. Monotonicity under random seeded linear restrictions
    rng = random.Random(_SEED)
    base_tensor = np.array(
        [
            [
                [Fraction(rng.randint(-2, 3)) for _ in range(2)]
                for _ in range(2)
            ]
            for _ in range(2)
        ],
        dtype=object,
    )
    try:
        phi_base = spectral_functional(base_tensor)
        for trial in range(5):
            restricted = base_tensor
            for axis in range(base_tensor.ndim):
                in_dim = restricted.shape[axis]
                out_dim = rng.choice([1, 2])
                mat = np.array(
                    [
                        [Fraction(rng.randint(-2, 2)) for _ in range(in_dim)]
                        for _ in range(out_dim)
                    ],
                    dtype=object,
                )
                restricted = _mode_contract_exact(restricted, mat, axis)
            phi_res = spectral_functional(restricted)
            if phi_res > phi_base:
                axiom_violations.append(
                    {
                        "track": "B",
                        "rule": "linear_restriction_monotone",
                        "witness": {
                            "trial": trial,
                            "phi_base": phi_base,
                            "phi_restricted": phi_res,
                        },
                        "detail": "linear restriction increased phi_S",
                    }
                )
    except Exception as exc:
        axiom_violations.append(
            {
                "track": "B",
                "rule": "linear_restriction_monotone",
                "witness": {},
                "detail": f"{type(exc).__name__}: {exc}",
            }
        )

    # 5. Exact verification of claimed Euclidean and 2^q-divisible error bounds
    test_geometries = [
        {
            "id": "equilateral_triangle",
            "points": [
                {"label": "A", "x": 0, "y": 0},
                {"label": "B", "x": 1, "y": 0},
                {"label": "C", "x": "1/2", "y": "sqrt(3)/2"},
            ],
        },
        {
            "id": "unit_square",
            "points": [(0, 0), (1, 0), (1, 1), (0, 1)],
        },
        {
            "id": "collinear",
            "points": [(0, 0), (1, 0), (2, 0)],
        },
    ]
    test_params = [
        (1, Fraction(1, 2), 1),
        (2, Fraction(1, 8), 3),
        (3, Fraction(1, 64), 4),
    ]

    for geom in test_geometries:
        for n, eps, q in test_params:
            witness = {"geometry": geom["id"], "n": n, "eps": str(eps), "q": q}
            try:
                built = construct_dyadic_approximation(geom, n, eps, q)
                target_flat = [_to_fraction(v) for v in built.target_tensor.ravel().tolist()]
                approx_flat = [_to_fraction(v) for v in built.approx_tensor.ravel().tolist()]
                if len(target_flat) != len(approx_flat):
                    raise ValueError("target_tensor and approx_tensor sizes differ")

                diffs = [t - a for t, a in zip(target_flat, approx_flat)]
                target_norm_sq = sum((t * t for t in target_flat), Fraction(0))
                diff_norm_sq = sum((d * d for d in diffs), Fraction(0))
                recomputed_rel_l2_sq = (
                    Fraction(0) if target_norm_sq == 0 else diff_norm_sq / target_norm_sq
                )

                modulus = 1 << q
                recomputed_mod_res = max(
                    (_exact_mod_2q_residual(d, modulus) for d in diffs),
                    default=Fraction(0),
                )

                if recomputed_rel_l2_sq != built.rel_l2_error_sq:
                    bound_violations.append(
                        {
                            "track": "B",
                            "rule": "euclidean_bound_mismatch",
                            "witness": {
                                **witness,
                                "claimed": str(built.rel_l2_error_sq),
                                "recomputed": str(recomputed_rel_l2_sq),
                            },
                            "detail": "claimed rel_l2_error_sq does not match exact recomputation",
                        }
                    )
                if recomputed_rel_l2_sq > eps * eps or not built.euclidean_satisfied:
                    bound_violations.append(
                        {
                            "track": "B",
                            "rule": "euclidean_bound_exceeded",
                            "witness": {
                                **witness,
                                "rel_l2_error_sq": str(recomputed_rel_l2_sq),
                                "eps_sq": str(eps * eps),
                            },
                            "detail": "Euclidean error bound not satisfied",
                        }
                    )
                if recomputed_mod_res != built.mod_2q_max_residual:
                    bound_violations.append(
                        {
                            "track": "B",
                            "rule": "two_adic_bound_mismatch",
                            "witness": {
                                **witness,
                                "claimed": str(built.mod_2q_max_residual),
                                "recomputed": str(recomputed_mod_res),
                            },
                            "detail": "claimed mod_2q_max_residual does not match exact recomputation",
                        }
                    )
                if recomputed_mod_res != 0 or not built.two_adic_satisfied:
                    bound_violations.append(
                        {
                            "track": "B",
                            "rule": "two_adic_bound_exceeded",
                            "witness": {
                                **witness,
                                "mod_2q_max_residual": str(recomputed_mod_res),
                            },
                            "detail": "2^q-divisible error bound not satisfied",
                        }
                    )
                if not built.simultaneous_satisfied:
                    bound_violations.append(
                        {
                            "track": "B",
                            "rule": "simultaneous_bound_not_satisfied",
                            "witness": witness,
                            "detail": "simultaneous_satisfied flag is False",
                        }
                    )
            except Exception as exc:
                bound_violations.append(
                    {
                        "track": "B",
                        "rule": "construction_verification_error",
                        "witness": witness,
                        "detail": f"{type(exc).__name__}: {exc}",
                    }
                )

    return {
        "track_b_axioms_verified": len(axiom_violations) == 0,
        "track_b_error_bounds_exact": len(bound_violations) == 0,
        "axiom_violations": axiom_violations,
        "bound_violations": bound_violations,
    }


def check_invariants(project_root: Path | None = None) -> dict[str, Any]:
    """Run full AST anti-cheat audit, dynamic invariant checks, and falsification probes."""
    ast_report = audit_research_ast(project_root)
    track_a_report = check_track_a_invariants()
    track_b_report = check_track_b_invariants()

    falsification_a = search_track_a_counterexamples(shadow_functional)
    falsification_b = search_track_b_counterexamples(
        spectral_functional,
        construct_dyadic_approximation,
    )
    counterexamples = (
        list(falsification_a.get("counterexamples", []))
        + list(falsification_b.get("counterexamples", []))
    )

    constraints = {
        "ast_clean": bool(ast_report["ast_clean"]),
        "track_a_symmetric": bool(track_a_report["track_a_symmetric"]),
        "track_a_non_circular": bool(ast_report["track_a_non_circular"]),
        "track_b_axioms_verified": bool(track_b_report["track_b_axioms_verified"]),
        "track_b_error_bounds_exact": bool(track_b_report["track_b_error_bounds_exact"]),
        "no_counterexample_violation": len(counterexamples) == 0,
    }
    passed = all(constraints.values())

    violations = (
        list(ast_report["violations"])
        + list(track_a_report["violations"])
        + list(track_b_report["axiom_violations"])
        + list(track_b_report["bound_violations"])
        + counterexamples
    )

    return {
        "passed": passed,
        "constraints": constraints,
        "violations": violations,
        "details": {
            "files_checked": ast_report["files_checked"],
            "falsification_probes": {
                "track_a": falsification_a.get("probes", 0),
                "track_b": falsification_b.get("probes", 0),
            },
        },
    }


def main() -> int:
    report = check_invariants()
    print(json.dumps(report, indent=2))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
