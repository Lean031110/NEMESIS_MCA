#!/usr/bin/env python3
"""Reference implementations, derived independently of the audited engine.

Nothing in this module imports `omega_sim`.  Each routine documents the route it
takes and why that route is not the engine's:

  wilson_by_score_quadratic   solve the score inequality for the unknown
                              coverage probability (roots of a quadratic)
                              instead of evaluating the closed form
  t_sf_by_quadrature          integrate the Student density written from
                              `math.lgamma` instead of calling `scipy.stats.t`
  t_statistic_from_sample     the statistic built from mean, sd, n and margin,
                              recomputed by hand from a list of observations
  holm_step_down              a plain rank loop instead of the vectorised
                              argsort/take_along_axis construction
  iut_max_p                   the intersection-union p-value as the maximum of
                              the component p-values
  correlation_from_loadings   correlation as a cosine between loading vectors
                              instead of the closed-form total
  residual_by_bisection       the residual found by a root finder on the
                              measured correlation instead of an algebraic
                              inversion
  det3_by_cofactor            a 3x3 determinant by cofactor expansion
  exact_binomial_*            an exact binomial criterion with `math.comb`
  smallest_n_by_enumeration   brute force over every integer
  normal_abs_moment_by_quad   E|X| by quadrature instead of the closed form
  divergence_of_inverse       the divergence of E[1/|S0|] by quadrature on a
                              shrinking neighbourhood of zero

Tolerances are declared at the call site, in `checks.py`.
"""

from __future__ import annotations

import math
from typing import Callable, Dict, Iterable, List, Sequence, Tuple

import numpy as np
from scipy import integrate


# ---------------------------------------------------------------------------
# 1. Wilson score interval, by solving the score equation
# ---------------------------------------------------------------------------

def wilson_by_score_quadratic(k: int, n: int, z: float) -> Tuple[float, float]:
    """Bounds of the Wilson interval as the roots of a quadratic.

    The score interval is the set of candidate coverages p0 that are not
    rejected by the score test:

        (p_hat - p0)^2 <= z^2 * p0 (1 - p0) / n,      p_hat = k / n

    Multiplying by n and collecting in p0 gives

        (n + z^2) p0^2 - (2 n p_hat + z^2) p0 + n p_hat^2 <= 0,

    a convex quadratic in p0 whose roots are the interval limits.  This route
    never evaluates the engine's `centre ± half` expression, so agreement is
    evidence that the closed form and the score-test definition coincide.
    """
    if n <= 0:
        raise ValueError("n must be positive")
    if not 0 <= k <= n:
        raise ValueError("k must lie in [0, n]")
    p_hat = k / n
    a = n + z * z
    b = -(2.0 * n * p_hat + z * z)
    c = n * p_hat * p_hat
    disc = b * b - 4.0 * a * c
    if disc < 0.0:                     # cannot happen for 0 <= p_hat <= 1
        raise ValueError(f"negative discriminant for k={k}, n={n}")
    root = math.sqrt(disc)
    lo = (-b - root) / (2.0 * a)
    hi = (-b + root) / (2.0 * a)
    return max(0.0, lo), min(1.0, hi)


def wilson_special_case_upper(k: int, n: int, z: float) -> float:
    """Analytic upper limit when k = 0: z^2 / (n + z^2).

    A second, independent expression for one special case, used to check the
    quadratic solver against an identity rather than against another
    implementation.
    """
    if k != 0:
        raise ValueError("this identity holds only for k = 0")
    return z * z / (n + z * z)


# ---------------------------------------------------------------------------
# 2. Holm step-down
# ---------------------------------------------------------------------------

def holm_step_down(pvalues: Sequence[float], alpha: float) -> List[bool]:
    """Holm's step-down procedure written as a plain rank loop.

    Order the p-values; at rank k (1-based) reject if
    p_(k) <= alpha / (m - k + 1); stop at the first failure, and do not reject
    any hypothesis after it.  The comparison is `<=`, so exact equality with a
    threshold rejects (this is the boundary convention under test).
    """
    m = len(pvalues)
    order = sorted(range(m), key=lambda i: pvalues[i])
    reject = [False] * m
    for rank, index in enumerate(order, start=1):
        threshold = alpha / (m - rank + 1)
        if pvalues[index] <= threshold:
            reject[index] = True
        else:
            break
    return reject


