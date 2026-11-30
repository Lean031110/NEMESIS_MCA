#!/usr/bin/env python3
"""Statistical-audit engine for the NEMESIS MCA experimental design.

Scope: planning calculations for the hypothesis matrix.  There is no agent, no
world and no product code here.  Every routine documents the formula it
implements so the number can be re-derived without reading the implementation.

Reproduction: see README.md.  Master seed, generator and per-cell stream are
fixed; outputs are written to JSON with counts, denominators and Wilson
intervals for every cell.
"""

from __future__ import annotations

import argparse
import json
import math
import numbers
import platform
import sys
from typing import Dict, Iterable, List, Sequence, Tuple

import numpy as np
from scipy import stats

MASTER_SEED = 20261128
Z95 = float(stats.norm.ppf(0.975))  # 1.959963984540054
ALPHA = 0.05
MEASURE_SD = 3.0        # SD of one S(0) measurement (HYPOTHESIS_MATRIX 2.4)
N_MEAS = 5              # measurements averaged per run
FLOOR = 20.0            # S(0) floor of the owner (D-18)

# --------------------------------------------------------------------------
# primitives
# --------------------------------------------------------------------------


def rng(*cell) -> np.random.Generator:
    """One independent PCG64 stream per cell.

    SeedSequence([MASTER_SEED, *cell]) keeps the streams reproducible and
    disjoint: changing a cell identifier changes the stream, changing the
    replicate count does not change the first replicates of a stream.
    """
    entropy = [MASTER_SEED]
    for c in cell:
        if isinstance(c, str):
            import zlib
            entropy.append(zlib.crc32(c.encode("utf-8")))
        else:
            entropy.append((10 ** 6 + int(round(c))) if c < 0 else int(round(c)))
    return np.random.Generator(np.random.PCG64(np.random.SeedSequence(entropy)))


def count(name: str, value: object) -> int:
    """An exact integer count, or a refusal.

    Defined in one place because a denominator that is silently converted is a
    published statistic that silently changed: `int(0.999)` is 0, `int("8")`
    is 8 and `int(True)` is 1, and none of those is a count.  Booleans are
    refused explicitly (`isinstance(True, numbers.Integral)` is true), and the
    accepted integers are `numbers.Integral`, so a NumPy scalar count keeps
    working without a string or a float ever passing through.
    """
    if isinstance(value, bool) or not isinstance(value, numbers.Integral):
        raise TypeError(
            f"{name} must be an exact integer count, got "
            f"{type(value).__name__} {value!r}: no count is converted silently")
    return int(value)


def level(z: object, name: str = "z") -> float:
    """A finite, strictly positive normal quantile, or a refusal."""
    if isinstance(z, bool) or not isinstance(z, numbers.Real):
        raise TypeError(f"{name} must be a real number, got "
                        f"{type(z).__name__} {z!r}")
    value = float(z)
    if not math.isfinite(value) or value <= 0.0:
        raise ValueError(f"{name} must be finite and > 0, got {value!r}")
    return value


def wilson(k: int, n: int, z: float = Z95) -> Tuple[float, float, float]:
    """Wilson score interval without continuity correction.

    p_w = (p + z^2/2n) / (1 + z^2/n)
    h   = z * sqrt(p(1-p)/n + z^2/4n^2) / (1 + z^2/n)

    The arguments are validated, not coerced (OMEGA3-013, contract hardening):
    `k` and `n` must be exact integers with `0 <= k <= n`, `n >= 1` and `z` a
    finite positive level.  A float count, a string numerator, a negative
    denominator, an event larger than its denominator and a non-finite level
    are all refused instead of producing a number.

    n = 0 has no estimate: there were no trials, so there is no proportion, no
    standard error and no interval.  This routine raises instead of returning a
    fabricated point estimate of zero; the explicit no-observation
    representation is built by `cell`, which is the only intended caller.
    """
    k, n, z = count("k", k), count("n", n), level(z)
    if n < 0:
        raise ValueError(f"n = {n} is not a denominator")
    if n == 0:
        raise ValueError(
            "wilson(k, n) needs at least one trial: with n = 0 no proportion "
            "exists, so no estimate and no interval can be produced")
    if not 0 <= k <= n:
        raise ValueError(f"k = {k} is outside [0, {n}]: a count of events "
                         "cannot exceed its denominator")
    p = k / n
    den = 1.0 + z * z / n
    centre = (p + z * z / (2.0 * n)) / den
    half = z * math.sqrt(p * (1.0 - p) / n + z * z / (4.0 * n * n)) / den
    return (p, max(0.0, centre - half), min(1.0, centre + half))


# Zero-variance convention (OMEGA3-009), identical in the three t routines:
#   one-sided test of mean > margin:  mean > margin -> p = 0
#                                     mean < margin -> p = 1
#                                     mean == margin -> p = 1 (no evidence)
#   two-sided test centred at zero:   mean != 0 -> p = 0
#                                     mean == 0 -> p = 1 (no evidence)
# The statistic itself is reported as +-inf where the SD is zero; the p-value is
# decided by the convention above, never by the sign of a 0/0.


def t_one_sided(x: np.ndarray, margin: float) -> Tuple[np.ndarray, np.ndarray]:
    """One-sided paired t test of mean(x) > margin, vectorised over replicates.

    t = (mean(x) - margin) / (sd(x)/sqrt(n)),  df = n - 1,  p = P(T > t).
    x has shape (R, n).  Zero-variance columns follow the convention at the top
    of this block: p = 0 above the margin, p = 1 at or below it.
    """
    n = x.shape[1]
    m = x.mean(axis=1)
    s = x.std(axis=1, ddof=1)
    zero = s == 0.0
    with np.errstate(divide="ignore", invalid="ignore"):
        t = np.where(zero, np.sign(m - margin) * np.inf, (m - margin) / (s / math.sqrt(n)))
    p = np.where(zero, np.where(m > margin, 0.0, 1.0), stats.t.sf(t, n - 1))
    return p, t


def t_cols(x: np.ndarray, margin=0.0) -> np.ndarray:
    """One-sided t statistics per column of x (R, n, m) -> p (R, m).

    Rows are independent campaigns, axis 1 are the n seeds, axis 2 the m
    hypotheses measured on the same seeds.  Zero-variance columns follow the
    convention at the top of this block.
    """
    n = x.shape[1]
    m = x.mean(axis=1)
    s = x.std(axis=1, ddof=1)
    zero = s == 0.0
    with np.errstate(divide="ignore", invalid="ignore"):
        t = np.where(zero, np.sign(m - margin) * np.inf, (m - margin) / (s / math.sqrt(n)))
    return np.where(zero, np.where(m > margin, 0.0, 1.0), stats.t.sf(t, n - 1))


def t_two_sided_cols(x: np.ndarray) -> np.ndarray:
    """Two-sided paired-t p-values per column of x (R, n, m) -> p (R, m).

    Zero-variance columns: p = 0 if the mean is not exactly zero (the difference
    is certain), p = 1 if it is exactly zero (no evidence at all).
    """
    n = x.shape[1]
    m = x.mean(axis=1)
    s = x.std(axis=1, ddof=1)
    zero = s == 0.0
    with np.errstate(divide="ignore", invalid="ignore"):
        t = np.where(zero, np.sign(m) * np.inf, m / (s / math.sqrt(n)))
    return np.where(zero, np.where(m == 0.0, 1.0, 0.0),
                    2.0 * stats.t.sf(np.abs(t), n - 1))


def holm_reject(p: np.ndarray, alpha: float = ALPHA) -> np.ndarray:
    """Holm step-down on each row of p (R, m). Returns a boolean reject matrix.

    Reject H_(k) if p_(k) <= alpha / (m - k + 1), stopping at the first failure.
    """
    R, m = p.shape
    order = np.argsort(p, axis=1)
    ps = np.take_along_axis(p, order, axis=1)
    thr = alpha / np.arange(m, 0, -1)
    fail = ps > thr
    any_fail = fail.any(axis=1)
    first = np.where(any_fail, np.argmax(fail, axis=1), m)
    rej_sorted = np.arange(m)[None, :] < first[:, None]
    out = np.empty((R, m), dtype=bool)
    np.put_along_axis(out, order, rej_sorted, axis=1)
    return out


ESTIMATED = "estimated"
NO_OBSERVATIONS = "undefined_no_observations"

# The fields every published cell carries.  A cell is the unit the documents
# quote, so its shape is part of the contract: `cell` is the only constructor
# and nothing -- least of all its own `extra` arguments -- may redefine these
# (OMEGA3-013, contract hardening).
CELL_SCHEMA_VERSION = 2
CELL_FIELDS = ("k", "n", "p", "status", "wilson", "wilson_informative")


