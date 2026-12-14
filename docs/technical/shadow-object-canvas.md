# Shadow object canvas

Component: `web/src/components/ShadowObjectCanvas.tsx`  
Tests: `web/src/__tests__/ShadowObjectCanvas.test.tsx`

## Overview

Explainer view for one rational and its adelic shadows. It reads optional `numerator` and `denominator` query parameters (default `12/1`), and offers presets `12/1`, `360/1`, and `2^10/3^5` (`1024/243`). Notable abc triples come from `getAbcNotable()` (`GET /api/abc/notable`); choosing one loads `c/1`.

Shadows come from `getShadows()` with primes `2,3,5,7` and depth 6. The source object shows canonical `x`. The real shadow shows `infinity_norm`. Each p-adic card shows `norm`, base-p `digits`, and nested `balls` (`center`, `radius`, level).

## Product formula beam

The beam displays `product_exact` and `product_holds`. Buttons `×p` and `÷p` change the rational in the browser (multiply the numerator, or divide it when `p` divides it, otherwise multiply the denominator), reduce by gcd, then refetch `GET /api/shadows`.

## Lens

Intuition is plain language. Formal Math renders KaTeX for `|x|_∞`, `|x|_p = p^{-v_p(x)}`, and the product formula.

## Mount and tests

`App.tsx` still lazy-mounts a placeholder for this view; this task did not edit `App.tsx`. Component tests render with `react-dom/client` and mock `fetch` for `/api/health`, `/api/abc/notable`, and `/api/shadows`. They call `setOfflineModeForced(false)` so `getShadows` does not return the offline fixture. `@testing-library/dom` is not installed, so later component tests should not assume Testing Library’s DOM helpers until that package is added.
