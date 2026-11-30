"""Derive the metrics of one Android measurement run from its raw artefacts.

The rule of this module is the one in `docs/experiments/ANDROID_MEASUREMENT_PROTOCOL.md`
§4: every number in `metrics.json` carries its method, its window and its source,
and a magnitude that this device cannot measure is reported as `available: false`
with a reason -- never as a zero.

The parsers are pure functions over the text `adb` produces, so they can be tested
without a phone.  The trace queries need the `perfetto` python package and a trace
file; without either, the energy section says so.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

TASK_SLICE_PREFIX = ("task_begin", "task_end")


def percentiles(values: Sequence[float], qs: Sequence[float]) -> Dict[str, float]:
    """Linear-interpolation quantiles, the definition `numpy.percentile` uses.

    Written out so the numbers do not depend on which numpy the analysis machine
    happens to have: a published p95 that changes with the analyst's environment
    is not a measurement.
    """
    data = sorted(float(v) for v in values)
    if not data:
        raise ValueError("no observations")
    out: Dict[str, float] = {}
    for q in qs:
        if not 0.0 <= q <= 1.0:
            raise ValueError(f"quantile out of range: {q}")
        pos = q * (len(data) - 1)
        low = int(pos)
        high = min(low + 1, len(data) - 1)
        frac = pos - low
        out[f"p{round(q * 100):g}"] = data[low] + (data[high] - data[low]) * frac
    return out


def parse_meminfo_total(text: str) -> Optional[Dict[str, int]]:
    """`TOTAL PSS` / `TOTAL RSS` from `dumpsys meminfo <pkg>`, in kB.

    The rows look like::

        TOTAL PSS:   183456            TOTAL RSS:   402188       TOTAL SWAP PSS:     1204
        TOTAL:       ....

    On Android 12+ the same line can be split across the two totals; both forms
    are accepted, and a line that has neither returns None instead of guessing.
    """
    pss = rss = None
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("TOTAL PSS:") or stripped.startswith("TOTAL:"):
            parts = stripped.replace(":", " ").split()
            values = {}
            for i, token in enumerate(parts[:-1]):
                if token == "PSS" and parts[i + 1].isdigit():
                    values.setdefault("pss", int(parts[i + 1]))
                if token == "RSS" and parts[i + 1].isdigit():
                    values.setdefault("rss", int(parts[i + 1]))
            if "pss" in values and pss is None:
                pss = values["pss"]
            if "rss" in values and rss is None:
                rss = values["rss"]
        if pss is not None and rss is not None:
            break
    if pss is None and rss is None:
        return None
    return {"pss_kb": pss or 0, "rss_kb": rss or 0}


def parse_proc_stat(text: str) -> Dict[str, List[int]]:
    """`/proc/stat` CPU lines as {cpu: [user, nice, system, idle, iowait, irq, softirq, steal]}."""
    out: Dict[str, List[int]] = {}
    for line in text.splitlines():
        parts = line.split()
        if not parts or not parts[0].startswith("cpu"):
            continue
        out[parts[0]] = [int(v) for v in parts[1:9]]
    return out


def cpu_delta_seconds(before: Dict[str, List[int]], after: Dict[str, List[int]]) -> Dict[str, Any]:
    """Busy/idle seconds per CPU between two `/proc/stat` readings.

    The clock tick is assumed to be 100 Hz (`USER_HZ` on Android); the assumption
    is recorded in the result so a reader can re-scale it if a device differs.
    """
    hz = 100
    # The aggregate `cpu` line is the sum of the per-CPU lines: adding both would
    # count every tick twice.  Per-CPU lines win when they exist, because the
    # protocol asks for load per core; a kernel that reports only `cpu` still
    # yields a total.
    names = [name for name in before if name != "cpu"] or ["cpu"]
    per_cpu: Dict[str, Dict[str, float]] = {}
    for name in names:
        start = before[name]
        end = after.get(name)
        if not end:
            continue
        delta = [(b - a) for a, b in zip(start, end)]
        if any(d < 0 for d in delta):
            raise ValueError(f"{name}: counters went backwards between readings")
        total = sum(delta)
        idle = delta[3] + (delta[4] if len(delta) > 4 else 0)
        per_cpu[name] = {"total_s": total / hz, "idle_s": idle / hz,
                         "busy_s": (total - idle) / hz}
    total_s = sum(v["total_s"] for v in per_cpu.values())
    busy_s = sum(v["busy_s"] for v in per_cpu.values())
    return {"per_cpu": per_cpu, "total_s": total_s, "busy_s": busy_s,
            "utilization": (busy_s / total_s) if total_s else None,
            "assumed_hz": hz}


def parse_thermal_zones(text: str) -> List[Dict[str, Any]]:
    """`/sys/class/thermal/thermal_zone*` dumped by the capturer, one zone per line.

    Each line is `zone type temp`; temperature may be in millidegrees (the ABI) or
    already in degrees, and the convention is detected from the magnitude instead
    of being assumed.
    """
    zones: List[Dict[str, Any]] = []
    for line in text.splitlines():
        parts = line.split(None, 2)
        if len(parts) != 3:
            continue
        zone, kind, raw = parts
        try:
            temp = float(raw.strip())
        except ValueError:
            continue
        celsius = temp / 1000.0 if abs(temp) > 1000 else temp
        if not -40.0 <= celsius <= 150.0:
            continue
        zones.append({"zone": zone, "type": kind, "celsius": celsius})
    return zones


def energy_from_rail_rows(rows: Iterable[Sequence[Any]]) -> Optional[Dict[str, Any]]:
    """Energy in microjoules per rail from `(rail, first_uws, last_uws)` rows.

    Power rail counters are cumulative since boot, so the energy of a window is the
    difference between its ends.  Rails whose counter did not move are reported as
    zero *measured* energy, which is different from no rail at all: the caller
    decides availability, this function only does the arithmetic.
    """
    rails: Dict[str, float] = {}
    for row in rows:
        rail, first, last = row[0], row[1], row[2]
        if first is None or last is None:
            continue
        delta = float(last) - float(first)
        if delta < 0:
            raise ValueError(f"rail {rail}: counter reset inside the window")
        rails[str(rail)] = delta
    if not rails:
        return None
    return {"per_rail_uj": rails, "total_uj": sum(rails.values())}


def metrics_from_samples(samples: Sequence[Dict[str, Any]],
                         device: Dict[str, Any],
                         operations: Optional[int] = None) -> Dict[str, Any]:
    """Build `metrics.json` from the sample stream and the device description.

    Only magnitudes this protocol defines are emitted, and each one declares how it
    was obtained.  Percentiles are withheld below 100 operations: a p99 over fewer
    observations is not a tail, it is the maximum with a better name.
    """
    pss = [s["pss_kb"] for s in samples if s.get("pss_kb")]
    rss = [s["rss_kb"] for s in samples if s.get("rss_kb")]
    temps = [s["temp_c"] for s in samples if s.get("temp_c") is not None]
    metrics: Dict[str, Any] = {}

    metrics["memory"] = {
        "pss_kb": {"max": max(pss) if pss else None, "median": percentiles(pss, [0.5])["p50"] if pss else None},
        "rss_kb": {"max": max(rss) if rss else None, "median": percentiles(rss, [0.5])["p50"] if rss else None},
        "samples": len(pss),
        "method": "dumpsys meminfo <pkg>, sampled once per second",
        "available": bool(pss),
        "reason": None if pss else "dumpsys meminfo did not return a TOTAL PSS line",
    }

    if temps:
        initial, peak = temps[0], max(temps)
        metrics["temperature"] = {
            "initial_c": initial, "max_c": peak, "samples": len(temps),
            "method": "thermal_zone*/temp, sampled once per second",
            "available": True,
        }
    else:
        metrics["temperature"] = {"available": False,
                                  "reason": "no readable thermal zone in this device"}

    ops = [s["op_ms"] for s in samples if s.get("op_ms") is not None]
    if len(ops) >= 100:
        q = percentiles(ops, [0.5, 0.95, 0.99])
        metrics["latency_operation"] = {
            "p50_ms": q["p50"], "p95_ms": q["p95"], "p99_ms": q["p99"],
            "n": len(ops), "method": "atrace slice task_begin/task_end, wall clock",
            "available": True,
        }
    elif ops:
        metrics["latency_operation"] = {
            "available": False, "n": len(ops),
            "reason": "fewer than 100 operations: a percentile is not published",
            "median_ms": percentiles(ops, [0.5])["p50"],
        }
    else:
        metrics["latency_operation"] = {"available": False,
                                        "reason": "the workload emitted no task slices"}

    energy = device.get("energy")
    if energy and energy.get("total_uj") is not None:
        per_op = (energy["total_uj"] / operations) if operations else None
        metrics["energy_per_operation"] = {
            "value_uj": per_op, "total_uj": energy["total_uj"],
            "rails_uj": energy["per_rail_uj"], "operations": operations,
            "method": "ODPM power rails integrated over the workload window",
            "available": per_op is not None,
            "reason": None if per_op else "operations unknown: no per-operation energy",
        }
    else:
        metrics["energy_per_operation"] = {
            "value_uj": None, "available": False,
            "reason": (energy or {}).get("reason", "no ODPM power rails exposed by this device"),
        }
    return metrics


def read_samples(path: str) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


# --------------------------------------------------------------------------
# Optional trace queries.  Imported lazily: the protocol must be runnable (and
# testable) on a machine without the perfetto package and without a trace.
# --------------------------------------------------------------------------

def query_trace(trace_path: str) -> Dict[str, Any]:
    """Energy per rail and CPU time from a Perfetto trace, if it can be read.

    Returns a dict with `available` and, when it is false, the reason.  The SQL uses
    the stdlib module `android.power_rails`, which exists only where the module is
    populated; an empty table is the honest answer "this device has no rails", not
    an error.
    """
    try:
        from perfetto.trace_processor import TraceProcessor  # type: ignore
    except Exception as exc:  # pragma: no cover - depends on the analyst machine
        return {"available": False,
                "reason": f"perfetto python package not installed: {exc}"}

    sql_rails = """
        INCLUDE PERFETTO MODULE android.power_rails;
        SELECT power_rail_name, MIN(energy_since_boot), MAX(energy_since_boot_at_end)
        FROM android_power_rails_counters
        GROUP BY power_rail_name
    """
    try:
        with TraceProcessor(trace=trace_path) as tp:  # pragma: no cover - needs a trace
            rows = list(tp.query(sql_rails))
    except Exception as exc:  # pragma: no cover - needs a trace
        return {"available": False, "reason": f"trace could not be read: {exc}"}
    if not rows:  # pragma: no cover - needs a trace
        return {"available": False,
                "reason": "the trace contains no power rail counters"}
    energy = energy_from_rail_rows(
        [(r.power_rail_name, r[1], r[2]) for r in rows])  # pragma: no cover
    energy["available"] = True  # pragma: no cover
    return energy  # pragma: no cover


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--run-dir", required=True)
    parser.add_argument("--out", default=None)
    args = parser.parse_args(argv)

    device_path = os.path.join(args.run_dir, "device.json")
    samples_path = os.path.join(args.run_dir, "samples.jsonl")
    trace_path = os.path.join(args.run_dir, "trace.perfetto-trace")
    if not os.path.exists(samples_path):
        print(f"missing samples: {samples_path}", file=sys.stderr)
        return 2
    with open(device_path, encoding="utf-8") as fh:
        device = json.load(fh)
    if os.path.exists(trace_path):
        device["energy"] = query_trace(trace_path)
    else:
        device["energy"] = {"reason": "no trace in the run directory"}
    operations = device.get("operations")
    metrics = metrics_from_samples(read_samples(samples_path), device, operations)
    metrics["device"] = {k: device.get(k) for k in
                         ("model", "soc", "ram_gb", "android", "build", "nproc", "odpm")}
    out = args.out or os.path.join(args.run_dir, "metrics.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(metrics, fh, indent=2, sort_keys=True)
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