def cell(k: int, n: int, **extra) -> Dict:
    """One published cell: count, denominator, estimate, status and interval.

    n > 0   p = k / n, `wilson` the score interval, status "estimated",
            `wilson_informative` true.
    n = 0   no observation fell in the denominator, so no proportion was
            measured.  Publishing p = 0 there would assert a probability of
            zero that nothing observed, and the interval is written as [0, 1]
            only because that is the whole parameter range: it is flagged
            `wilson_informative: false` and is not an estimate.  The cell keeps
            its original counts (k = 0, n = 0), publishes `p: null` and states
            the status `undefined_no_observations` explicitly (OMEGA3-013).

    The counts are validated by `count`, so a float, a string or a boolean is
    refused instead of being truncated into a different denominator, and `k >
    n` is refused rather than clamped.  `extra` carries annotations (labels,
    parameters, nested rates); it may not redefine a field of the contract --
    `p`, `status`, `wilson`, `wilson_informative`, `k` or `n` -- because that
    would be a second, unchecked way to write a cell.
    """
    k, n = count("k", k), count("n", n)
    if n < 0:
        raise ValueError(f"n = {n} is not a denominator")
    if n == 0:
        if k != 0:
            raise ValueError(
                f"k = {k} with n = 0: an empty denominator cannot contain an "
                "event, so this cell is incoherent")
        d = {"k": 0, "n": 0, "p": None, "status": NO_OBSERVATIONS,
             "wilson": [0.0, 1.0], "wilson_informative": False}
    else:
        p, lo, hi = wilson(k, n)
        d = {"k": k, "n": n, "p": p, "status": ESTIMATED,
             "wilson": [lo, hi], "wilson_informative": True}
    clash = sorted(set(extra) & set(d))
    if clash:
        raise TypeError(
            f"extra cannot redefine the cell contract field(s) {clash}: the "
            "value of a published cell is decided by `cell` alone")
    d.update(extra)
    return d


# --------------------------------------------------------------------------
# 1. Holm family (HYPOTHESIS_MATRIX 5.6), paired t statistics
# --------------------------------------------------------------------------


def holm_cell(rho: float, scenario: str, n: int, reps: int, delta: float = 0.5,
              alpha: float = ALPHA, tag: int = 0) -> Dict:
    """m = 4 family with a per-seed shared factor.

    D_ij = delta_ij + sqrt(rho) F_i + sqrt(1-rho) E_ij,  F_i shared by the four
    hypotheses of seed i; delta_ij = delta for active hypotheses, 0 for nulls.
    """
    r = rng(1, tag, int(round(rho * 100)), n, {"none": 0, "all": 1, "one": 2, "two": 3}[scenario])
    m = 4
    if scenario == "none":
        active = [False] * 4
    elif scenario == "all":
        active = [True] * 4
    elif scenario == "one":
        active = [True, False, False, False]
    else:
        active = [True, True, False, False]
    F = r.standard_normal((reps, n, 1))
    E = r.standard_normal((reps, n, m))
    d = np.array([delta if a else 0.0 for a in active])[None, None, :]
    D = d + math.sqrt(rho) * F + math.sqrt(1.0 - rho) * E
    # HYPOTHESIS_MATRIX 5.11(i)/(ii): Holm is applied to TWO-SIDED paired-t p-values.
    p = t_two_sided_cols(D)
    rej = holm_reject(p, alpha)
    nulls = [j for j in range(m) if not active[j]]
    acts = [j for j in range(m) if active[j]]
    out = {}
    if nulls:
        any_null = rej[:, nulls].any(axis=1)
        out["fwer"] = cell(int(any_null.sum()), reps)
        out["fwer_partial_ge2"] = cell(int((rej[:, nulls].sum(axis=1) >= 2).sum()), reps)
        out["expected_false"] = float(rej[:, nulls].sum(axis=1).mean())
    if acts:
        marg = int(rej[:, acts].sum())
        out["marginal"] = cell(marg, reps * len(acts))
        out["all_reject"] = cell(int(rej[:, acts].all(axis=1).sum()), reps)
        if len(acts) == 1:
            out["single_true"] = cell(int(rej[:, acts[0]].sum()), reps)
    return out


# --------------------------------------------------------------------------
# 2. Conjunction power for H1 (HYPOTHESIS_MATRIX 5.9)
# --------------------------------------------------------------------------


def conjunction_cell(rho: float, n: int, reps: int, delta: float = 0.5,
                     delta_vd: float | None = None, two_sided_ci: bool = False,
                     tag: int = 0) -> Dict:
    """Two paired conditions, IUT (one-sided 5 %) or two-sided-CI reading.

    X_ij = delta_j + sqrt(rho) Z_i + sqrt(1-rho) eps_ij, j in {CR, VD}.
    """
    r = rng(2, tag, n, int(round(rho * 100)), int(two_sided_ci), int(round((delta_vd or delta) * 100)))
    d2 = delta if delta_vd is None else delta_vd
    Z = r.standard_normal((reps, n, 1))
    eps = r.standard_normal((reps, n, 2))
    X = np.array([delta, d2])[None, None, :] + math.sqrt(rho) * Z + math.sqrt(1.0 - rho) * eps
    p = t_cols(X, 0.0)
    if two_sided_ci:
        rej = (p <= ALPHA / 2.0).all(axis=1)
    else:
        rej = (p <= ALPHA).all(axis=1)
    return cell(int(rej.sum()), reps)


def min_n_conj(rho: float, reps: int, target: float = 0.80, delta: float = 0.5,
               delta_vd: float | None = None, n_lo: int = 28, n_hi: int = 60,
               two_sided_ci: bool = False) -> Dict:
    """Smallest n whose point estimate reaches target, and smallest n whose
    Wilson lower bound reaches target.  Both are reported; neither is a
    guarantee."""
    point = None
    lower = None
    trace = {}
    for n in range(n_lo, n_hi + 1):
        c = conjunction_cell(rho, n, reps, delta, delta_vd, two_sided_ci, tag=11)
        trace[n] = c
        estimated = c["p"] is not None
        if point is None and estimated and c["p"] >= target:
            point = n
        if lower is None and c["wilson_informative"] and c["wilson"][0] >= target:
            lower = n
        if point is not None and lower is not None:
            break
    return {"point": point, "wilson_lower": lower, "trace": trace}


# --------------------------------------------------------------------------
# 3. Adaptive branch procedure (HYPOTHESIS_MATRIX 2.4.2), event decomposition
# --------------------------------------------------------------------------


def adaptive_correlation_residual(rho_s0_cr: float, rho_s0_vd: float,
                                  rho_cr_vd: float, tol: float = 1e-12) -> float:
    """Residual correlation that makes corr(CR, VD) equal `rho_cr_vd` exactly.

    `adaptive_cell` builds CR and VD from one shared baseline factor Z and one
    shared residual factor W1, so the generated correlation is

        corr(CR, VD) = rho_s0_cr * rho_s0_vd
                       + sqrt(1 - rho_s0_cr^2) * sqrt(1 - rho_s0_vd^2) * rho_res

    (OMEGA3-012).  If the caller declares `rho_cr_vd` as the total correlation,
    the residual it must pass to the generator is the inversion above.  When the
    requested total cannot be reached by any residual in [-1, 1] this raises
    instead of generating a sample whose correlation is not the declared one.

    Degenerate case: if either marginal is perfectly determined by Z
    (|rho_s0_*| = 1) the residual term disappears and only the product
    rho_s0_cr * rho_s0_vd is attainable; any other target is rejected.
    """
    for name, value in (("rho_s0_cr", rho_s0_cr), ("rho_s0_vd", rho_s0_vd),
                        ("rho_cr_vd", rho_cr_vd)):
        if not -1.0 - tol <= value <= 1.0 + tol:
            raise ValueError(f"{name} = {value!r} is not a correlation")
    a, b = float(rho_s0_cr), float(rho_s0_vd)
    target = float(rho_cr_vd)
    denom = math.sqrt(max(0.0, 1.0 - a * a)) * math.sqrt(max(0.0, 1.0 - b * b))
    implied = a * b
    if denom <= tol:
        if abs(target - implied) > 1e-8:
            raise ValueError(
                f"rho_cr_vd = {target} is not attainable when a marginal is fully "
                f"determined by the baseline factor: only {implied} is")
        return 0.0
    residual = (target - implied) / denom
    if abs(residual) > 1.0 + 1e-8:
        raise ValueError(
            f"rho_cr_vd = {target} is infeasible with rho_s0_cr = {a} and "
            f"rho_s0_vd = {b}: the residual would be {residual}, outside [-1, 1]")
    return max(-1.0, min(1.0, residual))


