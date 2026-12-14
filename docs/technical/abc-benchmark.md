# Track A abc benchmark dataset

`harness/datasets/abc_benchmark.json` is the protected Track A set of coprime positive integer triples. It is data only: no geometry samples and no scoring code.

## Shape

The file has exactly four top-level keys, each a non-empty list of records:

| Key | Role |
|-----|------|
| `famous_high_q` | Published triples with reported quality above 1.4 (de Smit’s good-abc table), including Reyssat, de Weger, and Nitaj. |
| `parametric_families` | `1+(2^k-1)=2^k` (`k = 2..80`), Fibonacci, Lucas (only when `gcd = 1`), nine checked Fermat–Catalan power sums, and primitive Pythagorean square sums `(leg1^2, leg2^2, hyp^2)`. |
| `random_stratified` | Seed `20261214`. Decimal endpoints `1+(10^e-1)=10^e` for `e = 1..18`, plus uniform `c` in magnitude bands from `10` through `10^18`. |
| `holdout_adversarial` | Seed `91011407`. Odd prime powers, `3+(2^k-3)=2^k`, and consecutive summands. Disjoint from the other strata and not for baseline tuning. |

Each record stores JSON integers `a`, `b`, `c` with `0 < a ≤ b`, `a + b = c`, and `gcd(a, b) = 1` (hence `gcd(a, b, c) = 1`). Python’s `json` decoder keeps those integers exact, including values past `2^53`. Tags and a short `name` sit on every record. Famous rows also carry `reported_quality`, `discovered_by`, `factorization`, and `source`.

The same `(a, b, c)` is never repeated across strata. Insertion order is famous, then parametric, then random, then holdout, so a later stratum drops a triple that an earlier one already claimed.

## Counts

1121 triples: 240 famous (the incomplete “BIG” row in the source table is omitted), 407 parametric, 126 random, 348 holdout.

## Check

From the project root:

```bash
python -c "import json,math; d=json.load(open('harness/datasets/abc_benchmark.json',encoding='utf-8')); keys=('famous_high_q','parametric_families','random_stratified','holdout_adversarial'); assert set(d)==set(keys); n=0
for k in keys:
 assert d[k]
 for t in d[k]:
  a,b,c=t['a'],t['b'],t['c']; assert a>0 and b>0 and a+b==c and math.gcd(a,b)==1; n+=1
assert n>=400"
```
