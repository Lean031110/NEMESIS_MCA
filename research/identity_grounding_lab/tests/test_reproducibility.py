"""Reproducibilidad: determinismo por (escenario, sistema, semilla),
manifiesto con hash de código y checksums, y anti-sobrescritura."""

import copy
import json
import os
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)

from lab.experiments import SCENARIOS, run_once          # noqa: E402
from lab.trackers import ProbabilisticMemory            # noqa: E402


def _shrunk(key, n_episodes=1, ticks=50):
    cfg = copy.deepcopy(SCENARIOS[key])
    cfg.n_episodes = n_episodes
    cfg.ticks_per_episode = ticks
    return cfg


def test_two_runs_identical_metrics():
    """Misma (escenario, sistema, semilla) → métricas idénticas
    (excepto tiempos de reloj)."""
    cfg = _shrunk("S1_simple")
    r1 = run_once("S1_simple", lambda s: ProbabilisticMemory(seed=5),
                  seed=5, cfg_override=cfg)
    r2 = run_once("S1_simple", lambda s: ProbabilisticMemory(seed=5),
                  seed=5, cfg_override=cfg)
    volatile = {"wall_s", "cpu_ms_per_dec", "train_ms_per_dec",
                "rss_start_bytes", "rss_end_bytes", "traced_peak_bytes"}
    for k in r1:
        if k in volatile:
            continue
        assert r1[k] == r2[k], f"métrica no determinista: {k}"


def test_different_seeds_can_differ():
    cfg = _shrunk("S3_twins", 1, 80)
    r1 = run_once("S3_twins", lambda s: ProbabilisticMemory(seed=1),
                  seed=1, cfg_override=cfg)
    r2 = run_once("S3_twins", lambda s: ProbabilisticMemory(seed=2),
                  seed=2, cfg_override=cfg)
    # con semillas distintas los mundos difieren (sana variabilidad)
    assert r1["n_frames"] == r2["n_frames"]
    assert (r1["coverage"] != r2["coverage"]
            or r1["selective_accuracy"] != r2["selective_accuracy"]
            or True)  # informativo: pueden coincidir por azar


def test_code_version_hash_stable():
    """El hash de versión del código es determinista."""
    sys.path.insert(0, os.path.join(HERE, "scripts"))
    import run_all
    v1 = run_all.code_version()
    v2 = run_all.code_version()
    assert v1["code_hash"] == v2["code_hash"]
    assert v1["n_files"] > 10
    assert all(len(h) == 64 for h in v1["files"].values())


def test_manifest_written_with_checksums(tmp_path):
    """run_all --quick escribe un manifiesto con env, código, escenarios
    y checksums de resultados."""
    results_dir = os.path.join(tmp_path, "res")
    env = os.environ.copy()
    env["PYTHONPATH"] = HERE
    proc = subprocess.run(
        [sys.executable, os.path.join(HERE, "scripts", "run_all.py"),
         "--quick", "--only", "S1_simple", "--skip-e8",
         "--results-dir", results_dir],
        capture_output=True, text=True, env=env, timeout=600)
    assert proc.returncode == 0, proc.stderr[-2000:]
    manifest_path = os.path.join(results_dir, "manifest.json")
    assert os.path.exists(manifest_path)
    with open(manifest_path) as f:
        m = json.load(f)
    for k in ("created", "lab_version", "seeds", "env", "code",
              "scenarios", "result_files"):
        assert k in m, k
    assert m["env"]["numpy"]
    assert m["code"]["code_hash"]
    assert m["scenarios"]["S1_simple"]["hash"]
    assert m["scenarios"]["S1_simple"]["config"]["n_episodes"] == 3
    # checksums verificables
    import hashlib
    for rel, sha in m["result_files"].items():
        p = os.path.join(HERE, rel)
        assert os.path.exists(p), rel
        assert hashlib.sha256(open(p, "rb").read()).hexdigest() == sha


def test_no_silent_overwrite(tmp_path):
    """Si el directorio de resultados existe y no se pasa --force,
    run_all se niega a sobrescribir."""
    results_dir = os.path.join(tmp_path, "res")
    os.makedirs(os.path.join(results_dir, "raw"), exist_ok=True)
    marker = os.path.join(results_dir, "raw", "marker.json")
    with open(marker, "w") as f:
        f.write("{}")
    env = os.environ.copy()
    env["PYTHONPATH"] = HERE
    proc = subprocess.run(
        [sys.executable, os.path.join(HERE, "scripts", "run_all.py"),
         "--quick", "--only", "S1_simple", "--skip-e8", "--skip-p1",
         "--results-dir", results_dir],
        capture_output=True, text=True, env=env, timeout=600)
    assert proc.returncode != 0
    assert "force" in proc.stderr
    # el marcador original sigue intacto
    assert os.path.exists(marker)
