"""Integration tests of the capture flow with a simulated device.

No phone, no `adb`, no CI secrets: the transport and the workload process are
fakes, and the clock is driven by the test, so a two-minute capture is a loop of
a few dozen iterations.  These tests exercise the **flow** -- concurrency,
timeout, rejection, trace lifecycle, phase labels, missing readings -- not only the
parsers.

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

#: The device's boot clock starts here in the fake (about 5.8 days of uptime).
BOOT_BASE_S = 500_000.0


def proc_pid_stat(utime: int, stime: int = 100) -> str:
    return (f"123 (app) S 1 1 1 0 -1 4194560 0 0 0 0 "
            f"{utime} {stime} 0 0 20 0 8 0 100 0 0\n")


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


class FakeDevice:
    """A transport whose answers the test configures."""

    def __init__(self, clock: Clock, workload_s: float = 3.0, exit_code: int = 0,
                 odpm: bool = True, meminfo: str = "TOTAL PSS:   183456            "
                                                       "TOTAL RSS:   402188\n",
                 process_present: bool = True, trace_bytes: int = 2048,
                 pulled_bytes: int = None, tick_rate: str = "100",
                 multi_pid_after: int = None, remote_stuck: bool = False,
                 boot_base_s: float = BOOT_BASE_S, fail_workload_start: bool = False,
                 force_stop_works: bool = True) -> None:
        self.clock = clock
        self.workload_s = workload_s
        self.exit_code = exit_code
        self.odpm = odpm
        self.meminfo = meminfo
        self.process_present = process_present
        self.trace_bytes = trace_bytes
        self.pulled_bytes = trace_bytes if pulled_bytes is None else pulled_bytes
        self.tick_rate = tick_rate
        self.multi_pid_after = multi_pid_after
        self.remote_stuck = remote_stuck
        self.boot_base_s = boot_base_s
        self.fail_workload_start = fail_workload_start
        self.force_stop_works = force_stop_works
        self.perfetto_running = False
        self.commands = []
        self.workload = None
        self.stat_reads = 0
        self.package_pidof_calls = 0
        self.force_stopped = False
        self.trace_sizes = []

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
        if command == "cat /proc/uptime":
            return f"{self.boot_base_s + self.clock.now():.2f} 12345.67\n"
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
        if command.startswith("kill -9"):
            self.perfetto_running = False
            return ""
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
        if command.startswith("am force-stop"):
            self.force_stopped = True
            return ""
        if command.startswith("pidof"):
            self.package_pidof_calls += 1
            if self.remote_stuck:
                return "123\n"
            if not self.process_present:
                return ""
            if self.workload is not None and self.workload.poll() is not None:
                return ""  # the process ended with the workload
            if (self.multi_pid_after is not None
                    and self.package_pidof_calls > self.multi_pid_after):
                return "123 124\n"
            return "123\n"
        if command.startswith("cat /proc/123/stat"):
            return proc_pid_stat(200 + 10 * self.stat_reads)
        if command.startswith("cat /proc/124/stat"):
            return proc_pid_stat(400)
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
        if self.fail_workload_start:
            raise RuntimeError("adb: device offline")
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

    def samples(self):
        with open(os.path.join(self.tmp, "run", "samples.jsonl"), encoding="utf-8") as fh:
            return [json.loads(line) for line in fh]

    def test_a_short_workload_does_not_sample_an_idle_period(self):
        device = FakeDevice(self.clock, workload_s=1.5)
        self.assertEqual(self.run_capture(device), 0)
        run = self.read("run.json")
        self.assertFalse(run["timeout"])
        self.assertIsNone(run["rejected"])
        self.assertLess(run["work_s"], 2.5)
        self.assertLessEqual(run["sample_span_s"], run["work_s"])

    def test_sampling_happens_while_the_workload_runs(self):
        device = FakeDevice(self.clock, workload_s=4.0)
        self.assertEqual(self.run_capture(device), 0)
        run = self.read("run.json")
        self.assertGreaterEqual(run["samples"], 3)
        rows = self.samples()
        work = [r for r in rows if r["phase"] == capture.WORKLOAD]
        self.assertEqual(len(work), run["samples"])
        for row in work:
            self.assertGreaterEqual(row["ts_mono"], run["work_start_mono"])
            self.assertLessEqual(row["ts_mono"], run["work_end_mono"])

    def test_baseline_workload_and_post_are_labelled(self):
        device = FakeDevice(self.clock, workload_s=3.0)
        self.assertEqual(self.run_capture(device), 0)
        rows = self.samples()
        self.assertEqual(rows[0]["phase"], "baseline")
        self.assertEqual(rows[-1]["phase"], "post")
        self.assertTrue(all(r["phase"] == "workload" for r in rows[1:-1]))
        run = self.read("run.json")
        self.assertEqual(run["samples_total"], len(rows))
        self.assertEqual(run["samples"], len(rows) - 2)
        self.assertEqual(run["samples_baseline"], 1)
        self.assertEqual(run["samples_post"], 1)

    def test_a_load_shorter_than_the_interval_is_rejected_not_measured(self):
        device = FakeDevice(self.clock, workload_s=0.4)
        self.assertEqual(self.run_capture(device, interval=1.0), 1)
        run = self.read("run.json")
        self.assertIn("sampling interval", run["rejected"])
        self.assertLess(run["samples"], 2)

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
        kills = [c for c in device.shell_calls("kill -INT")]
        self.assertEqual(kills, ["kill -INT 4242"])
        self.assertFalse([c for c in device.commands if "pkill" in c])
        self.assertGreater(self.read("run.json")["trace_bytes"], 0)

    def test_the_remote_workload_is_confirmed_stopped(self):
        device = FakeDevice(self.clock, workload_s=1.0)
        self.run_capture(device)
        state = self.read("run.json")["remote_workload"]
        self.assertFalse(state["alive_after_local_exit"])
        self.assertFalse(state["force_stop_sent"])

    def test_a_remote_workload_that_survives_its_local_process_is_force_stopped(self):
        device = FakeDevice(self.clock, workload_s=1.0, remote_stuck=True,
                            force_stop_works=True)
        # The fake keeps answering `pidof`, so the run must be rejected even after
        # `am force-stop`: a local exit is not evidence that the device is idle.
        self.assertEqual(self.run_capture(device), 1)
        self.assertTrue(device.force_stopped)
        self.assertIn("still running", self.read("run.json")["rejected"])

    def test_an_existing_recorder_is_refused_instead_of_adopted(self):
        device = FakeDevice(self.clock)
        device.perfetto_running = True
        with self.assertRaises(RuntimeError):
            self.run_capture(device)
        # Nothing of this capture ran: the package is not force-stopped on its behalf.
        self.assertFalse(device.force_stopped)
        self.assertFalse(self.read("run.json")["remote_workload"]["checked"])

    def test_an_empty_trace_is_an_error(self):
        device = FakeDevice(self.clock, trace_bytes=0)
        with self.assertRaises(RuntimeError):
            self.run_capture(device)

    def test_a_truncated_trace_is_an_error(self):
        device = FakeDevice(self.clock, trace_bytes=4096, pulled_bytes=100)
        with self.assertRaises(RuntimeError):
            self.run_capture(device)

    def test_a_workload_that_cannot_start_is_an_error_and_the_recorder_is_cleaned(self):
        device = FakeDevice(self.clock, fail_workload_start=True)
        with self.assertRaises(RuntimeError):
            self.run_capture(device)
        self.assertEqual(device.shell_calls("kill -INT"), ["kill -INT 4242"])
        self.assertFalse(device.perfetto_running)

    def test_warmup_is_recorded_and_discarded(self):
        device = FakeDevice(self.clock, workload_s=2.0)
        self.assertEqual(self.run_capture(device, warmup=True), 0)
        run = self.read("run.json")
        self.assertTrue(run["warmup"])
        self.assertIsNotNone(run["warmup_s"])
        self.assertEqual(len(device.shell_calls("workload")), 1)
        self.assertEqual(len([c for c in device.commands if c == "am instrument -w test"]), 1)

    def test_without_warmup_the_record_says_so(self):
        device = FakeDevice(self.clock, workload_s=1.0)
        self.run_capture(device)
        self.assertFalse(self.read("run.json")["warmup"])
        self.assertIsNone(self.read("run.json")["warmup_s"])

    def test_the_run_record_carries_a_reliable_clock_mapping(self):
        device = FakeDevice(self.clock, workload_s=3.0)
        self.run_capture(device)
        run = self.read("run.json")
        sync = run["clock_sync"]
        self.assertTrue(sync["reliable"], sync.get("reason"))
        self.assertGreaterEqual(sync["count"], 4)
        self.assertLess(abs(sync["drift_ppm"]), 1000)
        self.assertIsNotNone(run["work_start_boot_ns"])
        self.assertIsNotNone(run["work_end_boot_ns"])
        self.assertLess(run["work_start_boot_ns"], run["work_end_boot_ns"])
        # The boot window is where the device's own uptime says the load was.
        start_s = run["work_start_boot_ns"] / 1e9 - BOOT_BASE_S
        self.assertAlmostEqual(start_s, run["work_start_mono"], delta=0.05)

    def test_without_a_clock_mapping_the_window_is_not_published(self):
        device = FakeDevice(self.clock, workload_s=2.0)
        original = device.shell

        def without_uptime(command, check=True, timeout=None):
            if command == "cat /proc/uptime":
                return ""
            return original(command, check=check, timeout=timeout)

        device.shell = without_uptime
        self.run_capture(device)
        run = self.read("run.json")
        self.assertFalse(run["clock_sync"]["reliable"])
        self.assertIsNone(run["work_start_boot_ns"])
        self.assertIsNone(run["work_end_boot_ns"])

    def test_app_pids_are_recorded(self):
        device = FakeDevice(self.clock, workload_s=3.0)
        self.run_capture(device)
        self.assertEqual(self.read("run.json")["app_pids"], [123])

    def test_a_disappearing_process_leaves_process_cpu_unknown(self):
        device = FakeDevice(self.clock, workload_s=2.0, process_present=False)
        self.run_capture(device)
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


class RecorderShutdown(unittest.TestCase):
    """`stop_trace` must fail loudly instead of pulling an unfinished file."""

    class StuckTransport:
        def __init__(self, sizes=(100, 100)):
            self.sizes = list(sizes)
            self.commands = []
            self.running = True

        def shell(self, command, check=True, timeout=None):
            self.commands.append(command)
            if command.startswith("stat -c %s"):
                return f"{self.sizes.pop(0) if len(self.sizes) > 1 else self.sizes[0]}\n"
            if command == "pidof perfetto":
                return "4242\n" if self.running else ""
            return ""

        def pull(self, remote, local):
            with open(local, "wb") as fh:
                fh.write(b"x" * 100)

    def test_a_recorder_that_does_not_exit_is_an_error(self):
        transport = self.StuckTransport()
        with self.assertRaises(RuntimeError) as ctx:
            capture.stop_trace(transport, {"pid": 4242, "remote": "/tmp/t"},
                               tempfile.mkdtemp(), timeout_s=0.4)
        self.assertIn("did not exit", str(ctx.exception))
        self.assertTrue(any(c.startswith("kill -9") for c in transport.commands))

    def test_a_file_that_keeps_growing_is_an_error(self):
        transport = self.StuckTransport(sizes=(100, 200, 300, 400, 500))
        transport.running = False
        with self.assertRaises(RuntimeError) as ctx:
            capture.stop_trace(transport, {"pid": 4242, "remote": "/tmp/t"},
                               tempfile.mkdtemp(), timeout_s=0.4)
        self.assertIn("did not stop growing", str(ctx.exception))

    class SlowExitTransport:
        """Exits only on SIGKILL, then its file is already stable."""

        def __init__(self):
            self.running = True
            self.commands = []

        def shell(self, command, check=True, timeout=None):
            self.commands.append(command)
            if command == "pidof perfetto":
                return "4242\n" if self.running else ""
            if command.startswith("kill -9"):
                self.running = False
                return ""
            if command.startswith("stat -c %s"):
                return "100\n"
            return ""

        def pull(self, remote, local):
            with open(local, "wb") as fh:
                fh.write(b"x" * 100)

    def test_the_settling_wait_has_its_own_budget(self):
        """A slow exit must not consume the time reserved for the file to settle."""
        transport = self.SlowExitTransport()
        with self.assertRaises(RuntimeError) as ctx:
            capture.stop_trace(transport, {"pid": 4242, "remote": "/tmp/t"},
                               tempfile.mkdtemp(), timeout_s=0.4,
                               settle_timeout_s=3.0)
        message = str(ctx.exception)
        self.assertIn("did not exit", message)
        self.assertNotIn("did not stop growing", message)
        self.assertTrue(any(c.startswith("kill -9") for c in transport.commands))


def fail_when(device: FakeDevice, prefix: str, predicate, error: str = "adb: device offline") -> None:
    """Make a device command raise, once `predicate(device)` is true."""
    original = device.shell

    def shell(command: str, check: bool = True, timeout=None) -> str:
        if command.startswith(prefix) and predicate(device):
            raise RuntimeError(error)
        return original(command, check=check, timeout=timeout)

    device.shell = shell


def workload_finished(device: FakeDevice) -> bool:
    return device.workload is not None and device.workload.poll() is not None


class EnvelopeWindow(unittest.TestCase):
    """The published window is the instrument envelope, and it says so."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="device-measure-")
        self.clock = Clock()

    def test_the_window_is_an_envelope_with_a_declared_uncertainty(self):
        device = FakeDevice(self.clock, workload_s=3.0)
        self.assertEqual(capture.capture(make_args(self.tmp), transport=device,
                                         clock=self.clock.now, sleep=self.clock.sleep), 0)
        with open(os.path.join(self.tmp, "run", "run.json"), encoding="utf-8") as fh:
            run = json.load(fh)
        window = run["measurement_window"]
        self.assertEqual(window["source"], "instrument_envelope")
        self.assertIsNotNone(window["uncertainty_budget_ms"])
        self.assertGreater(window["uncertainty_budget_ms"], 0)
        self.assertEqual(window["uncertainty_kind"], "empirical_budget")
        self.assertIn("not a demonstrated upper bound", window["uncertainty_definition"])
        self.assertTrue(window["uncertainty_assumptions"])
        self.assertIn("not the application's execution time", window["not_claimed"])
        self.assertIn("adb launch latency", " ".join(window["includes"]))

    def test_the_envelope_starts_before_the_device_reading(self):
        """The `/proc/uptime` read lands an adb round trip after the load began."""
        device = FakeDevice(self.clock, workload_s=3.0)
        capture.capture(make_args(self.tmp), transport=device, clock=self.clock.now,
                        sleep=self.clock.sleep)
        with open(os.path.join(self.tmp, "run", "run.json"), encoding="utf-8") as fh:
            window = json.load(fh)["measurement_window"]
        self.assertLessEqual(window["start_boot_ns"], window["start_boot_read_ns"])
        self.assertGreaterEqual(window["end_boot_ns"], window["end_boot_read_ns"])


