import {
  lazy,
  Suspense,
  useCallback,
  useEffect,
  useState,
} from "react";
import {
  getHealth,
  isOfflineMode,
  probeApiHealth,
  type HealthResponse,
} from "./api/client";

type AppMode = "explainer" | "lab" | "corpus";
type ExplainerCanvas = "shadow" | "poly-vs-int" | "tensor";

const ShadowObjectCanvas = lazy(
  () => import("./components/ShadowObjectCanvas"),
);
const PolyVsIntCompare = lazy(() => import("./components/PolyVsIntCompare"));
const TensorWireCanvas = lazy(() => import("./components/TensorWireCanvas"));
const ResearchLabDashboard = lazy(
  () => import("./components/ResearchLabDashboard"),
);
const CorpusBrowser = lazy(() => import("./components/CorpusBrowser"));

const EXPLAINER_LABELS: Record<ExplainerCanvas, string> = {
  shadow: "Shadow object",
  "poly-vs-int": "Poly vs integer",
  tensor: "Tensor wires",
};

function CanvasFallback() {
  return (
    <p className="studio-placeholder" role="status">
      Loading view…
    </p>
  );
}

export default function App() {
  const [mode, setMode] = useState<AppMode>("explainer");
  const [canvas, setCanvas] = useState<ExplainerCanvas>("shadow");
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [apiError, setApiError] = useState<string | null>(null);

  const refreshHealth = useCallback(async () => {
    setApiError(null);
    try {
      await probeApiHealth();
      const body = await getHealth();
      setHealth(body);
    } catch (err) {
      setHealth({ status: "ok", version: "offline-fallback" });
      setApiError(err instanceof Error ? err.message : "API unavailable");
    }
  }, []);

  useEffect(() => {
    void refreshHealth();
  }, [refreshHealth]);

  const offline = isOfflineMode();

  return (
    <div className="studio-shell">
      <header className="studio-header">
        <p className="studio-eyebrow">Shadow Numbers</p>
        <h1 className="studio-title">Scientific studio</h1>
        <p className="studio-lede">
          Interactive explainer for adelic shadows, abc geometry, tensor wire
          models, research lab telemetry, and the offline corpus index.
        </p>
        <div className="mt-4 flex flex-wrap items-center gap-3 font-mono text-xs text-[color:var(--color-studio-muted)]">
          <span
            className={
              offline
                ? "rounded border border-amber-500/40 bg-amber-500/10 px-2 py-1 text-amber-200"
                : "rounded border border-[color:var(--color-studio-border)] bg-[color:var(--color-studio-surface)] px-2 py-1"
            }
          >
            API {offline ? "offline (fixtures)" : "live"}
          </span>
          {health ? (
            <span>backend v{health.version}</span>
          ) : (
            <span>checking API…</span>
          )}
          {apiError ? (
            <span className="text-amber-200/90">{apiError}</span>
          ) : null}
        </div>
      </header>

      <nav
        className="mt-8 flex flex-wrap gap-2 border-b border-[color:var(--color-studio-border)] pb-4"
        aria-label="Application mode"
      >
        {(
          [
            ["explainer", "Explainer Mode"],
            ["lab", "Research Lab Mode"],
            ["corpus", "Corpus Browser"],
          ] as const
        ).map(([id, label]) => (
          <button
            key={id}
            type="button"
            className={
              mode === id
                ? "rounded-md border border-[color:var(--color-studio-accent)] bg-[color:var(--color-studio-surface)] px-4 py-2 text-sm font-medium text-[color:var(--color-studio-accent)]"
                : "rounded-md border border-[color:var(--color-studio-border)] px-4 py-2 text-sm text-[color:var(--color-studio-muted)] hover:text-[color:var(--color-studio-text)]"
            }
            aria-pressed={mode === id}
            onClick={() => setMode(id)}
          >
            {label}
          </button>
        ))}
      </nav>

      {mode === "explainer" ? (
        <nav
          className="mt-4 flex flex-wrap gap-2"
          aria-label="Explainer canvases"
        >
          {(
            Object.entries(EXPLAINER_LABELS) as [ExplainerCanvas, string][]
          ).map(([id, label]) => (
            <button
              key={id}
              type="button"
              className={
                canvas === id
                  ? "rounded border border-[color:var(--color-studio-accent)]/60 bg-[color:var(--color-studio-surface)] px-3 py-1.5 font-mono text-xs text-[color:var(--color-studio-accent)]"
                  : "rounded border border-[color:var(--color-studio-border)] px-3 py-1.5 font-mono text-xs text-[color:var(--color-studio-muted)] hover:text-[color:var(--color-studio-text)]"
              }
              aria-pressed={canvas === id}
              onClick={() => setCanvas(id)}
            >
              {label}
            </button>
          ))}
        </nav>
      ) : null}

      <main className="studio-main !items-start">
        <Suspense fallback={<CanvasFallback />}>
          {mode === "explainer" && canvas === "shadow" ? (
            <ShadowObjectCanvas />
          ) : null}
          {mode === "explainer" && canvas === "poly-vs-int" ? (
            <PolyVsIntCompare />
          ) : null}
          {mode === "explainer" && canvas === "tensor" ? (
            <TensorWireCanvas />
          ) : null}
          {mode === "lab" ? <ResearchLabDashboard /> : null}
          {mode === "corpus" ? <CorpusBrowser /> : null}
        </Suspense>
      </main>
    </div>
  );
}