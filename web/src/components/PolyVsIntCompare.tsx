import katex from "katex";
import { useCallback, useEffect, useState, type FormEvent } from "react";
import {
  ApiClientError,
  formatApiErrorDetail,
  getAbc,
  getAbcNotable,
  postMasonStothers,
  type AbcNotableTriple,
  type AbcResponse,
  type MasonStothersResponse,
} from "../api/client";

type PolyInput = string | number[];

type PolyDraft = {
  a: PolyInput;
  b: PolyInput;
  prime: number | null;
};

type ProofStep = {
  step: number;
  title: string;
  expression: string;
  detail: string;
  passed: boolean | null;
};

type PolyPreset = {
  id: string;
  label: string;
  a: string;
  b: string;
  prime: number | null;
  blurb: string;
};

const POLY_PRESETS: PolyPreset[] = [
  {
    id: "qq-line",
    label: "t + 1 over Q[t]",
    a: "t",
    b: "1",
    prime: null,
    blurb: "The line a(t) + 1 = t + 1. Derivatives are nonzero and the inequality applies.",
  },
  {
    id: "qq-cubic",
    label: "Cubic sample over Q[t]",
    a: "t^3 + 1",
    b: "2*t^2 + t + 3",
    prime: null,
    blurb: "A coprime pair of positive degree over the rationals.",
  },
  {
    id: "fp5-live",
    label: "Same cubic over F_5[t]",
    a: "t^3 + 1",
    b: "2*t^2 + t + 3",
    prime: 5,
    blurb: "Characteristic 5, but not every derivative vanishes, so Mason–Stothers still applies.",
  },
  {
    id: "frob-2",
    label: "Vanishing derivatives, p = 2",
    a: "t^2",
    b: "1",
    prime: 2,
    blurb: "Frobenius image of t and 1 in F_2[t]: (t)^2 + 1^2. Every formal derivative is zero.",
  },
  {
    id: "frob-3",
    label: "Vanishing derivatives, p = 3",
    a: "t^3",
    b: "1",
    prime: 3,
    blurb: "Frobenius image of t and 1 in F_3[t]. The Wronskian collapses and the theorem is inapplicable.",
  },
  {
    id: "frob-5",
    label: "Vanishing derivatives, p = 5",
    a: "t^5",
    b: "1",
    prime: 5,
    blurb: "Frobenius image of t and 1 in F_5[t]. max deg = 5 while deg(rad) = 2, so the numerical bound fails.",
  },
];

function Tex({ tex, display = false }: { tex: string; display?: boolean }) {
  const html = katex.renderToString(tex, { throwOnError: false, displayMode: display });
  return <span dangerouslySetInnerHTML={{ __html: html }} />;
}

function polyToTex(raw: string): string {
  const spaced = raw
    .replace(/<=/g, "\\le ")
    .replace(/\*\*/g, "^")
    .replace(/\*/g, " ")
    .replace(/\s+/g, " ")
    .trim();
  return spaced.replace(/\^(\{[^}]+\}|\d+|[A-Za-z])/g, (_match, exp: string) =>
    exp.startsWith("{") ? `^{${exp.slice(1)}` : `^{${exp}}`,
  );
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function readString(record: MasonStothersResponse, key: string): string | null {
  const value = record[key];
  return typeof value === "string" ? value : null;
}

function readNumber(record: MasonStothersResponse, key: string): number | null {
  const value = record[key];
  return typeof value === "number" ? value : null;
}

function readBool(record: MasonStothersResponse, key: string): boolean | null {
  const value = record[key];
  return typeof value === "boolean" ? value : null;
}

function readSteps(record: MasonStothersResponse): ProofStep[] {
  const value = record.steps;
  if (!Array.isArray(value)) {
    return [];
  }
  return value.flatMap((item) => {
    if (!isRecord(item)) {
      return [];
    }
    return [
      {
        step: typeof item.step === "number" ? item.step : 0,
        title: typeof item.title === "string" ? item.title : "Step",
        expression: typeof item.expression === "string" ? item.expression : "",
        detail: typeof item.detail === "string" ? item.detail : "",
        passed: typeof item.passed === "boolean" ? item.passed : null,
      },
    ];
  });
}

