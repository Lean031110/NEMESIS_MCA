"""Capturar una medida Android según `docs/experiments/ANDROID_MEASUREMENT_PROTOCOL.md`.

El capturador no interpreta: recoge identidad, capacidades, muestras **mientras la
carga se ejecuta** y la traza cruda, y deja que `analyze.py` derive las cifras.

Reglas temporales (protocolo §3):

* la carga se lanza **sin bloquear** y las muestras periódicas se toman entre su
  comienzo y su final; una muestra tomada antes o después no describe la carga y
  se marca con su fase (`baseline`, `workload`, `post`) en lugar de mezclarse;
* todas las duraciones se miden con reloj monotónico del **ordenador**, y la
  traza de Perfetto usa el reloj de arranque del **dispositivo**
  (`CLOCK_BOOTTIME`).  Son relojes distintos: no se supone que coincidan ni que
  tengan el mismo origen.  Se toman pares `(host_mono, boot_ns)` leyendo
  `/proc/uptime` del dispositivo antes y después de la carga, se ajusta una recta
  y se publica su deriva y su residuo.  Si el ajuste no es fiable, la ventana de
  trabajo **no se publica** y `analyze.py` declara la energía no disponible: nunca
  se sustituye por la energía de toda la traza.

Ejemplo:

    python tools/device_measure/capture.py --serial R58M123 --label pilot-01 \\
        --package com.example.nemesis --workload "am instrument -w ..." \\
        --duration 120 --out measurements/android/2026-11-30-pilot-01

`--duration` es la **duración máxima** de la carga.  Si la carga termina antes, la
captura termina con ella y no se siguen tomando muestras de un periodo inactivo;
si se alcanza el límite, la carga se interrumpe, se registra `timeout: true` y la
medida queda rechazada (protocolo §6).  Una carga más corta que el intervalo de
muestreo deja menos de dos muestras válidas y también se rechaza: con una sola
lectura no hay ni CPU ni delta que medir.

Requiere `adb` en el PATH y un dispositivo autorizado.  No se ejecuta en CI real:
las pruebas de CI usan un transporte simulado (`test_capture.py`,
`test_integration.py`).
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from typing import Any, Dict, List, Optional, Sequence, Tuple

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_CONFIG = os.path.join(HERE, "config.pbtx")
REMOTE_CONFIG = "/data/local/tmp/nemesis_measure.pbtx"
REMOTE_TRACE = "/data/misc/perfetto-traces/nemesis_measure.perfetto-trace"

#: `CLK_TCK` on Android is 100 for every ABI supported by the NDK, but it is read
#: from the device (`getconf CLK_TCK`) instead of assumed: `/proc/stat` counts in
#: those ticks, and a wrong divisor is a wrong CPU utilisation, not a rounding.
DEFAULT_HZ = 100

#: Sampling phases.  A sample belongs to exactly one of them, and only `workload`
#: samples describe the load.
BASELINE = "baseline"
WORKLOAD = "workload"
POST = "post"
PHASES = (BASELINE, WORKLOAD, POST)

#: A clock synchronization whose worst residual is larger than this cannot place
#: the workload window inside the trace with the precision the energy figure needs.
MAX_CLOCK_RESIDUAL_MS = 250.0
#: A host clock running away from the device clock by more than this is not a
#: clock pair worth extrapolating (it is not drift, it is a broken reading).
MAX_CLOCK_DRIFT_PPM = 20000.0
#: `/proc/uptime` reports hundredths of a second, so a device reading is only
#: known to within this many milliseconds however precise the fit is.
UPTIME_QUANTUM_MS = 10.0


class Transport:
    """Thin `adb` wrapper.  The only thing the capture flow needs from a device."""

    def __init__(self, serial: str, adb: str = "adb") -> None:
        self.serial = serial
        self.adb = adb

    def argv(self, *args: str) -> List[str]:
        return [self.adb, "-s", self.serial, *args]

    def run(self, *args: str, check: bool = True, timeout: Optional[float] = None) -> str:
        cmd = self.argv(*args)
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        if check and proc.returncode != 0:
            raise RuntimeError(f"{' '.join(cmd)} failed ({proc.returncode}): "
                               f"{proc.stderr.strip()[:400]}")
        return proc.stdout

    def shell(self, command: str, check: bool = True, timeout: Optional[float] = None) -> str:
        return self.run("shell", command, check=check, timeout=timeout)

    def popen_shell(self, command: str, stdout_path: str, stderr_path: str) -> subprocess.Popen:
        """Start a device command and return immediately.

        The pipes go to files, not to `PIPE`: a workload that logs for two minutes
        would fill a 64 KiB pipe and block on write, which would look like a slow
        workload instead of a deadlock in the harness.
        """
        out = open(stdout_path, "wb")
        err = open(stderr_path, "wb")
        try:
            return subprocess.Popen(self.argv("shell", command), stdout=out, stderr=err)
        finally:
            out.close()
            err.close()

    def push(self, local: str, remote: str) -> None:
        self.run("push", local, remote)

    def pull(self, remote: str, local: str) -> None:
        self.run("pull", remote, local)


# ---------------------------------------------------------------------------
# identity and capability
# ---------------------------------------------------------------------------

def _prop(shell, name: str, check: bool = False) -> str:
    return shell(f"getprop {name}", check=check).strip()


def clock_ticks(shell) -> Optional[int]:
    """`CLK_TCK` as the device reports it, or None when it cannot be read.

    None is not 100: `analyze.py` refuses to publish CPU utilisation without it
    rather than dividing by an assumed constant.
    """
    raw = shell("getconf CLK_TCK", check=False).strip()
    return int(raw) if raw.isdigit() and int(raw) > 0 else None


def thermal_snapshot(shell) -> List[Dict[str, Any]]:
    """Every readable thermal zone as `zone type temp`, one line per zone."""
    listing = shell("ls /sys/class/thermal", check=False)
    rows: List[str] = []
    for zone in [z for z in listing.split() if z.startswith("thermal_zone")]:
        kind = shell(f"cat /sys/class/thermal/{zone}/type", check=False).strip()
        temp = shell(f"cat /sys/class/thermal/{zone}/temp", check=False).strip()
        if kind and temp:
            rows.append(f"{zone} {kind} {temp}")
    return [{"zone": r.split()[0], "type": r.split()[1], "raw": r.split()[2]}
            for r in rows]


def device_identity(shell) -> Dict[str, Any]:
    """Identity and capabilities the protocol §2 requires, plus the ODPM probe."""
    services = shell("service list", check=False)
    identity: Dict[str, Any] = {
        "model": _prop(shell, "ro.product.model"),
        "soc": _prop(shell, "ro.soc.model") or _prop(shell, "ro.board.platform"),
        "android": _prop(shell, "ro.build.version.release"),
        "sdk": _prop(shell, "ro.build.version.sdk"),
        "build": _prop(shell, "ro.build.fingerprint"),
        "security_patch": _prop(shell, "ro.build.version.security_patch"),
        "abi": _prop(shell, "ro.product.cpu.abi"),
        "nproc": int(shell("nproc").strip() or 0),
        "ram_kb": _mem_total_kb(shell),
        "governor": shell("cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor",
                          check=False).strip() or None,
        "clock_ticks": clock_ticks(shell),
    }
    identity["odpm"] = "power.stats" in services
    identity["odpm_query"] = ("`service list` contains power.stats: ODPM rails may be "
                              "available" if identity["odpm"] else
                              "no power.stats service: no direct per-rail energy")
    identity["initial_thermal"] = thermal_snapshot(shell)
    return identity


def _mem_total_kb(shell) -> Optional[int]:
    for line in shell("cat /proc/meminfo", check=False).splitlines():
        if line.startswith("MemTotal:"):
            return int(line.split()[1])
    return None


# ---------------------------------------------------------------------------
# clocks: host monotonic <-> device boottime
# ---------------------------------------------------------------------------

def device_boot_ns(shell) -> Optional[int]:
    """Device `CLOCK_BOOTTIME` in nanoseconds, read from `/proc/uptime`.

    `/proc/uptime` is the device's own view of time since boot, which is the base
    Perfetto uses for Android traces.  It is **not** the host's `time.monotonic()`:
    the whole point of this function is that the two are never assumed equal.
    Integer nanosecond precision is not claimed by the source (the field has a
    hundredth of a second); the round trip is measured and published.
    """
    raw = shell("cat /proc/uptime", check=False).split()
    if not raw:
        return None
    try:
        seconds = float(raw[0])
    except ValueError:
        return None
    if seconds < 0:
        return None
    return int(round(seconds * 1e9))


def clock_point(shell, clock) -> Optional[Dict[str, Any]]:
    """One `(host_mono, boot_ns)` pair, with the host interval it was read in.

    The device reading happens between two host readings; the host time assigned
    to it is their midpoint, and half their difference is the uncertainty of the
    pairing (an `adb shell` round trip is tens of milliseconds).
    """
    before = clock()
    boot = device_boot_ns(shell)
    after = clock()
    if boot is None:
        return None
    return {"host_mono": (before + after) / 2.0, "boot_ns": boot,
            "host_before": before, "host_after": after}


def fit_clock(points: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    """Least-squares `boot_ns = intercept + slope * host_ns` over the pairs.

    Both coordinates are nanoseconds, so `slope` is 1.0 for two clocks running at
    the same rate and `(slope - 1)` is the relative drift in parts per million.
    The residuals say how well a straight line explains the pairs.  Anything that
    fails the checks is reported as unreliable with a reason, and the caller then
    refuses to window.
    """
    usable = [p for p in points if p and p.get("boot_ns") is not None]
    record: Dict[str, Any] = {
        "points": usable,
        "count": len(usable),
        "method": "device /proc/uptime read between two host monotonic readings; "
                  "host time = midpoint of the two",
        "reliable": False,
        "reason": None,
        "max_host_latency_ms": (max(p["host_after"] - p["host_before"] for p in usable)
                                if usable else None),
    }
    if len(usable) < 2:
        record["reason"] = ("fewer than two (host, device) clock pairs: the trace "
                            "cannot be windowed without assuming the clocks match")
        return record
    span = usable[-1]["host_mono"] - usable[0]["host_mono"]
    if span <= 0:
        record["reason"] = "the clock pairs do not span any host time"
        return record
    xs = [p["host_mono"] * 1e9 for p in usable]   # nanoseconds, like the device side
    ys = [p["boot_ns"] for p in usable]
    mean_x = sum(xs) / len(xs)
    mean_y = sum(ys) / len(ys)
    sxx = sum((x - mean_x) ** 2 for x in xs)
    sxy = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys))
    if sxx == 0:
        record["reason"] = "the clock pairs share one host timestamp"
        return record
    slope = sxy / sxx
    intercept = mean_y - slope * mean_x
    residuals_ms = [abs(intercept + slope * x - y) / 1e6
                    for x, y in zip(xs, ys)]
    drift_ppm = (slope - 1.0) * 1e6
    record.update({
        "intercept_ns": intercept,
        "slope": slope,
        "drift_ppm": drift_ppm,
        "max_residual_ms": max(residuals_ms),
        "span_s": span,
    })
    if abs(drift_ppm) > MAX_CLOCK_DRIFT_PPM:
        record["reason"] = (f"the two clocks differ by {drift_ppm:.0f} ppm, beyond the "
                            f"{MAX_CLOCK_DRIFT_PPM:.0f} ppm this mapping accepts")
        return record
    if max(residuals_ms) > MAX_CLOCK_RESIDUAL_MS:
        record["reason"] = (f"the clock pairs are not linear: worst residual "
                            f"{max(residuals_ms):.1f} ms > {MAX_CLOCK_RESIDUAL_MS:.0f} ms")
        return record
    record["reliable"] = True
    return record


def boot_time_at(clock_fit: Dict[str, Any], host_mono: float) -> Optional[int]:
    """Map one host monotonic instant to device boottime, or None if unreliable."""
    if not clock_fit.get("reliable"):
        return None
    return int(round(clock_fit["intercept_ns"] + clock_fit["slope"] * host_mono * 1e9))


def measurement_window(clock_fit: Dict[str, Any], start_mono: Optional[float],
                       end_mono: Optional[float], boot_start_read: Optional[int],
                       boot_end_read: Optional[int]) -> Dict[str, Any]:
    """The interval the run measured, declared as an instrument envelope.

    Four ways of delimiting the load were considered (protocol §3.2):

    1. **Markers written by the load** (`atrace` / `trace_marker`, e.g. a
       `measure:start` / `measure:end` slice).  Tightest possible bounds -- the
       kernel timestamps the write in the same clock Perfetto uses -- but they
       require the experimental workload to emit them, and a marker write is
       asynchronous with respect to the work it brackets (Perfetto documents
       ATrace as multiplexed in the ftrace buffer, with no global ordering
       guarantee), so the bound is exact only to the extent that the workload
       writes it at the right instant.
    2. **Instrumented start/end events** of the harness (`am instrument` runner
       callbacks).  Same clock, but they bracket the runner, not the app, and they
       still need an implementation that does not exist.
    3. **Synchronising with the Perfetto clock** through `clock_snapshot`.  This
       is what the `(host_mono, boot_ns)` fit already does, and it is the only one
       available without touching the workload; its error is the published
       residual.
    4. **An explicit envelope**: open the window before the local `adb` process is
       created and close it after its exit is observed.  It necessarily contains
       the load, so it can over-count but never silently drops part of it.

    Option 4 is what this capturer can do today, mapped through option 3, so the
    endpoints are host instants (`start_mono`, `end_mono`) -- not the `/proc/uptime`
    reads, which are taken an `adb` round trip later and would therefore cut the
    beginning of the load off.  The record says what the window includes and the
    worst-case uncertainty of the mapping; nothing here claims the application's
    exact execution time.
    """
    mapped_start = (boot_time_at(clock_fit, start_mono)
                    if start_mono is not None else None)
    mapped_end = (boot_time_at(clock_fit, end_mono) if end_mono is not None else None)
    uncertainty: Optional[float] = None
    if clock_fit.get("reliable"):
        uncertainty = round((clock_fit.get("max_residual_ms") or 0.0)
                            + (clock_fit.get("max_host_latency_ms") or 0.0) / 2.0
                            + UPTIME_QUANTUM_MS, 3)
    return {
        "source": "instrument_envelope",
        "definition": ("from the creation of the local adb workload process to the "
                       "observation of its exit, both mapped to device boot time with "
                       "the clock fit; conservative: it contains the load and part of "
                       "the harness"),
        "start_boot_ns": mapped_start,
        "end_boot_ns": mapped_end,
        "start_host_mono": start_mono,
        "end_host_mono": end_mono,
        "start_boot_read_ns": boot_start_read,
        "end_boot_read_ns": boot_end_read,
        "uncertainty_budget_ms": uncertainty,
        "uncertainty_kind": "empirical_budget",
        "uncertainty_definition": (
            "empirical budget of the clock mapping: the largest residual observed on "
            "the fitted pairs, plus half the largest pairing latency, plus one "
            "uptime quantum.  It is not a demonstrated upper bound on the mapping "
            "error: the residual is measured only at the pairs, and the error "
            "between them (and beyond the last pair) is assumed, not bounded."),
        "uncertainty_assumptions": [
            "the boot clock and the host monotonic clock run at a constant relative "
            "rate across the mapped span",
            "the residual observed at the pairs is representative of the error "
            "between them",
            "one /proc/uptime quantum bounds the quantisation of each reading",
            "the mapping is only used between the first and the last pair; nothing "
            "is extrapolated beyond them"],
        "uncertainty_terms": {
            "clock_fit_max_residual_ms": clock_fit.get("max_residual_ms"),
            "half_max_clock_pair_latency_ms": (
                (clock_fit.get("max_host_latency_ms") or 0.0) / 2.0
                if clock_fit.get("max_host_latency_ms") is not None else None),
            "uptime_quantum_ms": UPTIME_QUANTUM_MS,
        },
        "includes": ["adb launch latency up to the device command",
                     "local exit observation latency"],
        "excludes": [],
        "not_claimed": ("this is not the application's execution time: tighter "
                        "bounds need trace markers emitted by the instrumented "
                        "workload, which does not exist"),
    }


class _Steps:
    """Teardown that attempts every step, even when an earlier one failed.

    The previous flow ran the post sample, the clock pairs, the fit and the trace
    stop in one `finally` block, so a failure in the first of them skipped the
    last and left a recorder running.  Each step here is independent, its failure
    is recorded with its label, and the original exception is never lost: it is
    re-raised chained to the cleanup report (or unchanged when it is not an
    `Exception`, e.g. an interrupt).
    """

    def __init__(self) -> None:
        self.errors: List[str] = []

    def run(self, label: str, fn, *args: Any, **kwargs: Any) -> Tuple[bool, Any]:
        try:
            return True, fn(*args, **kwargs)
        except Exception as exc:  # recorded, never swallowed
            self.errors.append(f"{label}: {exc}")
            return False, None


# ---------------------------------------------------------------------------
# trace lifecycle: the capturer controls the recorder it started, and only that one
# ---------------------------------------------------------------------------

def _perfetto_pids(shell) -> List[int]:
    raw = shell("pidof perfetto", check=False).strip()
    return [int(v) for v in raw.split() if v.isdigit()]


def start_trace(transport: "Transport", config_path: str = DEFAULT_CONFIG) -> Dict[str, Any]:
    """Push the versioned config and start exactly one recorder; return its pid.

    The recorder is started with `nohup ... &` and its pid is read from `pidof`.
    A pre-existing perfetto process means the device is not in a known state: the
    run is refused instead of silently tracing somebody else's session (and
    instead of stopping it later with a broad `pkill`).
    """
    shell = transport.shell
    before = _perfetto_pids(shell)
    if before:
        raise RuntimeError(f"a perfetto recorder is already running (pid {before}): "
                           f"refusing to attach to or stop it")
    transport.push(config_path, REMOTE_CONFIG)
    shell(f"nohup sh -c 'cat {REMOTE_CONFIG} | perfetto --txt -c - -o {REMOTE_TRACE}' "
          f">/dev/null 2>&1 & echo started")
    pid = None
    for _ in range(50):
        pids = _perfetto_pids(shell)
        if len(pids) == 1:
            pid = pids[0]
            break
        if len(pids) > 1:
            raise RuntimeError(f"more than one perfetto process started: {pids}")
        time.sleep(0.2)
    if pid is None:
        raise RuntimeError("perfetto did not start: no recorder pid appeared")
    return {"pid": pid, "remote": REMOTE_TRACE, "config": config_path}


def _remote_size(shell, remote: str) -> Optional[int]:
    raw = shell(f"stat -c %s {remote} 2>/dev/null", check=False).strip()
    return int(raw) if raw.isdigit() else None


def stop_trace(transport: "Transport", started: Dict[str, Any], out_dir: str,
               timeout_s: float = 60.0,
               settle_timeout_s: Optional[float] = None) -> Dict[str, Any]:
    """Stop the recorder **we started**, wait for it, pull the file and check it.

    Sending `kill -INT` is a request, not a completion.  The function requires the
    pid to disappear, the file to stop growing and the pulled copy to be non-empty
    and not shorter than the last size the device reported.  If any of those does
    not happen within its budget, it escalates to `kill -9` on the same pid and
    raises: an unfinished trace is an error, not a smaller measurement.

    The two waits have **independent** budgets.  They used to share one deadline,
    so a recorder that took almost the whole budget to exit left no time to watch
    the file settle, and a perfectly good trace was reported as "did not stop
    growing".  `settle_timeout_s` defaults to `timeout_s` and starts when the exit
    wait ends.

    `kill -INT <pid>` targets one process.  A broad `pkill perfetto` could stop a
    trace that belonged to another session on the same device.
    """
    shell = transport.shell
    pid = started["pid"]
    errors: List[str] = []
    shell(f"kill -INT {pid}", check=False)

    settle_budget = timeout_s if settle_timeout_s is None else settle_timeout_s
    deadline = time.monotonic() + timeout_s
    exited = False
    while time.monotonic() < deadline:
        if pid not in _perfetto_pids(shell):
            exited = True
            break
        time.sleep(0.2)
    if not exited:
        shell(f"kill -9 {pid}", check=False)
        time.sleep(0.5)
        exited = pid not in _perfetto_pids(shell)
        errors.append(f"recorder pid {pid} did not exit within {timeout_s:.0f} s "
                      f"after SIGINT" + (" (SIGKILL sent)" if exited else
                                         " and survived SIGKILL"))

    # The file only settles after the process is gone; wait for two equal sizes.
    # A file that stays at zero bytes is also settled: the recorder exited without
    # writing, which is an empty trace and is reported as such below instead of
    # polling for the whole timeout.
    last_size: Optional[int] = None
    stable = 0
    zeros = 0
    settle_deadline = time.monotonic() + settle_budget
    while time.monotonic() < settle_deadline:
        size = _remote_size(shell, started["remote"])
        if size is not None and size == last_size:
            if size > 0:
                stable += 1
                if stable >= 2:
                    break
            else:
                zeros += 1
                if zeros >= 2:
                    break
        else:
            stable = 0
            zeros = 0
        last_size = size
        time.sleep(0.2)
    if stable < 2:
        errors.append(f"the trace file did not stop growing within "
                      f"{settle_budget:g} s")

    local = os.path.join(out_dir, "trace.perfetto-trace")
    transport.pull(started["remote"], local)
    if not os.path.exists(local):
        raise RuntimeError("the trace file was not pulled")
    size = os.path.getsize(local)
    if size == 0:
        raise RuntimeError("the pulled trace is empty")
    final_remote = _remote_size(shell, started["remote"])
    if final_remote is not None and size < final_remote:
        errors.append(f"the pulled trace is truncated: {size} < {final_remote} bytes")
    if errors:
        raise RuntimeError("; ".join(errors))
    return {"path": local, "bytes": size, "remote_bytes": final_remote,
            "pid": pid, "exited": exited}


def abort_trace(transport: "Transport", started: Optional[Dict[str, Any]]) -> Optional[str]:
    """Best-effort cleanup of a recorder this capture started, for error paths.

    Returns None on success or the reason it could not be stopped.  Never raises:
    it runs while another error is already propagating.
    """
    if not started:
        return None
    try:
        shell = transport.shell
        pid = started["pid"]
        shell(f"kill -INT {pid}", check=False)
        for _ in range(25):
            if pid not in _perfetto_pids(shell):
                return None
            time.sleep(0.2)
        shell(f"kill -9 {pid}", check=False)
        time.sleep(0.5)
        return None if pid not in _perfetto_pids(shell) else f"pid {pid} still running"
    except Exception as exc:  # pragma: no cover - defensive, tested via fakes
        return f"cleanup failed: {exc}"


# ---------------------------------------------------------------------------
# remote workload lifecycle
# ---------------------------------------------------------------------------

def remote_process_alive(shell, package: str) -> bool:
    """Whether `package` still has a process on the device.

    A transport failure is **not** caught here: "the device did not answer" and
    "the package is gone" are different states, and reporting the first as the
    second is how an orphaned workload is left running.  The caller records the
    exception as a cleanup failure.
    """
    raw = shell(f"pidof {package}", check=False).strip()
    return bool(raw.split())


def stop_remote_workload(transport: "Transport", package: str) -> Dict[str, Any]:
    """Confirm the remote workload is gone; force-stop it if the local exit lied.

    Killing the local `adb` process does not necessarily kill the remote one, so
    "the local process ended" is not evidence that the device is idle.  The remote
    state is checked with `pidof`, and if the package is still running after the
    workload was supposed to end, `am force-stop` is issued and checked again.
    """
    shell = transport.shell
    alive = remote_process_alive(shell, package)
    record: Dict[str, Any] = {"alive_after_local_exit": alive,
                              "force_stop_sent": False,
                              "alive_after_force_stop": alive}
    if alive:
        shell(f"am force-stop {package}", check=False)
        record["force_stop_sent"] = True
        record["alive_after_force_stop"] = remote_process_alive(shell, package)
    return record


# ---------------------------------------------------------------------------
# the sample stream
# ---------------------------------------------------------------------------

def _read_process(shell, package: str) -> Tuple[List[int], Optional[int]]:
    """(pids of the package, utime+stime of the first one in clock ticks).

    The list is kept whole: a package with several processes has several
    counters, and subtracting the first one at the end from the first one at the
    start would silently mix lifetimes.  `analyze.py` refuses to attribute CPU in
    that case, so the capture must not throw the information away.
    """
    raw = shell(f"pidof {package}", check=False).split()
    pids = [int(v) for v in raw if v.isdigit()]
    if not pids:
        return [], None
    stat = shell(f"cat /proc/{pids[0]}/stat", check=False).strip()
    if not stat:
        return pids, None
    # The comm field can contain spaces and parentheses; split after the last ')'.
    try:
        fields = stat[stat.rindex(")") + 2:].split()
        ticks = int(fields[11]) + int(fields[12])  # utime (14) and stime (15)
    except (ValueError, IndexError):
        return pids, None
    return pids, ticks


def sample_once(shell, package: str, clock, phase: str) -> Dict[str, Any]:
    """One sample: memory, temperature, device CPU counters and process CPU.

    A field this device cannot report is **absent**, never zero: `analyze.py`
    distinguishes "0 kB" from "no reading" and must keep doing so.  `phase` says
    which part of the experiment the sample belongs to.
    """
    row: Dict[str, Any] = {"phase": phase, "ts_mono": clock(), "ts_wall": time.time()}
    mem = shell(f"dumpsys meminfo {package}", check=False)
    for line in mem.splitlines():
        stripped = line.strip()
        if stripped.startswith("TOTAL PSS:"):
            parts = stripped.replace(":", " ").split()
            if len(parts) >= 3 and parts[2].isdigit():
                row["pss_kb"] = int(parts[2])
        if "TOTAL RSS" in stripped:
            parts = stripped.replace(":", " ").split()
            idx = parts.index("RSS") if "RSS" in parts else -1
            if 0 <= idx and idx + 1 < len(parts) and parts[idx + 1].isdigit():
                row["rss_kb"] = int(parts[idx + 1])
    zones = thermal_snapshot(shell)
    row["zones"] = zones
    temps = []
    for zone in zones:
        raw = zone["raw"].lstrip("-")
        if raw.isdigit():
            temps.append(int(zone["raw"]))
    if temps:
        peak = max(temps, key=abs)
        row["temp_c"] = peak / 1000.0 if abs(peak) > 1000 else float(peak)
    struct = shell("cat /proc/stat", check=False)
    if struct:
        row["proc_stat"] = struct
    pids, ticks = _read_process(shell, package)
    if pids:
        row["pids"] = pids
        row["pid"] = pids[0]
    if ticks is not None:
        row["proc_cpu_ticks"] = ticks
    return row


def _monotonic_now() -> float:
    return time.monotonic()


def _clock_stamps(clock) -> Tuple[float, float]:
    """The host monotonic and wall instants, read once and together.

    Wrapped in a step by the caller: a host clock that raises must be recorded as
    a failed teardown step, not abort the rest of the teardown before the recorder
    is stopped.
    """
    return clock(), time.time()


def _still_running(workload) -> bool:
    """Ask the local workload process for its state, behind the step machinery.

    `Popen.poll()` can raise -- a closed pipe, a transport that died between the
    load and the teardown -- and it used to be called directly inside `_teardown`,
    outside `steps.run`.  An exception there escaped the teardown, so the recorder
    was never stopped.  The answer is the same; what changes is where the failure
    is reported.
    """
    return workload.poll() is None


def _terminate(workload) -> None:
    workload.terminate()
    try:
        workload.wait(timeout=10)
    except subprocess.TimeoutExpired:
        workload.kill()
        workload.wait(timeout=10)


def capture(args: argparse.Namespace, transport: Optional[Transport] = None,
            clock=_monotonic_now, sleep=time.sleep) -> int:
    out_dir = args.out
    os.makedirs(out_dir, exist_ok=True)
    if transport is None:
        transport = Transport(args.serial)
    shell = transport.shell
    steps = _Steps()

    identity = device_identity(shell)
    with open(os.path.join(out_dir, "device.json"), "w", encoding="utf-8") as fh:
        json.dump(identity, fh, indent=2, sort_keys=True)
    shutil.copyfile(DEFAULT_CONFIG, os.path.join(out_dir, "config.pbtx"))

    # Synchronise the two clocks before anything is traced: these pairs bracket the
    # whole experiment, and two more are taken at its end.
    sync_before = [p for p in (clock_point(shell, clock) for _ in range(3)) if p]
    baseline = sample_once(shell, args.package, clock, BASELINE)

    warmup_s: Optional[float] = None
    if args.warmup:
        t0 = clock()
        transport.shell(args.workload)
        warmup_s = clock() - t0

    st: Dict[str, Any] = {
        "started": None, "remote": None, "samples": [], "timed_out": False,
        "start_mono": None, "end_mono": None,
        "start_wall": None, "end_wall": None,
        "boot_start_read": None, "boot_end_read": None, "post": None,
        "sync": [], "clock_fit": {"reliable": False, "reason": "not fitted"},
        "trace": {"bytes": 0}, "abort_reason": None, "remote_state": {},
    }
    primary: Optional[BaseException] = None

    def _teardown() -> None:
        """Release everything this capture started, whatever else failed."""
        remote = st["remote"]
        if remote is not None:
            # The state check is a step like any other: if `poll()` raises, the
            # recorder below must still be stopped.  An unknown state is not
            # treated as "exited" -- the process is one this capture started, so a
            # terminate attempt is safe and is recorded rather than skipped.
            _checked, running = steps.run(
                "checking whether the local workload is still running",
                _still_running, remote)
            if _checked and running:
                steps.run("terminating the local workload process", _terminate, remote)
            elif not _checked:
                steps.run("terminating the local workload process (state unknown)",
                          _terminate, remote)
        _ok, stamps = steps.run("reading the host clock at the end of the run",
                                _clock_stamps, clock)
        if stamps is not None:
            st["end_mono"], st["end_wall"] = stamps
        _ok, st["post"] = steps.run("taking the post sample", sample_once, shell,
                                    args.package, clock, POST)
        for _ in range(2):
            _ok, point = steps.run("reading a (host, device) clock pair", clock_point,
                                   shell, clock)
            if point:
                st["sync"].append(point)
        _ok, fitted = steps.run("fitting the host/device clock mapping",
                                fit_clock, [*sync_before, *st["sync"]])
        if _ok and isinstance(fitted, dict):
            st["clock_fit"] = fitted
        else:
            st["clock_fit"] = {
                "reliable": False, "points": [],
                "reason": ("the clock fit failed: no mapping is published for this "
                           "run (see teardown_errors)")}
        if not st["sync"]:
            # A fit on pre-load pairs alone extrapolates over the load without
            # ever checking it across that span; that is not a reliable mapping.
            # This reason dominates any earlier one, so it is kept as the message.
            st["clock_fit"].update({
                "reliable": False,
                "reason": ("no clock pair was read after the load: the mapping is "
                           "not checked across the interval it would describe")})
        _ok, st["boot_end_read"] = steps.run(
            "reading /proc/uptime after the load", device_boot_ns, shell)
        if st["started"] is not None:
            if st["remote"] is None:
                # The workload never ran: do not pull a trace that describes an
                # idle device, but do stop the recorder this capture started.
                _ok, st["abort_reason"] = steps.run(
                    "stopping the recorder after a failed start", abort_trace,
                    transport, st["started"])
                if st["abort_reason"]:
                    steps.errors.append(f"recorder cleanup: {st['abort_reason']}")
            else:
                _ok, trace = steps.run("stopping the recorder", stop_trace,
                                       transport, st["started"], out_dir)
                if _ok and trace:
                    st["trace"] = trace
        if st["remote"] is not None:
            _ok, state = steps.run("confirming the remote workload stopped",
                                   stop_remote_workload, transport, args.package)
            st["remote_state"] = state or {"alive_after_force_stop": None}
        else:
            # No workload was ever launched: force-stopping the package would act
            # on a process this capture did not start.
            st["remote_state"] = {"alive_after_local_exit": None,
                                  "force_stop_sent": False,
                                  "alive_after_force_stop": None,
                                  "checked": False}

    try:
        st["started"] = start_trace(transport, DEFAULT_CONFIG)
        st["start_mono"], st["start_wall"] = clock(), time.time()
        _ok, st["boot_start_read"] = steps.run(
            "reading /proc/uptime before the load", device_boot_ns, shell)
        try:
            st["remote"] = transport.popen_shell(
                args.workload,
                os.path.join(out_dir, "workload.stdout"),
                os.path.join(out_dir, "workload.stderr"))
        except Exception as exc:
            raise RuntimeError(f"the workload could not be started: {exc}") from exc
        next_tick = clock()
        while True:
            now = clock()
            if st["remote"].poll() is not None:
                break
            if now - st["start_mono"] >= args.duration:
                st["timed_out"] = True
                _terminate(st["remote"])
                break
            if now >= next_tick:
                st["samples"].append(sample_once(shell, args.package, clock, WORKLOAD))
                next_tick += args.interval
            # Wake for the next sample, and never later than a quarter second, so
            # the end of a short workload is noticed instead of overshooting by a
            # whole sampling interval.
            wake_at = min(next_tick, clock() + 0.25)
            sleep(max(0.0, wake_at - clock()))
    except BaseException as exc:   # noqa: BLE001 - teardown must run for any failure
        primary = exc
    finally:
        _teardown()

    samples: List[Dict[str, Any]] = st["samples"]
    remote: Optional[subprocess.Popen] = st["remote"]
    clock_fit: Dict[str, Any] = st["clock_fit"]
    start_mono, end_mono = st["start_mono"], st["end_mono"]
    _ok, window = steps.run("deriving the measurement window", measurement_window,
                            clock_fit, start_mono, end_mono,
                            st["boot_start_read"], st["boot_end_read"])
    if not _ok or not isinstance(window, dict):
        # The recorder is already stopped at this point; a failure here must not
        # cost the run its record either, so the window is published as absent.
        window = {"source": "unavailable", "definition": None,
                  "start_boot_ns": None, "end_boot_ns": None,
                  "start_host_mono": start_mono, "end_host_mono": end_mono,
                  "start_boot_read_ns": st["boot_start_read"],
                  "end_boot_read_ns": st["boot_end_read"],
                  "uncertainty_budget_ms": None, "uncertainty_terms": {},
                  "includes": [], "excludes": [],
                  "not_claimed": "no window could be derived for this run"}

    _ok, _written = steps.run("writing samples.jsonl", _write_samples, out_dir,
                              [row for row in (baseline, *samples, st["post"])
                               if row is not None])

    workload_exit = remote.returncode if remote is not None else None
    rejection = None
    if st["timed_out"]:
        rejection = f"workload exceeded the maximum duration of {args.duration} s"
    elif primary is not None:
        rejection = f"capture failed before the load completed: {primary}"
    elif workload_exit != 0:
        rejection = f"workload exited with status {workload_exit}"
    elif len(samples) < 2:
        rejection = (f"only {len(samples)} sample(s) during the workload: a load shorter "
                     f"than the {args.interval} s sampling interval has no delta to "
                     f"measure")
    remote_state = st["remote_state"] or {}
    if remote_state.get("alive_after_force_stop"):
        rejection = (rejection + "; " if rejection else "") + \
            f"the package {args.package} was still running after force-stop"
    if steps.errors:
        rejection = (rejection + "; " if rejection else "") + \
            "teardown did not complete: " + "; ".join(steps.errors)

    app_pids = sorted({pid for s in samples
                       for pid in (s.get("pids") or ([s["pid"]] if s.get("pid") is not None else []))})
    started = st["started"] or {}
    run = {
        "label": args.label,
        "package": args.package,
        "workload": args.workload,
        "workload_exit": workload_exit,
        "timeout": st["timed_out"],
        "rejected": rejection,
        "warmup": bool(args.warmup),
        "warmup_s": warmup_s,
        "start_wall": st["start_wall"],
        "end_wall": st["end_wall"],
        "work_start_mono": start_mono,
        "work_end_mono": end_mono,
        "work_s": ((end_mono - start_mono)
                   if start_mono is not None and end_mono is not None else None),
        "work_start_boot_ns": window["start_boot_ns"],
        "work_end_boot_ns": window["end_boot_ns"],
        "measurement_window": window,
        "clock_sync": clock_fit,
        "duration_max_s": args.duration,
        "interval_s": args.interval,
        # `samples` counts the samples that describe the workload; the baseline and
        # post readings are kept but counted separately.
        "samples": len(samples),
        "samples_total": len(samples) + 2,
        "samples_baseline": 1,
        "samples_post": 1,
        "sample_span_s": (samples[-1]["ts_mono"] - samples[0]["ts_mono"]) if samples else 0.0,
        "clock_ticks": identity.get("clock_ticks"),
        "app_pids": app_pids,
        "remote_workload": remote_state,
        "trace_pid": started.get("pid"),
        "trace_bytes": st["trace"].get("bytes", 0),
        "teardown_errors": list(steps.errors),
        "config": DEFAULT_CONFIG,
    }
    _ok, _written = steps.run("writing run.json", _write_json, out_dir, "run.json", run)

    if primary is not None:
        if not isinstance(primary, Exception):
            raise primary
        detail = f"capture failed: {primary}"
        if steps.errors:
            detail += "; teardown also failed: " + "; ".join(steps.errors)
        raise RuntimeError(detail) from primary
    if steps.errors:
        raise RuntimeError("capture finished but its teardown did not: "
                           + "; ".join(steps.errors))

    span = f" in {run['work_s']:.1f} s" if run["work_s"] is not None else ""
    print(f"captured {len(samples)} workload samples{span} into {out_dir}")
    if rejection:
        print(f"run rejected: {rejection}", file=sys.stderr)
        return 1
    return 0


def _write_json(out_dir: str, name: str, payload: Dict[str, Any]) -> str:
    path = os.path.join(out_dir, name)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2, sort_keys=True)
    return path


def _write_samples(out_dir: str, rows: Sequence[Dict[str, Any]]) -> str:
    path = os.path.join(out_dir, "samples.jsonl")
    with open(path, "w", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row, sort_keys=True) + "\n")
    return path


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--serial", required=True)
    parser.add_argument("--label", required=True)
    parser.add_argument("--package", required=True)
    parser.add_argument("--workload", required=True,
                        help="device shell command, with `atrace` task markers")
    parser.add_argument("--duration", type=float, default=120.0,
                        help="maximum workload duration in seconds; the run is "
                             "rejected if the workload is still running at this point")
    parser.add_argument("--interval", type=float, default=1.0,
                        help="sampling period in seconds while the workload runs")
    parser.add_argument("--warmup", action="store_true",
                        help="run the workload once and discard it; recorded in run.json")
    parser.add_argument("--out", required=True)
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    return capture(build_parser().parse_args(argv))


if __name__ == "__main__":
    raise SystemExit(main())
