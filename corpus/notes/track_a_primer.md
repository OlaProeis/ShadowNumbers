# Track A primer — Shadows of \(\mathbb{Z}\), adelic balance, and the function-field gap

Structured notes for ShadowNumbers **Track A** (Alpöge/Rubinstein line). Each section carries an explicit epistemic badge.

| Badge | Meaning in this file |
|-------|----------------------|
| `classical-theorem` | Standard published mathematics we treat as established. |
| `verified` | Third-party documentation or Lean artifacts checked against upstream pins in `corpus/sources.yaml`. |
| `unverified-announcement` | December 2026 research announcement; statements may exist in Lean without public proof. |
| `speculative-analogy` | Heuristic metaphor or conjectural bridge—not a theorem. |

---

## Ostrowski's theorem and the adelic product formula

**Epistemic status:** `classical-theorem`

For a nonzero rational \(x \in \mathbb{Q}^\times\), Ostrowski's theorem classifies all nontrivial absolute values on \(\mathbb{Q}\): every such valuation is equivalent to either the usual archimedean absolute value \(|x|_\infty\) or a \(p\)-adic absolute value \(|x|_p\) for some prime \(p\).

Writing \(v_p(x)\) for the \(p\)-adic valuation (\(v_p(x) = k\) means \(p^k \parallel x\) in \(\mathbb{Z}\)), the normalized \(p\)-adic norm is \(|x|_p = p^{-v_p(x)}\) (and \(|x|_\infty = |x|\) as a real number).

The **product formula** (equivalently, "adelic balance") states that for \(x \neq 0\),

\[
\prod_{v} |x|_v = |x|_\infty \cdot \prod_{p} |x|_p = 1,
\]

where the finite product over primes \(p\) encodes all non-archimedean places. Intuitively: archimedean "size" is traded for \(p\)-adic smallness across primes—one geometric object casts many shadows, but their logarithmic weights sum to zero.

This identity is the reliable backbone for "shadow" visualizations in the workbench: changing \(v_p(x)\) at one prime forces compensating change elsewhere if \(x\) is fixed.

---

## Drinfeld shtukas over \(\mathbb{F}_q[t]\) vs. missing Frobenius over \(\operatorname{Spec}(\mathbb{Z})\)

**Epistemic status:** `speculative-analogy`

In the function-field world \(\mathbb{F}_q(t)\) with structure sheaf on the affine line over a finite field, **Drinfeld modules** (and the richer **shtuka** framework) supply Galois-style data: Frobenius eigenvalues, degree bounds, and heights that parallel number-field intuition.

Over \(\mathbb{Z}\), the global field \(\mathbb{Q}\) and scheme \(\operatorname{Spec}(\mathbb{Z})\) lack a literal field-level Frobenius map of the same degree-1 flavor. The **integer–function-field analogy** is productive for conjectures (Riemann hypothesis, abc-type inequalities) but is not a functorial equivalence.

Alpöge's December 2026 program (see pinned `statements_only.tar.gz`) reportedly organizes conjectures around an "absolute shtuki" picture over \(\operatorname{Spec}(\mathbb{Z})\). That organizing object is **not** a classical theorem here—it is an announced research language bridging:

- proven function-field templates (shtukas, Frobenius positivity), and  
- open questions about primes as geometric points.

**Epistemic status (announcement layer):** `unverified-announcement`

The 41 Lean files document *statements* and constants; public proof completion and consensus acceptance were still open at announcement time. Treat any implication "absolute shtuki \(\Rightarrow\)\" strong arithmetic bound as `unverified-announcement` until independently verified.

---

## Mason–Stothers and polynomial abc over \(\mathbb{Q}[t]\) and \(\mathbb{F}_q[t]\)

**Epistemic status:** `classical-theorem`

For coprime polynomials \(A, B \in K[t]\) with \(A + B = C\) and \(\deg C \ge 1\), the **Mason–Stothers theorem** gives

\[
\max(\deg A, \deg B, \deg C) \le \operatorname{rad}_{K[t]}(ABC),
\]

where \(\operatorname{rad}_{K[t]}(ABC)\) is the product of distinct irreducible factors of \(ABC\) (with multiplicity discarded), in analogy to \(\operatorname{rad}(n)\) for integers.

The proof mechanism is **differentiation**: the formal derivative \(D\) lowers degree and interacts cleanly with \(p\)-th powers in characteristic \(p\) (Wronskian / minuscule behavior), yielding strong cancelation. For \(K = \mathbb{Q}\) this is the classical Mason–Stothers inequality; for \(K = \mathbb{F}_q(t)\) it is the standard function-field abc template behind many "height \(\le\) radical" pictures.

Contrast with integer abc: equality in extremal polynomial examples is well understood, while integer abc remains conjectural (abc conjecture). The **chasm** between \(\mathbb{F}_q[t]\) and \(\mathbb{Z}\) is not merely notation—it is where Frobenius/differentiation proofs stop exporting verbatim.

---

## Pasten / Frenkel "numbers as shadows" analogy

**Epistemic status:** `speculative-analogy`

Hector Pasten's public talks and Edward Frenkel's exposition popularize a pedagogical picture: **integers (and their arithmetic invariants) behave like shadows** of higher-dimensional or motive-level objects projected onto screens we can measure—primes, heights, \(L\)-functions.

Useful reading discipline:

- As **pedagogy**, the analogy motivates Track A visualizations (one object, many valuations). Badge: `speculative-analogy`.  
- As **mathematics**, any precise "shadow functor" from a conjectural category to \(\mathbb{Z}\)-data is **not** established in this primer. Do not upgrade metaphor to theorem without a cited definition.

Rubinstein's detective notes (`corpus/sources.yaml`, Track A) map Alpöge's Lean filenames to classical targets; cross-check those mappings with badge `verified` only where the upstream text explicitly confirms the link.

---

## Cross-reference to pinned upstream sources

**Epistemic status:** `verified`

| Local concern | Pinned upstream |
|---------------|-----------------|
| Statement filenames & constants | `alpoge-statements-only-2026-12`, `rubinstein-alpoge-41-detective` |
| What is proved vs. stated-only | Rubinstein index + per-file sorry status in tarball (when synced) |

After `corpus_sync` runs, prefer extracted metadata in `corpus/notes/index.json` over this static primer for filenames and theorem labels.