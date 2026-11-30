#!/usr/bin/env python3
"""Validate a manifest against the engine and the results file it describes.

This is the cheap integrity check used by the fast workflow and by the full
reproduction job before any hash is compared across runners.  It does not
recompute a single statistic: it checks that the JSON is internally consistent
with the recorded engine, that every expected block is present, and that every
minimum-size search kept its parameters and its full integer trace.

A manifest is evidence of **provenance and integrity**, not a proof of
statistical validity.  Passing this check says "this file is the file that was
produced by this engine with these parameters"; it says nothing about whether
the model is true.

Checks, each reported separately and each failing independently:

  engine hash        sha256(omega_sim.py) == manifest.engine_sha256
                     == results._meta.script_sha256
  results hash       sha256(results file) == manifest.results_file_sha256
  body hash          sha256(body without _meta.results_body_sha256)
                     == _meta.results_body_sha256
                     == manifest.results_body_sha256_recorded_in_meta
  block inventory    the manifest lists exactly the expected blocks, every one
                     of them exists in the results file, and no manifest block
                     is invented.  Blocks present in the results but not covered
                     by the manifest are reported as unhashed, not silently
                     accepted as covered.
  block hashes       every listed block matches its hash (sorted-key JSON,
                     indent 1)
  cell inventory     the set of cell paths in the manifest equals the set of
                     cells in the results file: a cell that disappeared and a
                     cell that appeared both fail.  Every recorded k, n, p,
                     status, interval and `wilson_informative` flag must match
                     the results file exactly.
  cell validity      one contract per denominator, with no mixing (OMEGA3-013):
                       n > 0  status "estimated", p finite in [0,1] and equal
                              to k/n, interval informative, lower <= p <= upper
                       n = 0  k = 0, p is null, status
                              "undefined_no_observations", interval [0,1] and
                              `wilson_informative` false
                     An empty denominator is kept and reported as the declared
                     no-observation representation; it is never read as a rate
                     of zero, and an arbitrary p, a missing status, an invented
                     interval or a changed count in such a cell fails.
  minimum searches   every search carries its parameters, step == 1, its trace
                     is the full run of consecutive integers from n_lo to
                     n_hi, the point and the Wilson size both lie in the trace,
                     and the Wilson size is not smaller than the point.
  finiteness         no float anywhere in the results file is NaN or infinite.

Exit status is 1 if any check fails.

Usage:
    python verify_manifest.py [--json results/omega2_results.json]
                              [--manifest results/omega2_manifest.json]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sys
from typing import Any, Dict, List, Sequence, Tuple

HERE = os.path.dirname(os.path.abspath(__file__))
# The complete inventory of top-level blocks, declared here rather than read from
# the file so that a block that disappears or appears fails.  It is the same list
# `make_manifest.py` hashes; the two are compared by the tests.
BLOCKS = ("adaptive_correlation", "bias", "branch_prob", "branch_prob_at_inferred",
          "calibrated", "calibrated_legit", "conj_A", "conj_B", "conj_vd035",
          "estimand", "fb_minn", "fb_sensitivity", "formulations_error",
          "formulations_null", "formulations_plan", "globalnull", "holm_main_n34",
          "holm_sweep", "inferred_sd0", "measure_error", "measure_error_boundary",
          "minn", "minn_conj_A", "minn_conj_A_vd035", "minn_conj_B", "pilot",
          "ratio_model_diagnostics", "robustness_sd0", "split", "threshold_map",
          "typeI_grid")

# Declared exceptions to the individual hashes.  Empty: no block is left out.
EXCLUDED_BLOCKS: Dict[str, str] = {}

# Parameters a minimum-size search must carry for its result to be meaningful.
REQUIRED_PARAMS = ("alpha", "estimand", "measure_sd", "step", "target", "reps")

# The two cell states of the OMEGA-3 contract (OMEGA3-013).  Declared here rather
# than imported from the engine: this verifier must not depend on the code it
# checks.
ESTIMATED = "estimated"
NO_OBSERVATIONS = "undefined_no_observations"
NON_INFORMATIVE_INTERVAL = [0.0, 1.0]


def sha256_file(path: str) -> str:
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def sha256_obj(obj: Any) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, indent=1).encode("utf-8")).hexdigest()


def walk_cells(obj: Any, path: str = "") -> List[Tuple[str, Dict[str, Any]]]:
    """Every dict that looks like a cell (it has k, n and p), with its path."""
    out: List[Tuple[str, Dict[str, Any]]] = []
    if isinstance(obj, dict):
        if {"k", "n", "p"} <= set(obj):
            out.append((path or "/", obj))
        else:
            for key, value in obj.items():
                out.extend(walk_cells(value, f"{path}/{key}"))
    elif isinstance(obj, list):
        for i, value in enumerate(obj):
            out.extend(walk_cells(value, f"{path}/{i}"))
    return out


def as_int_list(trace: Any) -> List[int]:
    """Trace keys arrive as strings from JSON, or as ints from a dict."""
    if isinstance(trace, dict):
        keys: Sequence[Any] = list(trace)
    else:
        keys = list(trace or [])
    try:
        return [int(k) for k in keys]
    except (TypeError, ValueError):
        return []


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--json", default=os.path.join(HERE, "results", "omega2_results.json"))
    ap.add_argument("--manifest", default=os.path.join(HERE, "results", "omega2_manifest.json"))
    a = ap.parse_args(argv)

    with open(a.json, encoding="utf-8") as fh:
        data = json.load(fh)
    with open(a.manifest, encoding="utf-8") as fh:
        man = json.load(fh)
    meta = data.get("_meta") or {}
    failures: List[str] = []

    def check(name: str, ok: bool, detail: str) -> None:
        print(f"{'ok  ' if ok else 'FAIL'}  {name}: {detail}")
        if not ok:
            failures.append(name)

    # -- engine, file and body hashes --------------------------------------
    engine = sha256_file(os.path.join(HERE, "omega_sim.py"))
    check("engine hash",
          engine == man.get("engine_sha256") == meta.get("script_sha256"),
          f"engine={engine[:16]} manifest={str(man.get('engine_sha256'))[:16]} "
          f"meta={str(meta.get('script_sha256'))[:16]}")

    results_sha = sha256_file(a.json)
    check("results hash", results_sha == man.get("results_file_sha256"),
          f"file={results_sha[:16]} manifest={str(man.get('results_file_sha256'))[:16]}")

    # `omega_sim.py` hashes the whole object *before* writing the body hash into
    # `_meta`, so the reconstruction keeps `_meta` and removes only that field.
    body = {k: (dict(v) if isinstance(v, dict) else v) for k, v in data.items()}
    body["_meta"].pop("results_body_sha256", None)
    body_sha = hashlib.sha256(json.dumps(body, indent=1, sort_keys=True).encode("utf-8")).hexdigest()
    check("body hash", body_sha == meta.get("results_body_sha256")
          == man.get("results_body_sha256_recorded_in_meta"),
          f"body={body_sha[:16]} meta={str(meta.get('results_body_sha256'))[:16]}")

    # -- block inventory ----------------------------------------------------
    listed = set(man.get("blocks") or {})
    expected = set(BLOCKS) | set(EXCLUDED_BLOCKS)
    present = set(data) - {"_meta"}
    missing_in_data = sorted(expected - present)
    missing_in_manifest = sorted(set(BLOCKS) - listed)
    invented = sorted(listed - set(BLOCKS))
    unclassified = sorted(present - expected)
    absent = sorted(expected - present)
    coverage = man.get("block_coverage") or {}
    declared_hashed = set(coverage.get("hashed") or [])
    declared_excluded = dict(coverage.get("excluded") or {})
    check("block inventory",
          not missing_in_data and not missing_in_manifest and not invented
          and not unclassified and not absent
          and declared_hashed == set(BLOCKS) and declared_excluded == EXCLUDED_BLOCKS
          and coverage.get("blocks_in_results") == len(present)
          and bool(coverage.get("rule")),
          f"expected={len(expected)} hashed={len(BLOCKS)} excluded={len(EXCLUDED_BLOCKS)} "
          f"listed={len(listed)} in_file={len(present)}; "
          f"missing_from_file={missing_in_data} missing_from_manifest={missing_in_manifest} "
          f"listed_but_not_hashed={invented} block_in_neither_list={unclassified}; "
          f"declared_hashed_differs={sorted(declared_hashed ^ set(BLOCKS))} "
          f"declared_excluded_differs={sorted(set(declared_excluded) ^ set(EXCLUDED_BLOCKS))}")

    bad_blocks = [b for b in BLOCKS if b in data
                  and sha256_obj(data[b]) != (man.get("blocks") or {}).get(b, {}).get("sha256")]
    check("block hashes", not bad_blocks and len(BLOCKS) == len(set(BLOCKS)),
          f"{len(BLOCKS)} blocks hashed individually ({len(EXCLUDED_BLOCKS)} declared "
          f"excluded), mismatched={bad_blocks}")

    # -- cell inventory -----------------------------------------------------
    walked = walk_cells({k: data[k] for k in BLOCKS if k in data})
    walked_by_path = {path: cell for path, cell in walked}
    recorded = {entry.get("path"): entry for entry in (man.get("cells") or [])
                if isinstance(entry, dict)}
    missing_cells = sorted(set(walked_by_path) - set(recorded))
    extra_cells = sorted(set(recorded) - set(walked_by_path))
    differing = []
    for path in sorted(set(walked_by_path) & set(recorded)):
        cell, entry = walked_by_path[path], recorded[path]
        if (entry.get("k") != cell.get("k") or entry.get("n") != cell.get("n")
                or entry.get("p") != cell.get("p")
                or entry.get("status") != cell.get("status")
                or entry.get("wilson_informative") != cell.get("wilson_informative")
                or list(entry.get("wilson") or []) != list(cell.get("wilson") or [])):
            differing.append(path)
    check("cell inventory",
          not missing_cells and not extra_cells and not differing
          and len(recorded) == man.get("cell_count") == len(walked),
          f"walked={len(walked)} manifest={len(recorded)} "
          f"cell_count={man.get('cell_count')}; missing={missing_cells[:3]} "
          f"extra={extra_cells[:3]} differing={differing[:3]}")

    # -- cell validity ------------------------------------------------------
    invalid: List[str] = []
    unestimable: List[str] = []
    for path, cell in walked:
        k, n, p = cell.get("k"), cell.get("n"), cell.get("p")
        wilson = cell.get("wilson")
        status = cell.get("status")
        informative = cell.get("wilson_informative")
        if not isinstance(k, int) or isinstance(k, bool) \
                or not isinstance(n, int) or isinstance(n, bool):
            invalid.append(f"{path}: k or n is not an integer")
            continue
        if n < 0:
            invalid.append(f"{path}: negative denominator n={n}")
            continue
        if n == 0:
            # The declared no-observation representation, and nothing else.
            unestimable.append(path)
            if k != 0:
                invalid.append(f"{path}: n=0 with k={k}")
            if p is not None:
                invalid.append(f"{path}: n=0 must publish p=null, got {p!r}")
            if status != NO_OBSERVATIONS:
                invalid.append(f"{path}: n=0 status={status!r} (expected {NO_OBSERVATIONS!r})")
            if informative is not False:
                invalid.append(f"{path}: n=0 with wilson_informative={informative!r} "
                               "(a [0,1] interval estimates nothing)")
            if not isinstance(wilson, list) or len(wilson) != 2 \
                    or list(wilson) != [0.0, 1.0]:
                invalid.append(f"{path}: n=0 interval {wilson!r} (expected the "
                               "non-informative [0.0, 1.0])")
            continue
        # n > 0: an estimated cell, and nothing of the no-observation branch.
        if status != ESTIMATED:
            invalid.append(f"{path}: n={n} status={status!r} (expected {ESTIMATED!r})")
        if informative is not True:
            invalid.append(f"{path}: n={n} with wilson_informative={informative!r}")
        if not 0 <= k <= n:
            invalid.append(f"{path}: k={k} outside [0, {n}]")
            continue
        if not isinstance(p, (int, float)) or isinstance(p, bool) or not math.isfinite(p):
            invalid.append(f"{path}: p={p!r} is not finite")
            continue
        if not 0.0 <= p <= 1.0:
            invalid.append(f"{path}: p={p} outside [0,1]")
        if abs(p - k / n) > 1e-12:
            invalid.append(f"{path}: p={p} is not k/n={k / n}")
        if not isinstance(wilson, list) or len(wilson) != 2:
            invalid.append(f"{path}: no two-element interval")
            continue
        lo, hi = wilson
        if not all(isinstance(x, (int, float)) and not isinstance(x, bool)
                   and math.isfinite(x) for x in (lo, hi)):
            invalid.append(f"{path}: interval is not finite")
        elif not (0.0 <= lo <= p + 1e-12 and p - 1e-12 <= hi <= 1.0):
            invalid.append(f"{path}: interval [{lo}, {hi}] does not contain p={p}")
    check("cell validity", not invalid,
          f"{len(walked)} cells; invalid={invalid[:5]}"
          + (f"; {len(unestimable)} cell(s) declared undefined_no_observations "
             f"(kept, not read as zero): {unestimable[:3]}" if unestimable else ""))

    # -- minimum searches ---------------------------------------------------
    minima = man.get("minimum_searches") or {}
    expected_searches = {f"{block}/{name}" for block in ("minn", "fb_minn")
                         for name in (data.get(block) or {})}
    min_problems: List[str] = []
    if set(minima) != expected_searches:
        min_problems.append(f"search set differs: missing={sorted(expected_searches - set(minima))} "
                            f"extra={sorted(set(minima) - expected_searches)}")
    for name, entry in minima.items():
        params = entry.get("params") or {}
        absent = [key for key in REQUIRED_PARAMS if key not in params]
        if absent:
            min_problems.append(f"{name}: params lack {absent}")
        if entry.get("step") != 1:
            min_problems.append(f"{name}: step={entry.get('step')} (expected 1)")
        if params.get("step") not in (None, 1):
            min_problems.append(f"{name}: params.step={params.get('step')}")
        trace = as_int_list(entry.get("trace_n"))
        point, wilson_lower = entry.get("point"), entry.get("wilson_lower")
        if not trace:
            min_problems.append(f"{name}: empty trace")
            continue
        if sorted(trace) != list(range(min(trace), max(trace) + 1)):
            min_problems.append(f"{name}: trace skips integers")
        if params.get("n_lo") is not None and min(trace) != int(params["n_lo"]):
            min_problems.append(f"{name}: trace starts at {min(trace)}, "
                                f"params.n_lo={params['n_lo']}")
        # The search stops as soon as both the point and the Wilson size are
        # found, so the trace ends before the declared upper bound; it may
        # never run past it, and it must reach both recorded sizes.
        if params.get("n_hi") is not None and max(trace) > int(params["n_hi"]):
            min_problems.append(f"{name}: trace ends at {max(trace)}, beyond "
                                f"params.n_hi={params['n_hi']}")
        if point not in trace:
            min_problems.append(f"{name}: point {point} is not in the trace")
        if wilson_lower not in trace:
            min_problems.append(f"{name}: Wilson size {wilson_lower} is not in the trace")
        if isinstance(point, int) and isinstance(wilson_lower, int) and wilson_lower < point:
            min_problems.append(f"{name}: Wilson size {wilson_lower} < point {point}")
        for label, value in (("point", point), ("Wilson size", wilson_lower)):
            if isinstance(value, int) and value > max(trace):
                min_problems.append(f"{name}: {label} {value} is beyond the trace")
    check("minimum searches", bool(minima) and not min_problems,
          f"{len(minima)} searches; problems={min_problems[:5]}")

    # -- finiteness ---------------------------------------------------------
    non_finite: List[str] = []

    def scan(obj: Any, path: str) -> None:
        if isinstance(obj, dict):
            for key, value in obj.items():
                scan(value, f"{path}/{key}")
        elif isinstance(obj, list):
            for i, value in enumerate(obj):
                scan(value, f"{path}/{i}")
        elif isinstance(obj, float) and not math.isfinite(obj):
            non_finite.append(f"{path}={obj!r}")

    scan(data, "")
    check("finite values", not non_finite,
          f"non-finite values: {non_finite[:5]}" if non_finite else "every float is finite")

    print(f"\n{len(failures)} failed check(s)")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
