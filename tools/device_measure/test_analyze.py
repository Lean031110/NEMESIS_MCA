"""Pruebas de los analizadores con datos sintéticos, sin teléfono.

Se ejecutan con: ``python -m unittest discover -s tools/device_measure``
"""

from __future__ import annotations

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import analyze  # noqa: E402


class Quantiles(unittest.TestCase):
    def test_matches_the_linear_interpolation_definition(self):
        q = analyze.percentiles([10, 20, 30, 40, 50], [0.5, 0.95])
        self.assertEqual(q["p50"], 30)
        self.assertAlmostEqual(q["p95"], 48.0, places=9)

    def test_a_quantile_of_one_is_the_maximum(self):
        self.assertEqual(analyze.percentiles([1, 2, 3], [1.0])["p100"], 3.0)

    def test_empty_input_is_an_error_not_a_zero(self):
        with self.assertRaises(ValueError):
            analyze.percentiles([], [0.5])

    def test_out_of_range_quantile_is_refused(self):
        with self.assertRaises(ValueError):
            analyze.percentiles([1.0], [1.5])


class Meminfo(unittest.TestCase):
    BOTH = ("TOTAL PSS:   183456            TOTAL RSS:   402188       "
            "TOTAL SWAP PSS:     1204\n")
    ONLY_PSS = "TOTAL PSS:   183456\n"

    def test_reads_both_totals(self):
        self.assertEqual(analyze.parse_meminfo_total(self.BOTH),
                         {"pss_kb": 183456, "rss_kb": 402188})

    def test_a_dump_without_totals_returns_none(self):
        self.assertIsNone(analyze.parse_meminfo_total("No process found"))

    def test_pss_without_rss_leaves_rss_unknown_not_zero(self):
        got = analyze.parse_meminfo_total(self.ONLY_PSS)
        self.assertEqual(got, {"pss_kb": 183456, "rss_kb": None})


class ProcStat(unittest.TestCase):
    BEFORE = ("cpu  100 0 100 800 0 0 0 0 0 0\n"
              "cpu0 50 0 50 400 0 0 0 0 0 0\n"
              "cpu1 50 0 50 400 0 0 0 0 0 0\n")
    AFTER = ("cpu  150 0 150 900 0 0 0 0 0 0\n"
             "cpu0 75 0 75 450 0 0 0 0 0 0\n"
             "cpu1 75 0 75 450 0 0 0 0 0 0\n")

    def test_busy_and_idle_seconds_use_the_device_clock(self):
        delta = analyze.cpu_delta_seconds(analyze.parse_proc_stat(self.BEFORE),
                                          analyze.parse_proc_stat(self.AFTER), 100)
        self.assertAlmostEqual(delta["total_s"], 2.0)
        self.assertAlmostEqual(delta["busy_s"], 1.0)
        self.assertAlmostEqual(delta["utilization"], 0.5)

    def test_the_aggregate_line_is_not_added_to_the_per_core_lines(self):
        delta = analyze.cpu_delta_seconds(analyze.parse_proc_stat(self.BEFORE),
                                          analyze.parse_proc_stat(self.AFTER), 100)
        self.assertEqual(sorted(delta["per_cpu"]), ["cpu0", "cpu1"])
        self.assertAlmostEqual(delta["total_s"], 2.0)  # not 4.0

    def test_a_different_tick_rate_scales_the_result(self):
        delta = analyze.cpu_delta_seconds(analyze.parse_proc_stat(self.BEFORE),
                                          analyze.parse_proc_stat(self.AFTER), 250)
        self.assertAlmostEqual(delta["total_s"], 200 / 250)

    def test_an_unknown_tick_rate_is_refused(self):
        with self.assertRaises(ValueError):
            analyze.cpu_delta_seconds(analyze.parse_proc_stat(self.BEFORE),
                                      analyze.parse_proc_stat(self.AFTER), 0)

    def test_a_counter_that_goes_backwards_is_refused(self):
        with self.assertRaises(ValueError):
            analyze.cpu_delta_seconds(analyze.parse_proc_stat(self.AFTER),
                                      analyze.parse_proc_stat(self.BEFORE), 100)

    def test_process_cpu_is_the_difference_of_its_own_ticks(self):
        self.assertAlmostEqual(analyze.process_cpu_seconds(100, 350, 100), 2.5)

    def test_process_cpu_without_two_readings_is_unknown(self):
        self.assertIsNone(analyze.process_cpu_seconds(None, 350, 100))

    def test_process_cpu_counter_reset_is_refused(self):
        with self.assertRaises(ValueError):
            analyze.process_cpu_seconds(350, 100, 100)


