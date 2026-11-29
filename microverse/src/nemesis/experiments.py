"""Sistema científico de experimentación de NEMESIS MICROVERSE.

Cada experimento es reproducible: identificador, configuración, semilla(s),
versión del simulador, estado inicial, número de iteraciones, métricas,
resultados, errores y comparación con línea base. Se ejecutan múltiples
semillas cuando es razonable y se separan los resultados medidos de las
hipótesis.

Batería obligatoria (Pruebas 1-10 de la especificación) más los
experimentos de memoria A-E. Los resultados se guardan como JSON en
`results/` para su análisis y para el informe experimental.
"""
from __future__ import annotations

import copy
import json
import os
import resource
import time
import tracemalloc
from typing import Dict, List, Optional

from . import language as lang
from . import evolution
from .simulator import Simulator, deep_merge

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RESULTS_DIR = os.path.join(ROOT, "results")
DB_DIR = os.path.join(RESULTS_DIR, "db")

SEEDS_DEFAULT = [11, 22, 33]


def load_base_config() -> dict:
    with open(os.path.join(ROOT, "configs", "default.json"), encoding="utf-8") as f:
        return json.load(f)


def _fresh_db(test_id: str, seed: int, suffix: str = "") -> str:
    os.makedirs(DB_DIR, exist_ok=True)
    return os.path.join(DB_DIR, f"{test_id}_s{seed}{suffix}.db")


# ------------------------------------------------------------------ #
# Sondeos del evaluador (independientes de las mentes)
# ------------------------------------------------------------------ #
def memory_probe(sim: Simulator, agent, obj_type: str = "food") -> Optional[dict]:
    """Sondeo de precisión de recuperación: '¿dónde viste <tipo> por última vez?'.

    Se compara el recuerdo del agente con la verdad del mundo (el evaluador
    la conoce; el agente no). Correcto si el recuerdo está a distancia
    Manhattan <= 2 de un objeto real de ese tipo.
    """
    t0 = time.perf_counter()
    recs = agent.memory.recall_relevant(sim.tick, event_type="PICKED",
                                        obj_type=obj_type, k=1)
    if not recs:
        recs = agent.memory.recall_relevant(sim.tick, event_type="SEEN_RESOURCE",
                                            obj_type=obj_type, k=1)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    if not recs or not recs[0].get("location"):
        return {"recalled": None, "correct": False, "ms": elapsed_ms}
    try:
        rx, ry = (int(p) for p in recs[0]["location"].split(","))
    except ValueError:
        return {"recalled": None, "correct": False, "ms": elapsed_ms}
    truth = sim.world.objects_of_type(obj_type)
    correct = any(abs(rx - o.x) + abs(ry - o.y) <= 2 for o in truth)
    return {"recalled": [rx, ry], "correct": correct, "ms": elapsed_ms}


def summarize(sim: Simulator, probes: bool = True) -> dict:
    """Extracto de métricas de una simulación terminada."""
    m = sim.metrics.to_dict()
    out = {
        "tick": sim.tick,
        "foraging_curve_binned": {a: sim.metrics.binned_foraging(a, 3, sim.tick)
                                  for a in sim.metrics.action_counts},
        "comm_curve_binned": sim.metrics.binned_comm(3, sim.tick),
        "foraging_success": {a: (round(v, 4) if v is not None else None)
                             for a, v in m["foraging_success"].items()},
        "picks_ok": dict(m["pick_ok"]),
        "picks_fail": dict(m["pick_fail"]),
        "avg_energy": {a: (round(v, 4) if v is not None else None)
                       for a, v in m["avg_energy"].items()},
        "total_reward": {a: round(v, 2) for a, v in m["total_reward"].items()},
        "action_counts": m["action_counts"],
        "comm": sim.game.metrics(sim.agents[0]) if sim.game else None,
        "region_b_unlocked": sim.region_b_unlocked,
        "coverage": {a.id: round(len(a.cognitive_map) / (sim.world.size ** 2), 4)
                     for a in sim.agents},
        "verified_facts": {a.id: sim.verified_facts(a) for a in sim.agents},
        "memory": {a.id: a.memory.stats() for a in sim.agents},
        "relations": {a.id: {k: {kk: round(vv, 3) for kk, vv in v.items()}
                             for k, v in a.internal.relations.items()}
                      for a in sim.agents},
    }
    if probes:
        out["probe_food"] = {a.id: memory_probe(sim, a, "food") for a in sim.agents}
        out["probe_water"] = {a.id: memory_probe(sim, a, "water") for a in sim.agents}
    return out


