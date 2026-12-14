import katex from "katex";
import { useCallback, useEffect, useMemo, useRef, useState, type FormEvent } from "react";
import {
  ApiClientError,
  formatApiErrorDetail,
  getAbcNotable,
  getLabAttempts,
  getShadows,
  primePower,
  type AbcNotableTriple,
  type LabAttemptsResponse,
  type PadicPlace,
  type ShadowsResponse,
} from "../api/client";

type Lens = "intuition" | "formal";

type Rational = { numerator: number; denominator: number };
type Mode = "Explore" | "Reconstruct" | "Hypotheses";
type Model = "Line" | "Circle" | "Helix";
type Plane = { prime: number; norm: string; digits: number[] };

const PAIRS = [
  [0, 1],
  [0, 2],
  [1, 2],
] as const;
const LETTERS = ["A", "B", "C"];
const INKS = ["#ffc681", "#65f3db", "#c1abff"];
const TAU = Math.PI * 2;
const abs = (n: bigint) => (n < 0n ? -n : n);
const planeName = (p: number) => (p ? `${p}-adic` : "Real");
const short = (s: string) => s.replace(/\/1$/, "");

function fraction(n: bigint, d: bigint) {
  let a = abs(n),
    b = d;
  while (b) [a, b] = [b, a % b];
  return short(`${n / a}/${d / a}`);
}

// All coordinates share a denominator. Only the final drawing uses floating point.
function distance(delta: bigint, denominator: bigint, prime: number) {
  if (!prime || !delta) return fraction(delta, denominator);
  const p = BigInt(prime);
  return fraction(primePower(denominator, p), primePower(delta, p));
}

function minima(weights: bigint[]) {
  const min = weights.reduce((a, b) => (a < b ? a : b));
  return weights.flatMap((weight, i) => (weight === min ? [i] : []));
}

function closest(deltas: bigint[], prime: number) {
  if (!prime || deltas.includes(0n)) return minima(deltas);
  // The larger the dividing prime power, the smaller the p-adic distance.
  return minima(deltas.map((delta) => -primePower(delta, BigInt(prime))));
}

function modelClosest(deltas: bigint[], d: bigint, model: Model, period: number) {
  const k = BigInt(period);
  const turn = k * d;
  return minima(
    deltas.map((delta) => {
      const phase = delta % turn;
      const arc = phase < turn - phase ? phase : turn - phase;
      if (model === "Line") return delta;
      if (model === "Circle") return arc;
      // Unroll a cylinder of circumference k with a rise of one per turn.
      return (arc * k) ** 2n + delta ** 2n;
    }),
  );
}

function pairNames(indices: number[]) {
  return indices.map((i) => PAIRS[i].map((j) => LETTERS[j]).join("–")).join(", ");
}

function runTriples(lab: LabAttemptsResponse) {
  return lab.attempts
    .slice()
    .reverse()
    .flatMap((attempt) =>
      (attempt.counterexamples ?? []).flatMap((example) => {
        if (!example || typeof example !== "object") return [];
        const row = "witness" in example ? example.witness : example;
        if (!row || typeof row !== "object") return [];
        const { a, b, c } = row as Record<string, unknown>;
        if (
          typeof a !== "number" ||
          typeof b !== "number" ||
          typeof c !== "number" ||
          ![a, b, c].every(Number.isSafeInteger)
        )
          return [];
        return [
          { a, b, c, label: `${attempt.tag ?? "Run"} #${attempt.n ?? attempt.attempt} · ${a}, ${b}, ${c}` },
        ];
      }),
    );
}

const DEFAULT_PRIMES = "2,3,5,7";
const FIXED_PRESETS: { label: string; numerator: number; denominator: number }[] = [
  { label: "12/1", numerator: 12, denominator: 1 },
  { label: "360/1", numerator: 360, denominator: 1 },
  { label: "2^10/3^5", numerator: 2 ** 10, denominator: 3 ** 5 },
];

function gcd(a: number, b: number): number {
  let x = Math.abs(a);
  let y = Math.abs(b);
  while (y !== 0) {
    const t = y;
    y = x % y;
    x = t;
  }
  return x || 1;
}

function normalize(numerator: number, denominator: number): Rational {
  if (!Number.isInteger(numerator) || !Number.isInteger(denominator) || denominator === 0) {
    return { numerator, denominator };
  }
  const sign = denominator < 0 ? -1 : 1;
  const g = gcd(numerator, denominator);
  return {
    numerator: (sign * numerator) / g,
    denominator: (sign * denominator) / g,
  };
}

function readQueryRational(): Rational {
  const params = new URLSearchParams(window.location.search);
  const numerator = Number(params.get("numerator"));
  const denominator = Number(params.get("denominator"));
  if (Number.isSafeInteger(numerator) && Number.isSafeInteger(denominator) && denominator !== 0) {
    return normalize(numerator, denominator);
  }
  return { numerator: 12, denominator: 1 };
}

function Tex({ tex }: { tex: string }) {
  const html = katex.renderToString(tex, { throwOnError: false, displayMode: false });
  return <span dangerouslySetInnerHTML={{ __html: html }} />;
}