class ProcessCpu(unittest.TestCase):
    def _rows(self, pids, ticks):
        return [{"phase": "workload", "ts_mono": float(i), "pid": pids[i],
                 "pids": [pids[i]], "proc_cpu_ticks": ticks[i]}
                for i in range(len(pids))]

    def test_one_pid_gives_a_delta(self):
        got = analyze.process_cpu_metrics(self._rows([123] * 3, [100, 200, 350]), 100)
        self.assertTrue(got["available"])
        self.assertAlmostEqual(got["cpu_s"], 2.5)

    def test_a_pid_change_is_not_subtracted_across_lifetimes(self):
        got = analyze.process_cpu_metrics(self._rows([123, 123, 999], [100, 200, 350]), 100)
        self.assertFalse(got["available"])
        self.assertIn("2 pids", got["reason"])

    def test_a_package_with_several_processes_is_not_attributed(self):
        rows = [{"phase": "workload", "ts_mono": 0.0, "pid": 123, "pids": [123, 124],
                 "proc_cpu_ticks": 100},
                {"phase": "workload", "ts_mono": 1.0, "pid": 123, "pids": [123, 124],
                 "proc_cpu_ticks": 200}]
        got = analyze.process_cpu_metrics(rows, 100)
        self.assertFalse(got["available"])
        self.assertIn("124", got["reason"])

    def test_unreadable_counters_leave_it_unavailable(self):
        got = analyze.process_cpu_metrics(self._rows([123] * 2, [None, None]), 100)
        self.assertFalse(got["available"])
        self.assertIn("readable counter", got["reason"])

    def test_a_counter_that_goes_backwards_is_declared(self):
        got = analyze.process_cpu_metrics(self._rows([123] * 2, [350, 100]), 100)
        self.assertFalse(got["available"])
        self.assertIn("backwards", got["reason"])


class Thermal(unittest.TestCase):
    def test_millidegrees_and_degrees_are_both_read(self):
        zones = analyze.parse_thermal_zones(
            "thermal_zone0 cpu-0-0 45000\nthermal_zone1 battery 31.5\n")
        self.assertEqual([z["celsius"] for z in zones], [45.0, 31.5])

    def test_a_nonsense_temperature_is_dropped(self):
        self.assertEqual(analyze.parse_thermal_zones("thermal_zone0 cpu 999999\n"), [])


class RailEnergy(unittest.TestCase):
    def test_energy_is_the_counter_difference(self):
        got = analyze.energy_from_rail_counters(
            [("CPU_BIG", 0, 10, 1000, 5000), ("CPU_LITTLE", 0, 10, 10, 20)])
        self.assertEqual(got["per_rail_uj"], {"CPU_BIG": 4000.0, "CPU_LITTLE": 10.0})
        self.assertEqual(got["total_uj"], 4010.0)

    def test_no_rows_and_no_exclusion_is_no_measurement(self):
        self.assertIsNone(analyze.energy_from_rail_counters([]))

    def test_a_counter_reset_is_declared_instead_of_repaired(self):
        """Perfetto does not reinterpret a decrease as a rollover; neither do we."""
        got = analyze.energy_from_rail_counters([("CPU_BIG", 0, 10, 5000, 1000)])
        self.assertFalse(got["available"])
        self.assertIn("backwards", got["excluded"]["CPU_BIG"])
        self.assertNotIn("total_uj", got)

    def test_energy_is_clipped_to_the_workload_window(self):
        got = analyze.energy_from_rail_counters([("CPU_BIG", 0, 10_000, 0, 10_000)],
                                                (5_000, 10_000))
        self.assertAlmostEqual(got["per_rail_uj"]["CPU_BIG"], 5_000.0)
        self.assertTrue(got["windowed"])

    def test_an_interval_outside_the_window_is_not_a_measurement_of_it(self):
        got = analyze.energy_from_rail_counters([("CPU_BIG", 0, 1000, 0, 900)],
                                                (5000, 9000))
        self.assertFalse(got["available"])
        self.assertEqual(got["coverage"]["uncovered_ns"]["CPU_BIG"], 4000.0)
        self.assertIn("cover", got["reason"])

    def test_energy_before_and_after_the_window_is_dropped(self):
        rows = [("CPU_BIG", 0, 5_000, 0, 5_000),          # before: 5000 µJ
                ("CPU_BIG", 5_000, 5_000, 5_000, 8_000),  # during: 3000 µJ
                ("CPU_BIG", 10_000, 5_000, 8_000, 20_000)]  # after: 12000 µJ
        got = analyze.energy_from_rail_counters(rows, (5_000, 10_000))
        self.assertAlmostEqual(got["total_uj"], 3_000.0)

    def test_a_row_without_counters_is_excluded_with_a_reason(self):
        got = analyze.energy_from_rail_counters([("CPU_BIG", 0, 10, None, 5000)])
        self.assertFalse(got["available"])
        self.assertIn("CPU_BIG", got["excluded"])

    def test_a_measured_zero_is_available_and_zero(self):
        got = analyze.energy_from_rail_counters([("CPU_BIG", 0, 10, 5000, 5000)])
        self.assertTrue(got["available"])
        self.assertEqual(got["total_uj"], 0.0)


