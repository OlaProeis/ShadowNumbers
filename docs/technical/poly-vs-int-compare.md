# Polynomial vs integer comparison

Component: `web/src/components/PolyVsIntCompare.tsx`

## Overview

Split-screen explainer for polynomial Mason–Stothers against integer abc. The left pane calls `postMasonStothers` (`POST /api/mason-stothers`). The right pane calls `getAbc` (`GET /api/abc`) and `getAbcNotable` (`GET /api/abc/notable`). `App.tsx` still lazy-mounts a placeholder for this view; this task did not edit `App.tsx`. Vite still boots the inline shell in `web/src/main.tsx`.

## Polynomial pane

Inputs are expression strings (`t`, `t^3 + 1`, `2*t^2 + t + 3`) or highest-degree-first coefficient lists. A blank prime means `Q[t]`; an integer prime `p` selects `F_p[t]`. Presets cover the rational line, a cubic over `Q` and over `F_5`, and Frobenius images `t^p + 1` for `p` in `{2, 3, 5}`.

The view renders `deg_a`, `deg_b`, `deg_c`, `a_prime`, `b_prime`, `c_prime`, `wronskian`, `inequality_holds`, `applicable`, `inapplicable_reason`, and `steps` with KaTeX. There is no Frobenius HTTP route. The characteristic-`p` obstruction is the mason-stothers response when `all_derivatives_zero` is true (Wronskian collapse and `applicable` false).

## Integer pane

Notable triples from `GET /api/abc/notable` set `a` and `b`. A generator entry such as `power-of-two` uses its `examples` when the top-level object has no positive `a` and `b`. A slider for `k` from 1 to 16 loads `1 + (2^k - 1) = 2^k` through `GET /api/abc`.

The pane shows `c`, `rad_abc`, display `quality`, `prime_shadows` for `a`, `b`, and `c` (`n`, `radical`, `prime_factors`, `distinct_primes`), and `alpoge_comparison` (`multiplier`, `quality_denominator`, `comparison_source`, `epistemic_status`, `bound_holds`). Copy states that the Wronskian proof does not lift to `Spec(Z)`: Frobenius exists only after reduction modulo `p`, and there is no absolute shtuka supplying the same radical bound. The Alpöge line is a numerical check against announced constants, not a proof of abc.
