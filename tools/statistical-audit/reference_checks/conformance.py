#!/usr/bin/env python3
"""Conformance of the *recorded* results with an independent recomputation.

`checks.py` validates the mathematics on its own test data.  This module
validates the artifact the documents quote, `results/omega2_results.json`,
without importing the engine that produced it: it reads the JSON, recomputes
what can be recomputed from the recorded counts with `reference_math`, and
compares.

What can be established this way, and what cannot:

  can      every Wilson interval, from its own k and n
           every proportion p, from its own k and n
           every theoretical correlation matrix: determinant and eigenvalues
           the identity that defines the ratio model's tail constant
           the internal consistency of every count

  cannot   that a count is the right count -- that requires re-running the
           generator, and re-running the audited code is not an independent
           check of it.  Those claims stay PENDING (see `REF-ENGINE-MIN`).

Usage:
    python reference_checks/conformance.py [--json results/omega2_results.json]
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
from typing import Any, Dict, List, Optional, Sequence, Tuple

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import reference_math as rm  # noqa: E402

Z95 = 1.959963984540054
WILSON_TOL = 1e-12      # both routes are closed-form algebra in double precision
ESTIMATED = "estimated"
NO_OBSERVATIONS = "undefined_no_observations"
EIGEN_TOL = 1e-9        # reported eigenvalues are rounded at ~1e-16 per entry
PROPORTION_TOL = 1e-12
CORR_TOL = 1e-2         # pooled correlation over replicates x n observations


def walk_cells(obj: Any, path: str = "") -> List[Tuple[str, Dict[str, Any]]]:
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


def check_wilson_and_proportions(data: Dict[str, Any]) -> Tuple[Optional[bool], str, Optional[float]]:
    body = {k: v for k, v in data.items() if k != "_meta"}
    cells = walk_cells(body)
    problems: List[str] = []
    empty: List[str] = []
    worst = 0.0
    for path, cell in cells:
        k, n, p = cell["k"], cell["n"], cell["p"]
        if not isinstance(k, int) or not isinstance(n, int):
            problems.append(f"{path}: k/n are not integers")
            continue
        if n == 0:
            # No observation fell in the denominator, so there is no proportion
            # to reconstruct.  The only accepted representation is the explicit
            # one (OMEGA3-013): k = 0, p = null, status
            # `undefined_no_observations` and a [0,1] interval flagged as
            # non-informative.  A numeric p here is a fabricated rate and fails.
            empty.append(f"{path} (k={k}, p={p!r}, status={cell.get('status')!r})")
            if k != 0:
                problems.append(f"{path}: empty denominator with k={k}")
            if p is not None:
                problems.append(f"{path}: empty denominator publishes p={p!r}, "
                                "which is not an estimated probability")
            if cell.get("status") != NO_OBSERVATIONS:
                problems.append(f"{path}: empty denominator without the explicit "
                                f"status {NO_OBSERVATIONS!r}")
            if cell.get("wilson_informative") is not False:
                problems.append(f"{path}: empty denominator whose interval is not "
                                "flagged as non-informative")
            if cell.get("wilson") != [0.0, 1.0]:
                problems.append(f"{path}: empty denominator with an invented "
                                f"interval {cell.get('wilson')!r}")
            continue
        if not 0 <= k <= n:
            problems.append(f"{path}: {k} outside [0, {n}]")
            continue
        if cell.get("status") != ESTIMATED:
            problems.append(f"{path}: estimated cell without status {ESTIMATED!r}")
        if cell.get("wilson_informative") is not True:
            problems.append(f"{path}: estimated cell whose interval is not flagged "
                            "as informative")
        if not isinstance(p, (int, float)) or isinstance(p, bool):
            problems.append(f"{path}: p={p!r} is not a number")
            continue
        if abs(p - k / n) > PROPORTION_TOL:
            problems.append(f"{path}: p={p} != k/n={k / n}")
        wilson = cell.get("wilson")
        if not isinstance(wilson, list) or len(wilson) != 2:
            problems.append(f"{path}: no two-element Wilson interval")
            continue
        lo, hi = wilson
        r_lo, r_hi = rm.wilson_by_score_quadratic(k, n, Z95)
        worst = max(worst, abs(lo - r_lo), abs(hi - r_hi))
        if abs(lo - r_lo) > WILSON_TOL or abs(hi - r_hi) > WILSON_TOL:
            problems.append(f"{path}: wilson [{lo}, {hi}] != [{r_lo}, {r_hi}]")
    ok = not problems
    detail = (f"{len(cells)} cells; worst |interval - reconstruction| = {worst:.3e}; "
              f"problems={problems[:3]}{' ...' if len(problems) > 3 else ''}")
    if empty:
        detail += (f"; {len(empty)} empty-denominator cell(s) kept with p = null and "
                   f"status {NO_OBSERVATIONS}: {empty[:3]}")
    return ok, detail, worst


def check_theoretical_matrices(data: Dict[str, Any]) -> Tuple[Optional[bool], str]:
    """Every recorded theoretical correlation matrix must be PSD and self-consistent."""
    found = 0
    problems: List[str] = []
    worst_eigen = 0.0
    for block, value in data.items():
        if block == "_meta" or not isinstance(value, dict):
            continue
        for name, entry in value.items():
            if not isinstance(entry, dict):
                continue
            matrix = entry.get("corr_matrix_theoretical")
            if matrix is None:
                continue
            found += 1
            path = f"{block}/{name}"
            a, b, c = matrix[0][1], matrix[0][2], matrix[1][2]
            if abs(matrix[1][0] - a) > 1e-12 or abs(matrix[2][0] - b) > 1e-12 \
                    or abs(matrix[2][1] - c) > 1e-12:
                problems.append(f"{path}: matrix is not symmetric")
            if max(abs(matrix[i][i] - 1.0) for i in range(3)) > 1e-12:
                problems.append(f"{path}: diagonal is not 1")
            det = rm.det3_by_cofactor(matrix)
            if det < -1e-12:
                problems.append(f"{path}: determinant {det:.3e} is negative")
            eigenvalues = rm.eigenvalues_symmetric(matrix)
            recorded = entry.get("corr_matrix_min_eigenvalue")
            if isinstance(recorded, (int, float)):
                worst_eigen = max(worst_eigen, abs(eigenvalues[0] - recorded))
                if abs(eigenvalues[0] - recorded) > EIGEN_TOL:
                    problems.append(f"{path}: min eigenvalue {eigenvalues[0]:.6f} "
                                    f"!= recorded {recorded:.6f}")
            # the generated correlation, if recorded, must sit near the declared one
            generated = entry.get("corr_cr_vd_generated")
            if isinstance(generated, (int, float)):
                target = entry.get("rho_cr_vd_target", c)
                if abs(generated - target) > CORR_TOL:
                    problems.append(f"{path}: generated corr {generated:.4f} is far "
                                    f"from the declared {target}")
            # corr(CR, VD) is the (1,2) entry of the declared matrix
            if abs(c - entry.get("rho_cr_vd_target", c)) > 1e-12:
                problems.append(f"{path}: declared matrix disagrees with the target")
    return not problems, (f"{found} matrices; worst |recomputed - recorded| eigenvalue "
                          f"= {worst_eigen:.3e}; problems={problems[:3]}")


def check_ratio_tail_identity(data: Dict[str, Any]) -> Tuple[Optional[bool], str]:
    """tail constant = 2 * f_S0(0) * E|dS|, and the density is the normal one."""
    moments = data.get("ratio_model_diagnostics", {}).get("moments")
    if not isinstance(moments, dict):
        return None, "block `ratio_model_diagnostics` absent: nothing to check"
    phi0 = moments.get("phi_s0_at_0")
    e_abs = moments.get("e_abs_ds")
    tail = moments.get("tail_constant_2_phi0_e_abs_ds")
    problems = []
    if not all(isinstance(x, (int, float)) for x in (phi0, e_abs, tail)):
        return False, "the moments block is incomplete"
    expected = 2.0 * phi0 * e_abs
    if abs(tail - expected) > 1e-12 * max(1.0, abs(tail)):
        problems.append(f"tail {tail!r} != 2 f(0) E|dS| = {expected!r}")
    if moments.get("e_cr") != "undefined (does not exist)":
        problems.append("E[CR] is not marked undefined")
    if moments.get("var_cr") != "undefined (does not exist)":
        problems.append("Var[CR] is not marked undefined")
    if not (0.0 < phi0):
        problems.append("f_S0(0) is not positive, so the divergence argument does not apply")
    return not problems, "; ".join(problems) or \
        f"identity holds; f(0)={phi0:.6e} > 0, E[CR] and Var[CR] marked undefined"


def check_inventory(data: Dict[str, Any]) -> Tuple[Optional[bool], str]:
    """Every number in the document must be finite; the block inventory is stable."""
    problems: List[str] = []
    count = 0

    def walk(obj: Any, path: str) -> None:
        nonlocal count
        if isinstance(obj, dict):
            for key, value in obj.items():
                walk(value, f"{path}/{key}")
        elif isinstance(obj, list):
            for i, value in enumerate(obj):
                walk(value, f"{path}/{i}")
        elif isinstance(obj, bool) or obj is None or isinstance(obj, str):
            return
        elif isinstance(obj, (int, float)):
            count += 1
            if isinstance(obj, float) and not math.isfinite(obj):
                problems.append(f"{path}: non-finite {obj!r}")

    walk(data, "")
    blocks = [k for k in data if k != "_meta"]
    expected = {"holm_main_n34", "conj_A", "conj_B", "branch_prob", "globalnull",
                "formulations_plan", "formulations_error", "minn", "fb_minn",
                "fb_sensitivity", "measure_error", "measure_error_boundary",
                "estimand", "ratio_model_diagnostics", "adaptive_correlation",
                "robustness_sd0"}
    missing = sorted(expected - set(blocks))
    if missing:
        problems.append(f"missing blocks: {missing}")
    return not problems, "; ".join(problems) or \
        f"{len(blocks)} blocks, {count} finite numbers, no missing block"


CONFORMANCE: List[Dict[str, Any]] = [
    {
        "id": "CONF-WILSON",
        "claim": "Every recorded Wilson interval is the score interval of its own k and n.",
        "equation": "(n + z^2) p0^2 - (2 n p_hat + z^2) p0 + n p_hat^2 = 0",
        "method": "quadratic solver on the recorded k and n; the engine is not imported",
        "data": "every cell of results/omega2_results.json",
        "tolerance": "1e-12",
    },
    {
        "id": "CONF-MATRIX",
        "claim": "Every recorded theoretical correlation matrix is PSD and self-consistent.",
        "equation": "det >= 0; min eigenvalue equals the recorded value; off-diagonals match the target",
        "method": "cofactor determinant and numpy eigenvalues",
        "data": "blocks with `corr_matrix_theoretical`",
        "tolerance": f"1e-9 on eigenvalues, {CORR_TOL} on the generated correlation",
    },
    {
        "id": "CONF-RATIO",
        "claim": "The ratio model's tail constant equals 2 f_S0(0) E|dS| and the moment is marked undefined.",
        "equation": "tail = 2 * phi_S0(0) * E|dS|",
        "method": "the identity recomputed from the recorded factors",
        "data": "block `ratio_model_diagnostics`",
        "tolerance": "1e-12 (identity on recorded numbers)",
    },
    {
        "id": "CONF-INVENTORY",
        "claim": "The recorded document is complete and contains no non-finite number.",
        "equation": "every float is finite; all quoted blocks are present",
        "method": "a structural walk of the whole document",
        "data": "results/omega2_results.json",
        "tolerance": "exact",
    },
]


def run(json_path: str, verbose: bool = True) -> Tuple[int, int]:
    with open(json_path, encoding="utf-8") as fh:
        data = json.load(fh)
    results: List[Tuple[Dict[str, Any], Any, str]] = []
    ok, detail, _worst = check_wilson_and_proportions(data)
    results.append((CONFORMANCE[0], ok, detail))
    results.append((CONFORMANCE[1], *check_theoretical_matrices(data)))
    results.append((CONFORMANCE[2], *check_ratio_tail_identity(data)))
    results.append((CONFORMANCE[3], *check_inventory(data)))

    passed = failed = 0
    for entry, ok, detail in results:
        if ok is None:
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
            print(f"        result   : {detail}")
    return passed, failed


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--json", default=os.path.join(os.path.dirname(HERE), "results",
                                                   "omega2_results.json"))
    a = ap.parse_args(argv)
    passed, failed = run(a.json)
    print(f"\n{passed} conformance check(s) passed, {failed} failed")
    print("Provenance is certified by the manifest; conformance here means the "
          "recorded numbers are internally correct, not that the model is true.")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