def adaptive_correlation_matrix(rho_s0_cr: float, rho_s0_vd: float,
                                rho_cr_vd: float) -> np.ndarray:
    """Theoretical correlation matrix of (S0, CR, VD) used by adaptive_cell.

    Built from the declared total corr(CR, VD) rather than from the residual, so
    it can be compared with the empirical matrix.  The construction is a linear
    map of independent standard normals, so a valid residual in [-1, 1] makes the
    matrix positive semidefinite automatically; `min_eigenvalue` is reported so
    the check is explicit.
    """
    adaptive_correlation_residual(rho_s0_cr, rho_s0_vd, rho_cr_vd)
    return np.array([[1.0, rho_s0_cr, rho_s0_vd],
                     [rho_s0_cr, 1.0, rho_cr_vd],
                     [rho_s0_vd, rho_cr_vd, 1.0]], dtype=float)


def adaptive_cell(mu0: float, sd0: float, mu_cr: float, mu_vd: float,
                  n: int = 41, reps: int = 20000, sd_cr: float = 0.30,
                  sd_vd: float = 20.0, rho_s0_cr: float = 0.0,
                  rho_s0_vd: float = 0.0, rho_cr_vd: float = 0.5,
                  measure_sd: float = MEASURE_SD, floor: float = FLOOR,
                  alpha: float = ALPHA, tag: int = 0) -> Dict:
    """Simulate the campaign-wide branch selector and its tests.

    Model (declared, not measured):
      S0_i          ~ N(mu0, sd0^2)                       latent baseline
      S0m_i         = S0_i + N(0, measure_sd^2/n_meas)    mean of 5 measurements
      CR_i          = mu_cr + sd_cr * (a1 Z_i + b1 W1_i), a1 = rho_s0_cr
      VD_i          = mu_vd + sd_vd * (a2 Z_i + b2 (r W1_i + sqrt(1-r^2) W2_i))
      dS_i          = CR_i * S0m_i
      branch        = CR' if min_i S0m_i < floor else CR
      component A   = mu_CR > 0.30 (branch CR) | mu_dS > 15 (branch CR')
      component B   = mu_VD > 10 in both branches

    `rho_cr_vd` is the TOTAL corr(CR, VD), as the documents declare it.  The
    generator cannot use it directly as the loading on W1: with a shared
    baseline factor the total is rho_s0_cr * rho_s0_vd plus the residual term
    (OMEGA3-012).  The residual is inverted analytically and rejected when the
    requested combination is infeasible, so a generated sample always carries
    the declared correlation.  The empirical and theoretical matrices are
    returned for regression.

    Events are reported separately so "rejection" is never ambiguous:
      e_comp        component A rejects in the branch that was selected
      e_vd          component B rejects
      e_decision    e_comp and e_vd  (the procedure as written)
      e_abs         the fixed absolute claim mu_dS > 15 rejects
      e_rel         the fixed relative claim mu_CR > 0.30 rejects
      e_salvaged    e_decision and e_abs (survives the nested reading)
    """
    r = rng(3, tag, n, int(round(mu0 * 10)), int(round(mu_cr * 1000)),
            int(round(mu_vd)), int(round(rho_s0_cr * 100)), int(round(rho_s0_vd * 100)))
    Z = r.standard_normal((reps, n))   # one standardised baseline PER SEED
    S0 = mu0 + sd0 * Z
    S0m = S0 + (measure_sd / math.sqrt(N_MEAS)) * r.standard_normal((reps, n))
    W1 = r.standard_normal((reps, n))
    W2 = r.standard_normal((reps, n))
    rho_res = adaptive_correlation_residual(rho_s0_cr, rho_s0_vd, rho_cr_vd)
    CR = mu_cr + sd_cr * (rho_s0_cr * Z + math.sqrt(max(0.0, 1.0 - rho_s0_cr ** 2)) * W1)
    VD = mu_vd + sd_vd * (rho_s0_vd * Z + math.sqrt(max(0.0, 1.0 - rho_s0_vd ** 2))
                          * (rho_res * W1 + math.sqrt(max(0.0, 1.0 - rho_res ** 2)) * W2))
    dS = CR * S0m

    p_rel, _ = t_one_sided(CR, 0.30)
    p_abs, _ = t_one_sided(dS, 15.0)
    p_vd, _ = t_one_sided(VD, 10.0)

    branch_cr = S0m.min(axis=1) >= floor
    emp = np.corrcoef(np.stack([S0.ravel(), CR.ravel(), VD.ravel()]))
    theo = adaptive_correlation_matrix(rho_s0_cr, rho_s0_vd, rho_cr_vd)
    p_comp = np.where(branch_cr, p_rel, p_abs)
    e_comp = p_comp <= alpha
    e_vd = p_vd <= alpha
    e_decision = e_comp & e_vd
    e_abs = p_abs <= alpha
    e_rel = p_rel <= alpha

    n_cr = int(branch_cr.sum())
    n_crp = int(reps - n_cr)
    out = {
        "branch_cr": cell(n_cr, reps),
        "branch_crp": cell(n_crp, reps),
        "e_decision": cell(int(e_decision.sum()), reps),
        "e_decision_in_cr": cell(int((e_decision & branch_cr).sum()), reps),
        "e_decision_in_crp": cell(int((e_decision & ~branch_cr).sum()), reps),
        "e_comp_in_cr": cell(int((e_comp & branch_cr).sum()), n_cr),
        "e_comp_in_crp": cell(int((e_comp & ~branch_cr).sum()), n_crp),
        "e_abs": cell(int(e_abs.sum()), reps),
        "e_rel": cell(int(e_rel.sum()), reps),
        "e_vd": cell(int(e_vd.sum()), reps),
        "e_salvaged": cell(int((e_decision & e_abs).sum()), reps),
        "e_decision_abs_false_in_cr": cell(int((e_decision & branch_cr & ~e_abs).sum()), reps),
        "mean_cr": float(CR.mean()), "sd_cr": float(CR.std(ddof=1)),
        "mean_ds": float(dS.mean()), "sd_ds": float(dS.std(ddof=1)),
        "mean_vd": float(VD.mean()),
        "mean_s0": float(S0m.mean()),
        "corr_s0_ds": float(np.corrcoef(S0m.mean(axis=1), dS.mean(axis=1))[0, 1]),
        "corr_s0_cr": float(np.corrcoef(S0m.mean(axis=1), CR.mean(axis=1))[0, 1]),
        # Correlations as generated vs declared (OMEGA3-012).  `corr_*` are
        # empirical over the pooled draws; `corr_matrix_*` are the 3x3 matrices
        # used by the regression tests.
        "corr_cr_vd_generated": float(emp[1, 2]),
        "corr_s0_cr_generated": float(emp[0, 1]),
        "corr_s0_vd_generated": float(emp[0, 2]),
        "rho_cr_vd_target": float(rho_cr_vd),
        "rho_cr_vd_residual_used": float(rho_res),
        "corr_matrix_generated": emp.tolist(),
        "corr_matrix_theoretical": theo.tolist(),
        "corr_matrix_min_eigenvalue": float(np.linalg.eigvalsh(theo).min()),
        # shape of the ratio and of the absolute gain (ratio models are skewed)
        "skew_cr": float(stats.skew(CR.ravel())),
        "kurt_cr": float(stats.kurtosis(CR.ravel())),
        "skew_ds": float(stats.skew(dS.ravel())),
        "kurt_ds": float(stats.kurtosis(dS.ravel())),
        "p_cr_negative": float((CR < 0).mean()),
        "params": {"mu0": mu0, "sd0": sd0, "mu_cr": mu_cr, "mu_vd": mu_vd,
                   "sd_cr": sd_cr, "sd_vd": sd_vd, "rho_s0_cr": rho_s0_cr,
                   "rho_s0_vd": rho_s0_vd, "rho_cr_vd": rho_cr_vd,
                   "rho_cr_vd_semantics": "total corr(CR, VD)",
                   "rho_cr_vd_residual_used": float(rho_res), "n": n},
    }
    return out


def infer_sd0(target_p_crp: float, mu0: float, n: int = 41, reps: int = 40000,
              measure_sd: float = MEASURE_SD, floor: float = FLOOR) -> float:
    """sd0 that reproduces a published P(branch CR') for the declared model.

    The seed-level draws are fixed once, before the search, and shared by every
    candidate value (common random numbers).  The candidate enters only as a
    scale, never as a seed, so the bisection compares candidates on the same
    sample and the result is a monotone inversion of one fixed stream
    (OMEGA3-007).  It is still a Monte Carlo inversion, not an independent
    recovery: the same engine that produced the target inverts it.
    """
    r = rng(9, "infer_sd0", reps, n)
    Z = r.standard_normal((reps, n))
    E = r.standard_normal((reps, n)) if measure_sd > 0 else None
    lo, hi = 0.5, 40.0
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        S0m = mu0 + mid * Z
        if E is not None:
            S0m = S0m + (measure_sd / math.sqrt(N_MEAS)) * E
        p = float((S0m.min(axis=1) < floor).mean())
        if p > target_p_crp:
            hi = mid
        else:
            lo = mid
    return 0.5 * (lo + hi)


