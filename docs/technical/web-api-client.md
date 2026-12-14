# Web API client and application shell

Phase 3 views call the Phase 2 FastAPI app through `web/src/api/client.ts`. Top-level navigation and lazy view mounts live in `web/src/App.tsx`. Route contracts match `docs/technical/http-api.md` and `backend/tests/test_api.py`.

## API client (`web/src/api/client.ts`)

All helpers use relative URLs under `/api` (Vite dev proxy or same-origin in production).

| Export | HTTP | Notes |
|--------|------|--------|
| `getHealth` | GET `/api/health` | |
| `getCorpus` | GET `/api/corpus` | Full offline index payload. |
| `searchCorpus` | GET `/api/corpus/search` | Query params `q`, optional `track`, `limit`. |
| `getShadows` | GET `/api/shadows` | `numerator`, `denominator`, optional `primes`, `depth`. |
| `getAbc` | GET `/api/abc` | |
| `getAbcNotable` | GET `/api/abc/notable` | |
| `postMasonStothers` | POST `/api/mason-stothers` | JSON `{ a, b, prime?, var? }`. |
| `postTensorGeometryAnalyze` | POST `/api/tensor-geometry/analyze` | Preset or `points` + `hyperedges`; dyadic fields together. |
| `getLabSummary` | GET `/api/lab/summary` | `{ source, summary }`. |
| `getLabAttempts` | GET `/api/lab/attempts` | `{ source, attempts }`. |

### Errors

HTTP **422** responses with `{ detail }` become `ApiClientError` with a user-facing message from `formatApiErrorDetail()` (string detail or Pydantic validation error arrays). These errors are **not** replaced by offline fixtures.

### Offline fallback

`probeApiHealth()` runs before routed calls (and on demand). If health check or network fetch fails, the client sets offline mode and serves deterministic fixtures:

- **Lab:** summary and attempts aligned with `experiments/demo_run.json` (`source: demo`).
- **Corpus / shadows / abc:** small static samples consistent with API tests (e.g. `12/35` shadows, Reyssat abc, alpoge-style search hits).

`isOfflineMode()` reflects the last probe. Views can show a live vs offline badge (see `App.tsx`).

## Application shell (`web/src/App.tsx`)

Three top-level modes:

1. **Explainer Mode** — sub-navigation for Shadow Object, Poly vs Integer, and Tensor Wire canvases. `App.tsx` still lazy-mounts placeholders; `ShadowObjectCanvas` and `PolyVsIntCompare` exist under `web/src/components/` but are not imported yet.
2. **Research Lab Mode** — `ResearchLabDashboard` placeholder.
3. **Corpus Browser** — `CorpusBrowser` placeholder.

Each view is `React.lazy` with `Suspense` and a short placeholder message. Full canvases and dashboards are implemented in later tasks under `web/src/components/`.

### Entry point

Vite still boots `web/src/main.tsx`. That file currently renders the task-10 inline placeholder shell. To use the mode switcher in the browser, change the entry to:

```tsx
import App from "./App";
```

and remove the duplicate inline `App` in `main.tsx` (a follow-up wiring step when `main.tsx` is in scope for a task).