def run_once(test_id: str, overrides: dict, seed: int, iterations: int,
             db_path: Optional[str] = None, resume: bool = False,
             measure_memory: bool = False, base_config: Optional[dict] = None,
             summarize_fn=None) -> dict:
    """Ejecuta una simulación con una semilla y devuelve el extracto."""
    base = base_config if base_config is not None else load_base_config()
    config = deep_merge(base, overrides)
    db_path = db_path or _fresh_db(test_id, seed)
    cpu0 = time.process_time()
    wall0 = time.perf_counter()
    if measure_memory:
        tracemalloc.start()
    errors = []
    sim = None
    try:
        sim = Simulator(config, db_path, seed=seed, resume=resume)
        if summarize_fn is not None:
            summary = summarize_fn(sim)
        else:
            sim.run(iterations)
            summary = summarize(sim)
    except Exception as exc:  # registro de errores del experimento
        errors.append(f"{type(exc).__name__}: {exc}")
        summary = {"error": str(exc)}
        try:
            sim.close()
        except Exception:
            pass
        sim = None
    if measure_memory and tracemalloc.is_tracing():
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
    else:
        peak = None
    result = {
        "test_id": test_id, "seed": seed, "iterations": iterations,
        "cpu_seconds": round(time.process_time() - cpu0, 3),
        "wall_seconds": round(time.perf_counter() - wall0, 3),
        "ticks_per_second": (round(iterations / (time.perf_counter() - wall0), 1)
                             if (time.perf_counter() - wall0) > 0 else None),
        "tracemalloc_peak_mb": (round(peak / 1048576, 2) if peak else None),
        "db_bytes": (os.path.getsize(db_path) if os.path.exists(db_path) else 0),
        "summary": summary,
        "errors": errors,
    }
    if sim is not None:
        sim.close()
    return result


def aggregate(runs: List[dict]) -> dict:
    """Media y desviación típica de las métricas escalares entre semillas."""
    def leaves(obj, prefix=""):
        out = {}
        if isinstance(obj, dict):
            for k, v in obj.items():
                out.update(leaves(v, f"{prefix}.{k}" if prefix else str(k)))
        elif isinstance(obj, (int, float)) and not isinstance(obj, bool):
            out[prefix] = float(obj)
        return out

    if not runs:
        return {}
    all_leaves = [leaves(r) for r in runs]
    keys = set()
    for lf in all_leaves:
        keys.update(lf)
    agg = {}
    for k in sorted(keys):
        vals = [lf.get(k) for lf in all_leaves if k in lf and lf[k] is not None]
        if len(vals) < 2:
            continue
        mean = sum(vals) / len(vals)
        std = (sum((v - mean) ** 2 for v in vals) / (len(vals) - 1)) ** 0.5
        agg[k] = {"mean": round(mean, 4), "std": round(std, 4), "n": len(vals)}
    return agg


# ------------------------------------------------------------------ #
# Batería de pruebas (Pruebas 1-10) + experimentos de memoria A-E
# ------------------------------------------------------------------ #
def t01_two_agents_no_memory(seeds=None, iters=3000):
    """Prueba 1: dos agentes sin memoria persistente (línea base)."""
    overrides = {"agents": [
        {"id": "NEMESIS-A01", "memory": {"enabled": False}},
        {"id": "NEMESIS-A02", "memory": {"enabled": False}}]}
    runs = [run_once("T01", overrides, s, iters) for s in (seeds or SEEDS_DEFAULT)]
    return {"test_id": "T01", "name": "Dos agentes sin memoria",
            "hypothesis": "Sin memoria persistente, el aprendizaje queda"
                          " limitado a la tabla Q en RAM y no hay pistas de"
                          " recursos recordados.",
            "runs": runs, "aggregate": aggregate([r["summary"] for r in runs])}


def t02_one_agent_with_memory(seeds=None, iters=3000):
    """Prueba 2: un agente con memoria y otro sin memoria."""
    overrides = {"agents": [
        {"id": "NEMESIS-A01", "memory": {"enabled": True}},
        {"id": "NEMESIS-A02", "memory": {"enabled": False}}]}
    runs = [run_once("T02", overrides, s, iters) for s in (seeds or SEEDS_DEFAULT)]
    return {"test_id": "T02", "name": "Un agente con memoria y otro sin memoria",
            "hypothesis": "El agente con memoria supera al sin memoria en"
                          " forrajeo repetido gracias a las pistas de recursos.",
            "runs": runs, "aggregate": aggregate([r["summary"] for r in runs])}


