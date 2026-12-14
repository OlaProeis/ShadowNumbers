# Python packaging and `shadow_math`

The backend is a single installable package, **`shadow_math`**, laid out under `backend/shadow_math/`. Tooling is driven from the repository root.

## Requirements

- Python **3.11+**
- [uv](https://docs.astral.sh/uv/) for lockfile sync (recommended)

## Install

From the project root:

```bash
uv sync --all-groups
```

This creates `.venv`, resolves `uv.lock`, and installs **`shadow-numbers`** in editable mode so imports like `shadow_math` and entrypoints such as `python -m shadow_math.corpus_sync` (added in later tasks) resolve correctly.

Runtime dependencies are declared in `pyproject.toml`: FastAPI, Uvicorn, Pydantic v2, SymPy, NumPy, HTTPX, and PyYAML. Development dependencies include pytest.

## Layout

| Path | Role |
|------|------|
| `pyproject.toml` | Project metadata, dependencies, setuptools discovery, pytest options |
| `uv.lock` | Locked dependency versions |
| `backend/shadow_math/` | Importable package (`__version__` in `__init__.py`) |

Setuptools discovers packages with:

```toml
[tool.setuptools.packages.find]
where = ["backend"]
```

## Running tests

Pytest is configured in `pyproject.toml`:

- `pythonpath = ["backend"]` — imports work without a manual `PYTHONPATH`
- `testpaths = ["backend"]` — collects `backend/tests/test_*.py` (as they are added) and doctests under `backend/`
- `addopts = "--doctest-modules"` — includes the package smoke doctest on `shadow_math.__version__`

From the root:

```bash
python -m pytest
```

Future API and module tests live under `backend/tests/`.

## Planned entrypoints

Later phases add modules runnable as:

- `python -m shadow_math.corpus_sync`
- `uvicorn shadow_math.api:app`

No separate `PYTHONPATH` setup is required after `uv sync` or an equivalent editable install.