import { useCallback, useEffect, useMemo, useState } from "react";
import {
  Area,
  AreaChart,
  CartesianGrid,
  ComposedChart,
  Line,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  ApiClientError,
  formatApiErrorDetail,
  getLabAttempts,
  getLabSummary,
  type LabAttempt,
  type LabSource,
  type LabSummaryPayload,
} from "../api/client";

type StrategyFilter =
  | "all"
  | "explore"
  | "exploit"
  | "falsify"
  | "formalize"
  | "unspecified";

type ValidityFilter = "all" | "valid" | "invalid" | "failed" | "best";

type AttemptKind = "best" | "valid" | "invalid" | "failed";

const AUTO_REFRESH_MS = 5000;

const STRATEGY_BADGE: Record<string, string> = {
  explore: "border-sky-400/40 bg-sky-500/10 text-sky-200",
  exploit: "border-emerald-400/40 bg-emerald-500/10 text-emerald-200",
  falsify: "border-amber-400/40 bg-amber-500/10 text-amber-200",
  formalize: "border-violet-400/40 bg-violet-500/10 text-violet-200",
};

const KIND_COLOR: Record<AttemptKind, string> = {
  best: "#5eead4",
  valid: "#60a5fa",
  invalid: "#f59e0b",
  failed: "#f87171",
};

function classifyAttempt(attempt: LabAttempt): AttemptKind {
  if (!attempt.ok) return "failed";
  if (!attempt.valid) return "invalid";
  if (attempt.is_best) return "best";
  return "valid";
}

function attemptLabel(attempt: LabAttempt, idx: number): string {
  const num = attempt.n ?? attempt.attempt ?? idx;
  return `#${num}`;
}

function formatNumber(value: number | null | undefined, digits = 2): string {
  if (value === null || value === undefined || !Number.isFinite(value)) {
    return "—";
  }
  return Number.isInteger(value) ? String(value) : value.toFixed(digits);
}

function numericParts(parts: Record<string, unknown> | undefined): [string, number][] {
  if (!parts) return [];
  return Object.entries(parts).filter(
    (entry): entry is [string, number] =>
      typeof entry[1] === "number" && Number.isFinite(entry[1]),
  );
}

interface TrajectoryPoint {
  label: string;
  n: number;
  score: number | null;
  plotScore: number;
  kind: AttemptKind;
  strategy: string;
  invalidConstraints: string[];
  error: string | null;
}

interface DotProps {
  cx?: number;
  cy?: number;
  payload?: TrajectoryPoint;
}

function TrajectoryDot({ cx, cy, payload }: DotProps) {
  if (cx === undefined || cy === undefined || !payload) {
    return null;
  }
  const fill = KIND_COLOR[payload.kind];
  const r = payload.kind === "best" ? 7 : 5;
  return (
    <circle
      cx={cx}
      cy={cy}
      r={r}
      fill={fill}
      stroke="#0b0f14"
      strokeWidth={2}
    />
  );
}

