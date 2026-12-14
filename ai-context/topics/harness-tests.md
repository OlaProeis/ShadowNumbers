---
id: harness-tests
description: Harness pytest baselines and anti-cheat
paths: harness/tests/test_harness.py
tags: harness
---

`harness/tests/test_harness.py` is outside pytest `testpaths` (`backend/` only); run it by path. Negative cases use a temp project root or monkeypatch so `research/` stays unchanged. See `docs/technical/harness-tests.md`.
