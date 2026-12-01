"""Tests of the shard merge: metadata first, coverage second.

A merge that only counts sizes can accept shards computed with different seeds or
replicate counts, because such shards still tile the range.  These tests build
minimal traces and check that every metadata mismatch and every structural defect
is refused, not averaged away.
"""

from __future__ import annotations

import copy
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import engine_min as emin  # noqa: E402


def shard(index: int, count: int, seed: int = 7, base_reps: int = 100,
          n_lo: int = 30, n_hi: int = 33, step: int = 1,
          sizes=None) -> dict:
    """A minimal trace shard with one search and the sizes it owns."""
    if sizes is None:
        sizes = [n for n in range(n_lo, n_hi + 1, step) if (n - n_lo) % count == index]
    return {
        "schema": "nemesis.statistical-audit.engine-min-trace/1",
        "route": "test route",
        "seed": seed,
        "base_reps": base_reps,
        "max_reps": 200,
        "target": 0.8,
        "comparison_rule": "declared rule",
        "shard": {"index": index, "count": count},
        "searches": {
            "minn/F_B_rel_vd": {
                "search": {"id": "minn/F_B_rel_vd", "formulation": "F_B_rel_vd",
                           "rho": 0.5, "n_lo": n_lo, "n_hi": n_hi, "step": step,
                           "target": 0.8, "point": 32, "wilson_lower": 32},
                "sizes": {str(n): {"n": n, "k": 80, "reps": 100, "power": 0.8,
                                   "se": 0.04, "ci": [0.72, 0.87],
                                   "base": {"k": 80, "reps": 100, "power": 0.8,
                                            "se": 0.04, "ci": [0.72, 0.87]},
                                   "relation": "above"}
                          for n in sizes},
            }
        },
    }


class MergeValidation(unittest.TestCase):
    def test_a_complete_well_formed_set_merges(self):
        merged = emin.merge([shard(0, 2), shard(1, 2)], expected_shards=2)
        self.assertEqual(sorted(merged["searches"]["minn/F_B_rel_vd"]["sizes"]),
                         ["30", "31", "32", "33"])
        self.assertEqual(len(merged["shards"]), 2)
        self.assertNotIn("shard", merged)

    def test_a_duplicated_index_is_refused(self):
        with self.assertRaises(ValueError):
            emin.merge([shard(0, 2), shard(0, 2)])

    def test_a_missing_shard_is_refused(self):
        with self.assertRaises(ValueError):
            emin.merge([shard(0, 2)])

    def test_a_different_seed_is_refused(self):
        with self.assertRaises(ValueError) as ctx:
            emin.merge([shard(0, 2, seed=7), shard(1, 2, seed=8)])
        self.assertIn("seed", str(ctx.exception))

    def test_a_different_replicate_count_is_refused(self):
        with self.assertRaises(ValueError) as ctx:
            emin.merge([shard(0, 2, base_reps=100), shard(1, 2, base_reps=200)])
        self.assertIn("base_reps", str(ctx.exception))

    def test_a_different_interval_is_refused(self):
        with self.assertRaises(ValueError):
            emin.merge([shard(0, 2, n_hi=33), shard(1, 2, n_hi=34)])

    def test_a_different_step_is_refused(self):
        with self.assertRaises(ValueError):
            emin.merge([shard(0, 2, step=1), shard(1, 2, step=2)])

    def test_a_size_in_two_shards_is_refused(self):
        with self.assertRaises(ValueError):
            emin.merge([shard(0, 2), shard(1, 2, sizes=[32])])

    def test_a_missing_size_after_the_merge_is_refused(self):
        with self.assertRaises(ValueError):
            emin.merge([shard(0, 2, sizes=[30]), shard(1, 2, sizes=[32])])

    def test_the_expected_shard_count_is_enforced(self):
        with self.assertRaises(ValueError):
            emin.merge([shard(0, 2), shard(1, 2)], expected_shards=8)

    def test_the_shard_count_must_agree_between_shards(self):
        second = shard(1, 4)
        with self.assertRaises(ValueError):
            emin.merge([shard(0, 2), second])

    def test_merging_does_not_mutate_the_inputs(self):
        parts = [shard(0, 2), shard(1, 2)]
        before = copy.deepcopy(parts)
        emin.merge(parts)
        self.assertEqual(parts, before)


class MinimaSemantics(unittest.TestCase):
    def entry(self, powers, reps=10000):
        sizes = {}
        for n, p in powers.items():
            k = int(round(p * reps))
            lo, hi = emin.wilson(k, reps)
            sizes[str(n)] = {"n": n, "k": k, "reps": reps, "power": p,
                             "se": (p * (1 - p) / reps) ** 0.5, "ci": [lo, hi],
                             "base": {"k": k, "reps": reps, "power": p,
                                      "se": 0.0, "ci": [lo, hi]},
                             "relation": "above" if lo > 0.8 else
                                         "below" if hi < 0.8 else "unresolved"}
        return {"search": {"id": "x", "target": 0.8, "rho": 0.0}, "sizes": sizes}

    def test_the_three_minima_are_reported_separately(self):
        entry = self.entry({30: 0.75, 31: 0.79, 32: 0.82, 33: 0.86})
        result = emin.minima(entry)
        self.assertEqual(result["point"], 32)
        self.assertIn("wilson", result)
        self.assertIn("simultaneous", result)
        self.assertEqual(result["simultaneous_detail"]["sizes"], 4)

    def test_the_simultaneous_minimum_is_never_below_the_individual_one(self):
        entry = self.entry({30: 0.78, 31: 0.81, 32: 0.84, 33: 0.87})
        result = emin.minima(entry)
        self.assertGreaterEqual(result["simultaneous"], result["wilson_base"])

    def test_a_flat_curve_has_no_simultaneous_minimum(self):
        entry = self.entry({30: 0.79, 31: 0.80, 32: 0.80, 33: 0.80}, reps=400)
        result = emin.minima(entry)
        self.assertIsNone(result["simultaneous"])

    def test_a_regression_above_the_minimum_is_reported(self):
        entry = self.entry({30: 0.82, 31: 0.86, 32: 0.78})
        result = emin.minima(entry)
        self.assertEqual(result["point"], 30)
        self.assertEqual(result["inversions"], [32])

    def test_a_monotone_curve_has_no_inversions(self):
        entry = self.entry({30: 0.78, 31: 0.81, 32: 0.84})
        self.assertEqual(emin.minima(entry)["inversions"], [])


if __name__ == "__main__":
    unittest.main()
