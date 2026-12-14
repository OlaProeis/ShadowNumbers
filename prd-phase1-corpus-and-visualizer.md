# PRD — Phase 1: Research Corpus, Exact-Arithmetic Engine & Hybrid Interactive Visualizer

## Overview

**ShadowNumbers** is an interactive mathematics research workbench and visual explainer exploring the late-2026 number theory breakthroughs and conjectures around **"numbers as shadows of deeper objects"** — covering both:

1. **Track A — Shadows of \(\mathbb{Z}\) & "Absolute Shtuki":** Levent Alpöge’s December 2026 announcement of 41 Lean 4 statements (`abc`, Vojta, effective Mordell/Roth, Zilber–Pink, ERH, and the unstated candidate notion of *absolute shtuki*), Michael Rubinstein’s detective analysis, Hector Pasten’s "numbers as shadows" analogy, the Ostrowski / adelic product formula (\(\prod_v |x|_v = 1\)), and the function-field vs. integer chasm (Drinfeld shtukas & Mason–Stothers over \(\mathbb{F}_q[t]\) vs. \(\operatorname{Spec}(\mathbb{Z})\)).
2. **Track B — Arithmetic Tensor Geometry:** OpenAI’s December 2026 `openai/math` preprints and Lean formalizations proving lower bounds on planar wire cost (convex-hull half-perimeter of shared tensor indices) under simultaneous Euclidean and \(2\)-adic errors, yielding new proofs of `abc`-adjacent transcendence and period conjectures (including Schanuel’s conjecture).

Phase 1 delivers the **deterministic foundation**: a reproducible local research corpus, an exact-arithmetic Python math engine + FastAPI server, and a **hybrid React web visualizer** serving both curious non-mathematicians (**Explainer Mode**) and live autonomous research inspection (**Research Lab Mode**, wired directly to Cyclopsctl’s experiment ledger and preserved artifacts).

**Why this exists:** The core math feels counterintuitive and opaque in text, yet its geometric ideas (one object casting simultaneous real and \(p\)-adic shadows; polynomial derivatives vs. integer prime scrambling; tensor indices wired across a 2D plane) become remarkably intuitive when interactive — and giving our Phase 2 & Phase 3 research agents a structured corpus and live experiment dashboard turns speculative exploration into something observable and valuable regardless of whether a new theorem is discovered.

---

## Tech stack

- **Backend / Math Engine:** Python 3.11+
  - Exact arithmetic: `fractions.Fraction`, `math`, `sympy`, `numpy` (numerical comparison only; never as sole verifier)
  - API server: `FastAPI` + `uvicorn` + `pydantic` v2
  - Corpus fetcher: `httpx` + `pyyaml` + SHA-256 provenance manifest
  - Testing: `pytest` + `httpx` (async/TestClient)
- **Frontend / Hybrid Visualizer:** TypeScript + React 19 + Vite
  - Styling: Tailwind CSS (dark-first scientific studio aesthetic with high-contrast math typography)
  - Math rendering: KaTeX (`katex`) for crisp inline/display formulas
  - Visualizations: custom HTML5 Canvas 2D / SVG interactive canvases (pan/zoom, draggable points, smooth animated transitions) + Use `recharts` for the Research Lab trajectory and Lean sorry burn-down charts.
  - Frontend testing: `vitest` + `@testing-library/react`
