#!/usr/bin/env python3
"""Independent reconstruction and audit of the H2 decision rule.

H2 says that adaptive allocation gets more capacity per resource than a fixed
budget.  Its rule, as written in `HYPOTHESIS_MATRIX` §2 (row H2) and `ARCHITECTURE`
§5.8, is

    G1 AND G2 AND (S1 OR S2)

with, for arm C (adaptive) against B (fixed):

    G1  p95_C <= 120 ms,  p99_C <= 250 ms,  p95_C <= p95_B + 10 ms
    G2  RSS_C <= 700 MB,  RSS_C <= 1.10 * RSS_B
    S1  capacity_C >= capacity_B + 10 points  AND  CPU_C <= 1.05 * CPU_B
    S2  CPU_C <= 0.75 * CPU_B                 AND  capacity_C >= capacity_B - 5 points

Four things this module does, and separates:

1. **Reconstruction** (`decide`): the rule exactly as written, evaluated on one
   campaign's per-seed pairs.
2. **Level of the union** (`route_union_type_one`): S1 and S2 are two *success*
   routes, so the union needs alpha/2 per route; with alpha per route and
   independent routes the union error is `1 - (1-alpha)^2`, which is arithmetic,
   not a simulation finding.
3. **Type I of the whole decision** (`type_one`): simulated under an explicitly
   declared null where C equals B in mean, with the noise model named in
   `SCENARIO`.  Under that null the gates pass in the limit, so the decision's
   error is the route level -- which is the property that matters.
4. **Power** (`power_over`): simulated under declared effect scenarios.  The joint
   distribution of capacity, CPU, latency and RSS of the real system is **not
   documented**, so every number here is a scenario, never a property of NÉMESIS.

No engine import, no numpy: the same `random` + Box-Muller route as
`h1_procedures.py`, and the tail via `reference_math.t_sf_by_quadrature`.

Usage:
    python reference_checks/h2_rule.py audit --reps 4000
"""

from __future__ import annotations

import argparse
import json
import math
import os
import random
import sys
from typing import Any, Dict, List, Optional, Sequence, Tuple

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import reference_math as rm  # noqa: E402
from h1_procedures import correlated_pairs  # noqa: E402  (same independent generator)

#: gates and routes exactly as written in the matrix.  Changing any number here is
#: changing the hypothesis, which is not this module's business.
GATE = {"p95_ms": 120.0, "p99_ms": 250.0, "p95_margin_ms": 10.0,
        "rss_mb": 700.0, "rss_relative": 0.10}
ROUTE = {"s1_capacity": 10.0, "s1_cpu_relative": 0.05,
         "s2_cpu_relative": -0.25, "s2_capacity_loss": 5.0}
ALPHA = 0.05
ALPHA_ROUTE = ALPHA / 2.0

#: noise model for the simulations.  These are *declared scenarios*: they describe
#: plausible spreads, they were not measured, and the real joint distribution of
#: (capacity, CPU, latency, RSS) is not documented anywhere in the repository.
SCENARIO = {
    "sd_capacity_diff": 12.0,     # points of S between C and B, per seed
    "sd_cpu_relative": 0.10,      # (CPU_C/CPU_B - 1) per seed
    "sd_p95_diff_ms": 8.0,
    "sd_rss_relative": 0.06,
    "sd_p95_abs_ms": 15.0,
    "sd_p99_abs_ms": 30.0,
    "sd_rss_abs_mb": 60.0,
    "rho_capacity_cpu": -0.3,     # a faster arm usually spends more CPU; sign declared
}


class InputError(ValueError):
    """A campaign record that cannot be contrasted without inventing data."""


#: Every series a contracted decision needs.  A missing key is an error, not an
#: empty list that silently makes a component pass or fail.
REQUIRED_KEYS = ("p95_c", "p95_b", "p99_c", "rss_c", "rss_b",
                 "capacity_c", "capacity_b", "cpu_c", "cpu_b")
#: Series used as denominators: they must be strictly positive before any ratio.
DENOMINATOR_KEYS = ("rss_b", "cpu_b")


