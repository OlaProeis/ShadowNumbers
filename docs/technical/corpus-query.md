# Corpus index load and search

FastAPI and other backend code should use `shadow_math.corpus_sync.load_index` and `search_index` instead of parsing `corpus/notes/index.json` by hand. Index construction and sync are documented in `docs/technical/corpus-sync.md`.

## `load_index`

```python
from pathlib import Path
from shadow_math.corpus_sync import load_index

index = load_index()  # discover repo from cwd
index = load_index(Path("/path/to/checkout"))  # discover via project_root_from
```

- Resolves the repository root with `project_root_from`.
- If `corpus/notes/index.json` exists, returns that JSON object.
- Otherwise calls `build_index(root, mode="offline")` (writes the file on disk).

No network access and no manifest updates.

## `search_index`

```python
from shadow_math.corpus_sync import load_index, search_index

index = load_index()
hits = search_index(index, "Mason", track="A", limit=10)
```

Arguments:

| Parameter | Default | Meaning |
|-----------|---------|---------|
| `query` | required | Case-insensitive substring; whitespace-only queries return `[]`. |
| `track` | `None` | When `"A"` or `"B"`, only entries with matching `track`. |
| `limit` | `50` | Maximum number of hits (non-negative). |

A row matches if the substring appears in any of:

- `name`
- `description`
- `theorem_names` (list on Lean statement rows)
- `constants[].name` / `constants[].value` (embedded on Lean rows)
- `name` / `value` on `record_type == "constant"` rows

Results are ordered deterministically: best field priority (name → theorem name → constant name → constant value → description), then ascending `id`. Original index order is not preserved among ties beyond the `id` tie-break.

## Tests

`backend/tests/test_corpus_query.py` exercises the committed offline index, offline rebuild when the file is missing, synthetic filtering, ranking, and limits without network I/O.