def ratio_moments_diagnostic(mu0: float, sd0: float, mu_ds: float,
                             sd_ds: float) -> Dict:
    """Why E[CR] does not exist for CR = dS / S0 with a normal S0.

    This is arithmetic, not a simulation.  For S0 ~ N(mu0, sd0^2) the density at
    zero is phi(0) = exp(-mu0^2 / (2 sd0^2)) / (sd0 sqrt(2 pi)) > 0, so
    P(|S0| < eps) > 0 for every eps > 0.  If dS has a density that is positive
    and bounded away from zero on a neighbourhood of mu_ds != 0, then

        E|CR| = E|dS| * E[1/|S0|]  and  E[1/|S0|] >= c * E[1/|S0| ; |S0|<eps]
              = infinity,

    because the integral of 1/|s| against a density bounded below near 0
    diverges logarithmically.  Hence E[CR] and Var[CR] do not exist; the
    "tail constant" reported here is the limit of t * P(|CR| > t), which is
    finite and non-zero, the signature of an undefined mean.

    A selection rule on S(0) does not remove this: choosing seeds after seeing
    S(0) is not a truncation of the distribution (D-18).
    """
    phi0 = float(stats.norm.pdf(0.0, mu0, sd0))
    p_nonpos = float(stats.norm.cdf(0.0, mu0, sd0))
    m, s = mu_ds, sd_ds
    e_abs_ds = s * math.sqrt(2.0 / math.pi) * math.exp(-0.5 * (m / s) ** 2) \
        + m * (2.0 * float(stats.norm.cdf(m / s)) - 1.0)
    return {"phi_s0_at_0": phi0, "p_s0_nonpositive_analytic": p_nonpos,
            "e_abs_ds": e_abs_ds, "tail_constant_2_phi0_e_abs_ds": 2.0 * phi0 * e_abs_ds,
            "e_cr": "undefined (does not exist)", "var_cr": "undefined (does not exist)",
            "method": "analytic: positive density of S0 at 0 and dS bounded away from 0 near its mean"}


# --------------------------------------------------------------------------
# 4. Fixed-claim formulations (OMEGA-2)
# --------------------------------------------------------------------------


FORMULATIONS = {
    # name: which fixed conditions must all reject
    "F_A_abs_vd": ("abs", "vd"),
    "F_B_rel_vd": ("rel", "vd"),
    "F_C_all3": ("rel", "abs", "vd"),
    "F_REL_ONLY": ("rel",),
    "F_ABS_ONLY": ("abs",),
}


def formulation_sample(mu_cr: float, mu0: float, sd0: float, mu_vd: float,
                       n: int, reps: int, sd_cr: float = 0.30,
                       sd_vd: float = 20.0, rho_cr_vd: float | None = None,
                       measure_sd: float = 0.0, model: str = "normal_ratio",
                       mu_ds: float | None = None, sd_ds: float = 12.0,
                       rho_ds_vd: float | None = None, tag: int = 0) -> Dict:
    """Draw one sample under the declared model, with named correlations.

    model="normal_ratio"      CR ~ N(mu_cr, sd_cr^2), dS = CR * S0, and the
                              parameter `rho_cr_vd` is corr(CR, VD) exactly.
    model="ratio_of_normals"  dS ~ N(mu_ds, sd_ds^2) and CR = dS / S0.  Its
                              correlation parameter is `rho_ds_vd` = corr(dS,
                              VD); it is NOT corr(CR, VD).  Passing no
                              `rho_ds_vd` is an error, and passing a
                              `rho_cr_vd` to this model is an error: the model
                              does not set the correlation of CR with VD.

    The two models draw CR, dS and VD from *different* linear combinations on
    purpose (OMEGA3-002).  Each correlation is built from its own independent
    component, so the generated correlation is the one declared instead of the
    perfect dependence an accidental shared draw would create.

    Two independent random streams are used (OMEGA3-006):
      `base`  the seed-level sample (S0, CR/dS, VD);
      `meas`  the measurement noise of S(0).
    Switching `measure_sd` on therefore keeps the base sample bit for bit and
    only adds noise, so the paired comparison of the two branches is exact.
    """
    if model == "normal_ratio":
        if rho_ds_vd is not None:
            raise ValueError("rho_ds_vd names corr(dS, VD) of ratio_of_normals; "
                             "the normal model takes rho_cr_vd = corr(CR, VD)")
        rho = 0.5 if rho_cr_vd is None else float(rho_cr_vd)
    elif model == "ratio_of_normals":
        if rho_ds_vd is None:
            raise ValueError("ratio_of_normals requires rho_ds_vd = corr(dS, VD); "
                             "rho_cr_vd would name a magnitude this model does not set")
        if rho_cr_vd is not None:
            raise ValueError("ratio_of_normals does not take rho_cr_vd: it sets "
                             "corr(dS, VD) = rho_ds_vd, not corr(CR, VD)")
        rho = float(rho_ds_vd)
    else:
        raise ValueError(f"unknown model {model!r}")

    base = rng(4, tag, model, n, int(round(rho * 100)), int(round(mu_cr * 1000)),
               int(round(mu0 * 10)), int(round(mu_vd)), int(round(sd_cr * 1000)))
    meas = rng(4, "meas", tag, n, int(round(mu0 * 10)))
    Z = base.standard_normal((reps, n))
    S0 = mu0 + sd0 * Z
    if measure_sd > 0:
        S0 = S0 + (measure_sd / math.sqrt(N_MEAS)) * meas.standard_normal((reps, n))
    W1 = base.standard_normal((reps, n))
    W2 = base.standard_normal((reps, n))
    root = math.sqrt(max(0.0, 1.0 - rho ** 2))
    if model == "normal_ratio":
        CR = mu_cr + sd_cr * W1
        dS = CR * S0
        VD = mu_vd + sd_vd * (rho * W1 + root * W2)
    else:
        # dS is the unit-variance driver here, so corr(dS, VD) = rho exactly.
        # Reusing the same combination for both variables would give rho^2, and
        # reusing one draw for both would give perfect dependence (OMEGA3-002).
        mean_ds = mu_cr * mu0 if mu_ds is None else mu_ds
        dS = mean_ds + sd_ds * W1
        VD = mu_vd + sd_vd * (rho * W1 + root * W2)
        CR = dS / S0
    return {"S0": S0, "CR": CR, "dS": dS, "VD": VD, "rho": rho, "model": model,
            "rho_cr_vd": rho if model == "normal_ratio" else None,
            "rho_ds_vd": rho if model == "ratio_of_normals" else None}


