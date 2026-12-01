#!/usr/bin/env python3
"""An independent re-derivation of the complete minimum-size traces.

Nothing here imports `omega_sim.py`.  The model is re-derived from the planning
documents (`HYPOTHESIS_MATRIX` §2.3, `OMEGA2_STATISTICAL_VALIDITY` §4.5/§11.3),
not copied from the engine:

    S0_i ~ N(40, 12^2)        latent baseline of seed i
    CR_i ~ N(0.45, 0.30^2)    relative cognitive reserve
    VD_i ~ N(20, 20^2)        verbal degradation
    corr(CR_i, VD_i) = rho    the declared planning correlation
    dS_i = CR_i * S0_i        absolute gain

and the claims are the intersection-union tests of `OMEGA2` §4.5:

    rel   E[CR] > 0.30        one-sided paired t on the CR_i
    abs   E[dS] > 15          one-sided paired t on the dS_i
    vd    E[VD] > 10          one-sided paired t on the VD_i

each at alpha = 0.05, a formulation rejecting only when every one of its clauses
rejects.  The power at size n is the fraction of campaigns that reject.

What this module establishes, and what it does not
--------------------------------------------------
It re-simulates **every integer size** of every minimum search that the recorded
results declare, `n_lo .. n_hi` included, with no window and no gap, and reports
for each size the number of rejections, the number of replicates, the estimated
power, its Monte Carlo standard error, its Wilson interval and the difference
from the engine's recorded estimate.  From those rows it derives two different
numbers: the point minimum (the first size whose *estimate* reaches the target)
and the Wilson minimum (the first size whose *lower confidence bound* does).  It
never reports a single integer as established when the intervals of adjacent
sizes both contain the target: that crossing interval is what the data support.

Two Monte Carlo estimates of a probability are not an exact reproduction.  The
comparison of the engine's estimate with the independent one is made in units of
their combined standard error, with the rule fixed before the trace is seen:

  * every size the engine recorded must agree within ``Z_LIMIT`` combined
    standard errors (declared in `COMPARISON_RULE`);
  * the two point minima may differ by at most one size;
  * a size whose interval still contains the target after the adaptive increase
    is reported as *unresolved*, never silently rounded to one integer.

Resolution rule (fixed before seeing the trace).  A size starts at
``BASE_REPS`` replicates; while its 95 % Wilson interval contains the target and
the replicate count is below ``MAX_REPS``, the count is doubled.  Because the
generator is seeded once per size and drawn continuously, a doubled run extends
the previous draws instead of replacing them.

Route differences from the engine, each one a place where a misreading of the
model would show up as a disagreement:

  * the correlated pair is built from its Cholesky factor on two independent
    standard-normal matrices, `VD = rho*CR + sqrt(1-rho^2)*W`, instead of the
    engine's named factors;
  * the one-sided t tail comes from the exact relation between the Student t and
    the incomplete beta function, `P(T > t) = 1/2 I_{df/(df+t^2)}(df/2, 1/2)`,
    computed with `scipy.special.betainc`, not from `scipy.stats.t.sf`;
  * the sample mean and the unbiased variance are computed by an explicit
    two-pass loop, and the random numbers are unrelated to the engine's;
  * every size gets its own `SeedSequence`, and the replicate count is
    independent of the engine's.

Usage (from `tools/statistical-audit`):

    # one complete trace, or one shard of it
    python reference_checks/engine_min.py trace --out /tmp/trace.json
    python reference_checks/engine_min.py trace --shard 2/8 --out /tmp/shard2.json

    # combine the shards of a parallel run
    python reference_checks/engine_min.py merge --inputs "/tmp/shard-*.json" \
        --out reference_checks/engine_min_trace.json

    # read the trace: comparison with the engine, two minima, markdown summary
    python reference_checks/engine_min.py report \
        --trace reference_checks/engine_min_trace.json
"""

from __future__ import annotations

import argparse
import glob
import json
import math
import os
import sys
from typing import Any, Dict, List, Optional, Sequence, Tuple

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
DEFAULT_JSON = os.path.join(os.path.dirname(HERE), "results", "omega2_results.json")
DEFAULT_TRACE = os.path.join(HERE, "engine_min_trace.json")

# Own seed: the comparison is between two independent generators.
SEED = 20261130
BASE_REPS = 20000
MAX_REPS = 160000
CHUNK = 5000
CI_Z = 1.959963984540054

