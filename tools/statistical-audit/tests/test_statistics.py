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

    def test_rng_stream_prefix_is_stable(self):
        # What the engine actually promises: `rng(cell)` is a fixed stream, so a
        # 2000-replicate run shares its first draws with a 4000-replicate run of
        # the same cell.  This checks the generator, NOT the aggregate cells: a
        # count over 2000 replicates is not a prefix of a count over 4000.
        short = o.rng("prefix", 7).standard_normal(2000)
        long = o.rng("prefix", 7).standard_normal(4000)
        self.assertTrue(np.array_equal(short, long[:2000]))

    def test_different_cells_get_different_streams(self):
        a = o.rng("prefix", 7).standard_normal(5)
        b = o.rng("prefix", 8).standard_normal(5)
        self.assertFalse(np.array_equal(a, b))


class TestEstimand(unittest.TestCase):
    """The two readings of CR are different parameters (OMEGA2-REV-001)."""

    def test_ratio_of_means_differs_from_mean_of_ratios(self):
        # bias_cell reports both on the same draws: with rho(S0, CR) = -0.5 they
        # differ by about 0.045, 15 % of the 0.30 margin.
        c = o.bias_cell(40.0, 12.0, 0.45, 20.0, reps=8000, rho_s0_cr=-0.5, tag=91)
        self.assertGreater(abs(c["unconditional_cr"] - c["ratio_of_means_cr"]), 0.03)

    def test_both_estimands_are_at_level_at_their_own_boundary(self):
        # mu_CR = 0.30 and mu_dS = 0.30 * mu0 are the same configuration here, so
        # both nulls are true and both marginal tests must sit near alpha.
        mean_ratios = o.formulation_cell(0.30, 40.0, 12.0, 20.0, 41, 6000,
                                         estimand="mean_ratios", tag=92)
        ratio_means = o.formulation_cell(0.30, 40.0, 12.0, 20.0, 41, 6000,
                                         estimand="ratio_of_means", tag=92)
        self.assertLessEqual(mean_ratios["F_B_rel_vd"]["p"], 0.07)
        self.assertLessEqual(ratio_means["F_B_rel_vd"]["p"], 0.07)

    def test_ratio_of_normals_model_is_not_the_normal_model(self):
        # When the gain is normal and S(0) is normal, CR = dS / S(0) is skewed
        # with a heavy left tail; the declared normal model does not reproduce it.
        c = o.formulation_cell(0.45, 40.0, 12.0, 20.0, 41, 6000,
                               model="ratio_of_normals", mu_ds=18.0, sd_ds=12.0, tag=93)
        self.assertGreater(c["skew_cr"], 0.5)
        self.assertGreater(c["p_cr_negative"], 0.0)


class TestMeasurementError(unittest.TestCase):
    """Five measurements with SD 3 points enter dS and only dS (OMEGA2-REV-005)."""

    def test_relative_clause_is_unaffected(self):
        # The relative clause never reads S(0), so its power must not move.
        clean = o.formulation_cell(0.45, 40.0, 12.0, 20.0, 41, 6000, measure_sd=0.0, tag=94)
        noisy = o.formulation_cell(0.45, 40.0, 12.0, 20.0, 41, 6000, measure_sd=3.0, tag=95)
        self.assertAlmostEqual(clean["F_B_rel_vd"]["p"], noisy["F_B_rel_vd"]["p"],
                               delta=0.02)

    def test_measurement_error_barely_moves_the_absolute_clause(self):
        # Five measurements with SD 3 add 3^2/5 = 1.8 to Var(S(0)), about 1 % of
        # the 12^2 between-seed variance, so the power change is below Monte Carlo
        # noise.  That is the measured answer: the declared error is not what
        # limits the absolute clause, its effect size is.
        clean = o.formulation_cell(0.45, 40.0, 12.0, 20.0, 41, 6000, measure_sd=0.0, tag=94)
        noisy = o.formulation_cell(0.45, 40.0, 12.0, 20.0, 41, 6000, measure_sd=3.0, tag=95)
        self.assertLess(abs(noisy["F_A_abs_vd"]["p"] - clean["F_A_abs_vd"]["p"]), 0.03)
        self.assertAlmostEqual(noisy["mean_ds"], clean["mean_ds"], delta=0.3)


class TestOptionD(unittest.TestCase):
    """One decision rule at two levels: a false clause and a true one."""

    def test_tightening_removes_the_legitimate_power(self):
        loose = o.calibrated_selector(40.0, 12.0, 0.45, 20.0, 41, 6000, 0.05, tag=95)
        tight = o.calibrated_selector(40.0, 12.0, 0.45, 20.0, 41, 6000, 1e-6, tag=96)
        self.assertGreater(loose["decision"]["p"], 0.30)
        self.assertLess(tight["decision"]["p"], 0.05)

    def test_a_true_absolute_clause_is_asserted_with_every_branch(self):
        # mu_CR = 0.45 gives E[dS] = 18 > 15, so a decision in either branch is
        # a decision about a true claim: that is the power a calibration must keep.
        c = o.calibrated_selector(40.0, 12.0, 0.45, 20.0, 41, 6000, 0.05, tag=97)
        self.assertGreater(c["p_abs_true"]["p"], 0.30)
        self.assertGreater(c["p_rel_true"]["p"], 0.80)


if __name__ == "__main__":
    unittest.main(verbosity=2)
