#!/usr/bin/env python3
"""Turn a workflow job into a measurement: environment, raw time file, metrics.

Why this exists
---------------
The audit workflow already ran `/usr/bin/time -v` and printed a few lines of
it.  A printed line is not a measurement: it is not stored, it is not machine
readable, and `grep ... || true` makes a missing number look like a successful
step.  This script is the one place where a run of the laboratory becomes data.

Two subcommands, deliberately separate:

    environment   the machine and the numerical stack: commit, workflow, run
                  and attempt, OS/arch/image, CPU model, cores and the real CPU
                  quota of the container, total and available memory and the
                  cgroup limit, exact Python/NumPy/SciPy, `pip freeze`, the BLAS
                  configuration and the thread counts.
    measure       the cost of one command: the raw `time -v` file plus wall,
                  user and system time, CPU percentage, maximum RSS, page faults
                  and context switches, the exit code and the status of every
                  test suite, written as `metrics.json`, `metrics.csv` and the
                  text of `time.txt`, and summarised in `GITHUB_STEP_SUMMARY`.

    benchmark     the comparison of the repetitions of one command: medians,
                  dispersion and the individual values, per metric, with a
                  declared minimum number of measured repetitions.

Nothing here is allowed to hide a missing measurement.  Every mandatory metric
is listed in `REQUIRED`; if one cannot be extracted, `measure` writes
`"status": "incomplete"`, lists the missing names, prints them and exits 1, so
the job that publishes the artefact fails instead of publishing a table with a
hole in it.  An unavailable *optional* metric is recorded as unavailable with a
reason, never as zero.

Energy is not measured.  GitHub Actions exposes no energy instrumentation, and a
percentage of a battery is not an energy measurement: the field is written as
"not measured" with that reason and is never estimated.

Usage (from `tools/statistical-audit`):

    python collect_metrics.py environment --out "$RUNNER_TEMP/metrics/environment.json"
    python collect_metrics.py measure --label full-a --time-file "$RUNNER_TEMP/time.txt" \\
        --environment "$RUNNER_TEMP/metrics/environment.json" \\
        --out-dir "$RUNNER_TEMP/metrics" --exit-code 0 \\
        --step tests=success --step reference=success \\
        --summary-file "$GITHUB_STEP_SUMMARY"
    python collect_metrics.py benchmark --input "$RUNNER_TEMP"/reps/*/metrics.json \\
        --json "$RUNNER_TEMP/metrics/benchmark.json" \\
        --csv "$RUNNER_TEMP/metrics/benchmark.csv" \\
        --summary-file "$GITHUB_STEP_SUMMARY"
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import glob
import json
import os
import platform
import re
import shutil
import statistics
import subprocess
import sys
from typing import Any, Dict, List, Sequence, Tuple

SCHEMA = 1

# Mandatory per-measurement metrics.  `time -v` on Linux provides all of them;
# `--no-page-context` declares, explicitly, that a platform does not.
REQUIRED = ("wall_seconds", "user_seconds", "system_seconds", "cpu_percent",
            "max_rss_kbyte", "exit_status")
PAGE_CONTEXT = ("minor_page_faults", "major_page_faults",
                "voluntary_context_switches", "involuntary_context_switches")

# Mandatory environment fields.  A run whose environment is not identified
# cannot be compared with another run.
REQUIRED_ENVIRONMENT = ("commit_sha", "workflow", "job", "run_id", "run_attempt",
                        "run_url", "runner_os", "runner_arch", "cpu_model",
                        "cpu_count", "cpu_quota", "memory_total_bytes",
                        "memory_available_bytes", "python", "numpy", "scipy",
                        "pip_freeze", "blas", "threads")

# Fields whose *absence* is itself the measurement: a runner that does not export
# its image name, or a cgroup that says "no limit", is identified by that fact.
# They are recorded as null with a reason instead of failing the job, because
# failing there would force a fabricated value into the record.
EXPLAINABLE_ABSENCE = ("runner_image", "memory_limit_bytes")

ENERGY_REASON = ("not measured: GitHub Actions exposes no energy instrumentation "
                 "and a battery percentage is not an energy measurement")

TIME_KEYS = (
    ("wall_seconds", "Elapsed (wall clock) time", "s"),
    ("user_seconds", "User time (seconds)", "s"),
    ("system_seconds", "System time (seconds)", "s"),
    ("cpu_percent", "Percent of CPU this job got", "%"),
    ("max_rss_kbyte", "Maximum resident set size", "kbyte"),
    ("minor_page_faults", "Minor (reclaiming a frame) page faults", "count"),
    ("major_page_faults", "Major (requiring I/O) page faults", "count"),
    ("voluntary_context_switches", "Voluntary context switches", "count"),
    ("involuntary_context_switches", "Involuntary context switches", "count"),
    ("exit_status", "Exit status", "code"),
)

# Human labels and units for the artefacts.
UNITS = {name: unit for name, _label, unit in TIME_KEYS}


# ---------------------------------------------------------------------------
# environment
# ---------------------------------------------------------------------------

def read_text(path: str) -> str | None:
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return fh.read().strip()
    except OSError:
        return None


def cpu_model() -> str | None:
    text = read_text("/proc/cpuinfo") or ""
    for line in text.splitlines():
        if line.lower().startswith(("model name", "hardware", "cpu model")):
            return line.split(":", 1)[1].strip() if ":" in line else line.strip()
    return None


def cpu_count() -> int | None:
    try:
        return len(os.sched_getaffinity(0))  # type: ignore[attr-defined]
    except AttributeError:
        return os.cpu_count()


def cgroup_value(*paths: str) -> Tuple[str | None, str | None]:
    """First readable cgroup file, with the exact text it contained."""
    for path in paths:
        text = read_text(path)
        if text is not None:
            return path, text
    return None, None


def memory_info() -> Dict[str, Any]:
    total = available = None
    text = read_text("/proc/meminfo") or ""
    for line in text.splitlines():
        if line.startswith("MemTotal:"):
            total = int(line.split()[1]) * 1024
        elif line.startswith("MemAvailable:"):
            available = int(line.split()[1]) * 1024
    path, value = cgroup_value("/sys/fs/cgroup/memory.max",
                               "/sys/fs/cgroup/memory/memory.limit_in_bytes")
    limit = None
    unlimited = False
    if value is not None:
        text = value.strip()
        if text == "max":  # cgroup v2: the string itself says "no limit"
            unlimited = True
        elif text.isdigit():
            # cgroup v1 reports an absurd sentinel for "no limit".
            unlimited = int(text) >= 1 << 62
            limit = None if unlimited else int(text)
    return {"total_bytes": total, "available_bytes": available,
            "limit_bytes": limit, "limit_unlimited": unlimited,
            "limit_source": path, "limit_raw": value}


def cpu_quota() -> Dict[str, Any]:
    path, value = cgroup_value("/sys/fs/cgroup/cpu.max",
                               "/sys/fs/cgroup/cpu/cpu.cfs_quota_us")
    quota = period = None
    raw = value
    if value:
        parts = value.split()
        if len(parts) == 2:  # cgroup v2: "<quota> <period>"
            if parts[0] != "max":
                quota, period = int(parts[0]), int(parts[1])
        elif value.lstrip("-").isdigit() and int(value) > 0:  # cgroup v1
            quota = int(value)
            period_text = read_text("/sys/fs/cgroup/cpu/cpu.cfs_period_us")
            period = int(period_text) if period_text and period_text.isdigit() else None
    cores = round(quota / period, 3) if quota and period else None
    return {"source": path, "raw": raw, "quota_us": quota, "period_us": period,
            "cores": cores}


def git(*args: str) -> str | None:
    try:
        out = subprocess.run(["git", *args], capture_output=True, text=True,
                             check=False, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    return out.stdout.strip() or None


def blas_from_config(config: Any) -> Dict[str, Dict[str, Any]]:
    """The BLAS and LAPACK entries of `numpy.show_config(mode="dicts")`.

    NumPy 2 nests them under "Build Dependencies", so looking for a top-level
    "blas" key silently finds nothing and makes the record claim the BLAS
    configuration is unknown. Walk the whole tree instead: the key name is what
    identifies the entry, not its depth.
    """
    found: Dict[str, Dict[str, Any]] = {}

    def walk(node: Any) -> None:
        if not isinstance(node, dict):
            return
        for key, value in node.items():
            if (key in ("blas", "lapack") and isinstance(value, dict)
                    and value.get("name")):
                found[key] = {k: v for k, v in value.items()
                              if k in ("name", "version", "found")}
            else:
                walk(value)

    walk(config)
    return found


def numerical_stack() -> Dict[str, Any]:
    """Python, NumPy, SciPy, the BLAS configuration and the thread counts."""
    stack: Dict[str, Any] = {
        "python": platform.python_version(),
        "implementation": platform.python_implementation(),
        "numpy": None, "scipy": None, "blas": None, "blas_detail": None,
        "threads": None, "pip_freeze": None,
    }
    try:
        import numpy
        stack["numpy"] = numpy.__version__
        try:
            detail = blas_from_config(numpy.show_config(mode="dicts"))
            stack["blas_detail"] = detail
            stack["blas"] = "; ".join(
                f"{name}={detail[name]['name']} {detail[name].get('version') or ''}".strip()
                for name in sorted(detail)) or None
            if stack["blas"] is None:
                stack["blas"] = (f"numpy {numpy.__version__} reported no BLAS/LAPACK "
                                 f"entry in show_config(mode='dicts')")
        except Exception:  # numpy without the dicts mode: keep the text form
            stack["blas"] = "numpy.show_config() text only"
    except ImportError:
        pass
    try:
        import scipy
        stack["scipy"] = scipy.__version__
    except ImportError:
        pass
    env_vars = ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
                "NUMEXPR_NUM_THREADS", "VECLIB_MAXIMUM_THREADS")
    stack["threads"] = {name: os.environ.get(name) for name in env_vars}
    stack["threads"]["cpu_count"] = cpu_count()
    try:
        freeze = subprocess.run([sys.executable, "-m", "pip", "freeze"],
                                capture_output=True, text=True, check=False, timeout=120)
        stack["pip_freeze"] = freeze.stdout.strip().splitlines() if freeze.returncode == 0 else None
    except (OSError, subprocess.SubprocessError):
        stack["pip_freeze"] = None
    return stack


def environment(args: argparse.Namespace) -> int:
    mem = memory_info()
    quota = cpu_quota()
    stack = numerical_stack()
    image = os.environ.get("ImageOS")
    version = os.environ.get("ImageVersion")
    env = {
        "schema": SCHEMA,
        "collected_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "label": args.label,
        "commit_sha": args.commit or git("rev-parse", "HEAD"),
        "commit_subject": git("log", "-1", "--pretty=%s"),
        "github": {
            "workflow": os.environ.get("GITHUB_WORKFLOW"),
            "job": os.environ.get("GITHUB_JOB"),
            "run_id": os.environ.get("GITHUB_RUN_ID"),
            "run_number": os.environ.get("GITHUB_RUN_NUMBER"),
            "run_attempt": os.environ.get("GITHUB_RUN_ATTEMPT"),
            "event": os.environ.get("GITHUB_EVENT_NAME"),
            "ref": os.environ.get("GITHUB_REF"),
            "repository": os.environ.get("GITHUB_REPOSITORY"),
        },
        "workflow": os.environ.get("GITHUB_WORKFLOW"),
        "job": os.environ.get("GITHUB_JOB"),
        "run_id": os.environ.get("GITHUB_RUN_ID"),
        "run_attempt": os.environ.get("GITHUB_RUN_ATTEMPT"),
        "run_url": (f"{os.environ.get('GITHUB_SERVER_URL', 'https://github.com')}/"
                    f"{os.environ.get('GITHUB_REPOSITORY', '')}/actions/runs/"
                    f"{os.environ.get('GITHUB_RUN_ID', '')}"),
        "runner": {"os": os.environ.get("RUNNER_OS"), "arch": os.environ.get("RUNNER_ARCH"),
                   "name": os.environ.get("RUNNER_NAME"),
                   "image": f"{image}-{version}" if image else None,
                   "image_os": image, "image_version": version},
        "runner_os": os.environ.get("RUNNER_OS") or platform.system(),
        "runner_arch": os.environ.get("RUNNER_ARCH") or platform.machine(),
        "runner_image": f"{image}-{version}" if image else None,
        "platform": platform.platform(),
        "machine": platform.machine(),
        "kernel": platform.release(),
        "cpu_model": cpu_model(),
        "cpu_count": cpu_count(),
        "cpu_quota": quota,
        "memory_total_bytes": mem["total_bytes"],
        "memory_available_bytes": mem["available_bytes"],
        "memory_limit_bytes": mem["limit_bytes"],
        "memory_limit_unlimited": mem["limit_unlimited"],
        "memory": mem,
        "python": stack["python"],
        "numpy": stack["numpy"],
        "scipy": stack["scipy"],
        "pip_freeze": stack["pip_freeze"],
        "blas": stack["blas"],
        "blas_detail": stack["blas_detail"],
        "threads": stack["threads"],
        "python_implementation": stack["implementation"],
        "energy": {"measured": False, "reason": ENERGY_REASON},
    }
    missing = [name for name in REQUIRED_ENVIRONMENT if env.get(name) in (None, [], "")]
    absent = {}
    for name in EXPLAINABLE_ABSENCE:
        if env.get(name) in (None, [], ""):
            if name == "runner_image":
                absent[name] = ("the runner does not export ImageOS/ImageVersion; "
                                "the OS, architecture, kernel and CPU are recorded instead")
            else:
                absent[name] = (f"the cgroup reports no numeric memory limit "
                                f"(raw={mem['limit_raw']!r} from {mem['limit_source']!r})")
    env["missing_environment_fields"] = missing
    env["unavailable_environment_fields"] = absent
    env["status"] = "complete" if not missing else "incomplete"
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(env, fh, indent=1, sort_keys=True)
    print(f"wrote {args.out}")
    for name in ("commit_sha", "runner_os", "runner_arch", "runner_image", "cpu_model",
                 "cpu_count", "python", "numpy", "scipy", "blas"):
        print(f"  {name}: {env[name]}")
    print(f"  cpu quota: {quota['cores']} cores ({quota['raw']!r})")
    print(f"  memory limit: {mem['limit_bytes']} bytes ({mem['limit_raw']!r})")
    if missing:
        print(f"FAIL  missing environment field(s): {missing}")
        print(f"::error::missing environment field(s): {missing}")
        return 1
    return 0


# ---------------------------------------------------------------------------
# time -v parsing
# ---------------------------------------------------------------------------

def parse_wall(value: str) -> float:
    """`h:mm:ss` or `m:ss`, as GNU time prints it."""
    parts = [float(p) for p in value.strip().split(":")]
    seconds = 0.0
    for part in parts:
        seconds = seconds * 60.0 + part
    return seconds


def label_core(text: str) -> str:
    """A label without its parenthetical hints, lower-cased and collapsed.

    GNU time words its hints differently between versions -- "Minor (reclaiming
    a frame) page faults" against "Minor (reclaiming a file system cache) page
    faults" -- and an exact comparison silently drops a mandatory metric.
    """
    without_hints = re.sub(r"\s*\([^)]*\)", "", text)
    return " ".join(without_hints.split()).strip().lower()


def line_matches_label(line: str, label: str) -> bool:
    # The label ends at the ": " that introduces the value; the wall-clock hint
    # contains its own colons, so the last ": " is the separator.
    head = line.rsplit(": ", 1)[0] if ": " in line else line
    return label_core(head) == label_core(label)


def parse_time_file(text: str) -> Tuple[Dict[str, float], List[str]]:
    """Extract the mandated metrics; return them and the keys that were absent.

    GNU time prints `Label (unit): value`, and the wall-clock label carries a
    hint that itself contains colons -- `Elapsed (wall clock) time (h:mm:ss or
    m:ss): 3:39.12`.  The value is therefore taken after the LAST colon of the
    line, not after the first, and `h:mm:ss` is converted to seconds.
    """
    lines = text.splitlines()
    values: Dict[str, float] = {}
    for name, label, _unit in TIME_KEYS:
        for line in lines:
            if not line_matches_label(line, label) or ":" not in line:
                continue
            # Split at ": " and not at ":": the duration itself contains a
            # colon, so the last colon of the line is inside the value.
            parts = line.rsplit(": ", 1)
            if len(parts) != 2:
                break
            raw = parts[1].strip()
            token = re.search(r"-?\d+(?:[.,]\d+)?", raw)
            if not token:
                break
            number = float(token.group(0).replace(",", "."))
            if name == "wall_seconds" and ":" in raw:
                number = parse_wall(raw.split()[0])
            values[name] = number
            break
    return values, [name for name, _label, _unit in TIME_KEYS if name not in values]


# ---------------------------------------------------------------------------
# measure
# ---------------------------------------------------------------------------

def measure(args: argparse.Namespace) -> int:
    os.makedirs(args.out_dir, exist_ok=True)
    raw_text = read_text(args.time_file) if args.time_file else None
    if raw_text is None:
        values, absent = {}, [name for name, _l, _u in TIME_KEYS]
        raw_note = f"time file {args.time_file!r} is missing or empty"
    else:
        values, absent = parse_time_file(raw_text)
        raw_note = "parsed from GNU time -v"
        with open(os.path.join(args.out_dir, "time.txt"), "w", encoding="utf-8") as fh:
            fh.write(raw_text + "\n")
    if args.exit_code is not None:
        values["exit_status"] = float(args.exit_code)

    require = list(REQUIRED)
    if not args.no_page_context:
        require += list(PAGE_CONTEXT)
    missing = [name for name in require if name not in values]

    steps = {}
    for item in args.step or []:
        name, _, status = item.partition("=")
        steps[name] = status or "unknown"
    failed_steps = sorted(name for name, status in steps.items() if status != "success")

    metrics = {}
    for name, label, unit in TIME_KEYS:
        if name in values:
            metrics[name] = {"value": values[name], "unit": unit, "source": raw_note}
        elif name in absent:
            metrics[name] = {"value": None, "unit": unit,
                             "unavailable": True, "reason": args.no_page_context
                             and name in PAGE_CONTEXT or raw_note}
    metrics["energy"] = {"value": None, "unit": "J", "unavailable": True,
                         "reason": ENERGY_REASON}
    if values.get("wall_seconds"):
        metrics["replicates_per_second"] = {
            "value": (args.work_units / values["wall_seconds"]) if args.work_units else None,
            "unit": "per s", "source": f"{args.work_units} work units / wall_seconds"}

    status = "complete" if not missing and not failed_steps else "incomplete"
    document = {
        "schema": SCHEMA,
        "label": args.label,
        "command": args.command,
        "generated_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "status": status,
        "required_metrics": require,
        "missing_metrics": missing,
        "steps": steps,
        "failed_steps": failed_steps,
        "metrics": metrics,
        "raw_time_file": "time.txt" if raw_text is not None else None,
        "environment": None,
    }
    if args.environment and os.path.exists(args.environment):
        with open(args.environment, encoding="utf-8") as fh:
            env = json.load(fh)
        document["environment"] = "environment.json"
        shutil.copyfile(args.environment, os.path.join(args.out_dir, "environment.json"))
        document["environment_identity"] = {
            "commit_sha": env.get("commit_sha"), "run_id": env.get("run_id"),
            "run_attempt": env.get("run_attempt"), "job": env.get("job"),
            "cpu_model": env.get("cpu_model"), "runner_arch": env.get("runner_arch"),
            "python": env.get("python"), "numpy": env.get("numpy"),
            "scipy": env.get("scipy")}
    else:
        document["environment_identity"] = {}
        document["missing_metrics"] = sorted(set(missing) | {"environment"})
        document["status"] = "incomplete"
    # A measurement without its environment cannot be compared with another
    # measurement, so its absence is a missing mandatory field like any other.
    missing = document["missing_metrics"]

    json_path = os.path.join(args.out_dir, "metrics.json")
    with open(json_path, "w", encoding="utf-8") as fh:
        json.dump(document, fh, indent=1, sort_keys=True)
    csv_path = os.path.join(args.out_dir, "metrics.csv")
    with open(csv_path, "w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["label", "metric", "value", "unit", "required", "status", "source"])
        for name in [n for n, _l, _u in TIME_KEYS] + ["energy"]:
            entry = metrics.get(name) or {}
            writer.writerow([args.label, name, entry.get("value"), entry.get("unit"),
                             name in require,
                             "measured" if entry.get("value") is not None else "unavailable",
                             (entry.get("source") or entry.get("reason") or "")])

    print(f"wrote {json_path} and {csv_path}")
    for name in require:
        entry = metrics.get(name) or {}
        print(f"  {name}: {entry.get('value')} {entry.get('unit')}")
    for name in ("energy",):
        print(f"  {name}: {metrics[name]['reason']}")
    if failed_steps:
        print(f"FAIL  step(s) not successful: {failed_steps}")
        print(f"::error::{args.label}: step(s) not successful: {failed_steps}")

    if args.summary_file:
        lines = [f"### metrics: {args.label}", "",
                 f"- command: `{args.command}`",
                 f"- status: **{status}**",
                 f"- commit: `{document['environment_identity'].get('commit_sha')}`",
                 f"- run: {os.environ.get('GITHUB_SERVER_URL', '')}/"
                 f"{os.environ.get('GITHUB_REPOSITORY', '')}/actions/runs/"
                 f"{os.environ.get('GITHUB_RUN_ID', '')}",
                 "", "| metric | value | unit |", "|---|---:|---|"]
        for name in require:
            entry = metrics.get(name) or {}
            lines.append(f"| {name} | {entry.get('value')} | {entry.get('unit')} |")
        lines += ["", f"- energy: {ENERGY_REASON}"]
        if missing:
            lines.append(f"- **missing mandatory metrics: {missing}**")
        if failed_steps:
            lines.append(f"- **steps not successful: {failed_steps}**")
        with open(args.summary_file, "a", encoding="utf-8") as fh:
            fh.write("\n".join(lines) + "\n")

    if missing:
        print(f"FAIL  missing mandatory metric(s): {missing}")
        print(f"::error::{args.label}: missing mandatory metric(s): {missing}")
        return 1
    if failed_steps:
        print(f"::error::{args.label}: step(s) not successful: {failed_steps}")
        return 1
    return 0


# ---------------------------------------------------------------------------
# benchmark
# ---------------------------------------------------------------------------

def benchmark(args: argparse.Namespace) -> int:
    paths: List[str] = []
    for pattern in args.input:
        paths.extend(sorted(glob.glob(pattern)))
    runs = []
    for path in paths:
        with open(path, encoding="utf-8") as fh:
            runs.append(json.load(fh))
    measured = [r for r in runs if r.get("steps", {}).get("phase") != "warmup"]
    warmup = [r for r in runs if r.get("steps", {}).get("phase") == "warmup"]
    identities = {json.dumps(r.get("environment_identity") or {}, sort_keys=True) for r in runs}
    problems: List[str] = []
    if len(identities) > 1:
        problems.append("the repetitions do not share one environment identity: they "
                        "cannot be compared as repetitions")
    if len(measured) < args.min_reps:
        problems.append(f"{len(measured)} measured repetitions, at least "
                        f"{args.min_reps} are required")
    if not warmup:
        problems.append("no warm-up repetition: the first run measures cold caches")

    names = [n for n, _l, _u in TIME_KEYS if n != "exit_status"]
    table: Dict[str, Any] = {}
    for name in names:
        values = [r["metrics"][name]["value"] for r in measured
                  if (r.get("metrics", {}).get(name) or {}).get("value") is not None]
        if not values:
            table[name] = {"values": [], "median": None, "note": "not measured"}
            continue
        entry: Dict[str, Any] = {
            "values": values,
            "n": len(values),
            "median": statistics.median(values),
            "min": min(values), "max": max(values),
            "spread": max(values) - min(values),
        }
        if len(values) > 1:
            entry["stdev"] = statistics.stdev(values)
            entry["iqr"] = (statistics.quantiles(values, n=4)[2]
                            - statistics.quantiles(values, n=4)[0])
            median = entry["median"]
            entry["mad"] = statistics.median([abs(v - median) for v in values])
            entry["relative_spread"] = (entry["spread"] / median) if median else None
        table[name] = entry

    document = {
        "schema": SCHEMA,
        "label": args.label or (runs[0].get("label") if runs else None),
        "command": runs[0].get("command") if runs else None,
        "generated_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "measured_repetitions": len(measured),
        "warmup_repetitions": len(warmup),
        "minimum_repetitions": args.min_reps,
        "environment_identity": json.loads(identities.pop()) if identities else {},
        "environment_identical_across_repetitions": len(identities) == 0,
        "metrics": table,
        "problems": problems,
        "status": "complete" if not problems else "incomplete",
        "energy": {"measured": False, "reason": ENERGY_REASON},
        "files": [os.path.relpath(p, args.root) if args.root else p for p in paths],
    }
    if args.json:
        os.makedirs(os.path.dirname(args.json) or ".", exist_ok=True)
        with open(args.json, "w", encoding="utf-8") as fh:
            json.dump(document, fh, indent=1, sort_keys=True)
        print(f"wrote {args.json}")
    if args.csv:
        with open(args.csv, "w", encoding="utf-8", newline="") as fh:
            writer = csv.writer(fh)
            writer.writerow(["metric", "unit", "n", "median", "min", "max", "spread",
                             "stdev", "iqr", "mad", "relative_spread", "values"])
            for name, entry in table.items():
                writer.writerow([name, UNITS.get(name, ""), entry.get("n"),
                                 entry.get("median"), entry.get("min"), entry.get("max"),
                                 entry.get("spread"), entry.get("stdev"), entry.get("iqr"),
                                 entry.get("mad"), entry.get("relative_spread"),
                                 " ".join(str(v) for v in entry.get("values", []))])
        print(f"wrote {args.csv}")

    print(f"measured repetitions: {len(measured)} (asked at least {args.min_reps}); "
          f"warm-up: {len(warmup)}")
    for name, entry in table.items():
        if entry.get("median") is None:
            print(f"  {name}: not measured")
            continue
        line = (f"  {name}: median {entry['median']} {UNITS.get(name, '')} "
                f"(min {entry['min']}, max {entry['max']}, spread {entry['spread']}")
        if "relative_spread" in entry and entry["relative_spread"] is not None:
            line += f", relative spread {entry['relative_spread']:.3%}"
        print(line + ")")
    for problem in problems:
        print(f"FAIL  {problem}")

    if args.summary_file:
        lines = [f"### benchmark: {document['label']}", "",
                 f"- command: `{document['command']}`",
                 f"- measured repetitions: {len(measured)} (warm-up {len(warmup)}, "
                 f"minimum {args.min_reps})",
                 f"- environment: {document['environment_identity'].get('cpu_model')} "
                 f"({document['environment_identity'].get('runner_arch')}), "
                 f"{document['environment_identity'].get('commit_sha')}",
                 "", "| metric | median | min | max | relative spread | values |",
                 "|---|---:|---:|---:|---:|---|"]
        for name, entry in table.items():
            if entry.get("median") is None:
                lines.append(f"| {name} | not measured | | | | |")
                continue
            spread = entry.get("relative_spread")
            lines.append(f"| {name} | {entry['median']} | {entry['min']} | "
                         f"{entry['max']} | "
                         f"{'—' if spread is None else format(spread, '.3%')} | "
                         f"{', '.join(format(v, '.6g') for v in entry['values'])} |")
        lines += ["", f"- energy: {ENERGY_REASON}"]
        for problem in problems:
            lines.append(f"- **{problem}**")
        with open(args.summary_file, "a", encoding="utf-8") as fh:
            fh.write("\n".join(lines) + "\n")
    return 1 if problems else 0


# ---------------------------------------------------------------------------
# command line
# ---------------------------------------------------------------------------

def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="subcommand", required=True)

    env = sub.add_parser("environment", help="write environment.json")
    env.add_argument("--out", required=True)
    env.add_argument("--label", default=None)
    env.add_argument("--commit", default=None,
                     help="override the commit SHA instead of reading `git rev-parse HEAD`")
    env.set_defaults(func=environment)

    mea = sub.add_parser("measure", help="write metrics.json, metrics.csv and time.txt")
    mea.add_argument("--label", required=True)
    mea.add_argument("--command", default=None, help="the command that was timed")
    mea.add_argument("--time-file", default=None, help="raw output of `/usr/bin/time -v -o`")
    mea.add_argument("--environment", default=None)
    mea.add_argument("--out-dir", required=True)
    mea.add_argument("--exit-code", type=int, default=None,
                     help="exit status of the timed command")
    mea.add_argument("--step", action="append", default=None,
                     metavar="NAME=STATUS", help="status of a test suite of the job")
    mea.add_argument("--work-units", type=float, default=None,
                     help="a count (replicates, sections) to divide by wall time")
    mea.add_argument("--no-page-context", action="store_true",
                     help="declare that this platform does not report page faults and "
                          "context switches; they are then recorded as unavailable")
    mea.add_argument("--summary-file", default=None)
    mea.set_defaults(func=measure)

    ben = sub.add_parser("benchmark", help="summarise repeated measurements of one command")
    ben.add_argument("--input", nargs="+", required=True,
                     help="metrics.json files (globs allowed)")
    ben.add_argument("--json", default=None)
    ben.add_argument("--csv", default=None)
    ben.add_argument("--label", default=None)
    ben.add_argument("--root", default=None, help="prefix to strip from listed file paths")
    ben.add_argument("--min-reps", type=int, default=5)
    ben.add_argument("--summary-file", default=None)
    ben.set_defaults(func=benchmark)

    a = ap.parse_args(argv)
    return a.func(a)


if __name__ == "__main__":
    raise SystemExit(main())
