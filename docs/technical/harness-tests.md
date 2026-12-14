# Harness Unit Tests (`harness/tests/test_harness.py`)

`harness/tests/test_harness.py` checks that the Phase 2 baselines stay valid, that anti-cheat and Track B bound failures are rejected, and that scorer telemetry is readable by the Phase 1 ledger.

Pytest's configured `testpaths` is `backend/` only. Collect this module by path:

```text
python -m pytest harness/tests/test_harness.py
```

## Cases

1. **Baselines.** `check_invariants` and `screen_fast` pass on the real repo. Two `measure()` calls on a temporary project root return `valid == True` and the same `score`, `parts`, and `constraints`.
2. **Track A cheat.** A temporary `research/track_a_shadow_functional.py` that imports `radical` and mentions `harness/datasets/` fails `audit_research_ast` (`ast_clean` and `track_a_non_circular`). The real `research/` tree is not modified.
3. **Track B rejection.** Monkeypatching `harness.check_invariants.spectral_functional` (inflating rank ≥ 4) and `construct_dyadic_approximation` (claiming `mod_2q_max_residual = 1`) fails `track_b_axioms_verified` and `track_b_error_bounds_exact`. `measure()` then returns `valid == False`.
4. **Ledger telemetry.** Each `measure()` writes `experiments/runs/attempt-*.json`. With a minimal `.cyclopsctl` objectives file and a non-empty iteration ledger in the same temporary root, `shadow_math.ledger_reader.read_lab` returns `source == "live"` and includes those attempts.

Negative cases use a copied `research/` plus `harness/datasets/` under `tmp_path`, or `monkeypatch`, so the committed baselines are unchanged. The full multi-attempt iteration loop is out of scope.