def formulation_cell(mu_cr: float, mu0: float, sd0: float, mu_vd: float,
                     n: int, reps: int, sd_cr: float = 0.30,                      sd_vd: float = 20.0, rho_cr_vd: float | None = None,
                     measure_sd: float = 0.0,
                     alpha: float = ALPHA, tag: int = 0,
                     model: str = "normal_ratio", estimand: str = "mean_ratios",
                     mu_ds: float | None = None, sd_ds: float = 12.0,
                     rho_ds_vd: float | None = None) -> Dict:
    """Power and error of the fixed-claim intersection-union tests.

    Two modelling choices are explicit arguments, because they answer different
    questions and the documents must not mix them (OMEGA2-REV-001, D-25):

    model="normal_ratio"       CR ~ N(mu_cr, sd_cr^2), dS = CR * S0.  Normative
                               model: E[CR] and Var[CR] exist and the t test is
                               used on a quantity with a finite mean.
    model="ratio_of_normals"   dS ~ N(mu_ds, sd_ds^2), CR = dS / S0.  Diagnostic
                               only: S0 has positive density at 0, so E[CR]
                               does not exist (see ratio_moments_diagnostic).

    estimand="mean_ratios"     the relative component tests E[CR_i] > 0.30:
                               a one-sided t on the individual ratios.
    estimand="ratio_of_means"  it tests E[dS] / E[S0] > 0.30, which is the
                               linear contrast E[dS - 0.30*S0] > 0 (paired t).

    The same `tag` reuses the same simulated sample for both estimands, so the
    comparison between them is paired.  The `sample_*` outputs are sample
    statistics and are labelled as such: under `ratio_of_normals` they are not
    estimates of population moments, because those moments do not exist.

    No branch, no selector: the claim is one fixed subset of the parameter
    space, so the IUT bound P(reject all) <= alpha holds mathematically whenever
    each marginal p-value is valid for its own null.
    """
    smp = formulation_sample(mu_cr, mu0, sd0, mu_vd, n, reps, sd_cr, sd_vd,
                             rho_cr_vd, measure_sd, model, mu_ds, sd_ds,
                             rho_ds_vd, tag)
    S0, CR, dS, VD = smp["S0"], smp["CR"], smp["dS"], smp["VD"]

    if estimand == "mean_ratios":
        p_rel, _ = t_one_sided(CR, 0.30)
    elif estimand == "ratio_of_means":
        p_rel, _ = t_one_sided(dS - 0.30 * S0, 0.0)
    else:
        raise ValueError(f"unknown estimand {estimand!r}")
    p_abs, _ = t_one_sided(dS, 15.0)
    p_vd, _ = t_one_sided(VD, 10.0)
    P = {"rel": p_rel, "abs": p_abs, "vd": p_vd}
    out = {}
    for name, conds in FORMULATIONS.items():
        rej = np.ones(reps, dtype=bool)
        for c in conds:
            rej &= P[c] <= alpha
        # Provenance travels with every cell: which correlation was declared, in
        # which model, at which measurement error (OMEGA3-001).
        out[name] = cell(int(rej.sum()), reps, model=model,
                         rho_cr_vd=smp["rho_cr_vd"], rho_ds_vd=smp["rho_ds_vd"],
                         measure_sd=measure_sd, estimand=estimand)
    out["components"] = {k: cell(int((v <= alpha).sum()), reps) for k, v in P.items()}
    out["model"] = model
    out["estimand"] = estimand
    out["moments"] = ("population moments exist: the relative quantity is normal"
                      if model == "normal_ratio" else
                      "sample statistics only: E[CR] does not exist because S0 has "
                      "positive density at 0")
    out["rho_requested"] = smp["rho"]
    out["rho_cr_vd"] = smp["rho_cr_vd"]
    out["rho_ds_vd"] = smp["rho_ds_vd"]
    out["corr_cr_vd"] = float(np.corrcoef(CR.ravel(), VD.ravel())[0, 1])
    out["corr_ds_vd"] = float(np.corrcoef(dS.ravel(), VD.ravel())[0, 1])
    out["corr_s0_ds"] = float(np.corrcoef(S0.ravel(), dS.ravel())[0, 1])
    out["corr_s0_cr"] = float(np.corrcoef(S0.mean(axis=1), CR.mean(axis=1))[0, 1])
    out["sample_mean_ds"] = float(dS.mean())
    out["sample_sd_ds"] = float(dS.std(ddof=1))
    out["sample_mean_cr"] = float(CR.mean())
    out["sample_mean_cr_campaign"] = float(CR.mean(axis=1).mean())
    out["sample_ratio_of_means"] = float(dS.mean() / S0.mean())
    out["sample_skew_cr"] = float(stats.skew(CR.ravel()))
    out["sample_kurt_cr"] = float(stats.kurtosis(CR.ravel()))
    out["p_cr_negative"] = float((CR < 0).mean())
    out["p_s0_nonpositive"] = float((S0 <= 0).mean())
    return out


def min_n_formulation(name: str, mu_cr: float, mu0: float, sd0: float,
                      mu_vd: float, reps: int, target: float = 0.80,
                      n_lo: int = 28, n_hi: int = 260, step: int = 1,
                      sd_cr: float = 0.30, sd_vd: float = 20.0,
                      rho_cr_vd: float | None = 0.5, measure_sd: float = 0.0,
                      alpha: float = ALPHA, model: str = "normal_ratio",
                      estimand: str = "mean_ratios", mu_ds: float | None = None,
                      sd_ds: float = 12.0, rho_ds_vd: float | None = None,
                      tag: int = 21) -> Dict:
    """Smallest n whose point estimate and Wilson lower bound reach target.

    The search propagates every parameter it is given: the correlation, the
    model, the estimand, the measurement error, the planning values and the
    reproducibility tag all reach `formulation_cell` (OMEGA3-001/002).  The
    default `step` is 1, so no integer size is skipped: the odd sizes 35 and 36
    are the ones that matter for F-B.  The returned `params` record is the full
    description of the search, so two runs can be told apart by inspection.

    `point` and `wilson_lower` are reported separately and neither is a
    guarantee: one is where the point estimate crossed the target, the other is
    where the lower confidence bound did.
    """
    conds = FORMULATIONS[name]
    if not conds:
        raise ValueError(f"unknown formulation {name!r}")
    params = {"formulation": name, "conditions": list(conds), "mu_cr": mu_cr,
              "mu0": mu0, "sd0": sd0, "mu_vd": mu_vd, "reps": reps,
              "target": target, "n_lo": n_lo, "n_hi": n_hi, "step": step,
              "sd_cr": sd_cr, "sd_vd": sd_vd, "rho_cr_vd": rho_cr_vd,
              "rho_ds_vd": rho_ds_vd, "measure_sd": measure_sd, "alpha": alpha,
              "model": model, "estimand": estimand, "mu_ds": mu_ds,
              "sd_ds": sd_ds, "tag": tag}
    point = lower = None
    trace = {}
    for n in range(n_lo, n_hi + 1, step):
        c = formulation_cell(mu_cr, mu0, sd0, mu_vd, n, reps, sd_cr, sd_vd,
                             rho_cr_vd, measure_sd, alpha, tag, model, estimand,
                             mu_ds, sd_ds, rho_ds_vd)[name]
        trace[n] = c
        estimated = c["p"] is not None
        if point is None and estimated and c["p"] >= target:
            point = n
        if lower is None and c["wilson_informative"] and c["wilson"][0] >= target:
            lower = n
        if point is not None and lower is not None and n > point + 6:
            break
    return {"point": point, "wilson_lower": lower, "step": step,
            "params": params, "trace": trace}


# --------------------------------------------------------------------------
# 5. Alternatives A-E
# --------------------------------------------------------------------------


def pilot_selection_cell(mu0: float, sd0: float, mu_cr: float, mu_vd: float,
                         n_confirm: int, n_pilot: int, reps: int,
                         rho_s0_cr: float = 0.0, rho_s0_vd: float = 0.0,
                         rho_cr_vd: float = 0.5, tag: int = 0) -> Dict:
    """Option A/B: the branch is chosen from an independent pilot.

    The pilot measures S(0) on n_pilot seeds that never enter the confirmatory
    sample; the branch is fixed by min S(0) of the pilot and applied to the
    confirmatory seeds.  Reported: branch mismatch rate and the decision rate
    under a configuration whose absolute clause is false.

    `rho_cr_vd` is the total corr(CR, VD), as in `adaptive_cell`; the residual
    loading is inverted analytically (OMEGA3-012).
    """
    r = rng(5, tag, n_confirm, n_pilot, int(round(mu_cr * 100)))
    # pilot baselines
    Zp = r.standard_normal((reps, n_pilot))
    S0p = mu0 + sd0 * Zp + (MEASURE_SD / math.sqrt(N_MEAS)) * r.standard_normal((reps, n_pilot))
    pilot_cr = S0p.min(axis=1) >= FLOOR
    # confirmatory sample, independent draws
    Z = r.standard_normal((reps, n_confirm))
    S0 = mu0 + sd0 * Z + (MEASURE_SD / math.sqrt(N_MEAS)) * r.standard_normal((reps, n_confirm))
    W1 = r.standard_normal((reps, n_confirm))
    W2 = r.standard_normal((reps, n_confirm))
    CR = mu_cr + 0.30 * (rho_s0_cr * Z + math.sqrt(max(0.0, 1 - rho_s0_cr ** 2)) * W1)
    rho_res = adaptive_correlation_residual(rho_s0_cr, rho_s0_vd, rho_cr_vd)
    VD = mu_vd + 20.0 * (rho_s0_vd * Z + math.sqrt(max(0.0, 1 - rho_s0_vd ** 2))
                         * (rho_res * W1 + math.sqrt(max(0.0, 1 - rho_res ** 2)) * W2))
    dS = CR * S0
    p_rel, _ = t_one_sided(CR, 0.30)
    p_abs, _ = t_one_sided(dS, 15.0)
    p_vd, _ = t_one_sided(VD, 10.0)
    cond_cr = S0.min(axis=1) >= FLOOR
    p_comp = np.where(pilot_cr, p_rel, p_abs)
    dec = (p_comp <= ALPHA) & (p_vd <= ALPHA)
    return {
        "decision": cell(int(dec.sum()), reps),
        "decision_when_pilot_says_cr": cell(int((dec & pilot_cr).sum()), int(pilot_cr.sum())),
        "decision_when_pilot_says_crp": cell(int((dec & ~pilot_cr).sum()), int((~pilot_cr).sum())),
        "mismatch": cell(int((pilot_cr != cond_cr).sum()), reps),
        "claim_invalidated_by_abs": cell(int((dec & ~(p_abs <= ALPHA)).sum()), reps),
    }


def split_cell(mu_cr: float, mu0: float, sd0: float, mu_vd: float,
               n_total: int, n_select: int, reps: int, tag: int = 0) -> Dict:
    """Option C: the same n_total seeds, split into selection and confirmation.

    Selection uses the first n_select seeds' S(0); confirmation tests on the
    remaining n_confirm = n_total - n_select.  Power of the fixed claims is
    reported on the reduced sample.
    """
    n_confirm = n_total - n_select
    c = formulation_cell(mu_cr, mu0, sd0, mu_vd, n_confirm, reps, tag=tag)
    return {"n_select": n_select, "n_confirm": n_confirm, **{k: v for k, v in c.items() if k != "components"}}


