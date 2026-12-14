"""Fetch pinned corpus sources and build a searchable offline index.

Run from the repository root::

    python -m shadow_math.corpus_sync
    python -m shadow_math.corpus_sync --offline

Online mode downloads each ``url`` in ``corpus/sources.yaml`` into ``corpus/raw/``,
with timeouts and a short retry backoff, then writes SHA-256 provenance to
``corpus/manifest.json``. Both modes rebuild ``corpus/notes/index.json`` from
whatever raw artifacts are already on disk plus the local primers. Pass an
``httpx.Client`` (for example one backed by ``httpx.MockTransport``) to avoid
live network calls.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import tarfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlparse

import httpx
import yaml

MANIFEST_VERSION = 1
INDEX_VERSION = 1
MAX_ATTEMPTS = 3
DEFAULT_TIMEOUT = httpx.Timeout(30.0, connect=10.0)
USER_AGENT = "ShadowNumbers-corpus-sync/0.1 (research; polite retries)"

CHECKED_STATUSES = frozenset({"verified", "classical-theorem"})
UNVERIFIED_STATUSES = frozenset({"unverified-announcement"})
SPECULATIVE_STATUSES = frozenset({"speculative-analogy"})

CLAIM_STANDING = {
    "classical-theorem": "classical",
    "verified": "checked",
    "unverified-announcement": "unverified",
    "speculative-analogy": "speculative",
    "mixed": "mixed",
}

_HEADING = re.compile(r"^##\s+(.+?)\s*$", re.MULTILINE)
_EPISTEMIC = re.compile(
    r"\*\*Epistemic status(?:\s*\([^)]*\))?:\*\*\s*`([a-z0-9-]+)`",
    re.IGNORECASE,
)
_THEOREM = re.compile(
    r"^\s*(?:theorem|lemma)\s+([A-Za-z_][A-Za-z0-9_'.]*)",
    re.MULTILINE,
)
_EXPLICIT_CONST = re.compile(
    r"^\s*(?:def|abbrev)\s+([A-Za-z_][A-Za-z0-9_']*)\s*(?::[^=]+)?:=\s*(\d+)\b",
    re.MULTILINE,
)
_TEX_TITLE = re.compile(r"\\title\{([^{}]+)\}")
_TEX_AUTHOR = re.compile(r"\\author\{([^{}]+)\}")
_MD_TITLE = re.compile(r"^#\s+(.+?)\s*$", re.MULTILINE)
_HTML_LEAN = re.compile(r"""href=["']([^"']+\.lean)["']""", re.IGNORECASE)
_HTML_THEOREM = re.compile(
    r"\b(?:theorem|lemma)\s+([A-Za-z_][A-Za-z0-9_'.]*)",
    re.IGNORECASE,
)
_PROVED_MARKERS = frozenset({"proved", "verified", "checked", "sorry-free", "complete"})
_SORRY_MARKERS = frozenset({"sorry", "unproved", "incomplete", "open"})

Sleeper = Callable[[int], None]


def project_root_from(start: Path | None = None) -> Path:
    """Return the repo root that contains ``corpus/sources.yaml``."""
    cursor = (start or Path.cwd()).resolve()
    if cursor.is_file():
        cursor = cursor.parent
    for candidate in (cursor, *cursor.parents):
        if (candidate / "corpus" / "sources.yaml").is_file():
            return candidate
    raise FileNotFoundError(f"corpus/sources.yaml not found from {cursor}")


def load_catalog(root: Path) -> dict[str, Any]:
    path = root / "corpus" / "sources.yaml"
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("sources"), list):
        raise ValueError(f"{path} must be a mapping with a sources list")
    return data


def claim_standing(epistemic_status: str) -> str:
    """Map a badge to checked / unverified / speculative / classical / mixed."""
    if epistemic_status in CLAIM_STANDING:
        return CLAIM_STANDING[epistemic_status]
    if epistemic_status in CHECKED_STATUSES:
        return "checked"
    if epistemic_status in UNVERIFIED_STATUSES:
        return "unverified"
    if epistemic_status in SPECULATIVE_STATUSES:
        return "speculative"
    return "unspecified"


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def raw_filename(source: dict[str, Any]) -> str:
    artifact = source.get("artifact")
    if isinstance(artifact, str) and artifact:
        name = artifact
    elif isinstance(source.get("path"), str) and source["path"]:
        name = Path(source["path"]).name
    else:
        url = str(source.get("url") or "")
        name = Path(urlparse(url).path).name or "body"
    return f"{source['id']}--{name}"


def _default_sleeper(attempt: int) -> None:
    time.sleep(min(2**attempt, 8))


def fetch_bytes(client: httpx.Client, url: str, *, sleeper: Sleeper = _default_sleeper) -> bytes:
    """GET ``url`` with polite retries on transport errors and transient HTTP statuses."""
    retryable = {429, 500, 502, 503, 504}
    last_error: Exception | None = None
    for attempt in range(MAX_ATTEMPTS):
        try:
            response = client.get(url)
        except httpx.TransportError as exc:
            last_error = exc
            if attempt == MAX_ATTEMPTS - 1:
                raise
            sleeper(attempt)
            continue
        if response.status_code in retryable and attempt < MAX_ATTEMPTS - 1:
            sleeper(attempt)
            continue
        response.raise_for_status()
        return response.content
    if last_error is not None:
        raise last_error
    raise RuntimeError(f"failed to fetch {url}")


def _default_client() -> httpx.Client:
    return httpx.Client(
        timeout=DEFAULT_TIMEOUT,
        follow_redirects=True,
        headers={"User-Agent": USER_AGENT},
    )


def sync_sources(
    root: Path,
    *,
    client: httpx.Client,
    sleeper: Sleeper = _default_sleeper,
) -> dict[str, Any]:
    """Download pinned sources and write ``corpus/manifest.json``."""
    catalog = load_catalog(root)
    raw_dir = root / "corpus" / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    fetched_at = _utc_now()
    entries: list[dict[str, Any]] = []
    for source in catalog["sources"]:
        url = source.get("url")
        if not isinstance(url, str) or not url:
            raise ValueError(f"source {source.get('id')!r} is missing a url")
        payload = fetch_bytes(client, url, sleeper=sleeper)
        filename = raw_filename(source)
        relative = Path("corpus") / "raw" / filename
        destination = root / relative
        destination.write_bytes(payload)
        entries.append(
            {
                "id": source["id"],
                "track": source.get("track"),
                "kind": source.get("kind"),
                "url": url,
                "git_ref": source.get("git_ref"),
                "repo": source.get("repo"),
                "upstream_path": source.get("path"),
                "epistemic_status": source.get("epistemic_status"),
                "path": relative.as_posix(),
                "sha256": _sha256(payload),
                "bytes": len(payload),
                "fetched_at": fetched_at,
            }
        )
    manifest = {
        "version": MANIFEST_VERSION,
        "sources_version": catalog.get("version"),
        "generated_at": fetched_at,
        "entries": entries,
    }
    manifest_path = root / "corpus" / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def _entry(
    *,
    record_id: str,
    source_id: str,
    track: str | None,
    epistemic_status: str,
    record_type: str,
    name: str,
    **extra: Any,
) -> dict[str, Any]:
    item: dict[str, Any] = {
        "id": record_id,
        "source_id": source_id,
        "track": track,
        "epistemic_status": epistemic_status,
        "claim_standing": claim_standing(epistemic_status),
        "record_type": record_type,
        "name": name,
    }
    for key, value in extra.items():
        if value is not None and value != [] and value != "":
            item[key] = value
    return item


def _lean_records(
    source: dict[str, Any],
    filename: str,
    text: str,
) -> list[dict[str, Any]]:
    source_status = str(source.get("epistemic_status") or "unverified-announcement")
    theorems = _THEOREM.findall(text)
    constants = [
        {"name": name, "value": value} for name, value in _EXPLICIT_CONST.findall(text)
    ]
    records: list[dict[str, Any]] = []
    sorry_free = "sorry" not in text
    statement_status = "verified" if sorry_free else source_status
    records.append(
        _entry(
            record_id=f"{source['id']}:file:{filename}",
            source_id=source["id"],
            track=source.get("track"),
            epistemic_status=statement_status,
            record_type="lean-statement",
            name=Path(filename).name,
            filename=filename.replace("\\", "/"),
            theorem_names=theorems,
            constants=constants,
            sorry_free=sorry_free,
        )
    )
    for theorem in theorems:
        has_sorry = "sorry" in text
        records.append(
            _entry(
                record_id=f"{source['id']}:theorem:{filename}:{theorem}",
                source_id=source["id"],
                track=source.get("track"),
                epistemic_status="verified" if not has_sorry else source_status,
                record_type="theorem",
                name=theorem,
                filename=filename.replace("\\", "/"),
            )
        )
    for constant in constants:
        records.append(
            _entry(
                record_id=f"{source['id']}:constant:{filename}:{constant['name']}",
                source_id=source["id"],
                track=source.get("track"),
                epistemic_status=source_status,
                record_type="constant",
                name=constant["name"],
                filename=filename.replace("\\", "/"),
                value=constant["value"],
            )
        )
    return records


def _iter_lean_payloads(filename: str, payload: bytes) -> list[tuple[str, str]]:
    name = filename.lower()
    if name.endswith(".lean"):
        return [(filename, payload.decode("utf-8", errors="replace"))]
    if name.endswith(".tar.gz") or name.endswith(".tgz") or payload.startswith(b"\x1f\x8b"):
        found: list[tuple[str, str]] = []
        try:
            with tarfile.open(fileobj=io.BytesIO(payload), mode="r:*") as archive:
                for member in archive.getmembers():
                    if not member.isfile() or not member.name.endswith(".lean"):
                        continue
                    extracted = archive.extractfile(member)
                    if extracted is None:
                        continue
                    found.append((member.name, extracted.read().decode("utf-8", errors="replace")))
        except (tarfile.TarError, OSError):
            return []
        return found
    return []


def _formalization_nodes(node: Any, found: list[dict[str, Any]]) -> None:
    if isinstance(node, dict):
        label = node.get("name") or node.get("theorem") or node.get("lemma") or node.get("id")
        markers = {"sorry", "status", "proved", "coverage"}
        if isinstance(label, str) and markers.intersection(node):
            found.append(node)
        for value in node.values():
            _formalization_nodes(value, found)
    elif isinstance(node, list):
        for item in node:
            _formalization_nodes(item, found)


def _coverage_status(node: dict[str, Any], fallback: str) -> str:
    sorry = node.get("sorry")
    status = str(node.get("status") or node.get("coverage") or "").strip().lower()
    if sorry is True or node.get("proved") is False or status in _SORRY_MARKERS:
        return "unverified-announcement"
    if sorry is False or node.get("proved") is True or status in _PROVED_MARKERS:
        return "verified"
    if isinstance(sorry, int) and sorry > 0:
        return "unverified-announcement"
    if isinstance(sorry, int) and sorry == 0:
        return "verified"
    return fallback


def _extract_formalization(source: dict[str, Any], payload: bytes) -> list[dict[str, Any]]:
    try:
        document = yaml.safe_load(payload.decode("utf-8", errors="replace"))
    except yaml.YAMLError:
        return []
    nodes: list[dict[str, Any]] = []
    _formalization_nodes(document, nodes)
    records: list[dict[str, Any]] = []
    fallback = str(source.get("epistemic_status") or "verified")
    for node in nodes:
        name = str(node.get("name") or node.get("theorem") or node.get("lemma") or node.get("id"))
        status = _coverage_status(node, fallback)
        records.append(
            _entry(
                record_id=f"{source['id']}:formalization:{name}",
                source_id=source["id"],
                track=source.get("track"),
                epistemic_status=status,
                record_type="formalization",
                name=name,
                sorry=node.get("sorry"),
                coverage=node.get("status") or node.get("coverage"),
            )
        )
    return records


def _extract_tex(source: dict[str, Any], payload: bytes) -> list[dict[str, Any]]:
    text = payload.decode("utf-8", errors="replace")
    title_match = _TEX_TITLE.search(text)
    if title_match is None:
        return []
    title = " ".join(title_match.group(1).split())
    author_match = _TEX_AUTHOR.search(text)
    author = " ".join(author_match.group(1).split()) if author_match else None
    status = str(source.get("epistemic_status") or "verified")
    return [
        _entry(
            record_id=f"{source['id']}:paper-title",
            source_id=source["id"],
            track=source.get("track"),
            epistemic_status=status,
            record_type="paper-title",
            name=title,
            authors=author,
        )
    ]


def _extract_markdown_doc(source: dict[str, Any], payload: bytes) -> list[dict[str, Any]]:
    text = payload.decode("utf-8", errors="replace")
    title_match = _MD_TITLE.search(text)
    title = title_match.group(1).strip() if title_match else source["id"]
    status_match = _EPISTEMIC.search(text)
    status = status_match.group(1) if status_match else str(source.get("epistemic_status") or "verified")
    return [
        _entry(
            record_id=f"{source['id']}:document",
            source_id=source["id"],
            track=source.get("track"),
            epistemic_status=status,
            record_type="document",
            name=title,
        )
    ]


def _extract_html(source: dict[str, Any], payload: bytes) -> list[dict[str, Any]]:
    text = payload.decode("utf-8", errors="replace")
    status = str(source.get("epistemic_status") or "verified")
    records: list[dict[str, Any]] = []
    for href in _HTML_LEAN.findall(text):
        filename = href.split("/")[-1]
        records.append(
            _entry(
                record_id=f"{source['id']}:filename:{filename}",
                source_id=source["id"],
                track=source.get("track"),
                epistemic_status=status,
                record_type="statement-filename",
                name=filename,
                filename=filename,
            )
        )
    for theorem in dict.fromkeys(_HTML_THEOREM.findall(text)):
        records.append(
            _entry(
                record_id=f"{source['id']}:theorem:{theorem}",
                source_id=source["id"],
                track=source.get("track"),
                epistemic_status=status,
                record_type="theorem",
                name=theorem,
            )
        )
    return records


def extract_raw_records(source: dict[str, Any], filename: str, payload: bytes) -> list[dict[str, Any]]:
    """Pull searchable metadata out of one downloaded artifact."""
    source_id = str(source.get("id") or "")
    upstream = str(source.get("path") or "")
    lower_name = filename.lower()
    if source.get("kind") == "archive" or lower_name.endswith((".tar.gz", ".tgz", ".lean")):
        records: list[dict[str, Any]] = []
        for member_name, text in _iter_lean_payloads(filename, payload):
            records.extend(_lean_records(source, member_name, text))
        return records
    if "formalization" in source_id or upstream.endswith("formalization.yaml") or lower_name.endswith(
        ("formalization.yaml", "formalization.yml")
    ):
        return _extract_formalization(source, payload)
    if upstream.endswith(".tex") or lower_name.endswith(".tex"):
        return _extract_tex(source, payload)
    if source.get("kind") == "web-index" or lower_name.endswith((".html", ".htm")):
        return _extract_html(source, payload)
    if lower_name.endswith(".md") or upstream.endswith(".md"):
        return _extract_markdown_doc(source, payload)
    return []


def _primer_records(note: dict[str, Any], root: Path) -> list[dict[str, Any]]:
    relative = str(note.get("path") or "")
    path = root / relative
    if not path.is_file():
        return []
    text = path.read_text(encoding="utf-8")
    file_status = str(note.get("epistemic_status") or "mixed")
    records = [
        _entry(
            record_id=f"{note['id']}:primer",
            source_id=note["id"],
            track=note.get("track"),
            epistemic_status=file_status,
            record_type="primer",
            name=path.name,
            path=relative.replace("\\", "/"),
        )
    ]
    headings = list(_HEADING.finditer(text))
    for index, match in enumerate(headings):
        start = match.end()
        end = headings[index + 1].start() if index + 1 < len(headings) else len(text)
        body = text[start:end]
        badge = _EPISTEMIC.search(body)
        status = badge.group(1) if badge else file_status
        title = match.group(1).strip()
        records.append(
            _entry(
                record_id=f"{note['id']}:section:{index}",
                source_id=note["id"],
                track=note.get("track"),
                epistemic_status=status,
                record_type="primer-section",
                name=title,
                path=relative.replace("\\", "/"),
            )
        )
    return records


_SEARCH_FIELD_RANK = {
    "name": 0,
    "theorem": 1,
    "constant_name": 2,
    "constant_value": 3,
    "description": 4,
}


def load_index(root: Path | None = None) -> dict[str, Any]:
    """Load ``corpus/notes/index.json``, rebuilding offline if it is missing."""
    resolved = project_root_from(root).resolve()
    index_path = resolved / "corpus" / "notes" / "index.json"
    if index_path.is_file():
        data = json.loads(index_path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return data
        raise ValueError(f"{index_path} must contain a JSON object")
    return build_index(resolved, mode="offline")


def _search_haystacks(entry: dict[str, Any]) -> list[tuple[str, str]]:
    fields: list[tuple[str, str]] = []
    name = entry.get("name")
    if isinstance(name, str) and name:
        fields.append(("name", name))
    description = entry.get("description")
    if isinstance(description, str) and description:
        fields.append(("description", description))
    theorem_names = entry.get("theorem_names")
    if isinstance(theorem_names, list):
        for theorem in theorem_names:
            if isinstance(theorem, str) and theorem:
                fields.append(("theorem", theorem))
    constants = entry.get("constants")
    if isinstance(constants, list):
        for constant in constants:
            if not isinstance(constant, dict):
                continue
            c_name = constant.get("name")
            if isinstance(c_name, str) and c_name:
                fields.append(("constant_name", c_name))
            c_value = constant.get("value")
            if c_value is not None and c_value != "":
                fields.append(("constant_value", str(c_value)))
    if entry.get("record_type") == "constant":
        value = entry.get("value")
        if value is not None and value != "":
            fields.append(("constant_value", str(value)))
    return fields


def _best_search_rank(entry: dict[str, Any], needle: str) -> int | None:
    best: int | None = None
    for field, text in _search_haystacks(entry):
        if needle in text.casefold():
            rank = _SEARCH_FIELD_RANK.get(field, 99)
            best = rank if best is None else min(best, rank)
    return best


def search_index(
    index: dict[str, Any],
    query: str,
    *,
    track: str | None = None,
    limit: int = 50,
) -> list[dict[str, Any]]:
    """Return index entries matching a case-insensitive substring query."""
    if limit < 0:
        raise ValueError("limit must be non-negative")
    stripped = query.strip()
    if not stripped:
        return []
    needle = stripped.casefold()
    raw_entries = index.get("entries")
    if not isinstance(raw_entries, list):
        return []

    ranked: list[tuple[int, str, dict[str, Any]]] = []
    for entry in raw_entries:
        if not isinstance(entry, dict):
            continue
        if track is not None and entry.get("track") != track:
            continue
        match_rank = _best_search_rank(entry, needle)
        if match_rank is None:
            continue
        record_id = str(entry.get("id") or "")
        ranked.append((match_rank, record_id, entry))

    ranked.sort(key=lambda item: (item[0], item[1]))
    return [item[2] for item in ranked[:limit]]


def build_index(root: Path, *, mode: str) -> dict[str, Any]:
    """Build ``corpus/notes/index.json`` from the catalog, raw cache, and primers."""
    catalog = load_catalog(root)
    manifest_path = root / "corpus" / "manifest.json"
    by_id: dict[str, dict[str, Any]] = {}
    if manifest_path.is_file():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        for item in manifest.get("entries") or []:
            if isinstance(item, dict) and item.get("id"):
                by_id[str(item["id"])] = item

    entries: list[dict[str, Any]] = []
    for source in catalog["sources"]:
        status = str(source.get("epistemic_status") or "unverified-announcement")
        provenance = by_id.get(str(source["id"]))
        entries.append(
            _entry(
                record_id=f"{source['id']}:source",
                source_id=source["id"],
                track=source.get("track"),
                epistemic_status=status,
                record_type="source",
                name=source["id"],
                description=_squash(source.get("description")),
                sha256=None if provenance is None else provenance.get("sha256"),
                raw_path=None if provenance is None else provenance.get("path"),
            )
        )
        raw_path = _raw_path_for(root, source, provenance)
        if raw_path is not None and raw_path.is_file():
            payload = raw_path.read_bytes()
            entries.extend(extract_raw_records(source, raw_path.name, payload))

    for note in catalog.get("local_notes") or []:
        entries.extend(_primer_records(note, root))

    index = {
        "version": INDEX_VERSION,
        "sources_version": catalog.get("version"),
        "mode": mode,
        "generated_at": _utc_now(),
        "entries": entries,
    }
    destination = root / "corpus" / "notes" / "index.json"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(index, indent=2) + "\n", encoding="utf-8")
    return index


def _squash(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    text = " ".join(value.split())
    return text or None


def _raw_path_for(
    root: Path,
    source: dict[str, Any],
    provenance: dict[str, Any] | None,
) -> Path | None:
    if provenance and isinstance(provenance.get("path"), str):
        return root / provenance["path"]
    candidate = root / "corpus" / "raw" / raw_filename(source)
    if candidate.is_file():
        return candidate
    return None


def run_sync(
    root: Path | None = None,
    *,
    offline: bool = False,
    client: httpx.Client | None = None,
    sleeper: Sleeper = _default_sleeper,
) -> dict[str, Any]:
    """Fetch (unless ``offline``) and always rebuild the notes index."""
    resolved = (root or project_root_from()).resolve()
    if not offline:
        owns_client = client is None
        active = client or _default_client()
        try:
            sync_sources(resolved, client=active, sleeper=sleeper)
        finally:
            if owns_client:
                active.close()
    return build_index(resolved, mode="offline" if offline else "online")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Sync the ShadowNumbers research corpus.")
    parser.add_argument(
        "--offline",
        action="store_true",
        help="Rebuild corpus/notes/index.json from local files without downloading.",
    )
    parser.add_argument(
        "--project-root",
        type=Path,
        default=None,
        help="Repository root containing corpus/sources.yaml (default: discover from cwd).",
    )
    args = parser.parse_args(argv)
    root = args.project_root.resolve() if args.project_root else project_root_from()
    index = run_sync(root, offline=args.offline)
    print(f"wrote {len(index['entries'])} index entries ({index['mode']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
