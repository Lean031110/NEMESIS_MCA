#!/usr/bin/env python3
"""Tests for `collect_metrics.py`: the raw records, and the refusal to hide a hole.

The point of the metric lab is that a missing measurement is visible.  These
tests therefore spend most of their cases on absences: a missing `time.txt`, a
`time -v` file without page faults, a job without an environment record, a
benchmark with four repetitions instead of five, two repetitions from different
machines.  Each must produce `status: incomplete`, name what is missing and exit
non-zero, because the workflow turns that into a failed job.

Run from `tools/statistical-audit`:

    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import csv
import glob
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.dirname(HERE)
sys.path.insert(0, TOOL)

import collect_metrics as m  # noqa: E402

# A verbatim-shaped `time -v` block: labels, units and the value formats GNU time
# writes, including the wall-clock hint that contains its own colons.
TIME_V = """\
\tCommand being timed: "python omega_sim.py --sections all"
\tUser time (seconds): 214.55
\tSystem time (seconds): 3.12
\tPercent of CPU this job got: 99%
\tElapsed (wall clock) time (h:mm:ss or m:ss): 3:39.12
\tAverage shared text size (kbytes): 0
\tAverage unshared data size (kbytes): 0
\tAverage stack size (kbytes): 0
\tAverage total size (kbytes): 0
\tMaximum resident set size (kbytes): 412345
\tAverage resident set size (kbytes): 0
\tMajor (requiring I/O) page faults: 12
\tMinor (reclaiming a frame) page faults: 34567
\tVoluntary context switches: 8901
\tInvoluntary context switches: 23
\tSwaps: 0
\tFile system inputs: 0
\tFile system outputs: 1024
\tSocket messages sent: 0
\tSocket messages received: 0
\tSignals delivered: 0
\tPage size (bytes): 4096
\tExit status: 0
"""


class TestParseTime(unittest.TestCase):
    def test_every_label_of_time_v_is_extracted(self):
        values, absent = m.parse_time_file(TIME_V)
        self.assertEqual(absent, [])
        self.assertAlmostEqual(values["wall_seconds"], 219.12)  # 3:39.12
        self.assertAlmostEqual(values["user_seconds"], 214.55)
        self.assertAlmostEqual(values["system_seconds"], 3.12)
        self.assertAlmostEqual(values["cpu_percent"], 99.0)
        self.assertAlmostEqual(values["max_rss_kbyte"], 412345.0)
        self.assertAlmostEqual(values["minor_page_faults"], 34567.0)
        self.assertAlmostEqual(values["major_page_faults"], 12.0)
        self.assertAlmostEqual(values["voluntary_context_switches"], 8901.0)
        self.assertAlmostEqual(values["involuntary_context_switches"], 23.0)
        self.assertAlmostEqual(values["exit_status"], 0.0)

    def test_the_page_fault_hint_is_the_one_gnu_time_prints(self):
        # The regression this guards: the fixture once said "reclaiming a file
        # system cache", a wording GNU time never prints, so the suite was green
        # while the runner dropped the metric and failed the job.
        values, absent = m.parse_time_file(TIME_V)
        self.assertNotIn("minor_page_faults", absent)
        self.assertIn("minor_page_faults", values)

    def test_another_version_of_the_hint_is_still_the_same_metric(self):
        text = TIME_V.replace("Minor (reclaiming a frame) page faults",
                              "Minor (reclaiming a file system cache) page faults")
        values, absent = m.parse_time_file(text)
        self.assertNotIn("minor_page_faults", absent)
        self.assertAlmostEqual(values["minor_page_faults"], 34567.0)

    def test_a_label_without_its_hint_is_never_confused_with_another(self):
        self.assertFalse(m.line_matches_label("\tMajor page faults: 3", "Minor page faults"))
        self.assertTrue(m.line_matches_label("\tMinor (reclaiming a frame) page faults: 3",
                                             "Minor page faults"))

    def test_short_wall_form_is_minutes_and_seconds(self):
        text = TIME_V.replace("3:39.12", "39.12")
        values, _absent = m.parse_time_file(text)
        self.assertAlmostEqual(values["wall_seconds"], 39.12)

    def test_the_wall_hint_is_not_read_as_the_value(self):
        # The regression this guards: taking the first colon of the line captures
        # "mm:ss or m:ss)" instead of the duration.
        values, _absent = m.parse_time_file(TIME_V)
        self.assertLess(values["wall_seconds"], 1000.0)

    def test_a_partial_file_names_what_is_absent(self):
        text = "\n".join(line for line in TIME_V.splitlines()
                         if "page faults" not in line and "context switches" not in line)
        values, absent = m.parse_time_file(text)
        self.assertIn("minor_page_faults", absent)
        self.assertIn("voluntary_context_switches", absent)
        self.assertIn("wall_seconds", values)

    def test_an_empty_file_has_no_metric(self):
        values, absent = m.parse_time_file("")
        self.assertEqual(values, {})
        self.assertEqual(len(absent), len(m.TIME_KEYS))


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name
        self.time_file = os.path.join(self.root, "time.txt")
        with open(self.time_file, "w", encoding="utf-8") as fh:
            fh.write(TIME_V)

    def tearDown(self):
        self.tmp.cleanup()

    def run_measure(self, *extra, time_file: str | None = None,
                    environment: str | None = None) -> tuple:
        out = os.path.join(self.root, "metrics")
        argv = ["measure", "--label", "full-a", "--command", "python omega_sim.py",
                "--out-dir", out, "--summary-file", os.path.join(self.root, "summary.md")]
        argv += ["--time-file", time_file if time_file is not None else self.time_file]
        if environment is not None:
            argv += ["--environment", environment]
        argv += list(extra)
        code = m.main(argv)
        path = os.path.join(out, "metrics.json")
        document = None
        if os.path.exists(path):
            with open(path, encoding="utf-8") as fh:
                document = json.load(fh)
        return code, document, out

    def environment_file(self, **overrides) -> str:
        path = os.path.join(self.root, "env.json")
        payload = {"commit_sha": "a" * 40, "run_id": "1", "run_attempt": "1",
                   "job": "reproduce", "cpu_model": "Xeon", "runner_arch": "X64",
                   "python": "3.12.3", "numpy": "2.5.5", "scipy": "1.18.1"}
        payload.update(overrides)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(payload, fh)
        return path


class TestMeasure(Base):
    def test_a_complete_measurement_is_published(self):
        code, doc, out = self.run_measure("--exit-code", "0",
                                         "--step", "tests=success",
                                         environment=self.environment_file())
        self.assertEqual(code, 0)
        self.assertEqual(doc["status"], "complete")
        self.assertEqual(doc["missing_metrics"], [])
        self.assertAlmostEqual(doc["metrics"]["wall_seconds"]["value"], 219.12)
        self.assertEqual(doc["steps"], {"tests": "success"})
        for name in ("metrics.json", "metrics.csv", "time.txt", "environment.json"):
            self.assertTrue(os.path.exists(os.path.join(out, name)), name)
        # The raw file is kept verbatim beside the parsed numbers.
        with open(os.path.join(out, "time.txt"), encoding="utf-8") as fh:
            self.assertIn("Maximum resident set size", fh.read())

    def test_a_missing_time_file_fails_the_measurement(self):
        code, doc, _out = self.run_measure(time_file=os.path.join(self.root, "absent.txt"),
                                          environment=self.environment_file())
        self.assertEqual(code, 1)
        self.assertEqual(doc["status"], "incomplete")
        self.assertIn("wall_seconds", doc["missing_metrics"])
        self.assertIn("max_rss_kbyte", doc["missing_metrics"])

    def test_a_missing_environment_fails_the_measurement(self):
        code, doc, _out = self.run_measure(
            time_file=self.time_file, environment=os.path.join(self.root, "no-env.json"))
        self.assertEqual(code, 1)
        self.assertEqual(doc["status"], "incomplete")
        self.assertIn("environment", doc["missing_metrics"])

    def test_a_failed_step_fails_the_measurement(self):
        code, doc, _out = self.run_measure("--step", "tests=success",
                                          "--step", "reference=failure",
                                          environment=self.environment_file())
        self.assertEqual(code, 1)
        self.assertEqual(doc["failed_steps"], ["reference"])
        self.assertEqual(doc["status"], "incomplete")

    def test_energy_is_declared_not_estimated(self):
        _code, doc, _out = self.run_measure(environment=self.environment_file())
        self.assertIsNone(doc["metrics"]["energy"]["value"])
        self.assertIn("not measured", doc["metrics"]["energy"]["reason"])

    def test_page_context_may_be_declared_unavailable(self):
        text = "\n".join(line for line in TIME_V.splitlines()
                         if "page faults" not in line and "context switches" not in line)
        partial = os.path.join(self.root, "partial.txt")
        with open(partial, "w", encoding="utf-8") as fh:
            fh.write(text)
        code, doc, _out = self.run_measure("--no-page-context", time_file=partial,
                                          environment=self.environment_file())
        self.assertEqual(code, 0)
        self.assertTrue(doc["metrics"]["minor_page_faults"].get("unavailable"))
        # The declaration is explicit and does not apply to the mandatory metrics.
        self.assertNotIn("wall_seconds", doc["missing_metrics"])

    def test_a_non_zero_exit_code_is_recorded(self):
        code, doc, _out = self.run_measure("--exit-code", "2",
                                          environment=self.environment_file())
        self.assertEqual(code, 0)  # the metric exists; the job decides about the code
        self.assertEqual(doc["metrics"]["exit_status"]["value"], 2.0)

    def test_the_csv_has_one_row_per_metric(self):
        _code, _doc, out = self.run_measure(environment=self.environment_file())
        with open(os.path.join(out, "metrics.csv"), encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        names = {row["metric"] for row in rows}
        self.assertTrue(set(m.REQUIRED) <= names)
        self.assertIn("energy", names)
        energy = [row for row in rows if row["metric"] == "energy"][0]
        self.assertEqual(energy["status"], "unavailable")

    def test_the_step_summary_is_written(self):
        self.run_measure(environment=self.environment_file())
        with open(os.path.join(self.root, "summary.md"), encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn("### metrics: full-a", text)
        self.assertIn("wall_seconds", text)
        self.assertIn("not measured", text)


RUNNER_IDENTITY = ("GITHUB_WORKFLOW", "GITHUB_JOB", "GITHUB_RUN_ID",
                   "GITHUB_RUN_NUMBER", "GITHUB_RUN_ATTEMPT", "GITHUB_EVENT_NAME")


def no_runner_identity():
    """Run as if outside GitHub Actions, whatever the ambient environment says.

    The assertion "the record fails without a run id" must not become green-by-
    accident inside Actions and red outside it.
    """
    return mock.patch.dict(os.environ, {name: "" for name in RUNNER_IDENTITY})


class TestEnvironment(unittest.TestCase):
    def test_the_environment_is_collected_and_identifies_the_machine(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "environment.json")
            with no_runner_identity():
                code = m.main(["environment", "--out", out, "--commit", "b" * 40])
            with open(out, encoding="utf-8") as fh:
                env = json.load(fh)
        self.assertEqual(env["commit_sha"], "b" * 40)
        self.assertEqual(env["python"], m.platform.python_version())
        self.assertIsNotNone(env["cpu_count"])
        self.assertIsNotNone(env["cpu_model"])
        self.assertIn("source", env["cpu_quota"])
        self.assertIn("limit_bytes", env["memory"])
        self.assertIsInstance(env["threads"], dict)
        self.assertFalse(env["energy"]["measured"])
        # Outside GitHub Actions the workflow identity is absent: the record says
        # so and the command fails instead of inventing a run id.
        self.assertEqual(code, 1)
        self.assertIn("run_id", env["missing_environment_fields"])

    def test_the_numpy_two_layout_is_searched_for_blas_and_lapack(self):
        # NumPy 2 nests the BLAS entry under "Build Dependencies". A top-level
        # lookup finds nothing and makes the record claim the configuration is
        # unknown, which is what happened on GitHub Actions.
        config = {"Compilers": {"c": {"name": "gcc"}},
                  "Build Dependencies": {"blas": {"name": "scipy-openblas",
                                                 "version": "0.3.34", "found": True,
                                                 "include directory": "/x"},
                                         "lapack": {"name": "scipy-openblas",
                                                    "version": "0.3.34", "found": True}}}
        found = m.blas_from_config(config)
        self.assertEqual(sorted(found), ["blas", "lapack"])
        self.assertEqual(found["blas"]["name"], "scipy-openblas")
        self.assertNotIn("include directory", found["blas"])
        self.assertEqual(m.blas_from_config({}), {})
        self.assertEqual(m.blas_from_config({"blas": {"found": False}}), {})

    def test_an_absent_field_that_is_itself_the_measurement_is_explained(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "environment.json")
            with no_runner_identity():
                m.main(["environment", "--out", out, "--commit", "b" * 40])
            with open(out, encoding="utf-8") as fh:
                env = json.load(fh)
        self.assertIsInstance(env["memory_limit_unlimited"], bool)
        for name in m.EXPLAINABLE_ABSENCE:
            self.assertNotIn(name, m.REQUIRED_ENVIRONMENT)
            if env[name] is None:
                self.assertIn(name, env["unavailable_environment_fields"])
                self.assertTrue(env["unavailable_environment_fields"][name])


class TestBenchmark(unittest.TestCase):
    def write_run(self, root: str, index: int, wall: float, phase: str = "measured",
                  arch: str = "X64", time: float | None = None) -> str:
        path = os.path.join(root, f"run{index}", "metrics.json")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        metrics = {name: {"value": 1.0, "unit": m.UNITS.get(name, ""), "source": "test"}
                   for name, _l, _u in m.TIME_KEYS}
        metrics["wall_seconds"]["value"] = wall
        metrics["max_rss_kbyte"]["value"] = time if time is not None else 100.0
        doc = {"schema": m.SCHEMA, "label": "bench", "command": "python omega_sim.py",
               "status": "complete", "metrics": metrics,
               "steps": {"phase": phase},
               "environment_identity": {"commit_sha": "c" * 40, "cpu_model": "Xeon",
                                        "runner_arch": arch, "run_attempt": "1",
                                        "job": "bench", "run_id": "1",
                                        "python": "3.12.3", "numpy": "2.5.5",
                                        "scipy": "1.18.1"}}
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(doc, fh)
        return path

    def run_benchmark(self, root: str, *extra) -> tuple:
        json_path = os.path.join(root, "benchmark.json")
        csv_path = os.path.join(root, "benchmark.csv")
        code = m.main(["benchmark", "--input", os.path.join(root, "*", "metrics.json"),
                       "--json", json_path, "--csv", csv_path,
                       "--summary-file", os.path.join(root, "summary.md"),
                       "--root", root, *extra])
        doc = None
        if os.path.exists(json_path):
            with open(json_path, encoding="utf-8") as fh:
                doc = json.load(fh)
        return code, doc, csv_path

    def test_five_measured_repetitions_plus_a_warmup_produce_medians(self):
        with tempfile.TemporaryDirectory() as root:
            self.write_run(root, 0, 999.0, phase="warmup")
            for i, wall in enumerate((200.0, 202.0, 204.0, 206.0, 208.0), start=1):
                self.write_run(root, i, wall)
            code, doc, csv_path = self.run_benchmark(root)
            self.assertEqual(code, 0, doc)
            self.assertEqual(doc["measured_repetitions"], 5)
            self.assertEqual(doc["warmup_repetitions"], 1)
            self.assertEqual(doc["metrics"]["wall_seconds"]["median"], 204.0)
            self.assertEqual(doc["metrics"]["wall_seconds"]["values"],
                             [200.0, 202.0, 204.0, 206.0, 208.0])
            self.assertAlmostEqual(doc["metrics"]["wall_seconds"]["spread"], 8.0)
            self.assertTrue(doc["environment_identical_across_repetitions"])
            self.assertEqual(doc["status"], "complete")
            with open(csv_path, encoding="utf-8") as fh:
                rows = list(csv.DictReader(fh))
            wall = [row for row in rows if row["metric"] == "wall_seconds"][0]
            self.assertEqual(float(wall["median"]), 204.0)

    def test_four_repetitions_are_refused(self):
        with tempfile.TemporaryDirectory() as root:
            self.write_run(root, 0, 999.0, phase="warmup")
            for i, wall in enumerate((200.0, 201.0, 202.0, 203.0), start=1):
                self.write_run(root, i, wall)
            code, doc, _csv = self.run_benchmark(root)
            self.assertEqual(code, 1)
            self.assertEqual(doc["status"], "incomplete")
            self.assertTrue(any("at least 5" in p for p in doc["problems"]))

    def test_a_missing_warmup_is_refused(self):
        with tempfile.TemporaryDirectory() as root:
            for i, wall in enumerate((200.0, 201.0, 202.0, 203.0, 204.0), start=1):
                self.write_run(root, i, wall)
            code, doc, _csv = self.run_benchmark(root)
            self.assertEqual(code, 1)
            self.assertTrue(any("warm-up" in p for p in doc["problems"]))

    def test_repetitions_from_two_machines_are_not_a_repetition(self):
        with tempfile.TemporaryDirectory() as root:
            self.write_run(root, 0, 999.0, phase="warmup")
            for i, wall in enumerate((200.0, 201.0, 202.0, 203.0, 204.0), start=1):
                self.write_run(root, i, wall, arch="X64" if i < 3 else "ARM64")
            code, doc, _csv = self.run_benchmark(root)
            self.assertEqual(code, 1)
            self.assertFalse(doc["environment_identical_across_repetitions"])
            self.assertTrue(any("environment identity" in p for p in doc["problems"]))

    def test_the_benchmark_records_every_individual_value(self):
        with tempfile.TemporaryDirectory() as root:
            self.write_run(root, 0, 999.0, phase="warmup")
            walls = [190.0, 195.0, 200.0, 1100.0, 205.0]
            for i, wall in enumerate(walls, start=1):
                self.write_run(root, i, wall)
            _code, doc, _csv = self.run_benchmark(root)
            self.assertEqual(doc["metrics"]["wall_seconds"]["values"], walls)
            self.assertEqual(doc["metrics"]["wall_seconds"]["median"], 200.0)
            # The median is reported with the spread: one outlier is visible in
            # `values`, not smoothed away by an average.
            self.assertGreater(doc["metrics"]["wall_seconds"]["relative_spread"], 1.0)


if __name__ == "__main__":
    unittest.main()