def calibrated_selector(mu0: float, sd0: float, mu_cr: float, mu_vd: float,
                        n: int, reps: int, alpha_comp: float, tag: int = 0) -> Dict:
    """Option D, exactly as written: the branch test at a tightened level.

    Decision rule (one rule, both configurations):
      branch   = CR' if min S0m < 20 else CR
      e_comp   = (p_rel <= alpha_comp) in CR, (p_abs <= alpha_comp) in CR'
      e_vd     = p_vd <= ALPHA          <-- VD keeps the owner's 0.05
      decision = e_comp and e_vd

    The same function is used for the null configuration (a false clause can be
    asserted) and for the legitimate configuration (both clauses are true), so
    the two columns of the comparison describe the same procedure.  An earlier
    version compared this rule against a different rule applied to every
    condition, which was not a like-for-like comparison (OMEGA2-REV-004).
    """
    r = rng(6, tag, n, int(round(mu_cr * 1000)), int(round(alpha_comp * 10000)))
    Z = r.standard_normal((reps, n))
    S0 = mu0 + sd0 * Z + (MEASURE_SD / math.sqrt(N_MEAS)) * r.standard_normal((reps, n))
    CR = mu_cr + 0.30 * r.standard_normal((reps, n))
    VD = mu_vd + 20.0 * (0.5 * r.standard_normal((reps, n))
                         + math.sqrt(0.75) * r.standard_normal((reps, n)))
    dS = CR * S0
    p_rel, _ = t_one_sided(CR, 0.30)
    p_abs, _ = t_one_sided(dS, 15.0)
    p_vd, _ = t_one_sided(VD, 10.0)
    branch_cr = S0.min(axis=1) >= FLOOR
    p_comp = np.where(branch_cr, p_rel, p_abs)
    dec = (p_comp <= alpha_comp) & (p_vd <= ALPHA)
    return {
        "alpha_comp": alpha_comp,
        "decision": cell(int(dec.sum()), reps),
        "decision_with_abs_false": cell(int((dec & ~(p_abs <= ALPHA)).sum()), reps),
        "decision_in_cr": cell(int((dec & branch_cr).sum()), int(branch_cr.sum())),
        "decision_in_crp": cell(int((dec & ~branch_cr).sum()), int((~branch_cr).sum())),
        "p_abs_true": cell(int((p_abs <= ALPHA).sum()), reps),
        "p_rel_true": cell(int((p_rel <= ALPHA).sum()), reps),
    }


# --------------------------------------------------------------------------
# 6. Threshold map and selection bias
# --------------------------------------------------------------------------


def threshold_map(s0_values: Sequence[float]) -> List[Dict]:
    """CR = 0.30 and dS = 15 are not the same criterion.

    dS = CR * S0  =>  CR = 0.30 is equivalent to dS = 0.30 * S0,
    and dS = 15 is equivalent to CR = 15 / S0.
    """
    out = []
    for s0 in s0_values:
        out.append({"s0": s0, "ds_implied_by_cr30": 0.30 * s0,
                    "cr_implied_by_ds15": 15.0 / s0,
                    "stricter": "abs" if 0.30 * s0 < 15.0 else "rel"})
    return out


def bias_cell(mu0: float, sd0: float, mu_cr: float, mu_vd: float,
              n: int = 41, reps: int = 20000, rho_s0_cr: float = 0.0,
              rho_s0_vd: float = 0.0, rho_cr_vd: float = 0.5, tag: int = 0) -> Dict:
    """Selection bias induced by choosing the branch on min S(0).

    `rho_cr_vd` is the total corr(CR, VD), inverted to a residual loading as in
    `adaptive_cell` (OMEGA3-012).  An earlier version hard-coded VD's loading on
    W1 at 0.5 while CR's loading depended on `rho_s0_cr`, so the generated
    corr(CR, VD) was sqrt(1 - rho_s0_cr^2) * 0.5 rather than a declared value.
    """
    r = rng(7, tag, n, int(round(mu_cr * 1000)), int(round(rho_s0_cr * 100)),
            int(round(rho_s0_vd * 100)))
    Z = r.standard_normal((reps, n))
    S0 = mu0 + sd0 * Z + (MEASURE_SD / math.sqrt(N_MEAS)) * r.standard_normal((reps, n))
    W1 = r.standard_normal((reps, n))
    CR = mu_cr + 0.30 * (rho_s0_cr * Z + math.sqrt(max(0.0, 1 - rho_s0_cr ** 2)) * W1)
    rho_res = adaptive_correlation_residual(rho_s0_cr, rho_s0_vd, rho_cr_vd)
    VD = mu_vd + 20.0 * (rho_s0_vd * Z + math.sqrt(max(0.0, 1 - rho_s0_vd ** 2))
                         * (rho_res * W1 + math.sqrt(max(0.0, 1 - rho_res ** 2))
                            * r.standard_normal((reps, n))))
    dS = CR * S0
    crbr = S0.min(axis=1) >= FLOOR
    def m(a, mask):
        return float(a[mask].mean()) if mask.any() else float("nan")
    return {
        "p_cr_branch": float(crbr.mean()),
        "cr_in_cr_branch": m(CR.mean(axis=1), crbr),
        "cr_in_crp_branch": m(CR.mean(axis=1), ~crbr),
        "ds_in_cr_branch": m(dS.mean(axis=1), crbr),
        "ds_in_crp_branch": m(dS.mean(axis=1), ~crbr),
        "s0_in_cr_branch": m(S0.mean(axis=1), crbr),
        "s0_in_crp_branch": m(S0.mean(axis=1), ~crbr),
        "unconditional_cr": float(CR.mean()),
        "unconditional_ds": float(dS.mean()),
        # mean of ratios vs ratio of means (they differ once S(0) and CR correlate)
        "ratio_of_means_cr": float((dS.mean()) / S0.mean()),
        "corr_s0_ds": float(np.corrcoef(S0.mean(axis=1), dS.mean(axis=1))[0, 1]),
        "corr_s0_cr": float(np.corrcoef(S0.mean(axis=1), CR.mean(axis=1))[0, 1]),
        "corr_cr_vd_generated": float(np.corrcoef(CR.ravel(), VD.ravel())[0, 1]),
        "rho_cr_vd_target": float(rho_cr_vd),
        "rho_cr_vd_residual_used": float(rho_res),
    }


# --------------------------------------------------------------------------
# driver
# --------------------------------------------------------------------------

RHOS = (0.0, 0.2, 0.5, 0.8)
RHOS_CONJ = (0.0, 0.3, 0.5, 0.7, 0.9)


