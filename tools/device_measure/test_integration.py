"""End-to-end tests of one measurement: capture artefacts -> analyze -> metrics.json.

These tests do not call the parsers one by one.  They run `capture.capture` with a
simulated device, which writes `device.json`, `run.json`, `samples.jsonl` and a
trace file, and then run `analyze.run_analysis` over that directory and assert the
**values in `metrics.json`**.

The only fake below the analysis is the `perfetto` python package, because it needs
a real trace processor binary.  Its replacement returns the rows a trace would
contain -- including operations of another process and operations outside the
workload window -- and the filtering under test is the real one in `analyze.py`.

Each class of defect found in the review has a regression case here:

============================  =========================================
defect                        test
============================  =========================================
energy window missing         `test_energy_is_only_the_workload_window`
phases mixed                  `test_post_sample_does_not_change_the_metrics`
latency of other processes    `test_operations_of_another_process_are_excluded`
latency outside the window    `test_operations_outside_the_window_are_excluded`
energy denominator too small  `test_operations_without_percentiles_still_count`
process counter mixing        `test_two_pids_leave_process_cpu_unavailable`
============================  =========================================
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import types
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import analyze  # noqa: E402
import capture  # noqa: E402
from test_capture import BOOT_BASE_S, Clock, FakeDevice, make_args  # noqa: E402

#: What the fake trace processor returns, set by each test before analysing.
ROWS = {"bounds": None, "rails": [], "slices": [], "freq": []}
#: Set to an exception instance to make the fake fail on every query.
QUERY_ERROR = {"error": None}


class Row:
    def __init__(self, **kw):
        self.__dict__.update(kw)


class FakeTraceProcessor:
    """Stand-in for `perfetto.trace_processor.TraceProcessor`."""

    def __init__(self, trace=None):
        self.trace = trace

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def query(self, sql):
        if QUERY_ERROR["error"] is not None:
            raise QUERY_ERROR["error"]
        if "trace_bounds" in sql:
            if ROWS["bounds"] is None:
                raise RuntimeError("no trace_bounds")
            return [Row(start_ts=ROWS["bounds"][0], end_ts=ROWS["bounds"][1])]
        if "android.power_rails" in sql:
            return [Row(power_rail_name=rail, ts=ts, dur=dur,
                        energy_since_boot=start, energy_since_boot_at_end=end)
                    for rail, ts, dur, start, end in ROWS["rails"]]
        if "GLOB 'task:*'" in sql:
            return [Row(**row) for row in ROWS["slices"]]
        if "cpufreq" in sql:
            return ROWS["freq"]
        return []


def install_fake_perfetto():
    module = types.ModuleType("perfetto.trace_processor")
    module.TraceProcessor = FakeTraceProcessor
    package = types.ModuleType("perfetto")
    package.trace_processor = module
    sys.modules["perfetto"] = package
    sys.modules["perfetto.trace_processor"] = module


class Pipeline(unittest.TestCase):
    def setUp(self):
        install_fake_perfetto()
        ROWS.update({"bounds": None, "rails": [], "slices": [], "freq": []})
        QUERY_ERROR["error"] = None
        self.tmp = tempfile.mkdtemp(prefix="device-integration-")
        self.clock = Clock()
        self.run_dir = os.path.join(self.tmp, "run")

    def tearDown(self):
        sys.modules.pop("perfetto", None)
        sys.modules.pop("perfetto.trace_processor", None)

    # -- helpers -----------------------------------------------------------
    def capture_run(self, device: FakeDevice, **kw) -> int:
        return capture.capture(make_args(self.tmp, **kw), transport=device,
                               clock=self.clock.now, sleep=self.clock.sleep)

    def record(self, name):
        with open(os.path.join(self.run_dir, name), encoding="utf-8") as fh:
            return json.load(fh)

    def build_trace(self, window=None, rails=True, slices=True):
        """Fill the fake trace, using the run record's own boot window by default."""
        run = self.record("run.json")
        w0 = run["work_start_boot_ns"] if window is None else window[0]
        w1 = run["work_end_boot_ns"] if window is None else window[1]
        span = max(w1 - w0, 1)
        ROWS["bounds"] = (w0 - 20_000_000_000, w1 + 20_000_000_000)
        ROWS["rails"] = (
            [("CPU_BIG", w0 - 10_000_000_000, 10_000_000_000, 0, 5_000),
             ("CPU_BIG", w0, span, 5_000, 8_000),
             ("CPU_BIG", w1, 10_000_000_000, 8_000, 20_000)]
            if rails else [])
        if slices:
            # One process instance of the app (`upid` 7, pid 123) that exists for the
            # whole window: the process table knows its lifetime, as a production
            # trace does when the process creation events are enabled.
            app = {"pid": 123, "upid": 7,
                   "proc_start_ts": w0 - 1_000_000_000,
                   "proc_end_ts": w1 + 1_000_000_000}
            ROWS["slices"] = (
                [{**app, "name": "task:inference", "ts": w0 + 1_000_000,
                  "dur": 2_000_000} for _ in range(120)]
                + [{**app, "name": "task:startup", "ts": w0 + 3_000_000,
                    "dur": 900_000_000} for _ in range(3)]
                + [{"name": "task:decision", "ts": w0 + 2_000_000, "dur": 1_000_000,
                    "pid": 999, "upid": 9, "proc_start_ts": None,
                    "proc_end_ts": None} for _ in range(5)]
                + [{**app, "name": "task:inference", "ts": w0 - 5_000_000,
                    "dur": 2_000_000} for _ in range(4)]
                + [{**app, "name": "am_activity_launch", "ts": w0 + 1_000_000,
                    "dur": 2_000_000}])
        return w0, w1

    def analyse(self):
        return analyze.run_analysis(self.run_dir)

    # -- 1. a normal load --------------------------------------------------
    def test_a_normal_load_produces_windowed_metrics(self):
        device = FakeDevice(self.clock, workload_s=4.0)
        self.assertEqual(self.capture_run(device), 0)
        w0, w1 = self.build_trace()
        m = self.analyse()
        self.assertEqual(m["trace"]["window_ns"], [w0, w1])
        self.assertEqual(m["sampling"]["workload"], self.record("run.json")["samples"])
        self.assertGreaterEqual(m["sampling"]["workload"], 3)
        self.assertTrue(m["memory"]["available"])
        self.assertTrue(m["cpu_device"]["available"])

    def test_energy_is_only_the_workload_window(self):
        device = FakeDevice(self.clock, workload_s=4.0)
        self.capture_run(device)
        self.build_trace()
        m = self.analyse()
        energy = m["energy_per_operation"]
        self.assertTrue(energy["windowed"])
        self.assertEqual(energy["total_uj"], 3_000.0)   # not 5 000 before, not 12 000 after
        self.assertEqual(energy["rails_uj"], {"CPU_BIG": 3_000.0})

    def test_operations_without_percentiles_still_count(self):
        device = FakeDevice(self.clock, workload_s=4.0)
        self.capture_run(device)
        self.build_trace()
        m = self.analyse()
        self.assertEqual(m["latency_operation"]["total_operations"], 123)
        self.assertEqual(m["latency_operation"]["operations_with_percentiles"], 120)
        self.assertAlmostEqual(m["energy_per_operation"]["value_uj"], 3_000.0 / 123)
        self.assertFalse(m["latency_operation"]["kinds"]["startup"]["available"])

    def test_operations_of_another_process_are_excluded(self):
        device = FakeDevice(self.clock, workload_s=4.0)
        self.capture_run(device)
        self.build_trace()
        m = self.analyse()
        self.assertNotIn("decision", m["latency_operation"]["kinds"])
        self.assertEqual(m["latency_operation"]["excluded"]["other_process"], 5)

    def test_operations_outside_the_window_are_excluded(self):
        device = FakeDevice(self.clock, workload_s=4.0)
        self.capture_run(device)
        self.build_trace()
        m = self.analyse()
        self.assertEqual(m["latency_operation"]["kinds"]["inference"]["n"], 120)
        self.assertEqual(m["latency_operation"]["excluded"]["outside_window"], 4)

    def test_post_sample_does_not_change_the_metrics(self):
        device = FakeDevice(self.clock, workload_s=4.0)
        self.capture_run(device)
        self.build_trace()
        m = self.analyse()
        rows = analyze.read_samples(os.path.join(self.run_dir, "samples.jsonl"))
        post = [r for r in rows if r["phase"] == "post"]
        work = [r for r in rows if r["phase"] == "workload"]
        self.assertEqual(m["sampling"]["post"], len(post))
        self.assertEqual(m["memory"]["samples"], len(work))
        self.assertLess(m["memory"]["pss_kb"]["max"], 200_000)
        self.assertEqual(m["sampling"]["sufficient_for_cpu"], True)

    # -- 2..4. short, timeout and failing loads ----------------------------
    def test_a_very_short_load_is_rejected_and_declares_its_samples(self):
        device = FakeDevice(self.clock, workload_s=0.4)
        self.assertEqual(self.capture_run(device, interval=1.0), 1)
        self.build_trace()
        m = self.analyse()
        self.assertIn("sampling interval", m["run"]["rejected"])
        self.assertLessEqual(m["sampling"]["workload"], 1)
        self.assertFalse(m["sampling"]["sufficient_for_cpu"])
        self.assertFalse(m["cpu_process"]["available"])

    def test_a_load_that_exceeds_the_limit_is_rejected(self):
        device = FakeDevice(self.clock, workload_s=60.0)
        self.assertEqual(self.capture_run(device, duration=2.0), 1)
        self.build_trace()
        m = self.analyse()
        self.assertTrue(m["run"]["timeout"])
        self.assertIn("maximum duration", m["run"]["rejected"])

    def test_a_load_that_fails_is_rejected(self):
        device = FakeDevice(self.clock, workload_s=1.0, exit_code=2)
        self.assertEqual(self.capture_run(device), 1)
        self.build_trace()
        self.assertIn("status 2", self.analyse()["run"]["rejected"])

    # -- 10..13. absent capabilities and broken traces --------------------
    def test_without_odpm_the_energy_is_unavailable_not_zero(self):
        device = FakeDevice(self.clock, workload_s=4.0)
        self.capture_run(device)
        self.build_trace(rails=False)
        energy = self.analyse()["energy_per_operation"]
        self.assertFalse(energy["available"])
        self.assertIn("power rail", energy["reason"])

    def test_missing_rss_is_unknown_not_zero(self):
        device = FakeDevice(self.clock, workload_s=4.0, meminfo="TOTAL PSS:   900\n")
        self.capture_run(device)
        self.build_trace()
        memory = self.analyse()["memory"]
        self.assertEqual(memory["pss_kb"]["max"], 900)
        self.assertIsNone(memory["rss_kb"]["max"])
        self.assertIn("unknown", memory["rss_reason"])

    def test_two_pids_leave_process_cpu_unavailable(self):
        device = FakeDevice(self.clock, workload_s=5.0, multi_pid_after=2)
        self.capture_run(device)
        self.build_trace()
        cpu = self.analyse()["cpu_process"]
        self.assertFalse(cpu["available"])
        self.assertIn("pids", cpu["reason"])

    def test_a_trace_outside_the_window_is_refused(self):
        device = FakeDevice(self.clock, workload_s=4.0)
        self.capture_run(device)
        run = self.record("run.json")
        w0 = run["work_start_boot_ns"]
        # The trace belongs to another session: it ends before the load began.
        self.build_trace()
        ROWS["bounds"] = (w0 - 60_000_000_000, w0 - 50_000_000_000)
        ROWS["rails"] = [("CPU_BIG", w0 - 60_000_000_000, 10_000_000_000, 0, 9_000)]
        energy = self.analyse()["energy_per_operation"]
        self.assertFalse(energy["available"])
        self.assertIn("not contained in the trace", energy["reason"])

    def test_an_unreadable_trace_leaves_energy_unavailable(self):
        device = FakeDevice(self.clock, workload_s=4.0)
        self.capture_run(device)
        self.build_trace()
        QUERY_ERROR["error"] = RuntimeError("corrupt trace")
        m = self.analyse()
        self.assertFalse(m["energy_per_operation"]["available"])
        self.assertIsNone(m["energy_per_operation"]["value_uj"])
        self.assertTrue(m["energy_per_operation"]["reason"])
        self.assertFalse(m["latency_operation"]["available"])

    def test_an_empty_trace_is_not_a_measurement(self):
        device = FakeDevice(self.clock, workload_s=2.0, trace_bytes=0)
        with self.assertRaises(RuntimeError):
            self.capture_run(device)

    def test_a_failure_during_extraction_is_an_error(self):
        device = FakeDevice(self.clock, workload_s=2.0)

        def failing_pull(remote, local):
            raise RuntimeError("adb pull failed: protocol fault")

        device.pull = failing_pull
        with self.assertRaises(RuntimeError):
            self.capture_run(device)

    # -- window integrity and rail coverage ---------------------------------
    def test_a_window_that_starts_before_the_trace_is_refused(self):
        """A partial overlap is not a complete measurement, in either direction."""
        device = FakeDevice(self.clock, workload_s=4.0)
        self.capture_run(device)
        w0, w1 = self.build_trace()
        ROWS["bounds"] = (w0 + 1_000_000_000, w1 + 20_000_000_000)
        m = self.analyse()
        self.assertFalse(m["energy_per_operation"]["available"])
        self.assertIn("not contained", m["energy_per_operation"]["reason"])
        self.assertFalse(m["trace"]["window_validated"])
        # Nothing is windowed against an unvalidated window, latencies included.
        self.assertFalse(m["latency_operation"]["available"])
        self.assertEqual(m["latency_operation"]["total_operations"], 0)

    def test_unreadable_trace_bounds_do_not_validate_the_window(self):
        device = FakeDevice(self.clock, workload_s=4.0)
        self.capture_run(device)
        self.build_trace()
        ROWS["bounds"] = None          # the fake raises on `trace_bounds`
        m = self.analyse()
        self.assertFalse(m["trace"]["window_validated"])
        self.assertFalse(m["energy_per_operation"]["available"])
        self.assertIn("could not be read", m["energy_per_operation"]["reason"])

    def test_rail_counters_that_miss_part_of_the_window_publish_no_total(self):
        device = FakeDevice(self.clock, workload_s=4.0)
        self.capture_run(device)
        w0, w1 = self.build_trace()
        span = w1 - w0
        # CPU_BIG starts 500 ms after the window opened: the sum would be a lower
        # bound, so it is reported as partial instead of as the load's energy.
        ROWS["rails"] = [("CPU_BIG", w0 + span // 8, span, 0, 3_000)]
        energy = self.analyse()["energy_per_operation"]
        self.assertFalse(energy["available"])
        self.assertIsNone(energy["value_uj"])
        self.assertIn("lower bound", energy["reason"])
        self.assertFalse(energy["coverage"]["complete"])
        self.assertGreater(energy["coverage"]["uncovered_ns"]["CPU_BIG"], 0)

    def test_the_envelope_window_is_declared_with_its_uncertainty(self):
        device = FakeDevice(self.clock, workload_s=4.0)
        self.capture_run(device)
        self.build_trace()
        m = self.analyse()
        window = m["trace"]["window"]
        self.assertEqual(window["source"], "instrument_envelope")
        self.assertIsNotNone(window["uncertainty_budget_ms"])
        self.assertEqual(window["uncertainty_kind"], "empirical_budget")
        self.assertIn("not a demonstrated upper bound", window["uncertainty_definition"])
        self.assertIn("not the application's execution time", window["not_claimed"])
        self.assertTrue(m["trace"]["window_validated"])

    def test_a_reused_pid_withholds_the_per_operation_energy(self):
        device = FakeDevice(self.clock, workload_s=4.0)
        self.capture_run(device)
        w0, w1 = self.build_trace()
        ROWS["slices"] = [
            {"name": "task:inference", "ts": w0 + 1_000_000, "dur": 2_000_000,
             "pid": 123, "upid": 7, "proc_start_ts": w0 - 1_000, "proc_end_ts": w0 + 500},
            {"name": "task:inference", "ts": w0 + 2_000_000_000, "dur": 2_000_000,
             "pid": 123, "upid": 8, "proc_start_ts": w0 + 1_500,
             "proc_end_ts": None},
        ]
        m = self.analyse()
        self.assertEqual(m["latency_operation"]["excluded"]["pid_reused"], 2)
        self.assertFalse(m["latency_operation"]["identity"]["reliable"])
        self.assertIsNone(m["energy_per_operation"]["value_uj"])
        self.assertEqual(m["energy_per_operation"]["total_uj"], 3_000.0)

    def test_the_metrics_file_is_written_next_to_the_run(self):
        device = FakeDevice(self.clock, workload_s=4.0)
        self.capture_run(device)
        self.build_trace()
        self.analyse()
        path = os.path.join(self.run_dir, "metrics.json")
        self.assertTrue(os.path.exists(path))
        with open(path, encoding="utf-8") as fh:
            written = json.load(fh)
        self.assertEqual(written["energy_per_operation"]["total_uj"], 3_000.0)
        self.assertTrue(os.path.exists(os.path.join(self.run_dir, "device.json")))
        self.assertTrue(os.path.exists(os.path.join(self.run_dir, "trace.perfetto-trace")))


class AblationOfTheWindow(unittest.TestCase):
    """Without a clock fit the energy is unavailable, never the whole trace."""

    def setUp(self):
        install_fake_perfetto()
        ROWS.update({"bounds": None, "rails": [], "slices": [], "freq": []})
        QUERY_ERROR["error"] = None
        self.tmp = tempfile.mkdtemp(prefix="device-integration-")
        self.clock = Clock()

    def tearDown(self):
        sys.modules.pop("perfetto", None)
        sys.modules.pop("perfetto.trace_processor", None)

    def test_the_whole_trace_energy_is_never_reported_as_the_load(self):
        device = FakeDevice(self.clock, workload_s=3.0)
        original = device.shell

        def without_uptime(command, check=True, timeout=None):
            if command == "cat /proc/uptime":
                return ""
            return original(command, check=check, timeout=timeout)

        device.shell = without_uptime
        run_dir = os.path.join(self.tmp, "run")
        capture.capture(make_args(self.tmp), transport=device, clock=self.clock.now,
                        sleep=self.clock.sleep)
        # A trace with plenty of rail energy is available, but it cannot be windowed.
        ROWS["bounds"] = (0, 10 ** 15)
        ROWS["rails"] = [("CPU_BIG", 0, 10 ** 15, 0, 10 ** 9)]
        metrics = analyze.run_analysis(run_dir)
        self.assertIsNone(metrics["trace"]["window_ns"])
        self.assertIn("clock", metrics["trace"]["window_reason"].lower())
        self.assertFalse(metrics["energy_per_operation"]["available"])
        self.assertIsNone(metrics["energy_per_operation"]["value_uj"])
        self.assertNotIn("total_uj", metrics["energy_per_operation"])


if __name__ == "__main__":
    unittest.main()