class OperationFilter(unittest.TestCase):
    WINDOW = (1_000, 2_000)

    def test_operations_of_the_app_inside_the_window_are_kept(self):
        got = analyze.filter_operation_events(
            [{"name": "task:inference", "ts": 1_100, "dur": 50, "pid": 123}],
            self.WINDOW, [123])
        self.assertEqual(got["kinds"], {"inference": [0.00005]})
        self.assertEqual(got["total_operations"], 1)

    def test_operations_of_another_process_are_dropped(self):
        got = analyze.filter_operation_events(
            [{"name": "task:inference", "ts": 1_100, "dur": 50, "pid": 999}],
            self.WINDOW, [123])
        self.assertEqual(got["kinds"], {})
        self.assertEqual(got["rejected"]["other_process"], 1)

    def test_operations_outside_the_window_are_dropped(self):
        got = analyze.filter_operation_events(
            [{"name": "task:inference", "ts": 500, "dur": 50, "pid": 123},
             {"name": "task:inference", "ts": 1_950, "dur": 100, "pid": 123}],
            self.WINDOW, [123])
        self.assertEqual(got["kinds"], {})
        self.assertEqual(got["rejected"]["outside_window"], 2)

    def test_a_slice_without_a_known_process_is_not_attributed(self):
        got = analyze.filter_operation_events(
            [{"name": "task:inference", "ts": 1_100, "dur": 50, "pid": None}],
            self.WINDOW, [123])
        self.assertEqual(got["kinds"], {})
        self.assertEqual(got["rejected"]["unknown_process"], 1)

    def test_without_a_window_nothing_is_counted(self):
        got = analyze.filter_operation_events(
            [{"name": "task:inference", "ts": 1_100, "dur": 50, "pid": 123}], None, [123])
        self.assertEqual(got["total_operations"], 0)
        self.assertIn("window", got["reason"])


class Latency(unittest.TestCase):
    def test_kinds_are_never_pooled(self):
        events = ([("task:inference", 2_000_000)] * 120
                  + [("task:startup", 900_000_000)] * 5)
        metrics = analyze.latency_metrics(analyze.latency_by_kind(events))
        kinds = metrics["kinds"]
        self.assertEqual(kinds["inference"]["n"], 120)
        self.assertAlmostEqual(kinds["inference"]["p50_ms"], 2.0)
        self.assertNotIn("p99_ms", kinds["startup"])
        self.assertFalse(kinds["startup"]["available"])
        self.assertEqual(kinds["startup"]["n"], 5)

    def test_fewer_than_a_hundred_operations_publishes_no_tail(self):
        metrics = analyze.latency_metrics({"inference": [1.0] * 99})
        self.assertFalse(metrics["kinds"]["inference"]["available"])
        self.assertIn("100", metrics["kinds"]["inference"]["reason"])

    def test_exactly_a_hundred_operations_publishes_percentiles(self):
        metrics = analyze.latency_metrics({"inference": [float(v) for v in range(1, 101)]})
        self.assertTrue(metrics["kinds"]["inference"]["available"])
        self.assertAlmostEqual(metrics["kinds"]["inference"]["p99_ms"], 99.01, places=6)

    def test_small_kinds_still_count_as_operations(self):
        """The denominator is not limited to the kinds that publish percentiles."""
        metrics = analyze.latency_metrics({"inference": [1.0] * 120,
                                           "startup": [2.0] * 5})
        self.assertEqual(metrics["total_operations"], 125)
        self.assertEqual(metrics["operations_with_percentiles"], 120)

    def test_slices_without_the_task_prefix_are_not_operations(self):
        self.assertEqual(analyze.latency_by_kind([("am_activity_launch", 5)]), {})


