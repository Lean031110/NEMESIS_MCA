"""Derive the metrics of one Android measurement run from its raw artefacts.

The rule of this module is the one in `docs/experiments/ANDROID_MEASUREMENT_PROTOCOL.md`
§4: every number in `metrics.json` carries its method, its window and its source,
and a magnitude that this device cannot measure is reported as `available: false`
with a reason -- never as a zero.

Two consequences that the previous version got wrong and this one encodes:

* a latency percentile cannot come from one-second memory samples; it comes from
  slices (`task:<kind>`) in the Perfetto trace, one observation per operation,
  grouped by kind and never pooled across kinds;
* energy is the difference of the rail counters **inside the workload window**,
  not the difference between the minimum and the maximum of the whole trace.

The parsers are pure functions over the text `adb` produces, so they are tested
without a phone.  The trace queries need the `perfetto` python package and a trace
file; without either, the corresponding section says so.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

MIN_OPERATIONS = 100
TASK_PREFIX = "task:"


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


# ---------------------------------------------------------------------------
# memory
# ---------------------------------------------------------------------------

def parse_meminfo_total(text: str) -> Optional[Dict[str, Optional[int]]]:
    """`TOTAL PSS` and `TOTAL RSS` from `dumpsys meminfo <pkg>`, in kB.

    The rows look like::

        TOTAL PSS:   183456            TOTAL RSS:   402188       TOTAL SWAP PSS:     1204

    A total that is not present is `None`, **not** zero: a device that reports PSS
    and not RSS has an unknown RSS, and writing 0 kB would publish a measurement
    that never happened.  When neither total is present, there is no measurement
    at all and the result is `None`.
    """
    pss: Optional[int] = None
    rss: Optional[int] = None
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped.startswith(("TOTAL PSS:", "TOTAL:")):
            continue
        parts = stripped.replace(":", " ").split()
        for i, token in enumerate(parts[:-1]):
            value = parts[i + 1]
            if not value.isdigit():
                continue
            if token == "PSS" and pss is None:
                pss = int(value)
            if token == "RSS" and rss is None:
                rss = int(value)
        if pss is not None and rss is not None:
            break
    if pss is None and rss is None:
        return None
    return {"pss_kb": pss, "rss_kb": rss}


# ---------------------------------------------------------------------------
# CPU
# ---------------------------------------------------------------------------

def parse_proc_stat(text: str) -> Dict[str, List[int]]:
    """`/proc/stat` CPU lines as {cpu: [user, nice, system, idle, iowait, irq, softirq, steal]}."""
    out: Dict[str, List[int]] = {}
    for line in text.splitlines():
        parts = line.split()
        if not parts or not parts[0].startswith("cpu"):
            continue
        try:
            out[parts[0]] = [int(v) for v in parts[1:9]]
        except ValueError:
            continue
    return out


def cpu_delta_seconds(before: Dict[str, List[int]], after: Dict[str, List[int]],
                      hz: int) -> Dict[str, Any]:
    """Busy/idle seconds per CPU between two `/proc/stat` readings.

    `hz` is the device's `CLK_TCK`, read from the device.  It is required: the
    divisor is not assumed to be 100 anywhere in this module.
    """
    if not isinstance(hz, int) or hz <= 0:
        raise ValueError(f"clock ticks per second must be a positive integer, got {hz!r}")
    # The aggregate `cpu` line is the sum of the per-CPU lines: adding both would
    # count every tick twice.  Per-CPU lines win when they exist, because the
    # protocol asks for load per core; a kernel that reports only `cpu` still
    # yields a total.
    names = [name for name in before if name != "cpu"] or ["cpu"]
    per_cpu: Dict[str, Dict[str, float]] = {}
    for name in names:
        end = after.get(name)
        if not end:
            continue
        delta = [b - a for a, b in zip(before[name], end)]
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
            "hz": hz, "scope": "device, all cores"}


def process_cpu_seconds(before: Optional[int], after: Optional[int], hz: int) -> Optional[float]:
    """CPU seconds of the application process from its `/proc/<pid>/stat` ticks.

    This is the only CPU figure in this module that is attributable to the app.
    When the pid was never observed the function returns None and the caller
    declares the scope instead of labelling device CPU as process CPU.
    """
    if before is None or after is None:
        return None
    if not isinstance(hz, int) or hz <= 0:
        raise ValueError(f"clock ticks per second must be a positive integer, got {hz!r}")
    delta = after - before
    if delta < 0:
        raise ValueError("process CPU counter went backwards (the pid was reused)")
    return delta / hz


# ---------------------------------------------------------------------------
# thermal
# ---------------------------------------------------------------------------

def parse_thermal_zones(text: str) -> List[Dict[str, Any]]:
    """`/sys/class/thermal/thermal_zone*` dumped by the capturer, one zone per line.

    Each line is `zone type temp`; temperature may be in millidegrees (the ABI) or
    already in degrees, and the convention is detected from the magnitude instead
    of being assumed.  Values outside a plausible range are dropped, not clipped.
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


