# Track B primer — Arithmetic tensor geometry and planar wire cost

Structured notes for ShadowNumbers **Track B** (OpenAI `openai/math` line). Each section carries an explicit epistemic badge.

| Badge | Meaning in this file |
|-------|----------------------|
| `classical-theorem` | Standard published mathematics we treat as established. |
| `verified` | Claim backed by pinned Lean/README/LaTeX in `corpus/sources.yaml` (once synced). |
| `unverified-announcement` | December 2026 preprint announcement; full peer review may be pending. |
| `speculative-analogy` | Interpretive bridge to Track A—not part of the formal wire-cost theorem. |

---

## Planar index placements

**Epistemic status:** `verified`

Arithmetic tensor geometry models a finite set of **indices** \(I = \{i_1, \dots, i_n\}\) placed in the Euclidean plane. Each index carries tensor factors; **wiring** connects indices that share structural roles in a tensor network.

Design choices that matter for bounds:

- **Embedding geometry:** Distances between placements enter through convex hulls and perimeter-type quantities, not through arbitrary graph layouts alone.  
- **Shared indices:** Edges/wires correspond to contracted tensor modes; the planar drawing makes "who shares with whom" visually explicit.  
- **Dyadic / discrete scaling:** Error budgets are often parameterized by dyadic precision \(2^q\) alongside a real tolerance \(\varepsilon\).

The pinned preprint README and `lean/formalization.yaml` describe which finite placements and constructions are formalized vs. documented only—re-sync before trusting coverage tables.

---

## Convex-hull half-perimeter wire cost

**Epistemic status:** `verified`

For a planar point set \(P\) (index placements), let \(\operatorname{conv}(P)\) be the Euclidean convex hull. A standard **half-perimeter** functional is

\[
\Delta(P) = \tfrac{1}{2}\,\operatorname{perimeter}\bigl(\operatorname{conv}(P)\bigr),
\]

i.e., half the perimeter of the hull polygon (equivalently, sum of edge lengths if vertices are traversed once).

In the arithmetic tensor geometry framework, a **wire cost** \(w(Y)\) for a tensor network \(Y\) is lower-bounded by expressions built from \(\Delta\) applied to the relevant index set—shared wires cannot be "packed" arbitrarily tightly without paying for hull perimeter growth. Monotonicity under adding indices and stability under small coordinate perturbations are the lemmas users interact with in the visualizer.

**Epistemic status (classical geometry layer):** `classical-theorem`

Facts purely about convex hulls and perimeters in \(\mathbb{R}^2\) (e.g., triangle inequality along hull edges) are classical Euclidean geometry. The novel content is the **inequality linking tensor wire cost to \(\Delta\)**, not the definition of perimeter itself.

---

## The \(3n/2 - o(n)\) equilateral-triangle bound

**Epistemic status:** `unverified-announcement`

For \(n\) indices arranged in a **unit equilateral triangle** pattern (the extrema motivating "equilateral" wire-cost growth), the December 2026 arithmetic tensor geometry preprint advertises a lower bound of the form

\[
w(Y_n) \;\ge\; \frac{3n}{2} - o(n)
\]

as \(n \to \infty\) along the advertised construction family—constants and remainder terms are in `build/main.tex` and the preprint README pin.

**Epistemic status (formalization slice):** `verified`

Where Lean files in `openai/math` mark a lemma as **proved without sorry**, treat that fragment as `verified` relative to Mathlib foundations. Gaps called out in `lean/docs/382.md` (finite-\(n\) base cases, explicit triangle networks) remain `unverified-announcement` until sorry-free.

Do not confuse asymptotic \(\frac{3n}{2} - o(n)\) headlines with exact finite-\(n\) minima for small graphs—the latter is experimental territory for Phase 2 search modules.

---

## Simultaneous Euclidean and \(2\)-adic error stability

**Epistemic status:** `verified`

Tensor constructions are judged under **two incompatible metrics at once**:

1. **Euclidean error:** placements and wire realizations may move within an \(\varepsilon\)-ball in \(\mathbb{R}^2\) (or related real parameters).  
2. **\(2\)-adic error:** algebraic data (dyadic coefficients, \(2\)-adic valuations on auxiliary integers) must remain coherent modulo \(2^q\) precision.

**Stability theorem (informal):** If a network achieves low wire cost at tolerance \((\varepsilon, 2^q)\), then small coordinated perturbations in **both** channels cannot collapse the bound below the convex-hull / half-perimeter scale—i.e., the lower bound is robust to simultaneous real and ultrametric noise.

This is the Track B hinge for "one object, two shadows": Euclidean geometry sees hull perimeter; \(2\)-adic data sees hierarchical digit constraints. The product-formula picture in Track A is a different mathematical lens but motivates the UI metaphor.

**Epistemic status (Track A bridge):** `speculative-analogy`

Linking a specific tensor wire inequality to a concrete abc-quality bound in \(\mathbb{Z}\) is research packaging in the preprint marketing text—use `unverified-announcement` for headline conjecture consequences until cited as proved in synced Lean.

---

## Cross-reference to pinned upstream sources

**Epistemic status:** `verified`

| Topic | Pinned ID in `corpus/sources.yaml` |
|-------|-------------------------------------|
| Formalization coverage | `openai-math-formalization-yaml` |
| Sorry / gap notes | `openai-math-lean-doc-382` |
| Preprint entry & abstract | `openai-math-atg-preprint-readme` |
| Title, authors, date | `openai-math-main-tex-metadata` |

Prefer `corpus/notes/index.json` after offline or online sync for searchable constants and sorry counts.