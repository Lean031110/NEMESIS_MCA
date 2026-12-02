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
2. **Level of the whole rule, proved and then probed at three null points.**
   The bound is a theorem, not a simulation: each route is an intersection-union
   test whose two one-sided components run at alpha/2, so `P(S_k) <= alpha/2` at
   every point of its null, and `reject` implies `S1 or S2`; hence
   `P(reject) <= alpha` at every point of H0 whatever the dependence between the
   routes (Bonferroni).  The theorem is only as good as its inputs: it bounds the
   error *given* that each marginal component test is valid at `alpha_route`,
   which is a statement about the t approximation, not a universal guarantee.

   `boundary_campaign` then measures both routes on the **same** campaign at three
   mean configurations: S1's own boundary, S2's own boundary, and the **crossed**
   point (`capacity_gain = +10`, `cpu_relative = -0.25`) where S1 is null through
   capacity and S2 is null through CPU at the same time.  That third point is the
   one where the union can approach the Bonferroni bound, so omitting it -- as the
   first version did -- made the observed level look far smaller than the bound.
   The supremum over the whole null surface is still not simulated.
3. **A vacuous null, kept as a negative control** (`type_one`): with C equal to B
   in mean neither route can pass, so its zero rejection rate is not evidence of
   level control.  It is kept because it is the reason the boundary probe exists.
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
from collections.abc import Sequence as AbcSequence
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


#: A campaign dataset and a synthetic simulation are not the same kind of input.
#: A paired campaign must declare its provenance and carry its seeds; a synthetic
#: arm (the scenario simulations of this module) has no external campaign to be
#: paired with and may omit them -- but it must say so, and it can never be
#: reported as a validated campaign.
PROVENANCES = ("campaign", "synthetic")


def _validate_alpha(alpha: Any, name: str) -> float:
    """A significance level is a probability strictly between 0 and 1.

    `alpha=True` is 1, `alpha="0.05"` is a string, `alpha=nan` poisons every
    comparison -- none of them is a level, and each one is refused by name instead
    of silently disabling the decision.
    """
    if isinstance(alpha, bool) or not isinstance(alpha, (int, float)):
        raise InputError(f"{name} must be a number, got {type(alpha).__name__}")
    value = float(alpha)
    if not math.isfinite(value) or not 0.0 < value < 1.0:
        raise InputError(f"{name} must be a probability strictly between 0 and 1, "
                         f"got {alpha!r}")
    return value


def _normalised_series(key: str, values: Any, minimum: int) -> Tuple[float, ...]:
    """One series, converted once to an immutable tuple of finite floats.

    The previous version validated a `float()` copy and then computed on the
    caller's originals, so an input that passed the check could still fail -- or,
    worse, behave differently -- inside the contrast.  A `dict` or a `set` is
    iterable and has a length, so it used to slip through validation and then be
    averaged over its keys; both are refused here as not being series.
    """
    if isinstance(values, (str, bytes, dict, set, frozenset)) or not isinstance(
            values, AbcSequence):
        raise InputError(f"{key}: expected a sequence of numbers, got "
                         f"{type(values).__name__}")
    if len(values) < minimum:
        raise InputError(f"{key}: {len(values)} observation(s), at least {minimum} "
                         f"are needed for a t contrast")
    clean: List[float] = []
    for i, value in enumerate(values):
        if isinstance(value, bool) or isinstance(value, (str, bytes)):
            raise InputError(f"{key}[{i}]: not a number ({value!r})")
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
    return tuple(clean)