- **Project layout:**
  ```
  ShadowNumbers/
  ├── corpus/
  │   ├── sources.yaml                  # Pinned URLs, git refs, descriptions, license notes
  │   ├── manifest.json                 # Generated SHA-256 provenance & fetch timestamps
  │   ├── raw/                          # Downloaded upstream files (gitignored or cached)
  │   └── notes/                        # Structured Markdown/JSON summaries & cross-index
  ├── backend/
  │   ├── shadow_math/
  │   │   ├── __init__.py
  │   │   ├── corpus_sync.py            # Reproducible fetcher, extractor & index builder
  │   │   ├── padic.py                  # Exact p-adic valuations, ultrametric trees, Ostrowski product formula
  │   │   ├── abc_engine.py             # Integer abc triples, quality q(a,b,c), radical, notable triples catalog
  │   │   ├── mason_stothers.py         # Polynomial abc over Q[t] and F_q[t], formal derivative & Frobenius demo
  │   │   ├── tensor_geometry.py        # Planar convex-hull half-perimeter wire cost & simultaneous (R, 2-adic) error balls
  │   │   ├── ledger_reader.py          # Reads .cyclopsctl/logs/iteration-ledger.jsonl, objectives.json, experiments/
  │   │   └── api.py                    # FastAPI app serving math endpoints, corpus search, and Research Lab telemetry
  │   └── tests/
  │       ├── test_corpus_sync.py
  │       ├── test_padic.py
  │       ├── test_abc_engine.py
  │       ├── test_mason_stothers.py
  │       ├── test_tensor_geometry.py
  │       ├── test_ledger_reader.py
  │       └── test_api.py
  ├── web/
  │   ├── package.json
  │   ├── vite.config.ts
  │   ├── src/
  │   │   ├── App.tsx                   # Top-level mode switch: Explainer Mode | Research Lab Mode | Corpus Browser
  │   │   ├── api/client.ts             # Typed API client + offline fallback sample data
  │   │   ├── components/
  │   │   │   ├── ShadowObjectCanvas.tsx     # Explainer 1: Real + p-adic ultrametric shadows & product-formula balance
  │   │   │   ├── PolyVsIntCompare.tsx       # Explainer 2: Mason-Stothers (F_q[t]) vs Integer abc & Shtuka gap
  │   │   │   ├── TensorWireCanvas.tsx       # Explainer 3: Draggable 2D planar tensor wire cost & R + 2-adic error balls
  │   │   │   ├── ResearchLabDashboard.tsx   # Lab Mode: Score chart, hypothesis tree, constraints, counterexamples, Lean progress
  │   │   │   └── CorpusBrowser.tsx          # Searchable browser for Alpöge 41 statements, openai/math, and classical notes
  │   │   └── __tests__/
  │   │       ├── ShadowObjectCanvas.test.tsx
  │   │       ├── TensorWireCanvas.test.tsx
  │   │       └── ResearchLabDashboard.test.tsx
  ├── experiments/                      # Preserved experiment artifacts populated in Phase 2 & Phase 3 (seeded with demo fixture)
  │   └── demo_run.json
  ├── pyproject.toml
  └── README.md
  ```

---

## Phases

1. **Phase 1: Research Corpus & Reference Mirror** — Pinned source catalog, offline-testable fetcher/extractor, and structured JSON/Markdown index of current Track A & Track B research.
2. **Phase 2: Exact-Arithmetic Math Engine & FastAPI Backend** — All exact number-theoretic, polynomial, and planar tensor-geometry computations plus the Cyclopsctl Research Lab ledger reader and HTTP API. Depends on Phase 1 corpus index.
3. **Phase 3: Hybrid Interactive Visualizer (Web App)** — Explainer Mode (three interactive mathematical canvases), Research Lab Mode (live experiment & Lean progress dashboard), and Corpus Browser wired to the Phase 2 API. Depends on Phase 2 API contracts.

---

## Phase 1: Research Corpus & Reference Mirror

Build `corpus/sources.yaml` and `backend/shadow_math/corpus_sync.py` (with CLI entrypoint `python -m shadow_math.corpus_sync`):

- **Pinned upstream sources in `corpus/sources.yaml`:**
  - Track A (Shadows & Absolute Shtuki):
    - Alpöge's December 2026 41 Lean statements archive (`statements_only.tar.gz`) and Michael Rubinstein's descriptive notes + detective report (`math.uwaterloo.ca/~mrubinst/alpoge_41_statements/`).
    - Curated local structured primers (`corpus/notes/track_a_primer.md`) written accurately with explicit epistemic status badges (`verified`, `unverified-announcement`, `speculative-analogy`, `classical-theorem`) covering: Ostrowski's theorem & the product formula, Drinfeld shtukas over \(\mathbb{F}_q[t]\) vs. the missing Frobenius over \(\operatorname{Spec}(\mathbb{Z})\), Mason–Stothers, and Pasten/Frenkel's shadow-projection analogy.
  - Track B (Arithmetic Tensor Geometry):
    - OpenAI's `github.com/openai/math` repository catalog (`lean/formalization.yaml`, `lean/docs/382.md`, `preprints/Arithmetic-tensor-geometry-December-11-2026/README.md`, `build/main.tex` metadata).
    - Curated local structured primer (`corpus/notes/track_b_primer.md`) explaining planar index placements, convex-hull half-perimeter wire cost, the \(3n/2 - o(n)\) equilateral-triangle bound, and simultaneous Euclidean + \(2\)-adic error stability.