class Window(unittest.TestCase):
    def _run(self, **kw):
        run = {"work_start_boot_ns": 1_000, "work_end_boot_ns": 2_000,
               "clock_sync": {"reliable": True}}
        run.update(kw)
        return run

    def test_a_reliable_fit_gives_the_window(self):
        self.assertEqual(analyze.window_from_run(self._run()), (1_000, 2_000))

    def test_an_unreliable_fit_gives_no_window(self):
        run = self._run(clock_sync={"reliable": False, "reason": "clocks not linear"})
        self.assertIsNone(analyze.window_from_run(run))
        self.assertIn("clocks not linear", analyze.window_reason(run))

    def test_missing_endpoints_give_no_window(self):
        self.assertIsNone(analyze.window_from_run(self._run(work_end_boot_ns=None)))

    def test_a_window_without_energy_is_never_taken_from_the_whole_trace(self):
        run = self._run(work_start_boot_ns=None, work_end_boot_ns=None,
                        clock_sync={"reliable": False, "reason": "no pairs"})
        m = analyze.metrics_from_samples(_samples(), {}, run, {
            "energy": {"available": True, "total_uj": 1_000_000.0,
                       "per_rail_uj": {"CPU_BIG": 1_000_000.0}, "excluded": {},
                       "windowed": False},
            "latency_s": {"inference": [1.0] * 120}})
        self.assertFalse(m["energy_per_operation"]["available"])
        self.assertFalse(m["energy_per_operation"]["windowed"])


def _samples(n=150, phase="workload"):
    return [{"phase": phase, "ts_mono": float(i),
             "proc_stat": "cpu  10 0 10 80 0 0 0 0 0 0\ncpu0 10 0 10 80 0 0 0 0 0 0\n",
             "pss_kb": 1000 + i, "rss_kb": 2000 + i, "temp_c": 30 + i / 100,
             "pid": 123, "pids": [123], "proc_cpu_ticks": 100 + 10 * i}
            for i in range(n)]


