"""Deterministic corpus_sync tests. No live network."""

from __future__ import annotations

import hashlib
import io
import json
import tarfile
from pathlib import Path

import httpx
import pytest
import yaml

from shadow_math.corpus_sync import main, run_sync

MINI_CATALOG = {
    "version": 1,
    "sources": [
        {
            "id": "alpoge-statements-only-2026-12",
            "track": "A",
            "kind": "archive",
            "artifact": "statements_only.tar.gz",
            "url": "https://example.test/statements_only.tar.gz",
            "git_ref": None,
            "epistemic_status": "unverified-announcement",
            "description": "Statement archive.",
        },
        {
            "id": "rubinstein-alpoge-41-detective",
            "track": "A",
            "kind": "web-index",
            "url": "https://example.test/index.html",
            "git_ref": None,
            "epistemic_status": "verified",
            "description": "Detective index.",
        },
        {
            "id": "openai-math-formalization-yaml",
            "track": "B",
            "kind": "git-file",
            "path": "lean/formalization.yaml",
            "url": "https://example.test/formalization.yaml",
            "git_ref": "main",
            "epistemic_status": "verified",
            "description": "Coverage table.",
        },
        {
            "id": "openai-math-main-tex-metadata",
            "track": "B",
            "kind": "git-file",
            "path": "build/main.tex",
            "url": "https://example.test/main.tex",
            "git_ref": "main",
            "epistemic_status": "verified",
            "description": "Paper metadata.",
        },
    ],
    "local_notes": [
        {
            "id": "track-a-primer",
            "track": "A",
            "path": "corpus/notes/track_a_primer.md",
            "epistemic_status": "mixed",
            "description": "Primer.",
        }
    ],
}

PRIMER = """# Primer

## Ostrowski

**Epistemic status:** `classical-theorem`

The product formula holds.

## Absolute shtuki

**Epistemic status:** `unverified-announcement`

Announced statements only.

## Shadow metaphor

**Epistemic status:** `speculative-analogy`

Not a theorem.
"""

LEAN_PROVED = """theorem wire_cost_half_perimeter : True := by
  trivial
def EXPLICIT_CONSTANT : Nat := 41
"""

LEAN_SORRY = """lemma finite_n_base : True := by
  sorry
"""

FORMALIZATION = """entries:
  - name: wire_cost_bound
    sorry: false
    status: proved
  - name: finite_n_gap
    sorry: true
    status: sorry
"""

MAIN_TEX = r"""
\title{Arithmetic Tensor Geometry}
\author{OpenAI}
\date{December 11, 2026}
"""

HTML_INDEX = """<html><body>
<a href="AbcConjecture.lean">AbcConjecture.lean</a>
<p>Theorem mason_stothers uses constant 41.</p>
</body></html>
"""


def _tar_gz() -> bytes:
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as archive:
        for name, text in (
            ("statements/WireCost.lean", LEAN_PROVED),
            ("statements/FiniteN.lean", LEAN_SORRY),
        ):
            payload = text.encode("utf-8")
            info = tarfile.TarInfo(name=name)
            info.size = len(payload)
            archive.addfile(info, io.BytesIO(payload))
    return buffer.getvalue()


BODIES = {
    "https://example.test/statements_only.tar.gz": _tar_gz(),
    "https://example.test/index.html": HTML_INDEX.encode("utf-8"),
    "https://example.test/formalization.yaml": FORMALIZATION.encode("utf-8"),
    "https://example.test/main.tex": MAIN_TEX.encode("utf-8"),
}


def _write_catalog(root: Path) -> None:
    corpus = root / "corpus"
    notes = corpus / "notes"
    notes.mkdir(parents=True)
    (corpus / "sources.yaml").write_text(yaml.safe_dump(MINI_CATALOG), encoding="utf-8")
    (notes / "track_a_primer.md").write_text(PRIMER, encoding="utf-8")


