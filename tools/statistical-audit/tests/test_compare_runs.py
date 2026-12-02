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
import re
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import compare_runs as c


# A complete `_meta`, as `omega_sim.py` writes it: the provenance of a run is
# part of what is compared, so a helper without it would only test the body.
PINNED_META = {
    "script_sha256": "a" * 64,
    "master_seed": 20261128,
    "generator": "numpy.random.PCG64 via SeedSequence([MASTER_SEED, *cell])",
    "streams": {"base": "rng(4, tag, model, n, rho, mu_cr, mu0, mu_vd, sd_cr)",
                "measurement_error": "rng(4, 'meas', tag, n, mu0)"},
    "reps": 20000,
    "reps_sweep": 8000,
    "reps_min": 20000,
    "alpha": 0.05,
    "wilson_z": 1.959963984540054,
    "zero_variance_convention": "one-sided: mean>margin -> p=0, mean<=margin -> p=1",
    "moment_conventions": {"normal_ratio": "population moments exist (normal CR)"},
    "sections": ["adaptive", "conj", "holm", "omega2"],
    "cell_schema_version": 2,
    "cell_fields": ["k", "n", "p", "status", "wilson", "wilson_informative"],
    "zero_denominator_convention": "n = 0 -> p = null, status undefined_no_observations",
    "python": "3.12.3",
    "numpy": "2.5.5",
    "scipy": "1.18.1",
    "platform": "Linux-test",
    "results_body_sha256": "def",
}


def doc(**blocks):
    """A results-shaped document: a complete `_meta` plus the given blocks."""
    base = {"_meta": json.loads(json.dumps(PINNED_META))}
    base.update(blocks)
    return base


def doc_with(meta_changes=None, **blocks):
    """A document whose `_meta` has been changed in exactly the given keys.

    It always carries one body block, so a case that changes only metadata is
    still a comparison of two non-empty documents.
    """
    body = {"probe": {"k": 1, "n": 4, "p": 0.25}}
    body.update(blocks)
    d = doc(**body)
    d["_meta"].update(meta_changes or {})
    return d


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
        rep = c.compare_documents(a, b)
        self.assertEqual(rep.problems, [])
        # the allowed difference is reported, not hidden
        self.assertEqual(len(rep.whitelisted), 2)
        self.assertTrue(any("Windows-other-cpu" in note for note in rep.whitelisted))


class TestProvenance(unittest.TestCase):
    """`_meta` is compared: two runs with different provenance are not equivalent."""

    def test_only_the_seed_changes(self):
        rep = c.compare_documents(doc_with({"master_seed": 20261128}),
                                  doc_with({"master_seed": 20261129}))
        self.assertEqual(len(rep.problems), 1, rep.problems)
        self.assertIn("count differs at /_meta/master_seed", rep.problems[0])

    def test_only_the_replicate_count_changes(self):
        rep = c.compare_documents(doc_with({"reps": 20000}),
                                  doc_with({"reps": 40000}))
        self.assertEqual(len(rep.problems), 1, rep.problems)
        self.assertIn("/_meta/reps", rep.problems[0])

    def test_a_sweep_replicate_count_also_matters(self):
        rep = c.compare_documents(doc_with(), doc_with({"reps_sweep": 4000}))
        self.assertTrue(any("/_meta/reps_sweep" in p for p in rep.problems))

    def test_only_the_generator_changes(self):
        rep = c.compare_documents(doc_with(), doc_with({"generator": "numpy.random.MT19937"}))
        self.assertTrue(any("/_meta/generator" in p for p in rep.problems))

    def test_only_the_streams_change(self):
        changed = dict(PINNED_META["streams"], base="rng(4, tag, n)")
        rep = c.compare_documents(doc_with(), doc_with({"streams": changed}))
        self.assertTrue(any("/_meta/streams/base" in p for p in rep.problems))

    def test_only_the_engine_hash_changes(self):
        rep = c.compare_documents(doc_with(), doc_with({"script_sha256": "b" * 64}))
        self.assertEqual(len(rep.problems), 1, rep.problems)
        self.assertIn("str differs at /_meta/script_sha256", rep.problems[0])

    def test_only_the_level_changes(self):
        rep = c.compare_documents(doc_with(), doc_with({"alpha": 0.01}))
        self.assertTrue(any("/_meta/alpha" in p for p in rep.problems))

    def test_only_the_conventions_change(self):
        rep = c.compare_documents(doc_with(), doc_with({"zero_variance_convention": "p = 1 always"}))
        self.assertTrue(any("/_meta/zero_variance_convention" in p for p in rep.problems))

    def test_only_the_sections_change(self):
        rep = c.compare_documents(doc_with(), doc_with({"sections": ["holm"]}))
        self.assertTrue(any("/_meta/sections" in p for p in rep.problems))

    def test_a_missing_experiment_field_is_refused(self):
        b = doc_with()
        del b["_meta"]["master_seed"]
        rep = c.compare_documents(doc_with(), b)
        self.assertTrue(any("missing experiment metadata /_meta/master_seed" in p
                            for p in rep.problems))

    def test_an_unclassified_metadata_field_is_refused(self):
        rep = c.compare_documents(doc_with(), doc_with({"hostname": "runner-7"}))
        self.assertTrue(any("unclassified metadata field" in p for p in rep.problems))