class Metrics(unittest.TestCase):
    def _run(self, **kw):
        run = {"clock_ticks": 100, "work_s": 10.0, "interval_s": 1.0}
        run.update(kw)
        return run

    def test_a_full_run_declares_every_magnitude(self):
        trace = {"latency_s": {"inference": [40.0 + (i % 5) for i in range(120)]},
                 "energy": {"available": True, "total_uj": 4_000_000.0,
                            "per_rail_uj": {"CPU_BIG": 4_000_000.0}, "excluded": {},
                            "windowed": True, "window_ns": [1, 2]}}
        m = analyze.metrics_from_samples(_samples(), {}, self._run(), trace)
        self.assertTrue(m["memory"]["available"])
        self.assertEqual(m["memory"]["pss_kb"]["max"], 1149)
        self.assertTrue(m["latency_operation"]["kinds"]["inference"]["available"])
        self.assertAlmostEqual(m["energy_per_operation"]["value_uj"],
                               4_000_000.0 / 120)

    def test_baseline_and_post_do_not_change_the_load_metrics(self):
        samples = (_samples(10)
                   + [{"phase": "baseline", "ts_mono": -1.0, "pss_kb": 10_000,
                       "rss_kb": 20_000, "temp_c": 99.0,
                       "proc_stat": "cpu0 0 0 0 0 0 0 0 0\n"},
                      {"phase": "post", "ts_mono": 99.0, "pss_kb": 12_000,
                       "rss_kb": 22_000, "temp_c": 98.0,
                       "proc_stat": "cpu0 9 9 9 9 9 9 9 9\n"}])
        m = analyze.metrics_from_samples(samples, {}, self._run(), {})
        self.assertEqual(m["memory"]["pss_kb"]["max"], 1009)
        self.assertEqual(m["temperature"]["max_c"], 30.09)
        self.assertEqual(m["sampling"]["baseline"], 1)
        self.assertEqual(m["sampling"]["post"], 1)

    def test_unlabelled_samples_are_excluded_and_declared(self):
        samples = [{"ts_mono": 0.0, "pss_kb": 10}]
        m = analyze.metrics_from_samples(samples, {}, self._run(), {})
        self.assertFalse(m["memory"]["available"])
        self.assertIn("no phase", m["sampling"]["reason"])

    def test_without_odpm_the_energy_is_unavailable_with_a_reason(self):
        trace = {"latency_s": {"inference": [1.0] * 120},
                 "energy": {"available": False, "reason": "no rails"}}
        m = analyze.metrics_from_samples(_samples(), {}, self._run(), trace)
        energy = m["energy_per_operation"]
        self.assertFalse(energy["available"])
        self.assertIsNone(energy["value_uj"])
        self.assertEqual(energy["reason"], "no rails")

    def test_a_measured_zero_energy_is_not_called_unknown_operations(self):
        trace = {"latency_s": {"inference": [1.0] * 120},
                 "energy": {"available": True, "total_uj": 0.0,
                            "per_rail_uj": {"CPU_BIG": 0.0}, "excluded": {},
                            "windowed": True, "window_ns": [1, 2]}}
        m = analyze.metrics_from_samples(_samples(), {}, self._run(), trace)
        energy = m["energy_per_operation"]
        self.assertTrue(energy["available"])
        self.assertEqual(energy["value_uj"], 0.0)
        self.assertIsNone(energy["reason"])

    def test_no_markers_means_no_latency_and_no_per_operation_energy(self):
        trace = {"latency_s": {},
                 "latency_reason": "no task slices",
                 "energy": {"available": True, "total_uj": 900.0,
                            "per_rail_uj": {"CPU_BIG": 900.0}, "excluded": {},
                            "windowed": True, "window_ns": [1, 2]}}
        m = analyze.metrics_from_samples(_samples(), {}, self._run(), trace)
        self.assertFalse(m["latency_operation"]["available"])
        self.assertFalse(m["energy_per_operation"]["available"])
        self.assertIn("operation", m["energy_per_operation"]["reason"])

    def test_small_kinds_enter_the_energy_denominator(self):
        trace = {"latency_s": {"inference": [1.0] * 120, "decision": [2.0] * 5},
                 "energy": {"available": True, "total_uj": 1_250.0,
                            "per_rail_uj": {"CPU_BIG": 1_250.0}, "excluded": {},
                            "windowed": True, "window_ns": [1, 2]}}
        m = analyze.metrics_from_samples(_samples(), {}, self._run(), trace)
        self.assertEqual(m["energy_per_operation"]["operations"], 125)
        self.assertEqual(m["energy_per_operation"]["operations_with_percentiles"], 120)
        self.assertAlmostEqual(m["energy_per_operation"]["value_uj"], 10.0)

    def test_missing_memory_samples_are_declared_not_zeroed(self):
        m = analyze.metrics_from_samples([{"phase": "workload", "ts_mono": 0.0}],
                                         {}, self._run(), {})
        self.assertFalse(m["memory"]["available"])
        self.assertIsNone(m["memory"]["pss_kb"]["max"])

    def test_pss_without_rss_reports_why_rss_is_missing(self):
        samples = [{"phase": "workload", "ts_mono": float(i), "pss_kb": 900 + i}
                   for i in range(10)]
        m = analyze.metrics_from_samples(samples, {}, self._run(), {})
        self.assertIsNone(m["memory"]["rss_kb"]["max"])
        self.assertIn("unknown", m["memory"]["rss_reason"])

    def test_process_cpu_is_scoped_to_the_process(self):
        samples = [{"phase": "workload", "ts_mono": float(i), "pid": 123,
                    "pids": [123], "proc_cpu_ticks": 100 + 50 * i}
                   for i in range(11)]
        m = analyze.metrics_from_samples(samples, {}, self._run(), {})
        self.assertAlmostEqual(m["cpu_process"]["cpu_s"], 500 / 100)
        self.assertAlmostEqual(m["cpu_process"]["cores"], 0.5)
        self.assertEqual(m["cpu_process"]["scope"], "the application process only")

    def test_device_cpu_needs_two_stat_samples(self):
        m = analyze.metrics_from_samples([{"phase": "workload", "ts_mono": 0.0}],
                                         {}, self._run(), {})
        self.assertFalse(m["cpu_device"]["available"])

    def test_device_cpu_without_tick_rate_is_declared_unavailable(self):
        m = analyze.metrics_from_samples(_samples(), {}, {"work_s": 1.0}, {})
        self.assertFalse(m["cpu_device"]["available"])
        self.assertIn("CLK_TCK", m["cpu_device"]["reason"])


