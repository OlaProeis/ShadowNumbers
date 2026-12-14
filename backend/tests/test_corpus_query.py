"""Offline corpus index load and search helpers. No network."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from shadow_math.corpus_sync import load_index, search_index

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_load_index_reads_committed_offline_index() -> None:
    index = load_index(REPO_ROOT)
    assert index["version"] == 1
    assert index["mode"] == "offline"
    assert isinstance(index["entries"], list)
    assert len(index["entries"]) >= 10
    on_disk = json.loads(
        (REPO_ROOT / "corpus" / "notes" / "index.json").read_text(encoding="utf-8")
    )
    assert index == on_disk


def test_load_index_rebuilds_when_missing(tmp_path: Path) -> None:
    corpus = tmp_path / "corpus"
    notes = corpus / "notes"
    notes.mkdir(parents=True)
    (corpus / "sources.yaml").write_text("version: 1\nsources: []\n", encoding="utf-8")
    index = load_index(tmp_path)
    assert index["mode"] == "offline"
    assert (notes / "index.json").is_file()
    assert index == json.loads((notes / "index.json").read_text(encoding="utf-8"))


SYNTHETIC_INDEX = {
    "version": 1,
    "entries": [
        {
            "id": "z-desc-only",
            "source_id": "s",
            "track": "A",
            "record_type": "source",
            "name": "alpha-source",
            "description": "mentions zebra keyword here",
        },
        {
            "id": "a-name-match",
            "source_id": "s",
            "track": "A",
            "record_type": "source",
            "name": "Zebra track A primer",
            "description": "unrelated body",
        },
        {
            "id": "b-track-b",
            "source_id": "s",
            "track": "B",
            "record_type": "source",
            "name": "Zebra geometry",
            "description": "track b only",
        },
        {
            "id": "lean:file:test.lean",
            "source_id": "s",
            "track": "A",
            "record_type": "lean-statement",
            "name": "test.lean",
            "theorem_names": ["FooTheorem", "ZebraLemma"],
            "constants": [{"name": "exponentCap", "value": "42"}],
        },
        {
            "id": "s:constant:test.lean:exponentCap",
            "source_id": "s",
            "track": "A",
            "record_type": "constant",
            "name": "exponentCap",
            "value": "42",
        },
    ],
}


def test_search_index_case_insensitive_and_track_filter() -> None:
    hits = search_index(SYNTHETIC_INDEX, "zebra")
    ids = [h["id"] for h in hits]
    assert ids == [
        "a-name-match",
        "b-track-b",
        "lean:file:test.lean",
        "z-desc-only",
    ]

    track_a = search_index(SYNTHETIC_INDEX, "zebra", track="A")
    assert [h["id"] for h in track_a] == [
        "a-name-match",
        "lean:file:test.lean",
        "z-desc-only",
    ]

    assert search_index(SYNTHETIC_INDEX, "ZEBRA", track="B") == [
        SYNTHETIC_INDEX["entries"][2],
    ]


def test_search_index_theorem_and_constant_fields() -> None:
    by_theorem = search_index(SYNTHETIC_INDEX, "FooTheorem")
    assert len(by_theorem) == 1
    assert by_theorem[0]["id"] == "lean:file:test.lean"

    by_const_name = search_index(SYNTHETIC_INDEX, "exponentCap")
    assert [h["id"] for h in by_const_name] == [
        "s:constant:test.lean:exponentCap",
        "lean:file:test.lean",
    ]

    by_const_value = search_index(SYNTHETIC_INDEX, "42")
    assert {h["id"] for h in by_const_value} == {
        "lean:file:test.lean",
        "s:constant:test.lean:exponentCap",
    }


def test_search_index_limit_and_empty_query() -> None:
    assert search_index(SYNTHETIC_INDEX, "zebra", limit=2) == search_index(
        SYNTHETIC_INDEX, "zebra"
    )[:2]
    assert search_index(SYNTHETIC_INDEX, "   ") == []
    assert search_index(SYNTHETIC_INDEX, "no-such-token-xyz") == []


def test_search_ranking_name_before_description() -> None:
    index = {
        "version": 1,
        "entries": [
            {
                "id": "1-desc",
                "track": "A",
                "name": "unrelated",
                "description": "needle appears in description",
            },
            {
                "id": "2-name",
                "track": "A",
                "name": "needle in name",
                "description": "other",
            },
        ],
    }
    assert [h["id"] for h in search_index(index, "needle")] == ["2-name", "1-desc"]


def test_search_on_committed_index_mason_track_a() -> None:
    index = load_index(REPO_ROOT)
    hits = search_index(index, "Mason", track="A", limit=10)
    assert hits
    assert all(h.get("track") == "A" for h in hits)
    assert any("Mason" in h.get("name", "") for h in hits)


def test_search_index_rejects_negative_limit() -> None:
    with pytest.raises(ValueError, match="limit"):
        search_index(SYNTHETIC_INDEX, "zebra", limit=-1)