#!/usr/bin/env python3
"""Write the manifest of a recorded run of `omega_sim.py`.

The manifest is the provenance of `results/omega2_results.json`: what was
executed, with which interpreter and libraries, which seeds and streams, how
many replicates every published block used, and the SHA-256 of the engine, of
the results file and of each block quoted by the documents.

It reads the JSON, it does not recompute anything: a manifest is evidence that a
run happened, not a second reproduction.  A third party reproduces by running
`omega_sim.py --sections all` and comparing the hashes.

Usage:
    python make_manifest.py [--json results/omega2_results.json]
                           [--out  results/omega2_manifest.json]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from typing import Any, Dict, Sequence

HERE = os.path.dirname(os.path.abspath(__file__))

# Every top-level block of the results file, hashed individually.  The earlier
# manifest hashed only the 16 blocks a document quotes by name; the run has 31,
# and the global body hash does not say which block changed, so a block that no
# document quotes could have been edited unnoticed.  The list is explicit (not
# read from the file) so that a block that disappears or appears is detected;
# `verify_manifest.py` requires BLOCKS + EXCLUDED_BLOCKS to equal the blocks of
# the results file exactly, which leaves no coverage ambiguous.
BLOCKS = ("adaptive_correlation", "bias", "branch_prob", "branch_prob_at_inferred",
          "calibrated", "calibrated_legit", "conj_A", "conj_B", "conj_vd035",
          "estimand", "fb_minn", "fb_sensitivity", "formulations_error",
          "formulations_null", "formulations_plan", "globalnull", "holm_main_n34",
          "holm_sweep", "inferred_sd0", "measure_error", "measure_error_boundary",
          "minn", "minn_conj_A", "minn_conj_A_vd035", "minn_conj_B", "pilot",
          "ratio_model_diagnostics", "robustness_sd0", "split", "threshold_map",
          "typeI_grid")

# Blocks deliberately left out of the individual hashes, with the reason.  Empty:
# every block is hashed.  An entry here is a declared exception that the verifier
# prints and checks, never a silent omission.
EXCLUDED_BLOCKS: Dict[str, str] = {}

COVERAGE_RULE = (
    "every top-level block of the results file is either hashed in `blocks` or "
    "listed in `block_coverage.excluded` with a reason; the verifier fails on a "
    "block in neither list, on a hashed block that is missing from the file and "
    "on a block hashed but not declared")


def sha256_file(path: str) -> str:
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def sha256_obj(obj: Any) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, indent=1).encode("utf-8")).hexdigest()


def walk_cells(obj: Any, path: str = "") -> Sequence[Dict[str, Any]]:
    """Every dict that looks like a cell: it has k, n and p."""
    out: list = []
    if isinstance(obj, dict):
        if {"k", "n", "p"} <= set(obj):
            out.append({"path": path, "k": obj["k"], "n": obj["n"],
                        "p": obj["p"], "status": obj.get("status"),
                        "wilson": obj.get("wilson"),
                        "wilson_informative": obj.get("wilson_informative")})
        else:
            for key, val in obj.items():
                out.extend(walk_cells(val, f"{path}/{key}"))
    return out


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--json", default=os.path.join(HERE, "results", "omega2_results.json"))
    ap.add_argument("--out", default=os.path.join(HERE, "results", "omega2_manifest.json"))
    a = ap.parse_args(argv)

    with open(a.json, encoding="utf-8") as fh:
        data = json.load(fh)
    meta = data.get("_meta", {})

    cells = walk_cells({k: data[k] for k in BLOCKS if k in data})
    minima = {}
    for block in ("minn", "fb_minn"):
        for name, entry in data.get(block, {}).items():
            minima[f"{block}/{name}"] = {
                "point": entry.get("point"), "wilson_lower": entry.get("wilson_lower"),
                "step": entry.get("step"),
                "params": {k: v for k, v in entry.get("params", {}).items() if k != "conditions"},
                "trace_n": [int(n) for n in sorted(entry.get("trace", {}), key=int)],
            }

    manifest = {
        "tool": "tools/statistical-audit",
        "product_component": False,
        "authorisation": "D-24 (owner ratification, 2026-11-29)",
        "command": "python omega_sim.py --sections all",
        "results_file": os.path.relpath(a.json, HERE),
        "results_file_sha256": sha256_file(a.json),
        "engine_file": "omega_sim.py",
        "engine_sha256": sha256_file(os.path.join(HERE, "omega_sim.py")),
        "engine_sha256_recorded_in_meta": meta.get("script_sha256"),
        "results_body_sha256_recorded_in_meta": meta.get("results_body_sha256"),
        "python": meta.get("python"),
        "numpy": meta.get("numpy"),
        "scipy": meta.get("scipy"),
        "platform": meta.get("platform"),
        "master_seed": meta.get("master_seed"),
        "generator": meta.get("generator"),
        "streams": meta.get("streams"),
        "zero_variance_convention": meta.get("zero_variance_convention"),
        "moment_conventions": meta.get("moment_conventions"),
        "cell_schema_version": meta.get("cell_schema_version"),
        "cell_fields": meta.get("cell_fields"),
        "zero_denominator_convention": meta.get("zero_denominator_convention"),
        "replicates": {"main": meta.get("reps"), "sweep": meta.get("reps_sweep"),
                       "minimum_search": meta.get("reps_min")},
        "wilson_z": meta.get("wilson_z"),
        "alpha": meta.get("alpha"),
        "sections": meta.get("sections"),
        "block_coverage": {"hashed": list(BLOCKS),
                           "excluded": dict(EXCLUDED_BLOCKS),
                           "rule": COVERAGE_RULE,
                           "blocks_in_results": len([k for k in data if k != "_meta"])},
        "blocks": {k: {"sha256": sha256_obj(data[k])} for k in BLOCKS if k in data},
        "minimum_searches": minima,
        "cells": cells,
        "cell_count": len(cells),
    }
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=1, sort_keys=True)
    print(f"wrote {a.out}")
    print(f"cells with count and denominator: {len(cells)}")
    print(f"engine_sha256  {manifest['engine_sha256']}")
    print(f"results_sha256 {manifest['results_file_sha256']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
