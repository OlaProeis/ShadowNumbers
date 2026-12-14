# Web frontend (Vite + React)

The `web/` workspace is the Phase 3 hybrid visualizer shell: React 19, TypeScript, Vite 7, Tailwind CSS 4 (via `@tailwindcss/vite`), KaTeX CSS, Recharts, and Vitest with Testing Library + jsdom.

## Scripts

From `web/`:

| Command | Purpose |
|---------|---------|
| `npm run dev` | Vite dev server (default port 5173). |
| `npm run build` | `tsc --noEmit` then production bundle to `web/dist/`. |
| `npm test` | Vitest (jsdom). `ShadowObjectCanvas` tests live in `src/__tests__/`. |
| `npm run preview` | Serve the production build locally. |

## Backend integration

`web/vite.config.ts` proxies browser requests from `/api` to `http://127.0.0.1:8000`, matching the FastAPI app in `shadow_math.api`. The backend already allows CORS from `http://localhost:5173` and `http://127.0.0.1:5173`; the proxy avoids cross-origin friction during local dev.

Run the API from the repo root after `pip install -e .` (or `uv sync` per packaging docs):

```bash
uvicorn shadow_math.api:app --reload
```

Contract for routes and payloads: `docs/technical/http-api.md`.

## UI conventions

- **Styling:** `web/src/index.css` imports Tailwind and `katex/dist/katex.min.css`, sets `color-scheme: dark`, and defines studio tokens (background, surface, accent) for scientific-studio typography.
- **Entry:** `web/index.html` mounts `web/src/main.tsx`. The mode switcher and API client live in `web/src/App.tsx` and `web/src/api/client.ts` (see `docs/technical/web-api-client.md`); `main.tsx` may still need `import App from "./App"` to render that shell in the browser.
- **Charts:** `recharts` is a declared dependency for upcoming Research Lab trajectory and Lean sorry burn-down charts.

## Layout

```
web/
  package.json
  vite.config.ts
  tsconfig.json
  index.html
  src/
    main.tsx
    App.tsx
    api/client.ts
    index.css
```

`ShadowObjectCanvas` lives in `web/src/components/` (see `docs/technical/shadow-object-canvas.md`). `App.tsx` still mounts a placeholder for that view until a later task imports the component.