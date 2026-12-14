# Tensor wire canvas

Component: `web/src/components/TensorWireCanvas.tsx`  
Tests: `web/src/__tests__/TensorWireCanvas.test.tsx`

## Overview

Interactive 2D view of planar tensor wires. Preset buttons map to `POST /api/tensor-geometry/analyze` literals `equilateral_triangle`, `unit_square`, `regular_polygon` (always `k=5`), and `collinear`. Dragging, adding, or removing a vertex clears the preset and sends `points` plus one shared-index hyperedge (`bond_dim = 2^n`).

The SVG draws vertex labels, hyperedge wires, and the convex hull. Half-perimeter and total wire cost (`Delta * n`, with bond dimension `2^n`) update on the client. The analyze call is debounced (~80ms) and replaces the authoritative `hyperedge_costs[].half_perimeter` and `total_wire_cost`.

## Dyadic controls

Sliders set bit width `n`, Euclidean `eps`, and 2-adic precision `q`. `eps`, `q`, `target`, and `approx` are omitted until the `(R, 2-adic)` checkbox is on, then they are sent together. `target` is `[2^min(n, 16), 0]` and `approx` is `[0, 0]`. The view reads `rel_l2_error` from the response `dyadic` object.

## Mount and tests

`App.tsx` still mounts a placeholder for this view. Component tests render with `react-dom/client`, call `setOfflineModeForced(false)`, and mock `fetch` for `/api/health` and `/api/tensor-geometry/analyze`.
