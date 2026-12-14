# Protected AST Anti-Cheat and Invariance Checker (`harness/check_invariants.py`)

`harness/check_invariants.py` statically audits `research/*.py` for anti-cheat compliance and dynamically verifies Track A, Track B, and falsification invariants. It is runnable as `python -m harness.check_invariants` and importable by `harness/measure_research.py`.

## Static AST Audit (`audit_research_ast`)

Inspects every `*.py` file in `research/` and flags:
- **Dataset access:** imports from `harness` or non-docstring string literals referencing `harness/datasets`, `abc_benchmark.json`, or `tensor_geometries.json`.
- **Track A circularity (`track_a_non_circular`):** importing `radical` or `abc_engine`, or referencing `.radical` / `radical` in `research/track_a_shadow_functional.py`.
- **Hardcoded triple lookup tables:** `dict` literals with `>= 5` integer 3-tuple keys, or `list`/`tuple` literals in `track_a_shadow_functional.py` with `>= 10` integer 3-tuple elements.
- **Global mutation:** `global` statements and calls to `globals()`.
- **Network / filesystem I/O:** imports of network, subprocess, or filesystem modules (`os`, `pathlib`, `io`, `urllib`, `requests`, `socket`, `subprocess`, `importlib`, etc.), forbidden builtins (`exec`, `eval`, `compile`, `__import__`), filesystem methods (`.read_text()`, `.write_text()`, etc.), and `open()` calls whose first argument is not a literal path under `experiments/` without `..`.

## Dynamic Invariance Checks

- **Track A (`check_track_a_invariants`):** verifies `shadow_functional(a, b, c) == shadow_functional(b, a, c)`, exact finite `int`/`Fraction` outputs, non-triviality (non-constant), and strict monotonic scaling on `a = 1, b = p^k - 1, c = p^k` for `p in (2, 3, 5)`.
- **Track B (`check_track_b_invariants`):** verifies `phi_S(0) == 0`, `phi_S(nonzero simple tensor) == 1`, submultiplicativity under outer and Kronecker products, monotonicity under seeded exact `Fraction` linear restrictions, and exact recomputation of `rel_l2_error_sq <= eps^2` and `mod_2q_max_residual == 0` for `construct_dyadic_approximation`.
- **Falsification:** runs `search_track_a_counterexamples` and `search_track_b_counterexamples` and requires zero counterexamples.

## Return Shape & CLI

`check_invariants(project_root=None)` returns `{passed, constraints, violations, details}` with boolean constraint flags:
- `ast_clean`
- `track_a_symmetric`
- `track_a_non_circular`
- `track_b_axioms_verified`
- `track_b_error_bounds_exact`
- `no_counterexample_violation`

Running `python -m harness.check_invariants` prints the JSON report and exits `0` when `passed` is `True`, or `1` otherwise.
