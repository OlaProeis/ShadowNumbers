import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { setOfflineModeForced } from "../api/client";
import CorpusBrowser from "../components/CorpusBrowser";

function json(body: unknown, status = 200): Promise<Response> {
  return Promise.resolve(
    new Response(JSON.stringify(body), {
      status,
      headers: { "Content-Type": "application/json" },
    }),
  );
}

const MOCK_CORPUS = {
  version: 1,
  mode: "offline",
  entries: [
    {
      id: "alpoge-statements-only-2026-12:source",
      source_id: "alpoge-statements-only-2026-12",
      track: "A",
      epistemic_status: "unverified-announcement",
      record_type: "source",
      name: "alpoge-statements-only-2026-12",
      description: "Levent Alpöge's 41 Lean 4 statement files.",
    },
    {
      id: "openai-math-lean-doc-382:source",
      source_id: "openai-math-lean-doc-382",
      track: "B",
      epistemic_status: "verified",
      record_type: "source",
      name: "openai-math-lean-doc-382",
      description: "Formalization gaps and planar wire-cost lemmas.",
    },
    {
      id: "track-a-primer:section:0",
      source_id: "track-a-primer",
      track: "A",
      epistemic_status: "classical-theorem",
      record_type: "primer-section",
      name: "Ostrowski's theorem and the adelic product formula",
      path: "corpus/notes/track_a_primer.md",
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

describe("CorpusBrowser", () => {
  let root: Root | null = null;
  let container: HTMLDivElement | null = null;
  const searchUrls: string[] = [];

  beforeEach(() => {
    searchUrls.length = 0;
    setOfflineModeForced(false);
    vi.stubGlobal(
      "fetch",
      vi.fn((input: RequestInfo | URL) => {
        const url = String(input);
        if (url.includes("/health")) {
          return json({ status: "ok", version: "test" });
        }
        if (url.includes("/corpus/search")) {
          searchUrls.push(url);
          return json({
            query: "Ostrowski",
            track: null,
            count: 1,
            hits: [MOCK_CORPUS.entries[2]],
          });
        }
        if (url.includes("/corpus")) {
          return json(MOCK_CORPUS);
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

  async function renderBrowser(): Promise<HTMLDivElement> {
    container = document.createElement("div");
    document.body.appendChild(container);
    root = createRoot(container);
    await act(async () => {
      root?.render(<CorpusBrowser />);
    });
    await act(async () => {
      await Promise.resolve();
      await Promise.resolve();
    });
    return container;
  }

  it("renders entries with track and epistemic status badges", async () => {
    const host = await renderBrowser();
    const cards = host.querySelectorAll("[data-testid='corpus-entry-card']");
    expect(cards.length).toBe(3);
    expect(host.textContent).toContain("unverified-announcement");
    expect(host.textContent).toContain("classical-theorem");
  });

  it("filters entries by track", async () => {
    const host = await renderBrowser();
    await act(async () => {
      buttonNamed(host, "Track B (tensor geometry)").click();
    });
    const cards = host.querySelectorAll("[data-testid='corpus-entry-card']");
    expect(cards.length).toBe(1);
    expect(cards[0].textContent).toContain("openai-math-lean-doc-382");
  });

  it("queries /api/corpus/search when submitted", async () => {
    const host = await renderBrowser();
    const input = host.querySelector("input[type='search']") as HTMLInputElement;
    const form = host.querySelector("form") as HTMLFormElement;
    await act(async () => {
      const setter = Object.getOwnPropertyDescriptor(
        HTMLInputElement.prototype,
        "value",
      )?.set;
      setter?.call(input, "Ostrowski");
      input.dispatchEvent(new Event("input", { bubbles: true }));
    });
    await act(async () => {
      form.dispatchEvent(new Event("submit", { bubbles: true, cancelable: true }));
    });
    await act(async () => {
      await Promise.resolve();
      await Promise.resolve();
    });
    expect(searchUrls.some((url) => url.includes("q=Ostrowski"))).toBe(true);
    expect(host.querySelectorAll("[data-testid='corpus-entry-card']").length).toBe(1);
  });
});
