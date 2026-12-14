"""FastAPI routes for corpus search, exact math, and the research lab."""

from __future__ import annotations

from fractions import Fraction
from pathlib import Path
from typing import Any, Literal

from fastapi import FastAPI, Query, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, field_validator

from shadow_math import __version__
from shadow_math.abc_engine import analyze_abc, get_notable_triples
from shadow_math.corpus_sync import load_index, search_index
from shadow_math.ledger_reader import read_lab
from shadow_math.mason_stothers import analyze_mason_stothers
from shadow_math.padic import adelic_shadows
from shadow_math.tensor_geometry import (
    Point2D,
    SharedIndexHyperedge,
    evaluate_dyadic_approximation,
    evaluate_tensor_network,
    preset_collinear,
    preset_equilateral_triangle,
    preset_regular_polygon,
    preset_unit_square,
)

_DEV_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "ws://localhost:5173",
    "ws://127.0.0.1:5173",
]

app = FastAPI(title="ShadowNumbers", version=__version__)
app.add_middleware(
    CORSMiddleware,
    allow_origins=_DEV_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class HealthResponse(BaseModel):
    status: Literal["ok"]
    version: str


class CorpusSearchQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")

    q: str = Field(min_length=1)
    track: str | None = None
    limit: int = Field(default=50, ge=0)


class ShadowQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")

    numerator: int
    denominator: int
    primes: str | None = None
    depth: int = Field(default=6, ge=0)

    @field_validator("denominator")
    @classmethod
    def denominator_nonzero(cls, value: int) -> int:
        if value == 0:
            raise ValueError("denominator must be non-zero")
        return value


class AbcQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")

    a: int = Field(ge=1)
    b: int = Field(ge=1)


class MasonStothersRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    a: str | list[Any]
    b: str | list[Any]
    prime: int | None = None
    var: str = "t"


class PointIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    label: str = Field(min_length=1)
    x: float
    y: float


class HyperedgeIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    nodes: list[str] = Field(min_length=1)
    bond_dim: int | None = Field(default=None, ge=1)


class TensorAnalyzeRequest(BaseModel):
    """Points and shared-index hyperedges, or a named preset, plus optional dyadic (n, eps, q)."""

    model_config = ConfigDict(extra="forbid")

    points: list[PointIn] = Field(default_factory=list)
    hyperedges: list[HyperedgeIn] = Field(default_factory=list)
    preset: Literal["equilateral_triangle", "unit_square", "regular_polygon", "collinear"] | None = None
    n: int = Field(default=1, ge=0)
    bond_dim: int | None = Field(default=None, ge=1)
    side: float = Field(default=1.0, gt=0)
    k: int = Field(default=6, ge=3)
    radius: float = Field(default=1.0, gt=0)
    length: float = Field(default=1.0, ge=0)
    num_points: int = Field(default=3, ge=2)
    name: str = "custom"
    eps: float | None = None
    q: int | None = Field(default=None, ge=0)
    target: list[Any] | None = None
    approx: list[Any] | None = None
    half_perimeter_delta: float | None = Field(default=None, ge=0)

    @field_validator("eps")
    @classmethod
    def eps_positive(cls, value: float | None) -> float | None:
        if value is not None and value <= 0:
            raise ValueError("eps must be a finite positive float")
        return value


def _error_body(detail: str) -> dict[str, Any]:
    return {"detail": detail}


@app.exception_handler(RequestValidationError)
async def request_validation_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    return JSONResponse(status_code=422, content={"detail": jsonable_encoder(exc.errors())})


@app.exception_handler(ValueError)
async def value_error_handler(request: Request, exc: ValueError) -> JSONResponse:
    return JSONResponse(status_code=422, content=_error_body(str(exc)))


@app.exception_handler(TypeError)
async def type_error_handler(request: Request, exc: TypeError) -> JSONResponse:
    return JSONResponse(status_code=422, content=_error_body(str(exc)))


def _parse_primes(raw: str | None) -> list[int] | None:
    if raw is None or not raw.strip():
        return None
    primes: list[int] = []
    for part in raw.split(","):
        token = part.strip()
        if not token:
            continue
        if token.startswith("+"):
            token = token[1:]
        if not token.isdigit():
            raise ValueError(f"primes must be a comma-separated list of prime integers, got {part!r}")
        primes.append(int(token))
    return primes or None


@app.get("/api/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(status="ok", version=__version__)


@app.get("/api/corpus")
def corpus() -> dict[str, Any]:
    return load_index()


@app.get("/api/corpus/search")
def corpus_search(
    q: str = Query(min_length=1),
    track: str | None = None,
    limit: int = Query(default=50, ge=0),
) -> dict[str, Any]:
    params = CorpusSearchQuery(q=q, track=track, limit=limit)
    index = load_index()
    hits = search_index(index, params.q, track=params.track, limit=params.limit)
    return {"query": params.q, "track": params.track, "count": len(hits), "hits": hits}


@app.get("/api/shadows")
def shadows(
    numerator: int,
    denominator: int,
    primes: str | None = None,
    depth: int = Query(default=6, ge=0),
) -> dict[str, Any]:
    params = ShadowQuery(numerator=numerator, denominator=denominator, primes=primes, depth=depth)
    return adelic_shadows(
        Fraction(params.numerator, params.denominator),
        _parse_primes(params.primes),
        depth=params.depth,
    )


@app.get("/api/abc")
def abc(a: int = Query(ge=1), b: int = Query(ge=1)) -> dict[str, Any]:
    params = AbcQuery(a=a, b=b)
    return analyze_abc(params.a, params.b)


@app.get("/api/abc/notable")
def abc_notable() -> dict[str, Any]:
    triples = get_notable_triples()
    return {"count": len(triples), "triples": triples}


@app.post("/api/mason-stothers")
def mason_stothers(body: MasonStothersRequest) -> dict[str, Any]:
    result = analyze_mason_stothers(body.a, body.b, prime=body.prime, var=body.var)
    return result.to_dict()


@app.post("/api/tensor-geometry/analyze")
def tensor_geometry_analyze(body: TensorAnalyzeRequest) -> dict[str, Any]:
    geometry = _tensor_geometry(body)
    dyadic = _tensor_dyadic(body, geometry)
    if geometry is None and dyadic is None:
        raise ValueError("provide a preset, points with hyperedges, or target/approx with eps and q")
    return {"geometry": geometry, "dyadic": dyadic}


def _tensor_geometry(body: TensorAnalyzeRequest) -> dict[str, Any] | None:
    preset = body.preset
    if preset == "equilateral_triangle":
        return preset_equilateral_triangle(body.side, n_bits=body.n, bond_dim=body.bond_dim).to_dict()
    if preset == "unit_square":
        return preset_unit_square(body.side, n_bits=body.n, bond_dim=body.bond_dim).to_dict()
    if preset == "regular_polygon":
        return preset_regular_polygon(body.k, radius=body.radius, n_bits=body.n, bond_dim=body.bond_dim).to_dict()
    if preset == "collinear":
        return preset_collinear(
            body.length,
            num_points=body.num_points,
            n_bits=body.n,
            bond_dim=body.bond_dim,
        ).to_dict()
    if not body.points and not body.hyperedges:
        return None
    if not body.points or not body.hyperedges:
        raise ValueError("points and hyperedges must be provided together")
    default_dim = body.bond_dim if body.bond_dim is not None else 1 << body.n
    points = tuple(Point2D(pt.label, pt.x, pt.y) for pt in body.points)
    edges = tuple(
        SharedIndexHyperedge(
            edge.name,
            tuple(edge.nodes),
            edge.bond_dim if edge.bond_dim is not None else default_dim,
        )
        for edge in body.hyperedges
    )
    return evaluate_tensor_network(points, edges, name=body.name).to_dict()


def _tensor_dyadic(body: TensorAnalyzeRequest, geometry: dict[str, Any] | None) -> dict[str, Any] | None:
    requested = body.eps is not None or body.q is not None or body.target is not None or body.approx is not None
    if not requested:
        return None
    if body.eps is None or body.q is None or body.target is None or body.approx is None:
        raise ValueError("dyadic analysis requires eps, q, target, and approx together")
    delta = body.half_perimeter_delta
    if delta is None and geometry is not None:
        costs = geometry.get("hyperedge_costs") or []
        if costs:
            delta = float(costs[0]["half_perimeter"])
    if delta is None:
        delta = 1.5
    metrics = evaluate_dyadic_approximation(
        body.target,
        body.approx,
        eps=body.eps,
        q=body.q,
        half_perimeter_delta=delta,
    )
    return metrics.to_dict()


@app.get("/api/lab/summary")
def lab_summary() -> dict[str, Any]:
    lab = read_lab()
    return {"source": lab["source"], "summary": lab["summary"]}


@app.get("/api/lab/attempts")
def lab_attempts() -> dict[str, Any]:
    lab = read_lab()
    return {"source": lab["source"], "attempts": lab["attempts"]}


# Vercel's build writes the Vite app to public/. Local uvicorn skips this when
# that directory is absent, so the Vite dev server on port 5173 stays the UI.
_STUDIO_DIR = Path(__file__).resolve().parents[2] / "public"
_STUDIO_INDEX = _STUDIO_DIR / "index.html"
_STUDIO_ASSETS = _STUDIO_DIR / "assets"

if _STUDIO_INDEX.is_file():

    @app.get("/", include_in_schema=False)
    def studio_index() -> FileResponse:
        return FileResponse(_STUDIO_INDEX)

    if _STUDIO_ASSETS.is_dir():
        app.mount(
            "/assets",
            StaticFiles(directory=str(_STUDIO_ASSETS)),
            name="studio-assets",
        )
