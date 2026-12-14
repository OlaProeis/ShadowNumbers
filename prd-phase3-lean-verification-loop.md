# PRD — Phase 3: Lean 4 Formalization & Proof-Verification Loop

## Overview

Add a **Lean 4 + Mathlib** formal-verification workspace to **ShadowNumbers** and run Cyclopsctl’s scored iteration loop (`domain = "lean"`) using Cyclopsctl’s built-in Lean verifier (`cyclopsctl lean check` and `cyclopsctl lean measure`).

This phase turns informal intuitions and Phase 2 computational discoveries into **machine-checked Lean 4 proofs** with zero trust gaps (`sorryAx`, `Lean.ofReduceBool`, `Lean.trustCompiler`, and custom axioms strictly forbidden). Targets are staged from rock-solid foundations up to genuine frontier sub-lemmas across both research tracks:

1. **Tier 1 (Shadow Foundations — Track A):** Formalize the exact Ostrowski product formula over \(\mathbb{Q}\) for finite prime products, key \(p\)-adic ultrametric shadow lemmas, and the **Mason–Stothers polynomial `abc` theorem** over a field of characteristic \(0\) (the exact function-field prototype for why mathematicians seek an "absolute shtuka" over \(\operatorname{Spec}(\mathbb{Z})\)).
2. **Tier 2 (Arithmetic Tensor Geometry Sub-lemmas — Track B):** Formalize self-contained finite-dimensional helper lemmas around OpenAI’s `openai/math` planar wire-cost framework (triangle inequality / convex-hull half-perimeter monotonicity, additivity of wire cost under tensor products, and explicit finite-\(n\) base cases highlighted as unformalized gaps in `openai/math/lean/docs/382.md`).
3. **Tier 3 (Promoted Phase 2 Discoveries):** Formalize concrete finite-case inequalities, symmetry identities, or exact arithmetic-derivative lemmas discovered and verified in Phase 2.

Every attempt updates a preserved Lean progress snapshot (`experiments/lean_progress.json`) so Phase 1’s **Research Lab** visualizer displays the live `sorry` burn-down, verified target list, and axiom audit results alongside the Python experiments.

**Prerequisites:**
- Phase 1 (`prd-phase1-corpus-and-visualizer.md`) is implemented.
- Cyclopsctl includes `docs/prd-iteration-research.md` (`cyclopsctl lean check`, `cyclopsctl lean measure`, `protected_paths`, `preserve_paths`, `domain = "lean"`).
- Local Lean 4 toolchain (`elan` + `lake` + cached Mathlib) verified via `cyclopsctl doctor`.

---

## Tech stack & layout

- **Proof Assistant:** Lean 4 (pinned via `lean/lean-toolchain` matching a stable Mathlib release compatible with `openai/math` and Mathlib4 cache)
- **Build System:** Lake (`lean/lakefile.toml`) with `lake exe cache get` during scaffold setup
- **Verification & Scoring:** Cyclopsctl built-in `cyclopsctl lean check` and `cyclopsctl lean measure` (wrapped by a thin protected Python runner that also writes telemetry to `experiments/lean_progress.json`)
- **Project layout (added under `ShadowNumbers/`):**
  ```
  ShadowNumbers/
  ├── lean/
  │   ├── lean-toolchain                        # Pinned Lean 4 version (PROTECTED)
  │   ├── lakefile.toml                         # Lake workspace + Mathlib4 dependency (PROTECTED)
  │   ├── ShadowNumbers.lean                    # Root import barrel
  │   ├── ShadowNumbers/
  │   │   ├── Statements/                       # PROTECTED — immutable target theorem signatures (cannot be edited by attempts)
  │   │   │   ├── AdelicShadows.lean            # Target statements: product formula & p-adic shadow balance
  │   │   │   ├── MasonStothers.lean            # Target statement: polynomial abc over char-0 fields
  │   │   │   └── TensorWireGeometry.lean       # Target statements: planar half-perimeter & small-case wire bounds
  │   │   └── Proofs/                           # MUTABLE — iteration agents build helper lemmas & complete proofs here
  │   │       ├── AdelicShadowsProof.lean
  │   │       ├── MasonStothersProof.lean
  │   │       └── TensorWireGeometryProof.lean
  ├── harness/
  │   └── measure_lean.py                       # PROTECTED wrapper calling `cyclopsctl lean measure` + updating experiments/lean_progress.json
  └── experiments/                              # PRESERVED across restores
      ├── lean_progress.json                    # Live sorry burn-down & axiom status for Phase 1 visualizer
      └── lean_journal.jsonl                    # Append-only proof attempt notes & tactic dead ends
  ```

