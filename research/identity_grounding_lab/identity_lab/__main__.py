from __future__ import annotations
import argparse
import csv
import hashlib
import json
import platform
from pathlib import Path
import statistics
import sys
from .core import SCENARIOS, make_stream, public_observation_dict, run_language_seed, run_seed

ROOT = Path(__file__).resolve().parents[1]


def summarize_rows(rows: list[dict]) -> list[dict]:
    """Aggregate numeric metrics even when early rows contain optional nulls."""
    grouped: dict[tuple[str, str], list[dict]] = {}
    for row in rows:
        grouped.setdefault((str(row["scenario"]), str(row["agent"])), []).append(row)
    excluded = {"scenario", "agent", "seed", "rss_scope"}
    metric_keys = list(dict.fromkeys(
        key for row in rows for key, value in row.items()
        if key not in excluded and isinstance(value, (float, int))
    ))
    summary = []
    for (scenario, agent), group in sorted(grouped.items()):
        out = {"scenario": scenario, "agent": agent, "n_runs": len(group)}
        for key in metric_keys:
            vals = [float(r[key]) for r in group if isinstance(r.get(key), (float, int))]
            out[f"{key}_mean"] = round(statistics.mean(vals), 6) if vals else None
            out[f"{key}_sd"] = round(statistics.stdev(vals), 6) if len(vals) > 1 else (0.0 if vals else None)
        summary.append(out)
    return summary


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description="Laboratorio local de identidad y grounding")
    parser.add_argument("command", choices=("run", "demo"), nargs="?", default="run")
    parser.add_argument("--seeds", type=int, nargs="+", default=[11, 23, 37, 41, 59])
    parser.add_argument("--out", type=Path, default=ROOT / "results")
    args = parser.parse_args()
    if args.command == "demo":
        write_demo(ROOT / "data")
        return
    rows = []
    language_rows = []
    for seed in args.seeds:
        rows.extend(run_seed(seed))
        language_rows.append(run_language_seed(seed))
    args.out.mkdir(parents=True, exist_ok=True)
    json_path = args.out / "runs.json"
    csv_path = args.out / "runs.csv"
    json_path.write_text(json.dumps(rows, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    language_json_path = args.out / "language_runs.json"
    language_csv_path = args.out / "language_runs.csv"
    language_json_path.write_text(json.dumps(language_rows, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    with language_csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(language_rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(language_rows)
    language_metrics = ["n_demonstrations", "n_queries", "n_resolved", "n_correct",
                        "n_ambiguous_abstentions", "conditional_accuracy", "coverage",
                        "latency_ms_mean", "latency_ms_p95"]
    language_summary = {"component": "grounding_referencial", "scenario": "referencias_linguisticas",
                        "n_runs": len(language_rows)}
    for key in language_metrics:
        values = [float(row[key]) for row in language_rows]
        language_summary[f"{key}_mean"] = round(statistics.mean(values), 6)
        language_summary[f"{key}_sd"] = round(statistics.stdev(values), 6) if len(values) > 1 else 0.0
    language_summary_path = args.out / "language_summary.json"
    language_summary_path.write_text(json.dumps(language_summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    summary = summarize_rows(rows)
    summary_path = args.out / "summary.json"
    summary_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    core_path = Path(__file__).with_name("core.py")
    cli_path = Path(__file__)
    digest = hashlib.sha256(core_path.read_bytes() + cli_path.read_bytes()).hexdigest()
    manifest = {
        "lab": "nemesis-identity-grounding-lab",
        "protocol_version": 2,
        "seeds": args.seeds,
        "scenarios": list(SCENARIOS),
        "agents": ["sin_memoria", "caracteristicas_manuales", "prototipos", "memoria_temporal",
                   "embedding_aprendido", "memoria_probabilistica",
                   "identificacion_activa", "oraculo_evaluativo"],
        "separate_evaluation_components": ["grounding_referencial"],
        "python": sys.version,
        "platform": platform.platform(),
        "processor": platform.processor() or "no declarado",
        "dependencies": [],
        "grounding_margin_threshold_l2": 0.025,
        "grounding_max_candidate_distance_l2": 1.0,
        "world_generator_sha256": sha256(core_path),
        "build_sha256": digest,
        "truth_channel": "solo-evaluador; fuera de Observation",
        "execution_mode": "local-offline-compatible",
    }
    manifest_path = args.out / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"runs={len(rows)} seeds={args.seeds} scenarios={len(SCENARIOS)}")
    print(f"CSV: {csv_path}\nJSON: {json_path}\nSummary: {summary_path}\n"
          f"Language CSV: {language_csv_path}\nLanguage summary: {language_summary_path}\nManifest: {manifest_path}")


def write_demo(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    events = make_stream("reconocimiento_sencillo", 11)[:8]
    # Observable packets and evaluator truth are separate files by construction.
    obs_path = path / "demo_observations.jsonl"
    labels_path = path / "demo_evaluator_labels.jsonl"
    with obs_path.open("w", encoding="utf-8") as fo, labels_path.open("w", encoding="utf-8") as fl:
        for e in events:
            fo.write(json.dumps(public_observation_dict(e.observation), ensure_ascii=False) + "\n")
            fl.write(json.dumps({"truth_id": e.truth_id, "scenario": e.scenario}, ensure_ascii=False) + "\n")
    print(f"Datos sintéticos: {obs_path} (entrada) y {labels_path} (solo evaluación)")


if __name__ == "__main__":
    main()
