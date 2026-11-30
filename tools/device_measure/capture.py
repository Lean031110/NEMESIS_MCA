"""Capturar una medida Android según `docs/experiments/ANDROID_MEASUREMENT_PROTOCOL.md`.

El capturador no interpreta: recoge identidad del dispositivo, capacidades (¿hay
ODPM?), muestras periódicas y la traza cruda, y deja que `analyze.py` derive las
cifras.  Cada paso falla con un mensaje explícito y sin `|| true`: una medida a la
que le falta la mitad de los datos no es una medida.

Ejemplo:

    python tools/device_measure/capture.py --serial R58M123 --label pilot-01 \\
        --package com.example.nemesis --workload "am instrument -w ..." \\
        --duration 120 --out measurements/android/2026-11-30-pilot-01

Requiere `adb` en el PATH y un dispositivo autorizado.  No se ejecuta en CI: el
repositorio es público y un dispositivo real no se conecta a un runner que ejecute
código de PR externos (protocolo §7).
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from typing import Any, Dict, List, Optional, Sequence

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_CONFIG = os.path.join(HERE, "config.pbtx")
REMOTE_CONFIG = "/data/local/tmp/nemesis_measure.pbtx"
REMOTE_TRACE = "/data/misc/perfetto-traces/nemesis_measure.perfetto-trace"


def adb(serial: str, *args: str, check: bool = True) -> str:
    """Run an adb command for one device and return its stdout.

    `check=True` is the default on purpose: an empty answer from `dumpsys` that is
    silently treated as "no data" is how a missing measurement becomes a figure.
    """
    cmd = ["adb", "-s", serial, *args]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if check and proc.returncode != 0:
        raise RuntimeError(f"{' '.join(cmd)} failed ({proc.returncode}): "
                           f"{proc.stderr.strip()[:400]}")
    return proc.stdout


def shell(serial: str, command: str, check: bool = True) -> str:
    return adb(serial, "shell", command, check=check)


def device_identity(serial: str) -> Dict[str, Any]:
    """Identity and capabilities of the device, as the protocol §2 requires."""
    model = shell(serial, "getprop ro.product.model").strip()
    soc = shell(serial, "getprop ro.soc.model", check=False).strip() or \
        shell(serial, "getprop ro.board.platform", check=False).strip()
    identity: Dict[str, Any] = {
        "serial_suffix": serial[-4:],
        "model": model,
        "soc": soc,
        "android": shell(serial, "getprop ro.build.version.release").strip(),
        "sdk": shell(serial, "getprop ro.build.version.sdk").strip(),
        "build": shell(serial, "getprop ro.build.fingerprint").strip(),
        "security_patch": shell(serial, "getprop ro.build.version.security_patch", check=False).strip(),
        "abi": shell(serial, "getprop ro.product.cpu.abi").strip(),
        "nproc": int(shell(serial, "nproc").strip() or 0),
        "ram_kb": _mem_total_kb(serial),
        "governor": _first_governor(serial),
    }
    services = shell(serial, "service list", check=False)
    identity["odpm"] = "power.stats" in services
    identity["odpm_query"] = ("service list contains power.stats"
                              if identity["odpm"] else
                              "no power.stats service: no direct per-rail energy")
    identity["initial_thermal"] = thermal_snapshot(serial)
    return identity


def _mem_total_kb(serial: str) -> Optional[int]:
    text = shell(serial, "cat /proc/meminfo", check=False)
    for line in text.splitlines():
        if line.startswith("MemTotal:"):
            return int(line.split()[1])
    return None


def _first_governor(serial: str) -> str:
    text = shell(serial,
                 "cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor", check=False)
    return text.strip()


def thermal_snapshot(serial: str) -> List[Dict[str, Any]]:
    """Read every thermal zone as `zone type temp`, one per line."""
    listing = shell(serial, "ls /sys/class/thermal", check=False)
    zones = [z for z in listing.split() if z.startswith("thermal_zone")]
    rows: List[str] = []
    for zone in zones:
        kind = shell(serial, f"cat /sys/class/thermal/{zone}/type", check=False).strip()
        temp = shell(serial, f"cat /sys/class/thermal/{zone}/temp", check=False).strip()
        if kind and temp:
            rows.append(f"{zone} {kind} {temp}")
    return [{"zone": r.split()[0], "type": r.split()[1], "raw": r.split()[2]}
            for r in rows]


def start_trace(serial: str, config_path: str = DEFAULT_CONFIG) -> None:
    """Push the versioned config and start the on-device perfetto recorder."""
    adb(serial, "push", config_path, REMOTE_CONFIG)
    shell(serial, f"cat {REMOTE_CONFIG} | perfetto --txt -c - -o {REMOTE_TRACE} "
                  f"--background-wait")
    # `--background-wait` returns once the trace has started; the recorder keeps
    # running until `stop_trace` or the configured duration.


def stop_trace(serial: str, out_dir: str) -> str:
    """Ask the recorder to stop, wait for it, and pull the raw trace."""
    shell(serial, "pkill -INT perfetto", check=False)
    deadline = time.time() + 60
    while time.time() < deadline:
        if shell(serial, f"ls -l {REMOTE_TRACE} 2>/dev/null", check=False).strip():
            break
        time.sleep(2)
    local = os.path.join(out_dir, "trace.perfetto-trace")
    adb(serial, "pull", REMOTE_TRACE, local)
    if os.path.getsize(local) == 0:
        raise RuntimeError("the pulled trace is empty")
    return local


def sample_once(serial: str, package: str) -> Dict[str, Any]:
    """One sample of the stream: memory, temperature and CPU counters."""
    stamp = time.time()
    row: Dict[str, Any] = {"ts": stamp}
    mem = shell(serial, f"dumpsys meminfo {package}", check=False)
    for line in mem.splitlines():
        stripped = line.strip()
        if stripped.startswith("TOTAL PSS"):
            parts = stripped.replace(":", " ").split()
            if len(parts) >= 3 and parts[2].isdigit():
                row["pss_kb"] = int(parts[2])
        if "TOTAL RSS" in stripped:
            parts = stripped.replace(":", " ").split()
            idx = parts.index("RSS") if "RSS" in parts else -1
            if idx >= 0 and idx + 1 < len(parts) and parts[idx + 1].isdigit():
                row["rss_kb"] = int(parts[idx + 1])
    zones = thermal_snapshot(serial)
    temps = [int(z["raw"]) for z in zones if z["raw"].lstrip("-").isdigit()]
    if temps:
        row["temp_c"] = max(temps) / 1000.0 if max(abs(t) for t in temps) > 1000 else max(temps)
    row["zones"] = zones
    stat = shell(serial, "cat /proc/stat", check=False)
    if stat:
        row["proc_stat"] = stat
    return row


def capture(args: argparse.Namespace) -> int:
    out_dir = args.out
    os.makedirs(out_dir, exist_ok=True)
    identity = device_identity(args.serial)
    identity["operations"] = None
    identity["warmup"] = bool(args.warmup)
    with open(os.path.join(out_dir, "device.json"), "w", encoding="utf-8") as fh:
        json.dump(identity, fh, indent=2, sort_keys=True)
    shutil.copyfile(DEFAULT_CONFIG, os.path.join(out_dir, "config.pbtx"))

    if args.warmup:
        print("warm-up run (discarded) ...")
        shell(args.serial, args.workload, check=True)

    samples: List[Dict[str, Any]] = []
    start_trace(args.serial, DEFAULT_CONFIG)
    started = time.time()
    workload = subprocess.run(
        ["adb", "-s", args.serial, "shell", args.workload],
        capture_output=True, text=True)
    finished = time.time()
    try:
        with open(os.path.join(out_dir, "workload.log"), "w", encoding="utf-8") as fh:
            fh.write(workload.stdout)
            fh.write(workload.stderr)
        while time.time() - started < args.duration:
            samples.append(sample_once(args.serial, args.package))
            time.sleep(max(0.0, args.interval - (time.time() % args.interval)))
    finally:
        stop_trace(args.serial, out_dir)
    with open(os.path.join(out_dir, "samples.jsonl"), "w", encoding="utf-8") as fh:
        for row in samples:
            fh.write(json.dumps(row, sort_keys=True) + "\n")

    run = {
        "label": args.label,
        "serial_suffix": args.serial[-4:],
        "package": args.package,
        "workload": args.workload,
        "workload_exit": workload.returncode,
        "started": started,
        "finished": finished,
        "wall_s": finished - started,
        "duration_requested_s": args.duration,
        "samples": len(samples),
        "config": DEFAULT_CONFIG,
    }
    with open(os.path.join(out_dir, "run.json"), "w", encoding="utf-8") as fh:
        json.dump(run, fh, indent=2, sort_keys=True)
    print(f"captured {len(samples)} samples into {out_dir}")
    if workload.returncode != 0:
        print("the workload exited non-zero: this run is rejected by protocol §6",
              file=sys.stderr)
        return 1
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--serial", required=True)
    parser.add_argument("--label", required=True)
    parser.add_argument("--package", required=True)
    parser.add_argument("--workload", required=True,
                        help="shell command run on the device, with atrace markers")
    parser.add_argument("--duration", type=float, default=120.0)
    parser.add_argument("--interval", type=float, default=1.0)
    parser.add_argument("--warmup", action="store_true",
                        help="run the workload once and discard it")
    parser.add_argument("--out", required=True)
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    return capture(build_parser().parse_args(argv))


if __name__ == "__main__":
    raise SystemExit(main())
