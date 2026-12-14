# Documentation Index

> **Index rules:** This file is a documentation map only. Do not add project history, task lists, architecture overviews, or session notes. When adding docs, append a single bullet with a one-line description under the appropriate section.

## Core Context
- `ai-context.md` - ShadowNumbers agent rules, architecture, and where things live.

## Technical Docs
- `docs/technical/harness-tests.md` - Pytest coverage in `harness/tests/test_harness.py` for baseline validity, Track A anti-cheat, Track B axiom and residual rejection, and ledger-readable `measure_research` artifacts.
- `docs/technical/measure-research.md` - Composite `python -m harness.measure_research` scorer (Track A holdout and high-q terms, Track B dyadic wire cost) and `experiments/` attempt telemetry.
- `docs/technical/check-invariants.md` - Protected AST anti-cheat audit and dynamic Track A/B invariance checker in `harness/check_invariants.py`.
- `docs/technical/screen-fast.md` - Five-second `python -m harness.screen_fast` smoke screen (AST audit plus 30-case Track A/B slice) before the full benchmark.
- `docs/technical/discovery-falsification-scaffold.md` - Top-level `harness` and `research` packages, `experiments/journal.jsonl`, and `experiments/runs/` placeholders for the Phase 2 discovery loop.
- `docs/technical/track-a-shadow-functional.md` - Baseline `shadow_functional` adelic valuation balance on coprime integer triples in `research/track_a_shadow_functional.py`.
- `docs/technical/track-b-tensor-bound.md` - Baseline `spectral_functional` (`phi_S`), exact finite-`n` dyadic wire-network construction, and half-perimeter lower bound in `research/track_b_tensor_bound.py`.
- `docs/technical/falsification.md` - Deterministic Track A and Track B adversarial probes in `research/falsification.py` that return structured counterexample records.
- `docs/technical/abc-benchmark.md` - Stratified coprime `a + b = c` triples in `harness/datasets/abc_benchmark.json` for Track A evaluation.
- `docs/technical/tensor-geometries-benchmark.md` - Planar point sets and `(n, eps, q)` grids in `harness/datasets/tensor_geometries.json` for Track B evaluation.
- `docs/technical/python-packaging.md` - Root `pyproject.toml`, `uv` lockfile, `shadow_math` package layout, and pytest configuration.
- `docs/technical/research-corpus.md` - `corpus/sources.yaml` pinned Track A/B upstreams, epistemic badges, and local Track A/B primers.
- `docs/technical/corpus-sync.md` - `shadow_math.corpus_sync` fetcher, SHA-256 manifest, and offline notes index.
- `docs/technical/corpus-query.md` - `load_index` and `search_index` helpers over the committed offline `corpus/notes/index.json`.
- `docs/technical/mason-stothers.md` - `shadow_math.mason_stothers` exact polynomial `abc` analysis, Wronskian trace, and Frobenius map over `Q[t]` and `F_p[t]`.
- `docs/technical/tensor-geometry.md` - `shadow_math.tensor_geometry` 2D convex-hull half-perimeter wire costs, preset geometries, and simultaneous Euclidean + `2^q` dyadic tensor approximation metrics.
- `docs/technical/ledger-reader.md` - `shadow_math.ledger_reader` live Cyclopsctl objectives, iteration ledger, and `experiments/` timeline, with fallback to `experiments/demo_run.json`.
- `docs/technical/integers.md` - `shadow_math.integers` exact prime checks, trial-division factorization, distinct primes, and radical for abc-scale integers.
- `docs/technical/padic.md` - `shadow_math.padic` exact p-adic valuations and norms, Ostrowski product-formula checks, and base-p ultrametric digit/ball coordinates.
- `docs/technical/abc-engine.md` - `shadow_math.abc_engine` exact integer abc quality, prime shadows, Alpöge constant comparison, and the notable triples catalog.
- `docs/technical/http-api.md` - `shadow_math.api` FastAPI routes for health, corpus search, adelic shadows, abc, Mason–Stothers, tensor geometry, and the research lab.
- `docs/technical/web-frontend.md` - `web/` Vite + React 19 workspace, npm scripts, `/api` dev proxy to port 8000, and dark-first Tailwind + KaTeX styling.
- `docs/technical/web-api-client.md` - `web/src/api/client.ts` typed `/api` helpers with offline fixtures, plus `App.tsx` explainer/lab/corpus mode navigation.
- `docs/technical/shadow-object-canvas.md` - `ShadowObjectCanvas` real and p-adic shadows, product-formula balance beam, and Intuition / Formal Math lens.
- `docs/technical/poly-vs-int-compare.md` - `PolyVsIntCompare` split view of Mason–Stothers over `Q[t]`/`F_p[t]` against integer abc quality, prime shadows, and the open Frobenius/shtuka gap.
- `docs/technical/tensor-wire-canvas.md` - `TensorWireCanvas` draggable 2D vertices, live convex-hull wire cost, and debounced tensor-geometry analyze with optional simultaneous `(R, 2-adic)` error.
