#!/usr/bin/env python3
"""Automated checks of the statistical claims used in the design documents.

Run from this directory:

    python -m unittest discover -s tests -v

Every test states the proposition it checks and whether that proposition is a
mathematical identity, a Monte Carlo check of an implementation, or a property
of the declared model.
"""

from __future__ import annotations

import json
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

    def test_no_denominator_has_no_estimate(self):
        # No trials: there is no proportion, so the routine must refuse instead
        # of fabricating a point estimate of zero (OMEGA3-013).
        with self.assertRaises(ValueError):
            o.wilson(0, 0)


class TestNoObservationsCell(unittest.TestCase):
    """The explicit no-observation representation, and only that one."""

    def test_estimated_cell_is_marked(self):
        c = o.cell(7, 20)
        self.assertEqual(c["status"], o.ESTIMATED)
        self.assertAlmostEqual(c["p"], 0.35)
        self.assertTrue(c["wilson_informative"])
        self.assertNotIn(None, c.values())

    def test_empty_denominator_publishes_null_and_a_status(self):
        c = o.cell(0, 0)
        self.assertEqual((c["k"], c["n"]), (0, 0))
        self.assertIsNone(c["p"])
        self.assertEqual(c["status"], o.NO_OBSERVATIONS)
        self.assertEqual(c["wilson"], [0.0, 1.0])
        self.assertFalse(c["wilson_informative"])

    def test_an_event_in_an_empty_denominator_is_refused(self):
        with self.assertRaises(ValueError):
            o.cell(3, 0)

    def test_a_negative_denominator_is_refused(self):
        with self.assertRaises(ValueError):
            o.cell(0, -1)

    def test_there_is_exactly_one_no_observation_representation(self):
        # Every way of writing "no observations" must produce this dict and no
        # other: k = 0 and n = 0 are kept, p is null, the interval is the whole
        # parameter range and it is flagged non-informative.
        self.assertEqual(o.cell(0, 0), {"k": 0, "n": 0, "p": None,
                                        "status": o.NO_OBSERVATIONS,
                                        "wilson": [0.0, 1.0],
                                        "wilson_informative": False})
        with self.assertRaises(ValueError):
            o.cell(1, 0)

    def test_every_cell_of_a_run_declares_its_state(self):
        c = o.formulation_cell(0.45, 40.0, 12.0, 20.0, 8, 200, tag=91)
        cells = [v for v in c.values() if isinstance(v, dict) and "k" in v]
        cells += list(c["components"].values())
        self.assertTrue(cells)
        for cell in cells:
            self.assertIn(cell["status"], (o.ESTIMATED, o.NO_OBSERVATIONS))
            self.assertEqual(cell["wilson_informative"], cell["n"] > 0)
            if cell["n"] == 0:
                self.assertIsNone(cell["p"])
            else:
                self.assertAlmostEqual(cell["p"], cell["k"] / cell["n"])

    def test_robustness_cells_with_an_empty_reserve_branch(self):
        # sd0 = 1: S(0) is never below the floor, so no campaign takes the
        # reserve branch.  The branch *rate* is a real zero out of `reps`
        # (k = 0, n = reps); the conditional cell inside that branch has no
        # observations at all (n = 0) and is kept and declared, not published
        # as a rate of zero.
        c = o.adaptive_cell(32.0, 1.0, 0.40, 25.0, reps=2000, tag=92)
        self.assertEqual((c["branch_crp"]["k"], c["branch_crp"]["n"]), (0, 2000))
        self.assertEqual(c["branch_crp"]["p"], 0.0)
        self.assertEqual(c["branch_crp"]["status"], o.ESTIMATED)
        self.assertEqual(c["e_comp_in_crp"]["n"], 0)
        self.assertIsNone(c["e_comp_in_crp"]["p"])
        self.assertEqual(c["e_comp_in_crp"]["status"], o.NO_OBSERVATIONS)
        self.assertFalse(c["e_comp_in_crp"]["wilson_informative"])


