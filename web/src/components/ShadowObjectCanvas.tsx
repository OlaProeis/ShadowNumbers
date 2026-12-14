import katex from "katex";
import { useCallback, useEffect, useMemo, useState, type FormEvent } from "react";
import {
  ApiClientError,
  formatApiErrorDetail,
  getAbcNotable,
  getShadows,
  type AbcNotableTriple,
  type PadicPlace,
  type ShadowsResponse,
} from "../api/client";

type Lens = "intuition" | "formal";

type Rational = { numerator: number; denominator: number };

const DEFAULT_PRIMES = "2,3,5,7";
const FIXED_PRESETS: { label: string; numerator: number; denominator: number }[] = [
  { label: "12/1", numerator: 12, denominator: 1 },
  { label: "360/1", numerator: 360, denominator: 1 },
  { label: "2^10/3^5", numerator: 2 ** 10, denominator: 3 ** 5 },
];

function gcd(a: number, b: number): number {
  let x = Math.abs(a);
  let y = Math.abs(b);
  while (y !== 0) {
    const t = y;
    y = x % y;
    x = t;
  }
  return x || 1;
}

function normalize(numerator: number, denominator: number): Rational {
  if (!Number.isInteger(numerator) || !Number.isInteger(denominator) || denominator === 0) {
    return { numerator, denominator };
  }
  const sign = denominator < 0 ? -1 : 1;
  const g = gcd(numerator, denominator);
  return {
    numerator: (sign * numerator) / g,
    denominator: (sign * denominator) / g,
  };
}

function readQueryRational(): Rational {
  const params = new URLSearchParams(window.location.search);
  const numerator = Number(params.get("numerator"));
  const denominator = Number(params.get("denominator"));
  if (
    Number.isInteger(numerator) &&
    Number.isInteger(denominator) &&
    denominator !== 0
  ) {
    return normalize(numerator, denominator);
  }
  return { numerator: 12, denominator: 1 };
}

function Tex({ tex }: { tex: string }) {
  const html = katex.renderToString(tex, { throwOnError: false, displayMode: false });
  return <span dangerouslySetInnerHTML={{ __html: html }} />;
}

function placeNormTex(place: PadicPlace): string {
  return `|x|_{${place.prime}} = ${place.norm.replace("/", "\\,/")}`;
}

function resolveNotableTriple(
  triple: AbcNotableTriple,
): { id: string; a: number; b: number; c: number; label: string } | null {
  if (
    typeof triple.a === "number" &&
    typeof triple.b === "number" &&
    typeof triple.c === "number"
  ) {
    const label =
      typeof triple.label === "string"
        ? triple.label
        : typeof triple.name === "string"
          ? `${triple.name} (${triple.a}+${triple.b}=${triple.c})`
          : `${triple.a}+${triple.b}=${triple.c}`;
    return { id: triple.id, a: triple.a, b: triple.b, c: triple.c, label };
  }
  const examples = triple.examples;
  if (Array.isArray(examples)) {
    const picked = [...examples]
      .reverse()
      .find(
        (ex): ex is Record<string, unknown> =>
          typeof ex === "object" &&
          ex !== null &&
          typeof (ex as Record<string, unknown>).a === "number" &&
          typeof (ex as Record<string, unknown>).b === "number" &&
          typeof (ex as Record<string, unknown>).c === "number",
      );
    if (picked) {
      const a = picked.a as number;
      const b = picked.b as number;
      const c = picked.c as number;
      const name = typeof triple.name === "string" ? triple.name : triple.id;
      return { id: triple.id, a, b, c, label: `${name} (${a}+${b}=${c})` };
    }
  }
  return null;
}

