"""Tests of the independent H2 and H1-procedure reconstructions.

They are deliberately cheap: the full comparisons live in the CLIs
(`h1_procedures.py selftest`, `h2_rule.py audit`), and these tests check the
properties that must hold on every run, with a modest replicate count and a
declared Monte Carlo tolerance.
"""

from __future__ import annotations

import math
import os
import random
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import h1_procedures as h1  # noqa: E402
import h2_rule as h2  # noqa: E402
import reference_math as rm  # noqa: E402


class AlternativeB(unittest.TestCase):
    def test_lower_limit_of_the_two_sided_interval_equals_the_0_025_test(self):
        """B is not a different claim: it is the same test at alpha = 0.025."""
        rng = random.Random(11)
        for _ in range(40):
            values = [0.30 + 0.30 * z for z in h1.standard_normals(rng, 41)]
            p = h1.one_sided_p(values, 0.30)
            lower = h1.lower_limit_two_sided(values, 0.95)
            self.assertEqual(lower > 0.30, p <= 0.025,
                             f"p={p:.5f} lower={lower:.5f}")

    def test_a_is_more_powerful_than_b_at_the_planning_values(self):
        a = h1.power(41, 0.0, "A", 300, 21)
        b = h1.power(41, 0.0, "B", 300, 21)
        self.assertGreater(a["power"], b["power"])

    def test_each_procedure_controls_its_level_at_the_margin(self):
        for procedure, alpha in (("A", 0.05), ("B", 0.025)):
            null = dict(h1.MODEL, mu_cr=0.30, mu_vd=10.0)
            got = h1.type_one(41, 0.5, procedure, 600, 31, null)
            # The conjunction of two tests at the margin rejects with probability
            # far below alpha (the product of the two tails), never above it.
            self.assertLessEqual(got["power"], alpha + 3 * got["se"] + 1e-12,
                                 f"{procedure}: {got['power']:.4f}")

    def test_the_direction_matters(self):
        """A campaign that is worse than both margins must never reject."""
        got = h1.power(41, 0.5, "A", 200, 41,
                       model=dict(h1.MODEL, mu_cr=0.20, mu_vd=5.0))
        self.assertLess(got["power"], 0.02)

    def test_recorded_power_is_reproduced_within_four_combined_standard_errors(self):
        problems, rows = h1.compare_power(400)
        self.assertEqual(problems, [], "; ".join(problems))
        self.assertEqual(len(rows), 9)

    def test_minima_are_reported_as_a_range_when_the_crossing_is_flat(self):
        problems, rows = h1.compare_minima(300)
        self.assertEqual(problems, [])
        for row in rows:
            self.assertIn("resolved", row)
            if not row["resolved"]:
                self.assertEqual(row["defensible_range"],
                                 [row["published_minimum"] - 1, row["published_minimum"]])