function placeNormTex(place: PadicPlace): string {
  return `|x|_{${place.prime}} = ${place.norm.replace("/", "\\,/")}`;
}

function resolveNotableTriple(
  triple: AbcNotableTriple,
): { id: string; a: number; b: number; c: number; label: string } | null {
  if (typeof triple.a === "number" && typeof triple.b === "number" && typeof triple.c === "number") {
    const label =
      typeof triple.label === "string"
        ? triple.label
        : typeof triple.name === "string"
          ? `${triple.name} (${triple.a}+${triple.b}=${triple.c})`
          : `${triple.a}+${triple.b}=${triple.c}`;
    return { id: triple.id, a: triple.a, b: triple.b, c: triple.c, label };
  }
  const examples = triple.examples;
  if (Array.isArray(examples)) {
    const picked = [...examples]
      .reverse()
      .find(
        (ex): ex is Record<string, unknown> =>
          typeof ex === "object" &&
          ex !== null &&
          typeof (ex as Record<string, unknown>).a === "number" &&
          typeof (ex as Record<string, unknown>).b === "number" &&
          typeof (ex as Record<string, unknown>).c === "number",
      );
    if (picked) {
      const a = picked.a as number;
      const b = picked.b as number;
      const c = picked.c as number;
      const name = typeof triple.name === "string" ? triple.name : triple.id;
      return { id: triple.id, a, b, c, label: `${name} (${a}+${b}=${c})` };
    }
  }
  return null;
}

// A highlighted path through successive unit digits. Large primes only draw a
// sample of the unused branches, never an array of size p.
function trace(plane: Plane, x: string, zoom: boolean) {
  const { prime, digits } = plane;
  if (!prime) {
    const [n, d] = x.split("/").map(Number);
    const value = n / d;
    const unit = 10 ** Math.floor(Math.log10(Math.abs(value) || 1));
    const limit = [1, 2, 5, 10].find((step) => step * unit >= Math.abs(value))! * unit;
    const end = (96 * value) / limit;
    return {
      end: [end, 7],
      drawing: (
        <g>
          <path d="M-110 7H110m-5 -4 5 4-5 4M-105 3l-5 4 5 4" stroke="currentColor" fill="none" />
          {Array.from({ length: 21 }, (_, i) => (
            <path key={i} d={`M${(i - 10) * 9.6} 7v${i % 5 ? 4 : 9}`} stroke="currentColor" />
          ))}
          <path d={`M0 7H${end}`} stroke="currentColor" strokeWidth="3" />
          <g fontSize="10" textAnchor="middle" fill="#c6d7e9">
            <text x="-93" y="32">
              −{limit}
            </text>
            <text y="32">0</text>
            <text x="93" y="32">
              {limit}
            </text>
          </g>
        </g>
      ),
    };
  }
  const steps = digits.slice(0, zoom ? 6 : 4);
  let cx = 0,
    cy = -29;
  let parents = [0];
  const branches = steps.map((digit, i) => {
    const from = `M${cx} ${cy}`;
    const fullLevel = prime ** (i + 1) <= 32;
    const width = fullLevel ? (210 * (prime - 1)) / prime ** (i + 1) : Math.max(14, 80 * 0.65 ** i);
    const left = (parent: number) => Math.min(106 - width, Math.max(-106, parent - width / 2));
    const y = cy + 74 / steps.length;
    const count = Math.min(9, prime);
    const edges: string[] = [];
    parents = (fullLevel ? parents : [cx]).flatMap((parent) =>
      Array.from({ length: count }, (_, j) => {
        const tx = left(parent) + (width * j) / (count - 1);
        edges.push(`M${parent} ${cy}L${tx} ${y}`);
        return tx;
      }),
    );
    cx = left(cx) + (width * digit) / (prime - 1);
    cy = y;
    return (
      <g key={i}>
        <path d={edges.join("")} stroke="currentColor" opacity=".48" strokeWidth=".9" fill="none" />
        <path d={`${from}L${cx} ${cy}`} stroke="currentColor" strokeWidth="1.8" />
        <circle cx={cx} cy={cy} r="2.3" fill="currentColor" />
      </g>
    );
  });
  return { end: [cx, cy], drawing: branches };
}

