# Corpus sync

`backend/shadow_math/corpus_sync.py` downloads pinned entries from `corpus/sources.yaml` and builds the searchable notes index. The hand-authored catalog and primers are described in `docs/technical/research-corpus.md`.

## Commands

From the repository root:

```bash
python -m shadow_math.corpus_sync
python -m shadow_math.corpus_sync --offline
```

`--project-root` overrides discovery of the directory that contains `corpus/sources.yaml`. Online mode writes `corpus/raw/<id>--<artifact-or-filename>`, then `corpus/manifest.json`. Both modes rewrite `corpus/notes/index.json`. `--offline` does not open a network client and does not create a manifest.

## Manifest

`corpus/manifest.json` is version 1. Each entry records `id`, `url`, the pinned `git_ref` from `sources.yaml` (not a newly resolved commit), `path`, `sha256`, `bytes`, `epistemic_status`, and a UTC ISO-8601 `fetched_at`. Downloads use a 30-second timeout and up to three attempts on transport errors and HTTP 429/5xx.

Pass an `httpx.Client` into `run_sync` (for example one using `httpx.MockTransport`) to fetch without the public network. The default client is created only for an online run.

## Index

`corpus/notes/index.json` lists catalog sources, extracted raw metadata, and primer sections. Every record has `epistemic_status` and `claim_standing`:

| `epistemic_status` | `claim_standing` |
|--------------------|------------------|
| `classical-theorem` | `classical` |
| `verified` | `checked` |
| `unverified-announcement` | `unverified` |
| `speculative-analogy` | `speculative` |
| `mixed` | `mixed` |

When a raw file is present, extraction adds Lean statement filenames, theorem or lemma names, and explicit numeric `def`/`abbrev` constants from Alpöge `.lean` members inside the statements tarball; statement filenames and theorem names from the Track A HTML index; paper `\title` from `build/main.tex`; markdown titles from the preprint README and Lean doc; and formalization names from `lean/formalization.yaml`. Sorry-free Lean text and coverage nodes with `sorry: false` (or a proved status) are indexed as `verified`. Sorry-bearing statements keep the source badge (`unverified-announcement` for the statements archive). Primer `##` sections keep the badge written in that section.

## Reading the index

Use `load_index` and `search_index` from the same module for offline load and substring search (see `docs/technical/corpus-query.md`).
