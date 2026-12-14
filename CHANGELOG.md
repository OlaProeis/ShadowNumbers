# Changelog

Newest entries first. One entry per completed task.

## Unreleased

### Task 10 — Add harness unit tests for baselines, anti-cheat, axiom violations, and ledger telemetry
- Added `harness/tests/test_harness.py` to check that baselines pass `check_invariants`, `screen_fast`, and `measure_research` deterministically, that Track A cheats and Track B axiom or `2^q` residual failures set the matching flags and `valid == False`, and that attempt JSON is readable by `ledger_reader`.

### Task 9 — Implement protected composite research scorer and experiment telemetry writer
- Added `harness/measure_research.py` (`python -m harness.measure_research`) to score Track A and Track B on the full benchmarks, require every `check_invariants` flag for `valid`, and write `experiments/runs/attempt-<timestamp>.json` plus a line in `experiments/journal.jsonl`.

### Task 8 — Implement fast 5-second research sanity screen
- Added `harness/screen_fast.py` (`python -m harness.screen_fast`) to run `audit_research_ast`, evaluate Track A and Track B on a deterministic 30-case smoke slice from the benchmark datasets, and exit non-zero with a concise stderr diagnostic if checks fail or wall time reaches five seconds.

### Task 7 — Implement protected AST anti-cheat and mathematical invariance checker
- Added `harness/check_invariants.py` (`python -m harness.check_invariants`) to statically audit `research/*.py` for anti-cheat violations and dynamically verify Track A, Track B, and falsification invariants, returning structured constraint flags and exiting non-zero on failure.

### Task 6 — Implement adversarial counterexample search helpers
- Added `research/falsification.py` with deterministic `search_track_a_counterexamples` and `search_track_b_counterexamples`, which probe candidate invariants and return structured counterexample records without reading benchmark datasets.

### Task 5 — Implement honest baseline Track B tensor bound and dyadic construction
- Added `research/track_b_tensor_bound.py` with exact max-flattening-rank `spectral_functional` (`phi_S`), exact `Fraction` finite-`n` dyadic wire-network builder `construct_dyadic_approximation`, and `lower_bound` (`Delta(I) * n`).

### Task 4 — Implement honest baseline Track A shadow functional
- Added `research/track_a_shadow_functional.py` with exact symmetric `shadow_functional(a, b, c)` (prime-weighted \(p\)-adic mass of \(c\) plus a bounded exponent term in \(a\) and \(b\)), without radical, datasets, or triple lookup tables.

### Task 3 — Create planar arithmetic tensor geometry benchmark dataset
- Added `harness/datasets/tensor_geometries.json` with six planar families (`K_3`, acute and obtuse asymmetric triangles, `K_4`, regular pentagon, collinear degenerate), exact coordinates, reference `Delta(I)`, and thirty `(n, eps, q)` cases.

### Task 2 — Create stratified coprime abc benchmark dataset
- Added `harness/datasets/abc_benchmark.json` with 1121 coprime positive triples `a + b = c` (`a ≤ b`) in `famous_high_q`, `parametric_families`, `random_stratified` (seed `20261214`, through `10^18`), and `holdout_adversarial` (seed `91011407`).

### Task 1 — Scaffold harness, research, and experiments package directories
- Added top-level `harness/` and `research/` package markers, an empty `experiments/journal.jsonl`, and `experiments/runs/.gitkeep` for Phase 2 discovery and falsification telemetry.

### Task 14 — Build TensorWireCanvas interactive 2D geometry view and component tests
- Added `web/src/components/TensorWireCanvas.tsx` for draggable vertices, local convex-hull wire cost, presets (`regular_polygon` with `k=5`), and a debounced `POST /api/tensor-geometry/analyze` that sends dyadic `eps`, `q`, `target`, and `approx` together, with Vitest coverage in `web/src/__tests__/TensorWireCanvas.test.tsx`.

### Task 13 — Build PolyVsIntCompare explainer view
- Added `web/src/components/PolyVsIntCompare.tsx`, a split view of Mason–Stothers (`POST /api/mason-stothers`, including characteristic-`p` vanishing derivatives) against integer abc quality, prime shadows, notable triples, and the power-of-two family (`GET /api/abc`, `GET /api/abc/notable`), with copy on the open Frobenius/shtuka gap over `Spec(Z)`.

### Task 12 — Build ShadowObjectCanvas explainer view and component tests
- Added `web/src/components/ShadowObjectCanvas.tsx` for real and p-adic shadows, preset and notable-abc inputs, a product-formula balance beam that refetches `/api/shadows` after client-side multiply/divide by `p`, and an Intuition / Formal Math KaTeX lens, with Vitest coverage in `web/src/__tests__/ShadowObjectCanvas.test.tsx`.

