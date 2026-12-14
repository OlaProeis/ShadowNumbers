"""Exact Mason-Stothers polynomial abc analysis and Frobenius map over Q[t] and F_p[t].

Provides exact symbolic polynomial arithmetic via ``sympy`` over ``QQ`` and
``GF(p)`` for:

- Computing ``c(t) = a(t) + b(t)`` and verifying coprimality ``gcd(a, b) == 1``.
- Computing exact degrees, the monic square-free radical ``rad(abc)``, and
  ``deg(rad(abc))``.
- Computing formal derivatives ``a'``, ``b'``, ``c'`` and the Wronskian
  ``W = a'b - ab'``.
- Step-by-step verification of the Mason-Stothers theorem:
  ``max(deg a, deg b, deg c) <= deg(rad(abc)) - 1``, cleanly handling
  constant, non-coprime, zero, and characteristic-``p`` zero-derivative cases.
- Demonstrating the Frobenius endomorphism ``f(t) -> f(t)^p`` in ``F_p[t]``.

>>> res = analyze_mason_stothers("t**3", "1")
>>> (res.max_deg, res.deg_rad_abc, res.inequality_holds)
(3, 4, True)
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from typing import Any, Sequence

import sympy as sp
from sympy import GF, QQ, Poly, Rational, Symbol, isprime
from sympy.parsing.sympy_parser import (
    convert_xor,
    implicit_multiplication_application,
    parse_expr,
    standard_transformations,
)

PolynomialInput = str | Poly | sp.Expr | int | Fraction | Sequence[int | Fraction | sp.Rational | str]

_PARSE_TRANSFORMS = standard_transformations + (
    convert_xor,
    implicit_multiplication_application,
)


def _validate_prime(prime: int | None) -> int | None:
    """Validate an optional prime modulus ``p``."""
    if prime is None:
        return None
    if isinstance(prime, bool) or not isinstance(prime, int) or not isprime(prime):
        raise ValueError(f"prime must be a prime integer, got {prime!r}")
    return prime


def _poly_degree(poly: Poly) -> int | None:
    """Return the exact integer degree of ``poly``, or ``None`` if ``poly`` is zero."""
    if poly.is_zero:
        return None
    return int(poly.degree())


def _poly_str(poly: Poly) -> str:
    """Return a clean string representation of ``poly.as_expr()``."""
    return str(poly.as_expr())


def _domain_for(prime: int | None) -> Any:
    """Return the SymPy coefficient domain ``QQ`` or ``GF(p)``."""
    return QQ if prime is None else GF(prime)


def parse_polynomial(
    poly_input: PolynomialInput,
    *,
    var: str = "t",
    prime: int | None = None,
) -> Poly:
    """Parse a polynomial expression or descending coefficient list into ``K[var]``.

    Parameters
    ----------
    poly_input:
        A SymPy ``Poly`` or ``Expr``, a string expression (supporting ``^`` or
        ``**``), a scalar (``int`` or ``Fraction``), or a sequence of
        coefficients in descending powers ``[c_d, ..., c_1, c_0]``.
    var:
        Indeterminate name (default ``"t"``).
    prime:
        Optional prime ``p``. If ``None``, coefficients live in ``QQ``;
        otherwise in ``GF(p)``.
    """
    _validate_prime(prime)
    if not var or not var.isidentifier():
        raise ValueError(f"var must be a valid identifier, got {var!r}")

    sym = Symbol(var)
    domain = _domain_for(prime)

    if isinstance(poly_input, Poly):
        expr = poly_input.as_expr()
        free = expr.free_symbols - {sym}
        if free:
            raise ValueError(
                f"Polynomial contains unexpected symbols {sorted(str(s) for s in free)}; expected only {var!r}"
            )
        return Poly(expr, sym, domain=domain)

    if isinstance(poly_input, str):
        text = poly_input.strip()
        if not text:
            raise ValueError("Polynomial string cannot be empty")
        expr = parse_expr(text, local_dict={var: sym}, transformations=_PARSE_TRANSFORMS)
        free = expr.free_symbols - {sym}
        if free:
            raise ValueError(
                f"Polynomial contains unexpected symbols {sorted(str(s) for s in free)}; expected only {var!r}"
            )
        return Poly(expr, sym, domain=domain)

    if isinstance(poly_input, (int, Fraction, sp.Basic)):
        if isinstance(poly_input, bool):
            raise TypeError("Boolean is not a valid polynomial input")
        expr = Rational(poly_input.numerator, poly_input.denominator) if isinstance(poly_input, Fraction) else sp.sympify(poly_input)
        free = expr.free_symbols - {sym}
        if free:
            raise ValueError(
                f"Polynomial contains unexpected symbols {sorted(str(s) for s in free)}; expected only {var!r}"
            )
        return Poly(expr, sym, domain=domain)

    if isinstance(poly_input, Sequence):
        if len(poly_input) == 0:
            return Poly(0, sym, domain=domain)
        coeffs = []
        for coeff in poly_input:
            if isinstance(coeff, bool):
                raise TypeError("Boolean is not a valid polynomial coefficient")
            if isinstance(coeff, Fraction):
                coeffs.append(Rational(coeff.numerator, coeff.denominator))
            elif isinstance(coeff, str):
                coeffs.append(Rational(coeff))
            else:
                coeffs.append(sp.sympify(coeff))
        return Poly.from_list(coeffs, sym, domain=domain)

    raise TypeError(f"Unsupported polynomial input type: {type(poly_input).__name__}")


@dataclass(frozen=True)
class ProofStep:
    """Single step in the Mason-Stothers verification trace."""

    step: int
    title: str
    expression: str
    detail: str
    passed: bool | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "step": self.step,
            "title": self.title,
            "expression": self.expression,
            "detail": self.detail,
            "passed": self.passed,
        }


@dataclass(frozen=True)
class MasonStothersResult:
    """Complete exact Mason-Stothers analysis for ``a(t) + b(t) = c(t)``."""

    domain: str
    prime: int | None
    variable: str
    a: str
    b: str
    c: str
    a_poly: Poly
    b_poly: Poly
    c_poly: Poly
    gcd_ab: str
    is_coprime: bool
    deg_a: int | None
    deg_b: int | None
    deg_c: int | None
    max_deg: int | None
    rad_abc: str | None
    rad_abc_poly: Poly | None
    deg_rad_abc: int | None
    a_prime: str
    b_prime: str
    c_prime: str
    a_prime_poly: Poly
    b_prime_poly: Poly
    c_prime_poly: Poly
    all_derivatives_zero: bool
    wronskian: str
    wronskian_poly: Poly
    deg_wronskian: int | None
    applicable: bool
    inapplicable_reason: str | None
    inequality_holds: bool | None
    lhs: int | None
    rhs: int | None
    steps: list[ProofStep]

    def to_dict(self) -> dict[str, Any]:
        return {
            "domain": self.domain,
            "prime": self.prime,
            "variable": self.variable,
            "a": self.a,
            "b": self.b,
            "c": self.c,
            "gcd_ab": self.gcd_ab,
            "is_coprime": self.is_coprime,
            "deg_a": self.deg_a,
            "deg_b": self.deg_b,
            "deg_c": self.deg_c,
            "max_deg": self.max_deg,
            "rad_abc": self.rad_abc,
            "deg_rad_abc": self.deg_rad_abc,
            "a_prime": self.a_prime,
            "b_prime": self.b_prime,
            "c_prime": self.c_prime,
            "all_derivatives_zero": self.all_derivatives_zero,
            "wronskian": self.wronskian,
            "deg_wronskian": self.deg_wronskian,
            "applicable": self.applicable,
            "inapplicable_reason": self.inapplicable_reason,
            "inequality_holds": self.inequality_holds,
            "lhs": self.lhs,
            "rhs": self.rhs,
            "steps": [s.to_dict() for s in self.steps],
        }


def analyze_mason_stothers(
    a: PolynomialInput,
    b: PolynomialInput,
    *,
    prime: int | None = None,
    var: str = "t",
) -> MasonStothersResult:
    """Analyze the polynomial abc triple ``a(t) + b(t) = c(t)`` over ``Q[t]`` or ``F_p[t]``.

    Computes exact degrees, coprimality, square-free radical ``rad(abc)``,
    formal derivatives, Wronskian ``W = a'b - ab'``, and a step-by-step
    verification of the Mason-Stothers inequality
    ``max(deg a, deg b, deg c) <= deg(rad(abc)) - 1``.
    """
    p = _validate_prime(prime)
    domain_label = "QQ" if p is None else f"GF({p})"

    a_poly = parse_polynomial(a, var=var, prime=p)
    b_poly = parse_polynomial(b, var=var, prime=p)
    c_poly = a_poly + b_poly

    deg_a = _poly_degree(a_poly)
    deg_b = _poly_degree(b_poly)
    deg_c = _poly_degree(c_poly)

    any_zero = a_poly.is_zero or b_poly.is_zero or c_poly.is_zero
    max_deg = None if any_zero else max(deg_a, deg_b, deg_c)  # type: ignore[type-var]

    gcd_poly = sp.gcd(a_poly, b_poly)
    if not gcd_poly.is_zero:
        gcd_poly = gcd_poly.monic()
    is_coprime = (not any_zero) and (gcd_poly.degree() == 0)

    a_prime_poly = a_poly.diff()
    b_prime_poly = b_poly.diff()
    c_prime_poly = c_poly.diff()
    all_derivatives_zero = a_prime_poly.is_zero and b_prime_poly.is_zero and c_prime_poly.is_zero

    wronskian_poly = a_prime_poly * b_poly - a_poly * b_prime_poly
    deg_wronskian = _poly_degree(wronskian_poly)

    if any_zero:
        rad_abc_poly = None
        rad_abc_str = None
        deg_rad_abc = None
    else:
        product_poly = a_poly * b_poly * c_poly
        rad_abc_poly = product_poly.sqf_part().monic()
        rad_abc_str = _poly_str(rad_abc_poly)
        deg_rad_abc = _poly_degree(rad_abc_poly)

    lhs = max_deg
    rhs = None if deg_rad_abc is None else deg_rad_abc - 1
    inequality_holds = None if (lhs is None or rhs is None) else (lhs <= rhs)

    steps: list[ProofStep] = []
    step_num = 1

    steps.append(
        ProofStep(
            step=step_num,
            title="Compute sum c = a + b",
            expression=f"c({var}) = {_poly_str(c_poly)}",
            detail=f"Degrees over {domain_label}[{var}]: deg(a)={deg_a}, deg(b)={deg_b}, deg(c)={deg_c}.",
            passed=not any_zero,
        )
    )
    step_num += 1

    steps.append(
        ProofStep(
            step=step_num,
            title="Check coprimality gcd(a, b) = 1",
            expression=f"gcd(a, b) = {_poly_str(gcd_poly)}",
            detail=(
                "a, b, c are pairwise coprime."
                if is_coprime
                else "Coprimality hypothesis fails (a, b, or c is zero, or gcd(a, b) is non-constant)."
            ),
            passed=is_coprime,
        )
    )
    step_num += 1

    steps.append(
        ProofStep(
            step=step_num,
            title="Compute formal derivatives",
            expression=f"a' = {_poly_str(a_prime_poly)}, b' = {_poly_str(b_prime_poly)}, c' = {_poly_str(c_prime_poly)}",
            detail=(
                (
                    f"All derivatives vanish in GF({p})[{var}] (a, b, c lie in GF({p})[{var}^{p}], the Frobenius image)."
                    if p is not None
                    else "All derivatives vanish because a, b, and c are constant polynomials."
                )
                if all_derivatives_zero
                else "At least one formal derivative is nonzero."
            ),
            passed=not all_derivatives_zero,
        )
    )
    step_num += 1

    steps.append(
        ProofStep(
            step=step_num,
            title="Compute Wronskian W = a'b - ab'",
            expression=f"W({var}) = {_poly_str(wronskian_poly)}",
            detail=(
                "W = 0; the Wronskian degree bound cannot be applied."
                if wronskian_poly.is_zero
                else f"W is nonzero with deg(W) = {deg_wronskian}."
            ),
            passed=not wronskian_poly.is_zero,
        )
    )
    step_num += 1

    applicable = True
    inapplicable_reason: str | None = None

    if any_zero:
        applicable = False
        inapplicable_reason = "Mason-Stothers requires nonzero polynomials a, b, and c = a + b."
    elif not is_coprime:
        applicable = False
        inapplicable_reason = f"Mason-Stothers requires coprime polynomials, but gcd(a, b) = {_poly_str(gcd_poly)}."
    elif all_derivatives_zero:
        applicable = False
        if p is None:
            inapplicable_reason = "Mason-Stothers requires at least one non-constant polynomial (not all derivatives zero)."
        else:
            inapplicable_reason = (
                f"All derivatives vanish in GF({p})[{var}] because a, b, c are {p}-th powers "
                f"(Frobenius obstruction in characteristic {p})."
            )
    elif wronskian_poly.is_zero:
        applicable = False
        inapplicable_reason = "Wronskian W = a'b - ab' vanishes identically."

    if not any_zero and rad_abc_poly is not None and deg_rad_abc is not None:
        steps.append(
            ProofStep(
                step=step_num,
                title="Compute square-free radical rad(abc)",
                expression=f"rad(abc) = {rad_abc_str}",
                detail=f"deg(rad(abc)) = {deg_rad_abc}.",
                passed=True,
            )
        )
        step_num += 1

    if applicable and lhs is not None and rhs is not None and deg_wronskian is not None:
        g_a = sp.gcd(a_poly, a_prime_poly).monic()
        g_b = sp.gcd(b_poly, b_prime_poly).monic()
        g_c = sp.gcd(c_poly, c_prime_poly).monic()
        g_prod = g_a * g_b * g_c
        _, rem = sp.div(wronskian_poly, g_prod)
        divides_w = rem.is_zero
        deg_g = int(g_prod.degree())

        steps.append(
            ProofStep(
                step=step_num,
                title="Divisibility gcd(a,a')*gcd(b,b')*gcd(c,c') | W",
                expression=f"deg(G) = {deg_g} <= deg(W) = {deg_wronskian}",
                detail=(
                    "Pairwise coprime repeated-factor parts divide W = a'b - ab' = a'c - ac' = c'b - cb'."
                    if divides_w
                    else "Unexpected divisibility failure."
                ),
                passed=divides_w and deg_g <= deg_wronskian,
            )
        )
        step_num += 1

        steps.append(
            ProofStep(
                step=step_num,
                title="Verify Mason-Stothers inequality",
                expression=f"max(deg a, deg b, deg c) = {lhs} <= deg(rad(abc)) - 1 = {rhs}",
                detail=f"Inequality holds: {lhs} <= {rhs}.",
                passed=inequality_holds,
            )
        )
    elif lhs is not None and rhs is not None:
        steps.append(
            ProofStep(
                step=step_num,
                title="Mason-Stothers inequality (theorem hypotheses not met)",
                expression=f"max(deg a, deg b, deg c) = {lhs}, deg(rad(abc)) - 1 = {rhs}",
                detail=f"{inapplicable_reason} Numerical comparison {lhs} <= {rhs} is {inequality_holds}.",
                passed=False,
            )
        )

    return MasonStothersResult(
        domain=domain_label,
        prime=p,
        variable=var,
        a=_poly_str(a_poly),
        b=_poly_str(b_poly),
        c=_poly_str(c_poly),
        a_poly=a_poly,
        b_poly=b_poly,
        c_poly=c_poly,
        gcd_ab=_poly_str(gcd_poly),
        is_coprime=is_coprime,
        deg_a=deg_a,
        deg_b=deg_b,
        deg_c=deg_c,
        max_deg=max_deg,
        rad_abc=rad_abc_str,
        rad_abc_poly=rad_abc_poly,
        deg_rad_abc=deg_rad_abc,
        a_prime=_poly_str(a_prime_poly),
        b_prime=_poly_str(b_prime_poly),
        c_prime=_poly_str(c_prime_poly),
        a_prime_poly=a_prime_poly,
        b_prime_poly=b_prime_poly,
        c_prime_poly=c_prime_poly,
        all_derivatives_zero=all_derivatives_zero,
        wronskian=_poly_str(wronskian_poly),
        wronskian_poly=wronskian_poly,
        deg_wronskian=deg_wronskian,
        applicable=applicable,
        inapplicable_reason=inapplicable_reason,
        inequality_holds=inequality_holds,
        lhs=lhs,
        rhs=rhs,
        steps=steps,
    )


@dataclass(frozen=True)
class FrobeniusResult:
    """Result of applying the Frobenius map ``f(t) -> f(t)^p`` in ``F_p[t]``."""

    prime: int
    variable: str
    f: str
    f_poly: Poly
    f_pow_p: str
    f_pow_p_poly: Poly
    f_of_t_pow_p: str
    f_of_t_pow_p_poly: Poly
    matches_t_pow_p: bool
    derivative_of_image: str
    derivative_is_zero: bool
    deg_f: int | None
    deg_image: int | None

    def to_dict(self) -> dict[str, Any]:
        return {
            "prime": self.prime,
            "variable": self.variable,
            "f": self.f,
            "f_pow_p": self.f_pow_p,
            "f_of_t_pow_p": self.f_of_t_pow_p,
            "matches_t_pow_p": self.matches_t_pow_p,
            "derivative_of_image": self.derivative_of_image,
            "derivative_is_zero": self.derivative_is_zero,
            "deg_f": self.deg_f,
            "deg_image": self.deg_image,
        }


def frobenius_map(
    f: PolynomialInput,
    prime: int,
    *,
    var: str = "t",
) -> FrobeniusResult:
    """Apply the Frobenius endomorphism ``f(t) -> f(t)^p`` in ``F_p[t]``.

    Also computes ``f(t^p)`` to verify the characteristic-``p`` identity
    ``f(t)^p = f(t^p)`` over ``F_p[t]`` and confirms that ``(f(t)^p)' = 0``.
    """
    p = _validate_prime(prime)
    assert p is not None

    sym = Symbol(var)
    f_poly = parse_polynomial(f, var=var, prime=p)
    f_pow_p_poly = f_poly ** p
    f_of_t_pow_p_poly = Poly(f_poly.as_expr().subs(sym, sym ** p), sym, domain=GF(p))
    deriv_poly = f_pow_p_poly.diff()

    return FrobeniusResult(
        prime=p,
        variable=var,
        f=_poly_str(f_poly),
        f_poly=f_poly,
        f_pow_p=_poly_str(f_pow_p_poly),
        f_pow_p_poly=f_pow_p_poly,
        f_of_t_pow_p=_poly_str(f_of_t_pow_p_poly),
        f_of_t_pow_p_poly=f_of_t_pow_p_poly,
        matches_t_pow_p=(f_pow_p_poly == f_of_t_pow_p_poly),
        derivative_of_image=_poly_str(deriv_poly),
        derivative_is_zero=deriv_poly.is_zero,
        deg_f=_poly_degree(f_poly),
        deg_image=_poly_degree(f_pow_p_poly),
    )


def frobenius_triple(
    a: PolynomialInput,
    b: PolynomialInput,
    prime: int,
    *,
    var: str = "t",
) -> MasonStothersResult:
    """Apply Frobenius ``f -> f^p`` to ``a, b`` in ``F_p[t]`` and analyze ``a^p + b^p = (a + b)^p``.

    Demonstrates the characteristic-``p`` obstruction where all formal
    derivatives and the Wronskian vanish identically.
    """
    p = _validate_prime(prime)
    assert p is not None
    a_img = frobenius_map(a, p, var=var).f_pow_p_poly
    b_img = frobenius_map(b, p, var=var).f_pow_p_poly
    return analyze_mason_stothers(a_img, b_img, prime=p, var=var)


__all__ = [
    "FrobeniusResult",
    "MasonStothersResult",
    "PolynomialInput",
    "ProofStep",
    "analyze_mason_stothers",
    "frobenius_map",
    "frobenius_triple",
    "parse_polynomial",
]