def validate_arm(arm: Dict[str, List[float]], minimum: int = 2) -> None:
    """Refuse to contrast series that are not paired, finite and positive.

    `zip()` truncates to the shorter series, so a campaign with 40 outcomes in one
    arm and 41 in the other would be compared on 40 pairs without saying so.  This
    check makes that a named error before any statistic is computed.  It does not
    touch the margins or the rule: those are the hypothesis, not a parameter.
    """
    if not isinstance(arm, dict):
        raise InputError(f"a campaign arm must be a mapping, got {type(arm).__name__}")
    missing = [k for k in REQUIRED_KEYS if k not in arm]
    if missing:
        raise InputError(f"missing series: {', '.join(missing)}")
    lengths = {}
    for key in REQUIRED_KEYS:
        values = arm[key]
        if isinstance(values, (str, bytes)) or not hasattr(values, "__len__"):
            raise InputError(f"{key}: expected a sequence of numbers")
        if len(values) < minimum:
            raise InputError(f"{key}: {len(values)} observation(s), at least {minimum} "
                             f"are needed for a t contrast")
        clean: List[float] = []
        for i, value in enumerate(values):
            try:
                number = float(value)
            except (TypeError, ValueError):
                raise InputError(f"{key}[{i}]: not a number ({value!r})") from None
            if not math.isfinite(number):
                raise InputError(f"{key}[{i}]: {number!r} is not finite")
            clean.append(number)
        if key in DENOMINATOR_KEYS and any(v <= 0.0 for v in clean):
            raise InputError(f"{key}: ratios need strictly positive denominators; "
                             f"got {min(clean)!r}")
        lengths[key] = len(clean)
    if len(set(lengths.values())) > 1:
        detail = ", ".join(f"{k}={v}" for k, v in sorted(lengths.items()))
        raise InputError(f"the series are not paired (different lengths: {detail})")
    for key_c, key_b in (("seed_c", "seed_b"),):
        if key_c in arm or key_b in arm:
            if key_c not in arm or key_b not in arm:
                raise InputError(f"{key_c} and {key_b} must be given together")
            validate_seeds(arm[key_c], arm[key_b], lengths["p95_c"])


def validate_seeds(seeds_c: Sequence[Any], seeds_b: Sequence[Any], expected: int) -> None:
    """C and B must be paired by the same seed, once per seed.

    A repeated seed means a replicate was counted twice; a seed that appears in C
    and not in B (or the other way round) means the pairing is not the one the
    campaign claims.
    """
    if len(seeds_c) != len(seeds_b) or len(seeds_c) != expected:
        raise InputError(f"seeds do not cover the campaign: C={len(seeds_c)}, "
                         f"B={len(seeds_b)}, outcomes={expected}")
    if len(set(seeds_c)) != len(seeds_c):
        raise InputError("duplicate seed in C: a replicate would be counted twice")
    if len(set(seeds_b)) != len(seeds_b):
        raise InputError("duplicate seed in B: a replicate would be counted twice")
    if set(seeds_c) != set(seeds_b):
        only_c = sorted(set(seeds_c) - set(seeds_b))[:5]
        only_b = sorted(set(seeds_b) - set(seeds_c))[:5]
        raise InputError(f"seeds are not aligned between C and B (only in C: {only_c}, "
                         f"only in B: {only_b})")
    misaligned = [i for i, (c, b) in enumerate(zip(seeds_c, seeds_b)) if c != b]
    if misaligned:
        raise InputError(f"C and B are not in the same seed order at positions "
                         f"{misaligned[:5]}")


def t_statistic(values: Sequence[float], margin: float) -> Tuple[float, int]:
    n = len(values)
    if n < 2:
        raise ValueError("at least two observations are needed")
    mean = math.fsum(values) / n
    var = math.fsum((v - mean) ** 2 for v in values) / (n - 1)
    if var == 0.0:
        # No spread: the data are all equal.  Exactly on the margin is no evidence
        # either way (t = 0); off it, the sign alone decides.
        if mean == margin:
            return 0.0, n - 1
        return (math.inf if mean > margin else -math.inf), n - 1
    return (mean - margin) / (math.sqrt(var) / math.sqrt(n)), n - 1


def at_least(values: Sequence[float], margin: float, alpha: float) -> bool:
    """One-sided test of H0: mean <= margin."""
    t, df = t_statistic(values, margin)
    return t > 0 and rm.t_sf_by_quadrature(t, df) <= alpha


def at_most(values: Sequence[float], margin: float, alpha: float) -> bool:
    """One-sided test of H0: mean >= margin (same statistic, opposite tail)."""
    t, df = t_statistic(values, margin)
    return t < 0 and rm.t_sf_by_quadrature(-t, df) <= alpha