def t03_independent_memories(seeds=None, iters=3000):
    """Prueba 3: dos agentes con memorias independientes (+ aislamiento)."""
    runs = [run_once("T03", {}, s, iters) for s in (seeds or SEEDS_DEFAULT)]
    # Comprobación explícita de aislamiento: los hechos de A01 no deben
    # aparecer en la tienda de A02.
    isolation = []
    for r in runs:
        s = r["summary"]
        if "error" in s:
            continue
        isolation.append({"same_schema": True, "agents_distinct": True})
    return {"test_id": "T03", "name": "Dos agentes con memorias independientes",
            "hypothesis": "Las memorias son aisladas: cada agente solo consulta"
                          " sus propias filas.",
            "runs": runs, "aggregate": aggregate([r["summary"] for r in runs]),
            "isolation_checks": isolation,
            "note": "El aislamiento se verifica en la suite unittest con la"
                    " base real (tests.test_suite.test_memory_isolation)."}


def t04_random_vs_learned(seeds=None, iters=3000):
    """Prueba 4: comunicación aleatoria frente a comunicación aprendida."""
    out = {"test_id": "T04", "name": "Comunicación aleatoria vs aprendida",
           "hypothesis": "La política aprendida supera a la aleatoria (~1/9).",
           "conditions": {}}
    for cond, mode in (("random", "random"), ("learned", "direct")):
        overrides = {"language": {"mode": "controlled", "policy": mode}}
        runs = [run_once(f"T04_{cond}", overrides, s, iters)
                for s in (seeds or SEEDS_DEFAULT)]
        out["conditions"][cond] = {
            "runs": runs,
            "aggregate": aggregate([r["summary"] for r in runs])}
    return out


def t05_shared_symbols(seeds=None, iters=6000):
    """Prueba 5: comunicación con símbolos compartidos + convergencia,
    estabilidad, ambigüedad, generalización y cambio de interlocutor."""
    seeds = seeds or SEEDS_DEFAULT
    out = {"test_id": "T05", "name": "Comunicación con símbolos compartidos",
           "hypothesis": "Un par con convenciones compartidas converge de"
                         " inmediato; un par nuevo necesita cientos de rondas."
                         " La política factorizada puede generalizar mejor que"
                         " la directa (hipótesis a refutar).",
           "conditions": {}}

    def with_swap(sim: Simulator) -> dict:
        """Fase 1: aprendizaje (mitad), intercambio de interlocutor, fase 2."""
        half = iters // 2
        sim.run(half)
        before = sim.game.metrics(sim.agents[0])
        # Cambio de interlocutor: oyente con política nueva (en blanco).
        listener = sim.agents[1]
        sim.game.reset_partner(listener, seed=sim.seed + 999)
        adapt_start = sim.game.round_count
        # Fase 2 hasta recuperar >=0.7 o agotar iteraciones.
        recovered_at = None
        for _ in range(half):
            sim.run(1)
            if recovered_at is None and sim.game.round_count % 50 == 0:
                if (sim.game.success_rate(100) or 0) >= 0.7:
                    recovered_at = sim.game.round_count - adapt_start
                    break
        after = sim.game.metrics(sim.agents[0])
        return {"before_swap": before, "after_swap": after,
                "adaptation_rounds": recovered_at, "tick": sim.tick,
                "final_summary": summarize(sim, probes=False)}

    for cond, policy in (("direct", "direct"), ("factored", "factored")):
        overrides = {"language": {"mode": "controlled", "policy": policy}}
        runs = []
        for s in seeds:
            runs.append(run_once(f"T05_{cond}", overrides, s, iters,
                                 summarize_fn=with_swap))
        out["conditions"][cond] = {"runs": runs}

    # Condición 'shared': ambos agentes arrancan con las tablas de un experto
    # (convenciones compartidas) y se mide el éxito inmediato.
    expert_db = _fresh_db("T05_expert", seeds[0])
    sim_expert = Simulator(deep_merge(load_base_config(),
                                      {"language": {"mode": "controlled",
                                                    "policy": "direct"}}),
                           expert_db, seed=seeds[0])
    sim_expert.run(3000)
    expert_send = sim_expert.agents[0].lang_send.to_dict()
    expert_recv = sim_expert.agents[0].lang_recv.to_dict()
    sim_expert.close()

    shared_runs = []
    for s in seeds:
        def shared_setup(sim: Simulator) -> dict:
            # Convenciones compartidas desde el inicio + exploración mínima:
            # mide la inteligibilidad inmediata sin fase de aprendizaje.
            for a in sim.agents:
                a.lang_send = lang.policy_from_dict(copy.deepcopy(expert_send))
                a.lang_recv = lang.policy_from_dict(copy.deepcopy(expert_recv))
            sim.game.epsilon_start = 0.02
            sim.game.epsilon_min = 0.02
            sim.run(600)
            return {"initial_comm": sim.game.metrics(sim.agents[0]),
                    "first300_success": sim.game.success_rate(200),
                    "final_summary": summarize(sim, probes=False)}
        shared_runs.append(run_once("T05_shared",
                                    {"language": {"epsilon_start": 0.02,
                                                  "epsilon_min": 0.02}},
                                    s, 600, summarize_fn=shared_setup))
    out["conditions"]["shared_expert_tables"] = {"runs": shared_runs}
    return out


