#!/usr/bin/env python3
"""Compare the numbers published in the design documents with a fresh run.

The checker does not trust the documents and does not trust the JSON: it locates
a distinctive Markdown line (optionally inside a named section), extracts every
decimal number from it, and verifies that a number recomputed by
`omega_sim.py` appears among them within a stated Monte Carlo tolerance.

A missing section, a missing line, or a published value that no line carries is
reported as a DISCREPANCY and the process exits non-zero.  This is a regression
check on the documents: editing a published number without re-running the
simulation breaks it.

Numbers are comma-decimal in the documents and dot-decimal in JSON.  Counts
such as "20.000" are parsed as 20000 and never match a probability.

Scope of the check (read before quoting it as validation).  It covers exactly
the rows listed in CHECKS, 68 published values in total: the Holm family in
HYPOTHESIS_MATRIX 5.6, conjunction power in 5.9, the adaptive procedure and its
conditional rates in 2.4.2; in OMEGA2 the estimand comparison of 3.4, the
corrected D curve of 4.4, the fixed-claim power by n in 4.5, the paired
measurement error of 11.4, the declared-vs-generated correlations of 11.5, the
F-B sensitivity rows of 4.7 and the corrected minimum-size searches of 11.3.
Everything else is outside it: the rest of 4.4, 4.5, 4.6, 4.7 and 5.9, the
moment table of 11.6, the tables of HYPOTHESIS_MATRIX 2.4.3 and 5.12, the
`adaptive_correlation` block and every figure in the other documents.  A row
that is not here can drift without this script noticing, and the existence of
this script does not make the documents validated.

The OMEGA2 11.3 rows are the corrected minimum-size searches (OMEGA3-001):
integer step, correlation propagated, point estimate and Wilson bound reported
separately, each for its own correlation.

Each published value is matched to a DISTINCT number in the line, so one number
cannot satisfy several checks by accident.  When the number of matches is
ambiguous the nearest total assignment wins and anything left unmatched counts
as a discrepancy.

Usage:
    python check_documents.py --json results/omega2_results.json
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from typing import Any, List, Sequence, Tuple

NUM = re.compile(r"-?\d+(?:[.,]\d+)?")


def lookup(obj: Any, path: str) -> Any:
    """JSON pointer-ish lookup: '/conj_A/41/0.5/p' (keys may contain dots)."""
    cur = obj
    for part in path.strip("/").split("/"):
        cur = cur[int(part)] if isinstance(cur, list) else cur[part]
    return cur


def numbers_in(line: str) -> List[float]:
    out: List[float] = []
    for m in NUM.finditer(line):
        tok = m.group(0)
        if "," in tok:
            tok = tok.replace(".", "").replace(",", ".")
        try:
            out.append(float(tok))
        except ValueError:
            pass
    return out


def section_text(text: str, heading: str | None) -> str:
    if not heading:
        return text
    idx = text.find(heading)
    if idx < 0:
        return ""
    rest = text[idx + len(heading):]
    nxt = rest.find("\n### ")
    return rest if nxt < 0 else rest[:nxt]


def find_line(text: str, prefix: str) -> str | None:
    for line in text.splitlines():
        if line.strip().startswith(prefix):
            return line
    return None


def assign_one_to_one(specs: Sequence[Tuple[str, float]], toks: Sequence[float],
                      data: Any) -> List[Tuple[float, float, bool]]:
    """Match every spec to a distinct number of the line.

    Cheapest pairs are fixed first (global nearest-neighbour), so a number that
    sits next to two specs cannot be used twice and the assignment does not
    depend on the order of the list.  Returns (published, expected, matched)
    per spec; `matched` is False when the line has too few numbers left.
    """
    candidates = []
    for i, (path, _tol) in enumerate(specs):
        expected = float(lookup(data, path))
        for j, tok in enumerate(toks):
            candidates.append((abs(tok - expected), i, j))
    candidates.sort()
    taken_spec: set[int] = set()
    taken_tok: set[int] = set()
    chosen: dict[int, int] = {}
    for _dist, i, j in candidates:
        if i in taken_spec or j in taken_tok:
            continue
        taken_spec.add(i)
        taken_tok.add(j)
        chosen[i] = j
    out = []
    for i, (path, _tol) in enumerate(specs):
        expected = float(lookup(data, path))
        if i in chosen:
            out.append((toks[chosen[i]], expected, True))
        else:
            out.append((float("nan"), expected, False))
    return out


# (document, section heading or None, line prefix, [(json pointer, tolerance)])
CHECKS: Sequence[Tuple[str, str | None, str, Sequence[Tuple[str, float]]]] = (
    # HYPOTHESIS_MATRIX 5.6 -- Holm, m = 4, n = 34, paired t, 20 000 replicates
    ("docs/experiments/HYPOTHESIS_MATRIX.md", "### 5.6", "| 0 (independientes) |",
     [("/holm_main_n34/0.0/none/fwer/p", 0.008), ("/holm_main_n34/0.0/all/marginal/p", 0.020),
      ("/holm_main_n34/0.0/all/all_reject/p", 0.020), ("/holm_main_n34/0.0/one/single_true/p", 0.020)]),
    ("docs/experiments/HYPOTHESIS_MATRIX.md", "### 5.6", "| 0,2 |",
     [("/holm_main_n34/0.2/none/fwer/p", 0.008), ("/holm_main_n34/0.2/all/marginal/p", 0.020),
      ("/holm_main_n34/0.2/all/all_reject/p", 0.020)]),
    ("docs/experiments/HYPOTHESIS_MATRIX.md", "### 5.6", "| 0,5 |",
     [("/holm_main_n34/0.5/none/fwer/p", 0.008), ("/holm_main_n34/0.5/all/marginal/p", 0.020),
      ("/holm_main_n34/0.5/all/all_reject/p", 0.020)]),
    # 5.9 conjunction power, adopted one-sided IUT
    ("docs/experiments/HYPOTHESIS_MATRIX.md", "### 5.9", "| 41 | **0,8714**",
     [("/conj_A/41/0.0/p", 0.008), ("/conj_A/41/0.3/p", 0.008), ("/conj_A/41/0.5/p", 0.008),
      ("/conj_A/41/0.7/p", 0.008), ("/conj_A/41/0.9/p", 0.008)]),
    ("docs/experiments/HYPOTHESIS_MATRIX.md", "### 5.9", "| 34 | 0,7815",
     [("/conj_A/34/0.0/p", 0.008), ("/conj_A/34/0.5/p", 0.008)]),
    ("docs/experiments/HYPOTHESIS_MATRIX.md", "### 5.9", "| 41 | 0,7652",
     [("/conj_B/41/0.0/p", 0.008), ("/conj_B/41/0.5/p", 0.008)]),
    # 2.4.2 -- probability of the reserve branch
    ("docs/experiments/HYPOTHESIS_MATRIX.md", "### 2.4.2", "| 40 | 12 | 3 |",
     [("/branch_prob/40_12/branch_crp/p", 0.010)]),
    # 2.4.2 -- the decomposable headline of the global-null cells
    ("docs/experiments/HYPOTHESIS_MATRIX.md", "### 2.4.2", "| 32 (3) | 0,40 |",
     [("/globalnull/32_3/e_decision/p", 0.012)]),
    ("docs/experiments/HYPOTHESIS_MATRIX.md", "### 2.4.2", "| 40 (4) | 0,375 |",
     [("/globalnull/40_4/e_decision/p", 0.012)]),
    # OMEGA2 4.5 -- the three fixed claims at the campaign size (D-17)
    ("docs/review/OMEGA2_STATISTICAL_VALIDITY.md", "### 4.5", "| **41** | **0,3800**",
     [("/formulations_plan/41/F_A_abs_vd/p", 0.008),
      ("/formulations_plan/41/F_B_rel_vd/p", 0.008),
      ("/formulations_plan/41/F_C_all3/p", 0.008)]),
    # OMEGA2 11.3 -- corrected minimum sizes, one search per correlation
    ("docs/review/OMEGA2_STATISTICAL_VALIDITY.md", "### 11.3", "| F-A (`ΔS` y VD) | 0,5 |",
     [("/minn/F_A_abs_vd/point", 0.4),
      ("/minn/F_A_abs_vd/wilson_lower", 0.4),
      ("/formulations_plan/41/F_A_abs_vd/p", 0.008)]),
    ("docs/review/OMEGA2_STATISTICAL_VALIDITY.md", "### 11.3", "| F-B (`CR` y VD) | 0,5 |",
     [("/fb_minn/rho0.5/point", 0.4),
      ("/fb_minn/rho0.5/wilson_lower", 0.4),
      ("/formulations_plan/41/F_B_rel_vd/p", 0.008)]),
    ("docs/review/OMEGA2_STATISTICAL_VALIDITY.md", "### 11.3", "| F-B (`CR` y VD) | 0,0 |",
     [("/fb_minn/rho0.0/point", 0.4),
      ("/fb_minn/rho0.0/wilson_lower", 0.4)]),
    ("docs/review/OMEGA2_STATISTICAL_VALIDITY.md", "### 11.3", "| F-C (las tres) | 0,5 |",
     [("/minn/F_C_all3/point", 0.4),
      ("/minn/F_C_all3/wilson_lower", 0.4),
      ("/formulations_plan/41/F_C_all3/p", 0.008)]),
    # OMEGA2 11.4 -- paired measurement error: same base sample, same rel counts
    ("docs/review/OMEGA2_STATISTICAL_VALIDITY.md", "### 11.4", "| n = 41, sin error |",
     [("/measure_error/n41_measure0/F_A_abs_vd/p", 0.008),
      ("/measure_error/n41_measure0/F_B_rel_vd/p", 0.008)]),
    ("docs/review/OMEGA2_STATISTICAL_VALIDITY.md", "### 11.4", "| n = 41, con error |",
     [("/measure_error/n41_measure3/F_A_abs_vd/p", 0.008),
      ("/measure_error/n41_measure3/F_B_rel_vd/p", 0.008)]),
    # OMEGA2 11.5 -- declared vs generated correlations, one row per model
    ("docs/review/OMEGA2_STATISTICAL_VALIDITY.md", "### 11.5", "| `normal_ratio` | `rho_cr_vd = 0,5` |",
     [("/formulations_plan/41/corr_cr_vd", 0.01),
      ("/formulations_plan/41/corr_ds_vd", 0.01)]),
    ("docs/review/OMEGA2_STATISTICAL_VALIDITY.md", "### 11.5", "| `ratio_of_normals` | `rho_ds_vd = 0,5` |",
     [("/ratio_model_diagnostics/corr_ds_vd_generated", 0.01),
      ("/ratio_model_diagnostics/corr_cr_vd_generated", 0.01)]),
    # OMEGA2 3.4 -- the two estimands on the same sample, plus the diagnostic model
    ("docs/review/OMEGA2_STATISTICAL_VALIDITY.md", "### 3.4",
     "| `normal_ratio` (**normativo**, D-25) | media de razones |",
     [("/estimand/plan_mean_ratios_normal_model/F_B_rel_vd/p", 0.008),
      ("/estimand/plan_mean_ratios_normal_model/corr_cr_vd", 0.01),
      ("/estimand/plan_mean_ratios_normal_model/corr_ds_vd", 0.01)]),
    ("docs/review/OMEGA2_STATISTICAL_VALIDITY.md", "### 3.4",
     "| `normal_ratio` (**normativo**, D-25) | razón de medias |",
     [("/estimand/plan_ratio_of_means_normal_model/F_B_rel_vd/p", 0.008)]),
    ("docs/review/OMEGA2_STATISTICAL_VALIDITY.md", "### 3.4",
     "| `ratio_of_normals` (diagnóstico) | media de razones |",
     [("/estimand/plan_mean_ratios_ratio_model/F_B_rel_vd/p", 0.008),
      ("/estimand/plan_mean_ratios_ratio_model/corr_cr_vd", 0.01),
      ("/estimand/plan_mean_ratios_ratio_model/corr_ds_vd", 0.01)]),
    # OMEGA2 4.4 -- the corrected D comparison, same rule in both columns
    ("docs/review/OMEGA2_STATISTICAL_VALIDITY.md", "### 4.4", "| 0,05 | 0,9414 | **0,4102**",
     [("/calibrated/0.05/decision_with_abs_false/p", 0.008),
      ("/calibrated_legit/0.05/decision/p", 0.008)]),
    ("docs/review/OMEGA2_STATISTICAL_VALIDITY.md", "### 4.4", "| 10⁻³ | 0,8800 |",
     [("/calibrated/0.001/decision_with_abs_false/p", 0.008),
      ("/calibrated_legit/0.001/decision/p", 0.008)]),
    ("docs/review/OMEGA2_STATISTICAL_VALIDITY.md", "### 4.4", "| **10⁻⁸** |",
     [("/calibrated/1e-08/decision_with_abs_false/p", 0.008),
      ("/calibrated_legit/1e-08/decision/p", 0.008)]),
    # OMEGA2 4.5 -- F-A and F-C power at n = 80 and 120
    ("docs/review/OMEGA2_STATISTICAL_VALIDITY.md", "### 4.5", "| 80 |",
     [("/formulations_plan/80/F_A_abs_vd/p", 0.008),
      ("/formulations_plan/80/F_C_all3/p", 0.008)]),
    ("docs/review/OMEGA2_STATISTICAL_VALIDITY.md", "### 4.5", "| 120 |",
     [("/formulations_plan/120/F_A_abs_vd/p", 0.008),
      ("/formulations_plan/120/F_C_all3/p", 0.008)]),
    # OMEGA2 4.7 -- F-B sensitivity, one factor at a time and the pessimistic set
    ("docs/review/OMEGA2_STATISTICAL_VALIDITY.md", "### 4.7", "| | 28 |",
     [("/fb_sensitivity/sd_vd/28.0/F_B_rel_vd/p", 0.012)]),
    ("docs/review/OMEGA2_STATISTICAL_VALIDITY.md", "### 4.7", "| Conjunto pesimista | `SD_CR = 0,35`,",
     [("/fb_sensitivity/joint_pessimistic/rho0_sdcr035/F_B_rel_vd/p", 0.012)]),
    ("docs/review/OMEGA2_STATISTICAL_VALIDITY.md", "### 4.7",
     "| | `SD_VD = 28`, `μ_CR = 0,40`,",
     [("/fb_sensitivity/joint_pessimistic/rho0_sdvd28_mucr04/F_B_rel_vd/p", 0.012)]),
    # HYPOTHESIS_MATRIX 2.4.2 -- conditional rates with non-zero baseline correlation
    ("docs/experiments/HYPOTHESIS_MATRIX.md", "### 2.4.2", "| 0 | 0 |",
     [("/typeI_grid/0.0|0.0/e_comp_in_cr/p", 0.012),
      ("/typeI_grid/0.0|0.0/e_comp_in_crp/p", 0.004)]),
    ("docs/experiments/HYPOTHESIS_MATRIX.md", "### 2.4.2", "| 0,5 | 0 | 0,",
     [("/typeI_grid/0.5|0.0/e_comp_in_cr/p", 0.012),
      ("/typeI_grid/0.5|0.0/e_comp_in_crp/p", 0.004)]),
)


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--json", default="results/omega2_results.json")
    ap.add_argument("--doc-root", default=os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "..")))
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args(argv)

    with open(a.json, encoding="utf-8") as fh:
        data = json.load(fh)

    failures = 0
    for doc, heading, prefix, specs in CHECKS:
        path = os.path.join(a.doc_root, doc)
        if not os.path.exists(path):
            print(f"MISSING  {doc}")
            failures += 1
            continue
        text = open(path, encoding="utf-8").read()
        scope = section_text(text, heading)
        if not scope:
            print(f"FAIL     {doc}: section {heading!r} not found")
            failures += 1
            continue
        line = find_line(scope, prefix)
        if line is None:
            print(f"FAIL     {doc}: line not found in {heading!r}: {prefix!r}")
            failures += 1
            continue
        toks = numbers_in(line)
        assigned = assign_one_to_one(specs, toks, data)
        for (json_path, tol), (best, expected, matched) in zip(specs, assigned):
            ok = matched and abs(best - expected) <= tol
            failures += 0 if ok else 1
            if not a.quiet or not ok:
                note = "" if matched else "  (no distinct number left in the line)"
                print(f"{'ok  ' if ok else 'FAIL'}  {doc.split('/')[-1]} "
                      f"[{heading or '-'}] {prefix[:22]!r} "
                      f"published={best:.4f} recomputed={expected:.4f} "
                      f"tol={tol:.3f}{note}")

    rows = len(CHECKS)
    values = sum(len(specs) for *_rest, specs in CHECKS)
    print(f"\n{rows} document rows checked ({values} published values, each matched "
          f"to a distinct number in its line); {failures} discrepanc"
          f"{'y' if failures == 1 else 'ies'}")
    print("Coverage: HYPOTHESIS_MATRIX 5.6 (3 rows), 5.9 (3 rows), 2.4.2 (5 rows); "
          "OMEGA2 3.4 (3 rows, estimands), 4.4 (3 rows, option D), 4.5 (3 rows), "
          "4.7 (3 rows, sensitivity), 11.3 (4 rows, minimum sizes), "
          "11.4 (2 rows, paired measurement error), 11.5 (2 rows, correlations). "
          "Every other number in docs/ is outside this check.")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
