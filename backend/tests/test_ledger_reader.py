"""Ledger reader: live Cyclopsctl fixtures and demo fallback."""

from __future__ import annotations

import json
from pathlib import Path

from shadow_math.ledger_reader import read_lab

REPO = Path(__file__).resolve().parents[2]


def _seed_root(tmp_path: Path) -> Path:
    (tmp_path / "corpus").mkdir()
    (tmp_path / "corpus" / "sources.yaml").write_text("version: 1\nsources: []\n", encoding="utf-8")
    return tmp_path


def _write_live(root: Path) -> None:
    objectives = {
        "version": 1,
        "tags": {
            "shadow-lab": {
                "measure": "python -m shadow_math.lab_score",
                "direction": "max",
                "maxAttempts": 8,
                "plateau": 3,
                "maxFailures": 2,
                "deadline": None,
                "status": "running",
                "reason": None,
                "barrenPlans": 0,
                "target": 400,
                "domain": "lean",
                "measurements": [
                    {
                        "n": 1,
                        "ok": True,
                        "score": 110.0,
                        "parts": {
                            "targets_total": 2,
                            "targets_proved": 1,
                            "lemmas_proved": 2,
                            "sorry_count": 4,
                        },
                        "log": None,
                        "at": "2026-12-14T12:00:00+00:00",
                        "tree": "abc111",
                        "hypothesis": "Prove the radical lemma and leave the quality bound as sorry.",
                        "strategy": "explore",
                        "constraints": {"build_ok": True, "no_cheat_axioms": True},
                    },
                    {
                        "n": 2,
                        "ok": True,
                        "score": 20.0,
                        "parts": {
                            "targets_total": 2,
                            "targets_proved": 0,
                            "lemmas_proved": 0,
                            "sorry_count": 9,
                        },
                        "log": None,
                        "at": "2026-12-14T12:05:00+00:00",
                        "tree": "def222",
                        "valid": False,
                        "constraints": {
                            "build_ok": True,
                            "no_cheat_axioms": False,
                            "no_forbidden_syntax": False,
                        },
                        "hypothesis": "Admit the target to inflate the score.",
                        "strategy": "exploit",
                    },
                ],
                "best": {
                    "n": 1,
                    "score": 110.0,
                    "tree": "abc111",
                    "at": "2026-12-14T12:00:00+00:00",
                },
            }
        },
    }
    obj_path = root / ".cyclopsctl" / "tasks" / "objectives.json"
    obj_path.parent.mkdir(parents=True)
    obj_path.write_text(json.dumps(objectives), encoding="utf-8")

    ledger = root / ".cyclopsctl" / "logs" / "iteration-ledger.jsonl"
    ledger.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        {
            "time": "2026-12-14T12:00:01+00:00",
            "tag": "shadow-lab",
            "kind": "measure",
            "n": 1,
            "attempt": 1,
            "diffstat": "lean/Radical.lean | 4 ++",
            "valid": True,
            "strategy": "explore",
        },
        {
            "time": "2026-12-14T12:04:00+00:00",
            "tag": "shadow-lab",
            "kind": "plan",
            "attempt": 2,
            "summary": "Try a shorter proof.",
            "hypothesis": "Admit the target to inflate the score.",
            "strategy": "exploit",
        },
        {
            "time": "2026-12-14T12:05:01+00:00",
            "tag": "shadow-lab",
            "kind": "measure",
            "n": 2,
            "attempt": 2,
            "diffstat": "lean/Radical.lean | 2 +-",
            "valid": False,
            "constraints": {
                "build_ok": True,
                "no_cheat_axioms": False,
                "no_forbidden_syntax": False,
            },
        },
        "not-json",
    ]
    ledger.write_text("\n".join(json.dumps(line) if isinstance(line, dict) else line for line in lines) + "\n", encoding="utf-8")

    experiments = root / "experiments"
    experiments.mkdir()
    (experiments / "counterexamples.jsonl").write_text(
        json.dumps(
            {
                "n": 2,
                "tag": "shadow-lab",
                "counterexamples": [
                    {"declaration": "shadow_lab.radical_bound", "reason": "native_decide on a sorry target"}
                ],
            }
        )
        + "\n",
        encoding="utf-8",
    )


