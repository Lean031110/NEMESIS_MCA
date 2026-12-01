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
               timeout_s: float = 60.0) -> Dict[str, Any]:
    """Stop the recorder **we started**, wait for it, pull the file and check it.

    Sending `kill -INT` is a request, not a completion.  The function requires the
    pid to disappear, the file to stop growing and the pulled copy to be non-empty
    and not shorter than the last size the device reported.  If any of those does
    not happen within `timeout_s`, it escalates to `kill -9` on the same pid and
    raises: an unfinished trace is an error, not a smaller measurement.

    `kill -INT <pid>` targets one process.  A broad `pkill perfetto` could stop a
    trace that belonged to another session on the same device.
    """
    shell = transport.shell
    pid = started["pid"]
    errors: List[str] = []
    shell(f"kill -INT {pid}", check=False)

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
    while time.monotonic() < deadline:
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
        errors.append(f"the trace file did not stop growing within {timeout_s:.0f} s")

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

def remote_process_alive(shell, package: str) -> Optional[bool]:
    """Whether `package` still has a process on the device, or None if unknown."""
    try:
        raw = shell(f"pidof {package}", check=False).strip()
    except Exception:  # pragma: no cover - transport failure
        return None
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

    started = start_trace(transport, DEFAULT_CONFIG)
    samples: List[Dict[str, Any]] = []
    timed_out = False
    start_mono = end_mono = clock()
    start_wall = end_wall = time.time()
    boot_start = boot_end = None
    clock_fit: Dict[str, Any] = {"reliable": False, "reason": "not fitted"}
    remote: Optional[subprocess.Popen] = None
    aborted = False
    try:
        start_mono, start_wall = clock(), time.time()
        boot_start = device_boot_ns(shell)
        try:
            remote = transport.popen_shell(
                args.workload,
                os.path.join(out_dir, "workload.stdout"),
                os.path.join(out_dir, "workload.stderr"))
        except Exception as exc:
            aborted = True
            cleanup = abort_trace(transport, started)
            raise RuntimeError(f"the workload could not be started: {exc}"
                               + (f"; recorder cleanup: {cleanup}" if cleanup else ""))
        next_tick = clock()
        while True:
            now = clock()
            if remote.poll() is not None:
                break
            if now - start_mono >= args.duration:
                timed_out = True
                _terminate(remote)
                break
            if now >= next_tick:
                samples.append(sample_once(shell, args.package, clock, WORKLOAD))
                next_tick += args.interval
            # Wake for the next sample, and never later than a quarter second, so
            # the end of a short workload is noticed instead of overshooting by a
            # whole sampling interval.
            wake_at = min(next_tick, clock() + 0.25)
            sleep(max(0.0, wake_at - clock()))
    finally:
        if remote is not None and remote.poll() is None:
            _terminate(remote)
        end_mono, end_wall = clock(), time.time()
        boot_end = device_boot_ns(shell)
        post = sample_once(shell, args.package, clock, POST)
        sync_after = [p for p in (clock_point(shell, clock) for _ in range(2)) if p]
        clock_fit = fit_clock([*sync_before, *sync_after])
        # The recorder was already stopped on the failure path; do not try to stop
        # it twice, which would hide the original error behind a second one.
        trace = {"bytes": 0} if aborted else stop_trace(transport, started, out_dir)

    remote_state = stop_remote_workload(transport, args.package)

    with open(os.path.join(out_dir, "samples.jsonl"), "w", encoding="utf-8") as fh:
        for row in (baseline, *samples, post):
            fh.write(json.dumps(row, sort_keys=True) + "\n")

    workload_exit = remote.returncode if remote is not None else None
    rejection = None
    if timed_out:
        rejection = f"workload exceeded the maximum duration of {args.duration} s"
    elif workload_exit != 0:
        rejection = f"workload exited with status {workload_exit}"
    elif len(samples) < 2:
        rejection = (f"only {len(samples)} sample(s) during the workload: a load shorter "
                     f"than the {args.interval} s sampling interval has no delta to "
                     f"measure")
    if remote_state.get("alive_after_force_stop"):
        rejection = (rejection + "; " if rejection else "") + \
            f"the package {args.package} was still running after force-stop"

    app_pids = sorted({pid for s in samples
                       for pid in (s.get("pids") or ([s["pid"]] if s.get("pid") is not None else []))})
    run = {
        "label": args.label,
        "package": args.package,
        "workload": args.workload,
        "workload_exit": workload_exit,
        "timeout": timed_out,
        "rejected": rejection,
        "warmup": bool(args.warmup),
        "warmup_s": warmup_s,
        "start_wall": start_wall,
        "end_wall": end_wall,
        "work_start_mono": start_mono,
        "work_end_mono": end_mono,
        "work_s": end_mono - start_mono,
        "work_start_boot_ns": boot_start,
        "work_end_boot_ns": boot_end,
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
        "trace_pid": started["pid"],
        "trace_bytes": trace["bytes"],
        "config": DEFAULT_CONFIG,
    }
    with open(os.path.join(out_dir, "run.json"), "w", encoding="utf-8") as fh:
        json.dump(run, fh, indent=2, sort_keys=True)
    print(f"captured {len(samples)} workload samples in {run['work_s']:.1f} s into {out_dir}")
    if rejection:
        print(f"run rejected: {rejection}", file=sys.stderr)
        return 1
    return 0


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
