# FastAPI HTTP API

`backend/shadow_math/api.py` exposes `app` for `uvicorn shadow_math.api:app`. Tests live in `backend/tests/test_api.py` and use FastAPI `TestClient` with no network.

## CORS

`CORSMiddleware` allows the local Vite origins `http://localhost:5173` and `http://127.0.0.1:5173`, plus the matching `ws://` origins. Credentials, methods, and headers are allowed for those origins.

## Routes

Request and query bodies use Pydantic v2 models. Domain errors (`ValueError`, `TypeError`) and request validation errors return HTTP 422.

| Method | Path | Behavior |
|--------|------|----------|
| GET | `/api/health` | `{"status": "ok", "version": ...}` from `shadow_math.__version__`. |
| GET | `/api/corpus` | Full offline index from `corpus_sync.load_index` (rebuilds offline only if `corpus/notes/index.json` is missing). |
| GET | `/api/corpus/search` | Required `q`, optional `track` and `limit` (default 50). Calls `search_index`. |
| GET | `/api/shadows` | `numerator`, `denominator` (non-zero), optional comma-separated `primes`, optional `depth` (default 6). Calls `adelic_shadows`. |
| GET | `/api/abc` | Positive integers `a` and `b`. Calls `analyze_abc` (422 when not coprime). |
| GET | `/api/abc/notable` | `{"count", "triples"}` from `get_notable_triples`. |
| POST | `/api/mason-stothers` | JSON `a`, `b` (string or coefficient list), optional `prime` and `var` (default `t`). Returns `MasonStothersResult.to_dict()`. |
| POST | `/api/tensor-geometry/analyze` | Preset (`equilateral_triangle`, `unit_square`, `regular_polygon`, `collinear`) or `points` plus `hyperedges`, with `n` as bit width when `bond_dim` is omitted. Optional `eps`, `q`, `target`, and `approx` add dyadic metrics. Response is `{"geometry", "dyadic"}`. |
| GET | `/api/lab/summary` | `{"source", "summary"}` from `read_lab`. |
| GET | `/api/lab/attempts` | `{"source", "attempts"}` from `read_lab`. |

## Tests

- `backend/tests/test_api.py`
