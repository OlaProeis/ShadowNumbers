# Fast Research Smoke Screen (`harness/screen_fast.py`)

`harness/screen_fast.py` is a lightweight gate before the full protected benchmark. It rejects broken or pathologically slow Track A and Track B candidates in under five seconds. Runnable as `python -m harness.screen_fast`; importable via `screen_fast(project_root=None)` which returns `(passed, message)`.

## What It Runs

1. **AST audit only** — calls `audit_research_ast` from `harness/check_invariants.py` (not the full dynamic `check_invariants` suite or falsification probes).
2. **30-case smoke slice** — deterministic selection from the protected datasets (candidates must not read these files; only the harness does):
   - **15 abc triples:** strata `famous_high_q`, `parametric_families`, `random_stratified`, `holdout_adversarial` with counts `4+4+4+3`; index `(i * 9973 + 42) % len(pool)` within each stratum.
   - **15 tensor cases:** flatten all six geometries × five `test_grid` rows (30 rows), then take every other row (`indices 0, 2, …, 28`).
3. **Candidate execution** on the current `research/` baselines:
   - Track A: `shadow_functional(a, b, c)` with finite exact output and `F(a,b,c) == F(b,a,c)` on each triple.
   - Track B: `construct_dyadic_approximation` plus `spectral_functional` on the target tensor, requiring `simultaneous_satisfied`.

## CLI Behavior

- **Exit 0** — AST clean, Track A non-circular, all smoke cases pass, and total wall time is strictly below `5.0` seconds.
- **Exit 1** — prints one concise diagnostic line to **stderr** (AST failure, smoke exception, symmetry/bound failure, or runtime budget exceeded).

Out of scope for this module: scoring the full abc or tensor benchmarks, writing `experiments/runs/` artifacts, or running falsification search.

## Loop Position

In the Cyclopsctl research loop (`objectives.json`), the screen command runs before `harness/measure_research.py`:

```text
python -m harness.screen_fast   →   python -m harness.measure_research
```

See also `docs/technical/check-invariants.md` for the full invariant checker used by the composite scorer.