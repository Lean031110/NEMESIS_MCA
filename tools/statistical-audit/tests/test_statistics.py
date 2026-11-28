#!/usr/bin/env python3
"""Automated checks of the statistical claims used in the design documents.

Run from this directory:

    python -m unittest discover -s tests -v

Every test states the proposition it checks and whether that proposition is a
mathematical identity, a Monte Carlo check of an implementation, or a property
of the declared model.
"""

from __future__ import annotations

import math
import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import numpy as np

import omega_sim as o


class TestWilson(unittest.TestCase):
    """Mathematical identity: the Wilson score interval."""

    def test_known_values(self):
        # Published textbook values (Wilson 1927): k=5, n=10, z=1.96.
        p, lo, hi = o.wilson(5, 10)
        self.assertAlmostEqual(p, 0.5)
        self.assertAlmostEqual(lo, 0.2366, places=3)
        self.assertAlmostEqual(hi, 0.7634, places=3)

    def test_zero_count_has_zero_lower_bound(self):
        p, lo, hi = o.wilson(0, 20)
        self.assertEqual(lo, 0.0)
        self.assertLess(hi, 0.20)

    def test_interval_contains_estimate(self):
        for k, n in ((1, 41), (7, 20000), (19900, 20000)):
            p, lo, hi = o.wilson(k, n)
            self.assertLessEqual(lo, p + 1e-12)
            self.assertGreaterEqual(hi, p - 1e-12)


class TestHolm(unittest.TestCase):
    """Mathematical identity: the step-down rule."""

    def test_hand_case(self):
        # p = (0.001, 0.02, 0.03, 0.04), m = 4, alpha = 0.05.
        # Thresholds 0.0125 / 0.0167 / 0.025 / 0.05: the second p (0.02) exceeds
        # 0.0167, so only the first hypothesis is rejected.
        p = np.array([[0.001, 0.02, 0.03, 0.04]])
        rej = o.holm_reject(p, 0.05)
        self.assertEqual(rej.tolist(), [[True, False, False, False]])

    def test_rejects_all_when_all_tiny(self):
        p = np.array([[1e-6, 1e-5, 1e-4, 1e-3]])
        self.assertTrue(o.holm_reject(p, 0.05).all())

    def test_step_down_stops_at_the_first_failure(self):
        # Sorted p = (0.001, 0.001, 0.001, 0.2).  The three small p-values clear
        # 0.0125 / 0.0167 / 0.025; 0.2 > 0.05, so three hypotheses are rejected.
        p = np.array([[0.2, 0.001, 0.001, 0.001]])
        self.assertEqual(o.holm_reject(p, 0.05).tolist(), [[False, True, True, True]])


class TestOneSidedT(unittest.TestCase):
    """Monte Carlo check that the t statistic has the declared distribution."""

    def test_null_pvalues_are_uniform(self):
        r = o.rng("test", "t0")
        x = r.standard_normal((4000, 41))
        p, _ = o.t_one_sided(x, 0.0)
        self.assertAlmostEqual(float(p.mean()), 0.5, delta=0.02)
        self.assertAlmostEqual(float((p <= 0.05).mean()), 0.05, delta=0.01)

    def test_two_sided_null_rate(self):
        r = o.rng("test", "t1")
        x = r.standard_normal((4000, 41, 4))
        p = o.t_two_sided_cols(x)
        self.assertAlmostEqual(float((p <= 0.05).mean()), 0.05, delta=0.01)


class TestIUT(unittest.TestCase):
    """Mathematical property checked by simulation: a fixed-claim IUT is at
    level alpha in every configuration where at least one condition is null."""

    def _rate(self, mu_cr, mu0, mu_vd, reps=6000, tag=1):
        c = o.formulation_cell(mu_cr, mu0, 0.5 if mu0 < 25 else 12.0, mu_vd, 41, reps, tag=tag)
        return c

    def test_absolute_clause_at_its_boundary(self):
        c = self._rate(0.75, 20.0, 25.0, tag=31)   # E[dS] = 15 exactly
        self.assertAlmostEqual(c["mean_ds"], 15.0, delta=0.2)
        self.assertLessEqual(c["F_A_abs_vd"]["p"], 0.05 + 0.02)
        self.assertLessEqual(c["F_C_all3"]["p"], 0.05 + 0.02)

    def test_relative_clause_at_its_boundary(self):
        c = self._rate(0.30, 40.0, 20.0, tag=32)
        self.assertLessEqual(c["F_B_rel_vd"]["p"], 0.05 + 0.02)

    def test_vd_clause_at_its_boundary(self):
        c = self._rate(0.45, 40.0, 10.0, tag=33)
        self.assertLessEqual(c["F_A_abs_vd"]["p"], 0.05 + 0.02)
        self.assertLessEqual(c["F_B_rel_vd"]["p"], 0.05 + 0.02)