export default function ShadowObjectCanvas() {
  const initial = useMemo(() => readQueryRational(), []);
  const [numerator, setNumerator] = useState(initial.numerator);
  const [denominator, setDenominator] = useState(initial.denominator);
  const [draftNum, setDraftNum] = useState(String(initial.numerator));
  const [draftDen, setDraftDen] = useState(String(initial.denominator));
  const [lens, setLens] = useState<Lens>("intuition");
  const [shadows, setShadows] = useState<ShadowsResponse | null>(null);
  const [notable, setNotable] = useState<AbcNotableTriple[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const applyRational = useCallback((next: Rational) => {
    const reduced = normalize(next.numerator, next.denominator);
    setNumerator(reduced.numerator);
    setDenominator(reduced.denominator);
    setDraftNum(String(reduced.numerator));
    setDraftDen(String(reduced.denominator));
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
    setLoading(true);
    setError(null);
    getShadows({
      numerator,
      denominator,
      primes: DEFAULT_PRIMES,
      depth: 6,
    })
      .then((body) => {
        if (!cancelled) {
          setShadows(body);
        }
      })
      .catch((err: unknown) => {
        if (cancelled) {
          return;
        }
        if (err instanceof ApiClientError) {
          setError(formatApiErrorDetail(err.detail));
        } else {
          setError(err instanceof Error ? err.message : "Shadow request failed");
        }
        setShadows(null);
      })
      .finally(() => {
        if (!cancelled) {
          setLoading(false);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [numerator, denominator]);

  function submitFraction(event: FormEvent) {
    event.preventDefault();
    const nextNum = Number(draftNum);
    const nextDen = Number(draftDen);
    if (!Number.isInteger(nextNum) || !Number.isInteger(nextDen) || nextDen === 0) {
      setError("Enter an integer numerator and a non-zero integer denominator.");
      return;
    }
    setError(null);
    applyRational({ numerator: nextNum, denominator: nextDen });
  }

  function scaleByPrime(prime: number, direction: "multiply" | "divide") {
    if (direction === "multiply") {
      applyRational({ numerator: numerator * prime, denominator });
      return;
    }
    if (numerator % prime === 0) {
      applyRational({ numerator: numerator / prime, denominator });
      return;
    }
    applyRational({ numerator, denominator: denominator * prime });
  }

  const formalProduct = shadows
    ? `\\prod_v |x|_v = ${shadows.product_exact.replace("/", "\\,/")} `
    : "\\prod_v |x|_v = 1";

  return (
    <section
      className="w-full space-y-6"
      aria-label="Shadow object canvas"
      data-testid="shadow-object-canvas"
    >
      <header className="space-y-2">
        <h2 className="text-2xl font-semibold tracking-tight">One number, many shadows</h2>
        <p className="max-w-3xl text-sm text-[color:var(--color-studio-muted)]">
          A rational has a real size and a p-adic size at every prime. The product of those
          sizes is exactly 1.
        </p>
        <div className="flex flex-wrap gap-2" role="group" aria-label="Explanation lens">
          <button
            type="button"
            aria-pressed={lens === "intuition"}
            className="rounded border border-[color:var(--color-studio-border)] px-3 py-1 font-mono text-xs"
            onClick={() => setLens("intuition")}
          >
            Intuition
          </button>
          <button
            type="button"
            aria-pressed={lens === "formal"}
            className="rounded border border-[color:var(--color-studio-border)] px-3 py-1 font-mono text-xs"
            onClick={() => setLens("formal")}
          >
            Formal Math
          </button>
        </div>
        {lens === "intuition" ? (
          <p data-testid="lens-copy">
            Multiplying by a prime stretches the real shadow and shrinks that prime&apos;s
            ultrametric shadow, so the balance beam stays level.
          </p>
        ) : (
          <p data-testid="lens-copy">
            <Tex tex="|x|_{\infty} \prod_p |x|_p = 1" />
            <span className="mx-2">with</span>
            <Tex tex="|x|_p = p^{-v_p(x)}" />
          </p>
        )}
      </header>

      <form className="flex flex-wrap items-end gap-3" onSubmit={submitFraction}>
        <label className="flex flex-col gap-1 font-mono text-xs">
          numerator
          <input
            aria-label="numerator"
            className="rounded border border-[color:var(--color-studio-border)] bg-transparent px-2 py-1"
            value={draftNum}
            onChange={(event) => setDraftNum(event.target.value)}
          />
        </label>
        <label className="flex flex-col gap-1 font-mono text-xs">
          denominator
          <input
            aria-label="denominator"
            className="rounded border border-[color:var(--color-studio-border)] bg-transparent px-2 py-1"
            value={draftDen}
            onChange={(event) => setDraftDen(event.target.value)}
          />
        </label>
        <button type="submit" className="rounded border px-3 py-1 text-sm">
          Show shadows
        </button>
      </form>

      <div className="flex flex-wrap gap-2" role="group" aria-label="Presets">
        {FIXED_PRESETS.map((preset) => (
          <button
            key={preset.label}
            type="button"
            className="rounded border border-[color:var(--color-studio-border)] px-2 py-1 font-mono text-xs"
            onClick={() =>
              applyRational({
                numerator: preset.numerator,
                denominator: preset.denominator,
              })
            }
          >
            {preset.label}
          </button>
        ))}
        {notable
          .map(resolveNotableTriple)
          .filter((item): item is NonNullable<typeof item> => item !== null)
          .map((triple) => (
            <button
              key={triple.id}
              type="button"
              className="rounded border border-[color:var(--color-studio-border)] px-2 py-1 font-mono text-xs"
              onClick={() => applyRational({ numerator: triple.c, denominator: 1 })}
            >
              {triple.label}
            </button>
          ))}
      </div>

      {error ? (
        <p role="alert" className="text-sm text-amber-200">
          {error}
        </p>
      ) : null}
      {loading && !shadows ? <p role="status">Loading shadows…</p> : null}

      {shadows ? (
        <div className="grid gap-4 md:grid-cols-[minmax(0,1fr)_auto_minmax(0,1fr)] md:items-center">
          <article
            className="rounded-lg border border-[color:var(--color-studio-accent)] bg-[color:var(--color-studio-surface)] p-4"
            data-testid="source-object"
          >
            <h3 className="font-mono text-xs uppercase tracking-widest text-[color:var(--color-studio-muted)]">
              Source Object
            </h3>
            <p className="mt-2 font-mono text-2xl">{shadows.x}</p>
            {lens === "formal" ? <Tex tex={`x = ${shadows.x.replace("/", "\\,/ ")}`} /> : null}
          </article>
          <div
            aria-hidden="true"
            className="hidden h-px bg-[color:var(--color-studio-accent)] md:block md:w-10"
          />
          <article
            className="rounded-lg border border-[color:var(--color-studio-border)] p-4"
            data-testid="real-shadow"
          >
            <h3 className="font-mono text-xs uppercase tracking-widest text-[color:var(--color-studio-muted)]">
              Real shadow
            </h3>
            <p className="mt-2 font-mono text-xl">{shadows.infinity_norm}</p>
            {lens === "formal" ? (
              <Tex tex={`|x|_{\\infty} = ${shadows.infinity_norm.replace("/", "\\,/ ")}`} />
            ) : (
              <p className="text-sm text-[color:var(--color-studio-muted)]">
                Usual absolute value on the real line.
              </p>
            )}
          </article>
        </div>
      ) : null}

      <div className="grid gap-3 sm:grid-cols-2" aria-label="p-adic shadows">
        {(shadows?.padic ?? []).map((place) => (
          <article
            key={place.prime}
            className="rounded-lg border border-[color:var(--color-studio-border)] p-3"
            data-testid={`padic-${place.prime}`}
          >
            <header className="flex items-baseline justify-between gap-2">
              <h3 className="font-mono text-sm">p = {place.prime}</h3>
              <span className="font-mono text-xs">{place.norm}</span>
            </header>
            {lens === "formal" ? (
              <p className="mt-1">
                <Tex tex={placeNormTex(place)} />
              </p>
            ) : (
              <p className="mt-1 text-sm text-[color:var(--color-studio-muted)]">
                {place.nontrivial
                  ? `Divisible to valuation ${place.valuation}. Closer to 0 in the ${place.prime}-adics means a smaller norm.`
                  : `Prime ${place.prime} does not divide this rational, so the shadow has size 1.`}
              </p>
            )}
            <ol className="mt-2 flex flex-wrap gap-1" aria-label={`digits base ${place.prime}`}>
              {place.digits.map((digit, index) => (
                <li
                  key={`${place.prime}-${index}`}
                  className="rounded bg-[color:var(--color-studio-surface)] px-1.5 font-mono text-xs"
                >
                  {digit}
                </li>
              ))}
            </ol>
            <ul className="mt-2 space-y-1">
              {place.balls.map((ball) => (
                <li
                  key={`${place.prime}-${ball.level}-${ball.residue}`}
                  className="border-l border-[color:var(--color-studio-accent)] pl-2 font-mono text-xs"
                  style={{ marginLeft: `${ball.level * 8}px` }}
                >
                  ball level {ball.level}: center {ball.center}, radius {ball.radius}
                </li>
              ))}
            </ul>
            <div className="mt-2 flex gap-2">
              <button
                type="button"
                className="rounded border px-2 py-0.5 font-mono text-xs"
                onClick={() => scaleByPrime(place.prime, "multiply")}
              >
                ×{place.prime}
              </button>
              <button
                type="button"
                className="rounded border px-2 py-0.5 font-mono text-xs"
                onClick={() => scaleByPrime(place.prime, "divide")}
              >
                ÷{place.prime}
              </button>
            </div>
          </article>
        ))}
      </div>

      {shadows ? (
        <section
          aria-label="Product formula balance beam"
          data-testid="balance-beam"
          data-balanced={shadows.product_holds ? "true" : "false"}
          className="rounded-lg border border-[color:var(--color-studio-border)] p-4"
        >
          <h3 className="font-mono text-xs uppercase tracking-widest text-[color:var(--color-studio-muted)]">
            Product Formula Balance Beam
          </h3>
          <div
            className="mx-auto mt-4 h-2 w-full max-w-md rounded-full bg-[color:var(--color-studio-accent)]"
            style={{
              transform: shadows.product_holds ? "rotate(0deg)" : "rotate(-6deg)",
            }}
          />
          <p className="mt-3 font-mono text-sm">
            product {shadows.product_exact}{" "}
            {shadows.product_holds ? "(balanced)" : "(unbalanced)"}
          </p>
          {lens === "formal" ? (
            <p className="mt-1">
              <Tex tex={formalProduct} />
            </p>
          ) : (
            <p className="mt-1 text-sm text-[color:var(--color-studio-muted)]">
              Real size times every prime shadow multiplies back to 1.
            </p>
          )}
        </section>
      ) : null}
    </section>
  );
}
