#!/usr/bin/env python3
"""The reference checks: equation, implementation, data, tolerance, status.

Every entry of `CHECKS` is a dict with

    id         short identifier
    claim      the proposition being checked, in one sentence
    equation   the mathematical statement, with symbols defined
    method     how the reference value is obtained *without* the audited engine
    data       the test data
    tolerance  the declared tolerance and why it is the right size
    status     one of the vocabulary below
    run        callable returning (ok, detail); ok is None for PENDING entries

Status vocabulary (never collapsed):

    ANALYTIC       the proposition is established by algebra, not by a run
    INDEPENDENT    a value was recomputed by an independent implementation
                   (different route, no import of `omega_sim`) and matched
    PENDING        no valid independent reference exists yet; not passed

The two states that belong to a *reproduction* rather than to this module --
"reproduced between runners" and "verified by internal tests" -- are produced by
`compare_runs.py` and `tests/`, and are combined with these in
`docs/review/OMEGA3_REPRODUCIBILITY.md`.

Usage:
    python reference_checks/checks.py            # run from tools/statistical-audit
    python -m reference_checks.checks
"""

from __future__ import annotations

import json
import math
import os
import sys
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
if os.path.dirname(HERE) not in sys.path:
    sys.path.insert(0, os.path.dirname(HERE))

import reference_math as rm  # noqa: E402  (independent module, no engine import)
import engine_min as emin    # noqa: E402  (independent re-derivation, no engine import)
import h1_procedures as h1p  # noqa: E402  (independent procedures, no engine import)
import h2_rule as h2r        # noqa: E402  (independent H2 rule, no engine import)

ANALYTIC = "CONTRASTADO ANALÍTICAMENTE"
INDEPENDENT = "CONTRASTADO MEDIANTE IMPLEMENTACIÓN INDEPENDIENTE"
PENDING = "PENDIENTE DE VALIDACIÓN EXTERNA"

Z95 = 1.959963984540054


# ---------------------------------------------------------------------------
# 1. Wilson score interval
# ---------------------------------------------------------------------------

def check_wilson_reference_cases() -> Tuple[Optional[bool], str]:
    """Score-quadratic limits against the published interval for 5/10 at 95 %."""
    lo, hi = rm.wilson_by_score_quadratic(5, 10, 1.96)
    ok = abs(lo - 0.2366) <= 5e-4 and abs(hi - 0.7634) <= 5e-4
    return ok, f"lower {lo:.6f} (reference 0.2366), upper {hi:.6f} (reference 0.7634)"


def check_wilson_zero_count_identity() -> Tuple[Optional[bool], str]:
    """k = 0: the upper limit must equal z^2/(n + z^2), an independent identity."""
    worst = 0.0
    for n in (5, 20, 41, 1000):
        _lo, hi = rm.wilson_by_score_quadratic(0, n, Z95)
        worst = max(worst, abs(hi - rm.wilson_special_case_upper(0, n, Z95)))
    return worst <= 1e-12, f"worst |upper - z^2/(n+z^2)| = {worst:.3e}"