class H2Rule(unittest.TestCase):
    @staticmethod
    def series(mean, spread=0.4, n=41):
        """A series with the given mean and a small, fixed spread (not zero)."""
        offsets = [((i % 7) - 3) / 3.0 for i in range(n)]
        return [mean + spread * o for o in offsets]

    def arm(self, **overrides):
        s = self.series
        base = {
            "capacity_c": s(112.0, 1.0), "capacity_b": s(100.0, 1.0),
            "cpu_c": s(100.0, 2.0), "cpu_b": s(100.0, 2.0),
            "p95_c": s(100.0, 4.0), "p95_b": s(95.0, 4.0),
            "p99_c": s(200.0, 8.0),
            "rss_c": s(600.0, 10.0), "rss_b": s(600.0, 10.0),
        }
        base.update(overrides)
        return base

    def test_the_documented_rule_is_G1_and_G2_and_S1_or_S2(self):
        self.assertTrue(h2.decide(self.arm())["reject"])  # S1: +12 and equal CPU

    def test_a_failed_gate_blocks_the_decision_even_with_both_routes(self):
        arm = self.arm(p95_c=self.series(130.0, 4.0))
        result = h2.decide(arm)
        self.assertFalse(all(result["gates"].values()))
        self.assertFalse(result["reject"])

    def test_s2_route_passes_with_a_large_cpu_saving(self):
        arm = self.arm(capacity_c=self.series(98.0, 1.0),
                       cpu_c=self.series(70.0, 2.0))
        result = h2.decide(arm)
        self.assertFalse(result["routes"]["s1"])
        self.assertTrue(result["routes"]["s2"])
        self.assertTrue(result["reject"])

    def test_without_cpu_or_capacity_change_neither_route_passes(self):
        arm = self.arm(capacity_c=self.series(104.0, 1.0))
        result = h2.decide(arm)
        self.assertFalse(result["routes"]["s1"] or result["routes"]["s2"])
        self.assertFalse(result["reject"])

    def test_the_union_bound_is_arithmetic_and_not_a_simulation_finding(self):
        """2 * alpha_route = alpha is Bonferroni, and is labelled as arithmetic."""
        self.assertAlmostEqual(2.0 * h2.ALPHA_ROUTE, h2.ALPHA, places=12)
        illustration = h2.route_union_type_one(0.05, 4000, 3, independent=True)
        self.assertAlmostEqual(illustration["analytic"], 0.0975, places=6)
        self.assertIn("not a property of the H2 tests", illustration["note"])
        self.assertGreater(illustration["analytic"], h2.ALPHA)
        split = h2.route_union_type_one(h2.ALPHA_ROUTE, 4000, 3, independent=True)
        self.assertLessEqual(split["analytic"], h2.ALPHA)

    def test_the_boundary_monte_carlo_keeps_the_level(self):
        """Both routes on their margin, real one-sided t-tests, not Bernoulli coins."""
        got = h2.union_at_margin(41, 1200, 17)
        for route in ("s1", "s2"):
            detail = got["per_route"][route]
            self.assertLessEqual(detail["rate"], h2.ALPHA_ROUTE + 3 * detail["se"])
            self.assertGreater(detail["k"], 0,
                               "a zero count would make the level check vacuous")
            self.assertLessEqual(got["either"][route]["rate"],
                                 h2.ALPHA + 3 * got["either"][route]["se"])
        self.assertAlmostEqual(got["bonferroni_bound"], h2.ALPHA, places=12)
        self.assertIn("real one-sided t-tests", got["method"])
        self.assertIn("real one-sided t-tests", got["at_boundary"]["s1"]["method"])

    def test_both_routes_share_one_campaign_per_replicate(self):
        """The defect: S1 and S2 used to be drawn from two different samples.

        Counting the calls to `simulate_arm` is the structural witness: the rule
        evaluates both routes on one campaign, so a replicate must draw once.
        """
        calls = []
        real = h2.simulate_arm

        def counting(n, rng, scenario, effect):
            arm = real(n, rng, scenario, effect)
            calls.append(arm)
            return arm

        h2.simulate_arm = counting
        try:
            got = h2.boundary_campaign(41, 40, 3, "s1")
        finally:
            h2.simulate_arm = real
        self.assertEqual(len(calls), 40, "two campaigns per replicate is the defect")
        self.assertEqual(got["arms_per_replicate"], 1)
        self.assertTrue(got["arms_shared_by_routes"])
        # `both` cannot exist in a union of two independent draws: it is only
        # possible because the same campaign feeds both routes.
        self.assertIn("both", got["routes"])
        for key in ("s1", "s2", "either", "both"):
            self.assertEqual(got["routes"][key]["reps"], 40)
        self.assertEqual(len(got["routes"]["s1"]["wilson_95"]), 2)

    def test_the_bound_is_declared_a_theorem_and_the_simulation_local(self):
        got = h2.union_at_margin(41, 400, 5)
        self.assertTrue(got["bound_is_a_theorem"])
        self.assertTrue(got["independent_union_is_not_a_bound"])
        self.assertIn("dependence", got["dependence_between_routes"])
        self.assertIn("supremum", got["not_measured"])
        self.assertEqual(len(got["measured_at"]), 3)
        # The three points are distinct mean configurations; the record must not
        # claim a single joint boundary.
        s1 = h2.ROUTE_BOUNDARY["s1"]
        s2 = h2.ROUTE_BOUNDARY["s2"]
        self.assertNotEqual(s1, s2)
        self.assertGreater(s1["capacity_gain"], s2["capacity_gain"])
        self.assertNotIn(h2.CROSS_BOUNDARY, (s1, s2))
        self.assertTrue(got["bound_is_conditional_on_marginal_validity"])
        self.assertTrue(got["t_test_assumptions"])
        self.assertIn("nominal level wrong", got["t_test_is_not_a_universal_guarantee"])
        self.assertIn("central-limit", got["t_test_is_not_a_universal_guarantee"])
        self.assertIn("REF-H2-POWER", got["t_test_is_not_a_universal_guarantee"])

    def test_the_crossed_point_sits_in_the_null_of_both_routes(self):
        """+10 is S1's capacity margin and -25 % is S2's CPU margin at once.

        At that single mean configuration each route is null through a different
        component, which is why the two single-route boundaries cannot show how
        close the union gets to the Bonferroni bound.
        """
        cross = h2.CROSS_BOUNDARY
        self.assertEqual(cross["capacity_gain"], h2.ROUTE["s1_capacity"])
        self.assertEqual(cross["cpu_relative"], h2.ROUTE["s2_cpu_relative"])
        # Capacity +10 lies inside S2's capacity null {<= -5}?  No: it is far in its
        # *alternative*, which is the asymmetry the point exploits.
        self.assertGreater(cross["capacity_gain"], -h2.ROUTE["s2_capacity_loss"])
        self.assertLessEqual(cross["cpu_relative"], h2.ROUTE["s1_cpu_relative"])
        self.assertEqual(h2.BOUNDARIES["cross"], cross)
        # The global null is a union, and the crossed point belongs to both route
        # nulls; the record must say so instead of listing only two points.
        self.assertEqual(h2.NULL_STRUCTURE["crossed_point"], cross)
        self.assertEqual(len(h2.NULL_STRUCTURE["frontier_components"]), 4)
        self.assertIn("crossed null", " ".join(h2.union_at_margin(41, 40, 1)["measured_at"]))

    def test_the_crossed_point_shares_one_campaign_per_replicate(self):
        """The structural witness applies to the crossed point too."""
        calls = []
        real = h2.simulate_arm

        def counting(n, rng, scenario, effect):
            arm = real(n, rng, scenario, effect)
            calls.append(arm)
            return arm

        h2.simulate_arm = counting
        try:
            got = h2.boundary_campaign(41, 25, 3, "cross")
        finally:
            h2.simulate_arm = real
        self.assertEqual(len(calls), 25, "one campaign per replicate, both routes on it")
        self.assertEqual(got["arms_per_replicate"], 1)
        self.assertEqual(got["boundary_effect"], h2.CROSS_BOUNDARY)
        self.assertIn("both routes", got["boundary_description"])
        self.assertIn("both", got["routes"])

    def test_the_crossed_point_is_where_the_union_approaches_the_bound(self):
        """Reporting only the single-route boundaries understated the observed level.

        There, the other route is null far from its margins and its rejection
        probability is near zero; here each route sits on one margin and can reach
        its own `alpha_route`, so the union approaches `2 * alpha_route`.
        """
        got = h2.union_at_margin(41, 800, 23)
        cross = got["either"]["cross"]
        at_s1 = got["either"]["s1"]
        for route in ("s1", "s2"):
            detail = got["per_route"]["cross"][route]
            self.assertLessEqual(detail["rate"], h2.ALPHA_ROUTE + 3 * detail["se"])
            self.assertGreater(detail["k"], 0)
        self.assertLessEqual(cross["rate"], h2.ALPHA + 3 * cross["se"])
        self.assertGreater(cross["k"], at_s1["k"] + 10,
                           "the crossed point must show the union the single "
                           "boundaries cannot")
        self.assertGreater(cross["rate"], h2.ALPHA_ROUTE)
        self.assertEqual(got["worst_observed_point"]["boundary"], "cross")
        # The point is designed to sit close to the bound; a sample estimate may land
        # just above alpha without contradicting the theorem, so the check is on the
        # interval, not on the raw comparison.
        self.assertGreater(cross["rate"], h2.ALPHA - 4 * cross["se"])
        self.assertIsNotNone(got["crossed_point"]["distance_to_bound_in_se"])
        self.assertNotIn("exceeds_alpha", got["crossed_point"])

    def test_an_unknown_boundary_is_refused(self):
        with self.assertRaises(h2.InputError) as ctx:
            h2.boundary_campaign(41, 10, 1, "s3")
        self.assertIn("boundary must be", str(ctx.exception))

    def test_under_a_null_of_no_difference_no_route_can_pass(self):
        """A vacuous null, kept as a test: it is *why* the margin probe exists."""
        got = h2.type_one(41, 200, 9)
        self.assertEqual(got["k"], 0)

    def test_power_is_reported_as_a_scenario_with_its_spread(self):
        rows = h2.capacity_sensitivity(150)
        self.assertEqual(len(rows), 12)
        powers = {(r["sd_capacity_diff"], r["capacity_gain"]): r["power"] for r in rows}
        # More spread must not increase power, and a larger gain must not reduce it.
        for gain in (12.0, 15.0, 20.0):
            self.assertGreaterEqual(powers[(4.0, gain)], powers[(20.0, gain)])
        for sd in (4.0, 8.0, 12.0, 20.0):
            self.assertGreaterEqual(powers[(sd, 20.0)], powers[(sd, 12.0)])

    def test_the_h1_sequence_is_not_completed_without_evidence(self):
        got = h2.h1_sequence(0.876)
        self.assertIsNone(got["overall"])
        self.assertIsNone(got["p_h2_given_h1_pass"])
        with_guess = h2.h1_sequence(0.876, 0.8)
        self.assertAlmostEqual(with_guess["overall"], 0.876 * 0.8)

    def test_one_sided_directions_are_not_interchangeable(self):
        rng = random.Random(2)
        noisy = [1.0 + 0.2 * z for z in h1.standard_normals(rng, 5)]
        self.assertTrue(h2.at_least(noisy, 0.5, 0.05))
        self.assertFalse(h2.at_most(noisy, 0.5, 0.05))
        self.assertTrue(h2.at_most(noisy, 2.0, 0.05))
        self.assertFalse(h2.at_least(noisy, 2.0, 0.05))
        # `at_most` with a high margin and `at_least` with the same margin cannot
        # both reject on the same data at a small alpha.
        self.assertFalse(h2.at_most(noisy, 5.0, 0.05) and h2.at_least(noisy, 5.0, 0.05))