# ---------------------------------------------------------------------------
# 3. Student t: statistic and tail by quadrature
# ---------------------------------------------------------------------------

def student_t_pdf(x: float, df: float) -> float:
    """Student density from `math.lgamma`, written out explicitly."""
    if df <= 0:
        raise ValueError("df must be positive")
    log_norm = math.lgamma((df + 1.0) / 2.0) - math.lgamma(df / 2.0) \
        - 0.5 * math.log(df * math.pi)
    return math.exp(log_norm - (df + 1.0) / 2.0 * math.log1p(x * x / df))


def t_sf_by_quadrature(t: float, df: float) -> float:
    """P(T > t) for a Student t with `df` degrees of freedom, by quadrature.

    The engine calls `scipy.stats.t.sf`; this integrates the density above the
    observed statistic directly, so the two agree only if both are right.
    """
    if df <= 0:
        raise ValueError("df must be positive")
    if t > 1e7:                        # tail is below double precision
        return 0.0
    if t < -1e7:
        return 1.0
    value, _error = integrate.quad(lambda u: student_t_pdf(u, df), t, math.inf,
                                   limit=400)
    return min(1.0, max(0.0, value))


def t_statistic_from_sample(values: Iterable[float], margin: float) -> Tuple[float, float, int]:
    """(t, sd, df) rebuilt from the observations, using ddof = 1."""
    xs = list(values)
    n = len(xs)
    if n < 2:
        raise ValueError("at least two observations are needed")
    mean = sum(xs) / n
    var = sum((x - mean) ** 2 for x in xs) / (n - 1)
    sd = math.sqrt(var)
    df = n - 1
    if sd == 0.0:
        raise ValueError("sample has zero variance; the limit is used instead")
    return (mean - margin) / (sd / math.sqrt(n)), sd, df


def t_p_one_sided(values: Iterable[float], margin: float) -> Tuple[float, float]:
    """One-sided p-value for mean > margin, computed from the sample."""
    t, _sd, df = t_statistic_from_sample(values, margin)
    return t_sf_by_quadrature(t, df), t


# ---------------------------------------------------------------------------
# 4. Zero-variance limit
# ---------------------------------------------------------------------------

def zero_variance_limit(mean: float, margin: float, n: int,
                        sd: float = 1e-9) -> float:
    """p-value of the t test at a variance too small to resolve.

    With sd -> 0 the statistic diverges as (mean - margin)/(sd/sqrt(n)).  The
    limit is therefore 0 when the mean exceeds the margin and 1 when it falls
    short, and the engine's convention (p = 0 above the margin, 1 at or below)
    is exactly that limit.  Equality (mean == margin) is the indeterminate case
    and the convention resolves it as "no evidence", p = 1.
    """
    if mean == margin:
        return 1.0
    t = (mean - margin) / (sd / math.sqrt(n))
    return t_sf_by_quadrature(t, n - 1)


# ---------------------------------------------------------------------------
# 5. Intersection-union test
# ---------------------------------------------------------------------------

def iut_max_p(component_p: Sequence[float]) -> float:
    """IUT p-value: the maximum of the component p-values.

    The joint claim ("all clauses hold") is a union-of-null-hypotheses problem;
    its p-value is the largest component p-value, and it rejects at level
    alpha only if every component does.  Written here as a reduction so the
    equivalence of the two descriptions can be tested exhaustively.
    """
    if not component_p:
        raise ValueError("at least one component is required")
    return max(component_p)


def iut_all_reject(component_p: Sequence[float], alpha: float) -> bool:
    """Direct reading of the claim: every clause must reject on its own."""
    return all(p <= alpha for p in component_p)


# ---------------------------------------------------------------------------
# 6. Adaptive correlation: loading vectors, correlation, residual
# ---------------------------------------------------------------------------

