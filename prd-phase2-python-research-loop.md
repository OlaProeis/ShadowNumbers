# PRD — Phase 2: Python Exact-Arithmetic Discovery & Falsification Loop

## Overview

Run Cyclopsctl's upgraded **scored iteration engine** (`domain = "research"`) to explore computable, falsifiable mathematical hypotheses across **both research tracks** using exact Python/SymPy arithmetic, strict anti-cheat guards, and persistent experiment logging wired directly into Phase 1’s **Research Lab** visualizer.

Rather than asking an agent for open-ended prose proofs (which cannot be scored reliably), this loop targets **two concrete computational discovery benchmarks** with exact mathematical validity constraints:

- **Track A — Computable "Shadow / Shtuka" Functionals over \(\mathbb{Z}\):** Design and refine novel computable invariants \(F(a, b, c)\) on coprime integer triples \(a + b = c\) — inspired by Rubinstein’s detective clues (lattice determinant degrees across places, Arakelov norms, finite-difference / pseudo-derivative operators on \(\mathbb{Z}\), \(p\)-adic Mahler expansions, and Ostrowski balance functionals) — that sharply bound or explain `abc` quality / radical tension *without* lookup tables, fitted magic constants, or circularly computing \(\operatorname{rad}(abc)\) directly.
- **Track B — Finite-\(n\) Arithmetic Tensor Geometry Bounds & Constructions:** Computationally discover sharper finite-\(n\) lower bounds, explicit spectral functionals \(\varphi_S\), and near-optimal dyadic wire-network approximations for small planar point sets (unit equilateral triangle \(K_3\), regular square \(K_4\), asymmetric triples) under simultaneous Euclidean (\(\varepsilon\)) and \(2\)-adic (\(2^q\)) errors, illuminated by OpenAI’s `openai/math` preprint.

Every single attempt — winning, losing, or falsified by a counterexample — writes a structured report into `experiments/runs/` (preserved across tree restores!), so the Phase 1 visualizer shows the full scientific search tree live.

**Prerequisites:**
- Phase 1 (`prd-phase1-corpus-and-visualizer.md`) is implemented and passing.
- Cyclopsctl includes `docs/prd-iteration-v2.md` and `docs/prd-iteration-research.md` (`protected_paths`, `preserve_paths`, `constraints`/`valid`, `pivot_after`, `domain = "research"`).

---

## Tech stack & layout

Extends the Phase 1 Python package under `ShadowNumbers/`:

```
ShadowNumbers/
├── harness/                                  # PROTECTED (immutable during iteration attempts)
│   ├── __init__.py
│   ├── check_invariants.py                   # Anti-cheat AST audit, exact-arithmetic & invariance checks
│   ├── screen_fast.py                        # Fast 5-second sanity screen before full benchmark
│   ├── measure_research.py                   # Deterministic scorer emitting {score, valid, constraints, parts, log}
│   ├── datasets/
│   │   ├── abc_benchmark.json                # Stratified coprime abc triples: high-q, random, parametric, adversarial holdout
│   │   └── tensor_geometries.json            # Planar point sets & (n, eps, q) test cases
│   └── tests/
│       └── test_harness.py                   # Unit tests verifying the harness rejects cheats & invalid candidates
├── research/                                 # MUTABLE workspace where iteration agents propose hypotheses
│   ├── __init__.py
│   ├── track_a_shadow_functional.py          # Candidate computable shadow / lattice / pseudo-derivative functional
│   ├── track_b_tensor_bound.py               # Candidate planar spectral functional / finite-n dyadic construction
│   └── falsification.py                      # Agent-authored adversarial counterexample search helpers
└── experiments/                              # PRESERVED across restores (never deleted by restore_winning_tree)
    ├── journal.jsonl                         # Append-only lab notebook of every attempt's findings & counterexamples
    └── runs/                                 # Per-attempt detailed JSON telemetry read by the Phase 1 visualizer
```

---

## Scaffold scope (built once before iteration begins)

The scaffold tasks build the **protected verification harness**, the **stratified benchmark datasets**, and **simple honest baseline implementations** in `research/`:

1. **Protected datasets (`harness/datasets/`):**
   - `abc_benchmark.json`: at least 400 coprime positive integer triples \(a + b = c\) partitioned into:
     - `famous_high_q` (Reyssat, de Weger, Nitaj, etc. — known extreme quality triples),
     - `parametric_families` (e.g., \(1 + (2^k - 1) = 2^k\), Fermat/Catalan-adjacent powers, Fibonacci/Lucas triples),
     - `random_stratified` (seeded deterministic generator spanning small to \(10^{18}\) integers),
     - `holdout_adversarial` (held out from baseline tuning; evaluated only inside the protected harness to catch overfitting).
   - `tensor_geometries.json`: unit equilateral triangle, obtuse/acute triangles, unit square, regular pentagon, and collinear degenerate cases across exact rational / algebraic coordinates and small \((n, \varepsilon, q)\) grids.
2. **Protected anti-cheat & mathematical-hygiene check (`harness/check_invariants.py`):**
   - AST static inspection on `research/*.py`: forbids reading `harness/datasets/`, forbids importing `radical` / `abc_engine.radical` directly inside the Track A candidate's primary shadow functional (to prevent trivial tautology `F = rad(abc)` — the candidate must derive its invariant from genuine adelic, lattice, polynomial-lifting, or arithmetic-differential structure), forbids hardcoded triple lookup tables, and forbids modifying globals or network/filesystem I/O outside `experiments/`.
   - Exactness & mathematical invariance checks:
     - **Track A invariants:** Symmetry \(F(a, b, c) = F(b, a, c)\); non-triviality (not constant); finite exact output on all valid coprime triples; monotonicity / scaling sanity on \(a = 1, b = p^k - 1\); zero unhandled exceptions or NaNs.
     - **Track B invariants:** Spectral functional \(\varphi_S\) satisfies required axioms from `openai/math` Theorem 1.1 on test tensors: \(\varphi_S(\text{nonzero simple tensor}) = 1\), \(\varphi_S(0) = 0\), submultiplicativity/multiplicativity under tensor products on test pairs, monotonicity under random linear restrictions, and exact verification of any claimed dyadic construction's Euclidean + \(2^q\)-divisible error bounds!
3. **Fast screen (`harness/screen_fast.py`):**
   - Runs Track A & Track B candidates on a small 30-case smoke slice (`< 5` seconds) to reject broken or hopelessly slow hypotheses before paying for the full benchmark.
4. **Protected composite scorer (`harness/measure_research.py`):**
   - Evaluates both tracks deterministically, checks all mathematical constraints, writes a structured per-attempt artifact to `experiments/runs/attempt-<timestamp>.json` and appends a one-line summary to `experiments/journal.jsonl`, and prints one JSON object to stdout:
     ```json
     {
       "score": 42.75,
       "valid": true,
       "constraints": {
         "ast_clean": true,
         "track_a_symmetric": true,
         "track_a_non_circular": true,
         "track_b_axioms_verified": true,
         "track_b_error_bounds_exact": true,
         "no_counterexample_violation": true
       },
       "parts": {
         "track_a_holdout_corr": 0.61,
         "track_a_bound_tightness": 18.4,
         "track_a_high_q_separation": 0.72,
         "track_b_triangle_gap": 14.2,
         "track_b_multi_geom_score": 10.15,
         "counterexamples_discovered": 3
       }
     }
     ```
   - **Composite score (`direction: max`, `0..100`):**
     - 50% Track A: holdout predictive tightness & structural separation of extreme-quality `abc` triples from ordinary triples via genuine non-circular shadow/lattice/differential invariants (penalizing overfitting gap between train and holdout).
     - 50% Track B: provably verified tightness of finite-\(n\) planar wire-cost lower bounds and exact dyadic constructions across `tensor_geometries.json` (approaching the asymptotic \(\Delta(I)\log_2 d\) limit cleanly without violating any spectral axiom).
   - If **any** constraint in `constraints` is `false`, `valid` is `false` (blocking `best` promotion while saving the exact counterexample into `experiments/` and returning full diagnostics to the planner!).