class WindowContainment(unittest.TestCase):
    """A window that merely overlaps the trace is not a window inside it."""

    BOUNDS = (1_000, 10_000)

    def test_a_window_inside_the_trace_is_accepted(self):
        self.assertEqual(analyze.validate_window((2_000, 9_000), self.BOUNDS),
                         ((2_000, 9_000), None))

    def test_a_window_that_starts_before_the_trace_is_refused(self):
        got, why = analyze.validate_window((500, 9_000), self.BOUNDS)
        self.assertIsNone(got)
        self.assertIn("not contained in the trace", why)

    def test_a_window_that_ends_after_the_trace_is_refused(self):
        got, why = analyze.validate_window((2_000, 10_500), self.BOUNDS)
        self.assertIsNone(got)
        self.assertIn("not contained", why)

    def test_a_window_completely_outside_the_trace_is_refused(self):
        got, why = analyze.validate_window((20_000, 30_000), self.BOUNDS)
        self.assertIsNone(got)
        self.assertIn("not contained", why)

    def test_an_empty_or_inverted_window_is_refused(self):
        for window in ((5_000, 5_000), (9_000, 2_000)):
            got, why = analyze.validate_window(window, self.BOUNDS)
            self.assertIsNone(got)
            self.assertIn("empty or inverted", why)

    def test_unreadable_bounds_do_not_validate_anything(self):
        got, why = analyze.validate_window((2_000, 9_000), None)
        self.assertIsNone(got)
        self.assertIn("could not be read", why)

    def test_the_bounds_may_touch_the_window_exactly(self):
        self.assertEqual(analyze.validate_window((1_000, 10_000), self.BOUNDS),
                         ((1_000, 10_000), None))


