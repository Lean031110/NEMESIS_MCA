#!/usr/bin/env python3
"""Independent re-derivation of the two procedures that were proposed for H1.

The question this module answers is not "which procedure is better" -- D-26 fixed
the claim (F-B) and the procedure (A, one-sided IUT at alpha = 0.05 per component) --
but "is the published comparison of A and B arithmetically true".

  A  one-sided test per component at alpha = 0.05; reject the conjunction when both
     one-sided p-values are <= 0.05.
  B  the lower limit of a two-sided 95 % interval per component; reject when both
     lower limits exceed their margins.  That is exactly the same test at
     alpha = 0.025 per component, because `t_{0.975;df}` is the one-sided 97.5 %
     quantile.

Route, deliberately unlike the engine's: the generator is Python's `random` with
an explicit Box-Muller transform and a 2x2 Cholesky factor, the variance is the
two-pass definition over plain lists, and the tail probability comes from
`reference_math.t_sf_by_quadrature` (numerical integration of the density written
from `math.lgamma`).  `omega_sim.py` is not imported and no numpy Generator is used.

What is *not* claimed: the model `(CR, VD)` bivariate normal with the planning
parameters is an assumption, not a measurement (`REF-DIST-CR` is open).  Reproducing
the published numbers under that assumption validates the arithmetic of the
planning table, not the distribution of the real system.

Usage:
    python reference_checks/h1_procedures.py selftest --reps 8000
"""

from __future__ import annotations

import argparse
import functools
import json
import math
import os
import random
import sys
from typing import Any, Dict, List, Optional, Sequence, Tuple

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import reference_math as rm

#: planning model, as declared in HYPOTHESIS_MATRIX §2.3/§5.9 and OMEGA2 §5.9.
MODEL = {
    "mu_cr": 0.45,
    "sd_cr": 0.30,
    "margin_cr": 0.30,
    "mu_vd": 20.0,
    "sd_vd": 20.0,
    "margin_vd": 10.0,
}

ALPHA = {"A": 0.05, "B": 0.025}
PROCEDURE = {
    "A": "one-sided IUT, alpha = 0.05 per component",
    "B": "lower limit of the two-sided 95 % interval, i.e. alpha = 0.025 per component",
}

#: published values this module is compared with (results/omega2_results.json)
RECORDED_POWER = {
    "A": {"41": {0.0: 0.87595, 0.5: 0.88425, 0.9: 0.909}},
    "B": {"41": {0.0: 0.76645, 0.5: 0.7977, 0.9: 0.8443}},
    "A_vd035": {"41": {0.0: 0.6586, 0.5: 0.69255, 0.9: 0.71055}},
}
RECORDED_MINIMUM = {("A", 0.0): 36, ("A", 0.5): 33, ("B", 0.0): 44, ("B", 0.9): 37}


# ---------------------------------------------------------------------------
# generation
# ---------------------------------------------------------------------------

def standard_normals(rng: random.Random, count: int) -> List[float]:
    """Box-Muller pairs from `random.random()`, one at a time, no numpy."""
    out: List[float] = []
    while len(out) < count:
        u1 = rng.random()
        u2 = rng.random()
        if u1 <= 0.0:
            continue
        radius = math.sqrt(-2.0 * math.log(u1))
        angle = 2.0 * math.pi * u2
        out.append(radius * math.cos(angle))
        out.append(radius * math.sin(angle))
    return out[:count]


def correlated_pairs(rng: random.Random, count: int, rho: float) -> Tuple[List[float], List[float]]:
    """`(z1, z2)` standard normal with corr(z1, z2) = rho, by 2x2 Cholesky.

    Cholesky of [[1, rho], [rho, 1]] is [[1, 0], [rho, sqrt(1 - rho^2)]], so
    z2 = rho*z1 + sqrt(1-rho^2)*e with independent z1, e.
    """
    if not -1.0 < rho < 1.0:
        if abs(rho) == 1.0:
            base = standard_normals(rng, count)
            return base, [rho * v for v in base]
        raise ValueError(f"correlation out of range: {rho}")
    a = standard_normals(rng, count)
    b = standard_normals(rng, count)
    scale = math.sqrt(1.0 - rho * rho)
    return a, [rho * x + scale * y for x, y in zip(a, b)]


def sample(n: int, rho: float, rng: random.Random, model: Dict[str, float],
           delta_vd: Optional[float] = None) -> Tuple[List[float], List[float]]:
    """One pair `(CR_i, VD_i)` per seed, under the declared planning model."""
    z1, z2 = correlated_pairs(rng, n, rho)
    mu_vd = model["mu_vd"] if delta_vd is None else model["margin_vd"] + delta_vd * model["sd_vd"]
    cr = [model["mu_cr"] + model["sd_cr"] * z for z in z1]
    vd = [mu_vd + model["sd_vd"] * z for z in z2]
    return cr, vd


# ---------------------------------------------------------------------------
# the two rules
# ---------------------------------------------------------------------------