def normalise_arm(arm: Dict[str, Any], minimum: int = 2) -> Dict[str, Any]:
    """Validate a campaign record and return the representation to compute on.

    Returns `{"series": {key: tuple}, "seeds": (C, B) or None, "provenance", "n"}`.
    Every caller uses this result and never the caller's own lists, so the series
    that passed validation are the series the contrast sees.

    Seed policy, which is the point of the provenance field:

    * `provenance="campaign"` -- a paired campaign -- **requires** `seed_c` and
      `seed_b`: unique, complete and in the same order.  A campaign record without
      provenance is not rejected, because the simulations are built without it, but
      it is never reported as a validated campaign either;
    * `provenance="synthetic"` -- a declared scenario with no external campaign --
      may omit the seeds; if it carries them they are validated like a campaign's;
    * an unknown provenance is an error.
    """
    if not isinstance(arm, dict):
        raise InputError(f"a campaign arm must be a mapping, got {type(arm).__name__}")
    missing = [k for k in REQUIRED_KEYS if k not in arm]
    if missing:
        raise InputError(f"missing series: {', '.join(missing)}")
    provenance = arm.get("provenance")
    if provenance is not None and provenance not in PROVENANCES:
        raise InputError(f"provenance must be one of {PROVENANCES}, got {provenance!r}")
    series = {key: _normalised_series(key, arm[key], minimum) for key in REQUIRED_KEYS}
    lengths = {key: len(values) for key, values in series.items()}
    if len(set(lengths.values())) > 1:
        detail = ", ".join(f"{k}={v}" for k, v in sorted(lengths.items()))
        raise InputError(f"the series are not paired (different lengths: {detail})")
    has_c, has_b = "seed_c" in arm, "seed_b" in arm
    seeds = None
    if has_c != has_b:
        raise InputError("seed_c and seed_b must be given together")
    if has_c:
        seeds = validate_seeds(arm["seed_c"], arm["seed_b"], lengths["p95_c"])
    elif provenance == "campaign":
        raise InputError("provenance='campaign' requires seed_c and seed_b: a paired "
                         "campaign without its seeds cannot be validated as one")
    return {"series": series, "seeds": seeds, "provenance": provenance,
            "n": lengths["p95_c"]}


def validate_arm(arm: Dict[str, Any], minimum: int = 2) -> Dict[str, Any]:
    """Refuse to contrast series that are not paired, finite and positive.

    Kept as the public name of the check, and now returns the normalised record so
    a caller can compute on exactly what was validated instead of on the input.
    """
    return normalise_arm(arm, minimum)


def _seed_tuple(name: str, seeds: Any) -> Tuple[Any, ...]:
    if isinstance(seeds, (str, bytes, dict, set, frozenset)) or not isinstance(
            seeds, AbcSequence):
        raise InputError(f"{name}: expected a sequence of seeds, got "
                         f"{type(seeds).__name__}")
    clean: List[Any] = []
    for i, seed in enumerate(seeds):
        if isinstance(seed, bool) or not isinstance(seed, (int, str)):
            raise InputError(f"{name}[{i}]: {seed!r} is not an integer or string seed")
        clean.append(seed)
    return tuple(clean)


def validate_seeds(seeds_c: Sequence[Any], seeds_b: Sequence[Any],
                   expected: int) -> Tuple[Tuple[Any, ...], Tuple[Any, ...]]:
    """C and B must be paired by the same seed, once per seed.

    A repeated seed means a replicate was counted twice; a seed that appears in C
    and not in B (or the other way round) means the pairing is not the one the
    campaign claims.  Returns the two seed sequences as immutable tuples.
    """
    c = _seed_tuple("seed_c", seeds_c)
    b = _seed_tuple("seed_b", seeds_b)
    if len(c) != len(b) or len(c) != expected:
        raise InputError(f"seeds do not cover the campaign: C={len(c)}, "
                         f"B={len(b)}, outcomes={expected}")
    if len(set(c)) != len(c):
        raise InputError("duplicate seed in C: a replicate would be counted twice")
    if len(set(b)) != len(b):
        raise InputError("duplicate seed in B: a replicate would be counted twice")
    if set(c) != set(b):
        # `key=repr` so a mix of integer and string seeds cannot raise here.
        only_c = sorted(set(c) - set(b), key=repr)[:5]
        only_b = sorted(set(b) - set(c), key=repr)[:5]
        raise InputError(f"seeds are not aligned between C and B (only in C: {only_c}, "
                         f"only in B: {only_b})")
    misaligned = [i for i, (x, y) in enumerate(zip(c, b)) if x != y]
    if misaligned:
        raise InputError(f"C and B are not in the same seed order at positions "
                         f"{misaligned[:5]}")
    return c, b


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