- **Fetcher behavior (`corpus_sync.py`):**
  - Downloads upstream artifacts into `corpus/raw/` with timeouts, polite retries, and SHA-256 checksums recorded in `corpus/manifest.json`.
  - Extracts searchable metadata (for example: statement filenames, theorem names, explicit constants from Alpöge's 41 Lean files; paper titles, formalized vs. unformalized scopes from `openai/math`) into `corpus/notes/index.json`.
  - Supports `--offline` / injected HTTP transport so `pytest` never performs live network requests.
  - Clearly distinguishes **proven/checked facts** from **unverified claims** in every generated summary.

---

## Phase 2: Exact-Arithmetic Math Engine & FastAPI Backend

All number-theoretic calculations must use exact Python `int` and `fractions.Fraction` (never lossy floats for valuations, radicals, or product-formula equality).

### Modules & mathematical contracts

1. **`padic.py` — Adelic shadows & Ostrowski balance:**
   - `padic_valuation(x: Fraction, p: int) -> int | None` (exact \(v_p(x)\), `None` for \(x = 0\)).
   - `padic_norm(x: Fraction, p: int) -> Fraction` (\(|x|_p = p^{-v_p(x)}\)).
   - `adelic_shadows(x: Fraction, primes: list[int] | None = None) -> dict`:
     - Computes exact real shadow \(|x|_\infty\) and every nontrivial \(p\)-adic shadow \(|x|_p\) (plus user-selected primes).
     - Verifies exact product formula \(\prod_v |x|_v == 1\) using exact `Fraction` arithmetic (returns `product_exact: "1/1"`, `product_holds: true`).
     - Returns hierarchical \(p\)-adic ultrametric cluster coordinates (digits in base \(p\), nested ball positions up to depth \(k\)) for direct rendering as fractal/tree shadows in the frontend.
2. **`abc_engine.py` — Integer `abc` & shadow tension:**
   - `radical(n: int) -> int` (exact product of distinct prime factors).
   - `analyze_abc(a: int, b: int) -> dict`: computes \(c = a + b\), \(\gcd(a, b)\), \(\operatorname{rad}(abc)\), exact quality \(q(a, b, c) = \frac{\log c}{\log \operatorname{rad}(abc)}\), prime-shadow breakdown for \(a\), \(b\), \(c\), and Alpöge’s explicit bound comparison (`AbcInequalityRationals.lean` constants for reference).
   - Curated built-in catalog of famous high-quality `abc` triples (Reyssat \(2 + 3^{10}\cdot 109 = 23^5\), de Weger, Nitaj, plus controllable family generators \(1 + (2^k - 1) = 2^k\) etc.).
3. **`mason_stothers.py` — Function-field clarity vs. integer mystery:**
   - Exact polynomial `abc` analyzer over \(\mathbb{Q}[t]\) and \(\mathbb{F}_p[t]\) (using `sympy` exact polynomials): given coprime polynomials \(a(t), b(t)\) with \(c(t) = a(t) + b(t)\), computes exact degrees, square-free radical \(\deg(\operatorname{rad}(abc))\), formal derivatives \(a', b', c'\), Wronskian \(W = a'b - ab'\), and verifies Mason–Stothers \(\max(\deg a, \deg b, \deg c) \le \deg(\operatorname{rad}(abc)) - 1\) step-by-step!
   - Also illustrates the Frobenius map \(f(t) \mapsto f(t)^p\) in \(\mathbb{F}_p[t]\) (showing concretely what exists for polynomials that is missing over \(\mathbb{Z}\)).
4. **`tensor_geometry.py` — Arithmetic Tensor Geometry sandbox:**
   - Given a finite set of labeled 2D points \(S = \{(x_i, y_i)\}\) and shared index subsets \(I \subseteq S\) with alphabet sizes \(d_I\):
     - Computes exact 2D convex hull (`Andrew's monotone chain`) and half-perimeter \(\Delta(I) = \frac{1}{2}\operatorname{perim}(\operatorname{conv}(I))\).
     - Computes wire cost \(w(I) = \Delta(I)\log_2 d_I\) and total shared-index cost \(w(Y)\).
     - Evaluates preset geometries (unit equilateral triangle reproducing the \(3n/2\) asymptotic wire-cost bound, square, regular \(k\)-gon, collinear degeneracy).
     - Computes concrete small-dimension dyadic tensor approximation metrics under simultaneous Euclidean error \(\varepsilon\) and \(2^q\)-divisible error (`rel_l2_error`, `dyadic_precision_bits`, `mod_2q_residual`, and wire-capacity lower bound).
5. **`ledger_reader.py` — Live Cyclopsctl Research Lab bridge:**
   - Reads `.cyclopsctl/tasks/objectives.json`, `.cyclopsctl/logs/iteration-ledger.jsonl`, and any JSON/JSONL experiment records under `experiments/` (with graceful fallback to `experiments/demo_run.json` before Phase 2/3 runs start).
   - Normalizes attempts into a clean timeline: attempt `n`, `score`, `valid`, `constraints`, `parts`, `hypothesis`, `strategy`, `is_best`, `diffstat`, and optional Lean progress (`targets_proved`, `lemmas_proved`, `sorry_count`).
6. **`api.py` — FastAPI routes:**
   - `GET /api/health`
   - `GET /api/corpus` & `GET /api/corpus/search?q=...`
   - `GET /api/shadows?numerator=12&denominator=35&primes=2,3,5,7`
   - `GET /api/abc?a=2&b=6436341` & `GET /api/abc/notable`
   - `POST /api/mason-stothers` (polynomial `a(t)`, `b(t)`, optional prime `p` for \(\mathbb{F}_p[t]\))
   - `POST /api/tensor-geometry/analyze` (points, shared-index hyperedges, `n`, `eps`, `q`)
   - `GET /api/lab/summary` & `GET /api/lab/attempts` (reads live Cyclopsctl ledger + `experiments/`)

---

## Phase 3: Hybrid Interactive Visualizer (Web App)

Build the React + TypeScript + Vite single-page application in `web/` with three top-level views:

1. **Explainer Mode (public-friendly intuition, zero jargon walls):**
   - **View 1 — One Number, Many Shadows (`ShadowObjectCanvas`):**
     - Input any integer, fraction, or click presets (`12`, `360`, `2^10/3^5`, famous `abc` triples).
     - Displays a central "Source Object" connected visually to synchronized shadow projections: the **Real Line shadow** (\(|x|_\infty\)) and interactive **$p$-adic ultrametric tree/cluster shadows** for \(p = 2, 3, 5, 7, \dots\).
     - Live interactive **Product Formula Balance Beam** showing \(\prod_v |x|_v = 1\) in real time: multiplying by \(p\) shrinks the \(p\)-adic shadow while visibly stretching the real shadow to keep the balance exact.
     - Plain-English guided annotations (toggleable "Intuition" vs. "Formal Math" lens).
   - **View 2 — Polynomials vs. Integers: Why "Absolute Shtuki" Matter (`PolyVsIntCompare`):**
     - Split-screen interactive comparison:
       - Left pane: **Polynomials** (\(a(t) + b(t) = c(t)\)) showing root multiplicity, formal derivative \(f'(t)\), Wronskian, and why Mason–Stothers proves polynomial `abc` cleanly.
       - Right pane: **Integers** (\(a + b = c\)) with interactive sliders/presets showing prime factorizations scrambling wildly across addition, quality \(q(a, b, c)\) spikes, and why mathematicians search for a missing "derivative / Frobenius / absolute shtuka" above \(\operatorname{Spec}(\mathbb{Z})\).
   - **View 3 — Arithmetic Tensor Geometry (`TensorWireCanvas`):**
     - Interactive 2D Euclidean canvas where users drag tensor vertices, add/remove points, or select presets (Unit Equilateral Triangle, Square, Star).
     - Draws the convex hull, highlights shared-index wires, updates half-perimeter \(\Delta(I)\) and wire-cost bound \(w(Y)\) live at 60fps, and lets users scrub \(n\), Euclidean tolerance \(\varepsilon\), and \(2\)-adic precision \(2^q\) to visualize the simultaneous two-error stability theorem from `openai/math`.
2. **Research Lab Mode (`ResearchLabDashboard`):**
   - Connects to `/api/lab/summary` and `/api/lab/attempts` (with auto-refresh toggle and clean demo-data fallback before experiments run).
   - Displays:
     - **Score & Validity Trajectory:** line/scatter chart distinguishing winning bests, valid non-winners, constraint-violating hypotheses, and runner failures.
     - **Hypothesis & Strategy Genealogy:** filterable cards showing each attempt's `hypothesis`, `strategy` badge (`exploit` / `explore` / `falsify` / `formalize`), `constraints` checklist, `parts` deltas vs. best, and discovered counterexamples from `experiments/`.
     - **Lean 4 Proof Progress Panel:** `sorry` burn-down chart, proved targets vs. helper lemmas, and axiom cleanliness status (populated automatically in Phase 3).
3. **Corpus Browser (`CorpusBrowser`):**
   - Search and filter Track A & Track B sources, Alpöge’s 41 Lean statement summaries, OpenAI’s paper & Lean coverage table, and epistemic status badges (`verified` vs. `unverified-announcement` vs. `speculative-analogy`).

---

## Explicitly out of scope for Phase 1

- Running autonomous math discovery loops (covered in `prd-phase2-python-research-loop.md`).
- Installing or compiling Lean 4 / Mathlib proofs (covered in `prd-phase3-lean-verification-loop.md`).
- User accounts, cloud deployment, or external databases (local JSON/JSONL + static/local FastAPI is sufficient).
- Claiming that Alpöge’s unverified statements or Pasten’s shadow metaphor are established proofs — UI copy must maintain strict scientific honesty.

---

## Testing requirements

- **Backend (`pytest` from project root):**
  - `test_corpus_sync.py`: mocked HTTP transport verifies manifest SHA-256 generation, offline index building, and epistemic metadata fields without network access.
  - `test_padic.py`: exact \(v_p(x)\), \(|x|_p\), ultrametric triangle inequality \(|x+y|_p \le \max(|x|_p, |y|_p)\), and exact product formula \(\prod_v |x|_v = 1\) across 100+ rationals including negative numbers, large prime powers, and \(1\).
  - `test_abc_engine.py`: exact radical, coprimality checks, known Reyssat triple \(q(2, 3^{10}\cdot 109, 23^5) \approx 1.6299\), rejection of non-positive or non-coprime inputs where specified.
  - `test_mason_stothers.py`: verifies Wronskian identity and Mason–Stothers inequality on nontrivial coprime polynomial triples over \(\mathbb{Q}[t]\) and \(\mathbb{F}_p[t]\).
  - `test_tensor_geometry.py`: unit equilateral triangle half-perimeter equals \(3/2\) (exact/high-precision check), degenerate collinear points, square perimeter, simultaneous Euclidean + \(2^q\) residual calculation.
  - `test_ledger_reader.py`: parses real Cyclopsctl `objectives.json` + `iteration-ledger.jsonl` fixtures (including `valid: false`, `constraints`, `hypothesis`, `strategy`) and falls back gracefully when `.cyclopsctl/` does not exist yet.
  - `test_api.py`: FastAPI `TestClient` tests for every endpoint, including 422 validation errors.
- **Frontend (`npm test` / `vitest` in `web/`):**
  - Component smoke and interaction tests for `ShadowObjectCanvas`, `TensorWireCanvas`, and `ResearchLabDashboard` with mocked API responses, plus `npm run build` TypeScript compilation check.

## Success criteria

1. `python -m pytest backend/tests` passes with zero errors and zero network calls.
2. `cd web && npm test && npm run build` passes cleanly with zero TypeScript errors.
3. Running `uvicorn shadow_math.api:app` + `vite` serves all three Explainer canvases, the Research Lab dashboard (rendering `experiments/demo_run.json` or live `.cyclopsctl/` logs), and the Corpus Browser cleanly in a browser.
4. `python -m shadow_math.corpus_sync --offline` builds a valid `corpus/notes/index.json` with provenance and epistemic status badges.
