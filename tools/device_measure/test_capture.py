"""Integration tests of the capture flow with a simulated device.

No phone, no `adb`, no CI secrets: the transport and the workload process are
fakes, and the clock is driven by the test, so a two-minute capture is a loop of
a few dozen iterations.  These tests exercise the **flow** -- concurrency,
timeout, rejection, trace lifecycle, missing readings -- not only the parsers.

Run with: ``python -m unittest discover -s tools/device_measure``
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import capture  # noqa: E402

PROC_STAT = ("cpu  100 0 100 800 0 0 0 0 0 0\n"
             "cpu0 50 0 50 400 0 0 0 0 0 0\n"
             "cpu1 50 0 50 400 0 0 0 0 0 0\n")
PROC_STAT_LATER = ("cpu  160 0 160 860 0 0 0 0 0 0\n"
                   "cpu0 80 0 80 430 0 0 0 0 0 0\n"
                   "cpu1 80 0 80 430 0 0 0 0 0 0\n")
MEMINFO = ("TOTAL PSS:   183456            TOTAL RSS:   402188\n")
PROC_PID_STAT = ("123 (app) S 1 1 1 0 -1 4194560 0 0 0 0 "
                 "200 100 0 0 20 0 8 0 100 0 0\n")


class Clock:
    """A monotonic clock the test advances explicitly."""

    def __init__(self) -> None:
        self.t = 0.0

    def now(self) -> float:
        return self.t

    def sleep(self, seconds: float) -> None:
        self.t += max(0.0, seconds)


class FakeWorkload:
    """A process that finishes when the fake clock reaches its duration."""

    def __init__(self, clock: Clock, duration: float, exit_code: int = 0) -> None:
        self.clock = clock
        self.duration = duration
        self.exit_code = exit_code
        self.started = clock.now()
        self.terminated = False
        self.killed = False

    def poll(self):
        if self.terminated or self.killed:
            return self.exit_code
        if self.clock.now() - self.started >= self.duration:
            return self.exit_code
        return None

    def terminate(self) -> None:
        self.terminated = True
        self.exit_code = 143

    def kill(self) -> None:
        self.killed = True
        self.exit_code = 137

    def wait(self, timeout=None) -> int:
        return self.exit_code

    @property
    def returncode(self):
        return self.exit_code

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class FakeDevice:
    """A transport whose answers the test configures."""

    def __init__(self, clock: Clock, workload_s: float = 3.0, exit_code: int = 0,
                 odpm: bool = True, meminfo: str = MEMINFO,
                 process_present: bool = True, trace_bytes: int = 2048,
                 pulled_bytes: int = None, tick_rate: str = "100",
                 proc_stat: str = PROC_STAT) -> None:
        self.clock = clock
        self.workload_s = workload_s
        self.exit_code = exit_code
        self.odpm = odpm
        self.meminfo = meminfo
        self.process_present = process_present
        self.trace_bytes = trace_bytes
        self.pulled_bytes = trace_bytes if pulled_bytes is None else pulled_bytes
        self.tick_rate = tick_rate
        self.proc_stat = proc_stat
        self.perfetto_running = False
        self.commands = []
        self.workload = None
        self.stat_reads = 0

    # -- transport API -----------------------------------------------------
    def shell(self, command: str, check: bool = True, timeout=None) -> str:
        self.commands.append(command)
        if command.startswith("getprop ro.product.model"):
            return "Pixel Test\n"
        if command.startswith("getprop ro.soc.model"):
            return "tensor-test\n"
        if command.startswith("getprop ro.board.platform"):
            return "tensor\n"
        if command.startswith("getprop"):
            return "value\n"
        if command == "getconf CLK_TCK":
            return self.tick_rate + "\n" if self.tick_rate else ""
        if command == "nproc":
            return "8\n"
        if command == "cat /proc/meminfo":
            return "MemTotal:        8000000 kB\n"
        if command == "service list":
            return "power.stats: [android.hardware.power.stats.IPowerStats]\n" if self.odpm else ""
        if command == "ls /sys/class/thermal":
            return "cooling_device0 thermal_zone0\n"
        if command.endswith("/type"):
            return "cpu-0-0\n"
        if command.endswith("/temp"):
            return "42000\n"
        if "scaling_governor" in command:
            return "schedutil\n"
        if command == "pidof perfetto":
            return "4242\n" if self.perfetto_running else ""
        if command.startswith("nohup"):
            self.perfetto_running = True
            return "started\n"
        if command.startswith("kill -INT"):
            self.perfetto_running = False
            return ""
        if command.startswith("stat -c %s"):
            return f"{self.trace_bytes}\n"
        if command.startswith("dumpsys meminfo"):
            return self.meminfo
        if command == "cat /proc/stat":
            # Monotonic counters: each reading adds a fixed number of ticks, so a
            # backwards step can only come from the analyser, not from the fake.
            self.stat_reads += 1
            step = 60 * self.stat_reads
            return (f"cpu  {100 + step} 0 {100 + step} {800 + step} 0 0 0 0 0 0\n"
                    f"cpu0 {50 + step // 2} 0 {50 + step // 2} {400 + step // 2} 0 0 0 0 0 0\n"
                    f"cpu1 {50 + step // 2} 0 {50 + step // 2} {400 + step // 2} 0 0 0 0 0 0\n")
        if command.startswith("pidof"):
            return "123\n" if self.process_present else ""
        if command.startswith("cat /proc/123/stat"):
            return PROC_PID_STAT
        if command.startswith("cp "):
            return ""
        return ""

    def push(self, local: str, remote: str) -> None:
        self.commands.append(f"push {local} {remote}")

    def pull(self, remote: str, local: str) -> None:
        self.commands.append(f"pull {remote} {local}")
        with open(local, "wb") as fh:
            fh.write(b"x" * self.pulled_bytes)

    def popen_shell(self, command: str, stdout_path: str, stderr_path: str):
        self.commands.append(f"workload {command}")
        self.workload = FakeWorkload(self.clock, self.workload_s, self.exit_code)
        return self.workload

    def shell_calls(self, prefix: str):
        return [c for c in self.commands if c.startswith(prefix)]


def make_args(tmp: str, **kw) -> argparse.Namespace:
    base = dict(serial="TESTSERIAL0001", label="unit", package="com.example.app",
                workload="am instrument -w test", duration=10.0, interval=1.0,
                warmup=False, out=os.path.join(tmp, "run"))
    base.update(kw)
    return argparse.Namespace(**base)


class CaptureFlow(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="device-measure-")
        self.clock = Clock()

    def run_capture(self, device: FakeDevice, **kw) -> int:
        args = make_args(self.tmp, **kw)
        return capture.capture(args, transport=device, clock=self.clock.now,
                               sleep=self.clock.sleep)

    def read(self, name: str):
        with open(os.path.join(self.tmp, "run", name), encoding="utf-8") as fh:
            return json.load(fh)

    def test_a_short_workload_does_not_sample_an_idle_period(self):
        device = FakeDevice(self.clock, workload_s=0.5)
        self.assertEqual(self.run_capture(device), 0)
        run = self.read("run.json")
        self.assertFalse(run["timeout"])
        self.assertIsNone(run["rejected"])
        self.assertLess(run["work_s"], 1.5)
        self.assertLessEqual(run["sample_span_s"], run["work_s"])

    def test_sampling_happens_while_the_workload_runs(self):
        device = FakeDevice(self.clock, workload_s=4.0)
        self.assertEqual(self.run_capture(device), 0)
        run = self.read("run.json")
        self.assertGreaterEqual(run["samples"], 3)
        with open(os.path.join(self.tmp, "run", "samples.jsonl"), encoding="utf-8") as fh:
            rows = [json.loads(line) for line in fh]
        # Initial + final sample bracket the window; the periodic ones are inside it.
        inside = [r for r in rows if run["work_start_mono"] <= r["ts_mono"] <= run["work_end_mono"]]
        self.assertGreaterEqual(len(inside), 2)
        for row in inside:
            self.assertLessEqual(row["ts_mono"], run["work_end_mono"])

    def test_a_workload_that_exceeds_the_limit_is_interrupted_and_rejected(self):
        device = FakeDevice(self.clock, workload_s=60.0)
        self.assertEqual(self.run_capture(device, duration=2.0), 1)
        run = self.read("run.json")
        self.assertTrue(run["timeout"])
        self.assertIn("maximum duration", run["rejected"])
        self.assertTrue(device.workload.terminated)

    def test_a_non_zero_exit_is_rejected(self):
        device = FakeDevice(self.clock, workload_s=1.0, exit_code=3)
        self.assertEqual(self.run_capture(device), 1)
        self.assertIn("status 3", self.read("run.json")["rejected"])

    def test_the_trace_is_started_once_and_stopped_by_pid(self):
        device = FakeDevice(self.clock, workload_s=1.0)
        self.run_capture(device)
        starts = [c for c in device.commands if c.startswith("nohup")]
        self.assertEqual(len(starts), 1)
        kills = device.shell_calls("kill -INT")
        self.assertEqual(kills, ["kill -INT 4242"])
        self.assertFalse([c for c in device.commands if "pkill" in c])
        self.assertGreater(self.read("run.json")["trace_bytes"], 0)

    def test_an_existing_recorder_is_refused_instead_of_adopted(self):
        device = FakeDevice(self.clock)
        device.perfetto_running = True
        with self.assertRaises(RuntimeError):
            self.run_capture(device)

    def test_an_empty_trace_is_an_error(self):
        device = FakeDevice(self.clock, trace_bytes=0)
        with self.assertRaises(RuntimeError):
            self.run_capture(device)

    def test_a_truncated_trace_is_an_error(self):
        device = FakeDevice(self.clock, trace_bytes=4096, pulled_bytes=100)
        with self.assertRaises(RuntimeError):
            self.run_capture(device)

    def test_warmup_is_recorded_and_discarded(self):
        device = FakeDevice(self.clock, workload_s=1.0)
        self.assertEqual(self.run_capture(device, warmup=True), 0)
        run = self.read("run.json")
        self.assertTrue(run["warmup"])
        self.assertIsNotNone(run["warmup_s"])
        # The warm-up is a blocking shell call; the measured workload is the popen.
        self.assertEqual(len(device.shell_calls("workload")), 1)
        self.assertEqual(len([c for c in device.commands if c == "am instrument -w test"]), 1)

    def test_without_warmup_the_record_says_so(self):
        device = FakeDevice(self.clock, workload_s=1.0)
        self.run_capture(device)
        self.assertFalse(self.read("run.json")["warmup"])
        self.assertIsNone(self.read("run.json")["warmup_s"])

    def test_a_disappearing_process_leaves_process_cpu_unknown(self):
        device = FakeDevice(self.clock, workload_s=2.0, process_present=False)
        self.run_capture(device)
        device.pull = lambda remote, local: open(local, "wb").write(b"x" * 10)
        import analyze
        metrics = analyze.metrics_from_samples(
            analyze.read_samples(os.path.join(self.tmp, "run", "samples.jsonl")),
            self.read("device.json"), self.read("run.json"), {})
        self.assertFalse(metrics["cpu_process"]["available"])
        self.assertIn("not observed", metrics["cpu_process"]["reason"])

    def test_missing_tick_rate_is_not_replaced_by_a_constant(self):
        device = FakeDevice(self.clock, workload_s=1.0, tick_rate="")
        self.run_capture(device)
        self.assertIsNone(self.read("device.json")["clock_ticks"])

    def test_dumpsys_without_pss_is_not_a_memory_measurement(self):
        device = FakeDevice(self.clock, workload_s=2.0, meminfo="No process found\n")
        self.run_capture(device)
        import analyze
        metrics = analyze.metrics_from_samples(
            analyze.read_samples(os.path.join(self.tmp, "run", "samples.jsonl")),
            self.read("device.json"), self.read("run.json"), {})
        self.assertFalse(metrics["memory"]["available"])
        self.assertIsNone(metrics["memory"]["pss_kb"]["max"])


class Drivers(unittest.TestCase):
    def test_parser_defaults_are_the_documented_ones(self):
        parser = capture.build_parser()
        args = parser.parse_args(["--serial", "s", "--label", "l", "--package", "p",
                                  "--workload", "w", "--out", "o"])
        self.assertEqual(args.duration, 120.0)
        self.assertEqual(args.interval, 1.0)
        self.assertFalse(args.warmup)


if __name__ == "__main__":
    unittest.main()