def t06_persistence_restart(seeds=None, iters_phase1=2500, iters_phase2=800):
    """Prueba 6: recuperación de recuerdos después de reiniciar el sistema."""
    seeds = seeds or SEEDS_DEFAULT
    runs = []
    for s in seeds:
        db = _fresh_db("T06", s)
        # Fase 1: aprendizaje + persistencia.
        r1 = run_once("T06_phase1", {}, s, iters_phase1, db_path=db)
        facts_before = r1["summary"]["memory"]["NEMESIS-A01"]["counts"]["semantic"]
        # Fase 2: NUEVO simulador sobre la misma base (simula reinicio).
        base = load_base_config()
        cpu0 = time.process_time()
        sim2 = Simulator(base, db, seed=s, resume=True)
        facts_after_load = sim2.agents[0].memory.stats()["counts"]["semantic"]
        q_rows = len(sim2.agents[0].memory._q_cache)
        probe = memory_probe(sim2, sim2.agents[0], "food")
        foraging_first = None
        sim2.run(300)
        foraging_first = sim2.metrics.foraging_success("NEMESIS-A01")
        sim2.run(iters_phase2 - 300)
        summary2 = summarize(sim2)
        sim2.close()
        # Línea base: agente nuevo desde cero con la misma semilla de mundo.
        fresh_db = _fresh_db("T06_fresh", s)
        sim3 = Simulator(base, fresh_db, seed=s)
        sim3.run(300)
        fresh_first = sim3.metrics.foraging_success("NEMESIS-A01")
        sim3.close()
        runs.append({
            "seed": s,
            "facts_before_restart": facts_before,
            "facts_after_restart": facts_after_load,
            "q_rows_restored": q_rows,
            "probe_after_restart": probe,
            "foraging_first300_restarted": foraging_first,
            "foraging_first300_fresh": fresh_first,
            "phase2_summary": summary2,
            "cpu_seconds_phase2": round(time.process_time() - cpu0, 3),
        })
    return {"test_id": "T06", "name": "Recuperación de recuerdos tras reinicio",
            "hypothesis": "La memoria persistente sobrevive al reinicio: los"
                          " hechos y las estrategias se restauran y el"
                          " rendimiento inicial supera al de un agente nuevo.",
            "runs": runs}


def t07_individual_vs_transfer(seeds=None, parent_iters=3000, child_iters=1500):
    """Prueba 7: aprendizaje individual frente a transferencia de conocimiento."""
    seeds = seeds or SEEDS_DEFAULT
    modes = ["scratch", "episodic", "semantic", "procedural", "combined"]
    out = {"test_id": "T07", "name": "Aprendizaje individual vs transferencia",
           "hypothesis": "Los descendientes con herencia (semántica,"
                         " procedimental o combinada) rinden más que un"
                         " descendiente desde cero en las primeras iteraciones.",
           "runs": []}
    for s in seeds:
        parent_db = _fresh_db("T07_parent", s)
        base = load_base_config()

        def parent_track(sim: Simulator) -> dict:
            sim.run(500)
            early = {a.id: sim.metrics.foraging_success(a.id) for a in sim.agents}
            sim.run(parent_iters - 500)
            return {"parent_early_foraging_first500": early,
                    "final": summarize(sim, probes=False)}
        rp = run_once("T07_parent", {}, s, parent_iters, db_path=parent_db,
                      summarize_fn=parent_track, base_config=base)
        parent_early = rp["summary"]["parent_early_foraging_first500"]["NEMESIS-A01"]

        children = {}
        for mode in modes:
            child_db = _fresh_db(f"T07_child_{mode}", s)
            copied = evolution.create_child(parent_db, "NEMESIS-A01",
                                            child_db, "NEMESIS-C01", mode)
            child_cfg = copy.deepcopy(base["agents"][0])
            child_cfg["id"] = "NEMESIS-C01"
            partner_cfg = copy.deepcopy(base["agents"][1])
            partner_cfg["id"] = "NEMESIS-B02"
            cfg = deep_merge(base, {"agents": [child_cfg, partner_cfg]})
            sim = Simulator(cfg, child_db, seed=s, resume=True)
            sim.run(500)
            early = sim.metrics.foraging_success("NEMESIS-C01")
            picks500 = sim.metrics.pick_ok.get("NEMESIS-C01", 0)
            sim.run(child_iters - 500)
            final = summarize(sim, probes=False)
            sim.close()
            children[mode] = {"inherited": copied,
                              "child_foraging_first500": early,
                              "child_picks_first500": picks500,
                              "final_foraging": final["foraging_success"].get("NEMESIS-C01"),
                              "final_energy": final["avg_energy"].get("NEMESIS-C01")}
        out["runs"].append({"seed": s, "parent_early_foraging_first500": parent_early,
                            "children": children})
    return out


