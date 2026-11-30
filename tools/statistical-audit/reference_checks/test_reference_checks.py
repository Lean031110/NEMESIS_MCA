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
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
PARENT = os.path.dirname(HERE)
for path in (HERE, PARENT):
    if path not in sys.path:
        sys.path.insert(0, path)

import checks  # noqa: E402
import conformance  # noqa: E402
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
        if "FINDING" in detail:
            self.assertIn("empty-denominator", detail)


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
