import { useEffect, useMemo, useRef, useState, type PointerEvent } from "react";
import {
  ApiClientError,
  formatApiErrorDetail,
  postTensorGeometryAnalyze,
  type TensorAnalyzeRequest,
  type TensorAnalyzeResponse,
  type TensorPoint,
  type TensorPreset,
} from "../api/client";

const DEBOUNCE_MS = 80;
const REGULAR_K = 5;

type Vertex = TensorPoint;

const PRESETS: { id: TensorPreset; label: string }[] = [
  { id: "equilateral_triangle", label: "Equilateral triangle" },
  { id: "unit_square", label: "Unit square" },
  { id: "regular_polygon", label: "Regular pentagon" },
  { id: "collinear", label: "Collinear" },
];

function dist(a: Vertex, b: Vertex): number {
  return Math.hypot(b.x - a.x, b.y - a.y);
}

function cross(o: Vertex, a: Vertex, b: Vertex): number {
  return (a.x - o.x) * (b.y - o.y) - (a.y - o.y) * (b.x - o.x);
}

/** Andrew's monotone chain. Matches shadow_math.tensor_geometry.convex_hull_2d. */
function convexHull(points: Vertex[]): Vertex[] {
  const unique = new Map<string, Vertex>();
  for (const point of points) {
    unique.set(`${point.x},${point.y}`, point);
  }
  const sorted = [...unique.values()].sort((a, b) => a.x - b.x || a.y - b.y);
  if (sorted.length <= 1) {
    return sorted;
  }
  const lower: Vertex[] = [];
  for (const point of sorted) {
    while (lower.length >= 2 && cross(lower[lower.length - 2], lower[lower.length - 1], point) <= 1e-12) {
      lower.pop();
    }
    lower.push(point);
  }
  const upper: Vertex[] = [];
  for (const point of [...sorted].reverse()) {
    while (upper.length >= 2 && cross(upper[upper.length - 2], upper[upper.length - 1], point) <= 1e-12) {
      upper.pop();
    }
    upper.push(point);
  }
  return lower.slice(0, -1).concat(upper.slice(0, -1));
}

function halfPerimeter(points: Vertex[]): number {
  const hull = convexHull(points);
  if (hull.length <= 1) {
    return 0;
  }
  let perimeter = 0;
  for (let i = 0; i < hull.length; i += 1) {
    perimeter += dist(hull[i], hull[(i + 1) % hull.length]);
  }
  return 0.5 * perimeter;
}

function presetPoints(preset: TensorPreset): Vertex[] {
  if (preset === "equilateral_triangle") {
    return [
      { label: "A", x: 0, y: 0 },
      { label: "B", x: 1, y: 0 },
      { label: "C", x: 0.5, y: Math.sqrt(3) / 2 },
    ];
  }
  if (preset === "unit_square") {
    return [
      { label: "A", x: 0, y: 0 },
      { label: "B", x: 1, y: 0 },
      { label: "C", x: 1, y: 1 },
      { label: "D", x: 0, y: 1 },
    ];
  }
  if (preset === "regular_polygon") {
    return Array.from({ length: REGULAR_K }, (_, i) => ({
      label: `V${i}`,
      x: Math.cos((2 * Math.PI * i) / REGULAR_K),
      y: Math.sin((2 * Math.PI * i) / REGULAR_K),
    }));
  }
  return [
    { label: "P0", x: 0, y: 0 },
    { label: "P1", x: 0.5, y: 0 },
    { label: "P2", x: 1, y: 0 },
  ];
}

function edgeName(preset: TensorPreset | null, count: number): string {
  if (preset === "equilateral_triangle") return "I_tri";
  if (preset === "unit_square") return "I_square";
  if (preset === "regular_polygon") return `I_${REGULAR_K}gon`;
  if (preset === "collinear") return "I_collinear";
  return count > 0 ? "I_custom" : "I";
}

function nextLabel(points: Vertex[]): string {
  const used = new Set(points.map((point) => point.label));
  for (let i = 0; i < points.length + 2; i += 1) {
    const label = `P${i}`;
    if (!used.has(label)) {
      return label;
    }
  }
  return `P${points.length}`;
}