function SourceMesh({ angle, model }: { angle: number; model: Model | null }) {
  // Illustrative wire surfaces only. The model comparisons use exact distances.
  const lines = Array.from({ length: 19 }, (_, i) => {
    const t = i / 18;
    return Array.from({ length: 65 }, (_, j) => {
      const u = j / 64;
      let a = TAU * u + angle;
      let radius = 66 * Math.sin(Math.PI * t);
      let height = 74 * Math.cos(Math.PI * t) + 13 * Math.sin(3 * a + 6 * t);
      if (model === "Line") {
        radius = 145 * (u - 0.5);
        height = 12 * (t - 0.5);
        a = angle + 0.5;
      } else if (model === "Circle" || model === "Helix") {
        radius = 67 + 10 * (t - 0.5);
        if (model === "Helix") a += 2 * TAU * u;
        height = model === "Circle" ? 0 : 124 * (u - 0.5);
      } else {
        radius *= 1 + 0.23 * Math.cos(3 * a + 8 * t);
      }
      const px = radius * Math.cos(a);
      const py = height * 0.85 + 0.41 * radius * Math.sin(a);
      return `${px.toFixed(1)},${py.toFixed(1)}`;
    }).join(" ");
  });
  return (
    <g className="shadow-core" transform="rotate(-19)">
      <circle r="110" fill="url(#core-light)" />
      <g className={model ? "" : "shadow-drift"}>
        {lines.map((points, i) => (
          <polyline
            key={i}
            points={points}
            fill="none"
            stroke={i < 9 ? "#8affef" : "#a992ff"}
            strokeWidth="1.3"
            opacity={0.35 + (i % 4) * 0.13}
          />
        ))}
      </g>
    </g>
  );
}

type OrbitProps = {
  planes: Plane[];
  x: string;
  focus: number;
  zoom: boolean;
  hidden: boolean;
  revealed: number[];
  model: Model | null;
  onPlane: (prime: number) => void;
  onBack: () => void;
};

function Orbit({ planes, x, focus, zoom, hidden, revealed, model, onPlane, onBack }: OrbitProps) {
  const [angle, setAngle] = useState(0);
  const drag = useRef<{ start: number; angle: number; moved: boolean } | null>(null);
  const visible = planes.slice(0, 5);
  if (!visible.some((p) => p.prime === focus)) {
    visible[visible.length - 1] = planes.find((p) => p.prime === focus)!;
  }
  const sheets = visible
    .map((plane, i) => {
      const a = angle + (TAU * i) / visible.length;
      const depth = -Math.cos(a);
      const scale = zoom ? 3.15 : 0.97 + 0.09 * depth;
      const tx = zoom ? 500 : 500 + 352 * Math.sin(a);
      const ty = zoom ? 275 : 275 + 188 * depth;
      const skew = zoom ? 0 : -0.12 * Math.sin(a);
      const { drawing, end } = hidden ? { drawing: null, end: [0, 0] } : trace(plane, x, zoom);
      const lit = !hidden || revealed.includes(plane.prime);
      const selected = plane.prime === focus && lit;
      const color = selected ? "#68ffe4" : ["#92caff", "#bfa4ff", "#ffca86", "#78cfff", "#f4a9e7"][i];
      const norm = short(plane.norm);
      const normLabel = norm.length > 12 && !zoom ? `${norm.slice(0, 9)}…` : norm;
      return {
        depth,
        plane,
        beam: lit && !zoom && (
          <g key={plane.prime} stroke={color}>
            <path
              d={`M500 275L${tx + scale * end[0]} ${ty + skew * end[0] + scale * end[1]}`}
              strokeWidth={selected ? 2.3 : 1.3}
              opacity={selected ? 0.95 : 0.55}
            />
          </g>
        ),
        face: (
          <g
            key={plane.prime}
            transform={`matrix(${scale} ${skew} 0 ${scale} ${tx} ${ty})`}
            color={color}
            className="shadow-plane"
            onClick={() => {
              if (!drag.current?.moved) onPlane(plane.prime);
            }}
          >
            <title>
              {lit ? `${planeName(plane.prime)} size: ${norm}` : `Reveal ${planeName(plane.prime)}`}
            </title>
            <rect
              x="-126"
              y="-69"
              width="252"
              height="138"
              rx="8"
              fill="url(#plane-glass)"
              stroke="currentColor"
              strokeOpacity={selected ? 1 : 0.58}
              strokeWidth={selected ? 2 : 1}
            />
            <rect x="-125" y="-68" width="250" height="136" rx="8" fill="currentColor" opacity=".055" />
            <text
              x="-112"
              y="-45"
              fill="currentColor"
              fontWeight="600"
              fontSize={Math.min(zoom ? 11 : 18, 178 / planeName(plane.prime).length)}
            >
              {planeName(plane.prime)}
            </text>
            <text
              x="112"
              y="-45"
              fill="#ecf5ff"
              textAnchor="end"
              fontSize={Math.min(zoom ? 10 : 17, 176 / normLabel.length)}
            >
              {lit ? normLabel : "?"}
            </text>
            {lit && !hidden ? (
              <>
                {drawing}
                <circle cx={end[0]} cy={end[1]} r="10" fill="currentColor" opacity=".22" />
                <circle cx={end[0]} cy={end[1]} r="4" stroke="white" fill="currentColor" />
                {zoom && (
                  <text y="61" fontSize="7" textAnchor="middle" fill="white">
                    {plane.prime ? `digits → ${plane.digits.join(" · ")}` : `x = ${short(x)}`}
                  </text>
                )}
              </>
            ) : (
              <text y="15" textAnchor="middle" fill="currentColor" fontSize={lit ? 19 : 15}>
                {lit ? "Size revealed" : "+ Reveal size"}
              </text>
            )}
          </g>
        ),
      };
    })
    .sort((a, b) => a.depth - b.depth);

  return (
    <div className="shadow-viewport">
      <svg
        viewBox="0 0 1000 550"
        className={zoom ? "is-zoomed" : ""}
        aria-label={zoom ? `${planeName(focus)} plane` : "Shadow orbit. Use left and right arrows to rotate."}
        tabIndex={0}
        onKeyDown={(e) => {
          if (e.key === "Escape") onBack();
          if (!zoom && (e.key === "ArrowLeft" || e.key === "ArrowRight")) {
            e.preventDefault();
            setAngle((a) => a + ((e.key === "ArrowLeft" ? -1 : 1) * TAU) / visible.length);
          }
        }}
        onPointerDown={(e) => {
          if (zoom) return;
          drag.current = { start: e.clientX, angle, moved: false };
        }}
        onPointerMove={(e) => {
          const start = drag.current;
          if (!start || !e.buttons) return;
          const dx = e.clientX - start.start;
          if (Math.abs(dx) < 4 && !start.moved) return;
          if (!start.moved) e.currentTarget.setPointerCapture(e.pointerId);
          start.moved = true;
          setAngle(start.angle + (dx * TAU) / e.currentTarget.clientWidth);
        }}
        onPointerCancel={() => {
          drag.current = null;
        }}
        onPointerUp={() => {
          if (!drag.current?.moved) drag.current = null;
        }}
      >
        <defs>
          <linearGradient id="plane-glass" x2="0.75" y2="1">
            <stop stopColor="#152941" stopOpacity=".95" />
            <stop offset="1" stopColor="#091323" stopOpacity=".86" />
          </linearGradient>
          <radialGradient id="core-light">
            <stop stopColor="#6cdafa" stopOpacity=".44" />
            <stop offset="1" stopColor="#7863fc" stopOpacity="0" />
          </radialGradient>
        </defs>
        {zoom ? (
          sheets.find((s) => s.plane.prime === focus)?.face
        ) : (
          <>
            <g stroke="#87baf0" fill="none" opacity=".22">
              {[0.55, 0.76, 1, 1.08].map((r) => (
                <ellipse
                  key={r}
                  cx="500"
                  cy="275"
                  rx={352 * r}
                  ry={188 * r}
                  strokeDasharray={r === 1 ? undefined : "3 6"}
                />
              ))}
            </g>
            {sheets.map((s) => s.beam)}
            <g transform="translate(500 275)">
              {hidden ? (
                <text textAnchor="middle" y="23" fill="#b2c5dd" fontSize="72">
                  ?
                </text>
              ) : (
                <SourceMesh angle={angle} model={model} />
              )}
              <text textAnchor="middle" y="100" fontSize="15" fill="#dfd5ff">
                {hidden ? "Hidden value" : model ? `Toy ${model.toLowerCase()}` : "Source?"}
              </text>
            </g>
            {sheets.map((s) => s.face)}
          </>
        )}
      </svg>
      <div className="shadow-tools">
        {zoom ? (
          <button onClick={onBack}>← All planes</button>
        ) : (
          <>
            <span>Drag to orbit · {hidden ? "choose a clue" : "select a plane to enter"}</span>
            <button onClick={() => setAngle(0)}>Reset orbit</button>
          </>
        )}
      </div>
    </div>
  );
}