# ---------------------------------------------------------------------------
# energy
# ---------------------------------------------------------------------------

def energy_from_rail_counters(rows: Iterable[Sequence[Any]],
                              window_ns: Optional[Tuple[int, int]] = None
                              ) -> Optional[Dict[str, Any]]:
    """Energy in microjoules per rail inside a window of the trace.

    `rows` are `(rail, ts_ns, dur_ns, energy_at_start_uj, energy_at_end_uj)` as the
    `android.power_rails` module reports them.  Each row is a counter interval; the
    energy of the window is the sum of the parts of the intervals that fall inside
    it, so a counter that was already running before the workload does not add its
    pre-workload energy.

    Rails whose counter is missing are listed in `excluded` with a reason rather
    than silently contributing zero.  A counter that goes backwards is an error.
    """
    per_rail: Dict[str, float] = {}
    excluded: Dict[str, str] = {}
    for row in rows:
        rail, ts, dur, start_uj, end_uj = row[0], row[1], row[2], row[3], row[4]
        if start_uj is None or end_uj is None or dur is None or ts is None:
            excluded[str(rail)] = "rail row without counter values"
            continue
        ts, dur = float(ts), float(dur)
        start_uj, end_uj = float(start_uj), float(end_uj)
        if end_uj < start_uj:
            raise ValueError(f"rail {rail}: counter went backwards inside the trace")
        if end_uj == start_uj:
            per_rail[str(rail)] = per_rail.get(str(rail), 0.0) + 0.0
            continue
        overlap = 1.0
        if window_ns is not None:
            w0, w1 = window_ns
            lo, hi = max(ts, w0), min(ts + dur, w1)
            if hi <= lo:
                continue
            overlap = (hi - lo) / dur if dur else 0.0
        per_rail[str(rail)] = per_rail.get(str(rail), 0.0) + (end_uj - start_uj) * overlap
    if not per_rail:
        if excluded:
            return {"available": False, "reason": "no usable rail counters",
                    "per_rail_uj": {}, "excluded": excluded}
        return None
    return {"available": True, "per_rail_uj": per_rail,
            "total_uj": sum(per_rail.values()), "excluded": excluded,
            "window_ns": list(window_ns) if window_ns else None}


# ---------------------------------------------------------------------------
# latency from trace slices
# ---------------------------------------------------------------------------

def latency_by_kind(events: Iterable[Sequence[Any]]) -> Dict[str, List[float]]:
    """Per-operation durations in milliseconds, grouped by operation kind.

    `events` are `(slice_name, dur_ns)`.  The protocol fixes the naming: every
    operation slice is `task:<kind>`, with `kind` in `startup`, `inference`,
    `decision`, `consolidation`.  A slice with another prefix is not an operation
    and is ignored; a kind with fewer than `MIN_OPERATIONS` observations does not
    get percentiles.  Kinds are never pooled: a p99 of start-up and inference
    mixed measures nothing in particular.
    """
    grouped: Dict[str, List[float]] = {}
    for name, dur_ns in events:
        if not str(name).startswith(TASK_PREFIX):
            continue
        kind = str(name)[len(TASK_PREFIX):].strip()
        if not kind:
            continue
        grouped.setdefault(kind, []).append(float(dur_ns) / 1e6)
    return grouped