class TestEnvironment(unittest.TestCase):
    """The numerical stack is pinned exactly; any other version is an environment change."""

    def test_a_different_numpy_line_is_classified_as_an_environment_change(self):
        rep = c.compare_documents(doc_with(), doc_with({"numpy": "2.4.1"}))
        self.assertEqual(rep.environment, ["candidate numpy=2.4.1 (pinned 2.5.5)"])
        self.assertTrue(any(c.ENVIRONMENT_CHANGED in p for p in rep.problems))

    def test_a_different_scipy_line_is_refused(self):
        rep = c.compare_documents(doc_with(), doc_with({"scipy": "1.17.0"}))
        self.assertTrue(any("scipy" in p and c.ENVIRONMENT_CHANGED in p
                            for p in rep.problems))

    def test_a_different_python_line_is_refused(self):
        rep = c.compare_documents(doc_with(), doc_with({"python": "3.11.9"}))
        self.assertTrue(any("python" in p and c.ENVIRONMENT_CHANGED in p
                            for p in rep.problems))

    def test_a_patch_level_difference_is_an_environment_change(self):
        # The laboratory pins 2.5.5, not the 2.5 line: 2.5.6 is a stack the
        # laboratory never declared and never ran.
        rep = c.compare_documents(doc_with(), doc_with({"numpy": "2.5.6"}))
        self.assertEqual(rep.environment, ["candidate numpy=2.5.6 (pinned 2.5.5)"])
        self.assertTrue(any("not the pinned 2.5.5" in p for p in rep.problems))

    def test_a_patch_level_difference_in_python_is_an_environment_change(self):
        rep = c.compare_documents(doc_with(), doc_with({"python": "3.12.4"}))
        self.assertTrue(any("python" in p and c.ENVIRONMENT_CHANGED in p
                            for p in rep.problems))

    def test_an_older_document_without_the_pins_is_refused(self):
        b = doc_with()
        del b["_meta"]["numpy"]
        rep = c.compare_documents(doc_with(), b)
        self.assertTrue(any("missing environment metadata /_meta/numpy" in p
                            for p in rep.problems))