function Reconstruction({
  n,
  d,
  revealed,
  planes,
  reset,
}: {
  n: bigint;
  d: bigint;
  revealed: number[];
  planes: Plane[];
  reset: () => void;
}) {
  const first = (abs(n) / 12n) * 12n;
  const candidates = Array.from({ length: 12 }, (_, i) => first + BigInt(i))
    .flatMap((v) => (v ? [-v, v] : [v]))
    .map((value) => ({
      value: fraction(value, d),
      possible: revealed.every((p) => distance(abs(value), d, p) === distance(abs(n), d, p)),
    }));
  const left = candidates.filter((v) => v.possible);
  const [solved, setSolved] = useState(false);
  return (
    <>
      <h3>Which values still fit?</h3>
      <p>Reveal one size at a time. Each clue rules out incompatible values in this sample.</p>
      <strong aria-live="polite">
        {left.length} of {candidates.length} candidates left
      </strong>
      <div className="shadow-candidates">
        {candidates.map(({ value, possible }) => (
          <span key={value} data-possible={possible}>
            {value}
          </span>
        ))}
      </div>
      {revealed.length > 0 && (
        <p>
          {left.length === 2 && n !== 0n
            ? "Only opposite signs remain. No absolute value can tell them apart."
            : revealed.length === planes.length
              ? "These are all the matches in this sample."
              : "A size measures distance to zero, not direction."}
        </p>
      )}
      <div className="flex flex-wrap gap-2">
        <button onClick={() => setSolved(true)}>Show answer</button>
        <button
          onClick={() => {
            setSolved(false);
            reset();
          }}
        >
          Hide all
        </button>
      </div>
      {solved && <strong>The input was {fraction(n, d)}.</strong>}
    </>
  );
}

