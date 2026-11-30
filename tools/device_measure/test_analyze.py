"""Pruebas del analizador, con datos sintéticos y sin teléfono.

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
        values = [10, 20, 30, 40, 50]
        q = analyze.percentiles(values, [0.5, 0.95])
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
    TEXT = (
        "Applications Memory Usage (in Kilobytes):\n"
        "** MEMINFO in pid 1234 [com.example.nemesis] **\n"
        "                   Pss  Private  Private  SwapPss     Heap     Heap     Heap\n"
        "                 Total    Dirty    Clean    Dirty     Size    Alloc     Free\n"
        "TOTAL PSS:   183456            TOTAL RSS:   402188       TOTAL SWAP PSS:     1204\n"
    )

    def test_reads_the_totals(self):
        got = analyze.parse_meminfo_total(self.TEXT)
        self.assertEqual(got, {"pss_kb": 183456, "rss_kb": 402188})

    def test_a_dump_without_totals_returns_none(self):
        self.assertIsNone(analyze.parse_meminfo_total("No process found"))

    def test_a_dump_with_only_pss_keeps_rss_at_zero(self):
        got = analyze.parse_meminfo_total("TOTAL PSS:  100 ")
        self.assertEqual(got, {"pss_kb": 100, "rss_kb": 0})


class ProcStat(unittest.TestCase):
    BEFORE = "cpu  100 0 100 800 0 0 0 0 0 0\ncpu0 50 0 50 400 0 0 0 0 0 0\ncpu1 50 0 50 400 0 0 0 0 0 0\n"
    AFTER = "cpu  150 0 150 900 0 0 0 0 0 0\ncpu0 75 0 75 450 0 0 0 0 0 0\ncpu1 75 0 75 450 0 0 0 0 0 0\n"

    def test_counts_busy_and_idle_seconds(self):
        delta = analyze.cpu_delta_seconds(analyze.parse_proc_stat(self.BEFORE),
                                          analyze.parse_proc_stat(self.AFTER))
        self.assertAlmostEqual(delta["total_s"], 2.0)
        self.assertAlmostEqual(delta["busy_s"], 1.0)
        self.assertAlmostEqual(delta["utilization"], 0.5)

    def test_a_counter_that_goes_backwards_is_refused(self):
        with self.assertRaises(ValueError):
            analyze.cpu_delta_seconds(analyze.parse_proc_stat(self.AFTER),
                                      analyze.parse_proc_stat(self.BEFORE))


class Thermal(unittest.TestCase):
    def test_millidegrees_and_degrees_are_both_read(self):
        zones = analyze.parse_thermal_zones(
            "thermal_zone0 cpu-0-0 45000\nthermal_zone1 battery 31.5\n")
        self.assertEqual([z["celsius"] for z in zones], [45.0, 31.5])

    def test_a_nonsense_temperature_is_dropped(self):
        self.assertEqual(analyze.parse_thermal_zones("thermal_zone0 cpu 999999\n"), [])


class Energy(unittest.TestCase):
    def test_energy_is_the_difference_of_a_cumulative_counter(self):
        got = analyze.energy_from_rail_rows([("CPU_BIG", 1000, 5000),
                                             ("CPU_LITTLE", 10, 20)])
        self.assertEqual(got["per_rail_uj"], {"CPU_BIG": 4000.0, "CPU_LITTLE": 10.0})
        self.assertEqual(got["total_uj"], 4010.0)

    def test_no_rows_means_no_radiografia_de_energia(self):
        self.assertIsNone(analyze.energy_from_rail_rows([]))

    def test_a_counter_reset_inside_the_window_is_refused(self):
        with self.assertRaises(ValueError):
            analyze.energy_from_rail_rows([("CPU_BIG", 5000, 1000)])


class Metrics(unittest.TestCase):
    def _samples(self, n=120):
        return [{"ts": float(i), "pss_kb": 1000 + i, "rss_kb": 2000 + i, "temp_c": 30 + i / 100,
                 "op_ms": 40.0 + (i % 5)} for i in range(n)]

    def test_a_full_run_declares_every_magnitude_measured(self):
        metrics = analyze.metrics_from_samples(self._samples(), {}, operations=120)
        self.assertTrue(metrics["memory"]["available"])
        self.assertEqual(metrics["memory"]["pss_kb"]["max"], 1119)
        self.assertEqual(metrics["latency_operation"]["n"], 120)
        self.assertTrue(metrics["temperature"]["available"])

    def test_without_odpm_the_energy_is_unavailable_with_a_reason(self):
        metrics = analyze.metrics_from_samples(self._samples(), {}, operations=120)
        energy = metrics["energy_per_operation"]
        self.assertFalse(energy["available"])
        self.assertIsNone(energy["value_uj"])
        self.assertIn("no ODPM", energy["reason"])

    def test_with_rails_the_energy_per_operation_is_measured(self):
        device = {"energy": {"total_uj": 4_000_000.0, "per_rail_uj": {"CPU_BIG": 4_000_000.0}}}
        metrics = analyze.metrics_from_samples(self._samples(), device, operations=1000)
        self.assertTrue(metrics["energy_per_operation"]["available"])
        self.assertAlmostEqual(metrics["energy_per_operation"]["value_uj"], 4000.0)

    def test_fewer_than_a_hundred_operations_publishes_no_percentile(self):
        metrics = analyze.metrics_from_samples(self._samples(60), {}, operations=60)
        latency = metrics["latency_operation"]
        self.assertFalse(latency["available"])
        self.assertIn("fewer than 100", latency["reason"])
        self.assertNotIn("p99_ms", latency)

    def test_missing_memory_samples_are_declared_not_zeroed(self):
        metrics = analyze.metrics_from_samples([{"ts": 0.0}], {}, operations=None)
        self.assertFalse(metrics["memory"]["available"])
        self.assertIsNone(metrics["memory"]["pss_kb"]["max"])
        self.assertFalse(metrics["temperature"]["available"])


if __name__ == "__main__":
    unittest.main()