function parseCoeffList(raw: string): number[] | null {
  const trimmed = raw.trim();
  if (!trimmed) {
    return null;
  }
  const body = trimmed.startsWith("[") ? trimmed.slice(1, trimmed.endsWith("]") ? -1 : undefined) : trimmed;
  const parts = body.split(",").map((part) => part.trim()).filter((part) => part.length > 0);
  if (parts.length === 0) {
    return null;
  }
  const coeffs = parts.map((part) => Number(part));
  if (coeffs.some((coeff) => !Number.isFinite(coeff))) {
    return null;
  }
  return coeffs;
}

function formatInput(value: PolyInput): string {
  return Array.isArray(value) ? value.join(", ") : value;
}

function powerOfTwo(k: number): { a: number; b: number; c: number } {
  const c = 2 ** k;
  return { a: 1, b: c - 1, c };
}

function notablePair(triple: AbcNotableTriple): { a: number; b: number } | null {
  if (typeof triple.a === "number" && typeof triple.b === "number" && triple.a > 0 && triple.b > 0) {
    return { a: triple.a, b: triple.b };
  }
  const examples = triple.examples;
  if (!Array.isArray(examples)) {
    return null;
  }
  for (const example of examples) {
    if (!isRecord(example)) {
      continue;
    }
    if (typeof example.a === "number" && typeof example.b === "number") {
      return { a: example.a, b: example.b };
    }
  }
  return null;
}

function notableLabel(triple: AbcNotableTriple): string {
  if (typeof triple.label === "string" && triple.label) {
    return triple.label;
  }
  if (typeof triple.name === "string" && triple.name) {
    return triple.name;
  }
  return triple.id;
}

function shadowBlock(title: string, value: unknown) {
  if (!isRecord(value)) {
    return null;
  }
  const factors = isRecord(value.prime_factors) ? value.prime_factors : {};
  const distinct = Array.isArray(value.distinct_primes)
    ? value.distinct_primes.filter((prime) => typeof prime === "number")
    : [];
  const factorTex = Object.entries(factors)
    .map(([prime, exp]) => (exp === 1 ? prime : `${prime}^{${String(exp)}}`))
    .join(" \\cdot ");
  return (
    <div key={title} className="rounded border border-[color:var(--color-studio-border)] p-3">
      <p className="font-mono text-xs text-[color:var(--color-studio-muted)]">{title}</p>
      <p className="mt-1 text-sm">
        <Tex tex={`n = ${String(value.n ?? "?")},\\ \\mathrm{rad} = ${String(value.radical ?? "?")}`} />
      </p>
      <p className="mt-1 text-sm">
        {factorTex ? <Tex tex={factorTex} /> : <span className="text-[color:var(--color-studio-muted)]">no prime factors</span>}
      </p>
      <p className="mt-1 font-mono text-xs text-[color:var(--color-studio-muted)]">
        distinct primes {distinct.length ? distinct.join(", ") : "—"}
      </p>
    </div>
  );
}