class TestCellContract(unittest.TestCase):
    """`cell` validates its counts and cannot be talked out of its contract.

    Every case here is a way of publishing a statistic that was never measured
    or that disagrees with its own denominator; each one must fail loudly.
    """

    def test_a_float_count_is_refused_not_truncated(self):
        # int(0.999) would be 0: a denominator of one observation silently
        # becoming zero is exactly the defect the contract prevents.
        with self.assertRaises(TypeError):
            o.cell(3, 4.0)
        with self.assertRaises(TypeError):
            o.cell(0.999, 4)
        with self.assertRaises(TypeError):
            o.cell(3, 4.999)

    def test_a_string_or_boolean_count_is_refused(self):
        with self.assertRaises(TypeError):
            o.cell("3", 4)
        with self.assertRaises(TypeError):
            o.cell(3, True)
        with self.assertRaises(TypeError):
            o.cell(False, False)

    def test_a_numpy_integer_count_is_accepted_and_normalised(self):
        c = o.cell(np.int64(7), np.int32(20))
        self.assertIsInstance(c["k"], int)
        self.assertIsInstance(c["n"], int)
        self.assertAlmostEqual(c["p"], 0.35)

    def test_an_event_larger_than_its_denominator_is_refused(self):
        with self.assertRaises(ValueError):
            o.cell(5, 4)
        with self.assertRaises(ValueError):
            o.wilson(5, 4)

    def test_a_negative_event_is_refused(self):
        with self.assertRaises(ValueError):
            o.cell(-1, 4)

    def test_extra_cannot_override_a_contract_field(self):
        for field, value in (("k", 1), ("n", 999), ("p", 0.5), ("status", "estimated"),
                             ("wilson", [0.0, 1.0]), ("wilson_informative", False)):
            with self.subTest(field=field):
                with self.assertRaises(TypeError):
                    o.cell(3, 4, **{field: value})

    def test_extra_cannot_turn_an_empty_denominator_into_an_estimate(self):
        for field, value in (("p", 0.0), ("status", o.ESTIMATED),
                             ("wilson_informative", True), ("k", 1), ("n", 5)):
            with self.subTest(field=field):
                with self.assertRaises(TypeError):
                    o.cell(0, 0, **{field: value})

    def test_extra_annotations_are_kept_beside_the_contract(self):
        c = o.cell(7, 20, label="F-B", reps=20000)
        self.assertEqual(c["label"], "F-B")
        self.assertEqual(c["reps"], 20000)
        self.assertEqual(set(o.CELL_FIELDS) - set(c), set())
        for field in o.CELL_FIELDS:
            self.assertIn(field, c)

    def test_the_declared_cell_fields_are_the_published_ones(self):
        self.assertEqual(list(o.CELL_FIELDS),
                         ["k", "n", "p", "status", "wilson", "wilson_informative"])
        self.assertEqual(o.CELL_SCHEMA_VERSION, 2)