def loadings(rho_s0_cr: float, rho_s0_vd: float, residual: float) -> Dict[str, Tuple[float, float, float]]:
    """Unit loading vectors of (S0, CR, VD) on the factors (Z, W1, W2).

        S0 = Z
        CR = rho_s0_cr * Z + sqrt(1 - rho_s0_cr^2) * W1
        VD = rho_s0_vd * Z + sqrt(1 - rho_s0_vd^2) * (residual * W1
                                                   + sqrt(1 - residual^2) * W2)
    """
    a, b = rho_s0_cr, rho_s0_vd
    return {
        "S0": (1.0, 0.0, 0.0),
        "CR": (a, math.sqrt(max(0.0, 1.0 - a * a)), 0.0),
        "VD": (b,
               math.sqrt(max(0.0, 1.0 - b * b)) * residual,
               math.sqrt(max(0.0, 1.0 - b * b)) * math.sqrt(max(0.0, 1.0 - residual * residual))),
    }


def correlation_from_loadings(u: Sequence[float], v: Sequence[float]) -> float:
    """corr = <u, v> / (|u| |v|): a cosine, not a closed-form total."""
    nu = math.sqrt(sum(x * x for x in u))
    nv = math.sqrt(sum(x * x for x in v))
    return sum(x * y for x, y in zip(u, v)) / (nu * nv)


def generated_correlation(rho_s0_cr: float, rho_s0_vd: float, residual: float) -> float:
    """corr(CR, VD) implied by the loading vectors."""
    L = loadings(rho_s0_cr, rho_s0_vd, residual)
    return correlation_from_loadings(L["CR"], L["VD"])


def residual_by_bisection(rho_s0_cr: float, rho_s0_vd: float,
                          target: float, tol: float = 1e-13) -> float:
    """Residual that reproduces `target`, found by bisection, not algebra.

    `generated_correlation` is continuous and monotonically increasing in the
    residual, so bisection converges; any disagreement with the engine's
    closed-form inversion is therefore a real disagreement, not a rounding
    artefact.
    """
    lo, hi = -1.0, 1.0
    f_lo = generated_correlation(rho_s0_cr, rho_s0_vd, lo) - target
    f_hi = generated_correlation(rho_s0_cr, rho_s0_vd, hi) - target
    if f_lo > 0.0 or f_hi < 0.0:
        raise ValueError(f"target {target} is not attainable for "
                         f"rho_s0_cr={rho_s0_cr}, rho_s0_vd={rho_s0_vd}")
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if generated_correlation(rho_s0_cr, rho_s0_vd, mid) - target < 0.0:
            lo = mid
        else:
            hi = mid
        if hi - lo < tol:
            break
    return 0.5 * (lo + hi)


def residual_closed_form(rho_s0_cr: float, rho_s0_vd: float, target: float) -> float:
    """The inversion r = (target - a b) / (sqrt(1-a^2) sqrt(1-b^2)).

    Kept here only as the *object of the test*: `checks.py` compares this
    algebra with the bisection result, so the algebra is never its own
    evidence.
    """
    a, b = rho_s0_cr, rho_s0_vd
    denom = math.sqrt(max(0.0, 1.0 - a * a)) * math.sqrt(max(0.0, 1.0 - b * b))
    if denom == 0.0:
        return 0.0
    return (target - a * b) / denom


def attainable_range(rho_s0_cr: float, rho_s0_vd: float) -> Tuple[float, float]:
    """Range of corr(CR, VD) reachable with a residual in [-1, 1]."""
    return (generated_correlation(rho_s0_cr, rho_s0_vd, -1.0),
            generated_correlation(rho_s0_cr, rho_s0_vd, 1.0))


# ---------------------------------------------------------------------------
# 7. Positive semidefiniteness of a 3x3 correlation matrix
# ---------------------------------------------------------------------------

def det3_by_cofactor(m: Sequence[Sequence[float]]) -> float:
    """Determinant of a 3x3 matrix by cofactor expansion."""
    (a, b, c), (d, e, f), (g, h, i) = m
    return a * (e * i - f * h) - b * (d * i - f * g) + c * (d * h - e * g)


def eigenvalues_symmetric(m: Sequence[Sequence[float]]) -> List[float]:
    """Eigenvalues of a real symmetric matrix, ascending."""
    return sorted(float(x) for x in np.linalg.eigvalsh(np.asarray(m, dtype=float)))