export default function PolyVsIntCompare() {
  const [coeffMode, setCoeffMode] = useState(false);
  const [aDraft, setADraft] = useState("t");
  const [bDraft, setBDraft] = useState("1");
  const [primeDraft, setPrimeDraft] = useState("");
  const [polyQuery, setPolyQuery] = useState<PolyDraft>({ a: "t", b: "1", prime: null });
  const [poly, setPoly] = useState<MasonStothersResponse | null>(null);
  const [polyError, setPolyError] = useState<string | null>(null);
  const [polyLoading, setPolyLoading] = useState(true);

  const [intA, setIntA] = useState(2);
  const [intB, setIntB] = useState(3 ** 10 * 109);
  const [familyK, setFamilyK] = useState(8);
  const [abc, setAbc] = useState<AbcResponse | null>(null);
  const [notable, setNotable] = useState<AbcNotableTriple[]>([]);
  const [intError, setIntError] = useState<string | null>(null);
  const [intLoading, setIntLoading] = useState(true);

  const applyPoly = useCallback((next: PolyDraft, drafts?: { a: string; b: string; prime: string }) => {
    setPolyQuery(next);
    setADraft(drafts?.a ?? formatInput(next.a));
    setBDraft(drafts?.b ?? formatInput(next.b));
    setPrimeDraft(drafts?.prime ?? (next.prime === null ? "" : String(next.prime)));
    setCoeffMode(Array.isArray(next.a) || Array.isArray(next.b));
  }, []);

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
    setPolyLoading(true);
    setPolyError(null);
    const body = {
      a: polyQuery.a,
      b: polyQuery.b,
      ...(polyQuery.prime === null ? {} : { prime: polyQuery.prime }),
    };
    postMasonStothers(body)
      .then((result) => {
        if (!cancelled) {
          setPoly(result);
        }
      })
      .catch((err: unknown) => {
        if (cancelled) {
          return;
        }
        setPoly(null);
        if (err instanceof ApiClientError) {
          setPolyError(formatApiErrorDetail(err.detail));
        } else {
          setPolyError(err instanceof Error ? err.message : "Mason–Stothers request failed");
        }
      })
      .finally(() => {
        if (!cancelled) {
          setPolyLoading(false);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [polyQuery]);

  useEffect(() => {
    let cancelled = false;
    setIntLoading(true);
    setIntError(null);
    getAbc({ a: intA, b: intB })
      .then((result) => {
        if (!cancelled) {
          setAbc(result);
        }
      })
      .catch((err: unknown) => {
        if (cancelled) {
          return;
        }
        setAbc(null);
        if (err instanceof ApiClientError) {
          setIntError(formatApiErrorDetail(err.detail));
        } else {
          setIntError(err instanceof Error ? err.message : "Integer abc request failed");
        }
      })
      .finally(() => {
        if (!cancelled) {
          setIntLoading(false);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [intA, intB]);

  function submitPolynomials(event: FormEvent) {
    event.preventDefault();
    let a: PolyInput;
    let b: PolyInput;
    if (coeffMode) {
      const aCoeffs = parseCoeffList(aDraft);
      const bCoeffs = parseCoeffList(bDraft);
      if (!aCoeffs || !bCoeffs) {
        setPolyError("Coefficient lists are comma-separated numbers, highest degree first.");
        return;
      }
      a = aCoeffs;
      b = bCoeffs;
    } else {
      if (!aDraft.trim() || !bDraft.trim()) {
        setPolyError("Enter polynomials a(t) and b(t).");
        return;
      }
      a = aDraft.trim();
      b = bDraft.trim();
    }
    const primeText = primeDraft.trim();
    let prime: number | null = null;
    if (primeText) {
      prime = Number(primeText);
      if (!Number.isInteger(prime) || prime < 2) {
        setPolyError("Leave the prime blank for Q[t], or enter a prime p for F_p[t].");
        return;
      }
    }
    setPolyError(null);
    applyPoly({ a, b, prime });
  }

  function applyPreset(preset: PolyPreset) {
    setPolyError(null);
    applyPoly(
      { a: preset.a, b: preset.b, prime: preset.prime },
      { a: preset.a, b: preset.b, prime: preset.prime === null ? "" : String(preset.prime) },
    );
    setCoeffMode(false);
  }

  function applyIntegers(a: number, b: number) {
    setIntError(null);
    setIntA(a);
    setIntB(b);
  }

  function applyFamily(k: number) {
    const triple = powerOfTwo(k);
    setFamilyK(k);
    applyIntegers(triple.a, triple.b);
  }

  const steps = poly ? readSteps(poly) : [];
  const domain = poly ? readString(poly, "domain") : null;
  const variable = poly ? (readString(poly, "variable") ?? "t") : "t";
  const allDerivativesZero = poly ? readBool(poly, "all_derivatives_zero") : null;
  const applicable = poly ? readBool(poly, "applicable") : null;
  const inequalityHolds = poly ? readBool(poly, "inequality_holds") : null;
  const alpoge = abc && isRecord(abc.alpoge_comparison) ? abc.alpoge_comparison : null;

  return (
    <section
      className="grid w-full gap-6 lg:grid-cols-2"
      aria-label="Polynomial versus integer comparison"
      data-testid="poly-vs-int-compare"
    >
      <article className="space-y-4 rounded-lg border border-[color:var(--color-studio-border)] bg-[color:var(--color-studio-surface)] p-4">
        <header className="space-y-2">
          <h2 className="text-xl font-semibold tracking-tight">Polynomials</h2>
          <p className="text-sm text-[color:var(--color-studio-muted)]">
            Mason–Stothers for <Tex tex="a(t)+b(t)=c(t)" /> over <Tex tex="\mathbb{Q}[t]" /> or{" "}
            <Tex tex="\mathbb{F}_p[t]" />. Characteristic <Tex tex="p" /> is the prime sent with the
            request. There is no separate Frobenius route: vanishing derivatives are read from{" "}
            <Tex tex="a'" />, <Tex tex="b'" />, <Tex tex="c'" />, the Wronskian, and whether the
            theorem applies.
          </p>
        </header>

        <div className="flex flex-wrap gap-2" role="group" aria-label="Polynomial presets">
          {POLY_PRESETS.map((preset) => (
            <button
              key={preset.id}
              type="button"
              className="rounded border border-[color:var(--color-studio-border)] px-2 py-1 text-left font-mono text-xs hover:text-[color:var(--color-studio-accent)]"
              onClick={() => applyPreset(preset)}
            >
              {preset.label}
            </button>
          ))}
        </div>

        <form className="space-y-3" onSubmit={submitPolynomials}>
          <label className="flex items-center gap-2 font-mono text-xs text-[color:var(--color-studio-muted)]">
            <input
              type="checkbox"
              checked={coeffMode}
              onChange={(event) => setCoeffMode(event.target.checked)}
            />
            Coefficient lists (highest degree first)
          </label>
          <label className="block space-y-1 text-sm">
            <span className="font-mono text-xs text-[color:var(--color-studio-muted)]">a(t)</span>
            <input
              value={aDraft}
              onChange={(event) => setADraft(event.target.value)}
              className="w-full rounded border border-[color:var(--color-studio-border)] bg-transparent px-2 py-1 font-mono text-sm"
              aria-label="Polynomial a"
            />
          </label>
          <label className="block space-y-1 text-sm">
            <span className="font-mono text-xs text-[color:var(--color-studio-muted)]">b(t)</span>
            <input
              value={bDraft}
              onChange={(event) => setBDraft(event.target.value)}
              className="w-full rounded border border-[color:var(--color-studio-border)] bg-transparent px-2 py-1 font-mono text-sm"
              aria-label="Polynomial b"
            />
          </label>
          <label className="block space-y-1 text-sm">
            <span className="font-mono text-xs text-[color:var(--color-studio-muted)]">
              prime p (blank means Q[t])
            </span>
            <input
              value={primeDraft}
              onChange={(event) => setPrimeDraft(event.target.value)}
              inputMode="numeric"
              className="w-full rounded border border-[color:var(--color-studio-border)] bg-transparent px-2 py-1 font-mono text-sm"
              aria-label="Characteristic prime"
            />
          </label>
          <button
            type="submit"
            className="rounded border border-[color:var(--color-studio-accent)] px-3 py-1.5 text-sm text-[color:var(--color-studio-accent)]"
          >
            Compare polynomials
          </button>
        </form>

        {polyError ? (
          <p className="text-sm text-amber-200" role="alert">
            {polyError}
          </p>
        ) : null}
        {polyLoading ? <p className="font-mono text-xs">Loading Mason–Stothers…</p> : null}

        {poly ? (
          <div className="space-y-3 text-sm">
            <p>
              <Tex
                tex={`${polyToTex(readString(poly, "a") ?? formatInput(polyQuery.a))}+${polyToTex(readString(poly, "b") ?? formatInput(polyQuery.b))}=${polyToTex(readString(poly, "c") ?? "c")}`}
              />
            </p>
            <p className="font-mono text-xs text-[color:var(--color-studio-muted)]">
              {domain ?? "domain"}[{variable}]
              {readBool(poly, "is_coprime") === false ? " · not coprime" : " · coprime"}
            </p>
            <p>
              <Tex
                tex={`\\deg a=${String(readNumber(poly, "deg_a") ?? "\\text{—}")},\\ \\deg b=${String(readNumber(poly, "deg_b") ?? "\\text{—}")},\\ \\deg c=${String(readNumber(poly, "deg_c") ?? "\\text{—}")}`}
              />
            </p>
            <p>
              <Tex tex={`a'=${polyToTex(readString(poly, "a_prime") ?? "0")}`} />
            </p>
            <p>
              <Tex tex={`b'=${polyToTex(readString(poly, "b_prime") ?? "0")}`} />
            </p>
            <p>
              <Tex tex={`c'=${polyToTex(readString(poly, "c_prime") ?? "0")}`} />
            </p>
            <p>
              <Tex tex={`W=${polyToTex(readString(poly, "wronskian") ?? "0")}`} />
              {readNumber(poly, "deg_wronskian") !== null ? (
                <>
                  {" "}
                  <Tex tex={`\\deg W=${String(readNumber(poly, "deg_wronskian"))}`} />
                </>
              ) : null}
            </p>
            <p>
              <Tex tex="\\max(\\deg a,\\deg b,\\deg c)\\le \\deg(\\mathrm{rad}(abc))-1" />
              {": "}
              {inequalityHolds === null ? "not evaluated" : inequalityHolds ? "holds" : "fails"}
              {applicable === false ? " (hypotheses not met)" : ""}
            </p>
            {allDerivativesZero ? (
              <p className="rounded border border-amber-500/40 bg-amber-500/10 p-3 text-amber-100">
                Every formal derivative is zero
                {polyQuery.prime !== null ? ` in characteristic ${polyQuery.prime}` : ""}. The Wronskian
                vanishes, so Mason–Stothers does not apply. That is the characteristic-p obstruction
                visible from this response. It is not a Frobenius endomorphism of Spec(Z).
              </p>
            ) : null}
            {typeof poly.inapplicable_reason === "string" ? (
              <p className="text-[color:var(--color-studio-muted)]">{poly.inapplicable_reason}</p>
            ) : null}
            {steps.length > 0 ? (
              <ol className="space-y-2">
                {steps.map((step) => (
                  <li key={`${step.step}-${step.title}`} className="rounded border border-[color:var(--color-studio-border)] p-2">
                    <p className="font-mono text-xs text-[color:var(--color-studio-muted)]">
                      {step.step}. {step.title}
                      {step.passed === null ? "" : step.passed ? " · passed" : " · failed"}
                    </p>
                    {step.expression ? (
                      <p className="mt-1">
                        <Tex tex={polyToTex(step.expression)} />
                      </p>
                    ) : null}
                    <p className="mt-1 text-[color:var(--color-studio-muted)]">{step.detail}</p>
                  </li>
                ))}
              </ol>
            ) : null}
          </div>
        ) : null}
      </article>

      <article className="space-y-4 rounded-lg border border-[color:var(--color-studio-border)] bg-[color:var(--color-studio-surface)] p-4">
        <header className="space-y-2">
          <h2 className="text-xl font-semibold tracking-tight">Integers</h2>
          <p className="text-sm text-[color:var(--color-studio-muted)]">
            For positive coprime integers, <Tex tex="c=a+b" /> and the display quality is{" "}
            <Tex tex="\\log c / \\log \\mathrm{rad}(abc)" />. Prime shadows record how each integer
            factors. The radical is scrambled across primes: there is no single derivative that sees
            all of them at once.
          </p>
        </header>

        <div className="flex flex-wrap gap-2" role="group" aria-label="Integer abc presets">
          {notable.map((triple) => {
            const pair = notablePair(triple);
            if (!pair) {
              return null;
            }
            return (
              <button
                key={triple.id}
                type="button"
                className="rounded border border-[color:var(--color-studio-border)] px-2 py-1 font-mono text-xs hover:text-[color:var(--color-studio-accent)]"
                onClick={() => {
                  applyIntegers(pair.a, pair.b);
                  if (triple.id === "power-of-two" && typeof triple.k === "number") {
                    setFamilyK(triple.k);
                  }
                }}
              >
                {notableLabel(triple)}
              </button>
            );
          })}
        </div>

        <label className="block space-y-2 text-sm">
          <span className="font-mono text-xs text-[color:var(--color-studio-muted)]">
            Power-of-two family, k = {familyK}: <Tex tex={`1+(2^{${familyK}}-1)=2^{${familyK}}`} />
          </span>
          <input
            type="range"
            min={1}
            max={16}
            value={familyK}
            aria-label="Power of two exponent"
            onChange={(event) => applyFamily(Number(event.target.value))}
            className="w-full"
          />
        </label>

        {intError ? (
          <p className="text-sm text-amber-200" role="alert">
            {intError}
          </p>
        ) : null}
        {intLoading ? <p className="font-mono text-xs">Loading integer abc…</p> : null}

        {abc ? (
          <div className="space-y-3 text-sm">
            <p>
              <Tex tex={`${abc.a}+${abc.b}=${abc.c}`} />
            </p>
            <p>
              <Tex tex={`\\mathrm{rad}(abc)=${abc.rad_abc}`} />
              {", quality "}
              <Tex tex={`\\approx ${abc.quality.toFixed(4)}`} />
            </p>
            <div className="grid gap-2">
              {shadowBlock("prime shadow of a", abc.prime_shadows.a)}
              {shadowBlock("prime shadow of b", abc.prime_shadows.b)}
              {shadowBlock("prime shadow of c", abc.prime_shadows.c)}
            </div>
            {alpoge ? (
              <div className="space-y-1 rounded border border-[color:var(--color-studio-border)] p-3">
                <p className="font-mono text-xs text-[color:var(--color-studio-muted)]">Alpöge comparison</p>
                <p>
                  <Tex tex="c^{D} \\le M^{D} \\cdot \\mathrm{rad}(abc)^{D+1}" />
                </p>
                <p className="font-mono text-xs text-[color:var(--color-studio-muted)]">
                  M = {String(alpoge.multiplier ?? "—")}, D = {String(alpoge.quality_denominator ?? "—")}, source{" "}
                  {String(alpoge.comparison_source ?? "—")} ({String(alpoge.epistemic_status ?? "—")})
                  {typeof alpoge.bound_holds === "boolean"
                    ? alpoge.bound_holds
                      ? ", bound holds for this triple"
                      : ", bound fails for this triple"
                    : ""}
                </p>
              </div>
            ) : null}
            <p className="text-[color:var(--color-studio-muted)]">
              The polynomial proof uses a Wronskian in one variable. Over Spec(Z) that derivative has
              no replacement: Frobenius exists only after reducing modulo a prime, and there is still
              no absolute shtuka whose slope would force the same radical bound for integers. High
              quality, including Reyssat, is an integer fact. It does not transport the characteristic-p
              identity back to Z. The Alpöge line above is a numerical comparison against announced
              constants, not a proof of the abc conjecture.
            </p>
          </div>
        ) : null}
      </article>
    </section>
  );
}