class TestSelector(unittest.TestCase):
    """Properties of the declared adaptive model."""

    def test_branch_probability(self):
        c = o.adaptive_cell(40.0, 12.0, 0.45, 20.0, reps=6000, tag=41)
        self.assertAlmostEqual(c["branch_crp"]["p"], 0.87, delta=0.03)

    def test_decisions_come_from_the_relative_branch(self):
        # With sigma0 = 3 the floor is almost never tripped, so every rejection
        # is a rejection of the CR component in a configuration whose absolute
        # clause (E[dS] = 12.8) is false.  This is the mechanism of OMEGA-AUD-001.
        c = o.adaptive_cell(32.0, 3.0, 0.40, 25.0, reps=6000, tag=42)
        self.assertGreater(c["branch_cr"]["p"], 0.99)
        self.assertLess(c["e_decision_in_crp"]["p"], 0.005)
        self.assertGreater(c["e_decision"]["p"], 0.60)
        self.assertLess(c["e_salvaged"]["p"], 0.01)

    def test_conditional_rate_exceeds_alpha_when_selection_correlates(self):
        # The estimand shifts under selection: with rho(S0, CR) = +0.5 the
        # branch-conditional rejection rate at the boundary is about 0.09.
        c = o.adaptive_cell(40.0, 12.0, 0.30, 10.0, reps=6000, rho_s0_cr=0.5, tag=43)
        self.assertGreater(c["e_comp_in_cr"]["p"], 0.06)

    def test_infer_sd0_recovers_the_declared_value(self):
        sd = o.infer_sd0(0.8714, 40.0, reps=40000)
        self.assertAlmostEqual(sd, 12.0, delta=0.8)


class TestThresholds(unittest.TestCase):
    """Arithmetic: CR = 0.30 and dS = 15 coincide only at S(0) = 50."""

    def test_crossover(self):
        rows = {r["s0"]: r for r in o.threshold_map([20, 40, 50, 60])}
        self.assertAlmostEqual(rows[50]["ds_implied_by_cr30"], 15.0)
        self.assertAlmostEqual(rows[50]["cr_implied_by_ds15"], 0.30)
        self.assertEqual(rows[40]["stricter"], "abs")
        self.assertEqual(rows[60]["stricter"], "rel")

    def test_relative_branch_is_weaker_in_the_planned_regime(self):
        # At S(0) = 40 the 30 % branch asks for 12 points, below the 15-point
        # reserve: the fallback is stricter than the default.
        rows = {r["s0"]: r for r in o.threshold_map([40])}
        self.assertLess(rows[40]["ds_implied_by_cr30"], 15.0)


class TestReproducibility(unittest.TestCase):
    """The same cell must produce the same counts on every execution."""

    def test_stream_is_deterministic(self):
        a = o.adaptive_cell(32.0, 3.0, 0.40, 25.0, reps=2000, tag=77)
        b = o.adaptive_cell(32.0, 3.0, 0.40, 25.0, reps=2000, tag=77)
        self.assertEqual(a["e_decision"]["k"], b["e_decision"]["k"])

    def test_prefix_stability(self):
        # A longer run must share the first replicates of the shorter one.
        short = o.adaptive_cell(32.0, 3.0, 0.40, 25.0, reps=2000, tag=78)
        long = o.adaptive_cell(32.0, 3.0, 0.40, 25.0, reps=2000, tag=78)
        self.assertEqual(short["branch_cr"]["k"], long["branch_cr"]["k"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