def correlation_matrix(a: float, b: float, c: float) -> List[List[float]]:
    """[[1, a, b], [a, 1, c], [b, c, 1]]: (S0, CR), (S0, VD), (CR, VD)."""
    return [[1.0, a, b], [a, 1.0, c], [b, c, 1.0]]


def det_correlation_identity(a: float, b: float, c: float) -> float:
    """Closed form 1 + 2abc - a^2 - b^2 - c^2, an independent check on det3."""
    return 1.0 + 2.0 * a * b * c - a * a - b * b - c * c


# ---------------------------------------------------------------------------
# 8. Minimum-size search against an exact binomial criterion
# ---------------------------------------------------------------------------

def binomial_tails(n: int, p: float) -> List[float]:
    """tails[k] = P(X >= k) for X ~ Binomial(n, p), exactly, with `math.comb`."""
    pmf = [math.comb(n, j) * p ** j * (1.0 - p) ** (n - j) for j in range(n + 1)]
    tails = [0.0] * (n + 2)
    for j in range(n, -1, -1):
        tails[j] = tails[j + 1] + pmf[j]
    return tails


def binomial_tail(n: int, p: float, k: int) -> float:
    """P(X >= k) for X ~ Binomial(n, p), exactly, with `math.comb`."""
    if k <= 0:
        return 1.0
    if k > n:
        return 0.0
    return sum(math.comb(n, j) * p ** j * (1.0 - p) ** (n - j) for j in range(k, n + 1))


def critical_value(n: int, p0: float, alpha: float) -> int:
    """Smallest c with P(X >= c | n, p0) <= alpha (one-sided exact test)."""
    tails = binomial_tails(n, p0)
    for c in range(n + 1):
        if tails[c] <= alpha:
            return c
    return n + 1


def joint_power(n: int, p0: float, p1: float, alpha: float, clauses: int = 3) -> float:
    """Power of a conjunction of `clauses` independent one-sided exact tests.

    Each clause rejects when its count reaches `critical_value(n, p0, alpha)`;
    the joint claim requires all of them, so the power is the product.
    """
    c = critical_value(n, p0, alpha)
    one = binomial_tail(n, p1, c)
    return one ** clauses


def smallest_n_by_enumeration(p0: float, p1: float, alpha: float,
                              target: float, clauses: int = 3,
                              limit: int = 4000) -> int:
    """First n, over *every* integer, whose joint power reaches `target`.

    A brute-force walk: no monotonicity is assumed and nothing is skipped.
    """
    for n in range(1, limit + 1):
        if joint_power(n, p0, p1, alpha, clauses) >= target:
            return n
    raise ValueError(f"no n <= {limit} reaches power {target}")


# ---------------------------------------------------------------------------
# 9. Moments of the ratio model
# ---------------------------------------------------------------------------

def normal_abs_moment_by_quad(mu: float, sd: float) -> float:
    """E|X| for X ~ N(mu, sd^2), by quadrature of |x| f(x)."""
    def integrand(x: float) -> float:
        return abs(x) * math.exp(-0.5 * ((x - mu) / sd) ** 2) / (sd * math.sqrt(2 * math.pi))

    value, _error = integrate.quad(integrand, -math.inf, math.inf, limit=400)
    return value


def inverse_moment_truncated(eps: float, delta: float, mu: float, sd: float) -> float:
    """Integral of f_S0(s)/|s| over [delta, eps], with delta < eps.

    For a normal S0 with f(0) > 0 the integrand behaves like f(0)/s near zero,
    so this grows like f(0) * log(eps / delta).  The function is used to show
    that the moment diverges, not to compute a value of it.
    """
    def integrand(s: float) -> float:
        return math.exp(-0.5 * ((s - mu) / sd) ** 2) / (sd * math.sqrt(2 * math.pi)) / s

    value, _error = integrate.quad(integrand, delta, eps, limit=400)
    return value


def normal_pdf(x: float, mu: float, sd: float) -> float:
    return math.exp(-0.5 * ((x - mu) / sd) ** 2) / (sd * math.sqrt(2 * math.pi))
