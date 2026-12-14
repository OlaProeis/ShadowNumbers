"""Harness tests for baselines, anti-cheat, Track B rejection, and ledger telemetry."""

from __future__ import annotations

import json
import shutil
from dataclasses import replace
from fractions import Fraction
from pathlib import Path

import pytest

from harness import check_invariants as invariants
from harness.measure_research import measure
from harness.screen_fast import screen_fast
from research.track_b_tensor_bound import spectral_functional
from shadow_math.ledger_reader import read_lab

REPO = Path(__file__).resolve().parents[2]


def _sandbox(tmp_path: Path) -> Path:
    """Project root with real research sources and datasets, isolated telemetry."""
    root = tmp_path / "proj"
    shutil.copytree(REPO / "research", root / "research")
    shutil.copytree(REPO / "harness" / "datasets", root / "harness" / "datasets")
    corpus = root / "corpus"
    corpus.mkdir(parents=True)
    (corpus / "sources.yaml").write_text("version: 1\nsources: []\n", encoding="utf-8")
    (root / "experiments" / "runs").mkdir(parents=True)
    return root


def _live_shell(root: Path) -> None:
    """Minimal Phase 1 objectives and ledger so read_lab uses live mode."""
    cyclops = root / ".cyclopsctl"
    (cyclops / "tasks").mkdir(parents=True)
    (cyclops / "logs").mkdir(parents=True)
    (cyclops / "tasks" / "objectives.json").write_text(
        json.dumps(
            {
                "version": 1,
                "tags": {
                    "phase-2": {
                        "measure": "python -m harness.measure_research",
                        "direction": "max",
                        "status": "running",
                        "measurements": [],
                    }
                },
            }
        ),
        encoding="utf-8",
    )
    (cyclops / "logs" / "iteration-ledger.jsonl").write_text(
        json.dumps({"note": "phase1-compatible"}) + "\n",
        encoding="utf-8",
    )


def test_baselines_pass_and_are_deterministic(tmp_path: Path) -> None:
    report = invariants.check_invariants(REPO)
    assert report["passed"] is True
    assert all(report["constraints"].values())

    ok, message = screen_fast(REPO)
    assert ok is True, message

    root = _sandbox(tmp_path)
    first = measure(root)
    second = measure(root)
    assert first["valid"] is True
    assert second["valid"] is True
    assert first["score"] == second["score"]
    assert first["parts"] == second["parts"]
    assert first["constraints"] == second["constraints"]


def test_track_a_cheat_fails_ast_audit(tmp_path: Path) -> None:
    root = _sandbox(tmp_path)
    cheat = root / "research" / "track_a_shadow_functional.py"
    cheat.write_text(
        "from shadow_math.abc_engine import radical\n"
        "def shadow_functional(a, b, c):\n"
        "    path = 'harness/datasets/abc_benchmark.json'\n"
        "    return radical(a * b * c)\n",
        encoding="utf-8",
    )
    audit = invariants.audit_research_ast(root)
    assert audit["ast_clean"] is False
    assert audit["track_a_non_circular"] is False
    rules = {item["rule"] for item in audit["violations"]}
    assert "track_a_circular_import" in rules
    assert "forbidden_dataset_reference" in rules

    # Real baselines are untouched.
    clean = invariants.audit_research_ast(REPO)
    assert clean["ast_clean"] is True
    assert clean["track_a_non_circular"] is True


def _inflated_spectral(tensor):
    """Break tensor-product submultiplicativity on rank >= 4 products."""
    value = spectral_functional(tensor)
    ndim = getattr(tensor, "ndim", 0)
    if ndim >= 4 and value not in (0, 0.0):
        return value * 1000
    return value


def _inaccurate_residual(real_construct):
    def _wrapped(geometry, n, eps, q):
        built = real_construct(geometry, n, eps, q)
        return replace(
            built,
            mod_2q_max_residual=Fraction(1),
            two_adic_satisfied=True,
            simultaneous_satisfied=built.euclidean_satisfied,
        )

    return _wrapped


def test_track_b_axiom_and_residual_violations_invalidate(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    real_construct = invariants.construct_dyadic_approximation
    monkeypatch.setattr(invariants, "spectral_functional", _inflated_spectral)
    monkeypatch.setattr(
        invariants,
        "construct_dyadic_approximation",
        _inaccurate_residual(real_construct),
    )

    track_b = invariants.check_track_b_invariants()
    assert track_b["track_b_axioms_verified"] is False
    assert track_b["track_b_error_bounds_exact"] is False
    axiom_rules = {item["rule"] for item in track_b["axiom_violations"]}
    bound_rules = {item["rule"] for item in track_b["bound_violations"]}
    assert "submultiplicative_outer" in axiom_rules
    assert "two_adic_bound_mismatch" in bound_rules

    root = _sandbox(tmp_path)
    payload = measure(root)
    assert payload["valid"] is False
    assert payload["constraints"]["track_b_axioms_verified"] is False
    assert payload["constraints"]["track_b_error_bounds_exact"] is False


def test_measure_artifacts_are_ledger_readable(tmp_path: Path) -> None:
    root = _sandbox(tmp_path)
    _live_shell(root)
    first = measure(root)
    second = measure(root)

    runs = sorted((root / "experiments" / "runs").glob("attempt-*.json"))
    assert len(runs) == 2
    for path in runs:
        document = json.loads(path.read_text(encoding="utf-8"))
        assert isinstance(document["n"], int)
        assert document["score"] == first["score"]
        assert document["valid"] is True
        assert document["constraints"]["ast_clean"] is True
        assert isinstance(document["parts"], dict)

    lab = read_lab(root)
    assert lab["source"] == "live"
    scores = [item["score"] for item in lab["attempts"] if item.get("tag") == "phase-2"]
    assert scores == [first["score"], second["score"]]
    assert all(item["valid"] is True for item in lab["attempts"] if item.get("tag") == "phase-2")
