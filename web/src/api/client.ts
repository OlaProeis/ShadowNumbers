/**
 * Typed fetch client for Phase 2 FastAPI routes with deterministic offline fallbacks.
 */

const API_PREFIX = "/api";

export class ApiClientError extends Error {
  readonly status: number;
  readonly detail: unknown;

  constructor(message: string, status: number, detail: unknown) {
    super(message);
    this.name = "ApiClientError";
    this.status = status;
    this.detail = detail;
  }
}

export type ValidationErrorItem = {
  type?: string;
  loc?: (string | number)[];
  msg?: string;
  input?: unknown;
};

export function formatApiErrorDetail(detail: unknown): string {
  if (typeof detail === "string") {
    return detail;
  }
  if (Array.isArray(detail)) {
    return detail
      .map((item) => {
        if (typeof item === "object" && item !== null && "msg" in item) {
          const row = item as ValidationErrorItem;
          const loc = row.loc?.length ? row.loc.join(".") : "input";
          return `${loc}: ${row.msg ?? "validation error"}`;
        }
        return String(item);
      })
      .join("; ");
  }
  if (detail !== null && typeof detail === "object") {
    return JSON.stringify(detail);
  }
  return "Request failed";
}

export interface HealthResponse {
  status: "ok";
  version: string;
}

export interface CorpusEntry {
  id: string;
  source_id?: string;
  track?: string;
  epistemic_status?: string;
  claim_standing?: string;
  record_type?: string;
  name: string;
  description?: string;
  path?: string;
  theorem?: string;
  theorem_names?: string[];
  constants?: unknown;
  [key: string]: unknown;
}

export interface CorpusIndex {
  version?: number;
  entries: CorpusEntry[];
  [key: string]: unknown;
}

export interface CorpusSearchResponse {
  query: string;
  track: string | null;
  count: number;
  hits: CorpusEntry[];
}

export interface PadicBall {
  level: number;
  digit: number;
  power: number;
  residue: string;
  modulus: string;
  center: string;
  radius: string;
}

export interface PadicPlace {
  prime: number;
  valuation: number;
  norm: string;
  nontrivial: boolean;
  digits: number[];
  balls: PadicBall[];
}

export interface ShadowsResponse {
  x: string;
  sign: number;
  depth: number;
  infinity_norm: string;
  padic: PadicPlace[];
  product_exact: string;
  product_holds: boolean;
}

export interface AbcResponse {
  a: number;
  b: number;
  c: number;
  gcd: number;
  rad_abc: number;
  quality: number;
  prime_shadows: Record<string, unknown>;
  alpoge_comparison: Record<string, unknown>;
}

export interface AbcNotableTriple {
  id: string;
  a: number;
  b: number;
  c: number;
  label?: string;
  [key: string]: unknown;
}

export interface AbcNotableResponse {
  count: number;
  triples: AbcNotableTriple[];
}

export interface MasonStothersRequest {
  a: string | unknown[];
  b: string | unknown[];
  prime?: number;
  var?: string;
}

export type MasonStothersResponse = Record<string, unknown>;

export interface TensorPoint {
  label: string;
  x: number;
  y: number;
}

export interface TensorHyperedge {
  name: string;
  nodes: string[];
  bond_dim?: number;
}

export type TensorPreset =
  | "equilateral_triangle"
  | "unit_square"
  | "regular_polygon"
  | "collinear";

export interface TensorAnalyzeRequest {
  preset?: TensorPreset;
  points?: TensorPoint[];
  hyperedges?: TensorHyperedge[];
  n?: number;
  bond_dim?: number;
  side?: number;
  k?: number;
  radius?: number;
  length?: number;
  num_points?: number;
  name?: string;
  eps?: number;
  q?: number;
  target?: unknown[];
  approx?: unknown[];
  half_perimeter_delta?: number;
}

export interface TensorAnalyzeResponse {
  geometry: Record<string, unknown> | null;
  dyadic: Record<string, unknown> | null;
}

export type LabSource = "live" | "demo";

export interface LabSummaryPayload {
  tag?: string | null;
  tags?: string[];
  status?: string | null;
  direction?: string | null;
  measure?: string | null;
  target?: number | null;
  attempt_count?: number;
  best_n?: number | null;
  best_score?: number | null;
  valid_count?: number;
  invalid_count?: number;
  targets_proved?: number | null;
  lemmas_proved?: number | null;
  sorry_count?: number | null;
  strategies?: string[];
  [key: string]: unknown;
}

export interface LabAttempt {
  n: number | null;
  attempt: number | null;
  tag?: string | null;
  ok: boolean;
  score: number | null;
  valid: boolean;
  is_best: boolean;
  hypothesis?: string | null;
  strategy?: string | null;
  constraints?: Record<string, boolean>;
  parts?: Record<string, unknown>;
  targets_proved?: number | null;
  lemmas_proved?: number | null;
  sorry_count?: number | null;
  diffstat?: string | null;
  counterexamples?: unknown[];
  error?: string | null;
  [key: string]: unknown;
}

export interface LabSummaryResponse {
  source: LabSource;
  summary: LabSummaryPayload;
}