### Task 11 — Implement typed API client with offline fallback and App mode switcher
- Added `web/src/api/client.ts` with typed helpers for all Phase 2 `/api` routes, `ApiClientError` mapping for 422 `{detail}`, and deterministic offline fixtures when health or network fails; added `web/src/App.tsx` with explainer/lab/corpus navigation and lazy placeholder mounts for the five planned views.

### Task 10 — Scaffold React 19, TypeScript, Vite, Tailwind, KaTeX, and Vitest web app
- Added the `web/` npm workspace (React 19, Vite 7, Tailwind 4, KaTeX, Recharts, Vitest/jsdom) with `/api` proxy to `127.0.0.1:8000`, a dark-first studio shell in `main.tsx`/`index.css`, and `npm test` / `npm run build` scripts.

### Task 9 — Implement FastAPI backend routes and TestClient test suite
- Added `shadow_math.api` (`app`) with Pydantic v2 routes for health, corpus search, adelic shadows, integer abc, Mason–Stothers, tensor geometry, and the research lab, plus Vite dev CORS and `backend/tests/test_api.py` TestClient coverage including 422 paths.

### Task 18 — Add offline corpus index loader and search helpers
- Added `shadow_math.corpus_sync.load_index` and `search_index` for offline reads of `corpus/notes/index.json` with case-insensitive substring search, optional Track A/B filter, and deterministic field-priority ranking; covered by `backend/tests/test_corpus_query.py`.

### Task 5 — Implement integer abc engine and notable triples catalog
- Added `shadow_math.abc_engine` with exact `analyze_abc` quality and prime shadows, Alpöge `AbcInequalityRationals` constant comparison (corpus index, raw Lean, then embedded fallback), and a catalog of Reyssat, de Weger, Nitaj, and power-of-two family triples.

### Task 4 — Implement exact p-adic valuations, ultrametric trees, and Ostrowski product formula
- Added `shadow_math.padic` with exact `padic_valuation`, `padic_norm`, and `adelic_shadows` (Ostrowski product formula and base-p ultrametric digit/ball coordinates), reusing `shadow_math.integers` for primes and factorization.

### Task 17 — Implement shared exact integer prime and factorization utilities
- Added `shadow_math.integers` with deterministic trial-division `is_prime`, `prime_factors`, `distinct_prime_factors`, and `radical`, plus `backend/tests/test_integers.py` including Reyssat-scale radical checks.

### Task 8 — Implement Cyclopsctl Research Lab ledger reader and demo run fixture
- Added `shadow_math.ledger_reader.read_lab` to normalize Cyclopsctl objectives, the iteration ledger, and `experiments/` records into a summary and attempt timeline, falling back to `experiments/demo_run.json` when live attempts are unavailable.

### Task 7 — Implement planar arithmetic tensor geometry engine
- Added `shadow_math.tensor_geometry` with Andrew's monotone chain 2D convex hull, half-perimeter wire costs `Delta(I) * log2(d_I)`, preset planar geometries (equilateral triangle, unit square, regular `k`-gon, collinear), and simultaneous Euclidean + `mod 2^q` dyadic tensor approximation metrics.

### Task 6 — Implement Mason–Stothers polynomial abc and Frobenius map module
- Added `shadow_math.mason_stothers` for exact `sympy` polynomial `abc` analysis over `QQ[t]` and `GF(p)[t]`, including Wronskian step-by-step verification and `frobenius_map` / `frobenius_triple` helpers.

### Task 3 — Implement reproducible corpus_sync fetcher, manifest, and offline index builder
- Added `shadow_math.corpus_sync` (`--offline`) to download pinned sources into `corpus/raw/`, record SHA-256 provenance in `corpus/manifest.json`, and build `corpus/notes/index.json` with epistemic status for upstream extracts and local primers.

### Task 2 — Author pinned research sources catalog and Track A/B structured primers
- Added `corpus/sources.yaml` with six pinned Track A/B upstreams plus `local_notes`, and structured `corpus/notes/track_a_primer.md` and `track_b_primer.md` with explicit epistemic status badges.

### Task 1 — Scaffold Python project configuration and shadow_math package
- Added root `pyproject.toml`, `uv.lock`, and `backend/shadow_math` with version metadata; configured setuptools discovery from `backend/` and pytest (`pythonpath`, doctests, `backend` testpaths) so the suite runs from the repo root before feature tests exist.