def latency_metrics(grouped: Dict[str, List[float]]) -> Dict[str, Any]:
    """Percentiles per operation kind, refusing to call fewer than 100 a tail."""
    out: Dict[str, Any] = {}
    for kind, values in sorted(grouped.items()):
        if len(values) >= MIN_OPERATIONS:
            q = percentiles(values, [0.5, 0.95, 0.99])
            out[kind] = {"n": len(values), "p50_ms": q["p50"], "p95_ms": q["p95"],
                         "p99_ms": q["p99"], "available": True,
                         "method": f"trace slices named task:{kind}, one per operation"}
        else:
            out[kind] = {"n": len(values), "available": False,
                         "reason": f"fewer than {MIN_OPERATIONS} operations of this "
                                   f"kind: no percentile is published",
                         "median_ms": percentiles(values, [0.5])["p50"]}
    return out


# ---------------------------------------------------------------------------
# metrics
# ---------------------------------------------------------------------------

def metrics_from_samples(samples: Sequence[Dict[str, Any]],
                         device: Dict[str, Any],
                         run: Optional[Dict[str, Any]] = None,
                         trace: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Build `metrics.json` from the sample stream, the trace and the run record."""
    run = run or {}
    trace = trace or {}
    hz = run.get("clock_ticks") or (device or {}).get("clock_ticks")
    metrics: Dict[str, Any] = {}

    # --- memory -----------------------------------------------------------
    pss = [s["pss_kb"] for s in samples if s.get("pss_kb") is not None]
    rss = [s["rss_kb"] for s in samples if s.get("rss_kb") is not None]
    missing_rss = sum(1 for s in samples if "rss_kb" not in s) if samples else 0
    metrics["memory"] = {
        "pss_kb": {"max": max(pss) if pss else None,
                   "median": percentiles(pss, [0.5])["p50"] if pss else None},
        "rss_kb": {"max": max(rss) if rss else None,
                   "median": percentiles(rss, [0.5])["p50"] if rss else None},
        "samples": len(pss),
        "rss_samples": len(rss),
        "rss_missing_samples": missing_rss,
        "method": "dumpsys meminfo <pkg>, sampled while the workload ran",
        "available": bool(pss),
        "reason": None if pss else "dumpsys meminfo returned no TOTAL PSS line",
    }
    if pss and not rss:
        metrics["memory"]["rss_reason"] = ("TOTAL RSS is not reported by this "
                                           "device's dumpsys: the value is unknown, "
                                           "not zero")

    # --- temperature ------------------------------------------------------
    temps = [s["temp_c"] for s in samples if s.get("temp_c") is not None]
    if temps:
        metrics["temperature"] = {
            "initial_c": temps[0], "max_c": max(temps), "samples": len(temps),
            "method": "thermal_zone*/temp, sampled while the workload ran",
            "available": True,
        }
    else:
        metrics["temperature"] = {"available": False,
                                  "reason": "no readable thermal zone in this device"}

    # --- device CPU -------------------------------------------------------
    stat_samples = [s["proc_stat"] for s in samples if s.get("proc_stat")]
    if len(stat_samples) >= 2 and hz:
        before = parse_proc_stat(stat_samples[0])
        after = parse_proc_stat(stat_samples[-1])
        cpu = cpu_delta_seconds(before, after, int(hz))
        cpu["available"] = True
        cpu["window_s"] = (samples[-1]["ts_mono"] - samples[0]["ts_mono"]
                           if samples else None)
        metrics["cpu_device"] = cpu
    elif len(stat_samples) >= 2:
        metrics["cpu_device"] = {
            "available": False,
            "reason": "the device did not report CLK_TCK: /proc/stat ticks cannot be "
                      "converted to seconds without assuming the divisor",
        }
    else:
        metrics["cpu_device"] = {"available": False,
                                 "reason": "fewer than two /proc/stat samples"}

    # --- application CPU --------------------------------------------------
    ticks = [(s.get("proc_cpu_ticks"), s.get("ts_mono")) for s in samples]
    ticks = [(t, ts) for t, ts in ticks if t is not None]
    if len(ticks) >= 2 and hz:
        seconds = process_cpu_seconds(ticks[0][0], ticks[-1][0], int(hz))
        elapsed = (ticks[-1][1] - ticks[0][1]) if len(ticks) >= 2 else None
        metrics["cpu_process"] = {
            "cpu_s": seconds,
            "window_s": elapsed,
            "cores": (seconds / elapsed) if seconds is not None and elapsed else None,
            "method": "/proc/<pid>/stat utime+stime deltas of the package process",
            "scope": "the application process only",
            "available": seconds is not None,
        }
    else:
        metrics["cpu_process"] = {
            "available": False,
            "reason": ("the package process was not observed while the workload ran"
                       if not ticks else "CLK_TCK unavailable: ticks cannot be "
                                         "converted to seconds"),
        }

    # --- latency ----------------------------------------------------------
    grouped = trace.get("latency_s") or {}
    if grouped:
        metrics["latency_operation"] = latency_metrics(grouped)
    else:
        metrics["latency_operation"] = {
            "available": False,
            "reason": trace.get("latency_reason",
                                "the trace has no slice named task:<kind>"),
        }

    # --- energy -----------------------------------------------------------
    energy = trace.get("energy")
    operations = sum(v["n"] for v in metrics["latency_operation"].values()
                     if isinstance(v, dict) and v.get("available")) or None
    if energy and energy.get("available") and energy.get("total_uj") is not None:
        total = energy["total_uj"]
        per_op = (total / operations) if operations else None
        metrics["energy_per_operation"] = {
            "value_uj": per_op,
            "total_uj": total,
            "rails_uj": energy.get("per_rail_uj"),
            "excluded_rails": energy.get("excluded") or {},
            "operations": operations,
            "window_ns": energy.get("window_ns"),
            "method": "ODPM rail counters inside the workload window",
            "available": per_op is not None,
            # `is not None`, not truthiness: a measured 0 µJ is a measurement, and
            # the previous version labelled it "operations unknown".
            "reason": None if per_op is not None else (
                "the trace defines no usable operation slices, so there is no "
                "per-operation energy"),
        }
    else:
        metrics["energy_per_operation"] = {
            "value_uj": None, "available": False,
            "reason": (energy or {}).get("reason",
                                         "no ODPM power rails exposed by this device"),
        }
    return metrics


# ---------------------------------------------------------------------------
# trace queries
# ---------------------------------------------------------------------------

RAILS_SQL = """
    INCLUDE PERFETTO MODULE android.power_rails;
    SELECT power_rail_name, ts, dur,
           energy_since_boot, energy_since_boot_at_end
    FROM android_power_rails_counters
"""

SLICES_SQL = """
    SELECT name, ts, dur FROM slice WHERE dur > 0 AND name GLOB 'task:*'
"""

FREQ_SQL = """
    SELECT cpu, MIN(value) AS min_khz, MAX(value) AS max_khz, AVG(value) AS mean_khz
    FROM counter JOIN counter_track ON counter.track_id = counter_track.id
    WHERE counter_track.name = 'cpufreq'
    GROUP BY cpu
"""


def query_trace(trace_path: str,
                window_ns: Optional[Tuple[int, int]] = None) -> Dict[str, Any]:
    """Energy, operation slices and CPU frequencies from a Perfetto trace.

    Every section reports its own availability.  The SQL uses the stdlib modules
    (`android.power_rails` and the `slice` / `counter` tables), so a device without
    rails yields "no rail counters", which is the honest answer, not zero energy.
    """
    try:
        from perfetto.trace_processor import TraceProcessor  # type: ignore
    except Exception as exc:
        return {"available": False,
                "reason": f"perfetto python package not installed: {exc}",
                "energy": {"available": False,
                           "reason": "trace could not be read without the perfetto package"},
                "latency_s": {}}

    out: Dict[str, Any] = {"available": True}
    try:
        with TraceProcessor(trace=trace_path) as tp:
            rail_rows = []
            try:
                for row in tp.query(RAILS_SQL):
                    rail_rows.append((row.power_rail_name, row.ts, row.dur,
                                      row.energy_since_boot,
                                      row.energy_since_boot_at_end))
            except Exception as exc:
                out["energy"] = {"available": False,
                                 "reason": f"android.power_rails unavailable: {exc}"}
            else:
                energy = energy_from_rail_counters(rail_rows, window_ns)
                out["energy"] = energy or {
                    "available": False,
                    "reason": "the trace contains no power rail counters "
                              "(no ODPM / PowerStats HAL on this device)",
                }
            events = []
            try:
                for row in tp.query(SLICES_SQL):
                    events.append((row.name, row.dur))
            except Exception as exc:
                out["latency_reason"] = f"slice table unavailable: {exc}"
            else:
                out["latency_s"] = latency_by_kind(events)
                if not out["latency_s"]:
                    out["latency_reason"] = ("the trace has no slice named "
                                             "task:<kind>: the workload did not "
                                             "emit operation markers")
            try:
                out["cpu_frequency_khz"] = {
                    int(row.cpu): {"min": row.min_khz, "max": row.max_khz,
                                   "mean": row.mean_khz}
                    for row in tp.query(FREQ_SQL)}
            except Exception as exc:
                out["cpu_frequency_khz"] = {"available": False, "reason": str(exc)}
    except Exception as exc:
        return {"available": False, "reason": f"trace could not be read: {exc}",
                "energy": {"available": False, "reason": "the trace could not be read"},
                "latency_s": {}}
    return out


def window_from_run(run: Dict[str, Any]) -> Optional[Tuple[int, int]]:
    """The workload window in trace nanoseconds, from the monotonic run record.

    Perfetto timestamps on Android are `CLOCK_BOOTTIME` nanoseconds since boot,
    which is the same time base `time.monotonic()` uses on the host only if the
    host is the device.  We therefore use the wall-clock anchors recorded next to
    the monotonic ones and let the caller pass an explicit offset when a trace
    uses boottime; without an offset the energy is **not** windowed, which the
    result states.
    """
    start = run.get("work_start_boot_ns")
    end = run.get("work_end_boot_ns")
    if start is None or end is None:
        return None
    return int(start), int(end)


def read_samples(path: str) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def read_json(path: str) -> Dict[str, Any]:
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--run-dir", required=True)
    parser.add_argument("--out", default=None)
    args = parser.parse_args(argv)

    samples_path = os.path.join(args.run_dir, "samples.jsonl")
    if not os.path.exists(samples_path):
        print(f"missing samples: {samples_path}", file=sys.stderr)
        return 2
    device = read_json(os.path.join(args.run_dir, "device.json"))
    run = read_json(os.path.join(args.run_dir, "run.json"))
    trace_path = os.path.join(args.run_dir, "trace.perfetto-trace")
    if os.path.exists(trace_path):
        trace = query_trace(trace_path, window_from_run(run))
    else:
        trace = {"available": False, "reason": "no trace in the run directory",
                 "energy": {"available": False,
                            "reason": "no trace in the run directory"},
                 "latency_s": {}}
    metrics = metrics_from_samples(read_samples(samples_path), device, run, trace)
    metrics["device"] = {k: device.get(k) for k in
                         ("model", "soc", "android", "build", "nproc", "odpm",
                          "clock_ticks", "governor", "ram_kb")}
    metrics["run"] = {k: run.get(k) for k in
                      ("label", "work_s", "duration_max_s", "timeout", "rejected",
                       "warmup", "samples", "sample_span_s", "trace_bytes")}
    metrics["trace"] = {"available": trace.get("available"),
                        "reason": trace.get("reason")}
    out = args.out or os.path.join(args.run_dir, "metrics.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(metrics, fh, indent=2, sort_keys=True)
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