class TailImplementation(unittest.TestCase):
    def test_the_t_tail_matches_a_known_value(self):
        # t = 2.0 with 10 df: one-sided p = 0.03669 (Fisher & Yates table).
        self.assertAlmostEqual(rm.t_sf_by_quadrature(2.0, 10), 0.036694, places=5)

    def test_the_critical_value_has_the_expected_size(self):
        crit = h1.critical_value(40, 0.05)
        self.assertAlmostEqual(crit, 1.6839, places=3)
        crit_b = h1.critical_value(40, 0.025)
        self.assertAlmostEqual(crit_b, 2.0211, places=3)


class H2InputValidation(unittest.TestCase):
    """A campaign record that cannot be contrasted is refused, never zipped short."""

    @staticmethod
    def arm(n=6, **overrides):
        base = {
            "capacity_c": [110.0 + i for i in range(n)],
            "capacity_b": [100.0] * n,
            "cpu_c": [100.0] * n,
            "cpu_b": [100.0] * n,
            "p95_c": [100.0] * n,
            "p95_b": [95.0] * n,
            "p99_c": [200.0] * n,
            "rss_c": [600.0] * n,
            "rss_b": [600.0] * n,
        }
        base.update(overrides)
        return base

    def test_a_valid_arm_is_accepted(self):
        h2.validate_arm(self.arm())
        self.assertIn("reject", h2.decide(self.arm()))

    def test_series_of_different_lengths_are_refused(self):
        arm = self.arm()
        arm["cpu_b"] = arm["cpu_b"][:-1]
        with self.assertRaises(h2.InputError) as ctx:
            h2.gates_pass(arm)
        self.assertIn("paired", str(ctx.exception))

    def test_a_missing_series_is_named(self):
        arm = self.arm()
        del arm["rss_b"]
        with self.assertRaises(h2.InputError) as ctx:
            h2.routes(arm)
        self.assertIn("rss_b", str(ctx.exception))

    def test_a_single_observation_cannot_be_contrasted(self):
        with self.assertRaises(h2.InputError) as ctx:
            h2.validate_arm(self.arm(n=1))
        self.assertIn("at least 2", str(ctx.exception))

    def test_nan_and_infinite_values_are_refused(self):
        for bad in (float("nan"), float("inf")):
            arm = self.arm()
            arm["p95_c"] = [bad] + arm["p95_c"][1:]
            with self.assertRaises(h2.InputError) as ctx:
                h2.gates_pass(arm)
            self.assertIn("finite", str(ctx.exception))

    def test_a_zero_denominator_is_refused_instead_of_dividing(self):
        arm = self.arm()
        arm["cpu_b"] = [0.0] + arm["cpu_b"][1:]
        with self.assertRaises(h2.InputError) as ctx:
            h2.routes(arm)
        self.assertIn("positive denominators", str(ctx.exception))

    def test_seeds_must_be_unique(self):
        arm = self.arm(n=3)
        arm.update({"seed_c": [1, 2, 2], "seed_b": [1, 2, 2]})
        with self.assertRaises(h2.InputError) as ctx:
            h2.validate_arm(arm)
        self.assertIn("duplicate seed", str(ctx.exception))

    def test_seeds_must_cover_both_arms(self):
        arm = self.arm(n=3)
        arm.update({"seed_c": [1, 2, 3], "seed_b": [1, 2]})
        with self.assertRaises(h2.InputError):
            h2.validate_arm(arm)

    def test_seeds_must_be_aligned_not_only_equal_as_sets(self):
        arm = self.arm(n=3)
        arm.update({"seed_c": [1, 2, 3], "seed_b": [2, 1, 3]})
        with self.assertRaises(h2.InputError) as ctx:
            h2.validate_arm(arm)
        self.assertIn("same seed order", str(ctx.exception))

    def test_a_seed_in_only_one_arm_is_refused(self):
        arm = self.arm(n=3)
        arm.update({"seed_c": [1, 2, 3], "seed_b": [1, 2, 4]})
        with self.assertRaises(h2.InputError) as ctx:
            h2.validate_arm(arm)
        self.assertIn("not aligned", str(ctx.exception))

    def test_the_rule_and_its_margins_are_not_changed_by_validation(self):
        self.assertEqual(h2.GATE["p95_ms"], 120.0)
        self.assertEqual(h2.ALPHA_ROUTE, h2.ALPHA / 2.0)

    # -- the validated representation is the one that is computed on ------
    def test_validation_returns_an_immutable_representation(self):
        normalised = h2.validate_arm(self.arm(n=3))
        self.assertIsInstance(normalised["series"]["p95_c"], tuple)
        self.assertTrue(all(isinstance(v, float) for v in normalised["series"]["p95_c"]))
        self.assertEqual(normalised["n"], 3)

    def test_an_input_that_converts_once_is_not_converted_again_later(self):
        """The defect: validation converted a copy, the contrast used the originals."""

        class ConvertOnce:
            def __init__(self, value):
                self.value = value
                self.used = False

            def __float__(self):
                if self.used:
                    raise TypeError("already consumed")
                self.used = True
                return float(self.value)

        arm = {key: [ConvertOnce(v) for v in values]
               for key, values in self.arm(n=4).items()}
        decided = h2.decide(arm)
        self.assertIn("reject", decided)
        self.assertEqual(decided["validation"]["n"], 4)

    def test_a_string_series_is_not_a_series(self):
        arm = self.arm()
        arm["p95_c"] = "100,101,102,103,104,105"
        with self.assertRaises(h2.InputError) as ctx:
            h2.validate_arm(arm)
        self.assertIn("expected a sequence", str(ctx.exception))

    def test_a_mapping_or_a_set_is_refused_as_a_series(self):
        for bad in ({0: 100.0, 1: 101.0}, {100.0, 101.0}):
            arm = self.arm()
            arm["cpu_c"] = bad
            with self.assertRaises(h2.InputError) as ctx:
                h2.gates_pass(arm)
            self.assertIn("expected a sequence", str(ctx.exception))

    def test_a_generator_is_refused_because_it_cannot_be_measured(self):
        arm = self.arm()
        arm["p99_c"] = (float(v) for v in range(6))
        with self.assertRaises(h2.InputError):
            h2.validate_arm(arm)

    def test_a_boolean_is_not_a_number(self):
        arm = self.arm()
        arm["p95_c"] = [True] + arm["p95_c"][1:]
        with self.assertRaises(h2.InputError) as ctx:
            h2.validate_arm(arm)
        self.assertIn("not a number", str(ctx.exception))

    def test_seeds_must_be_integers_or_strings(self):
        arm = self.arm(n=3)
        arm.update({"seed_c": [1.0, 2.0, 3.0], "seed_b": [1.0, 2.0, 3.0]})
        with self.assertRaises(h2.InputError) as ctx:
            h2.validate_arm(arm)
        self.assertIn("integer or string seed", str(ctx.exception))

    # -- provenance of the dataset -----------------------------------------
    def test_a_campaign_without_seeds_cannot_be_a_validated_campaign(self):
        arm = self.arm()
        arm["provenance"] = "campaign"
        with self.assertRaises(h2.InputError) as ctx:
            h2.validate_arm(arm)
        self.assertIn("requires seed_c and seed_b", str(ctx.exception))

    def test_a_paired_campaign_with_seeds_is_validated_as_one(self):
        arm = self.arm(n=6)
        arm.update({"provenance": "campaign", "seed_c": list(range(6)),
                    "seed_b": list(range(6))})
        decided = h2.decide(arm)
        self.assertTrue(decided["validation"]["campaign_validated"])
        self.assertEqual(decided["validation"]["seeds"], 6)

    def test_an_unlabelled_dataset_is_never_reported_as_a_campaign(self):
        decided = h2.decide(self.arm())
        self.assertIsNone(decided["validation"]["provenance"])
        self.assertFalse(decided["validation"]["campaign_validated"])
        self.assertIn("not a validated campaign", decided["validation"]["note"])

    def test_a_synthetic_arm_may_omit_the_seeds_but_is_not_a_campaign(self):
        arm = self.arm()
        arm["provenance"] = "synthetic"
        decided = h2.decide(arm)
        self.assertEqual(decided["validation"]["provenance"], "synthetic")
        self.assertFalse(decided["validation"]["campaign_validated"])

    def test_an_unknown_provenance_is_refused(self):
        arm = self.arm()
        arm["provenance"] = "measured-ish"
        with self.assertRaises(h2.InputError) as ctx:
            h2.validate_arm(arm)
        self.assertIn("provenance", str(ctx.exception))

    # -- significance levels ---------------------------------------------
    def test_a_significance_level_must_be_a_probability(self):
        for bad in (0, 1, -0.1, 1.5, "0.05", True, float("nan"), float("inf")):
            with self.subTest(alpha=bad):
                with self.assertRaises(h2.InputError) as ctx:
                    h2.decide(self.arm(), alpha_route=bad)
                self.assertIn("alpha_route must be", str(ctx.exception))

    def test_the_gate_level_is_validated_too(self):
        with self.assertRaises(h2.InputError):
            h2.gates_pass(self.arm(), alpha=None)


if __name__ == "__main__":
    unittest.main()