class TestWilsonContract(unittest.TestCase):
    """`wilson` validates k, n and z explicitly."""

    def test_k_outside_the_denominator_is_refused(self):
        with self.assertRaises(ValueError):
            o.wilson(21, 20)

    def test_a_float_or_string_count_is_refused(self):
        with self.assertRaises(TypeError):
            o.wilson(5.0, 10)
        with self.assertRaises(TypeError):
            o.wilson(5, "10")

    def test_a_negative_or_zero_denominator_is_refused(self):
        with self.assertRaises(ValueError):
            o.wilson(0, -2)
        with self.assertRaises(ValueError):
            o.wilson(0, 0)

    def test_a_non_finite_or_non_positive_level_is_refused(self):
        for z in (0.0, -1.96, float("nan"), float("inf")):
            with self.subTest(z=z):
                with self.assertRaises(ValueError):
                    o.wilson(5, 10, z=z)
        with self.assertRaises(TypeError):
            o.wilson(5, 10, z="1.96")
        with self.assertRaises(TypeError):
            o.wilson(5, 10, z=True)

    def test_a_wider_level_widens_the_interval(self):
        _p, lo90, hi90 = o.wilson(5, 40, z=1.6448536269514722)
        _p, lo95, hi95 = o.wilson(5, 40, z=1.959963984540054)
        self.assertLess(lo95, lo90)
        self.assertGreater(hi95, hi90)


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
    """A fixed-claim IUT is at level alpha when at least one clause is null.

    Each configuration puts one clause exactly on its boundary and makes the
    other clauses reject almost surely, so the rate of the whole conjunction is
    the level of the null clause.  The criterion is two-sided: the Wilson
    interval of the observed rate must contain 0.05.  A routine that always
    returns 0 (interval [0; 0,0002]) or always 1 ([0,9998; 1]) fails; the old
    one-sided `rate <= 0.05 + tolerance` assertion accepted both (OMEGA3-008).
    """

    def assert_level(self, c, alpha=0.05):
        p, lo, hi = o.wilson(c["k"], c["n"])
        self.assertLessEqual(lo, alpha, f"rate {p:.4f}: interval [{lo:.4f}; {hi:.4f}] is above alpha")
        self.assertGreaterEqual(hi, alpha, f"rate {p:.4f}: interval [{lo:.4f}; {hi:.4f}] is below alpha")

    def test_absolute_clause_at_its_boundary(self):
        # mu0 = 20, mu_CR = 0.75 -> E[dS] = 15 exactly; VD rejects almost surely.
        c = o.formulation_cell(0.75, 20.0, 0.5, 25.0, 41, 20000, tag=31)
        self.assertAlmostEqual(c["sample_mean_ds"], 15.0, delta=0.2)
        self.assertGreater(c["components"]["vd"]["p"], 0.98)
        self.assert_level(c["F_A_abs_vd"])
        self.assert_level(c["F_C_all3"])

    def test_relative_clause_at_its_boundary(self):
        # mu_CR = 0.30 exactly; VD is far from its own boundary.
        c = o.formulation_cell(0.30, 40.0, 12.0, 30.0, 41, 20000, tag=32)
        self.assertGreater(c["components"]["vd"]["p"], 0.98)
        self.assert_level(c["F_B_rel_vd"])

    def test_vd_clause_at_its_boundary(self):
        # mu_VD = 10 exactly; both other clauses reject almost surely.
        c = o.formulation_cell(0.60, 40.0, 12.0, 10.0, 41, 20000, tag=33)
        self.assertGreater(c["components"]["rel"]["p"], 0.98)
        self.assertGreater(c["components"]["abs"]["p"], 0.98)
        self.assert_level(c["F_A_abs_vd"])
        self.assert_level(c["F_B_rel_vd"])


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

    def test_infer_sd0_inverts_one_fixed_stream(self):
        # The candidate value is a scale on one fixed set of draws (common random
        # numbers), so the inversion is deterministic and repeating it is exact.
        # It is NOT an independent recovery: the same engine produced the target.
        a = o.infer_sd0(0.8714, 40.0, reps=20000)
        b = o.infer_sd0(0.8714, 40.0, reps=20000)
        self.assertEqual(a, b)
        self.assertAlmostEqual(a, 12.0, delta=0.8)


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
        # Under ratio_of_normals the generated CR has a heavy left tail while the
        # normal model does not.  The old version asserted skewness > 0.5, i.e.
        # the sign of a statistic that does not even estimate a population
        # third moment here; the reference is now corr(dS, VD), the declared
        # parameter of that model (OMEGA3-002, OMEGA3-005).
        ratio = o.formulation_cell(0.45, 40.0, 12.0, 20.0, 41, 6000,
                                   model="ratio_of_normals", mu_ds=18.0, sd_ds=12.0,
                                   rho_ds_vd=0.5, tag=93)
        normal = o.formulation_cell(0.45, 40.0, 12.0, 20.0, 41, 6000, tag=93)
        self.assertAlmostEqual(ratio["corr_ds_vd"], 0.5, delta=0.02)
        self.assertGreater(ratio["p_cr_negative"], normal["p_cr_negative"])
        self.assertIn("does not exist", ratio["moments"])
        self.assertIn("moments exist", normal["moments"])


