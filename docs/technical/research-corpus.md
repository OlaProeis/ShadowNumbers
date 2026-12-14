# Research corpus catalog and primers

Phase 1 stores **pinned upstream references** and **local structured primers** under `corpus/`. `shadow_math.corpus_sync` downloads entries from `sources.yaml` into `corpus/raw/` and builds `corpus/notes/index.json` (see `docs/technical/corpus-sync.md`). This document describes the hand-authored catalog only.

## Layout

| Path | Role |
|------|------|
| `corpus/sources.yaml` | Pinned URLs, git refs, descriptions, epistemic tags, license notes |
| `corpus/notes/track_a_primer.md` | Track A — shadows of \(\mathbb{Z}\), adelic balance, function-field gap |
| `corpus/notes/track_b_primer.md` | Track B — arithmetic tensor geometry, planar wire cost |

Generated paths (`corpus/manifest.json`, `corpus/raw/`, `corpus/notes/index.json`) are produced by the sync tool, not by the catalog task.

## `sources.yaml` schema (version 1)

Top-level keys:

- **`version`**: integer schema version (currently `1`).
- **`sources`**: list of upstream pins. Each entry should include:
  - **`id`**: stable identifier for manifest/index (e.g. `openai-math-formalization-yaml`).
  - **`track`**: `A` or `B`.
  - **`kind`**: e.g. `archive`, `web-index`, `git-file`.
  - **`url`**: fetch URL (raw GitHub URLs for repo files).
  - **`git_ref`**: branch/tag/commit for git-backed entries, or `null`.
  - **`description`**: human-readable summary.
  - **`epistemic_status`**: how much trust the project assigns to the upstream claim (see badges below).
  - **`license_note`**: redistribution / attribution guidance.
  - Optional: **`repo`**, **`path`**, **`artifact`** for git-file or archive metadata.
- **`local_notes`**: non-network entries (primers) with **`path`** relative to repo root.

Validation used in development:

```bash
python -c "import yaml, pathlib; data = yaml.safe_load(pathlib.Path('corpus/sources.yaml').read_text()); assert 'sources' in data and len(data['sources']) >= 4"
```

## Tracks and upstream coverage

**Track A** (absolute shtuki / integer shadows):

- Alpöge December 2026 Lean statements archive (`statements_only.tar.gz`).
- Michael Rubinstein’s index and detective notes at `math.uwaterloo.ca/~mrubinst/alpoge_41_statements/`.

**Track B** (OpenAI `openai/math`):

- `lean/formalization.yaml` — formalization coverage table.
- `lean/docs/382.md` — gaps and finite-\(n\) notes.
- `preprints/Arithmetic-tensor-geometry-December-11-2026/README.md` — preprint entry.
- `build/main.tex` — bibliographic / build metadata.

Git-backed pins use `git_ref: main` with raw `url` values. The manifest stores that pinned `git_ref`; it does not resolve a new commit SHA.

## Epistemic status badges

Used in `sources.yaml`, primers, and (later) `index.json`:

| Badge | Use |
|-------|-----|
| `classical-theorem` | Established published mathematics |
| `verified` | Checked documentation or sorry-free Lean relative to upstream |
| `unverified-announcement` | December 2026 announcements; proofs or peer review may be incomplete |
| `speculative-analogy` | Pedagogical or conjectural metaphor, not a theorem |

Every section in `track_a_primer.md` and `track_b_primer.md` labels its epistemic status explicitly so the Corpus Browser and index builder can surface proven vs. announced vs. analogical content.

## Primers (what each file covers)

**`track_a_primer.md`**: Ostrowski’s theorem and the adelic product formula; Drinfeld shtukas over \(\mathbb{F}_q[t]\) vs. the missing Frobenius picture over \(\operatorname{Spec}(\mathbb{Z})\); Mason–Stothers over polynomial rings; Pasten/Frenkel “numbers as shadows”; cross-links to pinned Track A sources.

**`track_b_primer.md`**: Planar index placements; convex-hull half-perimeter wire cost \(\Delta\); the \(3n/2 - o(n)\) equilateral-triangle bound (announcement vs. formalized slices); simultaneous Euclidean and \(2\)-adic error stability; cross-links to pinned Track B sources.

Prefer synced `corpus/notes/index.json` for filenames, theorem names, and extracted constants after `corpus_sync` runs.