def _client(handler) -> httpx.Client:
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_manifest_sha256_and_retries(tmp_path: Path) -> None:
    _write_catalog(tmp_path)
    calls = {url: 0 for url in BODIES}

    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        calls[url] += 1
        if url.endswith("formalization.yaml") and calls[url] == 1:
            return httpx.Response(503, content=b"busy")
        body = BODIES[url]
        return httpx.Response(200, content=body)

    index = run_sync(tmp_path, client=_client(handler), sleeper=lambda _attempt: None)
    manifest = json.loads((tmp_path / "corpus" / "manifest.json").read_text(encoding="utf-8"))
    by_id = {entry["id"]: entry for entry in manifest["entries"]}
    assert set(by_id) == {source["id"] for source in MINI_CATALOG["sources"]}
    archive = by_id["alpoge-statements-only-2026-12"]
    payload = (tmp_path / archive["path"]).read_bytes()
    assert archive["sha256"] == hashlib.sha256(payload).hexdigest()
    assert archive["bytes"] == len(payload)
    assert archive["fetched_at"].endswith("+00:00")
    assert "T" in archive["fetched_at"]
    assert calls["https://example.test/formalization.yaml"] == 2
    assert index["mode"] == "online"
    names = {entry["name"] for entry in index["entries"]}
    assert "wire_cost_half_perimeter" in names
    assert "EXPLICIT_CONSTANT" in names
    assert "wire_cost_bound" in names
    assert "Arithmetic Tensor Geometry" in names
    assert "AbcConjecture.lean" in names


def test_offline_skips_network_and_records_epistemic_status(tmp_path: Path) -> None:
    _write_catalog(tmp_path)

    def handler(_request: httpx.Request) -> httpx.Response:
        raise AssertionError("offline sync must not perform HTTP")

    index = run_sync(tmp_path, offline=True, client=_client(handler))
    assert not (tmp_path / "corpus" / "manifest.json").exists()
    assert index["mode"] == "offline"
    on_disk = json.loads((tmp_path / "corpus" / "notes" / "index.json").read_text(encoding="utf-8"))
    assert on_disk["entries"]
    by_name = {entry["name"]: entry for entry in on_disk["entries"]}
    assert by_name["Ostrowski"]["epistemic_status"] == "classical-theorem"
    assert by_name["Ostrowski"]["claim_standing"] == "classical"
    assert by_name["Absolute shtuki"]["epistemic_status"] == "unverified-announcement"
    assert by_name["Absolute shtuki"]["claim_standing"] == "unverified"
    assert by_name["Shadow metaphor"]["epistemic_status"] == "speculative-analogy"
    assert by_name["Shadow metaphor"]["claim_standing"] == "speculative"
    source = by_name["alpoge-statements-only-2026-12"]
    assert source["epistemic_status"] == "unverified-announcement"
    assert source["claim_standing"] == "unverified"
    standings = {entry["claim_standing"] for entry in on_disk["entries"]}
    assert {"classical", "unverified", "speculative", "checked"} <= standings


def test_extracted_sorry_splits_checked_from_unverified(tmp_path: Path) -> None:
    _write_catalog(tmp_path)

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=BODIES[str(request.url)])

    index = run_sync(tmp_path, client=_client(handler), sleeper=lambda _attempt: None)
    by_id = {entry["id"]: entry for entry in index["entries"]}
    proved = by_id["alpoge-statements-only-2026-12:theorem:statements/WireCost.lean:wire_cost_half_perimeter"]
    sorry = by_id["alpoge-statements-only-2026-12:theorem:statements/FiniteN.lean:finite_n_base"]
    assert proved["epistemic_status"] == "verified"
    assert proved["claim_standing"] == "checked"
    assert sorry["epistemic_status"] == "unverified-announcement"
    assert sorry["claim_standing"] == "unverified"
    coverage_ok = by_id["openai-math-formalization-yaml:formalization:wire_cost_bound"]
    coverage_gap = by_id["openai-math-formalization-yaml:formalization:finite_n_gap"]
    assert coverage_ok["epistemic_status"] == "verified"
    assert coverage_gap["epistemic_status"] == "unverified-announcement"
    constant = by_id["alpoge-statements-only-2026-12:constant:statements/WireCost.lean:EXPLICIT_CONSTANT"]
    assert constant["value"] == "41"
    statement = by_id["alpoge-statements-only-2026-12:file:statements/WireCost.lean"]
    assert "wire_cost_half_perimeter" in statement["theorem_names"]
    assert statement["constants"][0]["value"] == "41"


def test_cli_offline(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _write_catalog(tmp_path)
    code = main(["--offline", "--project-root", str(tmp_path)])
    assert code == 0
    captured = capsys.readouterr()
    assert "index entries (offline)" in captured.out
    document = json.loads((tmp_path / "corpus" / "notes" / "index.json").read_text(encoding="utf-8"))
    assert all("epistemic_status" in entry for entry in document["entries"])