class TestMeasurementError(unittest.TestCase):
    """Five measurements with SD 3 points enter S(0) and only S(0).

    The base sample and the measurement noise are drawn from two independent
    streams, so the two branches share the base sample exactly (OMEGA3-006).
    The check is an identity on the arrays, not a comparison of two powers that
    happen to be close.
    """

    def test_the_two_branches_share_exactly_the_same_base_sample(self):
        clean = o.formulation_sample(0.45, 40.0, 12.0, 20.0, 41, 4000,
                                     measure_sd=0.0, tag=7)
        noisy = o.formulation_sample(0.45, 40.0, 12.0, 20.0, 41, 4000,
                                     measure_sd=o.MEASURE_SD, tag=7)
        # The measurement error enters S(0) only, so CR and VD are the same
        # arrays in both branches; the difference is a mean-zero noise term of
        # the declared size on S(0) and therefore on dS.
        for key in ("CR", "VD"):
            self.assertTrue(np.array_equal(clean[key], noisy[key]),
                            f"{key} changed when the measurement error was enabled")
        self.assertFalse(np.array_equal(clean["S0"], noisy["S0"]))
        self.assertFalse(np.array_equal(clean["dS"], noisy["dS"]))
        added = noisy["S0"] - clean["S0"]
        self.assertAlmostEqual(float(added.mean()), 0.0, delta=0.01)
        self.assertAlmostEqual(float(added.std(ddof=1)), o.MEASURE_SD / math.sqrt(o.N_MEAS),
                               delta=0.01)
        self.assertAlmostEqual(float((noisy["dS"] - clean["dS"]).mean()), 0.0, delta=0.2)

    def test_relative_and_vd_clauses_are_bit_identical(self):
        # Same tag = same base stream, so the counts are equal as integers, not
        # merely close.  Only dS (the absolute clause) can move.
        clean = o.formulation_cell(0.45, 40.0, 12.0, 20.0, 41, 6000, measure_sd=0.0, tag=94)
        noisy = o.formulation_cell(0.45, 40.0, 12.0, 20.0, 41, 6000,
                                   measure_sd=o.MEASURE_SD, tag=94)
        self.assertEqual(clean["components"]["rel"]["k"], noisy["components"]["rel"]["k"])
        self.assertEqual(clean["components"]["vd"]["k"], noisy["components"]["vd"]["k"])

    def test_measurement_error_barely_moves_the_absolute_clause(self):
        # Five measurements with SD 3 add 3^2/5 = 1.8 to Var(S(0)), about 1 % of
        # the 12^2 between-seed variance.  That is the measured answer: the
        # declared error is not what limits the absolute clause, its effect size is.
        clean = o.formulation_cell(0.45, 40.0, 12.0, 20.0, 41, 6000, measure_sd=0.0, tag=94)
        noisy = o.formulation_cell(0.45, 40.0, 12.0, 20.0, 41, 6000,
                                   measure_sd=o.MEASURE_SD, tag=94)
        self.assertLess(abs(noisy["F_A_abs_vd"]["p"] - clean["F_A_abs_vd"]["p"]), 0.03)
        self.assertLess(abs(noisy["sample_mean_ds"] - clean["sample_mean_ds"]), 0.1)


