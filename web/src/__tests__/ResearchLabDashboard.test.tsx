import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { setOfflineModeForced } from "../api/client";
import ResearchLabDashboard from "../components/ResearchLabDashboard";

function json(body: unknown, status = 200): Promise<Response> {
  return Promise.resolve(
    new Response(JSON.stringify(body), {
      status,
      headers: { "Content-Type": "application/json" },
    }),
  );
}

const MOCK_SUMMARY = {
  source: "live",
  summary: {
    tag: "shadow-lab",
    tags: ["shadow-lab"],
    status: "running",
    direction: "max",
    measure: "python -m harness.measure_research",
    target: 85,
    attempt_count: 3,
    best_n: 2,
    best_score: 72.5,
    valid_count: 1,
    invalid_count: 1,
    targets_proved: 2,
    lemmas_proved: 5,
    sorry_count: 3,
    strategies: ["explore", "falsify"],
  },
};

const MOCK_ATTEMPTS = {
  source: "live",
  attempts: [
    {
      n: 1,
      attempt: 1,
      tag: "shadow-lab",
      ok: true,
      score: 40,
      valid: false,
      is_best: false,
      hypothesis: "Relax coprime check for higher throughput.",
      strategy: "explore",
      constraints: {
        build_ok: true,
        no_cheat_axioms: true,
        coprime_inputs: false,
      },
      parts: { track_a: 18, track_b: 22 },
      targets_proved: 0,
      lemmas_proved: 1,
      sorry_count: 9,
      counterexamples: [{ a: 2, b: 2, c: 4, reason: "gcd != 1" }],
    },
    {
      n: 2,
      attempt: 2,
      tag: "shadow-lab",
      ok: true,
      score: 72.5,
      valid: true,
      is_best: true,
      hypothesis: "Tighten spectral rank bound with exact Fraction elimination.",
      strategy: "falsify",
      constraints: {
        build_ok: true,
        no_cheat_axioms: true,
        coprime_inputs: true,
      },
      parts: { track_a: 34.5, track_b: 38 },
      targets_proved: 2,
      lemmas_proved: 5,
      sorry_count: 3,
      counterexamples: [],
    },
    {
      n: 3,
      attempt: 3,
      tag: "shadow-lab",
      ok: false,
      score: null,
      valid: true,
      is_best: false,
      hypothesis: "Unbounded search exceeded timeout.",
      strategy: "exploit",
      error: "check failed",
      constraints: {},
      parts: {},
      counterexamples: [],
    },
  ],
};

function buttonNamed(container: HTMLElement, name: string): HTMLButtonElement {
  const match = [...container.querySelectorAll("button")].find(
    (node) => node.textContent?.trim() === name,
  );
  if (!match) {
    throw new Error(`missing button ${name}`);
  }
  return match as HTMLButtonElement;
}

describe("ResearchLabDashboard", () => {
  let root: Root | null = null;
  let container: HTMLDivElement | null = null;

  beforeEach(() => {
    setOfflineModeForced(false);
    vi.stubGlobal(
      "ResizeObserver",
      class {
        observe() {}
        unobserve() {}
        disconnect() {}
      },
    );
    vi.stubGlobal(
      "fetch",
      vi.fn((input: RequestInfo | URL) => {
        const url = String(input);
        if (url.includes("/health")) {
          return json({ status: "ok", version: "test" });
        }
        if (url.includes("/lab/summary")) {
          return json(MOCK_SUMMARY);
        }
        if (url.includes("/lab/attempts")) {
          return json(MOCK_ATTEMPTS);
        }
        return json({ detail: "not found" }, 404);
      }),
    );
  });

  afterEach(() => {
    if (root) {
      act(() => {
        root?.unmount();
      });
    }
    container?.remove();
    root = null;
    container = null;
    vi.unstubAllGlobals();
    setOfflineModeForced(false);
  });

  async function renderDashboard(): Promise<HTMLDivElement> {
    container = document.createElement("div");
    document.body.appendChild(container);
    root = createRoot(container);
    await act(async () => {
      root?.render(<ResearchLabDashboard />);
    });
    await act(async () => {
      await Promise.resolve();
      await Promise.resolve();
    });
    return container;
  }

  it("renders source badge, KPIs, trajectory, Lean panel, and attempt cards", async () => {
    const host = await renderDashboard();
    expect(host.querySelector("[data-testid='lab-source-badge']")?.textContent).toContain("live");
    expect(host.querySelector("[data-testid='trajectory-panel']")?.textContent).toContain(
      "coprime_inputs",
    );
    expect(host.querySelector("[data-testid='lean-progress-panel']")?.textContent).toContain(
      "Remaining sorry",
    );
    expect(host.querySelector("[data-testid='attempt-card-1']")?.textContent).toContain(
      "Counterexamples (1)",
    );
    expect(host.querySelector("[data-testid='attempt-card-2']")?.textContent).toContain(
      "Tighten spectral rank bound",
    );
    expect(host.querySelector("[data-testid='attempt-card-3']")?.textContent).toContain(
      "Error: check failed",
    );
  });

  it("filters attempts by strategy", async () => {
    const host = await renderDashboard();
    await act(async () => {
      buttonNamed(host, "falsify").click();
    });
    expect(host.querySelector("[data-testid='attempt-card-2']")).toBeTruthy();
    expect(host.querySelector("[data-testid='attempt-card-1']")).toBeNull();
    expect(host.querySelector("[data-testid='attempt-card-3']")).toBeNull();
  });

  it("toggles auto-refresh button state", async () => {
    const host = await renderDashboard();
    const toggle = buttonNamed(host, "Auto-refresh: Off");
    expect(toggle.getAttribute("aria-pressed")).toBe("false");
    await act(async () => {
      toggle.click();
    });
    expect(buttonNamed(host, "Auto-refresh: On (5s)").getAttribute("aria-pressed")).toBe("true");
  });
});
