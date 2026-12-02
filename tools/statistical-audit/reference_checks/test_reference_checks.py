#!/usr/bin/env python3
"""Tests for the independent reference suite.

Two kinds of test:

  * every registered check must pass, and every PENDING entry must keep
    reporting None (a pending claim is never silently promoted to a pass);
  * the package must not depend on the audited engine.  The dependency test
    runs in a subprocess, because the engine's own test suite imports
    `omega_sim` in the same interpreter.

Run from `tools/statistical-audit`:

    python -m unittest discover -s reference_checks -t . -v
    python reference_checks/checks.py
    python reference_checks/conformance.py
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
PARENT = os.path.dirname(HERE)
for path in (HERE, PARENT):
    if path not in sys.path:
        sys.path.insert(0, path)

import checks  # noqa: E402
import conformance  # noqa: E402
import engine_min as emin  # noqa: E402
import reference_math as rm  # noqa: E402


class TestRegisteredChecks(unittest.TestCase):
    def test_every_check_passes_or_is_pending(self):
        for entry in checks.CHECKS:
            with self.subTest(check=entry["id"]):
                ok, detail = entry["run"]()
                if entry["status"] == checks.PENDING:
                    self.assertIsNone(ok, f"{entry['id']} is pending but returned {ok}")
                else:
                    self.assertTrue(ok, f"{entry['id']} failed: {detail}")

    def test_every_check_declares_equation_data_and_tolerance(self):
        for entry in checks.CHECKS:
            with self.subTest(check=entry["id"]):
                for field in ("id", "claim", "equation", "method", "data",
                              "tolerance", "status", "run"):
                    self.assertTrue(entry.get(field), f"{entry['id']} lacks {field}")
                self.assertIn(entry["status"],
                              (checks.ANALYTIC, checks.INDEPENDENT, checks.PENDING))

    def test_identifiers_are_unique(self):
        ids = [entry["id"] for entry in checks.CHECKS]
        self.assertEqual(len(ids), len(set(ids)))

    def test_pending_checks_are_declared_as_such(self):
        pending = [e for e in checks.CHECKS if e["status"] == checks.PENDING]
        self.assertTrue(pending, "at least one claim has no independent reference")
        for entry in pending:
            self.assertIsNone(entry["run"]()[0])


class TestIndependence(unittest.TestCase):
    """The reference suite must not import the engine it audits."""

    def test_importing_the_suite_does_not_import_the_engine(self):
        code = ("import sys; sys.path.insert(0, %r); sys.path.insert(0, %r); "
                "import checks, conformance, reference_math; "
                "print('IMPORTED' if 'omega_sim' in sys.modules else 'CLEAN')"
                % (HERE, PARENT))
        result = subprocess.run([sys.executable, "-c", code],
                                capture_output=True, text=True, check=False,
                                cwd=PARENT)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("CLEAN", result.stdout,
                      "the reference suite imported the audited engine")

    def test_no_source_file_mentions_the_engine_in_an_import(self):
        offenders = []
        for name in sorted(os.listdir(HERE)):
            # this file names the import in its own assertion, so it is skipped
            if not name.endswith(".py") or name == os.path.basename(__file__):
                continue
            with open(os.path.join(HERE, name), encoding="utf-8") as fh:
                for number, line in enumerate(fh, start=1):
                    stripped = line.strip()
                    if stripped.startswith("#"):
                        continue
                    if "import omega_sim" in stripped or "from omega_sim" in stripped:
                        offenders.append(f"{name}:{number}")
        self.assertEqual(offenders, [], f"engine imports found: {offenders}")


class TestConformance(unittest.TestCase):
    def test_recorded_results_conform(self):
        path = os.path.join(PARENT, "results", "omega2_results.json")
        if not os.path.exists(path):
            self.skipTest("recorded results are not present")
        passed, failed = conformance.run(path, verbose=False)
        self.assertEqual(failed, 0)
        self.assertGreaterEqual(passed, 4)

    def test_empty_denominators_are_reported_not_hidden(self):
        path = os.path.join(PARENT, "results", "omega2_results.json")
        if not os.path.exists(path):
            self.skipTest("recorded results are not present")
        import json
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        _ok, detail, _worst = conformance.check_wilson_and_proportions(data)
        self.assertIn("empty-denominator", detail)
        self.assertIn("p = null", detail)
        self.assertIn("undefined_no_observations", detail)

    def test_a_zero_rate_in_an_empty_denominator_is_refused(self):
        # Conformance must not accept p = 0 where no observation exists: that is
        # the defect OMEGA3-013 removes, and it must not come back unnoticed.
        data = {"block": {"cell": {"k": 0, "n": 0, "p": 0.0,
                                    "status": "undefined_no_observations",
                                    "wilson": [0.0, 1.0], "wilson_informative": False}}}
        ok, detail, _worst = conformance.check_wilson_and_proportions(data)
        self.assertFalse(ok, detail)
        self.assertIn("p=0.0", detail)

    def test_a_missing_status_in_an_empty_denominator_is_refused(self):
        data = {"block": {"cell": {"k": 0, "n": 0, "p": None,
                                    "wilson": [0.0, 1.0], "wilson_informative": False}}}
        ok, detail, _worst = conformance.check_wilson_and_proportions(data)
        self.assertFalse(ok, detail)
        self.assertIn("explicit status", detail)


class TestEngineMinimum(unittest.TestCase):
    """The independent re-derivation of the published minimum sizes."""

    def test_the_incomplete_beta_tail_matches_the_quadrature_route(self):
        import numpy as np
        for t, df in ((1.812, 10), (2.228, 10), (0.3, 40), (-1.5, 30)):
            got = float(emin.t_sf_betainc(np.array([t]), df)[0])
            self.assertAlmostEqual(got, rm.t_sf_by_quadrature(t, df), places=12)

    def test_the_generated_pair_carries_the_declared_correlation(self):
        import numpy as np
        rng = np.random.Generator(np.random.PCG64(np.random.SeedSequence([1, 2, 3])))
        for rho in (0.0, 0.5, -0.3):
            s = emin.draw(41, rho, 4000, rng)
            got = float(np.corrcoef(s["CR"].ravel(), s["VD"].ravel())[0, 1])
            self.assertAlmostEqual(got, rho, delta=0.03)

    def test_power_grows_with_the_size(self):
        small = emin.power("F_B_rel_vd", 0.5, 30, reps=4000)
        large = emin.power("F_B_rel_vd", 0.5, 40, reps=4000)
        self.assertLess(small["power"], large["power"])

    def test_a_row_carries_its_standard_error_and_its_interval(self):
        row = emin.power("F_B_rel_vd", 0.5, 33, reps=4000)
        self.assertGreater(row["se"], 0.0)
        self.assertLessEqual(row["ci"][0], row["power"])
        self.assertLessEqual(row["power"], row["ci"][1])
        lo, hi = emin.wilson(5, 10)
        self.assertAlmostEqual(lo, 0.2366, places=4)
        self.assertAlmostEqual(hi, 0.7634, places=4)

    def test_a_size_is_resolved_only_when_its_interval_leaves_the_target(self):
        # 4 000 replicates are not enough to separate 0.80 from 0.80; the rule
        # doubles until the interval leaves the target or the cap is reached.
        row = emin.power_resolved("F_B_rel_vd", 0.5, 33, base_reps=4000, max_reps=16000)
        self.assertGreaterEqual(row["doublings"], 1)
        self.assertLessEqual(row["reps"], 16000)
        self.assertIn(row["relation"], ("above", "below", "unresolved"))
        self.assertEqual(row["resolved"], row["relation"] != "unresolved")

    def test_every_search_is_discovered_from_the_results(self):
        import json
        path = os.path.join(PARENT, "results", "omega2_results.json")
        if not os.path.exists(path):
            self.skipTest("recorded results are not present")
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        specs = emin.discover_searches(data)
        self.assertEqual(len(specs), 5, [s["id"] for s in specs])
        for spec in specs:
            self.assertLess(spec["n_lo"], spec["n_hi"])
            self.assertEqual(spec["conditions"], emin.CLAIMS[spec["formulation"]])
        # A search that nobody listed in this module is still picked up.
        data["future_block"] = {"rho9": {"point": 50, "wilson_lower": 52,
                                          "trace": {"50": {"p": 0.8}},
                                          "params": {"formulation": "F_C_all3",
                                                     "conditions": ["rel", "abs", "vd"],
                                                     "n_lo": 40, "n_hi": 60,
                                                     "rho_cr_vd": 0.9, "step": 1,
                                                     "reps": 20000, "target": 0.8}}}
        ids = [spec["id"] for spec in emin.discover_searches(data)]
        self.assertIn("future_block/rho9", ids)

    def test_the_committed_trace_covers_every_size_and_passes(self):
        import json
        path = os.path.join(PARENT, "results", "omega2_results.json")
        if not os.path.exists(path):
            self.skipTest("recorded results are not present")
        if not os.path.exists(emin.DEFAULT_TRACE):
            self.skipTest("the independent trace is not present")
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        trace = emin.load(emin.DEFAULT_TRACE)
        problems, lines = emin.compare(data, trace)
        self.assertEqual(problems, [], lines)
        for spec in emin.discover_searches(data):
            entry = trace["searches"][spec["id"]]
            planned = set(range(spec["n_lo"], spec["n_hi"] + 1, spec["step"]))
            self.assertEqual({int(n) for n in entry["sizes"]}, planned)
        self.assertEqual(len(lines), 5 + sum(
            1 for line in lines if line.startswith("    unresolved")))

    def test_a_shifted_point_is_refused(self):
        import json
        path = os.path.join(PARENT, "results", "omega2_results.json")
        if not os.path.exists(path):
            self.skipTest("recorded results are not present")
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        data["fb_minn"]["rho0.5"]["point"] = 44
        problems, _lines = emin.compare_recorded(data)
        self.assertTrue(any("rho0.5" in p for p in problems), problems)

    def test_a_shard_missing_a_size_fails_the_coverage_check(self):
        import json
        if not os.path.exists(emin.DEFAULT_TRACE):
            self.skipTest("the independent trace is not present")
        trace = emin.load(emin.DEFAULT_TRACE)
        sid = "minn/F_C_all3"
        victim = sorted(trace["searches"][sid]["sizes"], key=int)[0]
        del trace["searches"][sid]["sizes"][victim]
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "merged.json")
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(trace, fh)
            code = emin.main(["coverage", "--trace", path,
                              "--reference", emin.DEFAULT_TRACE])
        self.assertEqual(code, 1)

    def test_a_trace_with_a_gap_is_refused(self):
        import json
        path = os.path.join(PARENT, "results", "omega2_results.json")
        if not os.path.exists(path):
            self.skipTest("recorded results are not present")
        if not os.path.exists(emin.DEFAULT_TRACE):
            self.skipTest("the independent trace is not present")
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        trace = emin.load(emin.DEFAULT_TRACE)
        sid = "minn/F_A_abs_vd"
        victim = sorted(trace["searches"][sid]["sizes"], key=int)[len(trace["searches"][sid]["sizes"]) // 2]
        del trace["searches"][sid]["sizes"][victim]
        problems, _lines = emin.compare(data, trace)
        self.assertTrue(any("not re-simulated" in p for p in problems), problems)


class TestReferenceMath(unittest.TestCase):
    def test_wilson_quadratic_matches_special_case(self):
        for n in (3, 10, 100):
            _lo, hi = rm.wilson_by_score_quadratic(0, n, 1.959963984540054)
            self.assertAlmostEqual(hi, rm.wilson_special_case_upper(0, n, 1.959963984540054),
                                   places=14)

    def test_holm_does_not_reject_after_a_failure(self):
        rej = rm.holm_step_down([0.001, 0.02, 0.03, 0.04], 0.05)
        self.assertEqual(rej, [True, False, False, False])

    def test_determinant_identity(self):
        for triple in ((0.5, 0.0, 0.5), (0.2, 0.2, 0.9), (0.9, 0.9, -0.9)):
            a, b, c = triple
            self.assertAlmostEqual(rm.det3_by_cofactor(rm.correlation_matrix(a, b, c)),
                                   rm.det_correlation_identity(a, b, c), places=14)

    def test_exact_binomial_is_normalised(self):
        for n in (1, 5, 40):
            self.assertAlmostEqual(rm.binomial_tails(n, 0.5)[0], 1.0, places=12)

    def test_enumeration_is_first_success(self):
        n = rm.smallest_n_by_enumeration(0.5, 0.8, 0.05, 0.80)
        self.assertGreaterEqual(rm.joint_power(n, 0.5, 0.8, 0.05), 0.80)
        self.assertLess(rm.joint_power(n - 1, 0.5, 0.8, 0.05), 0.80 if n > 1 else 1.0)


if __name__ == "__main__":
    unittest.main()