class TestZeroVariance(unittest.TestCase):
    """The zero-variance convention is explicit and identical in all three t
    routines (OMEGA3-009).  Constant data are not "missing": the test has an
    answer."""

    def test_one_sided(self):
        at = np.full((3, 5), 0.4)
        self.assertTrue((o.t_one_sided(at, 0.4)[0] == 1.0).all())   # exactly at margin
        self.assertTrue((o.t_one_sided(at, 0.3)[0] == 0.0).all())   # above
        self.assertTrue((o.t_one_sided(at, 0.5)[0] == 1.0).all())   # below

    def test_one_sided_columns(self):
        at = np.full((2, 5, 2), 0.4)
        self.assertTrue((o.t_cols(at, 0.4) == 1.0).all())
        self.assertTrue((o.t_cols(at, 0.3) == 0.0).all())
        self.assertTrue((o.t_cols(at, 0.5) == 1.0).all())

    def test_two_sided(self):
        zero = np.zeros((2, 5, 2))
        nonzero = np.full((2, 5, 2), 0.4)
        self.assertTrue((o.t_two_sided_cols(zero) == 1.0).all())
        self.assertTrue((o.t_two_sided_cols(nonzero) == 0.0).all())


class TestCorrelationPropagation(unittest.TestCase):
    """The generated correlation is the declared one, and the two models name
    different magnitudes (OMEGA3-002, OMEGA3-003).

    Tolerances are ten Monte Carlo standard errors: with 8000 replicates of 41
    seeds, sd(corr) = (1-rho^2)/sqrt(328000) <= 0.0014.
    """

    def test_normal_model_generates_the_declared_cr_vd_correlation(self):
        for rho in (0.0, 0.5, 0.9):
            c = o.formulation_cell(0.45, 40.0, 12.0, 20.0, 41, 8000,
                                   rho_cr_vd=rho, tag=101)
            self.assertAlmostEqual(c["corr_cr_vd"], rho, delta=0.01)
            self.assertIsNone(c["rho_ds_vd"])

    def test_ratio_model_generates_the_declared_ds_vd_correlation(self):
        c = o.formulation_cell(0.45, 40.0, 12.0, 20.0, 41, 8000,
                               model="ratio_of_normals", mu_ds=18.0, sd_ds=12.0,
                               rho_ds_vd=0.5, tag=102)
        self.assertAlmostEqual(c["corr_ds_vd"], 0.5, delta=0.01)
        # corr(CR, VD) is a different quantity once CR = dS / S(0); the perfect
        # dependence of the old generator would put it at 1.0.
        self.assertLess(abs(c["corr_cr_vd"]), 0.2)
        self.assertGreater(abs(c["corr_cr_vd"] - c["corr_ds_vd"]), 0.2)

    def test_ratio_model_rejects_the_normal_model_parameter_name(self):
        with self.assertRaises(ValueError):
            o.formulation_sample(0.45, 40.0, 12.0, 20.0, 41, 100,
                                 model="ratio_of_normals", mu_ds=18.0, rho_cr_vd=0.5)
        with self.assertRaises(ValueError):
            o.formulation_sample(0.45, 40.0, 12.0, 20.0, 41, 100,
                                 model="ratio_of_normals", mu_ds=18.0)
        with self.assertRaises(ValueError):
            o.formulation_sample(0.45, 40.0, 12.0, 20.0, 41, 100, rho_ds_vd=0.5)

    def test_the_two_models_are_not_the_same_generator(self):
        normal = o.formulation_sample(0.45, 40.0, 12.0, 20.0, 41, 2000, tag=103)
        ratio = o.formulation_sample(0.45, 40.0, 12.0, 20.0, 41, 2000,
                                     model="ratio_of_normals", mu_ds=18.0,
                                     rho_ds_vd=0.5, tag=103)
        self.assertFalse(np.array_equal(normal["CR"], ratio["CR"]))


