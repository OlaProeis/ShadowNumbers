# Phase 2 discovery and falsification scaffold

Phase 2 adds top-level Python packages and preserved experiment logging paths for the exact-arithmetic discovery and falsification loop. The scaffold itself is package markers and empty telemetry placeholders. The Track A coprime-triple benchmark lives at `harness/datasets/abc_benchmark.json` (see `docs/technical/abc-benchmark.md`).

## Layout

| Path | Role |
|------|------|
| `harness/` | Importable package for the discovery loop harness (`python -m harness.*` in later tasks). |
| `research/` | Importable package for research modules and candidate analysis (`import research`). |
| `experiments/journal.jsonl` | Append-only JSONL journal reserved for scorer and run telemetry (initially empty). |
| `experiments/runs/` | Per-run artifact directory (tracked via `.gitkeep` until runs exist). |

The `experiments/` tree also holds Phase 1 lab seed data such as `experiments/demo_run.json`, consumed by `shadow_math.ledger_reader` (see `docs/technical/ledger-reader.md`). Phase 2 journal and `runs/` paths are separate from that demo file.

## Imports

`harness` and `research` live at the repository root, not under `backend/shadow_math/`. They are not yet registered in setuptools `packages.find` (which only scans `backend/`). Import them with the project root on `PYTHONPATH`—typically by running commands from the repo root:

```bash
python -c "import harness, research"
```

Later tasks may wire these packages into `pyproject.toml` or entrypoints as the loop matures.

## Smoke check

From the project root:

```bash
python -c "import harness, research; import pathlib; assert pathlib.Path('experiments/journal.jsonl').exists(); assert pathlib.Path('experiments/runs').is_dir()"
```