# The formulations of OMEGA2 §4.5, as the clauses they require.
CLAIMS = {
    "F_A_abs_vd": ("abs", "vd"),
    "F_B_rel_vd": ("rel", "vd"),
    "F_C_all3": ("rel", "abs", "vd"),
}

Z_LIMIT = 4.0
WILSON_TOLERANCE = 2

COMPARISON_RULE = (
    "for every size the engine recorded, |p_engine - p_independent| must be at most "
    f"{Z_LIMIT:g} combined Monte Carlo standard errors; the point minima must differ by "
    f"at most one size; the Wilson minima must differ by at most {WILSON_TOLERANCE} "
    "sizes *at the same replicate count*, because a confidence bound is a property "
    "of the precision and the independent trace doubles its replicates near the "
    "crossing; sizes whose interval still "
    "contains the target after the adaptive increase are reported as an interval, "
    "never as one integer"
)


# ---------------------------------------------------------------------------
# the independent model
# ---------------------------------------------------------------------------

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


def wilson(k: int, n: int, z: float = CI_Z) -> Tuple[float, float]:
    """Wilson score interval of k successes in n trials."""
    if n <= 0:
        return 0.0, 1.0
    p = k / n
    den = 1.0 + z * z / n
    centre = (p + z * z / (2.0 * n)) / den
    half = z * math.sqrt(p * (1.0 - p) / n + z * z / (4.0 * n * n)) / den
    return max(0.0, centre - half), min(1.0, centre + half)


def seed_sequence(n: int, rho: float, formulation: str) -> np.random.SeedSequence:
    """One seed per (size, correlation, formulation), independent of the engine."""
    return np.random.SeedSequence(
        [SEED, n, int(round(rho * 1000)), len(formulation),
         *[ord(c) for c in formulation]])


def power(formulation: str, rho: float, n: int, reps: int = BASE_REPS,
          seed: int = SEED) -> Dict[str, Any]:
    """Independent estimate of the rejection probability of `formulation` at n."""
    conds = CLAIMS[formulation]
    rng = np.random.Generator(np.random.PCG64(seed_sequence(n, rho, formulation)))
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
    se = math.sqrt(max(estimate * (1.0 - estimate), 0.0) / reps)
    lo, hi = wilson(rejects, reps)
    return {"n": n, "k": rejects, "reps": reps, "power": estimate, "se": se,
            "ci": [lo, hi], "wilson_informative": reps > 0}


def power_resolved(formulation: str, rho: float, n: int, target: float = TARGET,
                   base_reps: int = BASE_REPS, max_reps: int = MAX_REPS
                   ) -> Dict[str, Any]:
    """`power`, increasing the replicates while the interval contains the target.

    The rule is fixed before the trace is seen: double the replicates while the
    95 % Wilson interval contains the target and the count is below `max_reps`.
    """
    reps = base_reps
    doublings = 0
    first: Optional[Dict[str, Any]] = None
    while True:
        row = power(formulation, rho, n, reps)
        if first is None:
            first = row
        lo, hi = row["ci"]
        resolved = not (lo <= target <= hi)
        if resolved or reps >= max_reps:
            break
        reps = min(reps * 2, max_reps)
        doublings += 1
    # The estimate at the base replicate count is kept: a confidence bound is a
    # property of the precision, so the Wilson minimum is only comparable with
    # the engine's at the same number of replicates.  The doubled estimate is
    # the better one and is reported after it.
    row["base"] = {"k": first["k"], "reps": first["reps"], "power": first["power"],
                   "se": first["se"], "ci": first["ci"]}
    row["doublings"] = doublings
    row["resolved"] = resolved
    row["relation"] = ("above" if row["ci"][0] > target
                       else "below" if row["ci"][1] < target else "unresolved")
    row["target"] = target
    return row


# ---------------------------------------------------------------------------
# discovery: which minima the recorded results declare
# ---------------------------------------------------------------------------

def _walk(node: Any, path: Tuple[str, ...] = ()):
    if isinstance(node, dict):
        yield path, node
        for key, value in node.items():
            yield from _walk(value, path + (str(key),))
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from _walk(value, path + (str(index),))


