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
  const match = [...container.querySelectorAll("button")].find((node) => node.textContent?.trim() === name);
  if (!match) {
    throw new Error(`missing button ${name}`);
  }
  return match as HTMLButtonElement;
}

describe("ShadowObjectCanvas", () => {
  const shadowUrls: string[] = [];
  let counterexamples: unknown[];
  let root: Root | null = null;
  let container: HTMLDivElement | null = null;

  beforeEach(() => {
    shadowUrls.length = 0;
    counterexamples = [];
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
        if (url.includes("/lab/attempts")) {
          return json({ source: "live", attempts: [{ n: 7, tag: "test", counterexamples }] });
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
    expect(host.querySelector("[data-testid='balance-beam']")?.getAttribute("data-balanced")).toBe("true");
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
    expect(shadowUrls.some((url) => url.includes("numerator=24") && url.includes("/api/shadows"))).toBe(true);
  });

  it("rotates the orbit, enters planes and rearranges the same three points", async () => {
    const host = await renderCanvas();
    const closest = host.querySelector("[data-testid='closest']");
    expect(closest?.textContent).toContain("B–C closest");
    const svg = host.querySelector(".shadow-viewport svg")!;
    const first = svg.querySelector(".shadow-plane")!;
    const before = first.getAttribute("transform");
    act(() => {
      svg.dispatchEvent(new KeyboardEvent("keydown", { key: "ArrowRight", bubbles: true }));
    });
    expect(first.getAttribute("transform")).not.toBe(before);
    act(() => buttonNamed(host, "2-adic").click());
    expect(closest?.textContent).toContain("A–B closest");
    expect(host.querySelector("[data-nearest=true]")?.textContent).toContain("1/8");
    act(() => buttonNamed(host, "Enter 2-adic plane").click());
    expect(svg.querySelectorAll(".shadow-plane")).toHaveLength(1);
    act(() => buttonNamed(host, "3-adic").click());
    expect(closest?.textContent).toContain("A–C closest");
    expect(host.querySelector("[data-nearest=true]")?.textContent).toContain("1/9");
    act(() => buttonNamed(host, "Back to orbit").click());
    expect(svg.querySelectorAll(".shadow-plane")).toHaveLength(3);
    expect(shadowUrls).toHaveLength(1);
  });

  it("hides the source and filters exact candidate sizes without revealing the sign", async () => {
    setOfflineModeForced(true);
    window.history.replaceState({}, "", "/?numerator=-12&denominator=1");
    const host = await renderCanvas();
    act(() => buttonNamed(host, "Reconstruct").click());
    expect(host.querySelector("[data-testid='source-object']")).toBeNull();
    expect(host.querySelector("input")).toBeNull();
    const possible = () => [...host.querySelectorAll("[data-possible=true]")].map((e) => e.textContent);
    expect(possible()).toHaveLength(24);
    act(() => buttonNamed(host, "2-adic").click());
    expect(possible()).toEqual(["-12", "12", "-20", "20"]);
    act(() => buttonNamed(host, "3-adic").click());
    expect(possible()).toEqual(["-12", "12"]);
    act(() => buttonNamed(host, "Show answer").click());
    expect(host.textContent).toContain("The input was -12.");
    act(() => buttonNamed(host, "Hide all").click());
    expect(possible()).toHaveLength(24);
    expect(host.textContent).not.toContain("The input was");
  });

  it("compares toy geometries without changing the measured shadows", async () => {
    const host = await renderCanvas();
    act(() => buttonNamed(host, "Hypotheses").click());
    expect(host.textContent).toContain("Circle: A–B closest");
    act(() => buttonNamed(host, "Line").click());
    expect(host.textContent).toContain("Line: B–C closest");
    act(() => buttonNamed(host, "Helix").click());
    expect(host.textContent).toContain("Helix: A–B closest");
    expect(host.textContent).toContain("Speculative analogy");
    expect(shadowUrls).toHaveLength(1);
  });

  it("refreshes run choices, supporting flat and nested witnesses without replacing the current input", async () => {
    const host = await renderCanvas();
    counterexamples = [null, { witness: { case: "square" } }, { a: 1, b: 8, c: 9 }];
    await act(async () => buttonNamed(host, "Load run").click());
    const select = host.querySelector<HTMLSelectElement>("[aria-label='Run counterexamples']")!;
    expect(select.options).toHaveLength(2);
    expect(select.textContent).toContain("1, 8, 9");
    counterexamples = [{ witness: { a: 5, b: 27, c: 32 } }];
    await act(async () => buttonNamed(host, "Refresh run").click());
    expect(select.textContent).toContain("5, 27, 32");
    expect(select.textContent).not.toContain("1, 8, 9");
    expect(host.querySelector("[data-testid='source-object']")?.textContent).toContain("12/1");
    await act(async () => {
      select.value = "0";
      select.dispatchEvent(new Event("change", { bubbles: true }));
    });
    expect(host.querySelector("[data-testid='source-object']")?.textContent).toContain("32/1");
    expect(host.textContent).toContain("A = 5");
    expect(host.textContent).toContain("C = 27");
  });

  it("keeps exact fractional distances and a partial offline product distinct", async () => {
    setOfflineModeForced(true);
    window.history.replaceState({}, "", "/?numerator=11&denominator=2");
    const host = await renderCanvas();
    expect(host.querySelector("[data-testid='source-object']")?.textContent).toContain("11/2");
    expect(host.querySelector("[data-nearest=true]")?.textContent).toContain("3/2");
    expect(host.querySelector("[data-testid='padic-2']")?.textContent).toContain("2/1");
    expect(host.querySelector("[data-testid='balance-beam']")).toBeNull();
    act(() => buttonNamed(host, "2-adic").click());
    expect(host.querySelector("[data-testid='closest']")?.textContent).toContain("A–C closest");
    expect(host.querySelector("[data-nearest=false]")?.textContent).toContain("2");
    await act(async () => buttonNamed(host, "360/1").click());
    expect(host.querySelector("[data-testid='balance-beam']")?.textContent).toContain("balanced");
    expect(buttonNamed(host, "2-adic").getAttribute("aria-pressed")).toBe("true");
  });

  it("does not apply the product formula to zero", async () => {
    setOfflineModeForced(true);
    window.history.replaceState({}, "", "/?numerator=0&denominator=1");
    const host = await renderCanvas();
    expect(host.querySelector("[data-testid='balance-beam']")).toBeNull();
    expect(host.textContent).toContain("Zero has size zero everywhere");
    act(() => buttonNamed(host, "Reconstruct").click());
    act(() => buttonNamed(host, "2-adic").click());
    expect(host.querySelectorAll("[data-possible=true]")).toHaveLength(1);
  });
});
