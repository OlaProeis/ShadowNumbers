# ShadowNumbers

An interactive math studio and experimental research harness exploring the idea of **numbers as shadows** — how a single rational number casts coordinated "shadows" across the real number line and every prime \(p\) (\(p\)-adic ultrametric geometry), why that makes the polynomial `abc` theorem easy while integer `abc` remains famously open, and how simultaneous Euclidean + \(2\)-adic approximation connects to planar tensor-network geometry.

Live demo: https://shadow-numbers-beta.vercel.app/

> **Epistemic note:** This repository is an **educational visualizer, exact-arithmetic playground, and automated experiment harness**. It does **not** prove the `abc` conjecture or claim new mathematical theorems. Upstream research references and local notes carry explicit epistemic status badges (`verified`, `classical-theorem`, `unverified-announcement`, `speculative-analogy`).

---

## What's Inside

### 1. Interactive Scientific Studio (`web/` + `backend/shadow_math/`)
A React 19 + TypeScript + Tailwind + KaTeX + Recharts frontend backed by a FastAPI exact-arithmetic engine (`int`, `fractions.Fraction`, and `sympy` — no lossy floats for valuations, radicals, or product checks):

- **Explainer Mode → Shadow object** (`ShadowObjectCanvas`): Inspect any rational \(x = a/b\) alongside its ordinary real size \(|x|_\infty\) and its \(p\)-adic shadows \(|x|_p\) for primes \(p = 2, 3, 5, 7, \dots\). Toggle between **Intuition** and **Formal Math** lenses, click `×p` / `÷p` to shift prime powers live, and watch the **Product Formula Balance Beam** verify Ostrowski's identity \(|x|_\infty \prod_p |x|_p = 1\).
- **Explainer Mode → Poly vs integer** (`PolyVsIntCompare`): Side-by-side comparison of **Mason–Stothers** over \(\mathbb{Q}[t]\) and \(\mathbb{F}_p[t]\) (exact derivatives, Wronskian, and characteristic-\(p\) vanishing derivatives) against **integer `abc` triples** (Reyssat, de Weger, Nitaj, and the \(1 + (2^k - 1) = 2^k\) family).
- **Explainer Mode → Tensor wires** (`TensorWireCanvas`): Interactive 2D canvas with draggable vertices, presets (equilateral triangle, unit square, regular pentagon, collinear), live convex-hull half-perimeter wire costs \(\Delta(I)\log_2 d_I\), and simultaneous Euclidean (\(\varepsilon\)) + \(2\)-adic (\(\bmod 2^q\)) dyadic approximation metrics.
- **Research Lab Mode** (`ResearchLabDashboard`): Visualizes Cyclopsctl experiment trajectories, validity/constraint flags, counterexamples, and Lean 4 `sorry` burn-down progress (reads live `.cyclopsctl/` + `experiments/` telemetry or falls back cleanly to `experiments/demo_run.json`).
- **Corpus Browser** (`CorpusBrowser`): Offline searchable index of pinned Track A (`abc` / adelic shadows) and Track B (arithmetic tensor geometry) sources and primers with epistemic status filters.

### 2. Python Discovery & Falsification Harness (`harness/` + `research/`)
An anti-cheat benchmark and invariant-checking loop across two tracks:
- **Track A (`research/track_a_shadow_functional.py`):** Non-circular, symmetric shadow functionals evaluated on `harness/datasets/abc_benchmark.json` (1,121 stratified coprime triples including a holdout adversarial split).
- **Track B (`research/track_b_tensor_bound.py`):** Axiom-checked planar spectral functionals and exact finite-\(n\) dyadic wire-network constructions evaluated on `harness/datasets/tensor_geometries.json`.
- **Protected gates (`harness/`):** AST static anti-cheat audit + dynamic mathematical invariant verification (`check_invariants.py`), 5-second smoke screen (`screen_fast.py`), and deterministic composite scorer (`measure_research.py`).

---

## Quick Start

### Prerequisites
- **Python 3.11+** (recommended: [uv](https://docs.astral.sh/uv/))
- **Node.js 20+** and `npm`

### 1. Install the Python backend
From the repository root:

```bash
# Recommended (creates .venv and installs shadow_math in editable mode)
uv sync --all-groups

# Or with pip
pip install -e .
```

Optional — rebuild the offline corpus index (committed at `corpus/notes/index.json`):

```bash
python -m shadow_math.corpus_sync --offline
```

### 2. Install the web frontend
```bash
cd web
npm install
```

### 3. Run locally (two terminals)

**Terminal 1 — FastAPI backend (port 8000):**
```bash
# Using uv / .venv
.venv/Scripts/uvicorn shadow_math.api:app --reload        # Windows
# or: .venv/bin/uvicorn shadow_math.api:app --reload      # macOS / Linux

# If installed in your active Python environment:
uvicorn shadow_math.api:app --reload
```

**Terminal 2 — Vite dev server (port 5173, proxies `/api` to port 8000):**
```bash
cd web
npm run dev
```

Open **http://localhost:5173** in your browser. *(If the backend isn't running, the UI automatically falls back to deterministic offline fixtures.)*

### Deploy on Vercel

The studio and the FastAPI engine deploy as one project. Connect the GitHub repository and leave the project root as the repository root (not `web/`). `vercel.json` selects the FastAPI preset and builds the frontend with `python scripts/vercel_build.py`, which writes the Vite app into `public/`.

The hosted page calls the same `/api` routes as the local app. Research Lab uses `experiments/demo_run.json` there, because `.cyclopsctl/` is not part of the repository.

---

## Running Tests & Research Harness

### Backend & Frontend tests
```bash
# Backend unit & API tests (from repo root)
python -m pytest backend/tests

# Frontend Vitest suite & production build
cd web
npm test -- --run
npm run build
```

### Phase 2 Research Harness
```bash
# 5-second smoke check + AST anti-cheat audit
python -m harness.screen_fast

# Full static & dynamic mathematical invariant verification
python -m harness.check_invariants

# Deterministic benchmark scoring (writes to experiments/runs/ and experiments/journal.jsonl)
python -m harness.measure_research

# Harness unit tests
python -m pytest harness/tests/test_harness.py
```

---

## Repository Layout

```text
ShadowNumbers/
├── backend/
│   ├── shadow_math/        # Exact p-adic, abc, Mason–Stothers, tensor geometry, corpus & FastAPI app
│   └── tests/              # Pytest unit and FastAPI TestClient suites
├── web/                    # React 19 + TypeScript + Vite + Tailwind + KaTeX + Recharts studio
├── corpus/                 # Pinned sources.yaml, Track A/B primers, and offline notes/index.json
├── research/               # Mutable Track A/B candidates and adversarial falsification helpers
├── harness/                # Protected datasets, AST anti-cheat, invariant checker, and scorer
├── experiments/            # Demo run fixture, attempt telemetry JSON, and journal.jsonl
└── docs/                   # Technical documentation index (docs/index.md)
```