def run_all(reps: int = 20000, reps_sweep: int = 8000, reps_min: int = 20000,
            sections: Iterable[str] = ("holm", "conj", "adaptive", "omega2")) -> Dict:
    S: Dict = {}
    sections = set(sections)
    if "all" in sections:
        sections = {"holm", "conj", "adaptive", "omega2"}

    if "holm" in sections:
        main = {}
        for rho in RHOS:
            row = {}
            for scen in ("none", "all", "one", "two"):
                row[scen] = holm_cell(rho, scen, 34, reps, tag=1)
            main[f"{rho}"] = row
        S["holm_main_n34"] = main
        sweep = {}
        for n in (34, 40, 44, 48, 52, 53, 56, 60):
            sweep[str(n)] = {f"{rho}": holm_cell(rho, "all", n, reps_sweep, tag=2)
                             for rho in (0.0, 0.2, 0.5)}
        S["holm_sweep"] = sweep

    if "conj" in sections:
        A, B, V35 = {}, {}, {}
        for n in (34, 41, 44, 48, 52, 56):
            A[str(n)] = {f"{rho}": conjunction_cell(rho, n, reps, tag=3) for rho in RHOS_CONJ}
            B[str(n)] = {f"{rho}": conjunction_cell(rho, n, reps, two_sided_ci=True, tag=4)
                         for rho in RHOS_CONJ}
            V35[str(n)] = {f"{rho}": conjunction_cell(rho, n, reps, delta_vd=0.35, tag=5)
                           for rho in RHOS_CONJ}
        S["conj_A"], S["conj_B"], S["conj_vd035"] = A, B, V35
        S["minn_conj_A"] = {f"{rho}": min_n_conj(rho, reps_min) for rho in (0.0, 0.3, 0.5, 0.7, 0.9)}
        S["minn_conj_A_vd035"] = {f"{rho}": min_n_conj(rho, reps_min, delta_vd=0.35)
                                  for rho in (0.0, 0.3, 0.5, 0.7, 0.9)}
        S["minn_conj_B"] = {f"{rho}": min_n_conj(rho, reps_min, two_sided_ci=True)
                            for rho in (0.0, 0.3, 0.5, 0.9)}

    if "adaptive" in sections:
        S["branch_prob"] = {
            p: adaptive_cell(mu0, sd0, 0.45, 20.0, reps=reps, tag=31)
            for p, (mu0, sd0) in {"40_12": (40.0, 12.0), "30_10": (30.0, 10.0),
                                  "45_12": (45.0, 12.0), "35_12": (35.0, 12.0)}.items()
        }
        grid = {}
        for rsc in (-0.5, -0.25, 0.0, 0.5):
            for rsv in (0.0, 0.3):
                grid[f"{rsc}|{rsv}"] = adaptive_cell(
                    40.0, 12.0, 0.30, 10.0, reps=reps, rho_s0_cr=rsc, rho_s0_vd=rsv, tag=32)
        S["typeI_grid"] = grid
        # Correlation regression (OMEGA3-012): the declared total corr(CR, VD)
        # must be the generated one, for null, positive and negative marginals,
        # and the theoretical matrix must be positive semidefinite.
        corr_cases = {
            "zero_marginals_rho0.5": (0.0, 0.0, 0.5),
            "zero_marginals_rho-0.3": (0.0, 0.0, -0.3),
            "pos_marginals_rho0.5": (0.5, 0.3, 0.5),
            "pos_marginals_rho-0.3": (0.5, 0.3, -0.3),
            "neg_cr_rho0.2": (-0.5, 0.3, 0.2),
            "neg_both_rho0.5": (-0.5, -0.3, 0.5),
        }
        S["adaptive_correlation"] = {}
        for label, (a, b, t) in corr_cases.items():
            c = adaptive_cell(40.0, 12.0, 0.45, 20.0, reps=reps,
                              rho_s0_cr=a, rho_s0_vd=b, rho_cr_vd=t, tag=40)
            S["adaptive_correlation"][label] = {
                k: c[k] for k in ("rho_cr_vd_target", "rho_cr_vd_residual_used",
                                  "corr_cr_vd_generated", "corr_s0_cr_generated",
                                  "corr_s0_vd_generated", "corr_matrix_theoretical",
                                  "corr_matrix_min_eigenvalue", "params")}
        S["globalnull"] = {
            "32_3": adaptive_cell(32.0, 3.0, 0.40, 25.0, reps=reps, tag=33),
            "25_2": adaptive_cell(25.0, 2.0, 0.55, 25.0, reps=reps, tag=34),
            "40_4": adaptive_cell(40.0, 4.0, 0.375, 30.0, reps=reps, tag=35),
        }
        # Keys are the published P(branch CR') values, passed directly.
        S["inferred_sd0"] = {
            "35_target_0.7339": infer_sd0(0.7339, 35.0),
            "45_target_0.5414": infer_sd0(0.5414, 45.0),
            "30_target_0.9992": infer_sd0(0.9992, 30.0),
            "40_target_0.8714": infer_sd0(0.8714, 40.0),
        }
        S["branch_prob_at_inferred"] = {
            "35_at_inferred_sd0": adaptive_cell(35.0, S["inferred_sd0"]["35_target_0.7339"], 0.45, 20.0,
                                                reps=reps, tag=36),
            "45_at_inferred_sd0": adaptive_cell(45.0, S["inferred_sd0"]["45_target_0.5414"], 0.45, 20.0,
                                                reps=reps, tag=37),
        }
        S["robustness_sd0"] = {
            str(sd0): adaptive_cell(32.0, sd0, 0.40, 25.0, reps=reps, tag=39)
            for sd0 in (1.0, 2.0, 3.0, 6.0, 12.0)
        }

    if "omega2" in sections:
        S["threshold_map"] = threshold_map([20, 25, 30, 32, 35, 40, 45, 50, 55, 60])
        S["bias"] = {
            "mu0_40_sd0_12": bias_cell(40.0, 12.0, 0.45, 20.0, reps=reps, tag=41),
            "mu0_40_sd0_12_rho-0.5": bias_cell(40.0, 12.0, 0.45, 20.0, reps=reps,
                                              rho_s0_cr=-0.5, tag=42),
        }
        # fixed-claim formulations: power at the planning values
        plan = {}
        for n in (34, 41, 48, 56, 64, 80, 120, 200):
            plan[str(n)] = formulation_cell(0.45, 40.0, 12.0, 20.0, n, reps, tag=43)
        S["formulations_plan"] = plan
        # error of the fixed claims under a true absolute clause violation
        err = {}
        for mu_cr in (0.30, 0.375, 0.45, 0.60, 1.00):
            err[f"{mu_cr}"] = formulation_cell(mu_cr, 40.0, 12.0, 20.0, 41, reps, tag=44)
        S["formulations_null"] = err
        # The minimum size is searched over every integer and with the
        # correlation propagated (OMEGA3-001).  The three formulations share the
        # planning correlation rho(CR, VD) = 0.5; fb_minn below reports both
        # correlations explicitly, each on its own stream.
        S["minn"] = {
            name: min_n_formulation(name, 0.45, 40.0, 12.0, 20.0, reps_min,
                                    n_hi=240, rho_cr_vd=0.5)
            for name in ("F_A_abs_vd", "F_B_rel_vd", "F_C_all3")
        }
        S["fb_minn"] = {
            "rho0.0": min_n_formulation("F_B_rel_vd", 0.45, 40.0, 12.0, 20.0,
                                        reps_min, rho_cr_vd=0.0),
            "rho0.5": min_n_formulation("F_B_rel_vd", 0.45, 40.0, 12.0, 20.0,
                                        reps_min, rho_cr_vd=0.5),
        }
        # Shape diagnostic of the ratio model: its generated correlations and the
        # analytic reason why E[CR] does not exist (D-25, OMEGA3-004).
        ratio_cell = formulation_cell(0.45, 40.0, 12.0, 20.0, 41, reps,
                                      model="ratio_of_normals", mu_ds=18.0,
                                      sd_ds=12.0, rho_ds_vd=0.5, tag=62)
        S["ratio_model_diagnostics"] = {
            "moments": ratio_moments_diagnostic(40.0, 12.0, 18.0, 12.0),
            "rho_ds_vd_requested": 0.5,
            "corr_ds_vd_generated": ratio_cell["corr_ds_vd"],
            "corr_cr_vd_generated": ratio_cell["corr_cr_vd"],
            "components": ratio_cell["components"],
            "status": "diagnostic only: shape, tails and sensitivity; no population "
                      "moment and no power of a test on a mean that does not exist",
        }
        # Error control of the fixed claims at their own boundary (mu_CR = 0.30 for
        # the relative clause; mu_dS = 15 for the absolute one), several path points.
        S["formulations_error"] = {
            "rel_boundary_0.30": formulation_cell(0.30, 40.0, 12.0, 20.0, 41, reps, tag=51),
            "abs_boundary_mu0_20_mucr_0.75": formulation_cell(0.75, 20.0, 0.5, 25.0, 41, reps, tag=52),
            "abs_boundary_mu0_28_mucr_0.53": formulation_cell(0.53, 28.0, 2.0, 25.0, 41, reps, tag=53),
            "both_boundary": formulation_cell(0.375, 40.0, 12.0, 20.0, 41, reps, tag=54),
            "vd_boundary": formulation_cell(0.45, 40.0, 12.0, 10.0, 41, reps, tag=55),
        }
        S["pilot"] = {
            "n_pilot_5": pilot_selection_cell(40.0, 12.0, 0.45, 20.0, 41, 5, reps, tag=45),
            "n_pilot_10": pilot_selection_cell(40.0, 12.0, 0.45, 20.0, 41, 10, reps, tag=46),
            "pilot_infeasible": pilot_selection_cell(40.0, 12.0, 1.00, 20.0, 41, 10, reps, tag=47),
        }
        S["split"] = {str(k): split_cell(0.45, 40.0, 12.0, 20.0, 41, k, reps, tag=48)
                      for k in (5, 10, 15)}
        # D: tightening the branch level.  Config chosen so the absolute clause is
        # FALSE (mu_dS = 0.75 * 20 = 15) while the CR branch is almost always taken,
        # which gives the selector's worst case its best chance to be selected.
        ALPHAS = (0.05, 0.01, 1e-3, 1e-4, 1e-5, 1e-6, 1e-7, 1e-8)
        # mu0 = 28 keeps the CR branch almost surely taken; mu_CR = 0.53 puts the
        # absolute clause at 14.8 <= 15, i.e. FALSE, while the CR test has power ~1.
        S["calibrated"] = {f"{a:g}": calibrated_selector(28.0, 2.0, 0.53, 25.0, 41, reps, a, tag=49)
                           for a in ALPHAS}
        # Same decision rule, legitimate configuration: mu_CR = 0.45 > 0.30 and
        # E[dS] = 18 > 15, so whichever branch is selected its claim is TRUE.
        # This is the power that a calibration must preserve (OMEGA2-REV-004).
        S["calibrated_legit"] = {f"{a:g}": calibrated_selector(40.0, 12.0, 0.45, 20.0, 41, reps, a, tag=50)
                                 for a in ALPHAS}

        # (9) Estimand comparison (OMEGA2-REV-001).  Same tag = same sample, so
        # mean-of-ratios and ratio-of-means are compared on identical draws.
        S["estimand"] = {
            "plan_mean_ratios_normal_model": formulation_cell(
                0.45, 40.0, 12.0, 20.0, 41, reps, estimand="mean_ratios", tag=61),
            "plan_ratio_of_means_normal_model": formulation_cell(
                0.45, 40.0, 12.0, 20.0, 41, reps, estimand="ratio_of_means", tag=61),
            # The diagnostic model states corr(dS, VD); it cannot state corr(CR, VD).
            "plan_mean_ratios_ratio_model": formulation_cell(
                0.45, 40.0, 12.0, 20.0, 41, reps, model="ratio_of_normals", mu_ds=18.0,
                sd_ds=12.0, rho_ds_vd=0.5, estimand="mean_ratios", tag=62),
            "plan_ratio_of_means_ratio_model": formulation_cell(
                0.45, 40.0, 12.0, 20.0, 41, reps, model="ratio_of_normals", mu_ds=18.0,
                sd_ds=12.0, rho_ds_vd=0.5, estimand="ratio_of_means", tag=62),
            # boundary cells: the null of each estimand is true in its own units
            "rel_boundary_mean_ratios": formulation_cell(
                0.30, 40.0, 12.0, 20.0, 41, reps, estimand="mean_ratios", tag=63),
            "rel_boundary_ratio_of_means": formulation_cell(
                0.30, 40.0, 12.0, 20.0, 41, reps, estimand="ratio_of_means", tag=63),
            "abs_boundary_both": formulation_cell(
                0.375, 40.0, 12.0, 20.0, 41, reps, tag=64),
        }

        # (10) Measurement error of S(0): five measurements with SD 3 points
        # (OMEGA2-REV-005).  It enters dS only; the relative clause uses CR, the
        # VD clause uses neither, so the two clauses must react differently.
        # Both branches share the SAME tag, hence the same base stream: the
        # measurement noise has its own stream, so the pair is exactly paired and
        # the relative clause is bit-identical (OMEGA3-006).
        S["measure_error"] = {}
        for label, (mu_cr, n) in {"n41": (0.45, 41), "n126": (0.45, 126)}.items():
            S["measure_error"][f"{label}_measure0"] = formulation_cell(
                mu_cr, 40.0, 12.0, 20.0, n, reps, measure_sd=0.0, tag=65)
            S["measure_error"][f"{label}_measure3"] = formulation_cell(
                mu_cr, 40.0, 12.0, 20.0, n, reps, measure_sd=MEASURE_SD, tag=65)
        # Effect of measurement error on the absolute clause at its own boundary.
        S["measure_error_boundary"] = {
            "abs_boundary_measure0": formulation_cell(0.375, 40.0, 12.0, 20.0, 41, reps,
                                                     measure_sd=0.0, tag=67),
            "abs_boundary_measure3": formulation_cell(0.375, 40.0, 12.0, 20.0, 41, reps,
                                                     measure_sd=MEASURE_SD, tag=67),
        }

        # (11) Sensitivity of F-B (OMEGA2-REV-006): one factor at a time around
        # the planning point, plus two joint cases.  Fewer replicates than the
        # main cells: these are sensitivity bands, not published point estimates.
        rs2 = max(4000, reps_sweep)
        S["fb_sensitivity"] = {
            "rho_cr_vd": {f"{r}": formulation_cell(0.45, 40.0, 12.0, 20.0, 41, rs2,
                                                  rho_cr_vd=r, tag=71)
                          for r in (0.0, 0.2, 0.5, 0.7)},
            "sd_cr": {f"{s}": formulation_cell(0.45, 40.0, 12.0, 20.0, 41, rs2,
                                               sd_cr=s, tag=72)
                      for s in (0.20, 0.25, 0.30, 0.35)},
            "sd_vd": {f"{s}": formulation_cell(0.45, 40.0, 12.0, 20.0, 41, rs2,
                                               sd_vd=s, tag=73)
                      for s in (12.0, 20.0, 28.0)},
            "mu_cr": {f"{m}": formulation_cell(m, 40.0, 12.0, 20.0, 41, rs2, tag=74)
                      for m in (0.375, 0.40, 0.45, 0.50)},
            "mu_vd": {f"{m}": formulation_cell(0.45, 40.0, 12.0, m, 41, rs2, tag=75)
                      for m in (15.0, 20.0, 25.0)},
            "joint_pessimistic": {
                "rho0_sdcr035": formulation_cell(0.45, 40.0, 12.0, 20.0, 41, rs2,
                                                 sd_cr=0.35, rho_cr_vd=0.0, tag=76),
                "rho0_sdvd28_mucr04": formulation_cell(0.40, 40.0, 12.0, 18.0, 41, rs2,
                                                       sd_vd=28.0, rho_cr_vd=0.0, tag=77),
            },
        }

    return S


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--sections", default="holm,conj,adaptive,omega2")
    ap.add_argument("--reps", type=int, default=20000)
    ap.add_argument("--reps-sweep", type=int, default=8000)
    ap.add_argument("--reps-min", type=int, default=20000)
    ap.add_argument("--quick", action="store_true", help="2000 replicates per cell")
    ap.add_argument("--out", default="results/omega2_results.json")
    ap.add_argument("--print", action="store_true")
    a = ap.parse_args(argv)
    reps, rs, rm = (2000, 1000, 1000) if a.quick else (a.reps, a.reps_sweep, a.reps_min)
    S = run_all(reps, rs, rm, a.sections.split(","))
    import hashlib
    import os
    S["_meta"] = {
        "master_seed": MASTER_SEED,
        "generator": "numpy.random.PCG64 via SeedSequence([MASTER_SEED, *cell])",
        "python": sys.version.split()[0],
        "numpy": np.__version__,
        "scipy": stats.__name__ and __import__("scipy").__version__,
        "platform": platform.platform(),
        "reps": reps, "reps_sweep": rs, "reps_min": rm,
        "wilson_z": Z95, "alpha": ALPHA,
        "sections": sorted(a.sections.split(",")),
        "streams": {"base": "rng(4, tag, model, n, rho, mu_cr, mu0, mu_vd, sd_cr)",
                    "measurement_error": "rng(4, 'meas', tag, n, mu0)"},
        "zero_variance_convention": (
            "one-sided: mean>margin -> p=0, mean<=margin -> p=1; "
            "two-sided: mean!=0 -> p=0, mean==0 -> p=1"),
        "cell_schema_version": CELL_SCHEMA_VERSION,
        "cell_fields": list(CELL_FIELDS),
        "zero_denominator_convention": (
            "n = 0 -> p = null, status = undefined_no_observations, "
            "wilson = [0, 1] with wilson_informative = false; no proportion is "
            "estimated and the counts are kept unchanged (OMEGA3-013)"),
        "moment_conventions": {
            "normal_ratio": "population moments exist (normal CR)",
            "ratio_of_normals": "sample statistics only; E[CR] and Var[CR] do not exist",
            "s0_floor": "selection rule, not a truncation of the S(0) distribution (D-18)"},
        "script_sha256": hashlib.sha256(
            open(os.path.abspath(__file__), "rb").read()).hexdigest(),
    }
    # The `trace` of every minimum-size search is keyed by integer n.  JSON
    # writes those keys as strings, and `sort_keys` orders integer and string
    # keys differently, so a hash taken from the in-memory object would not be
    # recomputable from the file.  Normalising every key to `str` before hashing
    # and writing makes `results_body_sha256` verifiable with `json.load` by any
    # third party (the defect was found in the OMEGA-3 reproducibility audit).
    def _str_keys(obj):
        if isinstance(obj, dict):
            return {str(k): _str_keys(v) for k, v in obj.items()}
        if isinstance(obj, list):
            return [_str_keys(v) for v in obj]
        return obj

    S = _str_keys(S)
    body = json.dumps(S, indent=1, sort_keys=True)
    S["_meta"]["results_body_sha256"] = hashlib.sha256(body.encode("utf-8")).hexdigest()
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as fh:
        json.dump(S, fh, indent=1, sort_keys=True)
    print(f"wrote {a.out}")
    print(f"script_sha256  {S['_meta']['script_sha256']}")
    print(f"results_sha256 {S['_meta']['results_body_sha256']}")
    if a.print:
        print(json.dumps(S, indent=1, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
