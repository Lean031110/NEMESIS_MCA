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

    def test_a_counter_reset_is_refused(self):
        with self.assertRaises(ValueError):
            analyze.energy_from_rail_counters([("CPU_BIG", 0, 10, 5000, 1000)])

    def test_energy_is_clipped_to_the_workload_window(self):
        # One counter interval of 10 s, the workload covers the second half.
        got = analyze.energy_from_rail_counters([("CPU_BIG", 0, 10_000, 0, 10_000)],
                                                (5_000, 10_000))
        self.assertAlmostEqual(got["per_rail_uj"]["CPU_BIG"], 5_000.0)

    def test_an_interval_outside_the_window_contributes_nothing(self):
        got = analyze.energy_from_rail_counters([("CPU_BIG", 0, 1000, 0, 900)],
                                                (5000, 9000))
        self.assertIsNone(got)

    def test_a_row_without_counters_is_excluded_with_a_reason(self):
        got = analyze.energy_from_rail_counters([("CPU_BIG", 0, 10, None, 5000)])
        self.assertFalse(got["available"])
        self.assertIn("CPU_BIG", got["excluded"])

    def test_a_measured_zero_is_available_and_zero(self):
        got = analyze.energy_from_rail_counters([("CPU_BIG", 0, 10, 5000, 5000)])
        self.assertTrue(got["available"])
        self.assertEqual(got["total_uj"], 0.0)


class Latency(unittest.TestCase):
    def test_kinds_are_never_pooled(self):
        events = ([("task:inference", 2_000_000)] * 120
                  + [("task:startup", 900_000_000)] * 5)
        grouped = analyze.latency_by_kind(events)
        metrics = analyze.latency_metrics(grouped)
        self.assertEqual(metrics["inference"]["n"], 120)
        self.assertAlmostEqual(metrics["inference"]["p50_ms"], 2.0)
        self.assertNotIn("p99_ms", metrics["startup"])
        self.assertFalse(metrics["startup"]["available"])
        self.assertEqual(metrics["startup"]["n"], 5)

    def test_fewer_than_a_hundred_operations_publishes_no_tail(self):
        metrics = analyze.latency_metrics({"inference": [1.0] * 99})
        self.assertFalse(metrics["inference"]["available"])
        self.assertIn("100", metrics["inference"]["reason"])

    def test_exactly_a_hundred_operations_publishes_percentiles(self):
        metrics = analyze.latency_metrics({"inference": [float(v) for v in range(1, 101)]})
        self.assertTrue(metrics["inference"]["available"])
        self.assertAlmostEqual(metrics["inference"]["p99_ms"], 99.01, places=6)

    def test_slices_without_the_task_prefix_are_not_operations(self):
        self.assertEqual(analyze.latency_by_kind([("am_activity_launch", 5)]), {})


def _samples(n=150):
    return [{"ts_mono": float(i), "proc_stat": f"cpu  10 0 10 80 0 0 0 0 0 0\ncpu0 10 0 10 80 0 0 0 0 0 0\n" * 1,
             "pss_kb": 1000 + i, "rss_kb": 2000 + i, "temp_c": 30 + i / 100}
            for i in range(n)]


class Metrics(unittest.TestCase):
    def _run(self, **kw):
        run = {"clock_ticks": 100, "work_s": 10.0}
        run.update(kw)
        return run

    def test_a_full_run_declares_every_magnitude(self):
        trace = {"latency_s": {"inference": [40.0 + (i % 5) for i in range(120)]},
                 "energy": {"available": True, "total_uj": 4_000_000.0,
                            "per_rail_uj": {"CPU_BIG": 4_000_000.0}, "excluded": {}}}
        m = analyze.metrics_from_samples(_samples(), {}, self._run(), trace)
        self.assertTrue(m["memory"]["available"])
        self.assertEqual(m["memory"]["pss_kb"]["max"], 1149)
        self.assertTrue(m["latency_operation"]["inference"]["available"])
        self.assertAlmostEqual(m["energy_per_operation"]["value_uj"],
                               4_000_000.0 / 120)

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
                            "per_rail_uj": {"CPU_BIG": 0.0}, "excluded": {}}}
        m = analyze.metrics_from_samples(_samples(), {}, self._run(), trace)
        energy = m["energy_per_operation"]
        self.assertTrue(energy["available"])
        self.assertEqual(energy["value_uj"], 0.0)
        self.assertIsNone(energy["reason"])

    def test_no_markers_means_no_latency_and_no_per_operation_energy(self):
        trace = {"latency_s": {},
                 "latency_reason": "no task slices",
                 "energy": {"available": True, "total_uj": 900.0,
                            "per_rail_uj": {"CPU_BIG": 900.0}, "excluded": {}}}
        m = analyze.metrics_from_samples(_samples(), {}, self._run(), trace)
        self.assertFalse(m["latency_operation"]["available"])
        self.assertFalse(m["energy_per_operation"]["available"])
        self.assertIn("operation slices", m["energy_per_operation"]["reason"])

    def test_missing_memory_samples_are_declared_not_zeroed(self):
        m = analyze.metrics_from_samples([{"ts_mono": 0.0}], {}, self._run(), {})
        self.assertFalse(m["memory"]["available"])
        self.assertIsNone(m["memory"]["pss_kb"]["max"])

    def test_pss_without_rss_reports_why_rss_is_missing(self):
        samples = [{"ts_mono": float(i), "pss_kb": 900 + i} for i in range(10)]
        m = analyze.metrics_from_samples(samples, {}, self._run(), {})
        self.assertIsNone(m["memory"]["rss_kb"]["max"])
        self.assertIn("unknown", m["memory"]["rss_reason"])

    def test_process_cpu_is_scoped_to_the_process(self):
        samples = [{"ts_mono": float(i), "proc_cpu_ticks": 100 + 50 * i}
                   for i in range(11)]
        m = analyze.metrics_from_samples(samples, {}, self._run(), {})
        self.assertAlmostEqual(m["cpu_process"]["cpu_s"], 500 / 100)
        self.assertAlmostEqual(m["cpu_process"]["cores"], 0.5)
        self.assertEqual(m["cpu_process"]["scope"], "the application process only")

    def test_device_cpu_needs_two_stat_samples(self):
        m = analyze.metrics_from_samples([{"ts_mono": 0.0}], {}, self._run(), {})
        self.assertFalse(m["cpu_device"]["available"])

    def test_device_cpu_without_tick_rate_is_declared_unavailable(self):
        m = analyze.metrics_from_samples(_samples(), {}, {"work_s": 1.0}, {})
        self.assertFalse(m["cpu_device"]["available"])
        self.assertIn("CLK_TCK", m["cpu_device"]["reason"])


if __name__ == "__main__":
    unittest.main()