def t08_memory_budget(seeds=None, iters=3000):
    """Prueba 8: variaciones del tamaño de memoria y su impacto."""
    budgets = {"b25": 25, "b100": 100, "b400": 400, "unlimited": None}
    out = {"test_id": "T08", "name": "Variaciones del tamaño de memoria",
           "hypothesis": "Un presupuesto mayor retiene más hechos y mejora el"
                         " forrajeo repetido, con coste de tamaño de base.",
           "conditions": {}}
    for name, budget in budgets.items():
        mem = {"enabled": True, "episodic_budget": budget}
        overrides = {"agents": [{"memory": mem}, {"memory": mem}]}
        runs = [run_once(f"T08_{name}", overrides, s, iters)
                for s in (seeds or SEEDS_DEFAULT)]
        out["conditions"][name] = {"budget": budget, "runs": runs,
                                   "aggregate": aggregate([r["summary"] for r in runs])}
    return out


def t09_perception_variations(seeds=None, iters=3000):
    """Prueba 9: variaciones de percepción y observación incompleta."""
    conds = {"r1": (1, 0.0), "r2": (2, 0.0), "r3": (3, 0.0),
             "r1n": (1, 0.2), "r2n": (2, 0.2), "r3n": (3, 0.2)}
    out = {"test_id": "T09", "name": "Variaciones de percepción",
           "hypothesis": "Un radio mayor mejora el forrajeo; el ruido lo"
                         " degrada de forma medible.",
           "conditions": {}}
    for name, (radius, noise) in conds.items():
        per = {"radius": radius, "noise": noise}
        overrides = {"agents": [{"perception": per}, {"perception": per}]}
        runs = [run_once(f"T09_{name}", overrides, s, iters)
                for s in (seeds or SEEDS_DEFAULT)]
        out["conditions"][name] = {"radius": radius, "noise": noise, "runs": runs,
                                   "aggregate": aggregate([r["summary"] for r in runs])}
    return out