class RailCoverage(unittest.TestCase):
    """A rail figure is published only when it covers the window it claims."""

    WINDOW = (1_000, 5_000)

    def test_a_gap_in_the_series_withholds_the_total(self):
        rows = [("CPU_BIG", 0, 1_000, 0, 100),          # ends where the window opens
                ("CPU_BIG", 2_000, 3_000, 150, 300)]   # starts 1000 ns late
        got = analyze.energy_from_rail_counters(rows, self.WINDOW)
        self.assertFalse(got["available"])
        self.assertEqual(got["coverage"]["uncovered_ns"]["CPU_BIG"], 1_000.0)
        self.assertNotIn("total_uj", got)
        self.assertIn("lower bound", got["reason"])

    def test_duplicate_timestamps_invalidate_the_rail(self):
        got = analyze.energy_from_rail_counters(
            [("CPU_BIG", 1_000, 2_000, 0, 100), ("CPU_BIG", 1_000, 2_000, 100, 200)],
            self.WINDOW)
        self.assertFalse(got["available"])
        self.assertIn("duplicate", got["excluded"]["CPU_BIG"])

    def test_overlapping_intervals_invalidate_the_rail(self):
        got = analyze.energy_from_rail_counters(
            [("CPU_BIG", 1_000, 3_000, 0, 100), ("CPU_BIG", 3_000, 2_000, 100, 300)],
            self.WINDOW)
        self.assertFalse(got["available"])
        self.assertIn("overlap", got["excluded"]["CPU_BIG"])

    def test_a_zero_or_negative_duration_invalidates_the_rail(self):
        for duration in (0, -5):
            got = analyze.energy_from_rail_counters(
                [("CPU_BIG", 1_000, duration, 0, 100)], self.WINDOW)
            self.assertFalse(got["available"])
            self.assertIn("duration", got["excluded"]["CPU_BIG"])

    def test_a_rail_that_starts_late_is_not_filled_with_zero(self):
        rows = [("CPU_BIG", 0, 5_000, 0, 500),
                ("CPU_LITTLE", 2_000, 3_000, 0, 200)]   # misses 1000..2000
        got = analyze.energy_from_rail_counters(rows, self.WINDOW)
        self.assertFalse(got["available"])
        # CPU_BIG is clipped to the window: 500 uJ over 5000 ns is 400 uJ for 4000 ns.
        self.assertEqual(got["per_rail_uj"], {"CPU_BIG": 400.0, "CPU_LITTLE": 200.0})
        self.assertEqual(got["coverage"]["uncovered_ns"]["CPU_LITTLE"], 1_000.0)
        self.assertNotIn("total_uj", got)

    def test_non_finite_counters_are_never_published(self):
        """NaN compares false everywhere, so it used to pass every range check."""
        for bad in (float("nan"), float("inf"), float("-inf")):
            with self.subTest(bad=bad):
                got = analyze.energy_from_rail_counters(
                    [("CPU_BIG", 1_000, 4_000, 0, bad)], self.WINDOW)
                self.assertFalse(got["available"])
                self.assertNotIn("total_uj", got)
                self.assertIn("non-finite", got["excluded"]["CPU_BIG"])
                self.assertIsNone(got["per_rail_uj"].get("CPU_BIG"))

    def test_non_finite_timestamps_and_durations_are_refused(self):
        for row in (("CPU_BIG", float("nan"), 4_000, 0, 100),
                    ("CPU_BIG", 1_000, float("inf"), 0, 100),
                    ("CPU_BIG", 1_000, 4_000, float("nan"), 100)):
            with self.subTest(row=row):
                got = analyze.energy_from_rail_counters([row], self.WINDOW)
                self.assertFalse(got["available"])
                self.assertIn("non-finite", got["excluded"]["CPU_BIG"])

    def test_a_non_finite_or_inverted_window_publishes_nothing(self):
        for window in ((float("nan"), 5_000), (1_000, float("inf")), (5_000, 1_000)):
            with self.subTest(window=window):
                got = analyze.energy_from_rail_counters(
                    [("CPU_BIG", 1_000, 4_000, 0, 400)], window)
                self.assertFalse(got["available"])
                self.assertNotIn("total_uj", got)
                self.assertIn("finite, positive interval", got["reason"])

    def test_energy_inside_the_window_is_separated_from_prorated_energy(self):
        rows = [("CPU_BIG", 0, 2_000, 0, 200),        # 1000..2000 is prorated: 100 uJ
                ("CPU_BIG", 2_000, 3_000, 200, 500)]  # inside the window: 300 uJ
        got = analyze.energy_from_rail_counters(rows, self.WINDOW)
        detail = got["rails"]["CPU_BIG"]
        self.assertEqual(detail["energy_observed_uj"], 300.0)
        self.assertEqual(detail["energy_prorated_uj"], 100.0)
        self.assertEqual(detail["energy_uj"], 400.0)
        self.assertTrue(got["available"])
        self.assertEqual(got["total_observed_uj"], 300.0)
        self.assertEqual(got["total_prorated_uj"], 100.0)

    def test_the_prorating_assumption_is_declared(self):
        got = analyze.energy_from_rail_counters(
            [("CPU_BIG", 1_000, 4_000, 0, 400)], self.WINDOW)
        prorating = got["prorating"]
        self.assertIn("uniform", prorating["assumption"])
        self.assertIn("estimate, not a measurement", prorating["not_claimed"])
        self.assertEqual(set(prorating["terms"]),
                         {"observed_uj", "prorated_uj", "unavailable"})

    def test_a_missing_rail_value_excludes_that_rail(self):
        got = analyze.energy_from_rail_counters(
            [("CPU_BIG", 0, 5_000, 0, 500), ("CPU_LITTLE", 1_000, 4_000, None, 200)],
            self.WINDOW)
        self.assertFalse(got["available"])
        self.assertIn("CPU_LITTLE", got["excluded"])

    def test_every_rail_covering_the_window_publishes_the_clipped_total(self):
        rows = [("CPU_BIG", 0, 2_500, 0, 250), ("CPU_BIG", 2_500, 2_500, 250, 500),
                ("CPU_LITTLE", 1_000, 4_000, 0, 200)]
        got = analyze.energy_from_rail_counters(rows, self.WINDOW)
        self.assertTrue(got["available"])
        # CPU_BIG contributes 250*(1500/2500) + 250 = 400 uJ; CPU_LITTLE 200 uJ.
        self.assertAlmostEqual(got["total_uj"], 600.0)
        self.assertTrue(got["coverage"]["complete"])
        self.assertEqual(got["coverage"]["uncovered_ns"], {"CPU_BIG": 0,
                                                            "CPU_LITTLE": 0})

    def test_the_subsystem_scope_is_declared(self):
        got = analyze.energy_from_rail_counters([("CPU_BIG", 0, 10, 0, 10)])
        self.assertIn("not the energy attributable", got["scope"])