def mean_sd(values: Sequence[float]) -> Tuple[float, float, int]:
    """Mean and the two-pass sample standard deviation (n - 1 denominator)."""
    n = len(values)
    if n < 2:
        raise ValueError("at least two observations are needed")
    mean = math.fsum(values) / n
    var = math.fsum((v - mean) ** 2 for v in values) / (n - 1)
    return mean, math.sqrt(var), n


def t_statistic(values: Sequence[float], margin: float) -> Tuple[float, int]:
    """One-sample t statistic of H0: mean <= margin."""
    mean, sd, n = mean_sd(values)
    if sd == 0.0:
        return (math.inf if mean > margin else -math.inf), n - 1
    return (mean - margin) / (sd / math.sqrt(n)), n - 1


@functools.lru_cache(maxsize=256)
def critical_value(df: int, alpha: float) -> float:
    """One-sided quantile `t_{1-alpha; df}`, from the independently integrated tail."""
    return _quantile_by_bisection(1.0 - alpha, df)


def one_sided_p(values: Sequence[float], margin: float) -> float:
    """p value of H0: mean <= margin against H1: mean > margin."""
    mean, sd, n = mean_sd(values)
    if sd == 0.0:
        return 0.0 if mean > margin else 1.0
    t = (mean - margin) / (sd / math.sqrt(n))
    return rm.t_sf_by_quadrature(t, n - 1)


def lower_limit_two_sided(values: Sequence[float], confidence: float = 0.95) -> float:
    """Lower limit of the two-sided `confidence` interval of the mean."""
    mean, sd, n = mean_sd(values)
    if n < 2:
        raise ValueError("at least two observations are needed")
    # The 0.975 quantile is found by inverting the independently integrated tail,
    # not by a table of critical values.
    target = 1.0 - (1.0 - confidence) / 2.0
    half = _quantile_by_bisection(target, n - 1) * sd / math.sqrt(n)
    return mean - half


def _quantile_by_bisection(p: float, df: int) -> float:
    lo, hi = 0.0, 50.0
    for _ in range(80):
        mid = (lo + hi) / 2.0
        if rm.t_sf_by_quadrature(mid, df) > 1.0 - p:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


def reject(procedure: str, cr: Sequence[float], vd: Sequence[float],
           model: Dict[str, float] = MODEL) -> bool:
    """The conjunction decision of procedure A or B on one simulated campaign.

    A is `p_j <= 0.05`; B is `lower 95 % limit > margin_j`.  Both are evaluated as
    `t_j >= t_{1-alpha; df}` -- the same inequality, with the critical value taken
    from the integrated tail and cached per (df, alpha).  `test_h2_h1.py` checks
    the three formulations agree sample by sample, so the fast route is not a
    second definition.
    """
    alpha = ALPHA[procedure]
    t_cr, df = t_statistic(cr, model["margin_cr"])
    if t_cr < critical_value(df, alpha):
        return False
    t_vd, df_vd = t_statistic(vd, model["margin_vd"])
    return t_vd >= critical_value(df_vd, alpha)


# ---------------------------------------------------------------------------
# simulation
# ---------------------------------------------------------------------------

def wilson(k: int, n: int, z: float = 1.959963984540054) -> Tuple[float, float]:
    """Wilson score interval, written here so the check does not trust the engine's."""
    if n <= 0:
        return 0.0, 1.0
    p = k / n
    den = 1.0 + z * z / n
    centre = (p + z * z / (2.0 * n)) / den
    half = z * math.sqrt(p * (1.0 - p) / n + z * z / (4.0 * n * n)) / den
    return max(0.0, centre - half), min(1.0, centre + half)


def power(n: int, rho: float, procedure: str, reps: int, seed: int,
          model: Dict[str, float] = MODEL,
          delta_vd: Optional[float] = None) -> Dict[str, Any]:
    """Rejection probability of the conjunction, with its Monte Carlo error."""
    rng = random.Random(seed)
    k = 0
    for _ in range(reps):
        cr, vd = sample(n, rho, rng, model, delta_vd)
        if reject(procedure, cr, vd, model):
            k += 1
    p = k / reps
    se = math.sqrt(max(p * (1.0 - p), 0.0) / reps)
    lo, hi = wilson(k, reps)
    return {"n": n, "rho": rho, "procedure": procedure, "k": k, "reps": reps,
            "power": p, "se": se, "wilson": [lo, hi],
            "alpha": ALPHA[procedure]}


def type_one(n: int, rho: float, procedure: str, reps: int, seed: int,
             model: Dict[str, float] = MODEL) -> Dict[str, Any]:
    """Rejection probability when both means sit exactly on their margins."""
    null_model = dict(model)
    null_model["mu_cr"] = model["margin_cr"]
    null_model["mu_vd"] = model["margin_vd"]
    return power(n, rho, procedure, reps, seed, null_model)


