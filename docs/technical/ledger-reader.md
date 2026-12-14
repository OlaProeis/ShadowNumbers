# Cyclopsctl Research Lab ledger reader

`backend/shadow_math/ledger_reader.py` loads a research-lab summary and attempt timeline from live Cyclopsctl files, or from a seeded demo run.

## Key API

- `read_lab(root=None) -> dict` returns `source` (`live` or `demo`), `summary`, and `attempts`.
- Project discovery uses `project_root_from` from `shadow_math.corpus_sync` (`corpus/sources.yaml`).

## Live inputs

Used together only when all three hold: `.cyclopsctl/tasks/objectives.json` exists and has `tags`, `.cyclopsctl/logs/iteration-ledger.jsonl` is a non-empty JSONL file, and the merge yields at least one attempt. `.cyclopsctl/` may exist without those files; that still falls back.

- Objectives measurements supply `n`, `score`, `parts`, `valid`, `constraints`, `hypothesis`, and `strategy`. `is_best` is the measurement whose `n` matches that tag's `best.n`.
- Ledger lines (`kind` `measure` or `plan`) add `attempt`, `diffstat`, and research fields when the measurement omitted them. Corrupt JSONL lines are skipped.
- JSON and JSONL under `experiments/` (except `experiments/demo_run.json`) merge counterexamples and extra fields onto the attempt with the same `n`.

Each attempt also lifts Lean progress from `parts` when present: `targets_proved`, `lemmas_proved`, `sorry_count`.

## Demo fallback

`experiments/demo_run.json` is a four-attempt `shadow-lab` run (`explore`, `exploit`, `falsify`, `formalize`) including `valid: false`, constraints, counterexamples, and one `is_best` attempt. The reader returns it when objectives are missing, the ledger file is absent or empty, or parsed records contain no attempts.

## Tests

- `backend/tests/test_ledger_reader.py`