class ProcessIdentity(unittest.TestCase):
    """A pid is not an identity; the trace-local instance is."""

    WINDOW = (0, 10_000)
    START = 0
    END = 10_000

    def event(self, ts=1_000, dur=100, pid=123, upid=7, start=START, end=END,
              name="task:inference"):
        return {"name": name, "ts": ts, "dur": dur, "pid": pid, "upid": upid,
                "proc_start_ts": start, "proc_end_ts": end}

    def test_a_normal_single_instance_is_attributed(self):
        got = analyze.filter_operation_events([self.event()], self.WINDOW, [123])
        self.assertEqual(got["total_operations"], 1)
        self.assertEqual(got["identity"]["method"], "pid+upid")
        self.assertTrue(got["identity"]["reliable"])

    def test_a_reused_pid_is_not_an_identity(self):
        events = [self.event(upid=7, end=5_000),
                  self.event(ts=5_000, upid=8, start=5_000)]
        got = analyze.filter_operation_events(events, self.WINDOW, [123])
        self.assertEqual(got["total_operations"], 0)
        self.assertEqual(got["rejected"]["pid_reused"], 2)
        self.assertEqual(got["identity"]["reused_pids"], [123])
        self.assertFalse(got["identity"]["reliable"])
        self.assertIn("reused pid", got["identity"]["declarations"][0])

    def test_a_restart_inside_the_window_is_declared(self):
        got = analyze.filter_operation_events(
            [self.event(upid=8, start=4_000)], self.WINDOW, [123])
        self.assertEqual(got["total_operations"], 1)
        self.assertEqual(got["identity"]["restarted_pids"], [123])
        self.assertFalse(got["identity"]["reliable"])
        self.assertIn("started at 4000", got["identity"]["declarations"][0])

    def test_a_process_that_disappears_is_declared(self):
        got = analyze.filter_operation_events(
            [self.event(upid=7, end=6_000)], self.WINDOW, [123])
        self.assertEqual(got["total_operations"], 1)
        self.assertEqual(got["identity"]["disappeared_pids"], [123])
        self.assertFalse(got["identity"]["reliable"])
        self.assertIn("ended at 6000", got["identity"]["declarations"][0])

    def test_a_new_pid_of_the_package_is_attributable_but_declared(self):
        events = [self.event(upid=7, end=3_000),
                  self.event(ts=5_000, pid=124, upid=9, start=4_000)]
        got = analyze.filter_operation_events(events, self.WINDOW, [123, 124])
        self.assertEqual(got["total_operations"], 2)
        self.assertEqual(got["identity"]["reused_pids"], [])
        self.assertFalse(got["identity"]["reliable"])
        self.assertEqual(len(got["identity"]["declarations"]), 2)

    def test_a_slice_of_another_process_in_the_same_window_is_excluded(self):
        got = analyze.filter_operation_events(
            [self.event(pid=999, upid=42), self.event()], self.WINDOW, [123])
        self.assertEqual(got["total_operations"], 1)
        self.assertEqual(got["rejected"]["other_process"], 1)
        self.assertTrue(got["identity"]["reliable"])

    def test_an_event_without_an_instance_is_declared_pid_only(self):
        got = analyze.filter_operation_events(
            [self.event(upid=None, start=None, end=None)], self.WINDOW, [123])
        self.assertEqual(got["total_operations"], 1)
        self.assertEqual(got["identity"]["method"], "pid_only")
        self.assertFalse(got["identity"]["reliable"])
        self.assertIn("upid", got["identity"]["declarations"][0])

    def test_an_event_with_no_process_at_all_is_not_attributed(self):
        got = analyze.filter_operation_events(
            [self.event(pid=None, upid=None)], self.WINDOW, [123])
        self.assertEqual(got["total_operations"], 0)
        self.assertEqual(got["rejected"]["unknown_process"], 1)

    def test_an_unreliable_identity_withholds_the_per_operation_energy(self):
        """The denominator is only a denominator if the attribution holds."""
        energy = {"available": True, "windowed": True, "total_uj": 1_000.0,
                  "per_rail_uj": {"CPU_BIG": 1_000.0}, "excluded": {},
                  "window_ns": [1, 2]}
        metrics = analyze.metrics_from_samples(_samples(), {}, {}, {
            "latency_s": {"inference": [1.0] * 120},
            "latency_identity": {"reliable": False, "reason": "pid 123 was reused"},
            "energy": energy})
        got = metrics["energy_per_operation"]
        self.assertEqual(got["total_uj"], 1_000.0)
        self.assertIsNone(got["value_uj"])
        self.assertFalse(got["available"])
        self.assertIn("reused", got["reason"])


if __name__ == "__main__":
    unittest.main()
