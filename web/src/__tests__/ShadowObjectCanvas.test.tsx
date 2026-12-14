import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { setOfflineModeForced, type ShadowsResponse } from "../api/client";
import ShadowObjectCanvas from "../components/ShadowObjectCanvas";

function json(body: unknown, status = 200): Promise<Response> {
  return Promise.resolve(
    new Response(JSON.stringify(body), {
      status,
      headers: { "Content-Type": "application/json" },
    }),
  );
}

function shadowFor(numerator: string, denominator: string): ShadowsResponse {
  return {
    x: `${numerator}/${denominator}`,
    sign: 1,
    depth: 6,
    infinity_norm: `${numerator}/${denominator}`,
    padic: [
      {
        prime: 2,
        valuation: 0,
        norm: "1/1",
        nontrivial: false,
        digits: [1, 0, 0],
        balls: [
          {
            level: 0,
            digit: 1,
            power: 1,
            residue: "1",
            modulus: "2",
            center: "1/1",
            radius: "1/2",
          },
        ],
      },
      {
        prime: 3,
        valuation: 1,
        norm: "1/3",
        nontrivial: true,
        digits: [0, 1],
        balls: [
          {
            level: 1,
            digit: 1,
            power: 2,
            residue: "3",
            modulus: "9",
            center: "3/1",
            radius: "1/9",
          },
        ],
      },
    ],
    product_exact: "1/1",
    product_holds: true,
  };
}

function buttonNamed(container: HTMLElement, name: string): HTMLButtonElement {
  const match = [...container.querySelectorAll("button")].find(
    (node) => node.textContent?.trim() === name,
  );
  if (!match) {
    throw new Error(`missing button ${name}`);
  }
  return match as HTMLButtonElement;
}

describe("ShadowObjectCanvas", () => {
  const shadowUrls: string[] = [];
  let root: Root | null = null;
  let container: HTMLDivElement | null = null;

  beforeEach(() => {
    shadowUrls.length = 0;
    setOfflineModeForced(false);
    window.history.replaceState({}, "", "/");
    vi.stubGlobal(
      "fetch",
      vi.fn((input: RequestInfo | URL) => {
        const url = String(input);
        if (url.includes("/health")) {
          return json({ status: "ok", version: "test" });
        }
        if (url.includes("/abc/notable")) {
          return json({
            count: 1,
            triples: [{ id: "small", a: 1, b: 8, c: 9, label: "1+8=9" }],
          });
        }
        if (url.includes("/shadows")) {
          shadowUrls.push(url);
          const parsed = new URL(url, "http://localhost");
          const numerator = parsed.searchParams.get("numerator") ?? "0";
          const denominator = parsed.searchParams.get("denominator") ?? "1";
          return json(shadowFor(numerator, denominator));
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

  async function renderCanvas(): Promise<HTMLDivElement> {
    container = document.createElement("div");
    document.body.appendChild(container);
    root = createRoot(container);
    await act(async () => {
      root?.render(<ShadowObjectCanvas />);
    });
    await act(async () => {
      await Promise.resolve();
      await Promise.resolve();
    });
    return container;
  }

  it("renders the source object from the initial shadow response", async () => {
    const host = await renderCanvas();
    const source = host.querySelector("[data-testid='source-object']");
    expect(source?.textContent).toContain("12/1");
    expect(host.querySelector("[data-testid='real-shadow']")?.textContent).toContain("12/1");
    expect(host.querySelector("[data-testid='balance-beam']")?.getAttribute("data-balanced")).toBe(
      "true",
    );
    expect(host.querySelector("[data-testid='padic-2']")?.textContent).toContain("ball level 0");
    expect(host.textContent).toMatch(/balance beam stays level/i);
  });

  it("loads a preset and refetches shadows", async () => {
    const host = await renderCanvas();
    await act(async () => {
      buttonNamed(host, "360/1").click();
    });
    await act(async () => {
      await Promise.resolve();
      await Promise.resolve();
    });
    expect(host.querySelector("[data-testid='source-object']")?.textContent).toContain("360/1");
    expect(shadowUrls.some((url) => url.includes("numerator=360"))).toBe(true);
  });

  it("toggles the formal math lens", async () => {
    const host = await renderCanvas();
    await act(async () => {
      buttonNamed(host, "Formal Math").click();
    });
    const copy = host.querySelector("[data-testid='lens-copy']");
    expect(copy?.querySelector(".katex")).toBeTruthy();
    expect(buttonNamed(host, "Formal Math").getAttribute("aria-pressed")).toBe("true");
  });

  it("multiplies by a prime client-side and refetches /api/shadows", async () => {
    const host = await renderCanvas();
    await act(async () => {
      buttonNamed(host, "×2").click();
    });
    await act(async () => {
      await Promise.resolve();
      await Promise.resolve();
    });
    expect(host.querySelector("[data-testid='source-object']")?.textContent).toContain("24/1");
    expect(shadowUrls.some((url) => url.includes("numerator=24") && url.includes("/api/shadows"))).toBe(
      true,
    );
  });
});