def gates_pass(arm: Dict[str, List[float]], alpha: float = ALPHA) -> Tuple[bool, Dict[str, bool]]:
    """G1 and G2, each component tested one-sided at `alpha`."""
    validate_arm(arm)
    checks = {
        "g1_p95": at_most(arm["p95_c"], GATE["p95_ms"], alpha),
        "g1_p99": at_most(arm["p99_c"], GATE["p99_ms"], alpha),
        "g1_p95_vs_b": at_most([c - b for c, b in zip(arm["p95_c"], arm["p95_b"])],
                               GATE["p95_margin_ms"], alpha),
        "g2_rss": at_most(arm["rss_c"], GATE["rss_mb"], alpha),
        "g2_rss_vs_b": at_most([c / b - 1.0 for c, b in zip(arm["rss_c"], arm["rss_b"])],
                               GATE["rss_relative"], alpha),
    }
    return all(checks.values()), checks


def routes(arm: Dict[str, List[float]], alpha_route: float = ALPHA_ROUTE) -> Dict[str, bool]:
    """S1 and S2, each at `alpha_route` per component (IUT inside the route)."""
    validate_arm(arm)
    cap = [c - b for c, b in zip(arm["capacity_c"], arm["capacity_b"])]
    cpu = [c / b - 1.0 for c, b in zip(arm["cpu_c"], arm["cpu_b"])]
    return {
        "s1": (at_least(cap, ROUTE["s1_capacity"], alpha_route)
               and at_most(cpu, ROUTE["s1_cpu_relative"], alpha_route)),
        "s2": (at_most(cpu, ROUTE["s2_cpu_relative"], alpha_route)
               and at_least(cap, -ROUTE["s2_capacity_loss"], alpha_route)),
    }


def decide(arm: Dict[str, List[float]], alpha_route: float = ALPHA_ROUTE) -> Dict[str, Any]:
    """The complete rule: G1 AND G2 AND (S1 OR S2)."""
    ok_gates, gate_detail = gates_pass(arm)
    route_detail = routes(arm, alpha_route)
    return {"reject": bool(ok_gates and (route_detail["s1"] or route_detail["s2"])),
            "gates": gate_detail, "routes": route_detail}


# ---------------------------------------------------------------------------
# simulation
# ---------------------------------------------------------------------------

def _normals(rng: random.Random, count: int) -> List[float]:
    from h1_procedures import standard_normals
    return standard_normals(rng, count)


def simulate_arm(n: int, rng: random.Random, scenario: Dict[str, float],
                 effect: Dict[str, float]) -> Dict[str, List[float]]:
    """One campaign of n paired seeds under the declared scenario."""
    z_cap, z_cpu = correlated_pairs(rng, n, scenario["rho_capacity_cpu"])
    cap_diff = [effect.get("capacity_gain", 0.0) + scenario["sd_capacity_diff"] * z
                for z in z_cap]
    cpu_rel = [effect.get("cpu_relative", 0.0) + scenario["sd_cpu_relative"] * z
               for z in z_cpu]
    p95_diff = [effect.get("p95_gain_ms", 0.0) + scenario["sd_p95_diff_ms"] * z
                for z in _normals(rng, n)]
    rss_rel = [effect.get("rss_relative", 0.0) + scenario["sd_rss_relative"] * z
               for z in _normals(rng, n)]
    p95_c = [GATE["p95_ms"] - 20.0 + scenario["sd_p95_abs_ms"] * z
             for z in _normals(rng, n)]
    p99_c = [GATE["p99_ms"] - 40.0 + scenario["sd_p99_abs_ms"] * z
             for z in _normals(rng, n)]
    rss_c = [GATE["rss_mb"] - 100.0 + scenario["sd_rss_abs_mb"] * z
             for z in _normals(rng, n)]
    # B is the reference: its values are shifted so that the differences above hold.
    return {
        "capacity_c": [100.0 + d for d in cap_diff],
        "capacity_b": [100.0] * n,
        "cpu_c": [100.0 * (1.0 + r) for r in cpu_rel],
        "cpu_b": [100.0] * n,
        "p95_c": p95_c,
        "p95_b": [c - d for c, d in zip(p95_c, p95_diff)],
        "p99_c": p99_c,
        "rss_c": rss_c,
        "rss_b": [c / (1.0 + r) if (1.0 + r) else c for c, r in zip(rss_c, rss_rel)],
    }