def _gates(normalised: Dict[str, Any], alpha: float) -> Tuple[bool, Dict[str, bool]]:
    series = normalised["series"]
    checks = {
        "g1_p95": at_most(series["p95_c"], GATE["p95_ms"], alpha),
        "g1_p99": at_most(series["p99_c"], GATE["p99_ms"], alpha),
        "g1_p95_vs_b": at_most([c - b for c, b in zip(series["p95_c"], series["p95_b"])],
                               GATE["p95_margin_ms"], alpha),
        "g2_rss": at_most(series["rss_c"], GATE["rss_mb"], alpha),
        "g2_rss_vs_b": at_most([c / b - 1.0 for c, b in zip(series["rss_c"],
                                                           series["rss_b"])],
                               GATE["rss_relative"], alpha),
    }
    return all(checks.values()), checks


def _routes(normalised: Dict[str, Any], alpha_route: float) -> Dict[str, bool]:
    series = normalised["series"]
    cap = [c - b for c, b in zip(series["capacity_c"], series["capacity_b"])]
    cpu = [c / b - 1.0 for c, b in zip(series["cpu_c"], series["cpu_b"])]
    return {
        "s1": (at_least(cap, ROUTE["s1_capacity"], alpha_route)
               and at_most(cpu, ROUTE["s1_cpu_relative"], alpha_route)),
        "s2": (at_most(cpu, ROUTE["s2_cpu_relative"], alpha_route)
               and at_least(cap, -ROUTE["s2_capacity_loss"], alpha_route)),
    }


def gates_pass(arm: Dict[str, Any], alpha: float = ALPHA) -> Tuple[bool, Dict[str, bool]]:
    """G1 and G2, each component tested one-sided at `alpha`."""
    return _gates(normalise_arm(arm), _validate_alpha(alpha, "alpha"))


def routes(arm: Dict[str, Any], alpha_route: float = ALPHA_ROUTE) -> Dict[str, bool]:
    """S1 and S2, each at `alpha_route` per component (IUT inside the route)."""
    return _routes(normalise_arm(arm), _validate_alpha(alpha_route, "alpha_route"))


def decide(arm: Dict[str, Any], alpha_route: float = ALPHA_ROUTE) -> Dict[str, Any]:
    """The complete rule: G1 AND G2 AND (S1 OR S2).

    The record says what was validated, not only what was decided: a dataset with
    no provenance is not a validated campaign, and `campaign_validated` is false
    even when every series is well formed.
    """
    normalised = normalise_arm(arm)
    alpha = _validate_alpha(alpha_route, "alpha_route")
    ok_gates, gate_detail = _gates(normalised, ALPHA)
    route_detail = _routes(normalised, alpha)
    discovered = normalised["provenance"] == "campaign" and normalised["seeds"] is not None
    return {"reject": bool(ok_gates and (route_detail["s1"] or route_detail["s2"])),
            "gates": gate_detail, "routes": route_detail,
            "validation": {
                "provenance": normalised["provenance"],
                "n": normalised["n"],
                "seeds": (len(normalised["seeds"][0])
                          if normalised["seeds"] else None),
                "campaign_validated": discovered,
                "note": ("a paired campaign with unique, aligned seeds" if discovered
                         else "not a validated campaign: no provenance and paired "
                              "seeds were declared, so this is a scenario or an "
                              "unlabelled dataset"),
            }}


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