class GuaranteedCleanup(unittest.TestCase):
    """A failure in one teardown step must not skip the ones that release resources."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="device-measure-")
        self.clock = Clock()

    def run_capture(self, device: FakeDevice) -> int:
        return capture.capture(make_args(self.tmp), transport=device,
                               clock=self.clock.now, sleep=self.clock.sleep)

    def record(self, name: str):
        with open(os.path.join(self.tmp, "run", name), encoding="utf-8") as fh:
            return json.load(fh)

    def test_a_failing_post_sample_still_stops_the_recorder(self):
        device = FakeDevice(self.clock, workload_s=3.0)
        fail_when(device, "dumpsys meminfo", workload_finished)
        with self.assertRaises(RuntimeError) as ctx:
            self.run_capture(device)
        self.assertIn("post sample", str(ctx.exception))
        self.assertEqual(device.shell_calls("kill -INT"), ["kill -INT 4242"])
        run = self.record("run.json")
        self.assertTrue(run["teardown_errors"])
        self.assertIn("teardown did not complete", run["rejected"])
        self.assertGreater(run["trace_bytes"], 0)

    def test_a_failing_proc_stat_or_thermal_read_does_not_hide_the_trace(self):
        for prefix in ("cat /proc/stat", "ls /sys/class/thermal"):
            with self.subTest(prefix=prefix):
                self.setUp()
                device = FakeDevice(self.clock, workload_s=3.0)
                fail_when(device, prefix, workload_finished)
                with self.assertRaises(RuntimeError):
                    self.run_capture(device)
                self.assertEqual(device.shell_calls("kill -INT"), ["kill -INT 4242"])
                self.assertGreater(self.record("run.json")["trace_bytes"], 0)

    def test_a_failing_clock_pair_invalidates_the_window_but_stops_the_recorder(self):
        device = FakeDevice(self.clock, workload_s=3.0)
        fail_when(device, "cat /proc/uptime", workload_finished)
        with self.assertRaises(RuntimeError) as ctx:
            self.run_capture(device)
        self.assertIn("clock pair", str(ctx.exception))
        self.assertEqual(device.shell_calls("kill -INT"), ["kill -INT 4242"])
        run = self.record("run.json")
        self.assertFalse(run["clock_sync"]["reliable"])
        self.assertIn("after the load", run["clock_sync"]["reason"])
        self.assertIsNone(run["measurement_window"]["start_boot_ns"])

    def test_a_failing_extraction_is_reported_with_the_cleanup(self):
        device = FakeDevice(self.clock, workload_s=3.0)

        def failing_pull(remote, local):
            raise RuntimeError("adb pull failed: protocol fault")

        device.pull = failing_pull
        with self.assertRaises(RuntimeError) as ctx:
            self.run_capture(device)
        self.assertIn("stopping the recorder", str(ctx.exception))
        self.assertIn("protocol fault", str(ctx.exception))
        self.assertEqual(device.shell_calls("kill -INT"), ["kill -INT 4242"])

    def test_a_failing_remote_check_is_not_reported_as_stopped(self):
        device = FakeDevice(self.clock, workload_s=3.0)
        fail_when(device, "pidof com.example.app", workload_finished)
        with self.assertRaises(RuntimeError) as ctx:
            self.run_capture(device)
        self.assertIn("confirming the remote workload stopped", str(ctx.exception))
        run = self.record("run.json")
        self.assertIsNone(run["remote_workload"]["alive_after_force_stop"])
        self.assertIn("teardown did not complete", run["rejected"])

    def test_the_original_error_and_the_cleanup_error_are_both_reported(self):
        device = FakeDevice(self.clock, workload_s=3.0, fail_workload_start=True)
        fail_when(device, "dumpsys meminfo",
                  lambda d: d.perfetto_running and d.workload is None)
        with self.assertRaises(RuntimeError) as ctx:
            self.run_capture(device)
        message = str(ctx.exception)
        self.assertIn("the workload could not be started", message)
        self.assertIn("teardown also failed", message)
        self.assertIn("post sample", message)
        self.assertFalse(device.perfetto_running)

    def test_the_original_exception_is_the_cause(self):
        device = FakeDevice(self.clock, workload_s=3.0, fail_workload_start=True)
        with self.assertRaises(RuntimeError) as ctx:
            self.run_capture(device)
        self.assertIsInstance(ctx.exception.__cause__, RuntimeError)
        self.assertIn("could not be started", str(ctx.exception.__cause__))

    def test_a_failed_teardown_never_returns_success(self):
        device = FakeDevice(self.clock, workload_s=3.0)
        fail_when(device, "dumpsys meminfo", workload_finished)
        with self.assertRaises(RuntimeError):
            self.run_capture(device)   # would have returned 0: the run itself was fine

    def test_a_host_clock_that_fails_during_teardown_still_stops_the_recorder(self):
        """The clock was read outside the step machinery, so its failure skipped
        the recorder shutdown."""
        device = FakeDevice(self.clock, workload_s=3.0)

        def flaky_clock():
            if device.workload is not None and device.workload.poll() is not None:
                raise RuntimeError("host clock unavailable")
            return self.clock.now()

        with self.assertRaises(RuntimeError) as ctx:
            capture.capture(make_args(self.tmp), transport=device, clock=flaky_clock,
                            sleep=self.clock.sleep)
        self.assertIn("host clock at the end of the run", str(ctx.exception))
        self.assertEqual(device.shell_calls("kill -INT"), ["kill -INT 4242"])
        run = self.record("run.json")
        self.assertGreater(run["trace_bytes"], 0)
        self.assertIsNone(run["work_s"])
        self.assertIsNone(run["measurement_window"]["end_boot_ns"])

    def test_a_clock_fit_failure_does_not_skip_the_recorder_shutdown(self):
        """`fit_clock` was called unguarded inside the teardown."""
        device = FakeDevice(self.clock, workload_s=3.0)
        real = capture.fit_clock

        def exploding_fit(points):
            raise RuntimeError("fit exploded")

        capture.fit_clock = exploding_fit
        try:
            with self.assertRaises(RuntimeError) as ctx:
                self.run_capture(device)
        finally:
            capture.fit_clock = real
        self.assertIn("clock mapping", str(ctx.exception))
        self.assertEqual(device.shell_calls("kill -INT"), ["kill -INT 4242"])
        run = self.record("run.json")
        self.assertFalse(run["clock_sync"]["reliable"])
        self.assertIn("clock fit failed", run["clock_sync"]["reason"])
        self.assertGreater(run["trace_bytes"], 0)

    def test_a_failing_window_derivation_does_not_cost_the_run_its_record(self):
        device = FakeDevice(self.clock, workload_s=3.0)
        real = capture.measurement_window

        def exploding_window(*args, **kwargs):
            raise RuntimeError("window exploded")

        capture.measurement_window = exploding_window
        try:
            with self.assertRaises(RuntimeError) as ctx:
                self.run_capture(device)
        finally:
            capture.measurement_window = real
        self.assertIn("deriving the measurement window", str(ctx.exception))
        self.assertEqual(device.shell_calls("kill -INT"), ["kill -INT 4242"])
        run = self.record("run.json")
        self.assertEqual(run["measurement_window"]["source"], "unavailable")
        self.assertIsNone(run["work_start_boot_ns"])
        self.assertGreater(run["trace_bytes"], 0)


class FlakyWorkload(FakeWorkload):
    """A process whose state cannot be read again once it has been seen to exit.

    The run loop polls until it sees the exit (first non-None answer); the next
    non-None answer is the one `_teardown` asks for, and it raises.  Later answers
    work again, so the remote-package check that follows can still run.
    """

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.exits_seen = 0

    def poll(self):
        code = super().poll()
        if code is None:
            return None
        self.exits_seen += 1
        if self.exits_seen == 2:
            raise OSError("process state unavailable: transport closed")
        return code


class PollThatRaises(unittest.TestCase):
    """`poll()` used to run outside the step machinery, so its failure skipped the
    recorder shutdown entirely: `_teardown` raised before reaching it."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="device-measure-")
        self.clock = Clock()

    def flaky_device(self) -> FakeDevice:
        device = FakeDevice(self.clock, workload_s=3.0)

        def popping_popen(command, stdout_path, stderr_path):
            device.commands.append(f"workload {command}")
            device.workload = FlakyWorkload(self.clock, device.workload_s,
                                            device.exit_code)
            return device.workload

        device.popen_shell = popping_popen
        return device

    def run_capture(self, device: FakeDevice) -> int:
        return capture.capture(make_args(self.tmp), transport=device,
                               clock=self.clock.now, sleep=self.clock.sleep)

    def record(self, name: str):
        with open(os.path.join(self.tmp, "run", name), encoding="utf-8") as fh:
            return json.load(fh)

    def test_a_poll_that_raises_does_not_skip_the_recorder_shutdown(self):
        device = self.flaky_device()
        with self.assertRaises(RuntimeError) as ctx:
            self.run_capture(device)
        message = str(ctx.exception)
        self.assertIn("checking whether the local workload is still running", message)
        # The recorder this capture started was stopped anyway.
        self.assertEqual(device.shell_calls("kill -INT"), ["kill -INT 4242"])
        # The local process is one this capture started, so an unknown state still
        # leads to a terminate attempt.
        self.assertTrue(device.workload.terminated)
        # The remote package was still checked, and is not reported as stopped by
        # accident: `pidof` returned nothing because the workload had exited.
        run = self.record("run.json")
        self.assertFalse(run["remote_workload"]["alive_after_local_exit"])
        self.assertFalse(run["remote_workload"]["alive_after_force_stop"])
        self.assertTrue(any("checking whether the local workload" in e
                            for e in run["teardown_errors"]))
        self.assertIn("teardown did not complete", run["rejected"])
        self.assertGreater(run["trace_bytes"], 0)

    def test_a_poll_that_raises_keeps_the_original_error(self):
        """The poll failure is reported, and it is not what the caller is told first.

        Here the state check fails inside the load loop as well, so a primary error
        exists: the teardown must add its own failure without hiding that one, and
        the original exception must remain the cause.
        """
        device = self.flaky_device()

        class BrokenFromTheStart(FlakyWorkload):
            def poll(self):
                raise OSError("process state unavailable: transport closed")

        def broken_popen(command, stdout_path, stderr_path):
            device.commands.append(f"workload {command}")
            device.workload = BrokenFromTheStart(self.clock, device.workload_s,
                                                 device.exit_code)
            return device.workload

        device.popen_shell = broken_popen
        with self.assertRaises(RuntimeError) as ctx:
            self.run_capture(device)
        message = str(ctx.exception)
        self.assertIn("capture failed: process state unavailable", message)
        self.assertIn("teardown also failed", message)
        self.assertIn("checking whether the local workload is still running", message)
        self.assertIsInstance(ctx.exception.__cause__, OSError)
        self.assertIn("transport closed", str(ctx.exception.__cause__))
        self.assertEqual(device.shell_calls("kill -INT"), ["kill -INT 4242"])
        self.assertTrue(device.workload.terminated)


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
