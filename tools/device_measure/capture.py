"""Capturar una medida Android según `docs/experiments/ANDROID_MEASUREMENT_PROTOCOL.md`.

El capturador no interpreta: recoge identidad, capacidades, muestras **mientras la
carga se ejecuta** y la traza cruda, y deja que `analyze.py` derive las cifras.

Regla temporal (protocolo §3): la carga de trabajo se lanza **sin bloquear** y las
muestras se toman entre su comienzo y su final; una muestra tomada después de que
la carga terminó no describe la carga.  Todas las duraciones se miden con reloj
monotónico (`time.monotonic`), y se guardan además las referencias de pared
(`CLOCK_REALTIME`) para alinear las muestras con la traza de Perfetto.

Ejemplo:

    python tools/device_measure/capture.py --serial R58M123 --label pilot-01 \\
        --package com.example.nemesis --workload "am instrument -w ..." \\
        --duration 120 --out measurements/android/2026-11-30-pilot-01

`--duration` es la **duración máxima** de la carga.  Si la carga termina antes, la
captura termina con ella y no se siguen tomando muestras de un periodo inactivo;
si se alcanza el límite, la carga se interrumpe, se registra `timeout: true` y la
medida queda rechazada (protocolo §6).

Requiere `adb` en el PATH y un dispositivo autorizado.  No se ejecuta en CI real:
las pruebas de CI usan un transporte simulado (`test_capture.py`).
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
        return subprocess.Popen(self.argv("shell", command), stdout=out, stderr=err)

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


def stop_trace(transport: "Transport", started: Dict[str, Any], out_dir: str,
               timeout_s: float = 60.0) -> str:
    """Stop the recorder **we started**, wait for it, pull the file and check it.

    `kill -INT <pid>` targets one process.  A broad `pkill perfetto` could stop a
    trace that belonged to another session on the same device.
    """
    shell = transport.shell
    pid = started["pid"]
    shell(f"kill -INT {pid}", check=False)
    deadline = time.monotonic() + timeout_s
    last_size = -1
    stable = 0
    zeros = 0
    while time.monotonic() < deadline:
        if pid not in _perfetto_pids(shell):
            break
        time.sleep(0.2)
    while time.monotonic() < deadline:
        raw = shell(f"stat -c %s {started['remote']} 2>/dev/null", check=False).strip()
        size = int(raw) if raw.isdigit() else -1
        if size == 0:
            # The recorder stopped and wrote nothing: wait a moment for the flush,
            # then report it instead of polling for a minute.
            zeros += 1
            if zeros >= 5:
                break
        elif size == last_size and size > 0:
            stable += 1
            if stable >= 2:
                break
        else:
            stable = 0
        last_size = size
        time.sleep(0.2)
    local = os.path.join(out_dir, "trace.perfetto-trace")
    transport.pull(started["remote"], local)
    if not os.path.exists(local):
        raise RuntimeError("the trace file was not pulled")
    size = os.path.getsize(local)
    if size == 0:
        raise RuntimeError("the pulled trace is empty")
    if last_size > 0 and size < last_size:
        raise RuntimeError(f"the pulled trace is truncated: {size} < {last_size} bytes")
    return local


# ---------------------------------------------------------------------------
# the sample stream
# ---------------------------------------------------------------------------

def _read_process_ticks(shell, package: str) -> Tuple[Optional[int], Optional[int]]:
    """(pid, utime+stime in clock ticks) of the workload process, if it exists."""
    pids = shell(f"pidof {package}", check=False).split()
    if not pids or not pids[0].isdigit():
        return None, None
    pid = int(pids[0])
    stat = shell(f"cat /proc/{pid}/stat", check=False).strip()
    if not stat:
        return pid, None
    # The comm field can contain spaces and parentheses; split after the last ')'.
    try:
        fields = stat[stat.rindex(")") + 2:].split()
        ticks = int(fields[11]) + int(fields[12])  # utime (14) and stime (15)
    except (ValueError, IndexError):
        return pid, None
    return pid, ticks


def sample_once(shell, package: str, clock) -> Dict[str, Any]:
    """One sample: memory, temperature, device CPU counters and process CPU.

    A field this device cannot report is **absent**, never zero: `analyze.py`
    distinguishes "0 kB" from "no reading" and must keep doing so.
    """
    row: Dict[str, Any] = {"ts_mono": clock(), "ts_wall": time.time()}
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
    pid, ticks = _read_process_ticks(shell, package)
    if pid is not None:
        row["pid"] = pid
    if ticks is not None:
        row["proc_cpu_ticks"] = ticks
    return row


def _monotonic_now() -> float:
    return time.monotonic()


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
    initial = sample_once(shell, args.package, clock)

    warmup_s: Optional[float] = None
    if args.warmup:
        t0 = clock()
        transport.shell(args.workload)
        warmup_s = clock() - t0

    started = start_trace(transport, DEFAULT_CONFIG)
    start_mono, start_wall = clock(), time.time()
    workload = transport.popen_shell(
        args.workload,
        os.path.join(out_dir, "workload.stdout"),
        os.path.join(out_dir, "workload.stderr"))
    samples: List[Dict[str, Any]] = []
    timed_out = False
    next_tick = clock()
    try:
        while True:
            now = clock()
            if workload.poll() is not None:
                break
            if now - start_mono >= args.duration:
                timed_out = True
                workload.terminate()
                try:
                    workload.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    workload.kill()
                    workload.wait(timeout=10)
                break
            if now >= next_tick:
                samples.append(sample_once(shell, args.package, clock))
                next_tick += args.interval
            # Wake for the next sample, and never later than a quarter second, so
            # the end of a short workload is noticed instead of overshooting by a
            # whole sampling interval.
            wake_at = min(next_tick, clock() + 0.25)
            sleep(max(0.0, wake_at - clock()))
    finally:
        if workload.poll() is None:
            workload.terminate()
            workload.wait(timeout=10)
        end_mono = clock()
        end_wall = time.time()
        final = sample_once(shell, args.package, clock)
        trace_path = stop_trace(transport, started, out_dir)

    with open(os.path.join(out_dir, "samples.jsonl"), "w", encoding="utf-8") as fh:
        for row in (initial, *samples, final):
            fh.write(json.dumps(row, sort_keys=True) + "\n")

    workload_exit = workload.returncode
    rejection = None
    if timed_out:
        rejection = f"workload exceeded the maximum duration of {args.duration} s"
    elif workload_exit != 0:
        rejection = f"workload exited with status {workload_exit}"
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
        "duration_max_s": args.duration,
        "interval_s": args.interval,
        "samples": len(samples),
        "sample_span_s": (samples[-1]["ts_mono"] - samples[0]["ts_mono"]) if samples else 0.0,
        "clock_ticks": identity.get("clock_ticks"),
        "trace_pid": started["pid"],
        "trace_bytes": os.path.getsize(trace_path),
        "config": DEFAULT_CONFIG,
    }
    with open(os.path.join(out_dir, "run.json"), "w", encoding="utf-8") as fh:
        json.dump(run, fh, indent=2, sort_keys=True)
    print(f"captured {len(samples)} samples in {run['work_s']:.1f} s into {out_dir}")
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