export interface LabAttemptsResponse {
  source: LabSource;
  attempts: LabAttempt[];
}

let offlineMode = false;
let healthProbe: Promise<boolean> | null = null;

export function isOfflineMode(): boolean {
  return offlineMode;
}

export function setOfflineModeForced(value: boolean): void {
  offlineMode = value;
}

const OFFLINE_HEALTH: HealthResponse = {
  status: "ok",
  version: "offline-fallback",
};

const OFFLINE_CORPUS: CorpusIndex = {
  version: 1,
  mode: "offline",
  entries: [
    {
      id: "alpoge-statements-only-2026-12:source",
      track: "A",
      epistemic_status: "unverified-announcement",
      record_type: "source",
      name: "alpoge-statements-only-2026-12",
      description:
        "Levent Alpöge's December 2026 release of 41 Lean 4 statement files (offline sample).",
    },
    {
      id: "openai-math-formalization-yaml:source",
      track: "B",
      epistemic_status: "verified",
      record_type: "source",
      name: "openai-math-formalization-yaml",
      description: "openai/math formalization catalog (offline sample).",
    },
  ],
};

const OFFLINE_SHADOWS: ShadowsResponse = {
  x: "12/35",
  sign: 1,
  depth: 6,
  infinity_norm: "12/35",
  padic: [
    {
      prime: 2,
      valuation: 2,
      norm: "1/4",
      nontrivial: true,
      digits: [1, 0, 0, 0, 0, 1],
      balls: [
        {
          level: 0,
          digit: 1,
          power: 2,
          residue: "1",
          modulus: "2",
          center: "4/1",
          radius: "1/8",
        },
        {
          level: 5,
          digit: 1,
          power: 7,
          residue: "33",
          modulus: "64",
          center: "132/1",
          radius: "1/256",
        },
      ],
    },
    {
      prime: 3,
      valuation: 1,
      norm: "1/3",
      nontrivial: true,
      digits: [2, 1, 1, 0, 0, 2],
      balls: [
        {
          level: 0,
          digit: 2,
          power: 1,
          residue: "2",
          modulus: "3",
          center: "6/1",
          radius: "1/9",
        },
      ],
    },
  ],
  product_exact: "1/1",
  product_holds: true,
};

const OFFLINE_ABC: AbcResponse = {
  a: 2,
  b: 6436341,
  c: 6436343,
  gcd: 1,
  rad_abc: 15042,
  quality: 1.6299116841270482,
  prime_shadows: {},
  alpoge_comparison: {
    comparison_source: "embedded-fallback",
    epistemic_status: "unverified-announcement",
    bound_holds: true,
  },
};

const OFFLINE_ABC_NOTABLE: AbcNotableResponse = {
  count: 4,
  triples: [
    { id: "reyssat", a: 2, b: 6436341, c: 6436343, label: "Reyssat" },
    { id: "de-weger", a: 1, b: 12, c: 13 },
    { id: "nitaj", a: 5, b: 27, c: 32 },
    { id: "power-of-two", a: 1, b: 2, c: 3 },
  ],
};

const OFFLINE_MASON: MasonStothersResponse = {
  domain: "QQ",
  prime: null,
  variable: "t",
  a: "t",
  b: "1",
  c: "t + 1",
  is_coprime: true,
  inequality_holds: true,
  steps: [],
};

const OFFLINE_TENSOR: TensorAnalyzeResponse = {
  geometry: {
    name: "equilateral_triangle",
    hyperedge_costs: [{ name: "I_tri", half_perimeter: 1.5 }],
    total_wire_cost: 1.5,
  },
  dyadic: null,
};

const OFFLINE_LAB_SUMMARY: LabSummaryResponse = {
  source: "demo",
  summary: {
    tag: "shadow-lab",
    tags: ["shadow-lab"],
    status: "running",
    direction: "max",
    measure: "python -m shadow_math.lab_score",
    target: 400,
    attempt_count: 4,
    best_n: 3,
    best_score: 318,
    valid_count: 3,
    invalid_count: 1,
    targets_proved: 2,
    lemmas_proved: 6,
    sorry_count: 3,
    strategies: ["explore", "exploit", "falsify", "formalize"],
  },
};

const OFFLINE_LAB_ATTEMPTS: LabAttemptsResponse = {
  source: "demo",
  attempts: [
    {
      n: 1,
      attempt: 1,
      tag: "shadow-lab",
      ok: true,
      score: 86,
      valid: true,
      is_best: false,
      hypothesis:
        "A coarse radical screen on small coprime pairs finds a quality baseline before any Lean work.",
      strategy: "explore",
    },
    {
      n: 3,
      attempt: 3,
      tag: "shadow-lab",
      ok: true,
      score: 318,
      valid: true,
      is_best: true,
      hypothesis:
        "Search for a counterexample to the coprime screen on Reyssat-scale inputs.",
      strategy: "falsify",
      targets_proved: 2,
      lemmas_proved: 4,
      sorry_count: 5,
    },
  ],
};