5. **Honest baseline implementations (`research/track_a_shadow_functional.py`, `research/track_b_tensor_bound.py`):**
   - Simple, mathematically valid baselines that pass every constraint and establish a clean non-zero baseline score (`~20–30 / 100`) so the iteration loop has clear room to climb.

---

## Score loop

### Iteration

After the scaffold tasks finish, run Cyclopsctl's scored research loop to iteratively hypothesize, implement, falsify, and improve the Track A shadow functionals and Track B arithmetic tensor geometry bounds. Maximize the composite verified research score over repeated attempts while obeying every mathematical validity constraint.

- **Measure command:** `python -m harness.measure_research`
- **Check command:** `python -m pytest harness/tests/test_harness.py && python -m harness.check_invariants`
- **Screen command:** `python -m harness.screen_fast`
- **Direction:** `max`
- **Target:** `85.0`
- **Max attempts:** `16`
- **Plateau:** `4`
- **Pivot after:** `2`
- **Max failures:** `3`
- **Min delta:** `0.25`
- **Confirm runs:** `1`
- **Check timeout seconds:** `60`
- **Screen timeout seconds:** `30`
- **Domain:** `research`
- **Protected paths:**
  - `harness/**`
  - `backend/**`
  - `web/**`
  - `corpus/**`
- **Preserve paths:**
  - `experiments/**`

### What the planner should explore across attempts

- **Track A directions:**
  - Arakelov / adelic height balances combining archimedean and \(p\)-adic valuations across \(a, b, c\).
  - Buium-style arithmetic derivatives (\(\delta_p(n) = (n - n^p)/p\)) and multi-prime Fermat-quotient invariants as integer analogues of the polynomial derivative in Mason–Stothers.
  - Lattice-of-differentials determinant invariants inspired by Rubinstein’s detective notes on Alpöge’s 41 statements.
  - Cross-prime \(p\)-adic ultrametric clustering / entropy measures on \(a, b, c\) and \(a/c, b/c\).
- **Track B directions:**
  - Explicit submultiplicative planar spectral functionals built from SVD/Schatten norms, slice rank, geometric rank, and \(2\)-adic valuation weights.
  - Exact small-\(n\) dyadic wire-network constructions for the equilateral triangle \(K_3\) and square \(K_4\) verifying simultaneous Euclidean + \(2^q\) error trade-offs.
  - Adversarial counterexample searches (`research/falsification.py`) designed to break candidate functionals and tighten hypotheses.

---

## Explicitly out of scope for Phase 2

- Formal Lean 4 theorem proving (covered in `prd-phase3-lean-verification-loop.md`).
- Modifying the Phase 1 web frontend or protected harness during iteration attempts.
- Using neural networks or black-box ML regression to "predict" `abc` quality (all Track A/B candidates must be explicit, interpretable mathematical/algorithmic constructions audited by `check_invariants.py`).

---

## Testing requirements

- `harness/tests/test_harness.py` must verify:
  - Baseline Track A and Track B implementations pass `check_invariants`, `screen_fast`, and `measure_research` with `valid == True` and deterministic scores across repeated runs.
  - A deliberate tautology/cheat candidate (importing `radical` or reading `harness/datasets/`) is caught and fails `ast_clean` / `track_a_non_circular`.
  - A deliberate Track B candidate that violates tensor-product multiplicativity or reports an inaccurate \(2^q\) residual fails `track_b_axioms_verified` / `track_b_error_bounds_exact` and sets `valid == False`.
  - Every `measure_research` invocation writes a valid JSON artifact under `experiments/runs/` readable by Phase 1’s `ledger_reader.py`.

## Success criteria

1. All scaffold tasks complete and `python -m pytest harness/tests/test_harness.py` passes cleanly.
2. `python -m harness.measure_research` outputs valid JSON with `valid: true`, finite `score`, and writes an experiment record rendered by Phase 1’s Research Lab dashboard.
3. Launching with `cyclopsctl launch --prd prd-phase2-python-research-loop.md --iterate` runs the autonomous research loop, enforces `protected_paths`, preserves every attempt's data in `experiments/`, triggers strategy pivots after `pivot_after` non-improving rounds, and terminates cleanly on `target`, `attempts`, `plateau`, or `operator` stop.