function Neighbors({
  deltas,
  d,
  focus,
  labels,
}: {
  deltas: bigint[];
  d: bigint;
  focus: number;
  labels: string[];
}) {
  const best = closest(deltas, focus);
  // A schematic grouping, not a linear scale. Keep coincident/very close
  // numbers distinguishable, and preserve point identity through transitions.
  const order =
    best.length === 1 ? [...PAIRS[best[0]], 3 - PAIRS[best[0]][0] - PAIRS[best[0]][1]] : [0, 1, 2];
  const positions = best.length === 1 ? [14, 36, 86] : [14, 50, 86];
  return (
    <>
      <h3>Who’s closest?</h3>
      <div className="shadow-neighbors" aria-hidden="true">
        {LETTERS.map((letter, i) => (
          <span key={letter} style={{ left: `${positions[order.indexOf(i)]}%`, color: INKS[i] }}>
            {letter}
          </span>
        ))}
      </div>
      <div className="flex flex-wrap gap-x-4 gap-y-1 font-mono">
        {labels.map((label, i) => (
          <span key={i} style={{ color: INKS[i] }}>
            {LETTERS[i]} = {label}
          </span>
        ))}
      </div>
      <strong aria-live="polite" data-testid="closest">
        {planeName(focus)} · {best.length === 3 ? "All pairs tie" : `${pairNames(best)} closest`}
      </strong>
      <div className="shadow-distances">
        {deltas.map((delta, i) => (
          <div key={i} data-nearest={best.includes(i)}>
            <span>{pairNames([i])}</span>
            <span>{distance(delta, d, focus)}</span>
          </div>
        ))}
      </div>
      <p>
        {focus
          ? `The more factors of ${focus} in the difference, the closer the pair. Factors in the denominator count against them.`
          : "On the number line, the smallest absolute difference wins. Switch to a prime to change the rule."}
      </p>
    </>
  );
}

function Explorer({
  shadows,
  peers,
  mode,
}: {
  shadows: ShadowsResponse;
  peers: [number, number];
  mode: Mode;
}) {
  const [primary, setPrimary] = useState(0);
  const [entered, setEntered] = useState(false);
  const [revealed, setRevealed] = useState<number[]>([]);
  const [model, setModel] = useState<Model>("Circle");
  const [period, setPeriod] = useState(8);
  const [n, d] = shadows.x.split("/").map(BigInt);
  const points = [BigInt(peers[0]) * d, n, BigInt(peers[1]) * d];
  const deltas = PAIRS.map(([a, b]) => abs(points[a] - points[b]));
  const planes: Plane[] = [{ prime: 0, norm: shadows.infinity_norm, digits: [] }, ...shadows.padic];
  const focus = planes.some((p) => p.prime === primary) ? primary : 0;
  const hidden = mode === "Reconstruct";
  const toy = mode === "Hypotheses";
  const predicted = modelClosest(deltas, d, model, period);
  const matches = planes.filter(({ prime }) => closest(deltas, prime).join() === predicted.join());

  function choose(prime: number) {
    setPrimary(prime);
    if (hidden && !revealed.includes(prime)) setRevealed([...revealed, prime]);
  }

  return (
    <div className="shadow-explorer">
      <div className="min-w-0">
        <Orbit
          planes={planes}
          x={shadows.x}
          focus={focus}
          zoom={entered && !hidden}
          hidden={hidden}
          revealed={revealed}
          model={toy ? model : null}
          onPlane={(p) => {
            choose(p);
            if (!hidden) setEntered(!entered);
          }}
          onBack={() => setEntered(false)}
        />
        <div className="shadow-caption">
          {hidden
            ? "Only absolute values are clues. The signed number and its digits are hidden."
            : entered
              ? focus
                ? "Highlighted path: successive base-p digits starting at the valuation. Unused branches are sampled for large primes."
                : "Position shows the sign. The size in the corner ignores it."
              : "The center is an illustration, not a known higher-dimensional object. The sizes on the planes are exact."}
        </div>
      </div>
      <aside>
        <div className="shadow-kicker">{hidden ? "Reveal a clue" : "Perspective"}</div>
        <div className="flex flex-wrap gap-1.5" role="group" aria-label="Perspectives">
          {planes.map(({ prime, norm }) => (
            <button
              key={prime}
              aria-pressed={hidden ? revealed.includes(prime) : focus === prime}
              onClick={() => choose(prime)}
            >
              {planeName(prime)}
              {hidden && revealed.includes(prime) ? ` · ${short(norm)}` : ""}
            </button>
          ))}
        </div>
        {hidden ? (
          <Reconstruction n={n} d={d} planes={planes} revealed={revealed} reset={() => setRevealed([])} />
        ) : toy ? (
          <>
            <h3>Test a toy geometry</h3>
            <p>
              Speculative analogy only. Which views predict the same closest pair for these three numbers?
            </p>
            <div className="flex flex-wrap gap-1">
              {(["Line", "Circle", "Helix"] as const).map((name) => (
                <button key={name} aria-pressed={model === name} onClick={() => setModel(name)}>
                  {name}
                </button>
              ))}
            </div>
            {model !== "Line" && (
              <label>
                Units per turn: {period}
                <input
                  type="range"
                  className="block w-full"
                  min="2"
                  max="24"
                  value={period}
                  onChange={(e) => setPeriod(Number(e.target.value))}
                />
              </label>
            )}
            <p>
              {model === "Line"
                ? "Ordinary distance along a straight line."
                : model === "Circle"
                  ? "Wrap the line around a circle and measure the shorter arc."
                  : "Rise one unit per turn. Measure the shortest path on the cylinder’s surface."}
            </p>
            <span className="font-mono">
              {points.map((v, i) => `${LETTERS[i]} = ${fraction(v, d)}`).join(" · ")}
            </span>
            <strong aria-live="polite">
              {model}: {pairNames(predicted)} closest
            </strong>
            <p>
              Same closest pairs: {matches.map((p) => planeName(p.prime)).join(", ") || "none"}. A match here
              doesn’t imply a common source.
            </p>
          </>
        ) : (
          <>
            <Neighbors deltas={deltas} d={d} focus={focus} labels={points.map((v) => fraction(v, d))} />
            <button onClick={() => setEntered(!entered)}>
              {entered ? "Back to orbit" : `Enter ${planeName(focus)} plane`}
            </button>
          </>
        )}
      </aside>
    </div>
  );
}

