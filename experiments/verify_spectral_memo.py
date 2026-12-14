"""One-off check that spectral_functional memoization returns identical ranks faster on repeat."""

from __future__ import annotations

import sys
import time
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
from fractions import Fraction

import numpy as np

from research.track_b_tensor_bound import spectral_functional

rng = np.random.default_rng(42)
ints = rng.integers(1, 5, size=(3, 3, 3))
seeded = np.asarray(
    [[[Fraction(int(ints[i, j, k])) for k in range(3)] for j in range(3)] for i in range(3)],
    dtype=object,
)

eye2 = np.array(
    [[Fraction(1), Fraction(0)], [Fraction(0), Fraction(1)]],
    dtype=object,
)
copy3 = np.full((2, 2, 2), Fraction(0), dtype=object)
copy3[(0, 0, 0)] = Fraction(1)
copy3[(1, 1, 1)] = Fraction(1)
kron = np.kron(eye2, copy3)

for label, tensor in (("seeded_order3", seeded), ("kron_eye2_copy3", kron)):
    t0 = time.perf_counter()
    first = spectral_functional(tensor)
    t1 = time.perf_counter()
    second = spectral_functional(tensor)
    t2 = time.perf_counter()
    assert first == second, (label, first, second)
    assert t2 - t1 < t1 - t0, (label, t1 - t0, t2 - t1)
    print(f"{label}: phi_S={first}, cold={t1 - t0:.4f}s, warm={t2 - t1:.6f}s")

print("ok")