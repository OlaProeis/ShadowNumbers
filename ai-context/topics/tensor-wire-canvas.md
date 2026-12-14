---
id: tensor-wire-canvas
description: 2D tensor wire canvas and analyze API
paths: web/src/components/TensorWireCanvas.tsx
tags: tensor-wire-canvas, web
---

`TensorWireCanvas` drags 2D vertices, previews hull and wire cost locally, and debounces `POST /api/tensor-geometry/analyze`; dyadic `eps`, `q`, `target`, and `approx` go together when enabled. See `docs/technical/tensor-wire-canvas.md`.