def type_one(n: int, reps: int, seed: int, scenario: Dict[str, float] = SCENARIO,
             alpha_route: float = ALPHA_ROUTE) -> Dict[str, Any]:
    """Rejection rate under a null where C equals B in mean."""
    rng = random.Random(seed)
    k = 0
    for _ in range(reps):
        arm = simulate_arm(n, rng, scenario, {})
        if decide(arm, alpha_route)["reject"]:
            k += 1
    p = k / reps
    return {"n": n, "k": k, "reps": reps, "rate": p,
            "se": math.sqrt(max(p * (1 - p), 0.0) / reps), "alpha_route": alpha_route}


def power(n: int, reps: int, seed: int, effect: Dict[str, float],
          scenario: Dict[str, float] = SCENARIO) -> Dict[str, Any]:
    rng = random.Random(seed)
    k = 0
    for _ in range(reps):
        arm = simulate_arm(n, rng, scenario, effect)
        if decide(arm)["reject"]:
            k += 1
    p = k / reps
    return {"n": n, "k": k, "reps": reps, "power": p,
            "se": math.sqrt(max(p * (1 - p), 0.0) / reps), "effect": effect}


def type_one_at_margin(n: int, reps: int, seed: int,
                       scenario: Dict[str, float] = SCENARIO) -> Dict[str, Any]:
    """Level of each route when its own margin is exactly true.

    This is the only non-vacuous type-I probe: under "C equals B" no route can
    pass at all, so a rejection rate of zero says nothing.  At the margin, S1's two
    components are exactly on their thresholds (`capacity_gain = 10`,
    `cpu_relative = 0.05`) and a correct one-sided IUT rejects with probability at
    most `alpha_route` -- in fact about `alpha_route^2` for independent components.
    """
    rng = random.Random(seed)
    counts = {"s1": 0, "s2": 0, "either": 0}
    for _ in range(reps):
        s1_arm = simulate_arm(n, rng, scenario,
                              {"capacity_gain": ROUTE["s1_capacity"],
                               "cpu_relative": ROUTE["s1_cpu_relative"]})
        s2_arm = simulate_arm(n, rng, scenario,
                              {"capacity_gain": -ROUTE["s2_capacity_loss"],
                               "cpu_relative": ROUTE["s2_cpu_relative"]})
        a = routes(s1_arm)["s1"]
        b = routes(s2_arm)["s2"]
        counts["s1"] += int(a)
        counts["s2"] += int(b)
        counts["either"] += int(a or b)
    return {key: {"k": v, "reps": reps, "rate": v / reps,
                  "se": math.sqrt(max((v / reps) * (1 - v / reps), 0.0) / reps)}
            for key, v in counts.items()} | {"alpha_route": ALPHA_ROUTE}


def smallest_n_for(target: float, reps: int, seed: int, effect: Dict[str, float],
                    scenario: Dict[str, float] = SCENARIO,
                    sizes: Sequence[int] = tuple(range(10, 241, 5))) -> Optional[int]:
    """First size in `sizes` whose simulated power reaches `target`."""
    for n in sizes:
        if power(n, reps, seed, effect, scenario)["power"] >= target:
            return n
    return None


def capacity_sensitivity(reps: int, seed: int = 20261201) -> List[Dict[str, Any]]:
    """Power of the whole rule as a function of the capacity spread and the gain.

    `sd_capacity_diff` is the between-seed SD of `capacity_C - capacity_B`.  It is
    not documented anywhere; this grid shows how much the answer depends on it,
    which is the honest substitute for a single made-up number.
    """
    rows: List[Dict[str, Any]] = []
    for sd_cap in (4.0, 8.0, 12.0, 20.0):
        scenario = dict(SCENARIO)
        scenario["sd_capacity_diff"] = sd_cap
        for gain in (12.0, 15.0, 20.0):
            effect = {"capacity_gain": gain, "cpu_relative": 0.0}
            got = power(41, reps, seed + int(sd_cap) + int(gain), effect, scenario)
            rows.append({"sd_capacity_diff": sd_cap, "capacity_gain": gain,
                         "n": 41, "power": got["power"], "se": got["se"]})
    return rows


