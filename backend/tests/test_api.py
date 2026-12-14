"""HTTP coverage for shadow_math.api using FastAPI TestClient (no network)."""

from fastapi.testclient import TestClient

from shadow_math import __version__
from shadow_math.api import app

client = TestClient(app)


def test_health() -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "version": __version__}


def test_cors_vite_origin() -> None:
    response = client.get("/api/health", headers={"Origin": "http://localhost:5173"})
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_corpus_index() -> None:
    response = client.get("/api/corpus")
    assert response.status_code == 200
    body = response.json()
    assert isinstance(body["entries"], list)
    assert body["entries"]


def test_corpus_search_and_track() -> None:
    response = client.get("/api/corpus/search", params={"q": "alpoge", "track": "A"})
    assert response.status_code == 200
    body = response.json()
    assert body["count"] >= 1
    assert all(hit["track"] == "A" for hit in body["hits"])
    assert all("alpoge" in hit["name"].casefold() or "alp" in hit.get("description", "").casefold() for hit in body["hits"])


def test_corpus_search_requires_query() -> None:
    response = client.get("/api/corpus/search")
    assert response.status_code == 422


def test_shadows_example() -> None:
    response = client.get(
        "/api/shadows",
        params={"numerator": 12, "denominator": 35, "primes": "2,3,5,7"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["x"] == "12/35"
    assert body["product_exact"] == "1/1"
    assert body["product_holds"] is True
    assert {place["prime"] for place in body["padic"]} >= {2, 3, 5, 7}


def test_shadows_rejects_zero_denominator_and_composite_prime() -> None:
    zero = client.get("/api/shadows", params={"numerator": 1, "denominator": 0})
    assert zero.status_code == 422
    composite = client.get(
        "/api/shadows",
        params={"numerator": 1, "denominator": 1, "primes": "4"},
    )
    assert composite.status_code == 422


def test_abc_reyssat_and_notable() -> None:
    response = client.get("/api/abc", params={"a": 2, "b": 6436341})
    assert response.status_code == 200
    body = response.json()
    assert body["a"] == 2
    assert body["b"] == 6436341
    assert body["c"] == body["a"] + body["b"]
    assert body["rad_abc"] > 1
    assert "alpoge_comparison" in body

    notable = client.get("/api/abc/notable")
    assert notable.status_code == 200
    ids = {item["id"] for item in notable.json()["triples"]}
    assert {"reyssat", "de-weger", "nitaj", "power-of-two"} <= ids


def test_abc_rejects_non_coprime_and_non_positive() -> None:
    shared = client.get("/api/abc", params={"a": 2, "b": 4})
    assert shared.status_code == 422
    negative = client.get("/api/abc", params={"a": 0, "b": 1})
    assert negative.status_code == 422


def test_mason_stothers_and_invalid_prime() -> None:
    ok = client.post("/api/mason-stothers", json={"a": "t", "b": "1"})
    assert ok.status_code == 200
    body = ok.json()
    assert body["c"]
    assert body["is_coprime"] is True
    assert isinstance(body["steps"], list)

    bad = client.post("/api/mason-stothers", json={"a": "t", "b": "1", "prime": 4})
    assert bad.status_code == 422
    missing = client.post("/api/mason-stothers", json={})
    assert missing.status_code == 422


def test_tensor_geometry_preset_points_and_dyadic() -> None:
    preset = client.post(
        "/api/tensor-geometry/analyze",
        json={"preset": "equilateral_triangle", "n": 1},
    )
    assert preset.status_code == 200
    geometry = preset.json()["geometry"]
    assert geometry["name"] == "equilateral_triangle"
    assert geometry["hyperedge_costs"][0]["half_perimeter"] == 1.5

    custom = client.post(
        "/api/tensor-geometry/analyze",
        json={
            "points": [
                {"label": "A", "x": 0, "y": 0},
                {"label": "B", "x": 1, "y": 0},
                {"label": "C", "x": 0, "y": 1},
            ],
            "hyperedges": [{"name": "I", "nodes": ["A", "B", "C"], "bond_dim": 2}],
            "eps": 0.5,
            "q": 1,
            "target": [4, 0],
            "approx": [0, 0],
        },
    )
    assert custom.status_code == 200
    payload = custom.json()
    assert payload["geometry"]["total_wire_cost"] >= 0
    assert payload["dyadic"]["q"] == 1
    assert "rel_l2_error" in payload["dyadic"]


def test_tensor_geometry_validation() -> None:
    empty = client.post("/api/tensor-geometry/analyze", json={})
    assert empty.status_code == 422
    bad_eps = client.post(
        "/api/tensor-geometry/analyze",
        json={
            "preset": "unit_square",
            "eps": -1,
            "q": 0,
            "target": [1],
            "approx": [1],
        },
    )
    assert bad_eps.status_code == 422


def test_lab_summary_and_attempts() -> None:
    summary = client.get("/api/lab/summary")
    assert summary.status_code == 200
    summary_body = summary.json()
    assert summary_body["source"] in {"live", "demo"}
    assert "attempt_count" in summary_body["summary"]

    attempts = client.get("/api/lab/attempts")
    assert attempts.status_code == 200
    attempts_body = attempts.json()
    assert attempts_body["source"] == summary_body["source"]
    assert isinstance(attempts_body["attempts"], list)
    assert attempts_body["attempts"]
