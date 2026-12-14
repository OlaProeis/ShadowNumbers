import { useCallback, useEffect, useMemo, useState, type FormEvent } from "react";
import {
  ApiClientError,
  formatApiErrorDetail,
  getCorpus,
  searchCorpus,
  type CorpusEntry,
} from "../api/client";

type TrackFilter = "all" | "A" | "B";

const EPISTEMIC_BADGE_STYLES: Record<string, string> = {
  verified: "border-emerald-400/40 bg-emerald-500/15 text-emerald-200",
  "classical-theorem": "border-sky-400/40 bg-sky-500/15 text-sky-200",
  "unverified-announcement": "border-amber-400/40 bg-amber-500/15 text-amber-200",
  "speculative-analogy": "border-fuchsia-400/40 bg-fuchsia-500/15 text-fuchsia-200",
  mixed: "border-slate-400/40 bg-slate-500/15 text-slate-200",
};

const EPISTEMIC_OPTIONS = [
  "all",
  "verified",
  "classical-theorem",
  "unverified-announcement",
  "speculative-analogy",
  "mixed",
] as const;

export default function CorpusBrowser() {
  const [allEntries, setAllEntries] = useState<CorpusEntry[]>([]);
  const [entries, setEntries] = useState<CorpusEntry[]>([]);
  const [query, setQuery] = useState("");
  const [activeQuery, setActiveQuery] = useState("");
  const [trackFilter, setTrackFilter] = useState<TrackFilter>("all");
  const [recordTypeFilter, setRecordTypeFilter] = useState("all");
  const [epistemicFilter, setEpistemicFilter] = useState("all");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadCorpus = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const index = await getCorpus();
      setAllEntries(index.entries);
      setEntries(index.entries);
    } catch (err) {
      if (err instanceof ApiClientError) {
        setError(formatApiErrorDetail(err.detail));
      } else {
        setError(err instanceof Error ? err.message : "Failed to load corpus index");
      }
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadCorpus();
  }, [loadCorpus]);

  const runSearch = useCallback(
    async (term: string, track: TrackFilter) => {
      const trimmed = term.trim();
      setActiveQuery(trimmed);
      setError(null);
      if (!trimmed) {
        setEntries(allEntries);
        return;
      }
      setLoading(true);
      try {
        const res = await searchCorpus({
          q: trimmed,
          track: track === "all" ? null : track,
          limit: 100,
        });
        setEntries(res.hits);
      } catch (err) {
        if (err instanceof ApiClientError) {
          setError(formatApiErrorDetail(err.detail));
        } else {
          setError(err instanceof Error ? err.message : "Corpus search failed");
        }
      } finally {
        setLoading(false);
      }
    },
    [allEntries],
  );

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault();
    void runSearch(query, trackFilter);
  };

  const handleTrackChange = (nextTrack: TrackFilter) => {
    setTrackFilter(nextTrack);
    if (activeQuery) {
      void runSearch(activeQuery, nextTrack);
    }
  };

  const recordTypes = useMemo(() => {
    const set = new Set<string>();
    for (const item of allEntries) {
      if (item.record_type) {
        set.add(item.record_type);
      }
    }
    return ["all", ...Array.from(set).sort()];
  }, [allEntries]);

  const visibleEntries = useMemo(() => {
    return entries.filter((entry) => {
      if (trackFilter !== "all" && entry.track !== trackFilter) {
        return false;
      }
      if (
        recordTypeFilter !== "all" &&
        entry.record_type !== recordTypeFilter
      ) {
        return false;
      }
      if (
        epistemicFilter !== "all" &&
        entry.epistemic_status !== epistemicFilter
      ) {
        return false;
      }
      return true;
    });
  }, [entries, trackFilter, recordTypeFilter, epistemicFilter]);

  return (
    <section className="w-full space-y-5" aria-label="Corpus Browser">
      <header className="rounded-lg border border-[color:var(--color-studio-border)] bg-[color:var(--color-studio-surface)] p-5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="m-0 text-xl font-semibold text-[color:var(--color-studio-text)]">
              Offline Research Corpus Browser
            </h2>
            <p className="mt-1 text-sm text-[color:var(--color-studio-muted)]">
              Track A (Alpöge Lean statements, Rubinstein notes, adelic primers)
              and Track B (openai/math tensor geometry catalog &amp; formalization
              records) with explicit epistemic status badges.
            </p>
          </div>
          <span className="rounded border border-[color:var(--color-studio-border)] px-2.5 py-1 font-mono text-xs text-[color:var(--color-studio-muted)]">
            {visibleEntries.length} / {allEntries.length} entries
          </span>
        </div>

        <form onSubmit={handleSubmit} className="mt-4 flex flex-wrap gap-2">
          <input
            type="search"
            aria-label="Search corpus"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="Search theorems, constants, sources, primers (e.g. abc, Ostrowski, 382)…"
            className="min-w-[240px] flex-1 rounded-md border border-[color:var(--color-studio-border)] bg-[color:var(--color-studio-bg)] px-3 py-2 font-mono text-xs text-[color:var(--color-studio-text)] placeholder:text-[color:var(--color-studio-muted)]/70"
          />
          <button
            type="submit"
            className="rounded-md border border-[color:var(--color-studio-accent)] bg-[color:var(--color-studio-accent)]/15 px-4 py-2 font-mono text-xs text-[color:var(--color-studio-accent)]"
          >
            Search
          </button>
          {activeQuery ? (
            <button
              type="button"
              className="rounded-md border border-[color:var(--color-studio-border)] px-3 py-2 font-mono text-xs text-[color:var(--color-studio-muted)] hover:text-[color:var(--color-studio-text)]"
              onClick={() => {
                setQuery("");
                setActiveQuery("");
                setEntries(allEntries);
              }}
            >
              Clear
            </button>
          ) : null}
        </form>

        <div className="mt-4 flex flex-wrap items-center gap-3">
          <div className="flex flex-wrap gap-1.5" role="group" aria-label="Track filter">
            {(
              [
                ["all", "All tracks"],
                ["A", "Track A (abc / shadows)"],
                ["B", "Track B (tensor geometry)"],
              ] as const
            ).map(([value, label]) => (
              <button
                key={value}
                type="button"
                aria-pressed={trackFilter === value}
                className={
                  trackFilter === value
                    ? "rounded border border-[color:var(--color-studio-accent)] px-2.5 py-1 font-mono text-xs text-[color:var(--color-studio-accent)]"
                    : "rounded border border-[color:var(--color-studio-border)] px-2.5 py-1 font-mono text-xs text-[color:var(--color-studio-muted)] hover:text-[color:var(--color-studio-text)]"
                }
                onClick={() => handleTrackChange(value)}
              >
                {label}
              </button>
            ))}
          </div>

          <select
            aria-label="Filter by record type"
            value={recordTypeFilter}
            onChange={(event) => setRecordTypeFilter(event.target.value)}
            className="rounded border border-[color:var(--color-studio-border)] bg-[color:var(--color-studio-bg)] px-2.5 py-1 font-mono text-xs text-[color:var(--color-studio-text)]"
          >
            {recordTypes.map((type) => (
              <option key={type} value={type}>
                {type === "all" ? "Record type: All" : `Type: ${type}`}
              </option>
            ))}
          </select>

          <select
            aria-label="Filter by epistemic status"
            value={epistemicFilter}
            onChange={(event) => setEpistemicFilter(event.target.value)}
            className="rounded border border-[color:var(--color-studio-border)] bg-[color:var(--color-studio-bg)] px-2.5 py-1 font-mono text-xs text-[color:var(--color-studio-text)]"
          >
            {EPISTEMIC_OPTIONS.map((status) => (
              <option key={status} value={status}>
                {status === "all" ? "Epistemic status: All" : status}
              </option>
            ))}
          </select>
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

      {loading ? (
        <p className="font-mono text-xs text-[color:var(--color-studio-muted)]">
          Loading corpus entries…
        </p>
      ) : visibleEntries.length === 0 ? (
        <p className="rounded-lg border border-dashed border-[color:var(--color-studio-border)] bg-[color:var(--color-studio-surface)] p-6 font-mono text-xs text-[color:var(--color-studio-muted)]">
          No corpus entries matched your query and filters.
        </p>
      ) : (
        <div className="grid gap-3 md:grid-cols-2">
          {visibleEntries.map((entry) => {
            const status = entry.epistemic_status ?? "mixed";
            const badgeStyle =
              EPISTEMIC_BADGE_STYLES[status] ??
              "border-[color:var(--color-studio-border)] text-[color:var(--color-studio-muted)]";

            return (
              <article
                key={entry.id}
                data-testid="corpus-entry-card"
                className="flex flex-col justify-between rounded-lg border border-[color:var(--color-studio-border)] bg-[color:var(--color-studio-surface)] p-4"
              >
                <div>
                  <div className="flex flex-wrap items-center gap-1.5 font-mono text-[11px]">
                    {entry.track ? (
                      <span className="rounded border border-[color:var(--color-studio-border)] bg-[color:var(--color-studio-bg)] px-2 py-0.5 text-[color:var(--color-studio-accent)]">
                        Track {entry.track}
                      </span>
                    ) : null}
                    {entry.record_type ? (
                      <span className="rounded border border-[color:var(--color-studio-border)] px-2 py-0.5 text-[color:var(--color-studio-muted)]">
                        {entry.record_type}
                      </span>
                    ) : null}
                    <span
                      className={`rounded border px-2 py-0.5 ${badgeStyle}`}
                    >
                      {status}
                    </span>
                  </div>

                  <h3 className="mt-2.5 text-sm font-semibold text-[color:var(--color-studio-text)]">
                    {entry.name}
                  </h3>

                  {entry.description ? (
                    <p className="mt-1.5 text-xs leading-relaxed text-[color:var(--color-studio-muted)]">
                      {entry.description}
                    </p>
                  ) : null}

                  {entry.theorem ? (
                    <p className="mt-2 font-mono text-xs text-sky-200">
                      theorem: {entry.theorem}
                    </p>
                  ) : null}

                  {Array.isArray(entry.theorem_names) &&
                  entry.theorem_names.length > 0 ? (
                    <p className="mt-2 font-mono text-[11px] text-sky-200/90">
                      theorems: {entry.theorem_names.join(", ")}
                    </p>
                  ) : null}

                  {entry.constants !== undefined ? (
                    <pre className="mt-2 overflow-x-auto rounded border border-[color:var(--color-studio-border)] bg-[color:var(--color-studio-bg)] p-2 font-mono text-[11px] text-[color:var(--color-studio-muted)]">
                      {JSON.stringify(entry.constants, null, 2)}
                    </pre>
                  ) : null}
                </div>

                <footer className="mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-[color:var(--color-studio-border)] pt-2 font-mono text-[11px] text-[color:var(--color-studio-muted)]">
                  <span>{entry.source_id ?? entry.id}</span>
                  {entry.path ? <span>{entry.path}</span> : null}
                </footer>
              </article>
            );
          })}
        </div>
      )}
    </section>
  );
}
