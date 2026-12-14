---
id: http-api
description: FastAPI /api routes and web typed client
paths: backend/shadow_math/api.py, web/src/api/client.ts
tags: http-api, python-backend
---

FastAPI app `shadow_math.api:app` serves corpus, exact math, and research-lab routes under `/api` (HTTP 422 on invalid input). `web/src/api/client.ts` mirrors those contracts with typed fetch helpers and offline fallbacks when health checks fail. `App.tsx` switches Explainer, Research Lab, and Corpus modes. See `docs/technical/http-api.md`.