#: The point of the mean at which each route sits exactly on its own boundary.
#: The two sets of values are disjoint (capacity +10 vs -5, CPU +5 % vs -25 %), so
#: no single campaign can put both routes on their boundary simultaneously.
ROUTE_BOUNDARY = {
    "s1": {"capacity_gain": ROUTE["s1_capacity"],
           "cpu_relative": ROUTE["s1_cpu_relative"]},
    "s2": {"capacity_gain": -ROUTE["s2_capacity_loss"],
           "cpu_relative": ROUTE["s2_cpu_relative"]},
}

#: The **crossed** null point.  `capacity_gain = +10` is S1's capacity margin, and at
#: the same time it is far inside S2's capacity alternative (+10 >= -5).
#: `cpu_relative = -0.25` is S2's CPU margin, and at the same time far inside S1's CPU
#: alternative (-25 % <= +5 %).  So at this single mean configuration each route is
#: null through a *different* component:
#:
#:     mu in N1 = {mu_cap <= +10}  U  {mu_cpu >= +5 %}      (S1's null)
#:     mu in N2 = {mu_cpu >= -25 %} U  {mu_cap <= -5}        (S2's null)
#:
#: and the point lies in N1 through capacity and in N2 through CPU.  Both routes can
#: therefore reject at their own marginal level on the same campaign (each still needs
#: its other component to reject, which it does with power near one), which is exactly
#: what makes `P(S1 or S2)` approach `alpha_route + alpha_route`.  The two single-route
#: boundaries cannot show this: there the other route is null through a component far
#: from its margin, so its rejection probability is near zero.
CROSS_BOUNDARY = {"capacity_gain": ROUTE["s1_capacity"],
                  "cpu_relative": ROUTE["s2_cpu_relative"]}

#: Every null point the Monte Carlo evaluates.  `cross` is a mean configuration, not a
#: third hypothesis and not a change to the rule.
BOUNDARIES = {**ROUTE_BOUNDARY, "cross": CROSS_BOUNDARY}

#: What each point's components are doing, kept next to the numbers so the record
#: cannot describe a point as something it is not.
BOUNDARY_DESCRIPTION = {
    "s1": ("S1 at both of its margins (capacity +10, CPU +5 %); S2 is null through "
           "its capacity component (+10 >= -5) far from its margin, so S2 ~ 0"),
    "s2": ("S2 at both of its margins (CPU -25 %, capacity -5); S1 is null through "
           "its capacity component (-5 <= +10) far from its margin, so S1 ~ 0"),
    "cross": ("S1 null through capacity (+10) with its CPU claim in its alternative, "
              "S2 null through CPU (-25 %) with its capacity claim in its alternative: "
              "both routes can reject at their marginal level on the same campaign"),
}

#: The global null of the rule, written out, because the union bound is a statement
#: about it and not about a single route:
#:
#:     H0 = not(G1 and G2)  U  (not S1 and not S2)
#:     not S1 = {mu_cap <  +10} U {mu_cpu >  +5 %}
#:     not S2 = {mu_cpu >  -25 %} U {mu_cap <  -5}
#:
#: The components that can control the type I error are the four one-sided margins
#: (`+10`, `+5 %`, `-25 %`, `-5`), each of which is a boundary of its own component
#: test, plus the crossed configurations where one margin from each route is attained.
NULL_STRUCTURE = {
    "rule": "G1 AND G2 AND (S1 OR S2)",
    "global_null": "not(G1 and G2) OR (not S1 AND not S2)",
    "route_nulls": {
        "s1": [f"capacity_C - capacity_B <= {ROUTE['s1_capacity']}",
               f"CPU_C/CPU_B - 1 >= {ROUTE['s1_cpu_relative']}"],
        "s2": [f"CPU_C/CPU_B - 1 >= {ROUTE['s2_cpu_relative']}",
               f"capacity_C - capacity_B <= {-ROUTE['s2_capacity_loss']}"],
    },
    "frontier_components": [ROUTE["s1_capacity"], ROUTE["s1_cpu_relative"],
                            ROUTE["s2_cpu_relative"], -ROUTE["s2_capacity_loss"]],
    "crossed_point": CROSS_BOUNDARY,
    "note": ("the bound P(reject) <= 2 * alpha_route is pointwise and needs no "
             "identification of which boundary is worst; the crossed point is where "
             "it is approached, because there each route sits on one margin"),
}


