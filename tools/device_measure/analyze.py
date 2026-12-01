"""Derive the metrics of one Android measurement run from its raw artefacts.

The rule of this module is the one in `docs/experiments/ANDROID_MEASUREMENT_PROTOCOL.md`
§4: every number in `metrics.json` carries its method, its window and its source,
and a magnitude that this device cannot measure is reported as `available: false`
with a reason -- never as a zero.

What this version fixes, and encodes:

* **the window is real or absent.**  Host monotonic time and the device's
  `CLOCK_BOOTTIME` (the base of Perfetto timestamps) are different clocks.  The
  capturer pairs them before and after the run; `window_from_run` refuses to
  produce a window unless that fit was reliable.  With no reliable window the
  energy section is *unavailable* -- the whole-trace energy is never reported as
  the workload's energy;
* **phases are separate.**  `baseline` and `post` samples are kept as reference
  and never enter maxima, medians or deltas, which use `workload` samples only;
* **latencies belong to the app and to the window.**  Operation slices are
  attributed by pid and only counted when they are entirely inside the workload
  window; kinds are never pooled.  The number of operations is counted
  independently of whether their kind has enough observations for percentiles;
* **energy is the sum of rail-counter intervals clipped to the window**, not the
  difference between the extremes of the whole trace.

The parsers are pure functions over the text `adb` produces, so they are tested
without a phone.  The trace queries need the `perfetto` python package and a trace
file; without either, the corresponding section says so.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Tuple

MIN_OPERATIONS = 100
TASK_PREFIX = "task:"
BASELINE = "baseline"
WORKLOAD = "workload"
POST = "post"
PHASES = (BASELINE, WORKLOAD, POST)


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
# phases
# ---------------------------------------------------------------------------

def by_phase(samples: Sequence[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
    """Split the sample stream into `baseline`, `workload` and `post`.

    A row without a `phase` is counted as `unlabeled` instead of being assumed to
    describe the workload: the previous schema mixed the three and that is exactly
    what contaminated the metrics.
    """
    out: Dict[str, List[Dict[str, Any]]] = {p: [] for p in PHASES}
    out["unlabeled"] = []
    for row in samples:
        phase = row.get("phase")
        out[phase if phase in PHASES else "unlabeled"].append(row)
    return out


def workload_samples(samples: Sequence[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """The samples taken **while the workload ran**, in capture order."""
    return by_phase(samples)[WORKLOAD]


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


def process_cpu_metrics(samples: Sequence[Dict[str, Any]], hz: Optional[int]) -> Dict[str, Any]:
    """CPU seconds attributable to one process, or a declaration of why not.

    Counters from different processes are never subtracted.  If the pid changes
    during the measurement the process restarted (or the package runs several
    processes), the ticks belong to different lifetimes, and the figure is
    unavailable with the reason stated.
    """
    # `pids` is the whole list `pidof` returned for the package; a package with
    # several processes has several counters and they are never subtracted from
    # each other.
    pids = sorted({pid for s in samples
                   for pid in (s.get("pids") or ([s["pid"]] if s.get("pid") is not None else []))})
    ticks = [(s["pid"], s["proc_cpu_ticks"], s["ts_mono"]) for s in samples
             if s.get("proc_cpu_ticks") is not None and s.get("pid") is not None]
    base: Dict[str, Any] = {
        "method": "/proc/<pid>/stat utime+stime deltas of the package process",
        "scope": "the application process only",
        "pids": pids,
        "readings": len(ticks),
        "available": False,
    }
    if not pids:
        base["reason"] = "the package process was not observed while the workload ran"
        return base
    if len(pids) > 1:
        base["reason"] = (f"the package showed {len(pids)} pids ({pids}) during the "
                          f"measurement: counters from different processes are not "
                          f"subtracted")
        return base
    if not hz:
        base["reason"] = ("CLK_TCK is unavailable: ticks cannot be converted to seconds "
                          "without assuming the divisor")
        return base
    if len(ticks) < 2:
        base["reason"] = (f"{len(ticks)} readable counter reading(s): at least two are "
                          f"needed for a delta")
        return base
    first, last = ticks[0], ticks[-1]
    try:
        seconds = process_cpu_seconds(first[1], last[1], int(hz))
    except ValueError as exc:
        base["reason"] = str(exc)
        return base
    elapsed = last[2] - first[2]
    if elapsed <= 0:
        base["reason"] = "the two counter readings share a timestamp"
        return base
    base.update({
        "cpu_s": seconds,
        "window_s": elapsed,
        "cores": (seconds / elapsed) if seconds is not None else None,
        "available": seconds is not None,
        "reason": None,
    })
    return base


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
            "windowed": window_ns is not None,
            "window_ns": list(window_ns) if window_ns else None}


# ---------------------------------------------------------------------------
# latency from trace slices
# ---------------------------------------------------------------------------

def filter_operation_events(events: Iterable[Dict[str, Any]],
                            window_ns: Optional[Tuple[int, int]],
                            app_pids: Optional[Sequence[int]]) -> Dict[str, Any]:
    """Keep the operation slices that belong to the app and to the window.

    `events` are dicts with `name`, `ts`, `dur` and `pid` (None when the slice's
    track has no process).  A slice is an operation of this measurement only when

    * its name is `task:<kind>`,
    * it lies **entirely** inside the workload window (a slice that started before
      the load began is not an operation of the load),
    * its pid is one of the pids the package had while the workload ran.

    The filter is in Python, not only in SQL, so that it is exercised by the tests
    with the same code that runs against a real trace.
    """
    grouped: Dict[str, List[float]] = {}
    pids = set(int(p) for p in (app_pids or []))
    rejected = {"outside_window": 0, "other_process": 0, "unknown_process": 0,
                "not_an_operation": 0}
    if window_ns is None:
        return {"kinds": {}, "total_operations": 0, "reason": "no workload window",
                "rejected": rejected}
    w0, w1 = window_ns
    for event in events:
        name = str(event.get("name", ""))
        if not name.startswith(TASK_PREFIX):
            rejected["not_an_operation"] += 1
            continue
        ts, dur = event.get("ts"), event.get("dur")
        if ts is None or dur is None or dur <= 0:
            rejected["not_an_operation"] += 1
            continue
        if not (float(ts) >= w0 and float(ts) + float(dur) <= w1):
            rejected["outside_window"] += 1
            continue
        pid = event.get("pid")
        if pid is None:
            rejected["unknown_process"] += 1
            continue
        if int(pid) not in pids:
            rejected["other_process"] += 1
            continue
        kind = name[len(TASK_PREFIX):].strip()
        if not kind:
            rejected["not_an_operation"] += 1
            continue
        grouped.setdefault(kind, []).append(float(dur) / 1e6)
    return {"kinds": grouped,
            "total_operations": sum(len(v) for v in grouped.values()),
            "reason": None if grouped else "no operation slice of this app inside the window",
            "rejected": rejected}


def latency_by_kind(events: Iterable[Sequence[Any]]) -> Dict[str, List[float]]:
    """Per-operation durations in milliseconds, grouped by operation kind.

    Kept for the pure parser tests: `events` are `(slice_name, dur_ns)` with no
    window or process information, so this function cannot attribute anything.  The
    real path is `filter_operation_events`.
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