class TestAdaptiveCorrelation(unittest.TestCase):
    """The adaptive generator's declared corr(CR, VD) is the generated one.

    CR and VD share the baseline factor Z, so the loading on the shared residual
    factor is not the total correlation.  `adaptive_cell` inverts the relation
    analytically and rejects unattainable combinations (OMEGA3-012).
    """

    def test_residual_inversion_is_the_declared_identity(self):
        cases = ((0.0, 0.0, 0.5), (0.5, 0.3, 0.5), (0.5, 0.3, -0.3),
                 (-0.5, 0.3, 0.2), (-0.5, -0.3, 0.5))
        for a, b, target in cases:
            r = o.adaptive_correlation_residual(a, b, target)
            total = a * b + math.sqrt(1 - a * a) * math.sqrt(1 - b * b) * r
            self.assertAlmostEqual(total, target, places=12)

    def test_generated_correlation_matches_the_declared_total(self):
        # Pooled correlation over 6000 x 41 draws: sd(corr) ~ (1-rho^2)/sqrt(n).
        for a, b, target in ((0.0, 0.0, 0.0), (0.0, 0.0, 0.5),
                             (0.5, 0.3, 0.5), (0.5, 0.3, -0.3),
                             (-0.5, 0.3, 0.2), (-0.5, -0.3, 0.5)):
            c = o.adaptive_cell(40.0, 12.0, 0.45, 20.0, reps=6000,
                                rho_s0_cr=a, rho_s0_vd=b, rho_cr_vd=target, tag=111)
            self.assertAlmostEqual(c["corr_cr_vd_generated"], target, delta=0.03,
                                   msg=f"rho_s0_cr={a}, rho_s0_vd={b}, target={target}")
            self.assertAlmostEqual(c["corr_s0_cr_generated"], a, delta=0.03)
            self.assertAlmostEqual(c["corr_s0_vd_generated"], b, delta=0.03)
            self.assertAlmostEqual(c["rho_cr_vd_target"], target, places=12)

    def test_theoretical_matrix_is_positive_semidefinite(self):
        m = o.adaptive_correlation_matrix(0.5, -0.3, 0.6)
        self.assertAlmostEqual(m[1, 2], 0.6, places=12)
        self.assertGreaterEqual(float(np.linalg.eigvalsh(m).min()), -1e-12)
        self.assertEqual(m[0, 0], 1.0)
        self.assertTrue(np.allclose(m, m.T))

    def test_infeasible_target_is_rejected_not_generated(self):
        # When both marginals are fully determined by Z the residual term
        # vanishes and the only attainable total is 1.0 * 1.0 = 1.
        with self.assertRaises(ValueError):
            o.adaptive_correlation_residual(1.0, 1.0, -0.5)
        # |rho_target - rho_s0_cr*rho_s0_vd| > sqrt((1-a^2)(1-b^2)).
        with self.assertRaises(ValueError):
            o.adaptive_correlation_residual(0.9, 0.9, -0.9)
        self.assertAlmostEqual(o.adaptive_correlation_residual(1.0, 1.0, 1.0), 0.0)

    def test_out_of_range_arguments_are_rejected(self):
        with self.assertRaises(ValueError):
            o.adaptive_cell(40.0, 12.0, 0.45, 20.0, reps=10, rho_cr_vd=1.5)

    def test_the_residual_is_what_the_generator_consumes(self):
        # With rho_s0_cr = 0.5 and rho_s0_vd = 0, the total 0.5 needs a residual
        # of 0.577, not 0.5: the generated matrix must expose which was used.
        c = o.adaptive_cell(40.0, 12.0, 0.45, 20.0, reps=2000,
                            rho_s0_cr=0.5, rho_s0_vd=0.0, rho_cr_vd=0.5, tag=112)
        self.assertAlmostEqual(c["rho_cr_vd_residual_used"], 0.5 / math.sqrt(0.75), places=12)
        self.assertEqual(c["params"]["rho_cr_vd_semantics"], "total corr(CR, VD)")