def _wilson(k: int, n: int, z: float = 1.959964) -> Tuple[float, float]:
    """Wilson score interval, so a count near zero still has a usable upper limit."""
    if n <= 0:
        return 0.0, 1.0
    p = k / n
    denominator = 1.0 + z * z / n
    centre = (p + z * z / (2.0 * n)) / denominator
    half = z * math.sqrt(p * (1.0 - p) / n + z * z / (4.0 * n * n)) / denominator
    return max(0.0, centre - half), min(1.0, centre + half)


def _rate(k: int, n: int) -> Dict[str, Any]:
    p = (k / n) if n else 0.0
    low, high = _wilson(k, n)
    return {"k": k, "reps": n, "rate": p,
            "se": math.sqrt(max(p * (1.0 - p), 0.0) / n) if n else 0.0,
            "wilson_95": [low, high]}


def boundary_campaign(n: int, reps: int, seed: int, boundary: str,
                      scenario: Dict[str, float] = SCENARIO) -> Dict[str, Any]:
    """Both routes evaluated on **one** campaign per replicate, at one null point.

    The defect this replaces: the previous `type_one_at_margin` drew one arm for
    S1 and a *different* arm for S2 and then counted `a or b`.  That is not the H2
    rule.  The rule evaluates both routes on the same campaign, so the two route
    outcomes are dependent -- they share the capacity and CPU series -- and a union
    of two independent draws is neither the level of the rule nor a conservative
    substitute for it.

    `arms_per_replicate` and `arms_shared_by_routes` are structural witnesses, and
    a test pins them by counting calls to `simulate_arm`.

    `s1` and `s2` place one route on both of its margins and leave the other route
    null far from its margins, so that route's rejection probability is near zero and
    the union there is essentially the single route's level.  `cross` places each
    route on one of its margins and the other component in its alternative, so both
    routes can reject at their own marginal level on the same campaign: that is where
    the union approaches `2 * alpha_route`.  What is measured here is the per-route
    level and the union *at that point*; the guarantee over the whole null is the
    Bonferroni theorem recorded by `union_at_margin`.
    """
    if boundary not in BOUNDARIES:
        raise InputError(f"boundary must be one of {tuple(BOUNDARIES)}, "
                         f"got {boundary!r}")
    effect = dict(BOUNDARIES[boundary])
    rng = random.Random(seed)
    counts = {"s1": 0, "s2": 0, "either": 0, "both": 0, "gates": 0, "decision": 0}
    for _ in range(reps):
        arm = simulate_arm(n, rng, scenario, effect)
        arm["provenance"] = "synthetic"
        normalised = normalise_arm(arm)
        ok_gates, _detail = _gates(normalised, ALPHA)
        decided = _routes(normalised, ALPHA_ROUTE)
        s1, s2 = decided["s1"], decided["s2"]
        counts["gates"] += int(ok_gates)
        counts["s1"] += int(s1)
        counts["s2"] += int(s2)
        counts["either"] += int(s1 or s2)
        counts["both"] += int(s1 and s2)
        counts["decision"] += int(ok_gates and (s1 or s2))
    return {
        "boundary": boundary,
        "boundary_effect": effect,
        "boundary_description": BOUNDARY_DESCRIPTION[boundary],
        "n": n,
        "alpha": ALPHA,
        "alpha_route": ALPHA_ROUTE,
        "arms_per_replicate": 1,
        "arms_shared_by_routes": True,
        "routes": {key: _rate(counts[key], reps) for key in ("s1", "s2", "either", "both")},
        "gates": _rate(counts["gates"], reps),
        "decision": _rate(counts["decision"], reps),
        "method": ("one campaign per replicate, both routes evaluated on it with the "
                   "real one-sided t-tests and the declared SCENARIO noise"),
    }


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
    """The arithmetic of `S1 OR S2`, drawn from Bernoulli variables.

    This is deliberately **not** evidence about the H2 rule.  It draws two
    independent coins with probability `alpha_per_route` and counts the union, so
    it reproduces `1 - (1 - a)^2` (or `a` when the routes are perfectly dependent)
    by construction.  It is kept because the split of alpha is often justified with
    this number, and because a reader should be able to see that the number is
    arithmetic and not a simulation finding.  The bound the rule actually relies on
    is Bonferroni, which needs no independence; the non-vacuous Monte Carlo is
    `boundary_campaign` / `union_at_margin`, which draw one campaign per replicate
    and evaluate the real one-sided tests on it.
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
            "se": math.sqrt(max(p * (1 - p), 0.0) / reps),
            "note": ("arithmetic on two Bernoulli variables, not a property of the "
                     "H2 tests; see union_at_margin for the boundary Monte Carlo")}


def union_at_margin(n: int, reps: int, seed: int,
                    scenario: Dict[str, float] = SCENARIO) -> Dict[str, Any]:
    """Level of the full rule: a theorem, plus a joint Monte Carlo at three points.

    What is proved, and needs no simulation:

    * S1 and S2 are intersection-union tests.  Each rejects only when **both** of
      its one-sided components reject, and each component runs at `alpha_route`,
      so `P(S_k) <= alpha_route` at every point of that route's null.
    * `reject` implies `S1 or S2`, and the gates only remove rejections.
    * Therefore `P(reject) <= P(S1) + P(S2) <= 2 * alpha_route = alpha` at every
      point of H0, for any dependence between the routes.  Dependence changes the
      value of the union, not the validity of the bound.

    That argument is **conditional on the marginal validity of each component test**:
    it bounds the error of combining them, not the error of the t approximation
    inside them.  `t_test_assumptions` states what the approximation needs, and
    `t_test_is_not_a_universal_guarantee` says what it does not cover.

    What is simulated, and is local evidence rather than a guarantee: one campaign
    per replicate at three mean configurations -- S1's boundary, S2's boundary and
    the crossed point -- with both routes evaluated on that same campaign
    (`boundary_campaign`).  The crossed point is in the null of both routes through
    different components, and it is where the union approaches `2 * alpha_route`; a
    probe that only visits the two single-route boundaries reports a level near
    `alpha_route**2` and understates the bound's tightness.  The supremum over the
    whole null surface is **not** simulated.

    `independent_union_if_each_level_is_attained` is reported for reference only:
    it is the arithmetic value of `1 - (1 - alpha_route)^2` under independence, not
    an upper bound and not the rule's level.  The bound is `bonferroni_bound`.
    """
    at_s1 = boundary_campaign(n, reps, seed, "s1", scenario)
    at_s2 = boundary_campaign(n, reps, seed + 1, "s2", scenario)
    at_cross = boundary_campaign(n, reps, seed + 2, "cross", scenario)
    points = {"s1": at_s1, "s2": at_s2, "cross": at_cross}
    worst = max(points, key=lambda key: points[key]["routes"]["either"]["rate"])
    return {
        "n": n, "reps": reps, "alpha": ALPHA, "alpha_route": ALPHA_ROUTE,
        "at_boundary": points,
        # Kept under their old names so a reader of the audit record finds them.
        "per_route": {"s1": at_s1["routes"]["s1"], "s2": at_s2["routes"]["s2"],
                      "cross": {"s1": at_cross["routes"]["s1"],
                                "s2": at_cross["routes"]["s2"]}},
        "either": {"s1": at_s1["routes"]["either"],
                   "s2": at_s2["routes"]["either"],
                   "cross": at_cross["routes"]["either"]},
        "null_structure": NULL_STRUCTURE,
        "crossed_point": {
            "effect": CROSS_BOUNDARY,
            "why": BOUNDARY_DESCRIPTION["cross"],
            "union": at_cross["routes"]["either"],
            "both_routes": at_cross["routes"]["both"],
            # A point estimate can land a little above alpha by sampling noise alone;
            # the bound is a theorem, so what is reported is the estimate with its
            # interval and its distance to the bound in standard errors, not a flag
            # that would read as "the level was exceeded".
            "distance_to_bound_in_se": (
                ((ALPHA - at_cross["routes"]["either"]["rate"])
                 / at_cross["routes"]["either"]["se"])
                if at_cross["routes"]["either"]["se"] else None),
        },
        "worst_observed_point": {"boundary": worst,
                                 **points[worst]["routes"]["either"]},
        "bonferroni_bound": 2.0 * ALPHA_ROUTE,
        "bound_is_a_theorem": True,
        "bound_is_conditional_on_marginal_validity": True,
        "bound_assumptions": ["each route component is a one-sided test at alpha_route",
                              "each component test is *valid* at alpha_route, i.e. the t "
                              "approximation holds for that component's null",
                              "S1 and S2 are intersection-union tests, so their level "
                              "is bounded by the level of a component at any point "
                              "where that component is null",
                              "reject implies S1 or S2; the gates can only remove "
                              "rejections"],
        "t_test_assumptions": [
            "paired per-seed differences (capacity_C - capacity_B, CPU_C/CPU_B - 1)",
            "independent seeds within an arm",
            "the mean of the differences is approximately normal; n = 41 makes this a "
            "central-limit approximation, not an identity",
            "the variance is estimated from the same sample (t, not z): exact only "
            "under normality",
        ],
        "t_test_is_not_a_universal_guarantee": (
            "a skewed, heavy-tailed or dependent distribution can make the nominal "
            "level wrong: the t distribution is exact under normality and is a "
            "central-limit approximation otherwise, and no real H2 data exist to check "
            "it, so REF-H2-POWER and REF-DIST-CR stay blocked"),
        "dependence_between_routes": ("kept: both routes share the capacity and CPU "
                                      "series of the same campaign; the bound does not "
                                      "need independence"),
        "independent_union_if_each_level_is_attained":
            1.0 - (1.0 - ALPHA_ROUTE) ** 2,
        "independent_union_is_not_a_bound": True,
        "measured_at": ["S1 boundary (capacity +10, CPU +5 %)",
                        "S2 boundary (capacity -5, CPU -25 %)",
                        "crossed null (capacity +10, CPU -25 %)"],
        "not_measured": ("the supremum over the whole null surface; three points, one of "
                         "which approaches the bound, are not a maximum over the null, "
                         "and the guarantee everywhere is the Bonferroni theorem, not a "
                         "simulation result"),
        "method": ("joint Monte Carlo: one campaign per replicate, both routes on the "
                   "same observations, real one-sided t-tests, three null points"),
    }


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
        "union_at_margin_n41": union_at_margin(41, max(reps // 2, 200), 13),
        "capacity_sensitivity": capacity_sensitivity(max(reps // 4, 150)),
        "power": scenario_sensitivity(41, max(reps // 4, 200)),
        "h1_sequence": h1_sequence(0.876),
        "status": {
            "rule_reconstruction": "derived from HYPOTHESIS_MATRIX §2 and ARCHITECTURE §5.8",
            "type_one_of_union": "Bonferroni theorem (2*alpha_route = alpha, no "
                                 "independence needed) plus a joint boundary Monte Carlo "
                                 "of the real route tests on one campaign per replicate",
            "union_arithmetic_is_not_evidence": ("route_union_type_one draws Bernoulli "
                                                 "variables and reproduces its own "
                                                 "analytic value by construction"),
            "boundary_simulation_is_local": ("three null points are visited, including "
                                             "the crossed point where the union "
                                             "approaches the bound; that is not a "
                                             "maximum over the null"),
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
