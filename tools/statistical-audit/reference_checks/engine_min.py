#!/usr/bin/env python3
"""An independent re-derivation of the fixed-claim minimum sizes.

Nothing here imports `omega_sim.py`.  The model is re-derived from the planning
documents (`HYPOTHESIS_MATRIX` §2.3, `OMEGA2_STATISTICAL_VALIDITY` §4.5/§11.3),
not copied from the engine:

    S0_i ~ N(40, 12^2)        latent baseline of seed i
    CR_i ~ N(0.45, 0.30^2)    relative cognitive reserve
    VD_i ~ N(20, 20^2)        verbal degradation
    corr(CR_i, VD_i) = rho    the declared planning correlation
    dS_i = CR_i * S0_i        absolute gain

and the three fixed claims are the intersection-union tests:

    rel   E[CR] > 0.30        one-sided paired t on the CR_i
    abs   E[dS] > 15          one-sided paired t on the dS_i
    vd    E[VD] > 10          one-sided paired t on the VD_i

each at alpha = 0.05, with a formulation rejecting only when every one of its
clauses rejects.  The power at size n is the fraction of campaigns that reject;
the *point* minimum is the first n whose point estimate reaches 0.80, and the
Wilson minimum is a different number (the first n whose lower confidence bound
does).  Only the point minimum is re-derived here.

Route differences from the engine, each one a place where a misreading of the
model would show up as a disagreement:

  * the correlated pair is built from its Cholesky factor on two independent
    standard-normal matrices, `VD = rho*CR + sqrt(1-rho^2)*W`, instead of the
    engine's three named factors W1, W2 and the residual inversion of the
    adaptive branch.  The declared `corr(CR, VD)` is the same magnitude on a
    different construction, so agreement is not agreement between two copies;
  * the one-sided t tail comes from the exact relation between the Student t and
    the incomplete beta function, `P(T > t) = 1/2 I_{df/(df+t^2)}(df/2, 1/2)`,
    computed with `scipy.special.betainc`, not from `scipy.stats.t.sf`;
  * the sample mean and the unbiased variance are computed by an explicit
    two-pass loop and the linear map is evaluated without the engine's named
    streams, so the random numbers are unrelated to the engine's;
  * every size gets its own `SeedSequence`, and the replicate count is
    independent of the engine's, so the comparison of two power curves is a
    comparison of two Monte Carlo estimates with their own errors.

Why a window and not the whole trace.  The published minimum is a property of a
Monte Carlo estimate, not of a closed form: at the planning values the power
curve crosses 0.80 between two adjacent sizes whose estimates differ by less
than the resolution of 20 000 replicates.  Re-running the whole integer trace
would cost minutes and would still not resolve the crossing to a single integer,
so this module recomputes the neighbourhood of the published minimum (the sizes
around it) and compares the two estimates within their combined Monte Carlo
standard error.  What that establishes is stated in `checks.py`: the recorded
minimum is the crossing of an independently generated power curve, to within one
observation of the resolution.  What it does not establish is that the *whole*
trace would reproduce, which is why `REF-ENGINE-MIN` stays pending.

Usage (from `tools/statistical-audit`):

    python reference_checks/engine_min.py --json results/omega2_results.json
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np
from scipy import special

# Planning values, read from the documents rather than from the engine.
MU0, SD0 = 40.0, 12.0
MU_CR, SD_CR = 0.45, 0.30
MU_VD, SD_VD = 20.0, 20.0
MARGIN_REL, MARGIN_ABS, MARGIN_VD = 0.30, 15.0, 10.0
ALPHA = 0.05
TARGET = 0.80

HERE = os.path.dirname(os.path.abspath(__file__))

# Own seed and own replicate count: the comparison is between two estimates.
SEED = 20261130
REPS = 40000
CHUNK = 5000

# The formulations of OMEGA2 §4.5, as the clauses they require.
CLAIMS = {
    "F_A_abs_vd": ("abs", "vd"),
    "F_B_rel_vd": ("rel", "vd"),
    "F_C_all3": ("rel", "abs", "vd"),
}


def t_sf_betainc(t: np.ndarray, df: int) -> np.ndarray:
    """P(T > t) for a Student t with `df` degrees of freedom.

    For T ~ t_df, T^2 has an F(1, df) distribution, so

        P(|T| > t) = I_{df/(df+t^2)}(df/2, 1/2)

    and the one-sided tail is half of it.  Written with `special.betainc`, which
    is neither `scipy.stats.t.sf` nor a quadrature loop.
    """
    x = df / (df + t * t)
    half = 0.5 * special.betainc(0.5 * df, 0.5, x)
    return np.where(t >= 0.0, half, 1.0 - half)


def one_sided_t(x: np.ndarray, margin: float) -> np.ndarray:
    """p-value of mean(x) > margin, rows independent, two-pass variance."""
    n = x.shape[1]
    mean = x.mean(axis=1)
    dev = x - mean[:, None]
    var = (dev * dev).sum(axis=1) / (n - 1)
    sd = np.sqrt(var)
    with np.errstate(divide="ignore", invalid="ignore"):
        t = (mean - margin) / (sd / math.sqrt(n))
    # A column of identical values has no variance; that event has measure zero
    # for these continuous models, but the convention is stated rather than
    # left to a 0/0: p = 0 above the margin, 1 at or below it.
    p = t_sf_betainc(np.where(np.isfinite(t), t, 0.0), n - 1)
    zero = sd == 0.0
    if zero.any():
        p = np.where(zero, np.where(mean > margin, 0.0, 1.0), p)
    return p


def draw(n: int, rho: float, m: int, rng: np.random.Generator) -> Dict[str, np.ndarray]:
    """One block of `m` campaigns of size `n` under the declared model."""
    z0 = rng.standard_normal((m, n))
    z1 = rng.standard_normal((m, n))
    w = rng.standard_normal((m, n))
    s0 = MU0 + SD0 * z0
    cr = MU_CR + SD_CR * z1
    vd = MU_VD + SD_VD * (rho * z1 + math.sqrt(max(0.0, 1.0 - rho * rho)) * w)
    return {"S0": s0, "CR": cr, "VD": vd, "dS": cr * s0}


def power(formulation: str, rho: float, n: int, reps: int = REPS,
          seed: int = SEED) -> Dict[str, float]:
    """Independent estimate of the rejection probability of `formulation` at n.

    Returned with its Monte Carlo standard error, which is what any comparison
    with the engine has to use: two estimates of a probability near 0.80 at
    20 000 replicates differ by about 0.003 even when both are right.
    """
    conds = CLAIMS[formulation]
    rng = np.random.Generator(np.random.PCG64(
        np.random.SeedSequence([seed, n, int(round(rho * 1000)),
                                len(conds), sum(ord(c) for c in formulation)])))
    rejects = 0
    done = 0
    while done < reps:
        m = min(CHUNK, reps - done)
        s = draw(n, rho, m, rng)
        p = {"rel": one_sided_t(s["CR"], MARGIN_REL),
             "abs": one_sided_t(s["dS"], MARGIN_ABS),
             "vd": one_sided_t(s["VD"], MARGIN_VD)}
        ok = np.ones(m, dtype=bool)
        for c in conds:
            ok &= p[c] <= ALPHA
        rejects += int(ok.sum())
        done += m
    estimate = rejects / reps
    se = math.sqrt(max(estimate * (1.0 - estimate), 1e-12) / reps)
    return {"n": n, "k": rejects, "reps": reps, "power": estimate, "se": se}


def minimum_window(formulation: str, rho: float, point: int, half: int = 2,
                   reps: int = REPS) -> Dict[str, object]:
    """Power of `formulation` on the sizes `point-half .. point+half`.

    `crossing` is the first size *of that window* whose independent estimate
    reaches the target; it is not a global minimum and it is not compared with
    the Wilson size.
    """
    ns = list(range(point - half, point + half + 1))
    rows = {n: power(formulation, rho, n, reps) for n in ns}
    crossing: Optional[int] = None
    for n in ns:
        if rows[n]["power"] >= TARGET:
            crossing = n
            break
    return {"rows": rows, "ns": ns, "crossing": crossing, "half": half}


# (block, key, formulation, rho)
SEARCHES: Tuple[Tuple[str, str, str, float], ...] = (
    ("minn", "F_A_abs_vd", "F_A_abs_vd", 0.5),
    ("fb_minn", "rho0.5", "F_B_rel_vd", 0.5),
    ("fb_minn", "rho0.0", "F_B_rel_vd", 0.0),
    ("minn", "F_C_all3", "F_C_all3", 0.5),
)

# Behaviour of the recorded numbers, not of the model: the two sides of the
# comparison are 20 000 and 40 000 replicates, so a difference of four combined
# standard errors is 99.99 % of the noise and still far below the granularity of
# the published power curve.
Z_LIMIT = 4.0


def compare_recorded(data: Dict[str, object], half: int = 2, reps: int = REPS
                     ) -> Tuple[List[str], List[str]]:
    """Compare every recorded minimum with the independent curve.

    Returns (problems, lines).  `problems` is empty when the recorded minimum is
    the crossing of the independent curve to within one size and every point of
    the window agrees within four combined standard errors.
    """
    problems: List[str] = []
    lines: List[str] = []
    for block, key, formulation, rho in SEARCHES:
        entry = (data.get(block) or {}).get(key)
        if not isinstance(entry, dict) or not isinstance(entry.get("point"), int):
            problems.append(f"{block}/{key}: no recorded point estimate")
            continue
        point = int(entry["point"])
        trace = entry.get("trace") or {}
        window = minimum_window(formulation, rho, point, half, reps)
        rows = window["rows"]
        if point not in rows:
            problems.append(f"{block}/{key}: the window does not contain {point}")
            continue

        # 1. every size of the window agrees within the combined Monte Carlo error
        worst_z, worst_n = 0.0, point
        for n in window["ns"]:
            cell = trace.get(str(n))
            if not isinstance(cell, dict) or cell.get("p") is None:
                problems.append(f"{block}/{key}: the trace has no estimate at n={n}")
                continue
            engine_p = float(cell["p"])
            engine_se = math.sqrt(max(engine_p * (1.0 - engine_p), 1e-12) / int(cell["n"]))
            combined = math.hypot(engine_se, rows[n]["se"])
            z = abs(engine_p - rows[n]["power"]) / combined if combined else 0.0
            if z > worst_z:
                worst_z, worst_n = z, n
        if worst_z > Z_LIMIT:
            problems.append(f"{block}/{key}: largest disagreement is {worst_z:.2f} "
                            f"combined SE at n={worst_n} (> {Z_LIMIT:g})")

        # 2. the recorded point is the crossing of the independent curve, to one size
        crossing = window["crossing"]
        if crossing is None:
            problems.append(f"{block}/{key}: the independent curve does not reach "
                            f"{TARGET} within +-{half} of {point}")
        elif abs(crossing - point) > 1:
            problems.append(f"{block}/{key}: independent crossing {crossing} is more "
                            f"than one size from the recorded {point}")

        # 3. the point minimum is not the Wilson minimum: at the point the lower
        #    confidence bound is still below the target, and the recorded Wilson
        #    size is the first n whose bound is not.
        cell = trace.get(str(point))
        if not isinstance(cell, dict) or "p" not in cell:
            problems.append(f"{block}/{key}: the trace has no cell at the recorded "
                            f"point {point}")
            continue
        wilson = cell.get("wilson") or [0.0, 0.0]
        if not (isinstance(wilson[0], (int, float)) and wilson[0] < TARGET):
            problems.append(f"{block}/{key}: the point estimate at n={point} also has "
                            f"a lower bound >= {TARGET}, so the two minima are confused")
        wilson_n = entry.get("wilson_lower")
        if isinstance(wilson_n, int):
            bound = (trace.get(str(wilson_n)) or {}).get("wilson") or [0.0, 0.0]
            if not (isinstance(bound[0], (int, float)) and bound[0] >= TARGET):
                problems.append(f"{block}/{key}: the recorded Wilson size {wilson_n} "
                                "does not carry a lower bound at the target")

        lines.append(
            f"{block}/{key} (rho={rho}): point {point}, engine {float(cell['p']):.4f}, "
            f"independent {rows[point]['power']:.4f} +- {rows[point]['se']:.4f}, "
            f"crossing {crossing}, worst disagreement {worst_z:.2f} combined SE, "
            f"Wilson size {wilson_n}")
    return problems, lines


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--json", default=os.path.join(os.path.dirname(HERE), "results",
                                                   "omega2_results.json"))
    a = ap.parse_args(argv)
    with open(a.json, encoding="utf-8") as fh:
        data = json.load(fh)
    problems, lines = compare_recorded(data)
    for line in lines:
        print("ok    " + line)
    for problem in problems:
        print("FAIL  " + problem)
    print(f"\n{len(SEARCHES)} recorded minima; {len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
