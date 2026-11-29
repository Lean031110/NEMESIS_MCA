#!/usr/bin/env python3
"""Validate a manifest against the engine and the results file it describes.

This is the cheap integrity check used by the fast workflow and by the full
reproduction job before any hash is compared across runners.  It does not
recompute a single statistic: it checks that the JSON is internally consistent
with the recorded engine and that every minimum-size search kept its parameters
and its full integer trace.

Checks, each reported separately:

  engine hash            sha256(omega_sim.py) == manifest.engine_sha256
                         == results._meta.script_sha256
  results hash           sha256(results file) == manifest.results_file_sha256
  body hash              sha256(json body without _meta) ==
                         results._meta.results_body_sha256
  block hashes           every block listed in the manifest matches the block
                         in the results file (sorted-key JSON, indent 1)
  minimum searches       every entry has params, step == 1, trace covers every
                         integer between the first and last recorded n
  cells                  cell_count equals the number of walked cells, and
                         every cell has k <= n and a Wilson interval

Exit status is 1 if any check fails.

Usage:
    python verify_manifest.py [--json results/omega2_results.json]
                              [--manifest results/omega2_manifest.json]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from typing import Any, Sequence

HERE = os.path.dirname(os.path.abspath(__file__))
BLOCKS = ("holm_main_n34", "conj_A", "conj_B", "branch_prob", "globalnull",
          "formulations_plan", "formulations_error", "minn", "fb_minn",
          "fb_sensitivity", "measure_error", "measure_error_boundary",
          "estimand", "ratio_model_diagnostics", "adaptive_correlation")


def sha256_file(path: str) -> str:
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def sha256_obj(obj: Any) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, indent=1).encode("utf-8")).hexdigest()


def walk_cells(obj: Any) -> list:
    out: list = []
    if isinstance(obj, dict):
        if {"k", "n", "p"} <= set(obj):
            out.append(obj)
        else:
            for value in obj.values():
                out.extend(walk_cells(value))
    elif isinstance(obj, list):
        for value in obj:
            out.extend(walk_cells(value))
    return out


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--json", default=os.path.join(HERE, "results", "omega2_results.json"))
    ap.add_argument("--manifest", default=os.path.join(HERE, "results", "omega2_manifest.json"))
    a = ap.parse_args(argv)

    with open(a.json, encoding="utf-8") as fh:
        data = json.load(fh)
    with open(a.manifest, encoding="utf-8") as fh:
        man = json.load(fh)
    meta = data.get("_meta", {})
    failures: list[str] = []

    def check(name: str, ok: bool, detail: str) -> None:
        print(f"{'ok  ' if ok else 'FAIL'}  {name}: {detail}")
        if not ok:
            failures.append(name)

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

    bad_blocks = [b for b in BLOCKS if b in data
                  and sha256_obj(data[b]) != man.get("blocks", {}).get(b, {}).get("sha256")]
    check("block hashes", not bad_blocks, f"{len(BLOCKS)} blocks, mismatched={bad_blocks}")

    minima = man.get("minimum_searches", {})
    min_problems: list[str] = []
    for name, entry in minima.items():
        if entry.get("step") != 1:
            min_problems.append(f"{name}: step={entry.get('step')}")
        if not entry.get("params"):
            min_problems.append(f"{name}: no params")
        trace = entry.get("trace_n") or []
        if not trace:
            min_problems.append(f"{name}: empty trace")
        elif sorted(trace) != list(range(min(trace), max(trace) + 1)):
            min_problems.append(f"{name}: trace skips integers")
    check("minimum searches", bool(minima) and not min_problems,
          f"{len(minima)} searches; problems={min_problems}")

    cells = walk_cells({k: data[k] for k in BLOCKS if k in data})
    bad_cells = [c for c in cells if not (0 <= c["k"] <= c["n"]) or not c.get("wilson")]
    check("cells", bool(cells) and not bad_cells and len(cells) == man.get("cell_count"),
          f"walked={len(cells)} manifest={man.get('cell_count')} invalid={len(bad_cells)}")

    print(f"\n{len(failures)} failed check(s)")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
