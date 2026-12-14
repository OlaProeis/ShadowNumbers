---
id: research-lab
description: Lab ledger reader and dashboard UI
paths: backend/shadow_math/ledger_reader.py, web/src/components/ResearchLabDashboard.tsx
tags: research-lab
---

`shadow_math.ledger_reader.read_lab` serves `/api/lab/*` with live or `experiments/demo_run.json` demo fallback. `ResearchLabDashboard` charts trajectories and sorry burn-down via Recharts with auto-refresh. See `docs/technical/ledger-reader.md`.