class TestPinnedStack(unittest.TestCase):
    """The comparator's pins are the versions the laboratory actually installs.

    Otherwise the comparison would enforce a policy the workflows contradict:
    it would accept a stack that is never installed, or refuse the one that is.
    """

    def setUp(self):
        self.tool = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
        self.repo = os.path.abspath(os.path.join(self.tool, "..", ".."))

    def requirements(self):
        pins = {}
        with open(os.path.join(self.tool, "requirements.txt"), encoding="utf-8") as fh:
            for line in fh:
                line = line.split("#", 1)[0].strip()
                if "==" in line:
                    name, version = line.split("==", 1)
                    pins[name.strip()] = version.strip()
        return pins

    def test_the_pins_are_exact_versions_not_release_lines(self):
        for key, pin in c.PINNED_ENVIRONMENT.items():
            self.assertRegex(pin, r"^\d+\.\d+\.\d+$", key)

    def test_requirements_pins_agree_with_the_comparator(self):
        req = self.requirements()
        for key in ("numpy", "scipy"):
            self.assertEqual(req.get(key), c.PINNED_ENVIRONMENT[key], key)

    def test_every_workflow_requests_the_pinned_python(self):
        wf_dir = os.path.join(self.repo, ".github", "workflows")
        found = 0
        for name in sorted(os.listdir(wf_dir)):
            if not name.endswith((".yml", ".yaml")):
                continue
            with open(os.path.join(wf_dir, name), encoding="utf-8") as fh:
                text = fh.read()
            if "setup-python" not in text:
                continue
            found += 1
            versions = set(re.findall(r'python-version:\s*"([^"]+)"', text))
            self.assertEqual(versions, {c.PINNED_ENVIRONMENT["python"]},
                             f"{name} requests {versions}")
        self.assertGreaterEqual(found, 2, "no workflow pins a Python version")


class TestProvenanceAndBodyTogether(unittest.TestCase):
    def test_body_and_provenance_changes_are_both_reported(self):
        a = doc(conj_A={"41": {"0.5": {"k": 7945, "n": 8000, "p": 0.993125}}})
        b = doc(conj_A={"41": {"0.5": {"k": 7000, "n": 8000, "p": 0.875}}})
        b["_meta"]["master_seed"] = 7
        b["_meta"]["numpy"] = "2.3.0"
        rep = c.compare_documents(a, b)
        self.assertEqual(len(rep.environment), 1)
        self.assertTrue(any("/conj_A/41/0.5/k" in p for p in rep.problems))
        self.assertTrue(any("/_meta/master_seed" in p for p in rep.problems))
        self.assertTrue(any(c.ENVIRONMENT_CHANGED in p for p in rep.problems))

    def test_a_null_estimate_is_not_a_number(self):
        # A no-observation cell publishes p = null; a run that wrote 0.0 instead
        # declares a rate of zero and must not be called equivalent.
        a = doc(b={"k": 0, "n": 0, "p": None, "status": "undefined_no_observations",
                   "wilson": [0.0, 1.0], "wilson_informative": False})
        b = doc(b={"k": 0, "n": 0, "p": 0.0, "status": "undefined_no_observations",
                   "wilson": [0.0, 1.0], "wilson_informative": False})
        rep = c.compare_documents(a, b)
        self.assertEqual(rep.problems[0], "type changed at /b/p: null -> float")

    def test_two_null_estimates_agree(self):
        cell = {"k": 0, "n": 0, "p": None, "status": "undefined_no_observations",
                "wilson": [0.0, 1.0], "wilson_informative": False}
        self.assertEqual(c.compare_documents(doc(b=cell), doc(b=dict(cell))).problems, [])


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
        self.assertIn("provenance", res.stdout)

    def test_difference_exits_one(self):
        res = self._run(doc(b={"k": 1}), doc(b={"k": 2}))
        self.assertEqual(res.returncode, 1)
        self.assertIn("NOT equivalent", res.stdout)

    def test_environment_change_is_reported_on_stdout(self):
        res = self._run(doc_with(b={"k": 1}), doc_with({"numpy": "2.4.1"}, b={"k": 1}))
        self.assertEqual(res.returncode, 1)
        self.assertIn(c.ENVIRONMENT_CHANGED, res.stdout)

    def test_whitelisted_platform_difference_is_printed(self):
        res = self._run(doc_with(b={"k": 1}), doc_with({"platform": "Windows-11"}, b={"k": 1}))
        self.assertEqual(res.returncode, 0, res.stdout)
        self.assertIn("allowed to differ", res.stdout)
        self.assertIn("Windows-11", res.stdout)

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