async function parseErrorResponse(response: Response): Promise<never> {
  let detail: unknown = `HTTP ${response.status}`;
  try {
    const body = (await response.json()) as { detail?: unknown };
    if ("detail" in body) {
      detail = body.detail;
    }
  } catch {
    /* ignore non-JSON */
  }
  throw new ApiClientError(
    formatApiErrorDetail(detail),
    response.status,
    detail,
  );
}

async function fetchJson<T>(
  path: string,
  init?: RequestInit,
): Promise<T> {
  const response = await fetch(`${API_PREFIX}${path}`, {
    ...init,
    headers: {
      Accept: "application/json",
      ...(init?.body ? { "Content-Type": "application/json" } : {}),
      ...init?.headers,
    },
  });
  if (!response.ok) {
    await parseErrorResponse(response);
  }
  return (await response.json()) as T;
}

export async function probeApiHealth(): Promise<boolean> {
  if (healthProbe) {
    return healthProbe;
  }
  healthProbe = (async () => {
    try {
      const health = await fetchJson<HealthResponse>("/health");
      offlineMode = false;
      return health.status === "ok";
    } catch {
      offlineMode = true;
      return false;
    } finally {
      healthProbe = null;
    }
  })();
  return healthProbe;
}

async function withFallback<T>(
  online: () => Promise<T>,
  fallback: T,
  options?: { allowWhileOffline?: boolean },
): Promise<T> {
  if (offlineMode && !options?.allowWhileOffline) {
    return fallback;
  }
  try {
    const alive = await probeApiHealth();
    if (!alive) {
      return fallback;
    }
    return await online();
  } catch (error) {
    if (error instanceof ApiClientError) {
      throw error;
    }
    offlineMode = true;
    return fallback;
  }
}

export function getHealth(): Promise<HealthResponse> {
  return withFallback(() => fetchJson<HealthResponse>("/health"), OFFLINE_HEALTH);
}

export function getCorpus(): Promise<CorpusIndex> {
  return withFallback(() => fetchJson<CorpusIndex>("/corpus"), OFFLINE_CORPUS);
}

export function searchCorpus(params: {
  q: string;
  track?: string | null;
  limit?: number;
}): Promise<CorpusSearchResponse> {
  const search = new URLSearchParams({ q: params.q });
  if (params.track) {
    search.set("track", params.track);
  }
  if (params.limit !== undefined) {
    search.set("limit", String(params.limit));
  }
  const offlineHits = OFFLINE_CORPUS.entries.filter((entry) => {
    const needle = params.q.toLowerCase();
    const hay = `${entry.name} ${entry.description ?? ""}`.toLowerCase();
    const trackOk = !params.track || entry.track === params.track;
    return trackOk && hay.includes(needle);
  });
  const offline: CorpusSearchResponse = {
    query: params.q,
    track: params.track ?? null,
    count: offlineHits.length,
    hits: offlineHits,
  };
  return withFallback(
    () => fetchJson<CorpusSearchResponse>(`/corpus/search?${search}`),
    offline,
  );
}

export function getShadows(params: {
  numerator: number;
  denominator: number;
  primes?: string;
  depth?: number;
}): Promise<ShadowsResponse> {
  const search = new URLSearchParams({
    numerator: String(params.numerator),
    denominator: String(params.denominator),
  });
  if (params.primes) {
    search.set("primes", params.primes);
  }
  if (params.depth !== undefined) {
    search.set("depth", String(params.depth));
  }
  return withFallback(
    () => fetchJson<ShadowsResponse>(`/shadows?${search}`),
    OFFLINE_SHADOWS,
  );
}

export function getAbc(params: { a: number; b: number }): Promise<AbcResponse> {
  const search = new URLSearchParams({
    a: String(params.a),
    b: String(params.b),
  });
  return withFallback(
    () => fetchJson<AbcResponse>(`/abc?${search}`),
    OFFLINE_ABC,
  );
}

export function getAbcNotable(): Promise<AbcNotableResponse> {
  return withFallback(
    () => fetchJson<AbcNotableResponse>("/abc/notable"),
    OFFLINE_ABC_NOTABLE,
  );
}

export function postMasonStothers(
  body: MasonStothersRequest,
): Promise<MasonStothersResponse> {
  return withFallback(
    () =>
      fetchJson<MasonStothersResponse>("/mason-stothers", {
        method: "POST",
        body: JSON.stringify(body),
      }),
  OFFLINE_MASON,
  );
}

export function postTensorGeometryAnalyze(
  body: TensorAnalyzeRequest,
): Promise<TensorAnalyzeResponse> {
  return withFallback(
    () =>
      fetchJson<TensorAnalyzeResponse>("/tensor-geometry/analyze", {
        method: "POST",
        body: JSON.stringify(body),
      }),
    OFFLINE_TENSOR,
  );
}

export function getLabSummary(): Promise<LabSummaryResponse> {
  return withFallback(
    () => fetchJson<LabSummaryResponse>("/lab/summary"),
    OFFLINE_LAB_SUMMARY,
  );
}

export function getLabAttempts(): Promise<LabAttemptsResponse> {
  return withFallback(
    () => fetchJson<LabAttemptsResponse>("/lab/attempts"),
    OFFLINE_LAB_ATTEMPTS,
  );
}