export default function ShadowObjectCanvas() {
  const initial = useMemo(() => readQueryRational(), []);
  const [numerator, setNumerator] = useState(initial.numerator);
  const [denominator, setDenominator] = useState(initial.denominator);
  const [draftNum, setDraftNum] = useState(String(initial.numerator));
  const [draftDen, setDraftDen] = useState(String(initial.denominator));
  const [lens, setLens] = useState<Lens>("intuition");
  const [mode, setMode] = useState<Mode>("Explore");
  const [peers, setPeers] = useState<[number, number]>([4, 13]);
  const [lab, setLab] = useState<LabAttemptsResponse | null>(null);
  const [runStatus, setRunStatus] = useState("");
  const runs = useMemo(() => (lab ? runTriples(lab) : []), [lab]);
  const [shadows, setShadows] = useState<ShadowsResponse | null>(null);
  const [notable, setNotable] = useState<AbcNotableTriple[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const applyRational = useCallback((next: Rational, compare: [number, number] = [4, 13]) => {
    const reduced = normalize(next.numerator, next.denominator);
    if (![reduced.numerator, reduced.denominator, ...compare].every(Number.isSafeInteger)) {
      setError("These integers are too large to display exactly in this view.");
      return;
    }
    setError(null);
    setPeers(compare);
    setNumerator(reduced.numerator);
    setDenominator(reduced.denominator);
    setDraftNum(String(reduced.numerator));
    setDraftDen(String(reduced.denominator));
  }, []);

  function useTriple({ a, b, c }: { a: number; b: number; c: number }) {
    applyRational({ numerator: c, denominator: 1 }, [a, b]);
  }

  async function loadRun() {
    setRunStatus("Loading…");
    try {
      const data = await getLabAttempts();
      setLab(data);
      setRunStatus("");
    } catch {
      setRunStatus("Run unavailable");
    }
  }

  useEffect(() => {
    let cancelled = false;
    getAbcNotable()
      .then((body) => {
        if (!cancelled) {
          setNotable(body.triples);
        }
      })
      .catch(() => {
        if (!cancelled) {
          setNotable([]);
        }
      });
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);
    getShadows({
      numerator,
      denominator,
      primes: DEFAULT_PRIMES,
      depth: 6,
    })
      .then((body) => {
        if (!cancelled) {
          setShadows(body);
        }
      })
      .catch((err: unknown) => {
        if (cancelled) {
          return;
        }
        if (err instanceof ApiClientError) {
          setError(formatApiErrorDetail(err.detail));
        } else {
          setError(err instanceof Error ? err.message : "Shadow request failed");
        }
        setShadows(null);
      })
      .finally(() => {
        if (!cancelled) {
          setLoading(false);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [numerator, denominator]);

  function submitFraction(event: FormEvent) {
    event.preventDefault();
    const nextNum = Number(draftNum);
    const nextDen = Number(draftDen);
    if (
      !draftNum.trim() ||
      !Number.isSafeInteger(nextNum) ||
      !Number.isSafeInteger(nextDen) ||
      nextDen === 0
    ) {
      setError("Enter an integer numerator and a non-zero integer denominator.");
      return;
    }
    setError(null);
    applyRational({ numerator: nextNum, denominator: nextDen });
  }

  function scaleByPrime(prime: number, direction: "multiply" | "divide") {
    if (direction === "multiply") {
      applyRational(
        denominator % prime === 0
          ? { numerator, denominator: denominator / prime }
          : { numerator: numerator * prime, denominator },
        peers,
      );
      return;
    }
    if (numerator % prime === 0) {
      applyRational({ numerator: numerator / prime, denominator }, peers);
      return;
    }
    applyRational({ numerator, denominator: denominator * prime }, peers);
  }

  const formalProduct = shadows
    ? `\\prod_v |x|_v = ${shadows.product_exact.replace("/", "\\,/")} `
    : "\\prod_v |x|_v = 1";

  return (
    <section
      className="shadow-studio w-full min-w-0 space-y-4"
      aria-label="Shadow object canvas"
      data-testid="shadow-object-canvas"
    >
      <header className="flex flex-wrap items-center justify-between gap-3">
        <h2 className="text-2xl font-semibold tracking-tight">One number, many shadows</h2>
        <div className="flex flex-wrap gap-1.5" role="group" aria-label="Shadow modes">
          {(["Explore", "Reconstruct", "Hypotheses"] as const).map((name) => (
            <button key={name} aria-pressed={mode === name} onClick={() => setMode(name)}>
              {name}
            </button>
          ))}
        </div>
      </header>

      {mode !== "Reconstruct" && (
        <form className="flex flex-wrap items-center gap-2" onSubmit={submitFraction}>
          <span className="font-mono text-sm">x =</span>
          <label className="flex flex-col gap-1 font-mono text-xs">
            <span className="sr-only">numerator</span>
            <input
              aria-label="numerator"
              className="rounded border border-[color:var(--color-studio-border)] bg-transparent px-2 py-1"
              value={draftNum}
              onChange={(event) => setDraftNum(event.target.value)}
            />
          </label>
          <span>/</span>
          <label className="flex flex-col gap-1 font-mono text-xs">
            <span className="sr-only">denominator</span>
            <input
              aria-label="denominator"
              className="rounded border border-[color:var(--color-studio-border)] bg-transparent px-2 py-1"
              value={draftDen}
              onChange={(event) => setDraftDen(event.target.value)}
            />
          </label>
          <button type="submit" className="rounded border px-3 py-1 text-sm">
            Show shadows
          </button>
          <div className="flex flex-wrap gap-2" role="group" aria-label="Presets">
            {FIXED_PRESETS.map((preset) => (
              <button
                key={preset.label}
                type="button"
                className="rounded border border-[color:var(--color-studio-border)] px-2 py-1 font-mono text-xs"
                onClick={() =>
                  applyRational({
                    numerator: preset.numerator,
                    denominator: preset.denominator,
                  })
                }
              >
                {preset.label}
              </button>
            ))}
          </div>
          <select
            aria-label="Notable triples"
            value=""
            onChange={(e) => {
              const triple = resolveNotableTriple(notable[Number(e.target.value)]);
              if (triple) useTriple(triple);
            }}
          >
            <option value="" disabled>
              Notable triples
            </option>
            {notable.map((entry, index) => {
              const triple = resolveNotableTriple(entry);
              return (
                triple && (
                  <option key={entry.id} value={index}>
                    {triple.label}
                  </option>
                )
              );
            })}
          </select>
          <button type="button" onClick={loadRun} disabled={runStatus === "Loading…"}>
            {lab ? "Refresh run" : "Load run"}
          </button>
          {runStatus && (
            <span role="status" className="text-xs">
              {runStatus}
            </span>
          )}
          {lab &&
            (runs.length ? (
              <select
                aria-label="Run counterexamples"
                value=""
                onChange={(e) => useTriple(runs[Number(e.target.value)])}
              >
                <option value="" disabled>
                  {lab.source} · {runs.length} counterexample triples
                </option>
                {runs.map((row, i) => (
                  <option key={i} value={i}>
                    {row.label}
                  </option>
                ))}
              </select>
            ) : (
              <span className="text-xs">{lab.source} · No displayable counterexample triples</span>
            ))}
        </form>
      )}

      {error ? (
        <p role="alert" className="text-sm text-amber-200">
          {error}
        </p>
      ) : null}
      {loading ? <p role="status">Loading shadows…</p> : null}
      {shadows && <Explorer key={mode} shadows={shadows} peers={peers} mode={mode} />}
      {mode !== "Reconstruct" && shadows && !loading && (
        <>
          <div className="flex flex-wrap items-center gap-2" role="group" aria-label="Explanation lens">
            <h3 className="mr-auto text-lg font-semibold">Exact measurements</h3>
            <button aria-pressed={lens === "intuition"} onClick={() => setLens("intuition")}>
              Intuition
            </button>
            <button aria-pressed={lens === "formal"} onClick={() => setLens("formal")}>
              Formal Math
            </button>
          </div>
          <p data-testid="lens-copy" className="text-sm text-[color:var(--color-studio-muted)]">
            {shadows.sign === 0 ? (
              "Zero has size zero everywhere. The product formula only applies to nonzero numbers."
            ) : lens === "intuition" ? (
              "Multiplying by a prime stretches the real shadow and shrinks that prime’s shadow, so the balance beam stays level."
            ) : (
              <Tex tex="|x|_{\infty} \prod_p |x|_p = 1,\qquad |x|_p = p^{-v_p(x)}" />
            )}
          </p>

          <div className="grid gap-4 md:grid-cols-[minmax(0,1fr)_auto_minmax(0,1fr)] md:items-center">
            <article
              className="rounded-lg border border-[color:var(--color-studio-accent)] bg-[color:var(--color-studio-surface)] p-4"
              data-testid="source-object"
            >
              <h3 className="font-mono text-xs uppercase tracking-widest text-[color:var(--color-studio-muted)]">
                Selected rational
              </h3>
              <p className="mt-2 font-mono text-2xl">{shadows.x}</p>
              {lens === "formal" ? <Tex tex={`x = ${shadows.x.replace("/", "\\,/ ")}`} /> : null}
            </article>
            <div
              aria-hidden="true"
              className="hidden h-px bg-[color:var(--color-studio-accent)] md:block md:w-10"
            />
            <article
              className="rounded-lg border border-[color:var(--color-studio-border)] p-4"
              data-testid="real-shadow"
            >
              <h3 className="font-mono text-xs uppercase tracking-widest text-[color:var(--color-studio-muted)]">
                Real shadow
              </h3>
              <p className="mt-2 font-mono text-xl">{shadows.infinity_norm}</p>
              {lens === "formal" ? (
                <Tex tex={`|x|_{\\infty} = ${shadows.infinity_norm.replace("/", "\\,/ ")}`} />
              ) : (
                <p className="text-sm text-[color:var(--color-studio-muted)]">
                  Usual absolute value on the real line.
                </p>
              )}
            </article>
          </div>

          <div className="grid gap-3 sm:grid-cols-2" aria-label="p-adic shadows">
            {(shadows?.padic ?? []).map((place) => (
              <article
                key={place.prime}
                className="rounded-lg border border-[color:var(--color-studio-border)] p-3"
                data-testid={`padic-${place.prime}`}
              >
                <header className="flex items-baseline justify-between gap-2">
                  <h3 className="font-mono text-sm">p = {place.prime}</h3>
                  <span className="font-mono text-xs">{place.norm}</span>
                </header>
                {lens === "formal" ? (
                  <p className="mt-1">
                    <Tex tex={placeNormTex(place)} />
                  </p>
                ) : (
                  <p className="mt-1 text-sm text-[color:var(--color-studio-muted)]">
                    {shadows.sign === 0
                      ? "Zero belongs to every ball centered at zero."
                      : place.nontrivial
                        ? `Divisible to valuation ${place.valuation}. Closer to 0 in the ${place.prime}-adics means a smaller norm.`
                        : `Prime ${place.prime} does not divide this rational, so the shadow has size 1.`}
                  </p>
                )}
                <ol className="mt-2 flex flex-wrap gap-1" aria-label={`digits base ${place.prime}`}>
                  {place.digits.map((digit, index) => (
                    <li
                      key={`${place.prime}-${index}`}
                      className="rounded bg-[color:var(--color-studio-surface)] px-1.5 font-mono text-xs"
                    >
                      {digit}
                    </li>
                  ))}
                </ol>
                <ul className="mt-2 space-y-1">
                  {place.balls.map((ball) => (
                    <li
                      key={`${place.prime}-${ball.level}-${ball.residue}`}
                      className="border-l border-[color:var(--color-studio-accent)] pl-2 font-mono text-xs"
                      style={{ marginLeft: `${ball.level * 8}px` }}
                    >
                      ball level {ball.level}: center {ball.center}, radius {ball.radius}
                    </li>
                  ))}
                </ul>
                <div className="mt-2 flex gap-2">
                  <button
                    type="button"
                    className="rounded border px-2 py-0.5 font-mono text-xs"
                    onClick={() => scaleByPrime(place.prime, "multiply")}
                  >
                    ×{place.prime}
                  </button>
                  <button
                    type="button"
                    className="rounded border px-2 py-0.5 font-mono text-xs"
                    onClick={() => scaleByPrime(place.prime, "divide")}
                  >
                    ÷{place.prime}
                  </button>
                </div>
              </article>
            ))}
          </div>

          {shadows.partial ? (
            <p className="text-sm text-amber-200">
              Offline: only primes 2, 3, 5 and 7 are shown. Other factors are needed to check the full
              product.
            </p>
          ) : shadows.sign !== 0 ? (
            <section
              aria-label="Product formula balance beam"
              data-testid="balance-beam"
              data-balanced={shadows.product_holds ? "true" : "false"}
              className="rounded-lg border border-[color:var(--color-studio-border)] p-4"
            >
              <h3 className="font-mono text-xs uppercase tracking-widest text-[color:var(--color-studio-muted)]">
                Product Formula Balance Beam
              </h3>
              <div
                className="mx-auto mt-4 h-2 w-full max-w-md rounded-full bg-[color:var(--color-studio-accent)]"
                style={{
                  transform: shadows.product_holds ? "rotate(0deg)" : "rotate(-6deg)",
                }}
              />
              <p className="mt-3 font-mono text-sm">
                product {shadows.product_exact} {shadows.product_holds ? "(balanced)" : "(unbalanced)"}
              </p>
              {lens === "formal" ? (
                <p className="mt-1">
                  <Tex tex={formalProduct} />
                </p>
              ) : (
                <p className="mt-1 text-sm text-[color:var(--color-studio-muted)]">
                  Real size times every prime shadow multiplies back to 1.
                </p>
              )}
            </section>
          ) : null}
        </>
      )}
    </section>
  );
}