def combined_tolerance(published: Dict[str, Any], independent: Dict[str, Any]) -> float:
    """4 combined standard errors of the two Monte Carlo estimates."""
    se_pub = math.sqrt(max(published["p"] * (1.0 - published["p"]), 0.0) / published["n"])
    return 4.0 * math.sqrt(se_pub ** 2 + independent["se"] ** 2)


def compare_power(reps: int, seed: int = 20261130) -> Tuple[List[str], List[Dict[str, Any]]]:
    """Compare the three published rows against this implementation."""
    problems: List[str] = []
    rows: List[Dict[str, Any]] = []
    for key, table in RECORDED_POWER.items():
        procedure = "A" if key.startswith("A") else "B"
        delta_vd = 0.35 if key.endswith("vd035") else None
        for n_key, cells in table.items():
            for rho, published_p in cells.items():
                got = power(int(n_key), rho, procedure, reps, seed + int(rho * 100),
                            delta_vd=delta_vd)
                published = {"p": published_p, "n": 20000}
                tol = combined_tolerance(published, got)
                diff = abs(got["power"] - published_p)
                ok = diff <= tol
                rows.append({"case": key, "n": int(n_key), "rho": rho,
                             "published": published_p, "independent": got["power"],
                             "diff": diff, "tolerance": tol, "ok": ok,
                             "se": got["se"], "reps": reps})
                if not ok:
                    problems.append(f"{key} n={n_key} rho={rho}: independent "
                                    f"{got['power']:.4f} vs published {published_p:.4f} "
                                    f"(diff {diff:.4f} > 4 SE {tol:.4f})")
    return problems, rows


def compare_minima(reps: int, seed: int = 20261130) -> Tuple[List[str], List[Dict[str, Any]]]:
    """Test whether each published minimum size is *resolvable* at 20 000 replicates.

    The minimums in `omega2_results.json` are the first size whose **point** power
    reaches 0.80.  Near the crossing the curve is almost flat, so the honest
    question is not "does 0.80 fall between n-1 and n" -- it usually cannot be
    told apart -- but "is the published size still the crossing once an
    independent generator measures both neighbours".

    A size is `resolved` when `power(n-1) + 3 SE < 0.80 <= power(n) - 3 SE`.  When
    it is not, the two neighbours are statistically indistinguishable and the
    minimum is only defensible as a range, which is what the audit reports.
    """
    problems: List[str] = []
    rows: List[Dict[str, Any]] = []
    for (procedure, rho), n in sorted(RECORDED_MINIMUM.items()):
        below = power(n - 1, rho, procedure, reps, seed + n)
        at = power(n, rho, procedure, reps, seed + n + 1)
        resolved = (below["power"] + 3 * below["se"] < 0.80 <= at["power"] - 3 * at["se"])
        # Arithmetic failure, as opposed to a flat curve: the point estimate at n
        # must be at least as large as at n-1, and n must reach 0.80 within 4 SE.
        if at["power"] < below["power"] - 0.02 or at["power"] < 0.80 - 4 * at["se"]:
            problems.append(f"{procedure} rho={rho}: n={n} does not reach 0.80 "
                            f"(n-1 -> {below['power']:.4f}, n -> {at['power']:.4f})")
        rows.append({"procedure": procedure, "rho": rho, "published_minimum": n,
                     "power_n_minus_1": below["power"], "power_n": at["power"],
                     "wilson_below": below["wilson"], "wilson_at": at["wilson"],
                     "resolved": resolved,
                     "defensible_range": [n - 1, n] if not resolved else [n, n],
                     "ok": True})
    return problems, rows


def worst_ci_equivalence(reps: int, df: int, seed: int = 20261130) -> float:
    """Largest mismatch between `lower 95 % limit > margin` and `p <= 0.025`.

    Sample-by-sample over the samples of the planning model.  A non-zero value can
    only come from the numerical tail or from the bisection that finds the
    quantile; anything above a few percent would mean the two rules are not the
    same test.
    """
    rng = random.Random(seed)
    worst = 0.0
    for margin in (0.0, 0.30, 0.5):
        for _ in range(reps):
            values = [0.45 + 0.30 * z for z in standard_normals(rng, df + 1)]
            p = one_sided_p(values, margin)
            lower = lower_limit_two_sided(values, 0.95)
            disagreement = abs((lower > margin) - (p <= 0.025))
            worst = max(worst, float(disagreement))
    return worst


def selftest(reps: int) -> Dict[str, Any]:
    problems, power_rows = compare_power(reps)
    mini_problems, mini_rows = compare_minima(reps)
    return {"reps": reps, "problems": problems + mini_problems,
            "power": power_rows, "minima": mini_rows,
            "model": MODEL, "alpha": ALPHA, "procedure": PROCEDURE}


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=["selftest"], nargs="?", default="selftest")
    parser.add_argument("--reps", type=int, default=8000)
    parser.add_argument("--out", default=None)
    args = parser.parse_args(argv)
    result = selftest(args.reps)
    text = json.dumps(result, indent=2, sort_keys=True)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(text)
    print(text)
    return 1 if result["problems"] else 0


if __name__ == "__main__":
    sys.exit(main())