function readNumber(record: Record<string, unknown> | null, key: string): number | null {
  if (!record) return null;
  const value = record[key];
  return typeof value === "number" && Number.isFinite(value) ? value : null;
}

function readCosts(geometry: Record<string, unknown> | null): { name: string; half: number }[] {
  const raw = geometry?.hyperedge_costs;
  if (!Array.isArray(raw)) return [];
  return raw.flatMap((item) => {
    if (!item || typeof item !== "object") return [];
    const row = item as Record<string, unknown>;
    const half = row.half_perimeter;
    if (typeof half !== "number") return [];
    return [{ name: String(row.name ?? "I"), half }];
  });
}

export default function TensorWireCanvas() {
  const [preset, setPreset] = useState<TensorPreset | null>("equilateral_triangle");
  const [points, setPoints] = useState<Vertex[]>(() => presetPoints("equilateral_triangle"));
  const [nBits, setNBits] = useState(1);
  const [eps, setEps] = useState(0.5);
  const [qBits, setQBits] = useState(1);
  const [dyadicOn, setDyadicOn] = useState(false);
  const [selected, setSelected] = useState<string | null>(null);
  const [response, setResponse] = useState<TensorAnalyzeResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const svgRef = useRef<SVGSVGElement | null>(null);
  const dragLabel = useRef<string | null>(null);
  const pending = useRef<{ label: string; x: number; y: number } | null>(null);
  const frame = useRef<number | null>(null);

  const bondDim = 1 << nBits;
  const previewHalf = useMemo(() => halfPerimeter(points), [points]);
  const previewWire = previewHalf * nBits;
  const hull = useMemo(() => convexHull(points), [points]);

  const request = useMemo<TensorAnalyzeRequest>(() => {
    const body: TensorAnalyzeRequest = { n: nBits };
    if (preset) {
      body.preset = preset;
      if (preset === "regular_polygon") {
        body.k = REGULAR_K;
      }
    } else {
      body.name = "custom";
      body.points = points;
      body.hyperedges = [
        {
          name: edgeName(null, points.length),
          nodes: points.map((point) => point.label),
          bond_dim: bondDim,
        },
      ];
    }
    if (dyadicOn) {
      const scale = 1 << Math.min(nBits, 16);
      body.eps = eps;
      body.q = qBits;
      body.target = [scale, 0];
      body.approx = [0, 0];
    }
    return body;
  }, [preset, points, nBits, bondDim, dyadicOn, eps, qBits]);

  useEffect(() => {
    let cancelled = false;
    const handle = window.setTimeout(() => {
      postTensorGeometryAnalyze(request)
        .then((body) => {
          if (!cancelled) {
            setResponse(body);
            setError(null);
          }
        })
        .catch((err: unknown) => {
          if (cancelled) return;
          if (err instanceof ApiClientError) {
            setError(formatApiErrorDetail(err.detail));
          } else {
            setError(err instanceof Error ? err.message : "Tensor geometry request failed");
          }
        });
    }, DEBOUNCE_MS);
    return () => {
      cancelled = true;
      window.clearTimeout(handle);
    };
  }, [request]);

  useEffect(() => {
    return () => {
      if (frame.current !== null) {
        cancelAnimationFrame(frame.current);
      }
    };
  }, []);

  function applyPreset(next: TensorPreset) {
    setPreset(next);
    setPoints(presetPoints(next));
    setSelected(null);
  }

  function markCustom(next: Vertex[]) {
    setPreset(null);
    setPoints(next);
  }

  function clientToWorld(clientX: number, clientY: number): { x: number; y: number } | null {
    const svg = svgRef.current;
    if (!svg) return null;
    const point = svg.createSVGPoint();
    point.x = clientX;
    point.y = clientY;
    const matrix = svg.getScreenCTM();
    if (!matrix) return null;
    const world = point.matrixTransform(matrix.inverse());
    return { x: world.x, y: -world.y };
  }

  function scheduleDrag(label: string, x: number, y: number) {
    pending.current = { label, x, y };
    if (frame.current !== null) return;
    frame.current = requestAnimationFrame(() => {
      frame.current = null;
      const move = pending.current;
      if (!move) return;
      setPoints((current) => {
        const next = current.map((vertex) =>
          vertex.label === move.label ? { ...vertex, x: move.x, y: move.y } : vertex,
        );
        return next;
      });
      setPreset(null);
    });
  }

  function onPointerDown(label: string, event: PointerEvent<SVGCircleElement>) {
    event.currentTarget.setPointerCapture(event.pointerId);
    dragLabel.current = label;
    setSelected(label);
  }

  function onPointerMove(event: PointerEvent<SVGSVGElement>) {
    const label = dragLabel.current;
    if (!label) return;
    const world = clientToWorld(event.clientX, event.clientY);
    if (!world) return;
    scheduleDrag(label, world.x, world.y);
  }

  function onPointerUp() {
    dragLabel.current = null;
    pending.current = null;
  }

  function addVertex() {
    const label = nextLabel(points);
    const anchor = points[points.length - 1] ?? { label, x: 0, y: 0 };
    markCustom([...points, { label, x: anchor.x + 0.25, y: anchor.y + 0.25 }]);
    setSelected(label);
  }

  function removeSelected() {
    if (points.length <= 2) return;
    const label = selected ?? points[points.length - 1].label;
    markCustom(points.filter((point) => point.label !== label));
    setSelected(null);
  }

  const geometry = response?.geometry ?? null;
  const costs = readCosts(geometry);
  const authoritativeHalf = costs[0]?.half ?? null;
  const authoritativeWire = readNumber(geometry, "total_wire_cost");
  const relL2 = readNumber(response?.dyadic ?? null, "rel_l2_error");
  const wireName = edgeName(preset, points.length);

  const bounds = points.reduce(
    (box, point) => ({
      minX: Math.min(box.minX, point.x),
      minY: Math.min(box.minY, point.y),
      maxX: Math.max(box.maxX, point.x),
      maxY: Math.max(box.maxY, point.y),
    }),
    { minX: Infinity, minY: Infinity, maxX: -Infinity, maxY: -Infinity },
  );
  const pad = 0.35;
  const minX = Number.isFinite(bounds.minX) ? bounds.minX - pad : -1;
  const maxX = Number.isFinite(bounds.maxX) ? bounds.maxX + pad : 1;
  const minY = Number.isFinite(bounds.minY) ? bounds.minY - pad : -1;
  const maxY = Number.isFinite(bounds.maxY) ? bounds.maxY + pad : 1;
  const viewBox = `${minX} ${-maxY} ${Math.max(maxX - minX, 0.1)} ${Math.max(maxY - minY, 0.1)}`;
  const hullPath = hull
    .map((point, index) => `${index === 0 ? "M" : "L"} ${point.x} ${-point.y}`)
    .concat(hull.length > 1 ? "Z" : "")
    .join(" ");

  return (
    <section className="w-full space-y-4" aria-label="Tensor wire canvas" data-testid="tensor-wire-canvas">
      <header className="space-y-2">
        <h2 className="text-2xl font-semibold tracking-tight">Tensor wires</h2>
        <p className="max-w-3xl text-sm text-[color:var(--color-studio-muted)]">
          Drag vertices to reshape the shared-index hyperedge. The hull and wire cost update locally;
          the analyze route confirms half-perimeter and simultaneous (R, 2-adic) error.
        </p>
      </header>

      <div className="flex flex-wrap gap-2" role="group" aria-label="Geometry presets">
        {PRESETS.map((item) => (
          <button
            key={item.id}
            type="button"
            aria-pressed={preset === item.id}
            className="rounded border border-[color:var(--color-studio-border)] px-3 py-1 font-mono text-xs"
            onClick={() => applyPreset(item.id)}
          >
            {item.label}
          </button>
        ))}
        <button type="button" className="rounded border px-3 py-1 font-mono text-xs" onClick={addVertex}>
          Add vertex
        </button>
        <button
          type="button"
          className="rounded border px-3 py-1 font-mono text-xs"
          onClick={removeSelected}
          disabled={points.length <= 2}
        >
          Remove vertex
        </button>
      </div>

      <svg
        ref={svgRef}
        data-testid="wire-svg"
        viewBox={viewBox}
        className="h-72 w-full rounded border border-[color:var(--color-studio-border)] bg-black/20"
        onPointerMove={onPointerMove}
        onPointerUp={onPointerUp}
        onPointerLeave={onPointerUp}
      >
        {points.length >= 2 ? (
          <path
            data-testid="hyperedge-wires"
            d={points
              .map((point, index) => `${index === 0 ? "M" : "L"} ${point.x} ${-point.y}`)
              .join(" ")}
            fill="none"
            stroke="currentColor"
            strokeOpacity={0.45}
            strokeWidth={0.02}
          />
        ) : null}
        {hull.length >= 2 ? (
          <path data-testid="convex-hull" d={hullPath} fill="none" stroke="currentColor" strokeWidth={0.03} />
        ) : null}
        {points.map((point) => (
          <g key={point.label}>
            <circle
              data-testid={`vertex-${point.label}`}
              cx={point.x}
              cy={-point.y}
              r={selected === point.label ? 0.07 : 0.05}
              fill="currentColor"
              onPointerDown={(event) => onPointerDown(point.label, event)}
            />
            <text x={point.x + 0.08} y={-point.y - 0.08} fontSize={0.12} fill="currentColor">
              {point.label}
            </text>
          </g>
        ))}
      </svg>

      <dl className="grid gap-2 font-mono text-xs sm:grid-cols-2">
        <div data-testid="preview-half-perimeter">
          <dt>preview {wireName} half-perimeter</dt>
          <dd>{previewHalf.toFixed(6)}</dd>
        </div>
        <div data-testid="preview-wire-cost">
          <dt>preview total wire cost</dt>
          <dd>{previewWire.toFixed(6)}</dd>
        </div>
        <div data-testid="authoritative-half-perimeter">
          <dt>hyperedge half-perimeter</dt>
          <dd>{authoritativeHalf === null ? "…" : authoritativeHalf}</dd>
        </div>
        <div data-testid="authoritative-wire-cost">
          <dt>total wire cost</dt>
          <dd>{authoritativeWire === null ? "…" : authoritativeWire}</dd>
        </div>
        <div data-testid="rel-l2-error">
          <dt>rel_l2_error</dt>
          <dd>{relL2 === null ? "—" : relL2}</dd>
        </div>
      </dl>

      <div className="flex flex-wrap gap-4 text-xs">
        <label className="flex flex-col gap-1 font-mono">
          n
          <input
            data-testid="slider-n"
            type="range"
            min={0}
            max={12}
            step={1}
            value={nBits}
            onChange={(event) => setNBits(Number(event.target.value))}
          />
          <span>{nBits}</span>
        </label>
        <label className="flex items-center gap-2 font-mono">
          <input
            data-testid="dyadic-toggle"
            type="checkbox"
            checked={dyadicOn}
            onChange={(event) => setDyadicOn(event.target.checked)}
          />
          (R, 2-adic)
        </label>
        <label className="flex flex-col gap-1 font-mono">
          eps
          <input
            data-testid="slider-eps"
            type="range"
            min={0.05}
            max={2}
            step={0.05}
            value={eps}
            disabled={!dyadicOn}
            onChange={(event) => setEps(Number(event.target.value))}
          />
          <span>{eps}</span>
        </label>
        <label className="flex flex-col gap-1 font-mono">
          q
          <input
            data-testid="slider-q"
            type="range"
            min={0}
            max={16}
            step={1}
            value={qBits}
            disabled={!dyadicOn}
            onChange={(event) => setQBits(Number(event.target.value))}
          />
          <span>{qBits}</span>
        </label>
      </div>
      {error ? <p className="text-sm text-red-400">{error}</p> : null}
    </section>
  );
}