def route_union_type_one(alpha_per_route: float, reps: int, seed: int,
                         independent: bool = True) -> Dict[str, Any]:
    """Error of `S1 OR S2` when each route is tested at `alpha_per_route`.

    Under the null (both routes at their margin) a one-sided test rejects with
    probability `alpha_per_route`.  Independent routes therefore give
    `1 - (1 - alpha)^2`; perfectly dependent routes give `alpha`.  The simulation
    is a check on the arithmetic, not a substitute for it.
    """
    rng = random.Random(seed)
    k = 0
    for _ in range(reps):
        a = rng.random() < alpha_per_route
        b = rng.random() < alpha_per_route if independent else a
        k += 1 if (a or b) else 0
    p = k / reps
    return {"alpha_per_route": alpha_per_route, "independent": independent,
            "k": k, "reps": reps, "rate": p,
            "analytic": 1.0 - (1.0 - alpha_per_route) ** 2 if independent
            else alpha_per_route,
            "se": math.sqrt(max(p * (1 - p), 0.0) / reps)}


SCENARIOS = {
    # the effect H2 is written for: S1 passes (capacity +12 points, CPU +2 %)
    "s1_passes": {"capacity_gain": 12.0, "cpu_relative": 0.02},
    # the other route: S2 passes (CPU at 70 %, capacity -2 points)
    "s2_passes": {"capacity_gain": -2.0, "cpu_relative": -0.30},
    # neither: capacity +9 with CPU +8 % fails both routes
    "neither": {"capacity_gain": 9.0, "cpu_relative": 0.08},
}


def scenario_sensitivity(n: int, reps: int, seed: int = 20261201) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    for name, effect in SCENARIOS.items():
        for rho in (-0.5, 0.0, 0.5):
            scenario = dict(SCENARIO)
            scenario["rho_capacity_cpu"] = rho
            got = power(n, reps, seed + int((rho + 1) * 100), effect, scenario)
            rows.append({"scenario": name, "rho": rho, "n": n, **got})
    return rows


def audit(reps: int) -> Dict[str, Any]:
    """The full audit record: level of the union, type I, power and H1 interaction."""
    independent = route_union_type_one(ALPHA, reps, 7, independent=True)
    dependent = route_union_type_one(ALPHA, reps, 7, independent=False)
    split = route_union_type_one(ALPHA_ROUTE, reps, 7, independent=True)
    t1 = type_one(41, max(reps // 4, 200), 11)
    return {
        "rule": "G1 AND G2 AND (S1 OR S2)",
        "gate": GATE, "route": ROUTE, "alpha": ALPHA, "alpha_route": ALPHA_ROUTE,
        "scenario": SCENARIO,
        "union_alpha_per_route": independent,
        "union_alpha_over_2_per_route": split,
        "union_perfectly_dependent": dependent,
        "type_one_null_n41": t1,
        "type_one_at_margin_n41": type_one_at_margin(41, max(reps // 2, 200), 13),
        "capacity_sensitivity": capacity_sensitivity(max(reps // 4, 150)),
        "power": scenario_sensitivity(41, max(reps // 4, 200)),
        "h1_sequence": h1_sequence(0.876),
        "status": {
            "rule_reconstruction": "derived from HYPOTHESIS_MATRIX §2 and ARCHITECTURE §5.8",
            "type_one_of_union": "arithmetic (1-(1-a)^2) plus simulation",
            "power": "SCENARIO ONLY: the joint distribution of capacity, CPU, latency "
                     "and RSS is not documented and was not measured",
            "real_system": "pending: no H2 campaign exists",
        },
    }


def h1_sequence(p_h1: float, p_h2_given_h1: Optional[float] = None) -> Dict[str, Any]:
    """Overall probability of reaching an H2 decision, given the fixed H1 -> H2 order.

    H2 is only tested if H1 passed (`EXPERIMENT_PLAN` §6, fixed family).  Without a
    measured P(H2 | H1 pass) the product cannot be computed; when the argument is
    omitted the record says so instead of inventing a conditional probability.
    """
    if p_h2_given_h1 is None:
        return {"p_h1": p_h1, "p_h2_given_h1_pass": None,
                "overall": None,
                "note": "P(H1 passes) comes from the planning simulation; "
                        "P(H2 passes | H1 passed) has no evidence and is not assumed"}
    return {"p_h1": p_h1, "p_h2_given_h1_pass": p_h2_given_h1,
            "overall": p_h1 * p_h2_given_h1,
            "note": "product assumes H2's outcome is independent of H1's given a "
                    "pass; neither quantity is measured"}


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=["audit"], nargs="?", default="audit")
    parser.add_argument("--reps", type=int, default=4000)
    parser.add_argument("--out", default=None)
    args = parser.parse_args(argv)
    result = audit(args.reps)
    text = json.dumps(result, indent=2, sort_keys=True)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(text)
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