def latency_metrics(grouped: Dict[str, List[float]],
                    rejected: Optional[Dict[str, int]] = None) -> Dict[str, Any]:
    """Percentiles per operation kind, refusing to call fewer than 100 a tail.

    Two counts are published, and they are different quantities:

    * `total_operations` -- every operation that really happened in the window for
      this app, whatever its kind.  It is the denominator of energy per operation;
      a kind with 60 observations still executed 60 operations.
    * `operations_with_percentiles` -- the operations whose kind has at least
      `MIN_OPERATIONS` observations.  Only these support a p50/p95/p99.
    """
    kinds: Dict[str, Any] = {}
    total = 0
    with_percentiles = 0
    for kind, values in sorted(grouped.items()):
        total += len(values)
        if len(values) >= MIN_OPERATIONS:
            with_percentiles += len(values)
            q = percentiles(values, [0.5, 0.95, 0.99])
            kinds[kind] = {"n": len(values), "p50_ms": q["p50"], "p95_ms": q["p95"],
                           "p99_ms": q["p99"], "available": True,
                           "method": f"trace slices named task:{kind}, one per operation"}
        else:
            kinds[kind] = {"n": len(values), "available": False,
                           "reason": f"fewer than {MIN_OPERATIONS} operations of this "
                                     f"kind: no percentile is published",
                           "median_ms": percentiles(values, [0.5])["p50"]}
    return {"kinds": kinds, "total_operations": total,
            "operations_with_percentiles": with_percentiles,
            "excluded": rejected or {},
            "available": bool(kinds)}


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
    phases = by_phase(samples)
    work = phases[WORKLOAD]
    metrics: Dict[str, Any] = {}

    metrics["sampling"] = {
        "total": len(samples),
        "baseline": len(phases[BASELINE]),
        "workload": len(work),
        "post": len(phases[POST]),
        "unlabeled": len(phases["unlabeled"]),
        "interval_s": run.get("interval_s"),
        "work_s": run.get("work_s"),
        "method": "only `workload` samples enter maxima, medians and deltas; the "
                  "baseline and post readings are kept as reference",
        "sufficient_for_memory": bool([s for s in work if s.get("pss_kb") is not None]),
        "sufficient_for_cpu": len([s for s in work if s.get("proc_stat")]) >= 2,
        "sufficient_for_temperature": bool([s for s in work if s.get("temp_c") is not None]),
    }
    if phases["unlabeled"]:
        metrics["sampling"]["reason"] = (
            f"{len(phases['unlabeled'])} sample(s) carry no phase and are excluded from "
            f"every metric rather than assumed to describe the load")

    # --- memory -----------------------------------------------------------
    pss = [s["pss_kb"] for s in work if s.get("pss_kb") is not None]
    rss = [s["rss_kb"] for s in work if s.get("rss_kb") is not None]
    missing_rss = sum(1 for s in work if "rss_kb" not in s) if work else 0
    metrics["memory"] = {
        "pss_kb": {"max": max(pss) if pss else None,
                   "median": percentiles(pss, [0.5])["p50"] if pss else None},
        "rss_kb": {"max": max(rss) if rss else None,
                   "median": percentiles(rss, [0.5])["p50"] if rss else None},
        "samples": len(pss),
        "rss_samples": len(rss),
        "rss_missing_samples": missing_rss,
        "method": "dumpsys meminfo <pkg>, workload samples only",
        "available": bool(pss),
        "reason": None if pss else (
            "no workload sample reported a TOTAL PSS line"),
    }
    if pss and not rss:
        metrics["memory"]["rss_reason"] = ("TOTAL RSS is not reported by this "
                                           "device's dumpsys: the value is unknown, "
                                           "not zero")
    # The baseline is a reference, not part of the load's statistics.
    baseline_pss = [s["pss_kb"] for s in phases[BASELINE] if s.get("pss_kb") is not None]
    if baseline_pss:
        metrics["memory"]["baseline_pss_kb"] = baseline_pss[0]

    # --- temperature ------------------------------------------------------
    temps = [s["temp_c"] for s in work if s.get("temp_c") is not None]
    if temps:
        metrics["temperature"] = {
            "initial_c": temps[0], "max_c": max(temps), "samples": len(temps),
            "method": "thermal_zone*/temp, workload samples only",
            "available": True,
        }
    else:
        metrics["temperature"] = {"available": False,
                                  "reason": "no readable thermal zone in this device "
                                            "during the workload"}

    # --- device CPU -------------------------------------------------------
    stat_samples = [s["proc_stat"] for s in work if s.get("proc_stat")]
    if len(stat_samples) >= 2 and hz:
        before = parse_proc_stat(stat_samples[0])
        after = parse_proc_stat(stat_samples[-1])
        try:
            cpu = cpu_delta_seconds(before, after, int(hz))
        except ValueError as exc:
            metrics["cpu_device"] = {"available": False, "reason": str(exc)}
        else:
            cpu["available"] = True
            cpu["window_s"] = (work[-1]["ts_mono"] - work[0]["ts_mono"]
                               if len(work) >= 2 else None)
            metrics["cpu_device"] = cpu
    elif len(stat_samples) >= 2:
        metrics["cpu_device"] = {
            "available": False,
            "reason": "the device did not report CLK_TCK: /proc/stat ticks cannot be "
                      "converted to seconds without assuming the divisor",
        }
    else:
        metrics["cpu_device"] = {"available": False,
                                 "reason": f"{len(stat_samples)} /proc/stat sample(s) "
                                           f"during the workload: at least two are needed"}

    # --- application CPU --------------------------------------------------
    metrics["cpu_process"] = process_cpu_metrics(work, int(hz) if hz else None)

    # --- latency ----------------------------------------------------------
    grouped = trace.get("latency_s") or {}
    if grouped:
        metrics["latency_operation"] = latency_metrics(
            grouped, trace.get("latency_rejected"))
    else:
        metrics["latency_operation"] = {
            "available": False, "kinds": {}, "total_operations": 0,
            "operations_with_percentiles": 0,
            "excluded": trace.get("latency_rejected") or {},
            "reason": trace.get("latency_reason",
                                "the trace has no slice named task:<kind> of this "
                                "application inside the workload window"),
        }

    # --- energy -----------------------------------------------------------
    energy = trace.get("energy")
    operations = metrics["latency_operation"].get("total_operations") or 0
    window_ok = bool((energy or {}).get("windowed"))
    if (energy and window_ok and energy.get("available")
            and energy.get("total_uj") is not None):
        total = energy["total_uj"]
        per_op = (total / operations) if operations else None
        metrics["energy_per_operation"] = {
            "value_uj": per_op,
            "total_uj": total,
            "rails_uj": energy.get("per_rail_uj"),
            "excluded_rails": energy.get("excluded") or {},
            "operations": operations,
            "operations_with_percentiles": metrics["latency_operation"].get(
                "operations_with_percentiles"),
            "window_ns": energy.get("window_ns"),
            "windowed": window_ok,
            "method": "ODPM rail counters clipped to the workload window; energy of "
                      "the instrumented subsystems, not of the application process",
            "available": per_op is not None,
            # `is not None`, not truthiness: a measured 0 µJ is a measurement.
            "reason": None if per_op is not None else (
                "no operation slice of this application inside the window, so there "
                "is no per-operation energy"),
        }
    else:
        metrics["energy_per_operation"] = {
            "value_uj": None, "available": False, "windowed": window_ok,
            "reason": (energy or {}).get("reason") or (
                "the rail energy is not windowed to the workload"),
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

#: Every task slice with the process it belongs to.  The window and the pid
#: filters are applied in `filter_operation_events`, so the same code that runs
#: against a device trace is exercised by the tests.
SLICES_SQL = """
    SELECT s.name AS name, s.ts AS ts, s.dur AS dur, p.pid AS pid
    FROM slice s
    LEFT JOIN thread_track tt ON s.track_id = tt.id
    LEFT JOIN thread t ON tt.utid = t.utid
    LEFT JOIN process p ON t.upid = p.upid
    WHERE s.dur > 0 AND s.name GLOB 'task:*'
"""

FREQ_SQL = """
    SELECT cpu, MIN(value) AS min_khz, MAX(value) AS max_khz, AVG(value) AS mean_khz
    FROM counter JOIN counter_track ON counter.track_id = counter_track.id
    WHERE counter_track.name = 'cpufreq'
    GROUP BY cpu
"""

BOUNDS_SQL = "SELECT start_ts, end_ts FROM trace_bounds"


def query_trace(trace_path: str,
                window_ns: Optional[Tuple[int, int]] = None,
                window_reason: Optional[str] = None,
                app_pids: Optional[Sequence[int]] = None) -> Dict[str, Any]:
    """Energy, operation slices and CPU frequencies from a Perfetto trace.

    Without a reliable workload window this function does **not** compute energy:
    the difference of the rail counters over the whole trace describes the whole
    trace, not the load, and publishing it under the workload's name would be a
    false measurement.
    """
    try:
        from perfetto.trace_processor import TraceProcessor  # type: ignore
    except Exception as exc:
        return {"available": False,
                "reason": f"perfetto python package not installed: {exc}",
                "energy": {"available": False, "windowed": False,
                           "reason": "trace could not be read without the perfetto package"},
                "latency_s": {}}

    out: Dict[str, Any] = {"available": True}
    if window_ns is None:
        out["energy"] = {
            "available": False, "windowed": False,
            "reason": window_reason or (
                "the run has no reliable workload window in trace time: the energy of "
                "the whole trace is not the energy of the workload"),
        }
    try:
        with TraceProcessor(trace=trace_path) as tp:
            bounds = None
            try:
                for row in tp.query(BOUNDS_SQL):
                    bounds = (int(row.start_ts), int(row.end_ts))
            except Exception:
                bounds = None
            if window_ns is not None and bounds is not None:
                if window_ns[0] >= bounds[1] or window_ns[1] <= bounds[0]:
                    out["energy"] = {
                        "available": False, "windowed": False,
                        "reason": (f"the workload window {list(window_ns)} lies outside "
                                   f"the trace bounds {list(bounds)}: the clock mapping "
                                   f"or the trace is wrong"),
                    }
                    window_ns = None
            if window_ns is not None:
                rail_rows = []
                try:
                    for row in tp.query(RAILS_SQL):
                        rail_rows.append((row.power_rail_name, row.ts, row.dur,
                                          row.energy_since_boot,
                                          row.energy_since_boot_at_end))
                except Exception as exc:
                    out["energy"] = {"available": False, "windowed": False,
                                     "reason": f"android.power_rails unavailable: {exc}"}
                else:
                    energy = energy_from_rail_counters(rail_rows, window_ns)
                    out["energy"] = energy or {
                        "available": False, "windowed": False,
                        "reason": "the trace contains no power rail counters "
                                  "(no ODPM / PowerStats HAL on this device)",
                    }
            events = []
            try:
                for row in tp.query(SLICES_SQL):
                    events.append({"name": row.name, "ts": row.ts, "dur": row.dur,
                                   "pid": getattr(row, "pid", None)})
            except Exception as exc:
                out["latency_reason"] = f"slice table unavailable: {exc}"
            else:
                filtered = filter_operation_events(events, window_ns, app_pids)
                out["latency_s"] = filtered["kinds"]
                out["latency_rejected"] = filtered["rejected"]
                if not filtered["kinds"]:
                    out["latency_reason"] = filtered["reason"]
            try:
                out["cpu_frequency_khz"] = {
                    int(row.cpu): {"min": row.min_khz, "max": row.max_khz,
                                   "mean": row.mean_khz}
                    for row in tp.query(FREQ_SQL)}
            except Exception as exc:
                out["cpu_frequency_khz"] = {"available": False, "reason": str(exc)}
    except Exception as exc:
        return {"available": False, "reason": f"trace could not be read: {exc}",
                "energy": {"available": False, "windowed": False,
                           "reason": "the trace could not be read"},
                "latency_s": {}}
    return out


def window_from_run(run: Dict[str, Any]) -> Optional[Tuple[int, int]]:
    """The workload window in trace nanoseconds, or None if it is not reliable.

    Both endpoints come from `capture.py`, which maps host monotonic time to the
    device's boot clock with a least-squares fit over pairs taken before and after
    the run.  The window is returned only when that fit passed its checks; a run
    without a reliable fit has no window, and the energy section says so instead of
    falling back to the whole trace.
    """
    sync = run.get("clock_sync") or {}
    if not sync.get("reliable"):
        return None
    start = run.get("work_start_boot_ns")
    end = run.get("work_end_boot_ns")
    if start is None or end is None or int(end) <= int(start):
        return None
    return int(start), int(end)


def window_reason(run: Dict[str, Any]) -> str:
    """Why `window_from_run` returned None, in the run record's own words."""
    sync = run.get("clock_sync") or {}
    if not sync.get("reliable"):
        return (sync.get("reason") or "the host and device clocks were not "
                "synchronised, so the trace cannot be windowed")
    return ("the run does not record both workload endpoints in device time")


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


def run_analysis(run_dir: str, out: Optional[str] = None,
                 trace_query: Optional[Callable[..., Dict[str, Any]]] = None) -> Dict[str, Any]:
    """Read one run directory and write `metrics.json`.

    `trace_query` is injectable so the integration tests can drive the whole
    pipeline with a trace they control, while the filtering itself stays in this
    module.
    """
    samples_path = os.path.join(run_dir, "samples.jsonl")
    if not os.path.exists(samples_path):
        raise FileNotFoundError(f"missing samples: {samples_path}")
    device = read_json(os.path.join(run_dir, "device.json"))
    run = read_json(os.path.join(run_dir, "run.json"))
    trace_path = os.path.join(run_dir, "trace.perfetto-trace")
    window = window_from_run(run)
    if os.path.exists(trace_path):
        query = trace_query or query_trace
        trace = query(trace_path, window, window_reason(run), run.get("app_pids"))
    else:
        trace = {"available": False, "reason": "no trace in the run directory",
                 "energy": {"available": False, "windowed": False,
                            "reason": "no trace in the run directory"},
                 "latency_s": {}}
    metrics = metrics_from_samples(read_samples(samples_path), device, run, trace)
    metrics["device"] = {k: device.get(k) for k in
                         ("model", "soc", "android", "build", "nproc", "odpm",
                          "clock_ticks", "governor", "ram_kb")}
    metrics["run"] = {k: run.get(k) for k in
                      ("label", "work_s", "duration_max_s", "timeout", "rejected",
                       "warmup", "samples", "samples_total", "sample_span_s",
                       "trace_bytes")}
    metrics["trace"] = {"available": trace.get("available"),
                        "reason": trace.get("reason"),
                        "window_ns": list(window) if window else None,
                        "window_reason": None if window else window_reason(run)}
    path = out or os.path.join(run_dir, "metrics.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(metrics, fh, indent=2, sort_keys=True)
    return metrics


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--run-dir", required=True)
    parser.add_argument("--out", default=None)
    args = parser.parse_args(argv)
    try:
        metrics = run_analysis(args.run_dir, args.out)
    except FileNotFoundError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    print(f"wrote {args.out or os.path.join(args.run_dir, 'metrics.json')}")
    if metrics.get("run", {}).get("rejected"):
        print(f"run was rejected: {metrics['run']['rejected']}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