def test_parses_live_objectives_ledger_and_experiments(tmp_path: Path) -> None:
    root = _seed_root(tmp_path)
    _write_live(root)

    lab = read_lab(root)

    assert lab["source"] == "live"
    assert lab["summary"]["status"] == "running"
    assert lab["summary"]["direction"] == "max"
    assert lab["summary"]["best_n"] == 1
    assert lab["summary"]["best_score"] == 110.0
    assert lab["summary"]["invalid_count"] == 1
    assert lab["summary"]["sorry_count"] == 9

    by_n = {item["n"]: item for item in lab["attempts"]}
    assert set(by_n) == {1, 2}

    first = by_n[1]
    assert first["is_best"] is True
    assert first["valid"] is True
    assert first["strategy"] == "explore"
    assert first["hypothesis"].startswith("Prove the radical")
    assert first["constraints"]["no_cheat_axioms"] is True
    assert first["diffstat"] == "lean/Radical.lean | 4 ++"
    assert first["targets_proved"] == 1
    assert first["lemmas_proved"] == 2
    assert first["sorry_count"] == 4
    assert first["attempt"] == 1

    second = by_n[2]
    assert second["is_best"] is False
    assert second["valid"] is False
    assert second["strategy"] == "exploit"
    assert second["constraints"]["no_forbidden_syntax"] is False
    assert second["parts"]["sorry_count"] == 9
    assert second["counterexamples"][0]["declaration"] == "shadow_lab.radical_bound"
    assert second["targets_proved"] == 0
    assert second["lemmas_proved"] == 0
    assert second["sorry_count"] == 9


def test_demo_fallback_when_objectives_absent(tmp_path: Path) -> None:
    root = _seed_root(tmp_path)
    # .cyclopsctl may exist without an objectives file; that still falls back.
    (root / ".cyclopsctl" / "logs").mkdir(parents=True)
    (root / ".cyclopsctl" / "logs" / "cycles.jsonl").write_text("{}\n", encoding="utf-8")
    demo_src = REPO / "experiments" / "demo_run.json"
    dest = root / "experiments" / "demo_run.json"
    dest.parent.mkdir()
    dest.write_text(demo_src.read_text(encoding="utf-8"), encoding="utf-8")

    lab = read_lab(root)

    assert lab["source"] == "demo"
    strategies = [item["strategy"] for item in lab["attempts"]]
    assert strategies == ["explore", "exploit", "falsify", "formalize"]
    invalid = [item for item in lab["attempts"] if item["valid"] is False]
    assert len(invalid) == 1
    assert invalid[0]["constraints"]["coprime_inputs"] is False
    assert invalid[0]["counterexamples"]
    best = [item for item in lab["attempts"] if item["is_best"]]
    assert len(best) == 1
    assert best[0]["n"] == 3
    assert {item["targets_proved"] for item in lab["attempts"]} >= {0, 2}
    assert all(item["sorry_count"] is not None for item in lab["attempts"])
    assert all(item["lemmas_proved"] is not None for item in lab["attempts"])
    assert lab["summary"]["best_score"] == 318.0


def test_empty_ledger_falls_back_to_demo(tmp_path: Path) -> None:
    root = _seed_root(tmp_path)
    obj = root / ".cyclopsctl" / "tasks" / "objectives.json"
    obj.parent.mkdir(parents=True)
    obj.write_text(
        json.dumps(
            {
                "version": 1,
                "tags": {
                    "shadow-lab": {
                        "measure": "python -m shadow_math.lab_score",
                        "direction": "max",
                        "status": "pending",
                        "measurements": [],
                        "best": None,
                    }
                },
            }
        ),
        encoding="utf-8",
    )
    ledger = root / ".cyclopsctl" / "logs" / "iteration-ledger.jsonl"
    ledger.parent.mkdir(parents=True, exist_ok=True)
    ledger.write_text("\n", encoding="utf-8")
    demo = {
        "attempts": [
            {
                "n": 1,
                "attempt": 1,
                "ok": True,
                "score": 1,
                "valid": True,
                "is_best": True,
                "strategy": "formalize",
                "hypothesis": "Seed.",
                "constraints": {"build_ok": True},
                "parts": {"targets_proved": 1, "lemmas_proved": 0, "sorry_count": 2},
                "counterexamples": [],
            }
        ]
    }
    demo_path = root / "experiments" / "demo_run.json"
    demo_path.parent.mkdir()
    demo_path.write_text(json.dumps(demo), encoding="utf-8")

    lab = read_lab(root)

    assert lab["source"] == "demo"
    assert lab["attempts"][0]["strategy"] == "formalize"
    assert lab["attempts"][0]["sorry_count"] == 2
    assert lab["summary"]["attempt_count"] == 1
