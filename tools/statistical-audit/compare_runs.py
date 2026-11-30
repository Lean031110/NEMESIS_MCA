#!/usr/bin/env python3
"""Compare two runs of `omega_sim.py` without confusing rounding with a defect.

The full body hash is a `repr`-level hash: two runners that perform the same
arithmetic can differ in the last bit of a correlation or of a t quantile,
because NumPy's reductions and the platform libm are not bit-identical across
CPU models.  A difference of that kind is not a difference in the results; a
difference in a count is.

So this comparison separates the two:

  counts   every `k` and `n` of every cell, compared exactly; also the Wilson
           interval widths and everything that is an integer in the JSON
  floats   compared with a declared relative/absolute tolerance, and the worst
           difference is reported with its path
  summary  how many counts, how many floats, the worst float difference

Exit status 1 if any count differs or any float exceeds the tolerance.

Usage:
    python compare_runs.py --reference results/omega2_results.json \
                           --candidate /tmp/out/omega2_results.json
    python compare_runs.py --reference a.json --candidate b.json --tol 1e-9
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Any, Dict, List, Sequence, Tuple

HERE = os.path.dirname(os.path.abspath(__file__))


def walk(obj: Any, path: str = ""):
    """Yield (path, value) for every leaf; lists and dicts are traversed."""
    if isinstance(obj, dict):
        for key, value in obj.items():
            yield from walk(value, f"{path}/{key}")
    elif isinstance(obj, list):
        for i, value in enumerate(obj):
            yield from walk(value, f"{path}/{i}")
    else:
        yield path, obj


def split_leaves(data: Dict[str, Any]) -> Tuple[Dict[str, int], Dict[str, float]]:
    """Separate integer leaves (counts) from float leaves (statistics).

    `_meta` is excluded: it carries the interpreter, the platform and the body
    hash, which are provenance, not results.
    """
    ints: Dict[str, int] = {}
    floats: Dict[str, float] = {}
    for path, value in walk({k: v for k, v in data.items() if k != "_meta"}):
        if isinstance(value, bool):
            continue
        if isinstance(value, int):
            ints[path] = value
        elif isinstance(value, float):
            floats[path] = value
    return ints, floats


def compare(reference: Dict[str, Any], candidate: Dict[str, Any],
            tol: float) -> Tuple[List[str], float, str]:
    ri, rf = split_leaves(reference)
    ci, cf = split_leaves(candidate)
    problems: List[str] = []

    missing = sorted(set(ri) - set(ci))
    extra = sorted(set(ci) - set(ri))
    for path in missing:
        problems.append(f"missing count {path}")
    for path in extra:
        problems.append(f"unexpected count {path}")
    for path in sorted(set(ri) & set(ci)):
        if ri[path] != ci[path]:
            problems.append(f"count differs at {path}: {ri[path]} != {ci[path]}")

    missing_f = sorted(set(rf) - set(cf))
    for path in missing_f:
        problems.append(f"missing float {path}")
    worst, worst_path = 0.0, ""
    for path in sorted(set(rf) & set(cf)):
        a, b = rf[path], cf[path]
        diff = abs(a - b)
        scale = max(1.0, abs(a), abs(b))
        if diff / scale > worst:
            worst, worst_path = diff / scale, path
        if diff / scale > tol:
            problems.append(f"float differs at {path}: {a!r} != {b!r} (rel {diff / scale:.3e})")

    print(f"counts compared exactly: {len(ri)} ({len(missing)} missing, {len(extra)} extra)")
    print(f"floats compared with tol {tol:g}: {len(rf)}; worst relative difference "
          f"{worst:.3e} at {worst_path or '-'}")
    return problems, worst, worst_path


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--reference", required=True)
    ap.add_argument("--candidate", required=True)
    ap.add_argument("--tol", type=float, default=1e-9)
    a = ap.parse_args(argv)

    with open(a.reference, encoding="utf-8") as fh:
        ref = json.load(fh)
    with open(a.candidate, encoding="utf-8") as fh:
        cand = json.load(fh)

    print(f"reference body sha {ref.get('_meta', {}).get('results_body_sha256')}")
    print(f"candidate body sha {cand.get('_meta', {}).get('results_body_sha256')}")
    problems, worst, worst_path = compare(ref, cand, a.tol)
    if problems:
        for problem in problems[:25]:
            print("FAIL  " + problem)
        if len(problems) > 25:
            print(f"  ... and {len(problems) - 25} more")
        print(f"\n{len(problems)} difference(s): the runs are NOT equivalent")
        return 1
    print("\nEQUIVALENT: every count is identical and every statistic agrees "
          "within the declared tolerance")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