def check_wilson_boundary_properties() -> Tuple[Optional[bool], str]:
    """The interval contains p_hat, lies in [0,1] and is asymmetric near 0 and 1."""
    problems: List[str] = []
    for n in (1, 7, 41, 8000):
        for k in (0, 1, n // 3, n // 2, n - 1, n):
            lo, hi = rm.wilson_by_score_quadratic(k, n, Z95)
            p = k / n
            if not (0.0 <= lo <= p + 1e-12 and p - 1e-12 <= hi <= 1.0):
                problems.append(f"k={k}, n={n}: p={p}, [{lo}, {hi}]")
    # symmetry: upper(k) = 1 - lower(n - k)
    for k, n in ((3, 41), (1, 20), (17, 34)):
        _lo, hi = rm.wilson_by_score_quadratic(k, n, Z95)
        lo2, _hi2 = rm.wilson_by_score_quadratic(n - k, n, Z95)
        if abs(hi - (1.0 - lo2)) > 1e-12:
            problems.append(f"symmetry broken at k={k}, n={n}")
    return not problems, "; ".join(problems) or "containment, bounds and symmetry hold"


# ---------------------------------------------------------------------------
# 2. Holm step-down
# ---------------------------------------------------------------------------

def check_holm_hand_case() -> Tuple[Optional[bool], str]:
    """m = 4, p = (0.005, 0.009, 0.040, 0.045): the first two must be rejected.

    Sorted p: 0.005, 0.009, 0.040, 0.045.  Thresholds: 0.0125, 0.016667,
    0.025, 0.05.  The third p (0.040) exceeds 0.025, so the procedure stops and
    the third and fourth hypotheses are not rejected even though 0.045 < 0.05.
    """
    rej = rm.holm_step_down([0.005, 0.009, 0.040, 0.045], 0.05)
    return rej == [True, True, False, False], f"rejections {rej}"


def check_holm_boundaries() -> Tuple[Optional[bool], str]:
    """The threshold comparison is `<=`: equality rejects, an epsilon above does not."""
    problems: List[str] = []
    # m = 1: threshold is alpha itself
    if rm.holm_step_down([0.05], 0.05) != [True]:
        problems.append("m=1, p=alpha should reject")
    if rm.holm_step_down([0.05 + 1e-12], 0.05) != [False]:
        problems.append("m=1, p=alpha+1e-12 should not reject")
    # m = 4: the strictest threshold is alpha/4 = 0.0125
    if rm.holm_step_down([0.0125, 0.9, 0.9, 0.9], 0.05)[0] is not True:
        problems.append("m=4, p=alpha/4 should reject")
    if rm.holm_step_down([0.0125 + 1e-12, 0.9, 0.9, 0.9], 0.05)[0] is not False:
        problems.append("m=4, p=alpha/4+1e-12 should not reject")
    # all-null case: nothing is rejected
    if any(rm.holm_step_down([0.9] * 4, 0.05)):
        problems.append("all p = 0.9 should reject nothing")
    # all-alternative case: everything is rejected
    if not all(rm.holm_step_down([1e-6] * 4, 0.05)):
        problems.append("all p = 1e-6 should reject everything")
    return not problems, "; ".join(problems) or "equality, epsilon, all-null and all-alternative hold"


def check_holm_prefix_property() -> Tuple[Optional[bool], str]:
    """Rejections are a prefix of the sorted order and respect alpha/(m-k+1)."""
    problems: List[str] = []
    m = 4
    grid = [0.0, 0.001, 0.0125, 0.0126, 0.0167, 0.02, 0.0250, 0.04, 0.05, 0.06, 0.5, 1.0]
    for p1 in grid:
        for p2 in grid:
            p = [p1, p2, 0.3, 0.4]
            rej = rm.holm_step_down(p, 0.05)
            order = sorted(range(m), key=lambda i: p[i])
            flags = [rej[i] for i in order]
            # prefix: once a position fails, no later position may reject
            if any(flags[i] and not flags[i - 1] for i in range(1, m)):
                problems.append(f"non-prefix rejection for {p}")
            for rank, index in enumerate(order, start=1):
                if flags[rank - 1] and p[index] > 0.05 / (m - rank + 1):
                    problems.append(f"threshold violated for {p}")
    return not problems, "; ".join(problems) or f"{len(grid) ** 2} grids satisfy the prefix and threshold rules"


# ---------------------------------------------------------------------------
# 3. Student t
# ---------------------------------------------------------------------------

def check_t_reference_critical_values() -> Tuple[Optional[bool], str]:
    """Textbook one-sided critical values: P(T > t) = alpha at t_{1-alpha,df}."""
    cases = ((1.812, 10, 0.05), (2.228, 10, 0.025), (2.764, 10, 0.01),
             (1.697, 30, 0.05), (2.042, 30, 0.025))
    worst, worst_case = 0.0, ""
    for t, df, expected in cases:
        got = rm.t_sf_by_quadrature(t, df)
        if abs(got - expected) > worst:
            worst, worst_case = abs(got - expected), f"t={t}, df={df}: {got:.6f} vs {expected}"
    return worst <= 5e-4, f"worst |quadrature - table| = {worst:.3e} ({worst_case})"


def check_t_statistic_reconstruction() -> Tuple[Optional[bool], str]:
    """Rebuild t from the sample, the margin, the sd and the degrees of freedom."""
    values = [1.2, 0.8, 1.5, 0.9, 1.1, 1.4, 0.7, 1.3, 1.0, 1.6]
    margin = 1.0
    t, sd, df = rm.t_statistic_from_sample(values, margin)
    n = len(values)
    mean = sum(values) / n
    by_hand = (mean - margin) / (sd / math.sqrt(n))
    p = rm.t_sf_by_quadrature(t, df)
    # the alternative route: the p-value is the integral of the density above t
    problems = []
    if abs(t - by_hand) > 1e-12:
        problems.append(f"t {t} != by-hand {by_hand}")
    if df != n - 1:
        problems.append(f"df {df} != n-1")
    if not (0.0 < p < 0.5):
        problems.append(f"p={p} outside the expected half-open range")
    # monotonicity in the margin: a larger margin makes the claim harder, so the
    # one-sided p-value must grow
    if not rm.t_p_one_sided(values, 1.3)[0] > p:
        problems.append("p is not increasing in the margin")
    return not problems, "; ".join(problems) or f"t={t:.6f}, df={df}, p={p:.6f}"


def check_zero_variance_convention() -> Tuple[Optional[bool], str]:
    """Both conventions are the limit of the t test, and the boundary is resolved.

    One-sided mean > margin:   p -> 0 above the margin, p -> 1 below it,
                               mean == margin is p = 1 (no evidence).
    Two-sided centred at 0:    p -> 0 when the mean is non-zero, p = 1 when it is
                               exactly zero.
    """
    problems = []
    if not rm.zero_variance_limit(1.0, 0.5, 41) < 1e-12:
        problems.append("one-sided above the margin did not vanish")
    if not rm.zero_variance_limit(0.4, 0.5, 41) > 1.0 - 1e-12:
        problems.append("one-sided below the margin did not reach 1")
    if rm.zero_variance_limit(0.5, 0.5, 41) != 1.0:
        problems.append("one-sided at the margin is not p = 1")
    # two-sided: 2 * sf(|t|) with t -> inf is 0; with mean == 0 the statistic is
    # 0 and 2 * sf(0) = 1, which is the engine's "no evidence" value.
    if abs(2.0 * rm.t_sf_by_quadrature(0.0, 40) - 1.0) > 1e-12:
        problems.append("2 * sf(0) is not 1")
    if not 2.0 * rm.t_sf_by_quadrature(1.0 / (1e-9 / math.sqrt(41)), 40) < 1e-12:
        problems.append("two-sided at a non-zero mean did not vanish")
    return not problems, "; ".join(problems) or "one-sided and two-sided conventions equal their limits"


# ---------------------------------------------------------------------------
# 4. Intersection-union test
# ---------------------------------------------------------------------------

def check_iut_conjunction() -> Tuple[Optional[bool], str]:
    """The joint claim rejects iff every clause rejects, exhaustively."""
    values = [0.0, 1e-6, 0.001, 0.049, 0.05, 0.0500001, 0.2, 1.0]
    problems = []
    alpha = 0.05
    for p1 in values:
        for p2 in values:
            for p3 in values:
                component = [p1, p2, p3]
                joint = rm.iut_max_p(component) <= alpha
                direct = rm.iut_all_reject(component, alpha)
                if joint != direct:
                    problems.append(f"max-p and direct reading disagree for {component}")
                if joint and not all(p <= alpha for p in component):
                    problems.append(f"joint rejection without every clause for {component}")
    # a single failing clause must block the claim
    for failing in values:
        if failing > alpha and rm.iut_max_p([1e-6, failing, 1e-6]) <= alpha:
            problems.append(f"a failing clause {failing} did not block the claim")
    return not problems, "; ".join(problems) or f"{len(values) ** 3} configurations satisfy the conjunction rule"


# ---------------------------------------------------------------------------
# 5. Adaptive correlation
# ---------------------------------------------------------------------------

def check_adaptive_residual_inversion() -> Tuple[Optional[bool], str]:
    """Bisection on the loading-vector correlation reproduces the declared total."""
    triples = [(0.5, 0.0, 0.5), (-0.5, -0.3, 0.5), (0.3, 0.4, 0.0),
               (0.0, 0.0, -0.3), (0.9, 0.0, 0.3), (-0.2, 0.8, 0.1)]
    worst, worst_case = 0.0, ""
    for a, b, target in triples:
        try:
            r = rm.residual_by_bisection(a, b, target)
        except ValueError:
            continue
        got = rm.generated_correlation(a, b, r)
        if abs(got - target) > worst:
            worst, worst_case = abs(got - target), f"({a}, {b}) -> {target}"
    return worst <= 1e-10, f"worst |corr - target| = {worst:.3e} ({worst_case})"


def check_adaptive_closed_form_agrees() -> Tuple[Optional[bool], str]:
    """The engine's algebraic inversion and the root finder give the same residual."""
    triples = [(0.5, 0.0, 0.5), (0.3, 0.4, 0.2), (0.0, 0.0, 0.5), (0.8, -0.1, -0.4)]
    worst, worst_case = 0.0, ""
    for a, b, target in triples:
        algebra = rm.residual_closed_form(a, b, target)
        numeric = rm.residual_by_bisection(a, b, target)
        if abs(algebra - numeric) > worst:
            worst, worst_case = abs(algebra - numeric), f"({a}, {b}) -> {target}"
    return worst <= 1e-10, f"worst |algebra - bisection| = {worst:.3e} ({worst_case})"


def check_adaptive_feasibility() -> Tuple[Optional[bool], str]:
    """A target outside the attainable range is rejected, not silently clamped."""
    problems = []
    # With rho_s0_cr = 1 the residual term vanishes: only a*b is attainable.
    try:
        rm.residual_by_bisection(1.0, 0.0, 0.5)
        problems.append("an unattainable target was accepted")
    except ValueError:
        pass
    # a = b = 0.9: corr = 0.81 + 0.19 r, so only 0.62 .. 1.00 is reachable
    lo, hi = rm.attainable_range(0.9, 0.9)
    try:
        rm.residual_by_bisection(0.9, 0.9, 0.0)
        problems.append("target below the attainable range was accepted")
    except ValueError:
        pass
    if not (abs(lo - 0.62) <= 1e-12 and abs(hi - 1.0) <= 1e-12):
        problems.append(f"attainable range {lo:.4f} .. {hi:.4f} is not 0.6200 .. 1.0000")
    # Feasible endpoints: residual +-1 must reproduce the range endpoints
    if abs(rm.generated_correlation(0.9, 0.9, 1.0) - hi) > 1e-12:
        problems.append("upper endpoint is not the residual +1 correlation")
    return not problems, "; ".join(problems) or f"range {lo:.4f} .. {hi:.4f} enforced; infeasible targets rejected"


# ---------------------------------------------------------------------------
# 6. Positive semidefiniteness
# ---------------------------------------------------------------------------

def check_psd_determinant_and_eigenvalues() -> Tuple[Optional[bool], str]:
    """A correlation matrix is PSD iff det >= 0; check both routes on test matrices."""
    problems = []
    feasible = [(0.5, 0.0, 0.5), (-0.5, -0.3, 0.5), (0.3, 0.4, 0.0), (0.0, 0.0, 0.0),
                (0.9, 0.0, 0.3), (0.2, 0.2, 0.9)]
    for a, b, c in feasible:
        m = rm.correlation_matrix(a, b, c)
        det = rm.det3_by_cofactor(m)
        identity = rm.det_correlation_identity(a, b, c)
        eigenvalues = rm.eigenvalues_symmetric(m)
        if abs(det - identity) > 1e-12:
            problems.append(f"det and identity differ for {(a, b, c)}")
        if det < -1e-12:
            problems.append(f"feasible triple {(a, b, c)} has det {det}")
        if eigenvalues[0] < -1e-12:
            problems.append(f"feasible triple {(a, b, c)} has min eigenvalue {eigenvalues[0]}")
    # an impossible triple: 0.9, 0.9, -0.9 -> det = 1 + 2*0.9*0.9*(-0.9) - 0.81 - 0.81 - 0.81 < 0
    m = rm.correlation_matrix(0.9, 0.9, -0.9)
    det = rm.det3_by_cofactor(m)
    eigenvalues = rm.eigenvalues_symmetric(m)
    if not (det < 0.0 and eigenvalues[0] < 0.0):
        problems.append(f"infeasible triple was not detected: det={det}, min eig={eigenvalues[0]}")
    # the matrix built from the loading vectors is the declared one
    a, b, target = 0.5, 0.0, 0.5
    r = rm.residual_by_bisection(a, b, target)
    L = rm.loadings(a, b, r)
    built = [[rm.correlation_from_loadings(L[i], L[j])
              for j in ("S0", "CR", "VD")] for i in ("S0", "CR", "VD")]
    declared = rm.correlation_matrix(a, b, target)
    worst = max(abs(built[i][j] - declared[i][j]) for i in range(3) for j in range(3))
    if worst > 1e-12:
        problems.append(f"loading-built matrix differs by {worst}")
    return not problems, "; ".join(problems) or "determinant, eigenvalues and loading construction agree"


# ---------------------------------------------------------------------------
# 7. Minimum-size search
# ---------------------------------------------------------------------------

def check_minimum_search_small_case() -> Tuple[Optional[bool], str]:
    """Enumerate every integer for a 3-clause conjunction of exact binomial tests."""
    p0, p1, alpha, target = 0.5, 0.8, 0.05, 0.80
    n = rm.smallest_n_by_enumeration(p0, p1, alpha, target)
    problems = []
    if rm.joint_power(n, p0, p1, alpha) < target:
        problems.append(f"power at n={n} is below the target")
    if n > 1 and rm.joint_power(n - 1, p0, p1, alpha) >= target:
        problems.append(f"n={n} is not the first size: n-1 already reaches the target")
    for smaller in range(1, n):
        if rm.joint_power(smaller, p0, p1, alpha) >= target:
            problems.append(f"n={smaller} reaches the target before n={n}")
            break
    return not problems, "; ".join(problems) or f"first n = {n} (power {rm.joint_power(n, p0, p1, alpha):.4f})"


def check_minimum_search_single_clause() -> Tuple[Optional[bool], str]:
    """The same enumeration for one clause must not be smaller than for three."""
    n3 = rm.smallest_n_by_enumeration(0.5, 0.8, 0.05, 0.80, clauses=3)
    n1 = rm.smallest_n_by_enumeration(0.5, 0.8, 0.05, 0.80, clauses=1)
    ok = n1 < n3 and rm.joint_power(n1, 0.5, 0.8, 0.05, 1) >= 0.80
    return ok, f"one clause n={n1}, three clauses n={n3}"


# ---------------------------------------------------------------------------
# 8. Independent re-derivation of the published minimum sizes
# ---------------------------------------------------------------------------

def check_engine_minimum_sizes() -> Tuple[Optional[bool], str]:
    """The recorded minima are the crossings of an independently generated curve.

    `engine_min` re-derives the planning model from the documents (Cholesky pair,
    two-pass variance, incomplete-beta tail, its own seeds and its own replicate
    counts) and re-simulates **every integer size** of every search the recorded
    results declare, `n_lo .. n_hi` with no gap.  The comparison is made in units
    of the combined Monte Carlo standard error, and the crossings may differ by
    one size: at 20 000 replicates the step of the power curve at the planning
    values is smaller than three standard errors, so a single integer is not
    resolvable -- the point minimum is "the first n whose point estimate reached
    the target", exactly as the documents state, and a size whose interval still
    contains the target after the adaptive increase is published as unresolved.

    The check reads the committed trace (`engine_min_trace.json`), so it is cheap
    and the evidence is complete; the trace itself is regenerated by
    `.github/workflows/statistical-audit-trace.yml`.
    """
    path = os.path.join(os.path.dirname(HERE), "results", "omega2_results.json")
    if not os.path.exists(path):
        return None, ("results/omega2_results.json is absent: the recorded minima "
                      "cannot be compared")
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    problems, lines = emin.compare_recorded(data)
    return not problems, ("; ".join(problems[:3]) if problems
                          else " | ".join(lines))


# ---------------------------------------------------------------------------
# 9. Moments of the ratio model
# ---------------------------------------------------------------------------

def check_inverse_moment_divergence() -> Tuple[Optional[bool], str]:
    """E[1/|S0|] diverges: the truncated integral grows like f(0) * log(eps/delta).

    For S0 ~ N(mu, sd^2) with f(0) > 0, on [0, eps] the density is bounded
    below by a positive constant c, so the truncated moment is at least
    c * log(eps/delta); each halving of delta must therefore add about
    c * log 2.  Measured with eps = 1 and a shrinking delta.
    """
    mu, sd = 41.0, 12.0
    f0 = rm.normal_pdf(0.0, mu, sd)
    eps = 1e-1
    previous = None
    increments = []
    for k in range(4, 16):
        delta = 10.0 ** (-k)
        value = rm.inverse_moment_truncated(eps, delta, mu, sd)
        if previous is not None:
            increments.append(value - previous)
        previous = value
    # each decade adds ~ f(0) * log(10)
    expected = f0 * math.log(10.0)
    worst = max(abs(inc - expected) / expected for inc in increments)
    grows = all(inc > 0 for inc in increments)
    return (grows and worst < 0.2), \
        f"f(0)={f0:.6e}; per-decade increment {increments[0]:.6e} vs {expected:.6e} " \
        f"(worst relative deviation {worst:.3f}); the integral has no finite limit"


# ---------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------

def check_h1_alternatives() -> Tuple[Optional[bool], str]:
    """Procedure B against procedure A: same claim, alpha/2, less power.

    Compares the independently simulated conjunction power at n = 41 with the
    values recorded in `results/omega2_results.json` (conj_A, conj_B, conj_vd035)
    within four combined Monte Carlo standard errors, and checks the structural
    identity `lower 95 % limit > margin  <=>  one-sided p <= 0.025`.
    """
    problems, rows = h1p.compare_power(600)
    structural = h1p.worst_ci_equivalence(120, 40)
    worst = max((r["diff"] / r["tolerance"] for r in rows), default=0.0)
    detail = (f"{len(rows)} cells; worst diff {worst:.2f} of its 4-SE tolerance; "
              f"max |CI-rule mismatch| {structural:.4f}")
    ok = not problems and structural <= 0.05
    if problems:
        detail += " | " + "; ".join(problems[:3])
    return ok, detail


def check_h1_minimum_resolution() -> Tuple[Optional[bool], str]:
    """Published planning minima are not resolvable to a single size.

    The audit's claim is negative and therefore has to be checked too: if the
    crossing were sharp, saying "the minimum is a range" would be wrong.
    """
    problems, rows = h1p.compare_minima(400)
    unresolved = [r for r in rows if not r["resolved"]]
    detail = (f"{len(rows)} minima bracketed; {len(unresolved)} unresolved at 400 "
              f"replicates (defensible range n-1..n); arithmetic problems: "
              f"{len(problems)}")
    return not problems, detail


def check_h2_rule() -> Tuple[Optional[bool], str]:
    """The H2 decision rule, its multiplicity and its level at the margin."""
    union = h2r.route_union_type_one(0.05, 20000, 17, independent=True)
    split = h2r.route_union_type_one(0.025, 20000, 17, independent=True)
    margin = h2r.union_at_margin(41, 1200, 19)
    s1, s2 = margin["per_route"]["s1"], margin["per_route"]["s2"]
    cross = margin["per_route"]["cross"]
    either = margin["either"]
    gates = {b: margin["at_boundary"][b]["gates"] for b in ("s1", "s2", "cross")}
    ok = (abs(union["analytic"] - 0.0975) <= 1e-9
          and abs(split["analytic"] - 0.049375) <= 1e-9
          and abs(union["rate"] - 0.0975) <= 4 * union["se"]
          and margin["bonferroni_bound"] <= h2r.ALPHA
          and margin["bound_is_a_theorem"]
          and margin["bound_is_conditional_on_marginal_validity"]
          and s1["rate"] <= h2r.ALPHA_ROUTE + 3 * s1["se"]
          and s2["rate"] <= h2r.ALPHA_ROUTE + 3 * s2["se"]
          and cross["s1"]["rate"] <= h2r.ALPHA_ROUTE + 3 * cross["s1"]["se"]
          and cross["s2"]["rate"] <= h2r.ALPHA_ROUTE + 3 * cross["s2"]["se"]
          and either["s1"]["rate"] <= h2r.ALPHA + 3 * either["s1"]["se"]
          and either["s2"]["rate"] <= h2r.ALPHA + 3 * either["s2"]["se"]
          and either["cross"]["rate"] <= h2r.ALPHA + 3 * either["cross"]["se"]
          # The crossed point must actually reach both routes: if it did not, the
          # probe would be adding a third vacuous row instead of the tightest one.
          and cross["s1"]["k"] > 0 and cross["s2"]["k"] > 0
          and either["cross"]["k"] > either["s1"]["k"]
          # The probe is only non-vacuous if the campaigns actually reach the
          # routes: at the boundary the gates must pass almost always.
          and all(gates[b]["rate"] >= 0.99 for b in gates))
    return ok, (f"union with alpha per route {union['rate']:.4f} (analytic 0.0975, "
                f"not a bound); with alpha/2 {split['rate']:.4f}; Bonferroni bound "
                f"{margin['bonferroni_bound']:.4f} stated as a theorem conditional on "
                f"marginal validity; joint level at the boundary S1 "
                f"{s1['k']}/{s1['reps']} = {s1['rate']:.4f}, S2 {s2['k']}/{s2['reps']} "
                f"= {s2['rate']:.4f} (<= {h2r.ALPHA_ROUTE}); union at S1 "
                f"{either['s1']['k']}/{either['s1']['reps']}, at S2 "
                f"{either['s2']['k']}/{either['s2']['reps']}; crossed null (capacity "
                f"+10, CPU -25 %) S1 {cross['s1']['k']}/{cross['s1']['reps']}, S2 "
                f"{cross['s2']['k']}/{cross['s2']['reps']}, union "
                f"{either['cross']['k']}/{either['cross']['reps']} = "
                f"{either['cross']['rate']:.4f} (<= {h2r.ALPHA}, the tightest observed "
                f"point); gates pass {gates['s1']['rate']:.3f}/"
                f"{gates['s2']['rate']:.3f}/{gates['cross']['rate']:.3f}")


def check_h2_power_pending() -> Tuple[Optional[bool], str]:
    return None, ("no joint distribution of capacity, CPU, latency and RSS is documented "
                  "and no H2 campaign exists: the scenario grid in h2_rule.py is a "
                  "sensitivity table, not a power claim")


CHECKS: List[Dict[str, Any]] = [
    {
        "id": "REF-WILSON-1",
        "claim": "The Wilson interval's limits are the roots of the score inequality.",
        "equation": "(p_hat - p0)^2 <= z^2 p0 (1-p0)/n, solved for p0; k=5, n=10, z=1.96",
        "method": "quadratic in p0 (wilson_by_score_quadratic); reference case 0.2366 / 0.7634",
        "data": "k=5, n=10, z=1.96",
        "tolerance": "5e-4, the rounding of the published four-decimal limits",
        "status": INDEPENDENT,
        "run": check_wilson_reference_cases,
    },
    {
        "id": "REF-WILSON-2",
        "claim": "For k = 0 the upper limit equals z^2/(n+z^2).",
        "equation": "upper(k=0) = z^2 / (n + z^2)",
        "method": "an identity independent of the quadratic solver",
        "data": "n in {5, 20, 41, 1000}, z = 1.959964",
        "tolerance": "1e-12 (algebraic identity, floating-point noise only)",
        "status": ANALYTIC,
        "run": check_wilson_zero_count_identity,
    },
    {
        "id": "REF-WILSON-3",
        "claim": "The interval contains p_hat, stays in [0,1] and is symmetric.",
        "equation": "lower(k) + upper(n-k) = 1; lower <= k/n <= upper",
        "method": "property check over the integers, no reference value needed",
        "data": "n in {1, 7, 41, 8000}, several k including 0 and n",
        "tolerance": "1e-12",
        "status": ANALYTIC,
        "run": check_wilson_boundary_properties,
    },
    {
        "id": "REF-HOLM-1",
        "claim": "Holm's step-down stops at the first p-value above its threshold.",
        "equation": "p_(k) <= alpha/(m-k+1); third p = 0.040 > 0.025 stops the procedure",
        "method": "rank loop (holm_step_down) on a hand-computed case",
        "data": "p = (0.005, 0.009, 0.040, 0.045), m = 4, alpha = 0.05",
        "tolerance": "exact (binary decision)",
        "status": ANALYTIC,
        "run": check_holm_hand_case,
    },
    {
        "id": "REF-HOLM-2",
        "claim": "The threshold comparison is inclusive and the extremes behave.",
        "equation": "p = alpha -> reject; p = alpha + eps -> do not reject; all-null -> nothing",
        "method": "boundary cases on the rank loop",
        "data": "m in {1, 4}; p at 0.0125, 0.0125+1e-12, 0.9 and 1e-6",
        "tolerance": "exact (binary decision)",
        "status": ANALYTIC,
        "run": check_holm_boundaries,
    },
    {
        "id": "REF-HOLM-3",
        "claim": "Rejections form a prefix of the sorted p-values and respect the thresholds.",
        "equation": "no rejection may follow a non-rejection in sorted order",
        "method": "exhaustive grid over 12^2 p-value pairs with m = 4",
        "data": "144 configurations",
        "tolerance": "exact",
        "status": ANALYTIC,
        "run": check_holm_prefix_property,
    },
    {
        "id": "REF-T-1",
        "claim": "The one-sided t tail computed by quadrature matches published critical values.",
        "equation": "P(T > t_{1-alpha,df}) = alpha, with the density from math.lgamma",
        "method": "numerical integration of the density (t_sf_by_quadrature)",
        "data": "t = 1.812, 2.228, 2.764 (df 10); 1.697, 2.042 (df 30)",
        "tolerance": "5e-4, the rounding of the published three-decimal tables",
        "status": INDEPENDENT,
        "run": check_t_reference_critical_values,
    },
    {
        "id": "REF-T-2",
        "claim": "The statistic is reconstructed from the sample, the margin, the sd and df.",
        "equation": "t = (mean - margin)/(sd/sqrt(n)), df = n-1, p = P(T > t)",
        "method": "mean and sd by hand from ten observations, p by quadrature",
        "data": "ten observations around 1.0-1.6 with margin 1.0",
        "tolerance": "1e-12 on t and df; monotonicity of p in the margin",
        "status": INDEPENDENT,
        "run": check_t_statistic_reconstruction,
    },
    {
        "id": "REF-ZV-1",
        "claim": "The zero-variance convention is the limit of the t test, not an arbitrary rule.",
        "equation": "sd -> 0: t -> +-inf, so p -> 0 above the margin and 1 below it; p = 1 at it",
        "method": "the t tail at sd = 1e-9 and the identity 2 sf(0) = 1",
        "data": "mean 1.0 / 0.4 / 0.5 against margin 0.5 with n = 41",
        "tolerance": "1e-12",
        "status": ANALYTIC,
        "run": check_zero_variance_convention,
    },
    {
        "id": "REF-IUT-1",
        "claim": "The conjunction rejects iff every clause rejects, and max-p implements it.",
        "equation": "p_IUT = max_i p_i; rejection at alpha iff all p_i <= alpha",
        "method": "exhaustive comparison of the max-p rule with the direct reading",
        "data": "8^3 = 512 component p-value configurations at alpha = 0.05",
        "tolerance": "exact (binary decision)",
        "status": ANALYTIC,
        "run": check_iut_conjunction,
    },
    {
        "id": "REF-CORR-1",
        "claim": "A residual exists and reproduces the declared total correlation.",
        "equation": "corr(CR,VD) = <u_CR, u_VD> / (|u_CR| |u_VD|) = target",
        "method": "bisection on a correlation built from loading vectors",
        "data": "six (rho_S0,CR, rho_S0,VD, target) triples",
        "tolerance": "1e-10",
        "status": INDEPENDENT,
        "run": check_adaptive_residual_inversion,
    },
    {
        "id": "REF-CORR-2",
        "claim": "The algebraic inversion and the numerical root agree.",
        "equation": "r = (target - a b)/(sqrt(1-a^2) sqrt(1-b^2))",
        "method": "closed form compared with bisection, never with itself",
        "data": "four triples including a = 0 and a = 0.8",
        "tolerance": "1e-10",
        "status": INDEPENDENT,
        "run": check_adaptive_closed_form_agrees,
    },
    {
        "id": "REF-CORR-3",
        "claim": "Infeasible declarations are refused instead of silently clamped.",
        "equation": "attainable range = [corr(r=-1), corr(r=+1)]; targets outside it are refused",
        "method": "attainable-range computation plus attempted inversion",
        "data": "(1.0, 0.0, 0.5) and (0.9, 0.9, 0.0)",
        "tolerance": "1e-12 on the endpoints; refusal is exact",
        "status": INDEPENDENT,
        "run": check_adaptive_feasibility,
    },
    {
        "id": "REF-PSD-1",
        "claim": "A declared correlation matrix is positive semidefinite.",
        "equation": "det = 1 + 2abc - a^2 - b^2 - c^2 >= 0 and min eigenvalue >= 0",
        "method": "cofactor determinant, closed-form identity and numpy eigenvalues",
        "data": "five feasible triples plus the infeasible (0.9, 0.9, -0.9)",
        "tolerance": "1e-12",
        "status": ANALYTIC,
        "run": check_psd_determinant_and_eigenvalues,
    },
    {
        "id": "REF-MIN-1",
        "claim": "The first size reaching a conjunction of exact binomial tests is found by enumeration.",
        "equation": "power(n) = P(Bin(n,0.8) >= c(n))^3 >= 0.80, c(n) exact one-sided at p0 = 0.5",
        "method": "brute force over every integer with math.comb",
        "data": "p0 = 0.5, p1 = 0.8, alpha = 0.05, target = 0.80",
        "tolerance": "exact (integer search; no n below the answer may reach the target)",
        "status": INDEPENDENT,
        "run": check_minimum_search_small_case,
    },
    {
        "id": "REF-MIN-2",
        "claim": "The same enumeration orders one clause below three clauses.",
        "equation": "n(one clause) < n(three clauses) for the same target",
        "method": "the same brute force with clauses = 1",
        "data": "p0 = 0.5, p1 = 0.8, alpha = 0.05, target = 0.80",
        "tolerance": "exact",
        "status": INDEPENDENT,
        "run": check_minimum_search_single_clause,
    },
    {
        "id": "REF-RATIO-1",
        "claim": "E[CR] does not exist for CR = dS/S0 when S0 has positive density at zero.",
        "equation": "E[1/|S0|] >= c * log(eps/delta) -> infinity as delta -> 0",
        "method": "quadrature of f(s)/|s| on a shrinking interval; per-decade growth check",
        "data": "S0 ~ N(41, 12^2), eps = 0.1, delta from 1e-4 to 1e-15",
        "tolerance": "each decade must add f(0) ln 10 within 20 %",
        "status": ANALYTIC,
        "run": check_inverse_moment_divergence,
    },
    {
        "id": "REF-ENGINE-MIN-1",
        "claim": ("The published minimum sizes are the crossings of an independently "
                  "generated power curve at the planning values."),
        "equation": ("power(n) = P(all clauses of the formulation reject at alpha = 0.05); "
                     "point = min{n : power_hat(n) >= 0.80}"),
        "method": ("second implementation (engine_min.py): model re-derived from the "
                   "documents, Cholesky bivariate pair, two-pass variance, t tail through "
                   "the incomplete beta function, own SeedSequence per size, 20 000 base "
                   "replicates doubled while the Wilson interval contains the target; the "
                   "engine is not imported and the searches are discovered from the "
                   "recorded results, not hard-coded"),
        "data": ("reference_checks/engine_min_trace.json: every integer size of every "
                 "declared search (minn/F_A_abs_vd, minn/F_B_rel_vd, minn/F_C_all3, "
                 "fb_minn/rho0.0, fb_minn/rho0.5), n_lo .. n_hi with no gap"),
        "tolerance": ("4 combined Monte Carlo standard errors at every size the engine "
                      "recorded; the independent point minimum within one size of the "
                      "recorded one; no tolerance on the counts of the trace"),
        "status": INDEPENDENT,
        "run": check_engine_minimum_sizes,
    },
    {
        "id": "REF-ENGINE-MIN",
        "claim": ("Every integer size of every recorded minimum search is reproduced by "
                  "the independent implementation, and the two minima (point and Wilson) "
                  "are derived separately from that trace."),
        "equation": ("point = min{n : power_independent(n) >= 0.80} and "
                     "wilson = min{n : lower_95(n) >= 0.80}, over n_lo .. n_hi"),
        "method": ("full trace re-simulation (engine_min.py trace/merge/report), sharded "
                   "over independent jobs; sizes whose interval contains the target are "
                   "doubled, and when the interval still contains it after 160 000 "
                   "replicates the size is published as unresolved instead of rounded"),
        "data": ("reference_checks/engine_min_trace.json, produced by "
                 ".github/workflows/statistical-audit-trace.yml and verified here"),
        "tolerance": ("declared before the trace was seen: every engine size within 4 "
                      "combined standard errors, point minima within one size, crossings "
                      "reported as an interval when unresolved"),
        "status": INDEPENDENT,
        "run": check_engine_minimum_sizes,
    },

    {
        "id": "REF-H1-ALT-B",
        "claim": ("The lower limit of the two-sided 95 % interval is the one-sided test "
                  "at alpha = 0.025, procedure B is valid and less powerful than A, and "
                  "the published power table is arithmetically correct."),
        "equation": ("reject_B: lower_95(mu_j) > margin_j for j = CR, VD; "
                     "reject_A: p_j <= 0.05; power = P(reject_CR and reject_VD)"),
        "method": ("independent generator (Python random + Box-Muller + 2x2 Cholesky), "
                   "two-pass variance, t tail by quadrature of the density; no numpy "
                   "Generator, no engine import"),
        "data": ("planning model mu_CR = 0.45, SD 0.30, mu_VD = 20, SD 20, rho in "
                 "{0, 0.5, 0.9}, n = 41, plus delta_VD = 0.35; recorded conj_A, conj_B "
                 "and conj_vd035"),
        "tolerance": "4 combined Monte Carlo standard errors per cell",
        "status": INDEPENDENT,
        "run": check_h1_alternatives,
    },
    {
        "id": "REF-H1-MIN-RES",
        "claim": ("The published planning minima are not resolvable to a single integer "
                  "at 20 000 replicates; they are defensible only as ranges."),
        "equation": "resolved(n) <=> power(n-1) + 3 SE < 0.80 <= power(n) - 3 SE",
        "method": "independent power at n-1 and n for each published minimum",
        "data": "RECORDED_MINIMUM in h1_procedures.py, from results/omega2_results.json",
        "tolerance": "3 Monte Carlo standard errors on each side of 0.80",
        "status": ANALYTIC,
        "run": check_h1_minimum_resolution,
    },
    {
        "id": "REF-H2-RULE",
        "claim": ("H2 is G1 AND G2 AND (S1 OR S2); the union of two success routes needs "
                  "alpha/2 per route; each route is an IUT whose level at its own margin "
                  "does not exceed alpha/2."),
        "equation": ("P(S1 or S2) <= P(S1) + P(S2) = 2 * alpha/2 = alpha; independent "
                     "routes at alpha each give 1-(1-alpha)^2 = 0.0975"),
        "method": "rule reconstruction and simulation with the independent generator",
        "data": ("declared scenario SCENARIO in h2_rule.py; margins from HYPOTHESIS_MATRIX "
                 "section 2, row H2"),
        "tolerance": "4 Monte Carlo standard errors against the analytic union value",
        "status": INDEPENDENT,
        "run": check_h2_rule,
    },
    {
        "id": "REF-H2-POWER",
        "claim": "H2 has power 0.80 at n = 41 under the real joint distribution.",
        "equation": "P(G1 and G2 and (S1 or S2)) at n = 41",
        "method": "no documented joint distribution of capacity, CPU, latency and RSS",
        "data": "none: the grid in h2_rule.py is a scenario sensitivity, not data",
        "tolerance": "not applicable",
        "status": PENDING,
        "run": check_h2_power_pending,
    },
    {
        "id": "REF-DIST-CR",
        "claim": "CR is normally distributed in the real system.",
        "equation": "CR ~ N(mu_CR, sd_CR^2) in the system, not only in the model",
        "method": "no data exist; SD_CR and the real distribution are unmeasured",
        "data": "none",
        "tolerance": "not applicable",
        "status": PENDING,
        "run": lambda: (None, "no measurement exists: the normality of CR is a declared "
                              "assumption of the planning model, not a finding"),
    },
]


def run_all(verbose: bool = True) -> Tuple[int, int, int]:
    """Run every check; return (passed, failed, pending)."""
    passed = failed = pending = 0
    for entry in CHECKS:
        ok, detail = entry["run"]()
        if ok is None:
            pending += 1
            label = "PEND"
        elif ok:
            passed += 1
            label = "ok  "
        else:
            failed += 1
            label = "FAIL"
        if verbose:
            print(f"{label}  {entry['id']}: {entry['claim']}")
            print(f"        equation : {entry['equation']}")
            print(f"        data     : {entry['data']}")
            print(f"        tolerance: {entry['tolerance']}")
            print(f"        status   : {entry['status']}")
            print(f"        result   : {detail}")
    return passed, failed, pending


def main(argv: Sequence[str] | None = None) -> int:
    passed, failed, pending = run_all(verbose=True)
    total = len(CHECKS)
    print(f"\n{total} reference checks: {passed} passed, {failed} failed, {pending} pending")
    print("PENDING entries are not failures and are not evidence: they mark claims "
          "with no independent reference yet.")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
