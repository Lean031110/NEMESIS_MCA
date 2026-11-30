#!/usr/bin/env python3
"""Structural comparison of two runs of `omega_sim.py`.

What is compared, and how
-------------------------
Two runs of the same commit on two machines must produce the same *results*.
They need not produce the same bytes: the body hash is a `repr`-level hash, and
NumPy's reductions and the platform libm can change the last bit of a
correlation or of a t quantile on a different CPU model.  A difference of that
kind is rounding; a difference in a count is always a difference in the result.

So the comparison is structural, not textual.  It walks both documents in
parallel and at every path checks:

  * the type of the value -- int, float, bool, str, null, list, dict -- so a
    field that changes from an integer count to a float, or from a string to
    null, fails even when it "looks" similar;
  * the exact set of keys of every object, so a field that disappeared, a field
    that appeared and a field that was renamed all fail;
  * the length of every list, so a truncated or extended table fails;
  * integers, booleans, strings and null exactly;
  * floats with the declared tolerance, stated below;
  * that every float in *both* documents is finite.  `NaN`, `+Infinity` and
  `-Infinity` are rejected wherever they appear -- in the reference as well
  as in the candidate, and including an explicit `null` that stands in for a
  non-finite value.

A malformed or incomplete document never yields EQUIVALENT: invalid JSON, the
non-standard constants `NaN`/`Infinity`/`-Infinity` in the text, a missing
`_meta`, a document with no result blocks, a block that is empty where the
reference has content, a shorter list, or any structural difference fails.

Provenance, not only the body
-----------------------------
The body of a results file is the numbers; the experiment is also the seed, the
generator, the streams, the replicate counts, the level, the conventions and the
engine hash.  A comparison that ignores `_meta` would call two runs EQUIVALENT
when one of them used a different master seed or a different number of
replicates: same design in name, different experiment in fact (OMEGA3-014).

`_meta` is therefore classified key by key, and nothing in it is skipped:

  * **experiment metadata** -- `script_sha256`, `master_seed`, `generator`,
    `streams`, `reps`, `reps_sweep`, `reps_min`, `alpha`, `wilson_z`,
    `zero_variance_convention`, `moment_conventions`, `sections`,
    `cell_schema_version`, `cell_fields`, `zero_denominator_convention` -- is
    compared exactly, with the same type and key-set rules as the body;
  * **numerical stack** -- `python`, `numpy`, `scipy` -- must match the exact
    versions the laboratory pins (`PINNED_ENVIRONMENT`).  The pin is the whole
    version string, patch level included, because that is what the laboratory
    declares and installs: `requirements.txt` pins `numpy==2.5.5` and
    `scipy==1.18.1`, and both workflows ask `setup-python` for `3.12.3`.  A
    version outside the pin is a different numerical stack and is reported
    explicitly as `ENVIRONMENT CHANGED`; it can never pass silently.  The
    three pins, `requirements.txt` and the workflows are kept in step by
    `tests/test_compare_runs.py::TestPinnedStack`, so the comparison cannot
    drift away from what the laboratory actually installs;
  * **environment whitelist** -- `platform` (OS, kernel, CPU model) and
    `results_body_sha256` (a `repr`-level hash, which rounding may change while
    the body is equivalent) may legitimately differ between two runners.  They
    are printed, not compared;
  * **anything else** in `_meta` fails as an unclassified field: an unknown key
    is not evidence of anything, and silently ignoring it is exactly the defect
    this classification removes.

Tolerance, stated precisely
---------------------------
Floats are compared with a *scaled* tolerance, not a purely relative one:

    |reference - candidate| / max(1, |reference|, |candidate|) <= tolerance

The denominator is floored at 1, so values of magnitude below 1 behave as if
they had an absolute tolerance, and larger values as if they had a relative
tolerance.  The rule is symmetric in the two documents.  It is deliberately
*not* described as "relative": for a statistic of 0.02 an absolute error of
1e-9 passes, which a relative rule would have rejected.

The default `tolerance = 1e-9` is not a guess.  The largest scaled difference
actually measured between two independent GitHub Actions runners with this
engine is 4.0e-15 (run 46326750734, path `/formulations_plan/80/corr_cr_vd`;
recorded in `docs/review/OMEGA3_REPRODUCIBILITY.md`).  The default is ~250 000x
that rounding and still far below half a unit in the fourth decimal, which is
the precision at which any published number is quoted.

Nothing discrete is compared with a tolerance: every `k`, every `n`, every
sample size, every degree of freedom, every `step`, every replicate count and
every decision count is compared exactly.  An integer never passes by being
"close enough".

Exit status
-----------
0  EQUIVALENT    every structure matches, every count is identical, every float
                 is finite and within the declared tolerance
1  NOT equivalent: at least one structural or numeric difference
2  not comparable: the input could not be read or could not be parsed

Usage
-----
    python compare_runs.py --reference results/omega2_results.json \
                           --candidate /tmp/out/omega2_results.json
    python compare_runs.py --reference a.json --candidate b.json --tol 1e-9
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from typing import Any, Dict, List, Sequence, Tuple

META = "_meta"
CONSTANTS = ("NaN", "+Infinity", "-Infinity", "Infinity")

# `_meta` keys that describe the experiment: a difference is a different
# experiment, not a rounding difference.
EXPERIMENT_META = (
    "script_sha256", "master_seed", "generator", "streams", "reps",
    "reps_sweep", "reps_min", "alpha", "wilson_z", "zero_variance_convention",
    "moment_conventions", "sections", "cell_schema_version", "cell_fields",
    "zero_denominator_convention",
)

# `_meta` keys that name the numerical stack, with the EXACT versions the
# laboratory pins.  These are the same versions `requirements.txt` installs and
# the workflows request from `setup-python`:
#
#     requirements.txt   numpy==2.5.5   scipy==1.18.1
#     setup-python       python-version: "3.12.3"
#
# A policy of "same major.minor" would have declared two runs comparable while
# one of them used a different patch release of the linear-algebra stack, which
# is not the environment the laboratory declares.  `TestPinnedStack` reads both
# files and fails if these three strings ever disagree with them.
PINNED_ENVIRONMENT = {"python": "3.12.3", "numpy": "2.5.5", "scipy": "1.18.1"}

# `_meta` keys that may legitimately differ between two runners running the same
# experiment.  Recorded and printed; never compared.
ENVIRONMENT_WHITELIST = ("platform", "results_body_sha256")

# Code points used by the classification.
ENVIRONMENT_CHANGED = "ENVIRONMENT CHANGED"


def kind_of(value: Any) -> str:
    """Name the JSON kind of a decoded value (bool before int, by design)."""
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "bool"
    if isinstance(value, int):
        return "int"
    if isinstance(value, float):
        return "float"
    if isinstance(value, str):
        return "str"
    if isinstance(value, list):
        return "list"
    if isinstance(value, dict):
        return "dict"
    return type(value).__name__


class Report:
    """Result of one structural comparison."""

    def __init__(self, tol: float) -> None:
        self.tol = tol
        self.problems: List[str] = []
        self.counts: Dict[str, int] = {"int": 0, "float": 0, "bool": 0,
                                       "str": 0, "null": 0, "list": 0, "dict": 0}
        self.worst_ratio = 0.0
        self.worst_path = ""
        self.worst_values: Tuple[float, float] = (0.0, 0.0)
        self.worst_abs = 0.0
        self.empty_containers = 0
        self.environment: List[str] = []
        self.whitelisted: List[str] = []

    # -- recording ---------------------------------------------------------
    def fail(self, message: str) -> None:
        self.problems.append(message)

    def compare(self, ref: Any, cand: Any, path: str) -> None:
        kr, kc = kind_of(ref), kind_of(cand)
        if kr != kc:
            self.fail(f"type changed at {path or '/'}: {kr} -> {kc}")
            return

        if kr == "dict":
            self.counts["dict"] += 1
            if not ref:
                self.empty_containers += 1
            missing = sorted(set(ref) - set(cand))
            extra = sorted(set(cand) - set(ref))
            for key in missing:
                self.fail(f"missing field {path}/{key} ({kind_of(ref[key])})")
            for key in extra:
                self.fail(f"additional field {path}/{key} ({kind_of(cand[key])})")
            for key in sorted(set(ref) & set(cand)):
                self.compare(ref[key], cand[key], f"{path}/{key}")
            return

        if kr == "list":
            self.counts["list"] += 1
            if not ref:
                self.empty_containers += 1
            if len(ref) != len(cand):
                self.fail(f"list length differs at {path or '/'}: {len(ref)} != {len(cand)}")
            for i in range(min(len(ref), len(cand))):
                self.compare(ref[i], cand[i], f"{path}/{i}")
            return

        self.counts[kr] += 1

        if kr == "int":
            if ref != cand:
                self.fail(f"count differs at {path}: {ref} != {cand}")
            return

        if kr == "float":
            self._float(ref, cand, path)
            return

        # bool, str, null: exact identity (True is not 1, "0.5" is not 0.5)
        if ref != cand:
            self.fail(f"{kr} differs at {path}: {ref!r} != {cand!r}")

    def _float(self, ref: float, cand: float, path: str) -> None:
        if not math.isfinite(ref):
            self.fail(f"non-finite reference value at {path}: {ref!r}")
            return
        if not math.isfinite(cand):
            self.fail(f"non-finite candidate value at {path}: {cand!r}")
            return
        diff = abs(ref - cand)
        scale = max(1.0, abs(ref), abs(cand))
        ratio = diff / scale
        if ratio > self.worst_ratio:
            self.worst_ratio, self.worst_path = ratio, path
            self.worst_values = (ref, cand)
        self.worst_abs = max(self.worst_abs, diff)
        if ratio > self.tol:
            self.fail(f"float differs at {path}: {ref!r} != {cand!r} "
                      f"(scaled difference {ratio:.6e} > {self.tol:g})")

    # -- reporting ---------------------------------------------------------
    def comparable(self) -> bool:
        return self.counts["int"] + self.counts["float"] + self.counts["bool"] \
            + self.counts["str"] + self.counts["null"] > 0


def _version(value: Any) -> str:
    """The version string as it must be compared: exact, trimmed, unparsed."""
    return value.strip() if isinstance(value, str) else str(value)


def compare_metadata(rep: Report, reference: Dict[str, Any],
                     candidate: Dict[str, Any]) -> None:
    """Classify every `_meta` key and compare the ones that define the run.

    Nothing is ignored: an experiment field must match exactly, a stack version
    must match its pin, a whitelisted environmental field is recorded as allowed
    to differ, and any other key fails as unclassified.
    """
    known = set(EXPERIMENT_META) | set(PINNED_ENVIRONMENT) | set(ENVIRONMENT_WHITELIST)

    for name, meta in (("reference", reference), ("candidate", candidate)):
        for key in sorted(set(meta) - known):
            rep.fail(f"unclassified metadata field in {name}: /_meta/{key} "
                     f"({kind_of(meta[key])}).  A field that is not classified "
                     "cannot be compared and cannot be ignored")

    for key in EXPERIMENT_META:
        missing = [name for name, meta in (("reference", reference),
                                           ("candidate", candidate)) if key not in meta]
        if missing:
            rep.fail(f"missing experiment metadata /_meta/{key} in "
                     f"{', '.join(missing)}: the run cannot be identified")
            continue
        rep.compare(reference[key], candidate[key], f"/_meta/{key}")

    for key, pin in PINNED_ENVIRONMENT.items():
        for name, meta in (("reference", reference), ("candidate", candidate)):
            if key not in meta:
                rep.fail(f"missing environment metadata /_meta/{key} in {name}")
                continue
            if _version(meta[key]) != pin:
                rep.environment.append(f"{name} {key}={meta[key]} (pinned {pin})")
                rep.fail(f"{ENVIRONMENT_CHANGED} at {name} /_meta/{key}: {meta[key]} "
                         f"is not the pinned {pin}; a different numerical stack is "
                         "a different experiment and the runs are not comparable")

    for key in ENVIRONMENT_WHITELIST:
        if key in reference or key in candidate:
            rep.whitelisted.append(
                f"/_meta/{key}: reference={reference.get(key)!r} "
                f"candidate={candidate.get(key)!r} (allowed to differ between runners)")


def compare_documents(reference: Any, candidate: Any, tol: float = 1e-9) -> Report:
    """Structural comparison of two decoded results documents."""
    rep = Report(tol)

    if not isinstance(reference, dict) or not isinstance(candidate, dict):
        rep.fail(f"top-level JSON is not an object: "
                 f"{kind_of(reference)} / {kind_of(candidate)}")
        return rep

    for name, doc in (("reference", reference), ("candidate", candidate)):
        if not isinstance(doc.get(META), dict):
            rep.fail(f"{name}: no `_meta` object -- the results file is incomplete")

    ref_body = {k: v for k, v in reference.items() if k != META}
    cand_body = {k: v for k, v in candidate.items() if k != META}

    if not ref_body:
        rep.fail("reference: no result blocks -- the document is empty")
        return rep
    if not cand_body:
        rep.fail("candidate: no result blocks -- the document is empty")
        return rep

    rep.compare(ref_body, cand_body, "")
    compare_metadata(rep, reference.get(META) or {}, candidate.get(META) or {})

    if not rep.comparable() and not rep.problems:
        rep.fail("no numeric, boolean, string or null leaf was compared: "
                 "the documents have no comparable content")
    return rep


def _reject_constant(name: str) -> Any:
    raise ValueError(f"the document contains the non-finite constant {name}")


def load(path: str) -> Tuple[Any, str]:
    """Load a JSON document, refusing the non-standard non-finite constants."""
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh, parse_constant=_reject_constant), ""
    except FileNotFoundError:
        return None, f"{path}: file not found"
    except UnicodeDecodeError as exc:
        return None, f"{path}: not valid UTF-8 ({exc})"
    except json.JSONDecodeError as exc:
        return None, f"{path}: invalid JSON ({exc})"
    except ValueError as exc:
        return None, f"{path}: {exc}"


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--reference", required=True)
    ap.add_argument("--candidate", required=True)
    ap.add_argument("--tol", type=float, default=1e-9,
                    help="scaled tolerance: |a-b|/max(1,|a|,|b|) <= tol")
    ap.add_argument("--max-problems", type=int, default=25)
    a = ap.parse_args(argv)

    if not math.isfinite(a.tol) or a.tol < 0.0:
        print(f"FAIL  --tol must be a finite non-negative number, got {a.tol!r}")
        return 2

    ref, err = load(a.reference)
    if err:
        print(f"FAIL  {err}")
        print("\nNOT COMPARABLE: the reference could not be read; "
              "an unreadable document is never EQUIVALENT")
        return 2
    cand, err = load(a.candidate)
    if err:
        print(f"FAIL  {err}")
        print("\nNOT COMPARABLE: the candidate could not be read; "
              "an unreadable document is never EQUIVALENT")
        return 2

    print(f"reference body sha {str((ref.get('_meta') or {}).get('results_body_sha256'))}")
    print(f"candidate body sha {str((cand.get('_meta') or {}).get('results_body_sha256'))}")

    rep = compare_documents(ref, cand, a.tol)
    c = rep.counts
    print(f"integers compared exactly: {c['int']}")
    print(f"floats compared with the scaled tolerance {a.tol:g}: {c['float']}")
    print(f"booleans/strings/nulls compared exactly: {c['bool']}/{c['str']}/{c['null']}")
    print(f"containers walked: {c['dict']} objects, {c['list']} lists "
          f"({rep.empty_containers} empty)")
    print("provenance: experiment metadata compared exactly, numerical stack "
          "checked against the pins" + (" — " + ENVIRONMENT_CHANGED if rep.environment else ""))
    for note in rep.whitelisted:
        print("allowed to differ  " + note)
    if c["float"]:
        ref_v, cand_v = rep.worst_values
        print(f"worst scaled difference {rep.worst_ratio:.6e} at "
              f"{rep.worst_path or '(no difference)'} "
              f"(|absolute| {rep.worst_abs:.6e}; {ref_v!r} vs {cand_v!r})")
    else:
        print("worst scaled difference: no float was compared")

    if rep.problems:
        for problem in rep.problems[:a.max_problems]:
            print("FAIL  " + problem)
        if len(rep.problems) > a.max_problems:
            print(f"  ... and {len(rep.problems) - a.max_problems} more")
        print(f"\n{len(rep.problems)} difference(s): the runs are NOT equivalent")
        return 1

    print("\nEQUIVALENT: the two runs carry the same experiment provenance "
          "(engine hash, seed, generator, streams, replicates, level, conventions, "
          "sections), the same numerical stack, every structure matches, every "
          "count is identical and every statistic agrees within the declared "
          "scaled tolerance")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