def discover_searches(data: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Every minimum search the recorded results declare, with no hard-coded list.

    A search is a recorded object that carries a point estimate, a trace and the
    parameters that produced it.  The interval, the target, the replicates, the
    correlation and the formulation all come from that object: a search added to
    the engine later is picked up here without touching this module.
    """
    found: List[Dict[str, Any]] = []
    seen: set = set()
    for path, node in _walk(data):
        if not path or not isinstance(node.get("trace"), dict):
            continue
        params = node.get("params")
        if not isinstance(params, dict):
            continue
        formulation = params.get("formulation")
        conditions = params.get("conditions")
        if formulation not in CLAIMS or not isinstance(conditions, list):
            continue
        try:
            n_lo, n_hi = int(params["n_lo"]), int(params["n_hi"])
        except (KeyError, TypeError, ValueError):
            continue
        spec = {
            "id": "/".join(path),
            "block": path[0] if path else "",
            "key": "/".join(path[1:]) if len(path) > 1 else "",
            "formulation": formulation,
            "conditions": tuple(conditions),
            "rho": float(params.get("rho_cr_vd") or 0.0),
            "n_lo": n_lo,
            "n_hi": n_hi,
            "step": int(params.get("step") or 1),
            "target": float(params.get("target") or TARGET),
            "alpha": float(params.get("alpha") or ALPHA),
            "engine_reps": int(params.get("reps") or 0),
            "point": node.get("point"),
            "wilson_lower": node.get("wilson_lower"),
            "trace_sizes": sorted(int(k) for k in node["trace"]),
        }
        if spec["conditions"] != CLAIMS[formulation]:
            raise ValueError(f"{spec['id']}: recorded conditions {spec['conditions']} "
                             f"are not the clauses of {formulation}")
        marker = (spec["formulation"], spec["rho"], spec["n_lo"], spec["n_hi"])
        if marker in seen:
            continue
        seen.add(marker)
        found.append(spec)
    return found


# ---------------------------------------------------------------------------
# the trace
# ---------------------------------------------------------------------------

def trace_sizes(spec: Dict[str, Any], shard: Tuple[int, int] = (0, 1),
                base_reps: int = BASE_REPS, max_reps: int = MAX_REPS) -> Dict[str, Any]:
    """Every integer size of `n_lo .. n_hi`, or the slice of it for this shard."""
    index, count = shard
    sizes: Dict[str, Any] = {}
    for ordinal, n in enumerate(range(spec["n_lo"], spec["n_hi"] + 1, spec["step"])):
        if ordinal % count != index:
            continue
        row = power_resolved(spec["formulation"], spec["rho"], n, spec["target"],
                             base_reps, max_reps)
        sizes[str(n)] = row
        print(f"  {spec['id']} n={n}: {row['power']:.4f} "
              f"[{row['ci'][0]:.4f}, {row['ci'][1]:.4f}] reps={row['reps']}",
              flush=True)
    return sizes


def trace(specs: Sequence[Dict[str, Any]], shard: Tuple[int, int] = (1, 1),
          base_reps: int = BASE_REPS, max_reps: int = MAX_REPS) -> Dict[str, Any]:
    index, count = shard
    out: Dict[str, Any] = {
        "schema": "nemesis.statistical-audit.engine-min-trace/1",
        "route": ("independent re-derivation: Cholesky pair, incomplete-beta tail, "
                  "two-pass variance, own seeds and own replicate counts"),
        "seed": SEED,
        "base_reps": base_reps,
        "max_reps": max_reps,
        "target": TARGET,
        "comparison_rule": COMPARISON_RULE,
        "shard": {"index": index, "count": count},
        "searches": {},
    }
    for spec in specs:
        print(f"tracing {spec['id']} ({spec['n_lo']}..{spec['n_hi']})", flush=True)
        sizes = trace_sizes(spec, (index, count), base_reps, max_reps)
        if sizes:
            out["searches"][spec["id"]] = {"search": spec, "sizes": sizes}
    return out


def _trace_metadata(part: Dict[str, Any]) -> Dict[str, Any]:
    """The fields that must be identical across shards of one trace."""
    return {
        "seed": part.get("seed"),
        "base_reps": part.get("base_reps"),
        "max_reps": part.get("max_reps"),
        "target": part.get("target"),
        "comparison_rule": part.get("comparison_rule"),
        "route": part.get("route"),
        "schema": part.get("schema"),
        "searches": {sid: {"n_lo": entry["search"]["n_lo"],
                           "n_hi": entry["search"]["n_hi"],
                           "step": entry["search"]["step"],
                           "formulation": entry["search"]["formulation"],
                           "rho": entry["search"]["rho"]}
                     for sid, entry in (part.get("searches") or {}).items()},
    }


def merge(parts: Sequence[Dict[str, Any]],
          expected_shards: Optional[int] = None) -> Dict[str, Any]:
    """Combine the shards of one trace, refusing anything but a complete set.

    Numerical coverage alone is not enough: two shards computed with different
    seeds, replicate counts or intervals could still tile the range of sizes and
    produce a trace that looks complete.  This checks the metadata first.

    Raises ValueError when
      * two shards have the same index, or an index is outside `0..count-1`;
      * the number of shards is not the expected count;
      * any field of `_trace_metadata` differs between shards;
      * a size appears twice across shards;
      * a declared size of any search is missing from what the shards produced.
    """
    if not parts:
        raise ValueError("no shards to merge")
    indices = [int(part.get("shard", {}).get("index", -1)) for part in parts]
    counts = {int(part.get("shard", {}).get("count", -1)) for part in parts}
    if len(set(indices)) != len(indices):
        raise ValueError(f"duplicate shard indices: {sorted(indices)}")
    if len(counts) != 1:
        raise ValueError(f"shards disagree on the shard count: {sorted(counts)}")
    count = counts.pop()
    if count <= 0:
        raise ValueError("shard count must be positive")
    if sorted(indices) != list(range(count)):
        raise ValueError(f"shard indices {sorted(indices)} do not cover 0..{count - 1}")
    if expected_shards is not None and count != expected_shards:
        raise ValueError(f"the trace declares {count} shards, the workflow expects "
                         f"{expected_shards}")

    ordered = sorted(parts, key=lambda part: int(part["shard"]["index"]))
    first = _trace_metadata(ordered[0])
    for part in ordered[1:]:
        other = _trace_metadata(part)
        if other != first:
            differing = [k for k in first if other.get(k) != first.get(k)]
            raise ValueError(f"shard {part['shard']['index']} differs from shard "
                             f"{ordered[0]['shard']['index']} in {differing}")

    base = dict(ordered[0])
    base["shards"] = [dict(part["shard"]) for part in ordered]
    sizes: Dict[str, Dict[str, Any]] = {}
    for part in ordered:
        for sid, entry in part.get("searches", {}).items():
            target = sizes.setdefault(sid, {"search": entry["search"], "sizes": {}})
            for n, row in entry["sizes"].items():
                if n in target["sizes"]:
                    raise ValueError(f"{sid}: size {n} appears in two shards")
                target["sizes"][n] = row
    for sid, entry in sizes.items():
        spec = entry["search"]
        planned = [str(n) for n in range(spec["n_lo"], spec["n_hi"] + 1, spec["step"])]
        missing = [n for n in planned if n not in entry["sizes"]]
        if missing:
            raise ValueError(f"{sid}: {len(missing)} size(s) missing after the merge, "
                             f"first {missing[0]}")
    base["searches"] = sizes
    base.pop("shard", None)
    return base


# ---------------------------------------------------------------------------
# the two minima
# ---------------------------------------------------------------------------

def wilson_lower(k: int, n: int, z: float) -> float:
    """Lower Wilson limit at an arbitrary (already corrected) z."""
    return wilson(k, n, z)[0]


def simultaneous_minimum(entry: Dict[str, Any], alpha: float = 0.05) -> Dict[str, Any]:
    """Smallest size whose lower limit holds **simultaneously** over the curve.

    Examining many individual 95 % intervals and taking the first crossing does
    not give a 95 % statement about the whole curve: with m sizes, the chance that
    at least one interval fails is up to m times the nominal error.  The
    Bonferroni band divides alpha by the number of sizes, which is conservative
    and needs no sequential sampling argument.  `None` means the band never
    excludes the target, which is the honest answer for a flat curve.

    This is not the same quantity as `wilson` (the individual bound) and is
    reported separately; calling the individual crossing a "95 % global minimum"
    would be the error this function exists to avoid.
    """
    from statistics import NormalDist

    sizes = entry["sizes"]
    target = entry["search"]["target"]
    order = sorted(sizes, key=int)
    m = len(order)
    if m == 0:
        return {"size": None, "z": None, "alpha": alpha, "sizes": 0}
    z = NormalDist().inv_cdf(1.0 - alpha / m)
    for n in order:
        row = sizes[n]
        if wilson_lower(int(row["k"]), int(row["reps"]), z) >= target:
            return {"size": int(n), "z": z, "alpha": alpha, "sizes": m,
                    "base_reps": row["reps"]}
    return {"size": None, "z": z, "alpha": alpha, "sizes": m}


def minima(entry: Dict[str, Any]) -> Dict[str, Any]:
    """Point minimum, Wilson minimum and the interval the data support."""
    sizes = entry["sizes"]
    target = entry["search"]["target"]
    order = sorted(sizes, key=int)
    point = next((int(n) for n in order if sizes[n]["power"] >= target), None)
    bound = next((int(n) for n in order if sizes[n]["ci"][0] >= target), None)
    bound_base = next((int(n) for n in order
                       if sizes[n]["base"]["ci"][0] >= target), None)
    point_base = next((int(n) for n in order if sizes[n]["base"]["power"] >= target), None)
    unresolved = [int(n) for n in order if sizes[n]["relation"] == "unresolved"]
    crossing = None
    if point is not None:
        i = order.index(str(point))
        crossing = [int(order[max(0, i - 1)]), int(order[min(len(order) - 1, i + 1)])]
    # A power curve is expected to be monotone.  A size above the minimum that
    # falls back below the target means the curve has no single crossing, and the
    # minimum is then only the first excursion: report it instead of hiding it.
    inversions = [int(n) for n in order
                  if point is not None and int(n) > point
                  and sizes[n]["power"] < target]
    simultaneous = simultaneous_minimum(entry)
    return {"point": point, "wilson": bound,
            "point_base": point_base, "wilson_base": bound_base,
            "simultaneous": simultaneous["size"],
            "simultaneous_detail": simultaneous,
            "unresolved": unresolved,
            "crossing_neighbourhood": crossing, "inversions": inversions,
            "sizes_covered": len(order),
            "first": int(order[0]) if order else None,
            "last": int(order[-1]) if order else None}


# ---------------------------------------------------------------------------
# comparison with the engine
# ---------------------------------------------------------------------------

def engine_cells(data: Dict[str, Any], spec: Dict[str, Any]) -> Dict[str, Any]:
    node: Any = data
    for part in spec["id"].split("/"):
        if not isinstance(node, dict) or part not in node:
            return {}
        node = node[part]
    return node.get("trace") or {}


def compare(data: Dict[str, Any], trace_doc: Dict[str, Any]) -> Tuple[List[str], List[str]]:
    """Compare every recorded minimum with the independent trace.

    Returns (problems, lines).  `problems` is empty when the trace covers every
    declared search and every integer size of its interval, every size the engine
    recorded agrees within `Z_LIMIT` combined standard errors, the point minima
    differ by at most one size, and no size has an inversion below the minimum.
    """
    problems: List[str] = []
    lines: List[str] = []
    specs = {spec["id"]: spec for spec in discover_searches(data)}
    traced = trace_doc.get("searches") or {}
    for sid, spec in specs.items():
        entry = traced.get(sid)
        if not entry:
            problems.append(f"{sid}: the trace has no row for this declared search")
            continue
        planned = list(range(spec["n_lo"], spec["n_hi"] + 1, spec["step"]))
        missing = [n for n in planned if str(n) not in entry["sizes"]]
        if missing:
            problems.append(f"{sid}: {len(missing)} size(s) not re-simulated, "
                            f"first {missing[0]}")
            continue
        result = minima(entry)
        if result["inversions"]:
            problems.append(f"{sid}: sizes below the point minimum already reach the "
                            f"target: {result['inversions'][:5]}")
        if spec["point"] is not None and result["point"] is not None \
                and abs(int(spec["point"]) - result["point"]) > 1:
            problems.append(f"{sid}: independent point minimum {result['point']} is more "
                            f"than one size from the recorded {spec['point']}")
        if isinstance(spec["wilson_lower"], int) and result["wilson_base"] is not None \
                and abs(spec["wilson_lower"] - result["wilson_base"]) > WILSON_TOLERANCE:
            problems.append(f"{sid}: independent Wilson minimum at the base replicate "
                            f"count {result['wilson_base']} is more than "
                            f"{WILSON_TOLERANCE} sizes from the recorded "
                            f"{spec['wilson_lower']}")

        cells = engine_cells(data, spec)
        worst_z, worst_n, compared = 0.0, None, 0
        for n, cell in sorted(cells.items(), key=lambda kv: int(kv[0])):
            row = entry["sizes"].get(n)
            if row is None:
                continue
            if cell.get("p") is None or not cell.get("n"):
                problems.append(f"{sid}: the engine cell at n={n} has no estimate")
                continue
            engine_p, engine_n = float(cell["p"]), int(cell["n"])
            engine_se = math.sqrt(max(engine_p * (1.0 - engine_p), 1e-12) / engine_n)
            combined = math.hypot(engine_se, row["se"])
            z = abs(engine_p - row["power"]) / combined if combined else 0.0
            compared += 1
            if z > worst_z:
                worst_z, worst_n = z, int(n)
            if z > Z_LIMIT:
                problems.append(f"{sid}: n={n} engine {engine_p:.4f} independent "
                                f"{row['power']:.4f} = {z:.2f} combined SE (> {Z_LIMIT:g})")
        lines.append(
            f"{sid} (rho={spec['rho']}): {result['sizes_covered']} sizes "
            f"{result['first']}..{result['last']}; point {spec['point']} -> "
            f"{result['point']}; Wilson {spec['wilson_lower']} -> "
            f"{result['wilson_base']} at the base count, {result['wilson']} with the "
            f"increased count; simultaneous band (Bonferroni, {result['simultaneous']}); "
            f"worst disagreement {worst_z:.2f} combined SE"
            + (f" at n={worst_n}" if worst_n else "")
            + f" over {compared} comparable size(s)")
        if result["unresolved"]:
            lines.append(f"    unresolved at {result['unresolved']} "
                         "(the interval still contains the target)")
    return problems, lines


# ---------------------------------------------------------------------------
# report
# ---------------------------------------------------------------------------

def markdown(trace_doc: Dict[str, Any], data: Dict[str, Any],
             problems: Sequence[str], lines: Sequence[str]) -> str:
    out = ["# Independent re-derivation of the minimum sizes", "",
           f"- seeds: {trace_doc.get('seed')}, base replicates "
           f"{trace_doc.get('base_reps')}, maximum {trace_doc.get('max_reps')}",
           f"- target: {trace_doc.get('target')}",
           f"- comparison rule: {trace_doc.get('comparison_rule')}",
           "", "| search | rho | sizes | recorded point | independent point | "
           "recorded Wilson | independent Wilson (base / resolved) | unresolved | worst z |",
           "|---|---:|---:|---:|---:|---:|---:|---|---:|"]
    specs = {spec["id"]: spec for spec in discover_searches(data)}
    for sid, spec in specs.items():
        entry = (trace_doc.get("searches") or {}).get(sid)
        if not entry:
            out.append(f"| {sid} | {spec['rho']} | 0 | {spec['point']} | — | "
                       f"{spec['wilson_lower']} | — | — | — |")
            continue
        result = minima(entry)
        worst = 0.0
        cells = engine_cells(data, spec)
        for n, cell in cells.items():
            row = entry["sizes"].get(n)
            if row is None or cell.get("p") is None or not cell.get("n"):
                continue
            engine_p, engine_n = float(cell["p"]), int(cell["n"])
            engine_se = math.sqrt(max(engine_p * (1.0 - engine_p), 1e-12) / engine_n)
            combined = math.hypot(engine_se, row["se"])
            worst = max(worst, abs(engine_p - row["power"]) / combined if combined else 0.0)
        out.append(f"| {sid} | {spec['rho']} | {result['sizes_covered']} "
                   f"({result['first']}..{result['last']}) | {spec['point']} | "
                   f"{result['point']} | {spec['wilson_lower']} | "
                   f"{result['wilson_base']} / {result['wilson']} | "
                   f"{result['unresolved'] or '—'} | {worst:.2f} |")
    out += ["", "## Result", ""]
    out += ["- ok: " + line for line in lines]
    out += ["- FAIL: " + problem for problem in problems]
    out += ["", f"{len(problems)} problem(s)."]
    return "\n".join(out) + "\n"


def report(trace_doc: Dict[str, Any], data: Dict[str, Any],
           markdown_out: Optional[str] = None) -> int:
    problems, lines = compare(data, trace_doc)
    for line in lines:
        print("ok    " + line)
    for problem in problems:
        print("FAIL  " + problem)
    print(f"\n{len(problems)} problem(s)")
    if markdown_out:
        with open(markdown_out, "w", encoding="utf-8") as fh:
            fh.write(markdown(trace_doc, data, problems, lines))
        print(f"wrote {markdown_out}")
    return 1 if problems else 0


def load(path: str) -> Dict[str, Any]:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def default_searches(path: str = DEFAULT_JSON) -> List[Dict[str, Any]]:
    return discover_searches(load(path))


def compare_recorded(data: Dict[str, Any],
                     trace_path: str = DEFAULT_TRACE) -> Tuple[List[str], List[str]]:
    """Compare the recorded minima with the committed independent trace.

    Used by `checks.py`.  The full re-simulation is not repeated inside every
    check run: it is produced by `statistical-audit-trace.yml` (and by the
    `trace` subcommand), committed as evidence and verified here, so the check
    is cheap and the evidence is complete.
    """
    if not os.path.exists(trace_path):
        return ([f"the independent trace {os.path.basename(trace_path)} is absent: "
                 "REF-ENGINE-MIN cannot be claimed"], [])
    return compare(data, load(trace_path))


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)

    tr = sub.add_parser("trace", help="re-simulate every size of every search")
    tr.add_argument("--json", default=DEFAULT_JSON)
    tr.add_argument("--out", required=True)
    tr.add_argument("--shard", default="1/1",
                    help="i/n: simulate every n-th size, offset i (0-based)")
    tr.add_argument("--base-reps", type=int, default=BASE_REPS)
    tr.add_argument("--max-reps", type=int, default=MAX_REPS)
    tr.add_argument("--only", default=None,
                    help="comma-separated search ids to trace")

    mg = sub.add_parser("merge", help="combine the shards of one trace")
    mg.add_argument("--inputs", required=True, nargs="+")
    mg.add_argument("--out", required=True)
    mg.add_argument("--expected-shards", type=int, default=None,
                    help="refuse a merge whose shard count is not this number")

    cv = sub.add_parser("coverage", help="verify a trace covers another trace exactly")
    cv.add_argument("--trace", required=True)
    cv.add_argument("--reference", default=DEFAULT_TRACE)

    rp = sub.add_parser("report", help="compare a trace with the recorded results")
    rp.add_argument("--trace", default=DEFAULT_TRACE)
    rp.add_argument("--json", default=DEFAULT_JSON)
    rp.add_argument("--markdown", default=None)

    a = ap.parse_args(argv)
    if a.command == "trace":
        index, count = (int(part) for part in a.shard.split("/"))
        if not 0 <= index < count:
            raise SystemExit(f"bad shard {a.shard}")
        specs = default_searches(a.json)
        if a.only:
            wanted = set(a.only.split(","))
            specs = [spec for spec in specs if spec["id"] in wanted]
        doc = trace(specs, (index, count), a.base_reps, a.max_reps)
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        with open(a.out, "w", encoding="utf-8") as fh:
            json.dump(doc, fh, sort_keys=True, separators=(",", ":"))
        print(f"wrote {a.out}")
        return 0
    if a.command == "merge":
        paths: List[str] = []
        for pattern in a.inputs:
            matched = sorted(glob.glob(pattern))
            paths.extend(matched or [pattern])
        doc = merge([load(path) for path in paths], a.expected_shards)
        with open(a.out, "w", encoding="utf-8") as fh:
            json.dump(doc, fh, sort_keys=True, separators=(",", ":"))
        print(f"wrote {a.out} from {len(paths)} shard(s)")
        return 0
    if a.command == "coverage":
        mine, reference = load(a.trace), load(a.reference)
        problems: List[str] = []
        for sid, entry in (reference.get("searches") or {}).items():
            got = set((mine.get("searches") or {}).get(sid, {}).get("sizes", {}))
            want = set(entry["sizes"])
            if got != want:
                missing = sorted(want - got, key=int)
                problems.append(f"{sid}: covers {len(got)} of {len(want)} sizes"
                                + (f", first missing {missing[0]}" if missing else ""))
        for problem in problems:
            print("FAIL  " + problem)
        print(f"{len(problems)} coverage problem(s)")
        return 1 if problems else 0
    return report(load(a.trace), load(a.json), a.markdown)


if __name__ == "__main__":
    raise SystemExit(main())