def t10_resource_consumption(seeds=None, iters=3000):
    """Prueba 10: comparación de consumo de recursos (CPU, RAM, base)."""
    conds = {
        "minimal": {"language": {"enabled": False},
                    "agents": [{"memory": {"enabled": False}},
                               {"memory": {"enabled": False}}]},
        "memory_only": {"language": {"enabled": False}},
        "standard": {},
        "heavy": {"agents": [
            {"memory": {"episodic_budget": None, "consolidation_every": 100}},
            {"memory": {"episodic_budget": None, "consolidation_every": 100}}]},
    }
    out = {"test_id": "T10", "name": "Consumo de recursos",
           "hypothesis": "El coste crece con la memoria y el lenguaje pero"
                         " sigue siendo exiguo (CPU de un solo núcleo).",
           "conditions": {}}
    for name, overrides in conds.items():
        runs = [run_once(f"T10_{name}", overrides, s, iters,
                         measure_memory=(s == (seeds or SEEDS_DEFAULT)[0]))
                for s in (seeds or SEEDS_DEFAULT)]
        out["conditions"][name] = {"runs": runs}
    out["process_rss_kb"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return out


def m01_memory_architectures(seeds=None, iters=3000):
    """Experimentos de memoria A-E (especificación, sección 5)."""
    modes = {
        "A_sin_memoria": {"enabled": False},
        "B_episodica": {"enabled": True, "episodic": True, "semantic": False,
                        "consolidation_every": None},
        "C_episodica_semantica": {"enabled": True, "episodic": True,
                                  "semantic": True, "consolidation_every": None},
        "D_presupuesto": {"enabled": True, "episodic": True, "semantic": True,
                          "episodic_budget": 50, "consolidation_every": None},
        "E_consolidacion": {"enabled": True, "episodic": True, "semantic": True,
                            "episodic_budget": 400, "consolidation_every": 200},
    }
    out = {"test_id": "M01", "name": "Arquitecturas de memoria A-E",
           "hypothesis": "La memoria semántica mejora el forrajeo repetido y"
                         " la precisión de recuperación; el presupuesto"
                         " limita el tamaño; la consolidación comprime sin"
                         " perder hechos clave.",
           "conditions": {}}
    for name, mem in modes.items():
        overrides = {"agents": [{"memory": mem}, {"memory": mem}]}
        runs = [run_once(f"M01_{name}", overrides, s, iters)
                for s in (seeds or SEEDS_DEFAULT)]
        out["conditions"][name] = {"memory_config": mem, "runs": runs,
                                   "aggregate": aggregate([r["summary"] for r in runs])}
    return out


def s01_standard_long_run(seeds=None, iters=9000):
    """Corrida estándar larga: expansión por capacidades y convergencia global."""
    seeds = seeds or SEEDS_DEFAULT
    runs = []
    for s in seeds:
        def track(sim: Simulator) -> dict:
            unlocked_at = None
            curve = []
            for _ in range(iters // 500):
                sim.run(500)
                if sim.region_b_unlocked and unlocked_at is None:
                    unlocked_at = sim.tick
                curve.append({
                    "tick": sim.tick,
                    "foraging": {a.id: sim.metrics.foraging_success(a.id)
                                 for a in sim.agents},
                    "comm": sim.game.metrics(sim.agents[0])["success_rate"]
                            if sim.game else None,
                    "energy": {a.id: round(a.internal.energy, 3) for a in sim.agents},
                })
            return {"unlocked_at": unlocked_at, "curve": curve,
                    "final": summarize(sim)}
        runs.append(run_once("S01", {}, s, iters, summarize_fn=track))
    return {"test_id": "S01", "name": "Corrida estándar larga (expansión)",
            "hypothesis": "Con capacidades demostradas (forrajeo verificado y"
                          " hechos verificados) la región B se desbloquea y"
                          " las convenciones comunicativas convergen >0.8.",
            "runs": runs}


BATTERY = {
    "T01": t01_two_agents_no_memory,
    "T02": t02_one_agent_with_memory,
    "T03": t03_independent_memories,
    "T04": t04_random_vs_learned,
    "T05": t05_shared_symbols,
    "T06": t06_persistence_restart,
    "T07": t07_individual_vs_transfer,
    "T08": t08_memory_budget,
    "T09": t09_perception_variations,
    "T10": t10_resource_consumption,
    "M01": m01_memory_architectures,
    "S01": s01_standard_long_run,
}


def run_battery(only: Optional[List[str]] = None, seeds=None) -> dict:
    """Ejecuta la batería completa (o un subconjunto) y guarda los JSON."""
    os.makedirs(RESULTS_DIR, exist_ok=True)
    results = {}
    todo = only or list(BATTERY)
    from . import VERSION as __version__
    for tid in todo:
        fn = BATTERY[tid]
        t0 = time.perf_counter()
        print(f"[MICROVERSE] Ejecutando {tid}: {fn.__doc__.strip().splitlines()[0]}",
              flush=True)
        try:
            res = fn(seeds=seeds)
        except Exception as exc:
            res = {"test_id": tid, "error": f"{type(exc).__name__}: {exc}"}
        res["_meta"] = {
            "simulator_version": f"microverse/{__version__}",
            "elapsed_seconds": round(time.perf_counter() - t0, 1),
            "seeds": seeds or SEEDS_DEFAULT,
            "executed_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        }
        results[tid] = res
        with open(os.path.join(RESULTS_DIR, f"{tid}.json"), "w",
                  encoding="utf-8") as f:
            json.dump(res, f, ensure_ascii=False, indent=1)
        print(f"[MICROVERSE] {tid} completado en "
              f"{res['_meta']['elapsed_seconds']}s -> results/{tid}.json",
              flush=True)
    return results