export default function ResearchLabDashboard() {
  const [source, setSource] = useState<LabSource>("demo");
  const [summary, setSummary] = useState<LabSummaryPayload | null>(null);
  const [attempts, setAttempts] = useState<LabAttempt[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [autoRefresh, setAutoRefresh] = useState(false);
  const [strategyFilter, setStrategyFilter] = useState<StrategyFilter>("all");
  const [validityFilter, setValidityFilter] = useState<ValidityFilter>("all");
  const [lastUpdated, setLastUpdated] = useState<string | null>(null);

  const loadLab = useCallback(async () => {
    setError(null);
    try {
      const [summaryRes, attemptsRes] = await Promise.all([
        getLabSummary(),
        getLabAttempts(),
      ]);
      setSource(attemptsRes.source ?? summaryRes.source);
      setSummary(summaryRes.summary);
      setAttempts(attemptsRes.attempts);
      setLastUpdated(new Date().toLocaleTimeString());
    } catch (err) {
      if (err instanceof ApiClientError) {
        setError(formatApiErrorDetail(err.detail));
      } else {
        setError(err instanceof Error ? err.message : "Failed to load lab telemetry");
      }
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadLab();
  }, [loadLab]);

  useEffect(() => {
    if (!autoRefresh) return;
    const handle = window.setInterval(() => {
      void loadLab();
    }, AUTO_REFRESH_MS);
    return () => window.clearInterval(handle);
  }, [autoRefresh, loadLab]);

  const bestAttempt = useMemo(
    () => attempts.find((item) => item.is_best) ?? null,
    [attempts],
  );

  const trajectoryData = useMemo<TrajectoryPoint[]>(() => {
    return attempts.map((item, idx) => {
      const kind = classifyAttempt(item);
      const invalidConstraints = Object.entries(item.constraints ?? {})
        .filter(([, passed]) => !passed)
        .map(([name]) => name);
      return {
        label: attemptLabel(item, idx),
        n: item.n ?? item.attempt ?? idx,
        score: item.score,
        plotScore: typeof item.score === "number" ? item.score : 0,
        kind,
        strategy: item.strategy ?? "unspecified",
        invalidConstraints,
        error: item.error ?? null,
      };
    });
  }, [attempts]);

  const invalidPatterns = useMemo(() => {
    const counts = new Map<string, number>();
    for (const item of attempts) {
      if (!item.ok) {
        const key = item.error ? `runner:${item.error}` : "runner:failed";
        counts.set(key, (counts.get(key) ?? 0) + 1);
      }
      for (const [name, passed] of Object.entries(item.constraints ?? {})) {
        if (!passed) {
          counts.set(name, (counts.get(name) ?? 0) + 1);
        }
      }
    }
    return [...counts.entries()].sort((a, b) => b[1] - a[1]);
  }, [attempts]);

  const filteredAttempts = useMemo(() => {
    return attempts.filter((item) => {
      const strat = item.strategy ?? "unspecified";
      if (strategyFilter !== "all" && strat !== strategyFilter) {
        return false;
      }
      const kind = classifyAttempt(item);
      if (validityFilter === "valid" && !(item.ok && item.valid)) {
        return false;
      }
      if (validityFilter === "invalid" && kind !== "invalid") {
        return false;
      }
      if (validityFilter === "failed" && kind !== "failed") {
        return false;
      }
      if (validityFilter === "best" && !item.is_best) {
        return false;
      }
      return true;
    });
  }, [attempts, strategyFilter, validityFilter]);

  const leanSeries = useMemo(() => {
    return attempts
      .filter(
        (item) =>
          item.sorry_count !== null && item.sorry_count !== undefined,
      )
      .map((item, idx) => ({
        label: attemptLabel(item, idx),
        sorry_count: item.sorry_count as number,
        targets_proved: item.targets_proved ?? 0,
        lemmas_proved: item.lemmas_proved ?? 0,
      }));
  }, [attempts]);

  const latestAttempt = attempts.length ? attempts[attempts.length - 1] : null;
  const latestConstraints = latestAttempt?.constraints ?? {};
  const noCheatAxioms = latestConstraints.no_cheat_axioms;
  const buildOk = latestConstraints.build_ok;

  const failedCount = attempts.filter((item) => !item.ok).length;
  const invalidCount = attempts.filter((item) => item.ok && !item.valid).length;
  const validCount = attempts.filter((item) => item.ok && item.valid).length;

  return (
    <section className="w-full space-y-6" aria-label="Research Lab Dashboard">
      <header className="flex flex-wrap items-start justify-between gap-4 rounded-lg border border-[color:var(--color-studio-border)] bg-[color:var(--color-studio-surface)] p-5">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <h2 className="m-0 text-xl font-semibold text-[color:var(--color-studio-text)]">
              Research Lab Telemetry
            </h2>
            <span
              data-testid="lab-source-badge"
              className={
                source === "live"
                  ? "rounded border border-emerald-400/40 bg-emerald-500/15 px-2 py-0.5 font-mono text-xs uppercase text-emerald-200"
                  : "rounded border border-amber-400/40 bg-amber-500/15 px-2 py-0.5 font-mono text-xs uppercase text-amber-200"
              }
            >
              source: {source}
            </span>
            {summary?.tag ? (
              <span className="rounded border border-[color:var(--color-studio-border)] px-2 py-0.5 font-mono text-xs text-[color:var(--color-studio-muted)]">
                tag: {summary.tag}
              </span>
            ) : null}
            {summary?.status ? (
              <span className="rounded border border-[color:var(--color-studio-border)] px-2 py-0.5 font-mono text-xs text-[color:var(--color-studio-muted)]">
                status: {summary.status}
              </span>
            ) : null}
          </div>
          <p className="mt-2 text-sm text-[color:var(--color-studio-muted)]">
            {summary?.measure
              ? `Measure: ${summary.measure}`
              : "Live Cyclopsctl iteration ledger & experiment artifact monitor."}
          </p>
          {lastUpdated ? (
            <p className="mt-1 font-mono text-[11px] text-[color:var(--color-studio-muted)]">
              Updated {lastUpdated}
            </p>
          ) : null}
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            className={
              autoRefresh
                ? "rounded border border-[color:var(--color-studio-accent)] bg-[color:var(--color-studio-accent)]/15 px-3 py-1.5 font-mono text-xs text-[color:var(--color-studio-accent)]"
                : "rounded border border-[color:var(--color-studio-border)] px-3 py-1.5 font-mono text-xs text-[color:var(--color-studio-muted)] hover:text-[color:var(--color-studio-text)]"
            }
            aria-pressed={autoRefresh}
            onClick={() => setAutoRefresh((prev) => !prev)}
          >
            Auto-refresh: {autoRefresh ? "On (5s)" : "Off"}
          </button>
          <button
            type="button"
            className="rounded border border-[color:var(--color-studio-border)] px-3 py-1.5 font-mono text-xs text-[color:var(--color-studio-text)] hover:border-[color:var(--color-studio-accent)]"
            onClick={() => void loadLab()}
          >
            Refresh
          </button>
        </div>
      </header>

      {error ? (
        <div
          role="alert"
          className="rounded-lg border border-rose-500/40 bg-rose-500/10 p-4 font-mono text-xs text-rose-200"
        >
          {error}
        </div>
      ) : null}

      {/* Summary KPI strip */}
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-5">
        <div className="rounded-lg border border-[color:var(--color-studio-border)] bg-[color:var(--color-studio-surface)] p-3">
          <p className="font-mono text-[11px] uppercase text-[color:var(--color-studio-muted)]">
            Best score
          </p>
          <p className="mt-1 font-mono text-lg text-[color:var(--color-studio-accent)]">
            {formatNumber(summary?.best_score)}
          </p>
          <p className="font-mono text-[11px] text-[color:var(--color-studio-muted)]">
            target {formatNumber(summary?.target)}
          </p>
        </div>
        <div className="rounded-lg border border-[color:var(--color-studio-border)] bg-[color:var(--color-studio-surface)] p-3">
          <p className="font-mono text-[11px] uppercase text-[color:var(--color-studio-muted)]">
            Attempts
          </p>
          <p className="mt-1 font-mono text-lg text-[color:var(--color-studio-text)]">
            {attempts.length}
          </p>
          <p className="font-mono text-[11px] text-[color:var(--color-studio-muted)]">
            best {summary?.best_n !== null && summary?.best_n !== undefined ? `#${summary.best_n}` : "—"}
          </p>
        </div>
        <div className="rounded-lg border border-[color:var(--color-studio-border)] bg-[color:var(--color-studio-surface)] p-3">
          <p className="font-mono text-[11px] uppercase text-[color:var(--color-studio-muted)]">
            Valid
          </p>
          <p className="mt-1 font-mono text-lg text-sky-300">{validCount}</p>
        </div>
        <div className="rounded-lg border border-[color:var(--color-studio-border)] bg-[color:var(--color-studio-surface)] p-3">
          <p className="font-mono text-[11px] uppercase text-[color:var(--color-studio-muted)]">
            Invalid
          </p>
          <p className="mt-1 font-mono text-lg text-amber-300">{invalidCount}</p>
        </div>
        <div className="rounded-lg border border-[color:var(--color-studio-border)] bg-[color:var(--color-studio-surface)] p-3">
          <p className="font-mono text-[11px] uppercase text-[color:var(--color-studio-muted)]">
            Runner failed
          </p>
          <p className="mt-1 font-mono text-lg text-rose-300">{failedCount}</p>
        </div>
      </div>

      {/* 1. Score & Validity Trajectory */}
      <section
        aria-label="Score and validity trajectory"
        data-testid="trajectory-panel"
        className="rounded-lg border border-[color:var(--color-studio-border)] bg-[color:var(--color-studio-surface)] p-5"
      >
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h3 className="m-0 font-mono text-xs uppercase tracking-widest text-[color:var(--color-studio-muted)]">
            Score &amp; Validity Trajectory
          </h3>
          <div className="flex flex-wrap gap-3 font-mono text-[11px] text-[color:var(--color-studio-muted)]">
            <span className="flex items-center gap-1.5">
              <span className="inline-block h-2.5 w-2.5 rounded-full bg-[#5eead4]" />
              best
            </span>
            <span className="flex items-center gap-1.5">
              <span className="inline-block h-2.5 w-2.5 rounded-full bg-[#60a5fa]" />
              valid
            </span>
            <span className="flex items-center gap-1.5">
              <span className="inline-block h-2.5 w-2.5 rounded-full bg-[#f59e0b]" />
              invalid constraint
            </span>
            <span className="flex items-center gap-1.5">
              <span className="inline-block h-2.5 w-2.5 rounded-full bg-[#f87171]" />
              runner failure
            </span>
          </div>
        </div>

        {loading ? (
          <p className="mt-4 font-mono text-xs text-[color:var(--color-studio-muted)]">
            Loading trajectory…
          </p>
        ) : trajectoryData.length === 0 ? (
          <p className="mt-4 font-mono text-xs text-[color:var(--color-studio-muted)]">
            No attempts recorded yet.
          </p>
        ) : (
          <div className="mt-4 h-60 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <ComposedChart
                data={trajectoryData}
                margin={{ top: 10, right: 20, left: 0, bottom: 5 }}
              >
                <CartesianGrid stroke="#243044" strokeDasharray="3 3" />
                <XAxis
                  dataKey="label"
                  stroke="#8fa3bf"
                  tick={{ fontSize: 11 }}
                />
                <YAxis stroke="#8fa3bf" tick={{ fontSize: 11 }} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#121922",
                    borderColor: "#243044",
                    fontSize: "12px",
                  }}
                />
                {typeof summary?.target === "number" ? (
                  <ReferenceLine
                    y={summary.target}
                    stroke="#5eead4"
                    strokeDasharray="4 4"
                    label={{
                      value: `target ${summary.target}`,
                      fill: "#5eead4",
                      fontSize: 11,
                      position: "insideTopRight",
                    }}
                  />
                ) : null}
                <Line
                  type="monotone"
                  dataKey="plotScore"
                  name="Score"
                  stroke="#60a5fa"
                  strokeWidth={2}
                  dot={<TrajectoryDot />}
                  activeDot={{ r: 7 }}
                />
              </ComposedChart>
            </ResponsiveContainer>
          </div>
        )}

        {invalidPatterns.length > 0 ? (
          <div className="mt-4 border-t border-[color:var(--color-studio-border)] pt-3">
            <p className="font-mono text-[11px] uppercase text-[color:var(--color-studio-muted)]">
              Invalid &amp; failure patterns
            </p>
            <div className="mt-2 flex flex-wrap gap-2">
              {invalidPatterns.map(([pattern, count]) => (
                <span
                  key={pattern}
                  className="rounded border border-amber-500/40 bg-amber-500/10 px-2 py-0.5 font-mono text-xs text-amber-200"
                >
                  {pattern} ×{count}
                </span>
              ))}
            </div>
          </div>
        ) : null}
      </section>

      {/* 3. Lean 4 Proof Progress Panel */}
      <section
        aria-label="Lean 4 proof progress"
        data-testid="lean-progress-panel"
        className="rounded-lg border border-[color:var(--color-studio-border)] bg-[color:var(--color-studio-surface)] p-5"
      >
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h3 className="m-0 font-mono text-xs uppercase tracking-widest text-[color:var(--color-studio-muted)]">
            Lean 4 Proof Progress &amp; Axiom Cleanliness
          </h3>
          <div className="flex flex-wrap gap-2 font-mono text-xs">
            <span
              className={
                noCheatAxioms === true
                  ? "rounded border border-emerald-400/40 bg-emerald-500/10 px-2 py-0.5 text-emerald-200"
                  : noCheatAxioms === false
                    ? "rounded border border-rose-400/40 bg-rose-500/10 px-2 py-0.5 text-rose-200"
                    : "rounded border border-[color:var(--color-studio-border)] px-2 py-0.5 text-[color:var(--color-studio-muted)]"
              }
            >
              no_cheat_axioms:{" "}
              {noCheatAxioms === undefined ? "n/a" : String(noCheatAxioms)}
            </span>
            <span
              className={
                buildOk === true
                  ? "rounded border border-emerald-400/40 bg-emerald-500/10 px-2 py-0.5 text-emerald-200"
                  : buildOk === false
                    ? "rounded border border-rose-400/40 bg-rose-500/10 px-2 py-0.5 text-rose-200"
                    : "rounded border border-[color:var(--color-studio-border)] px-2 py-0.5 text-[color:var(--color-studio-muted)]"
              }
            >
              build_ok: {buildOk === undefined ? "n/a" : String(buildOk)}
            </span>
          </div>
        </div>

        <div className="mt-4 grid grid-cols-3 gap-3">
          <div className="rounded border border-[color:var(--color-studio-border)] bg-[color:var(--color-studio-bg)]/60 p-3">
            <p className="font-mono text-[11px] uppercase text-[color:var(--color-studio-muted)]">
              Targets proved
            </p>
            <p className="mt-1 font-mono text-lg text-[color:var(--color-studio-accent)]">
              {formatNumber(summary?.targets_proved, 0)}
            </p>
          </div>
          <div className="rounded border border-[color:var(--color-studio-border)] bg-[color:var(--color-studio-bg)]/60 p-3">
            <p className="font-mono text-[11px] uppercase text-[color:var(--color-studio-muted)]">
              Lemmas proved
            </p>
            <p className="mt-1 font-mono text-lg text-sky-300">
              {formatNumber(summary?.lemmas_proved, 0)}
            </p>
          </div>
          <div className="rounded border border-[color:var(--color-studio-border)] bg-[color:var(--color-studio-bg)]/60 p-3">
            <p className="font-mono text-[11px] uppercase text-[color:var(--color-studio-muted)]">
              Remaining sorry
            </p>
            <p className="mt-1 font-mono text-lg text-amber-300">
              {formatNumber(summary?.sorry_count, 0)}
            </p>
          </div>
        </div>

        {leanSeries.length > 0 ? (
          <div className="mt-4 h-48 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart
                data={leanSeries}
                margin={{ top: 10, right: 20, left: 0, bottom: 5 }}
              >
                <CartesianGrid stroke="#243044" strokeDasharray="3 3" />
                <XAxis
                  dataKey="label"
                  stroke="#8fa3bf"
                  tick={{ fontSize: 11 }}
                />
                <YAxis stroke="#8fa3bf" tick={{ fontSize: 11 }} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#121922",
                    borderColor: "#243044",
                    fontSize: "12px",
                  }}
                />
                <Area
                  type="monotone"
                  dataKey="sorry_count"
                  name="sorry count"
                  stroke="#f59e0b"
                  fill="#f59e0b"
                  fillOpacity={0.2}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        ) : (
          <p className="mt-4 font-mono text-xs text-[color:var(--color-studio-muted)]">
            No Lean sorry burn-down telemetry in the active run yet (starts in Phase 3 Lean verification).
          </p>
        )}
      </section>

      {/* 2. Hypothesis & Strategy Genealogy */}
      <section
        aria-label="Hypothesis and strategy genealogy"
        data-testid="genealogy-panel"
        className="space-y-4 rounded-lg border border-[color:var(--color-studio-border)] bg-[color:var(--color-studio-surface)] p-5"
      >
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h3 className="m-0 font-mono text-xs uppercase tracking-widest text-[color:var(--color-studio-muted)]">
            Hypothesis &amp; Strategy Genealogy ({filteredAttempts.length}/
            {attempts.length})
          </h3>
          <div className="flex flex-wrap gap-2">
            {(
              [
                "all",
                "explore",
                "exploit",
                "falsify",
                "formalize",
              ] as const
            ).map((strat) => (
              <button
                key={strat}
                type="button"
                aria-pressed={strategyFilter === strat}
                className={
                  strategyFilter === strat
                    ? "rounded border border-[color:var(--color-studio-accent)] px-2.5 py-1 font-mono text-xs text-[color:var(--color-studio-accent)]"
                    : "rounded border border-[color:var(--color-studio-border)] px-2.5 py-1 font-mono text-xs text-[color:var(--color-studio-muted)] hover:text-[color:var(--color-studio-text)]"
                }
                onClick={() => setStrategyFilter(strat)}
              >
                {strat}
              </button>
            ))}
            <select
              aria-label="Filter by validity"
              value={validityFilter}
              onChange={(event) =>
                setValidityFilter(event.target.value as ValidityFilter)
              }
              className="rounded border border-[color:var(--color-studio-border)] bg-[color:var(--color-studio-bg)] px-2 py-1 font-mono text-xs text-[color:var(--color-studio-text)]"
            >
              <option value="all">Status: All</option>
              <option value="best">Best only</option>
              <option value="valid">Valid only</option>
              <option value="invalid">Invalid constraints</option>
              <option value="failed">Runner failed</option>
            </select>
          </div>
        </div>

        {filteredAttempts.length === 0 ? (
          <p className="font-mono text-xs text-[color:var(--color-studio-muted)]">
            No attempts match the current filter.
          </p>
        ) : (
          <div className="space-y-3">
            {filteredAttempts.map((item, idx) => {
              const kind = classifyAttempt(item);
              const badgeStyle =
                (item.strategy && STRATEGY_BADGE[item.strategy]) ||
                "border-[color:var(--color-studio-border)] text-[color:var(--color-studio-muted)]";
              const partEntries = numericParts(item.parts);
              const bestParts = bestAttempt?.parts ?? {};
              const counterexamples = item.counterexamples ?? [];

              return (
                <article
                  key={`${item.tag ?? "run"}-${item.n ?? idx}-${idx}`}
                  data-testid={`attempt-card-${item.n ?? idx}`}
                  className="rounded-lg border border-[color:var(--color-studio-border)] bg-[color:var(--color-studio-bg)]/60 p-4"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex flex-wrap items-center gap-2 font-mono text-xs">
                      <span className="font-semibold text-[color:var(--color-studio-text)]">
                        Attempt {attemptLabel(item, idx)}
                      </span>
                      <span
                        className="rounded border px-2 py-0.5 uppercase"
                        style={{
                          borderColor: `${KIND_COLOR[kind]}66`,
                          color: KIND_COLOR[kind],
                        }}
                      >
                        {kind}
                      </span>
                      {item.strategy ? (
                        <span
                          className={`rounded border px-2 py-0.5 ${badgeStyle}`}
                        >
                          {item.strategy}
                        </span>
                      ) : null}
                    </div>
                    <span className="font-mono text-sm text-[color:var(--color-studio-text)]">
                      score: {formatNumber(item.score)}
                    </span>
                  </div>

                  {item.hypothesis ? (
                    <p className="mt-2 text-sm text-[color:var(--color-studio-text)]">
                      {item.hypothesis}
                    </p>
                  ) : null}

                  {item.error ? (
                    <p className="mt-2 rounded border border-rose-500/30 bg-rose-500/10 px-2.5 py-1.5 font-mono text-xs text-rose-200">
                      Error: {item.error}
                    </p>
                  ) : null}

                  {item.constraints &&
                  Object.keys(item.constraints).length > 0 ? (
                    <div className="mt-3 flex flex-wrap gap-1.5">
                      {Object.entries(item.constraints).map(([key, passed]) => (
                        <span
                          key={key}
                          className={
                            passed
                              ? "rounded border border-emerald-500/30 bg-emerald-500/10 px-2 py-0.5 font-mono text-[11px] text-emerald-200"
                              : "rounded border border-rose-500/40 bg-rose-500/15 px-2 py-0.5 font-mono text-[11px] text-rose-200"
                          }
                        >
                          {passed ? "✓" : "✗"} {key}
                        </span>
                      ))}
                    </div>
                  ) : null}

                  {partEntries.length > 0 ? (
                    <div className="mt-3 flex flex-wrap gap-3 font-mono text-[11px] text-[color:var(--color-studio-muted)]">
                      {partEntries.map(([partKey, value]) => {
                        const bestVal = bestParts[partKey];
                        const delta =
                          typeof bestVal === "number" && !item.is_best
                            ? value - bestVal
                            : null;
                        return (
                          <span key={partKey}>
                            {partKey}:{" "}
                            <strong className="text-[color:var(--color-studio-text)]">
                              {formatNumber(value)}
                            </strong>
                            {delta !== null ? (
                              <span
                                className={
                                  delta >= 0
                                    ? "ml-1 text-emerald-300"
                                    : "ml-1 text-rose-300"
                                }
                              >
                                ({delta >= 0 ? "+" : ""}
                                {formatNumber(delta)})
                              </span>
                            ) : null}
                          </span>
                        );
                      })}
                    </div>
                  ) : null}

                  {counterexamples.length > 0 ? (
                    <div className="mt-3 rounded border border-amber-500/30 bg-amber-500/5 p-2.5">
                      <p className="font-mono text-[11px] uppercase text-amber-200">
                        Counterexamples ({counterexamples.length})
                      </p>
                      <ul className="mt-1 space-y-1 pl-4 font-mono text-xs text-amber-100/90">
                        {counterexamples.map((cx, cxIdx) => (
                          <li key={cxIdx}>
                            {typeof cx === "string" ? cx : JSON.stringify(cx)}
                          </li>
                        ))}
                      </ul>
                    </div>
                  ) : null}

                  {item.diffstat ? (
                    <pre className="mt-3 overflow-x-auto rounded border border-[color:var(--color-studio-border)] bg-[color:var(--color-studio-surface)] p-2 font-mono text-[11px] text-[color:var(--color-studio-muted)]">
                      {item.diffstat}
                    </pre>
                  ) : null}
                </article>
              );
            })}
          </div>
        )}
      </section>
    </section>
  );
}