class TestMinNFormulation(unittest.TestCase):
    """The minimum-size search propagates its parameters and skips no integer
    (OMEGA3-001)."""

    def _run(self, rho, n_hi=30, reps=2000):
        return o.min_n_formulation("F_B_rel_vd", 0.45, 40.0, 12.0, 20.0, reps,
                                   n_lo=28, n_hi=n_hi, rho_cr_vd=rho)

    def test_every_integer_is_visited_and_recorded(self):
        m = self._run(0.0, n_hi=32)
        self.assertEqual(sorted(m["trace"]), [28, 29, 30, 31, 32])
        self.assertEqual(m["step"], 1)
        self.assertEqual(m["params"]["step"], 1)
        self.assertEqual(m["params"]["rho_cr_vd"], 0.0)
        self.assertEqual(m["params"]["formulation"], "F_B_rel_vd")

    def test_the_correlation_reaches_the_cell(self):
        z = self._run(0.0)
        h = self._run(0.5)
        self.assertEqual(z["trace"][28]["rho_cr_vd"], 0.0)
        self.assertEqual(h["trace"][28]["rho_cr_vd"], 0.5)
        self.assertIsNot(z["trace"][28], h["trace"][28])
        # Different correlation -> different stream -> different rejections.
        # The generated correlation itself is checked in TestCorrelationPropagation.
        self.assertNotEqual(z["trace"][28]["k"], h["trace"][28]["k"])

    def test_published_fb_minima_are_two_independent_searches(self):
        # Regression on the recorded run: the two correlations must carry their
        # own parameter record and their own trace, and odd sizes must exist.
        path = os.path.join(os.path.dirname(__file__), "..", "results", "omega2_results.json")
        with open(path, encoding="utf-8") as fh:
            fb = json.load(fh)["fb_minn"]
        self.assertEqual(fb["rho0.0"]["params"]["rho_cr_vd"], 0.0)
        self.assertEqual(fb["rho0.5"]["params"]["rho_cr_vd"], 0.5)
        self.assertNotEqual(fb["rho0.0"]["trace"], fb["rho0.5"]["trace"])
        for key in ("rho0.0", "rho0.5"):
            self.assertEqual(fb[key]["step"], 1)
            self.assertIn("35", fb[key]["trace"])
            self.assertIn(str(fb[key]["point"]), fb[key]["trace"])
            self.assertIn(str(fb[key]["wilson_lower"]), fb[key]["trace"])

    def test_point_estimate_and_wilson_bound_are_kept_apart(self):
        m = self._run(0.0, n_hi=40, reps=4000)
        self.assertLessEqual(m["point"], m["wilson_lower"])
        self.assertGreaterEqual(m["trace"][m["point"]]["p"], 0.80)


class TestRatioModelMoments(unittest.TestCase):
    """E[CR] does not exist under ratio_of_normals, and the reason is analytic.

    The engine reports the density of S(0) at zero and the limit of
    t*P(|CR|>t); it does not "test" non-convergence of a sample mean.
    """

    def test_the_density_at_zero_is_positive(self):
        d = o.ratio_moments_diagnostic(40.0, 12.0, 18.0, 12.0)
        self.assertAlmostEqual(d["phi_s0_at_0"], 1.2852e-4, delta=1e-7)
        self.assertGreater(d["phi_s0_at_0"], 0.0)
        self.assertGreater(d["tail_constant_2_phi0_e_abs_ds"], 0.0)
        self.assertIn("undefined", d["e_cr"])
        self.assertAlmostEqual(d["p_s0_nonpositive_analytic"], 4.2906e-4, delta=1e-7)

    def test_the_ratio_cell_labels_sample_statistics_as_such(self):
        c = o.formulation_cell(0.45, 40.0, 12.0, 20.0, 41, 4000,
                               model="ratio_of_normals", mu_ds=18.0, rho_ds_vd=0.5, tag=104)
        self.assertIn("does not exist", c["moments"])
        self.assertIn("sample_mean_cr", c)
        self.assertNotIn("mean_cr", c)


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
