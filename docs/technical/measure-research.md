# Composite Research Scorer (`harness/measure_research.py`)

`harness/measure_research.py` is the Phase 2 iteration measure. Run it as `python -m harness.measure_research`. It calls `check_invariants`, scores the full abc and tensor benchmarks, writes one attempt under `experiments/`, and prints a single JSON object to stdout:

```json
{"score": 0.0, "valid": true, "constraints": {}, "parts": {}}
```

`valid` is true only when every value in `constraints` is true. An invalid candidate still gets a numeric score, a run file, and a journal line. Counterexamples are the falsification records (`"invariant"` key) taken from `check_invariants` violations; they are not a second search.

## Score (0–100)

**Track A (50).** On `harness/datasets/abc_benchmark.json`, the harness computes abc quality `log(c)/log(rad(abc))` and compares it to `shadow_functional`. Train strata are `famous_high_q`, `parametric_families`, and `random_stratified`. Holdout is `holdout_adversarial`.

- Holdout predictive tightness: Spearman correlation on the holdout, clamped to `[0, 1]` (negative correlation scores 0).
- High-q separation: clamped `(median F on famous_high_q − median F on random_stratified) / (|median famous| + |median random|)`.
- Overfitting gap: `|Spearman_train − Spearman_holdout| / 2`, clamped to `[0, 1]`. It scales the signal down. A flat functional does not earn points for a small gap.

`track_a = 50 * (0.5 * tightness + 0.5 * separation) * (1 − gap)`.

**Track B (50).** Each `(geometry, test_grid)` row in `harness/datasets/tensor_geometries.json` calls `construct_dyadic_approximation`, `lower_bound`, and `spectral_functional` on the approximating tensor. Reference cost is `Delta(I) * n` (`d = 2^n`, so `n = log2(d)`), using the dataset `reference.delta_I` string.

- Tightness is `lower_bound / wire_cost` when the construction is simultaneously verified and the bound does not exceed the cost; otherwise 0.
- Closeness is `1 − |wire_cost − Delta(I)*n| / (Delta(I)*n)` when verified.
- Utilization is `min(1, phi_S(approx) / n)`.

`track_b = 50 * mean(tightness * closeness * utilization^2)`. Squaring utilization stops a rank-2 copy tensor on bond dimension `2^n` from taking the full 50 points while exact error bounds still count.

## Telemetry

Each invocation writes `experiments/runs/attempt-<UTC timestamp>.json` with ledger-reader fields (`n`, `attempt`, `tag` `phase-2`, `score`, `valid`, `constraints`, `parts`, `counterexamples`, `hypothesis`, `strategy`) and appends one JSON object to `experiments/journal.jsonl`. `n` is one plus the number of existing `attempt-*.json` files. Diagnostics live in the artifact, not on stdout.

The research loop runs `python -m harness.screen_fast` before this command. See `docs/technical/check-invariants.md` and `docs/technical/ledger-reader.md`.