---

## Statement architecture (anti-cheat separation)

To guarantee an iteration agent can **never** weaken or rewrite a theorem to cheat the verifier:

- Every target theorem signature lives in `lean/ShadowNumbers/Statements/*.lean` as a `def Target_<Name> : Prop := ...` (pure `Prop` definition, no `sorry`).
- `lean/ShadowNumbers/Statements/**`, `lean/lakefile.toml`, and `lean/lean-toolchain` are listed in `protected_paths`.
- Each proof file under `lean/ShadowNumbers/Proofs/*.lean` imports the corresponding `Statements/*.lean` module and proves:
  ```lean
  theorem proved_<Name> : ShadowNumbers.Statements.Target_<Name> := by
    sorry
  ```
- During scaffold, the proof files compile cleanly with `sorry` placeholders so baseline `lake build` succeeds immediately and `cyclopsctl lean measure` establishes the baseline `sorry_count` and `targets_proved = 0`.
- `cyclopsctl lean check --allow-sorry` verifies clean compilation + zero cheat axioms (`axiom`, `Lean.ofReduceBool`, `Lean.trustCompiler`, `@[extern]`, `implemented_by`, `native_decide`) on every intermediate attempt, while `cyclopsctl lean measure` tracks exact `targets_proved` (which requires **zero** `sorryAx` via `#print axioms`), `lemmas_proved`, and `sorry_count` reduction!

---

## Scaffold scope (built once before iteration begins)

1. Initialize the Lean 4 + Mathlib4 project in `lean/` (`lean-toolchain`, `lakefile.toml`, `lake exe cache get`) and confirm `cyclopsctl doctor` reports Lean toolchain healthy.
2. Author clean, unambiguous, standard-Mathlib `Prop` definitions in `lean/ShadowNumbers/Statements/`:
   - **`AdelicShadows.lean`:**
     - `Target_PadicUltrametric`: exact ultrametric inequality for \(p\)-adic norms on \(\mathbb{Q}\).
     - `Target_ProductFormulaNat`: for every nonzero integer \(n \in \mathbb{Z}\), \(|n|_\infty \cdot \prod_{p \mid n} |n|_p = 1\).
     - `Target_ProductFormulaRat`: full rational product formula for every nonzero \(q \in \mathbb{Q}\).
   - **`MasonStothers.lean`:**
     - `Target_WronskianVanishing`: for coprime non-constant polynomials \(a + b = c\) over a field of characteristic 0, \(a'b - ab' \neq 0\).
     - `Target_MasonStothers`: \(\max(\deg a, \deg b, \deg c) + 1 \le \deg(\operatorname{rad}(abc))\) for coprime polynomials with not all constant.
   - **`TensorWireGeometry.lean`:**
     - `Target_HalfPerimeterTriangle`: convex-hull half-perimeter of three planar points equals \(\frac{1}{2}(d_{12} + d_{23} + d_{31})\) and equals \(\frac{3}{2}\) on a unit equilateral triangle.
     - `Target_HalfPerimeterMonotone`: monotonicity of convex-hull half-perimeter under point-set inclusion \(I \subseteq J \subseteq \mathbb{R}^2\).
     - `Target_WireCostAdditivity`: additivity of planar shared-index wire cost \(w(Y_1 \otimes Y_2) = w(Y_1) + w(Y_2)\) under tensor product.
