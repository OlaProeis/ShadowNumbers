import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { setOfflineModeForced, type TensorAnalyzeRequest } from "../api/client";
import TensorWireCanvas from "../components/TensorWireCanvas";

function json(body: unknown, status = 200): Promise<Response> {
  return Promise.resolve(
    new Response(JSON.stringify(body), {
      status,
      headers: { "Content-Type": "application/json" },
    }),
  );
}

const HALF: Record<string, number> = {
  equilateral_triangle: 1.5,
  unit_square: 2,
  regular_polygon: 2.93892626146,
  collinear: 0.5,
  custom: 1.25,
};

function analyzeResponse(body: TensorAnalyzeRequest) {
  const key = body.preset ?? "custom";
  const half = HALF[key] ?? 1;
  const n = body.n ?? 1;
  const dyadic =
    body.eps !== undefined
      ? { rel_l2_error: 0.25, q: body.q, eps: body.eps }
      : null;
  return {
    geometry: {
      name: key === "regular_polygon" ? "regular_5_gon" : key,
      hyperedge_costs: [{ name: "I", half_perimeter: half }],
      total_wire_cost: half * n,
    },
    dyadic,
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

function setRange(input: HTMLInputElement, value: string) {
  const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value")?.set;
  setter?.call(input, value);
  input.dispatchEvent(new Event("input", { bubbles: true }));
  input.dispatchEvent(new Event("change", { bubbles: true }));
}

describe("TensorWireCanvas", () => {
  const posted: TensorAnalyzeRequest[] = [];
  let root: Root | null = null;
  let container: HTMLDivElement | null = null;

  beforeEach(() => {
    posted.length = 0;
    setOfflineModeForced(false);
    vi.stubGlobal(
      "fetch",
      vi.fn((input: RequestInfo | URL, init?: RequestInit) => {
        const url = String(input);
        if (url.includes("/health")) {
          return json({ status: "ok", version: "test" });
        }
        if (url.includes("/tensor-geometry/analyze")) {
          const body = JSON.parse(String(init?.body ?? "{}")) as TensorAnalyzeRequest;
          posted.push(body);
          return json(analyzeResponse(body));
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

  async function settle() {
    await act(async () => {
      await new Promise((resolve) => {
        setTimeout(resolve, 120);
      });
    });
  }

  async function renderCanvas(): Promise<HTMLDivElement> {
    container = document.createElement("div");
    document.body.appendChild(container);
    root = createRoot(container);
    await act(async () => {
      root?.render(<TensorWireCanvas />);
    });
    await settle();
    return container;
  }

  it("posts the equilateral preset and shows authoritative half-perimeter", async () => {
    const host = await renderCanvas();
    expect(posted.at(-1)?.preset).toBe("equilateral_triangle");
    expect(posted.at(-1)?.eps).toBeUndefined();
    expect(host.querySelector("[data-testid='preview-half-perimeter']")?.textContent).toContain("1.500000");
    expect(host.querySelector("[data-testid='authoritative-half-perimeter']")?.textContent).toContain("1.5");
    expect(host.querySelector("[data-testid='convex-hull']")).toBeTruthy();
    expect(host.querySelector("[data-testid='rel-l2-error']")?.textContent).toContain("—");
  });

  it("switches presets and sends k=5 for the regular polygon", async () => {
    const host = await renderCanvas();
    await act(async () => {
      buttonNamed(host, "Unit square").click();
    });
    await settle();
    expect(posted.some((body) => body.preset === "unit_square")).toBe(true);
    expect(host.querySelector("[data-testid='authoritative-half-perimeter']")?.textContent).toContain("2");

    await act(async () => {
      buttonNamed(host, "Regular pentagon").click();
    });
    await settle();
    const pentagon = posted.find((body) => body.preset === "regular_polygon");
    expect(pentagon?.k).toBe(5);
    expect(host.querySelectorAll("[data-testid^='vertex-']")).toHaveLength(5);

    await act(async () => {
      buttonNamed(host, "Collinear").click();
    });
    await settle();
    expect(posted.some((body) => body.preset === "collinear")).toBe(true);
    expect(host.querySelector("[data-testid='authoritative-wire-cost']")?.textContent).toContain("0.5");
  });

  it("scrubs n, eps, and q and sends dyadic fields together", async () => {
    const host = await renderCanvas();
    const before = posted.length;
    await act(async () => {
      setRange(host.querySelector("[data-testid='slider-n']") as HTMLInputElement, "3");
      (host.querySelector("[data-testid='dyadic-toggle']") as HTMLInputElement).click();
      setRange(host.querySelector("[data-testid='slider-eps']") as HTMLInputElement, "0.25");
      setRange(host.querySelector("[data-testid='slider-q']") as HTMLInputElement, "4");
    });
    await settle();
    const last = posted.at(-1);
    expect(posted.length).toBeGreaterThan(before);
    expect(last?.n).toBe(3);
    expect(last?.eps).toBeCloseTo(0.25);
    expect(last?.q).toBe(4);
    expect(last?.target).toEqual([8, 0]);
    expect(last?.approx).toEqual([0, 0]);
    expect(host.querySelector("[data-testid='rel-l2-error']")?.textContent).toContain("0.25");
    expect(host.querySelector("[data-testid='authoritative-wire-cost']")?.textContent).toContain("4.5");
    for (const body of posted) {
      const present = [body.eps, body.q, body.target, body.approx].filter((value) => value !== undefined);
      expect(present.length === 0 || present.length === 4).toBe(true);
    }
  });
});
