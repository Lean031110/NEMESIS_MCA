#!/usr/bin/env python3
"""Dedicated tests for `compare_runs.py`.

These tests never run `omega_sim.py`: every case is a pair of small in-memory
documents, or a pair of small temporary files for the CLI.  They state the
property they check, so a failure says which structural rule broke.

Run from `tools/statistical-audit`:

    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import json
import math
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import compare_runs as c


def doc(**blocks):
    """A results-shaped document: `_meta` plus the given blocks."""
    base = {"_meta": {"script_sha256": "abc", "results_body_sha256": "def",
                      "platform": "Linux-test"}}
    base.update(blocks)
    return base


class TestIdentical(unittest.TestCase):
    def test_identical_documents_are_equivalent(self):
        a = doc(conj_A={"41": {"0.5": {"k": 7945, "n": 8000, "p": 0.993125,
                                       "wilson": [0.9914, 0.9946]}}})
        rep = c.compare_documents(a, json.loads(json.dumps(a)))
        self.assertEqual(rep.problems, [])
        self.assertGreater(rep.counts["int"], 0)
        self.assertGreater(rep.counts["float"], 0)

    def test_metadata_may_differ_between_runners(self):
        a = doc(b={"v": 1.5})
        b = doc(b={"v": 1.5})
        b["_meta"]["platform"] = "Windows-other-cpu"
        b["_meta"]["results_body_sha256"] = "xxxx"
        self.assertEqual(c.compare_documents(a, b).problems, [])


class TestCounts(unittest.TestCase):
    def test_different_integer_fails(self):
        rep = c.compare_documents(doc(b={"k": 10, "n": 20}),
                                  doc(b={"k": 11, "n": 20}))
        self.assertEqual(len(rep.problems), 1)
        self.assertIn("count differs at /b/k", rep.problems[0])

    def test_integer_never_passes_by_being_close(self):
        rep = c.compare_documents(doc(b={"n": 100}), doc(b={"n": 101}))
        self.assertTrue(rep.problems)

    def test_additional_numeric_field_fails(self):
        rep = c.compare_documents(doc(b={"k": 1}), doc(b={"k": 1, "z": 2}))
        self.assertEqual(rep.problems, ["additional field /b/z (int)"])

    def test_missing_numeric_field_fails(self):
        rep = c.compare_documents(doc(b={"k": 1, "n": 2}), doc(b={"k": 1}))
        self.assertEqual(rep.problems, ["missing field /b/n (int)"])

    def test_renamed_field_is_both_missing_and_additional(self):
        rep = c.compare_documents(doc(b={"wilson": [0.1, 0.2]}),
                                  doc(b={"wilson_ci": [0.1, 0.2]}))
        self.assertEqual(len(rep.problems), 2)
        self.assertTrue(any("missing field /b/wilson" in p for p in rep.problems))
        self.assertTrue(any("additional field /b/wilson_ci" in p for p in rep.problems))

    def test_missing_block_fails(self):
        rep = c.compare_documents(doc(a={"k": 1}, b={"k": 1}),
                                  doc(a={"k": 1}))
        self.assertEqual(rep.problems, ["missing field /b (dict)"])


class TestFloats(unittest.TestCase):
    def test_float_inside_tolerance_passes(self):
        ref, cand = 0.1234567891234, 0.1234567891234 + 1e-16
        self.assertEqual(c.compare_documents(doc(b={"v": ref}),
                                             doc(b={"v": cand})).problems, [])

    def test_float_outside_tolerance_fails(self):
        rep = c.compare_documents(doc(b={"v": 0.5}), doc(b={"v": 0.5000001}))
        self.assertEqual(len(rep.problems), 1)
        self.assertIn("float differs at /b/v", rep.problems[0])

    def test_small_values_use_an_absolute_floor(self):
        # |0.02 - 0.0200000005| = 5e-10: passes at 1e-9 because the denominator
        # is max(1, ...) = 1.  A purely relative rule would reject it.
        self.assertEqual(c.compare_documents(doc(b={"v": 0.02}),
                                             doc(b={"v": 0.02 + 5e-10})).problems, [])
        # 1e-8 away is outside the declared tolerance
        self.assertTrue(c.compare_documents(doc(b={"v": 0.02}),
                                            doc(b={"v": 0.02 + 1e-8})).problems)

    def test_tolerance_is_symmetric(self):
        rep = c.compare_documents(doc(b={"v": 1.0}), doc(b={"v": 1.0 + 1e-8}))
        self.assertTrue(rep.problems)
        rep = c.compare_documents(doc(b={"v": 1.0 + 1e-8}), doc(b={"v": 1.0}))
        self.assertTrue(rep.problems)

    def test_worst_difference_is_reported(self):
        rep = c.compare_documents(
            doc(b={"a": 1.0, "c": {"d": 2.0}}),
            doc(b={"a": 1.0 + 1e-12, "c": {"d": 2.0 + 1e-9}}))
        self.assertEqual(rep.worst_path, "/b/c/d")


class TestNonFinite(unittest.TestCase):
    def test_nan_in_candidate_fails(self):
        rep = c.compare_documents(doc(b={"v": 1.0}), doc(b={"v": float("nan")}))
        self.assertEqual(len(rep.problems), 1)
        self.assertIn("non-finite candidate value", rep.problems[0])

    def test_nan_in_reference_fails(self):
        rep = c.compare_documents(doc(b={"v": float("nan")}), doc(b={"v": 1.0}))
        self.assertEqual(len(rep.problems), 1)
        self.assertIn("non-finite reference value", rep.problems[0])

    def test_nan_against_nan_fails(self):
        # NaN never satisfies a tolerance condition, so equality of a NaN with
        # itself must not be reported as agreement.
        rep = c.compare_documents(doc(b={"v": float("nan")}),
                                  doc(b={"v": float("nan")}))
        self.assertTrue(rep.problems)

    def test_infinities_fail(self):
        for value in (float("inf"), float("-inf")):
            rep = c.compare_documents(doc(b={"v": value}), doc(b={"v": value}))
            self.assertTrue(rep.problems, value)

    def test_json_constant_rejected_on_load(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "nan.json")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write('{"_meta": {}, "b": {"v": NaN}}')
            obj, err = c.load(path)
            self.assertIsNone(obj)
            self.assertIn("NaN", err)


class TestTypes(unittest.TestCase):
    def test_integer_to_float_change_fails(self):
        rep = c.compare_documents(doc(b={"k": 5}), doc(b={"k": 5.0}))
        self.assertEqual(rep.problems, ["type changed at /b/k: int -> float"])

    def test_bool_to_integer_change_fails(self):
        rep = c.compare_documents(doc(b={"ok": True}), doc(b={"ok": 1}))
        self.assertEqual(rep.problems, ["type changed at /b/ok: bool -> int"])

    def test_null_to_value_change_fails(self):
        rep = c.compare_documents(doc(b={"v": None}), doc(b={"v": 0.0}))
        self.assertEqual(len(rep.problems), 1)
        self.assertIn("type changed at /b/v: null -> float", rep.problems[0])

    def test_string_change_fails(self):
        rep = c.compare_documents(doc(b={"status": "undefined"}),
                                  doc(b={"status": "measured"}))
        self.assertIn("str differs at /b/status", rep.problems[0])

    def test_string_that_looks_numeric_is_not_a_number(self):
        rep = c.compare_documents(doc(b={"v": "0.5"}), doc(b={"v": 0.5}))
        self.assertIn("type changed", rep.problems[0])


class TestStructure(unittest.TestCase):
    def test_nested_list_length_change_fails(self):
        rep = c.compare_documents(doc(b={"trace": [1, 2, 3]}),
                                  doc(b={"trace": [1, 2, 3, 4]}))
        self.assertIn("list length differs at /b/trace: 3 != 4", rep.problems)

    def test_nested_value_change_fails(self):
        rep = c.compare_documents(doc(b={"m": [[1.0, 0.5], [0.5, 1.0]]}),
                                  doc(b={"m": [[1.0, 0.5], [0.5, 0.9]]}))
        self.assertIn("float differs at /b/m/1/1", rep.problems[0])

    def test_nested_object_in_list_change_fails(self):
        rep = c.compare_documents(
            doc(b={"cells": [{"k": 1, "n": 2}, {"k": 3, "n": 4}]}),
            doc(b={"cells": [{"k": 1, "n": 2}, {"k": 3, "n": 5}]}))
        self.assertEqual(rep.problems, ["count differs at /b/cells/1/n: 4 != 5"])

    def test_empty_block_against_populated_block_fails(self):
        rep = c.compare_documents(doc(b={"x": 1}), doc(b={}))
        self.assertEqual(rep.problems, ["missing field /b/x (int)"])

    def test_list_against_object_fails(self):
        rep = c.compare_documents(doc(b={"x": [1]}), doc(b={"x": {"0": 1}}))
        self.assertIn("type changed at /b/x: list -> dict", rep.problems[0])


class TestIncomplete(unittest.TestCase):
    def test_document_without_meta_fails(self):
        rep = c.compare_documents({"b": {"v": 1.0}}, {"b": {"v": 1.0}})
        self.assertIn("reference: no `_meta` object", rep.problems[0])

    def test_empty_document_fails(self):
        rep = c.compare_documents({"_meta": {}}, {"_meta": {}})
        self.assertTrue(any("no result blocks" in p for p in rep.problems))

    def test_two_empty_documents_are_not_equivalent(self):
        rep = c.compare_documents({}, {})
        self.assertTrue(rep.problems)

    def test_document_that_is_not_an_object_fails(self):
        rep = c.compare_documents([1, 2], [1, 2])
        self.assertIn("top-level JSON is not an object", rep.problems[0])


class TestCommandLine(unittest.TestCase):
    def _run(self, ref, cand, *extra):
        with tempfile.TemporaryDirectory() as tmp:
            paths = []
            for name, obj in (("ref", ref), ("cand", cand)):
                path = os.path.join(tmp, name + ".json")
                with open(path, "w", encoding="utf-8") as fh:
                    json.dump(obj, fh)
                paths.append(path)
            return subprocess.run(
                [sys.executable, os.path.join(os.path.dirname(__file__), "..",
                                              "compare_runs.py"),
                 "--reference", paths[0], "--candidate", paths[1], *extra],
                capture_output=True, text=True, check=False)

    def test_equal_documents_exit_zero(self):
        a = doc(b={"k": 1, "v": 0.5})
        res = self._run(a, a)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("EQUIVALENT", res.stdout)

    def test_difference_exits_one(self):
        res = self._run(doc(b={"k": 1}), doc(b={"k": 2}))
        self.assertEqual(res.returncode, 1)
        self.assertIn("NOT equivalent", res.stdout)

    def test_malformed_json_exits_two(self):
        with tempfile.TemporaryDirectory() as tmp:
            good = os.path.join(tmp, "good.json")
            bad = os.path.join(tmp, "bad.json")
            with open(good, "w", encoding="utf-8") as fh:
                json.dump(doc(b={"k": 1}), fh)
            with open(bad, "w", encoding="utf-8") as fh:
                fh.write('{"_meta": {}, "b": {"k": 1')
            res = subprocess.run(
                [sys.executable, os.path.join(os.path.dirname(__file__), "..",
                                              "compare_runs.py"),
                 "--reference", good, "--candidate", bad],
                capture_output=True, text=True, check=False)
            self.assertEqual(res.returncode, 2)
            self.assertIn("NOT COMPARABLE", res.stdout)

    def test_missing_file_exits_two(self):
        with tempfile.TemporaryDirectory() as tmp:
            good = os.path.join(tmp, "good.json")
            with open(good, "w", encoding="utf-8") as fh:
                json.dump(doc(b={"k": 1}), fh)
            res = subprocess.run(
                [sys.executable, os.path.join(os.path.dirname(__file__), "..",
                                              "compare_runs.py"),
                 "--reference", good, "--candidate", os.path.join(tmp, "nope.json")],
                capture_output=True, text=True, check=False)
            self.assertEqual(res.returncode, 2)

    def test_non_finite_tolerance_is_refused(self):
        res = self._run(doc(b={"v": 1.0}), doc(b={"v": 1.0}), "--tol", "inf")
        self.assertEqual(res.returncode, 2)
        self.assertIn("finite non-negative", res.stdout)

    def test_worst_difference_reaches_stdout(self):
        res = self._run(doc(b={"v": 1.0}), doc(b={"v": 1.0 + 1e-12}))
        self.assertEqual(res.returncode, 0)
        self.assertIn("worst scaled difference", res.stdout)
        self.assertIn("/b/v", res.stdout)


if __name__ == "__main__":
    unittest.main()