3. Create starter proof files in `lean/ShadowNumbers/Proofs/` referencing each `Target_*` with `sorry` stubs that pass `lake build`.
4. Create `harness/measure_lean.py` (protected) that invokes `cyclopsctl lean measure --lean-dir lean --statements-dir ShadowNumbers/Statements` with the explicit target theorem list, writes the updated burn-down snapshot to `experiments/lean_progress.json`, appends a summary line to `experiments/lean_journal.jsonl`, and forwards the exact `{score, valid, constraints, parts}` JSON to stdout.
5. Add unit tests (`harness/tests/test_measure_lean.py`) testing `measure_lean.py` with mocked `cyclopsctl lean measure` output so `pytest` stays fast and deterministic.

---

## Score loop

### Iteration

After the scaffold compiles cleanly, run Cyclopsctl's Lean formalization loop to prove helper lemmas, eliminate `sorry` placeholders, and achieve axiom-clean machine-checked proofs for all target theorems. Maximize the verified Lean proof score across attempts.

- **Measure command:** `python -m harness.measure_lean`
- **Check command:** `cyclopsctl lean check --lean-dir lean --allow-sorry`
- **Direction:** `max`
- **Target:** `800.0`
- **Max attempts:** `24`
- **Plateau:** `4`
- **Pivot after:** `2`
- **Max failures:** `4`
- **Min delta:** `1.0`
- **Confirm runs:** `1`
- **Check timeout seconds:** `300`
- **Domain:** `lean`
- **Protected paths:**
  - `lean/lean-toolchain`
  - `lean/lakefile.toml`
  - `lean/ShadowNumbers/Statements/**`
  - `harness/**`
  - `backend/**`
  - `web/**`
- **Preserve paths:**
  - `experiments/**`

### Proof progression & anti-stall design

- Because `cyclopsctl lean measure` awards points for proved helper lemmas (`+5.0` each), penalizes remaining `sorry` occurrences (`-2.0` each), and awards `+100.0` per axiom-clean target theorem (`Target_*` with **only** `{propext, Classical.choice, Quot.sound}`), the loop has a **smooth gradient** even when a theorem like Mason–Stothers takes multiple rounds to finish.
- When `plateau_streak >= 2`, Cyclopsctl's stagnation pivot directs the planner to switch tactic strategies, inspect Mathlib API lemmas directly (`exact?` / grep in `.lake/packages/mathlib`), or decompose the blocking goal into a smaller intermediate lemma.
- Final acceptance verification runs `cyclopsctl lean check --lean-dir lean` **without** `--allow-sorry` once all 8 target theorems are proved.

---

## Explicitly out of scope for Phase 3

- Attempting to formalize a full proof of the integer `abc` conjecture or Riemann hypothesis from scratch in one shot (future Phase 4+ tags can add newly discovered or upstream-released theorem targets to `Statements/`).
- Allowing `native_decide`, custom `axiom` declarations, `unsafe` definitions, or `@[extern]` shortcuts in any proof module.
- Modifying `Statements/*.lean` during iteration attempts.

---

## Testing requirements

- `cyclopsctl doctor --project-root <ShadowNumbers>` reports Lean 4, Lake, and Mathlib cache healthy.
- `python -m pytest harness/tests/test_measure_lean.py` passes (mocked subprocess; verifies JSON schema and `experiments/lean_progress.json` persistence).
- `cyclopsctl lean check --lean-dir lean --allow-sorry` exits `0` on the scaffold baseline and rejects a test file containing a forbidden custom `axiom` or `Lean.ofReduceBool`.
- Phase 1’s `ledger_reader.py` and `ResearchLabDashboard` render `experiments/lean_progress.json` cleanly with `targets_proved`, `lemmas_proved`, and `sorry_count`.

## Success criteria

1. `lake build` succeeds cleanly from the `lean/` workspace on scaffold completion.
2. `python -m harness.measure_lean` emits valid `{score, valid, constraints, parts}` JSON and updates `experiments/lean_progress.json`.
3. Running `cyclopsctl launch --prd prd-phase3-lean-verification-loop.md --iterate` autonomously grinds down `sorry` counts, enforces immutable statements via `protected_paths`, blocks any cheat axiom via `constraints.no_cheat_axioms`, and logs live progress into the Phase 1 Research Lab visualizer.
4. Every completed target theorem passes `cyclopsctl lean check --lean-dir lean --theorem <decl>` with only `{propext, Classical.choice, Quot.sound}`.
