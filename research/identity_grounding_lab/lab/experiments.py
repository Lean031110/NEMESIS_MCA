"""Registro de escenarios, factoría de sistemas y runner de experimentos.

Siete escenarios obligatorios (S1-S7) + E8 (escalado, medición REAL),
E9 (comparación controlada del aprendizaje activo), E10 (persistencia
SQLite medida) y P1 (sonda de percepción desde píxeles).

v2 — correcciones del runner:
* El frame público se VALIDA contra el contrato (lab/contract.py) antes
  de entregárselo a cualquier sistema: una fuga hace fallar el run.
* Las consultas lingüísticas se registran con las respuestas del canal
  PRIVADO del evaluador (private["query_correct"]); el agente solo ve
  las palabras.
* El log de detecciones distingue identidad confirmada (pred) de
  hipótesis (hypothesis/hyp_dist): las abstenciones llevan pred None.
* La vista de verdad (oracle_view) solo se construye para sistemas
  declarados needs_ground_truth (ORACLE, estrategia 'oracle' de E9),
  después de validar el frame público.

Cada run es una función determinista de (escenario, sistema, semilla);
los sistemas pasivos ven flujos idénticos con la misma semilla
(comparaciones emparejadas).
"""

from __future__ import annotations

import os
import tempfile
import time

import numpy as np

from . import contract, resources
from .metrics import (coverage_metrics, language_metrics, pairwise_prf,
                      risk_coverage_curve)
from .storage import SQLiteMemoryStore
from .trackers import (ActiveIdentification, AlwaysNew, GreedyMerge, Oracle,
                       ProbabilisticMemory, SpatioTemporal, StaticThreshold,
                       HashKeyMatcher)
from .trackers.embedding import EmbeddingThreshold
from .world import COLOR_ANCHORS, EntitySpec, ScenarioConfig, World


def _obj(color: str, pattern: str, pat_rgb=(0.18, 0.18, 0.22),
         speed: float = 0.05, **kw) -> EntitySpec:
    kw.setdefault("wear_rate", 0.5)
    return EntitySpec(kind="object", base_rgb=COLOR_ANCHORS[color],
                      pattern=pattern, pattern_rgb=pat_rgb, speed=speed, **kw)


def _npc(color: str, pattern: str, pat_rgb=(0.95, 0.92, 0.85),
         speed: float = 0.16, turn: float = 0.04, wobble: float = 0.08,
         name: str | None = None, **kw) -> EntitySpec:
    kw.setdefault("wear_rate", 0.5)
    return EntitySpec(kind="character", base_rgb=COLOR_ANCHORS[color],
                      pattern=pattern, pattern_rgb=pat_rgb, speed=speed,
                      turn_bias=turn, wobble=wobble, jitter=0.03, name=name,
                      **kw)


def _npc_color(rgb: tuple, pattern: str, pat_rgb=(0.95, 0.92, 0.85),
               speed: float = 0.16, turn: float = 0.04, wobble: float = 0.08,
               name: str | None = None, **kw) -> EntitySpec:
    kw.setdefault("wear_rate", 0.5)
    return EntitySpec(kind="character", base_rgb=rgb,
                      pattern=pattern, pattern_rgb=pat_rgb, speed=speed,
                      turn_bias=turn, wobble=wobble, jitter=0.03, name=name,
                      **kw)


# ---------------------------------------------------------------------------
# Scenarios (idénticos al spike v1: NO se retocan tras ver resultados)
# ---------------------------------------------------------------------------

SCENARIOS: dict[str, ScenarioConfig] = {}


def _reg(key, cfg, eval_skip, eval_episodes=None, desc=""):
    SCENARIOS[key] = cfg
    cfg.key = key
    cfg.eval_skip = eval_skip
    cfg.eval_episodes = eval_episodes
    cfg.desc = desc


# S1 — simple identification
_reg("S1_simple",
     ScenarioConfig(
         name="S1_simple", n_episodes=3, ticks_per_episode=240,
         entities=[
             _obj("roja", "dots"), _obj("verde", "stripes_h"),
             _obj("azul", "stripes_v"), _obj("amarilla", "solid"),
             _npc_color((0.85, 0.50, 0.10), "ring"),
             _npc_color((0.50, 0.15, 0.60), "dots"),
         ],
         occluders=[(15.4, 4.0, 16.6, 12.0)],
     ),
     eval_skip=0.25,
     desc="6 entidades distinguibles, 1 oclusor, 3 episodios")

# S2 — appearance change
_reg("S2_appearance",
     ScenarioConfig(
         name="S2_appearance", n_episodes=3, ticks_per_episode=240,
         entities=[
             _npc("amarilla", "ring", accessory_start=1),
             _npc("azul", "solid", growth=True),
             _npc("verde", "stripes_v", wear_rate=2.0),
             _obj("roja", "dots", wear_rate=2.0),
             _obj("verde", "stripes_h", wear_rate=2.0),
         ],
         occluders=[(10.0, 14.0, 11.0, 26.0), (22.0, 8.0, 23.0, 20.0)],
         lighting_drift_amp=0.12, lighting_gain_sigma=0.10, wear_rate=2.0,
         growth_rate=0.05,
     ),
     eval_skip=0.30,
     desc="deriva de iluminación fuerte, desgaste, accesorio y crecimiento")

# S3 — indistinguishable objects
_reg("S3_twins",
     ScenarioConfig(
         name="S3_twins", n_episodes=1, ticks_per_episode=360,
         entities=[
             _obj("azul", "dots", speed=0.30),
             _obj("azul", "dots", speed=0.30),
             _obj("roja", "solid", speed=0.30, micro_mark=True),
             _obj("roja", "solid", speed=0.30, micro_mark=True),
         ],
         occluders=[(12.0, 12.0, 13.0, 20.0)],
         occluded_deflect=True,
     ),
     eval_skip=0.15,
     desc="2 pares de objetos idénticos que se cruzan tras el oclusor con "
          "deflexión oculta; un par lleva micro-marca visible solo de cerca")

# S4 — similar characters
_reg("S4_similar",
     ScenarioConfig(
         name="S4_similar", n_episodes=3, ticks_per_episode=240,
         entities=[
             _npc("verde", "stripes_h", pat_rgb=(0.95, 0.90, 0.80),
                  speed=0.15, turn=0.05, wobble=0.10),
             _npc("verde", "stripes_h", pat_rgb=(0.75, 0.70, 0.60),
                  speed=0.22, turn=-0.06, wobble=0.02),
             _npc("azul", "dots", pat_rgb=(0.90, 0.90, 0.95),
                  speed=0.14, turn=-0.04, wobble=0.12),
             _npc("azul", "dots", pat_rgb=(0.70, 0.70, 0.75),
                  speed=0.20, turn=0.07, wobble=0.03),
             _npc("roja", "ring", pat_rgb=(0.20, 0.15, 0.10),
                  speed=0.16, turn=0.03, wobble=0.06),
             _npc("roja", "ring", pat_rgb=(0.35, 0.30, 0.25),
                  speed=0.25, turn=-0.08, wobble=0.15),
         ],
         occluders=[(15.4, 4.0, 16.6, 12.0)],
     ),
     eval_skip=0.30,
     desc="3 pares de NPCs casi idénticos en apariencia, distintos en marcha")

# S5 — cross-episode reappearance
_long_absence = [True, False, False, False, False, True]
_reg("S5_cross_episode",
     ScenarioConfig(
         name="S5_cross_episode", n_episodes=6, ticks_per_episode=200,
         entities=[
             _obj("roja", "dots"), _obj("verde", "stripes_h"),
             _obj("azul", "stripes_v"), _obj("amarilla", "solid"),
             _obj("roja", "stripes_v"),
             _npc("azul", "ring"), _npc("verde", "ring"),
             _npc("amarilla", "dots", presence=_long_absence, wear_rate=2.0,
                  accessory_start=4),
         ],
         occluders=[(10.0, 14.0, 11.0, 26.0), (22.0, 8.0, 23.0, 20.0)],
     ),
     eval_skip=0.20,
     desc="6 episodios; un NPC reaparece solo en el 1 y el 6 con deriva "
          "máxima de apariencia")

# S6 — language reference
_reg("S6_language",
     ScenarioConfig(
         name="S6_language", n_episodes=6, ticks_per_episode=200,
         names=("kato", "miro"),
         entities=[
             _npc("azul", "ring", name="kato", speed=0.10, turn=0.10),
             _npc("verde", "ring", name="miro", speed=0.17, spawn_near=0),
             # doble de kato: mismos bins de propiedad, identidad distinta
             _npc_color((0.83, 0.24, 0.80), "ring",
                        pat_rgb=(0.78, 0.74, 0.68), speed=0.13),
             _npc("roja", "dots", name=None),
             _npc("amarilla", "stripes_v", name=None),
             _obj("roja", "dots"), _obj("verde", "dots"), _obj("azul", "dots"),
             _obj("roja", "stripes_h"), _obj("amarilla", "stripes_h"),
             _obj("azul", "stripes_h"),
         ],
         occluders=[(15.4, 4.0, 16.6, 12.0)],
         p_speak=0.09, query_episodes=(4, 5), query_every=12,
     ),
     eval_skip=0.20,
     desc="2 NPCs con nombre + 6 objetos (2 clases x 3 colores); consultas "
          "de resolución léxica en los episodios 5 y 6")

# S7 — catastrophic forgetting
_old = [True, True, True, True, False, False, False, False, True]
_new = [False, False, False, False, True, True, True, True, False]
_reg("S7_forgetting",
     ScenarioConfig(
         name="S7_forgetting", n_episodes=9, ticks_per_episode=150,
         names=("veta", "nilo"),
         entities=[
             _obj("roja", "dots", pat_rgb=(0.18, 0.18, 0.22), presence=_old),
             _obj("verde", "stripes_h", pat_rgb=(0.18, 0.18, 0.22), presence=_old),
             _obj("azul", "stripes_v", pat_rgb=(0.18, 0.18, 0.22), presence=_old),
             _obj("amarilla", "solid", pat_rgb=(0.18, 0.18, 0.22), presence=_old),
             _obj("roja", "stripes_h", pat_rgb=(0.18, 0.18, 0.22), presence=_old),
             _obj("verde", "dots", pat_rgb=(0.18, 0.18, 0.22), presence=_old),
             _obj("azul", "solid", pat_rgb=(0.18, 0.18, 0.22), presence=_old),
             _obj("amarilla", "stripes_v", pat_rgb=(0.18, 0.18, 0.22), presence=_old),
             _npc("azul", "ring", name="veta", presence=_old, speed=0.10, turn=0.10),
             _npc("roja", "ring", name="nilo", presence=_old, spawn_near=8),
             *[_obj(c, p, pat_rgb=(0.58, 0.56, 0.60), presence=_new,
                    wear_rate=0.5)
               for c in ("roja", "verde", "azul", "amarilla")
               for p in ("dots", "stripes_h", "stripes_v", "solid", "ring",
                         "dots", "stripes_h")][:24],
         ],
         occluders=[(15.4, 4.0, 16.6, 12.0)],
         p_speak=0.10, query_episodes=(3, 8), query_every=15,
     ),
     eval_skip=0.0,
     eval_episodes={3, 8},
     desc="fase A: 10 entidades viejas (eps 1-4); fase B: 24 nuevas de la "
          "misma familia de color pero patrón distinguible (eps 5-8); test A "
          "en ep 4, test B en ep 9 con las viejas")


# ---------------------------------------------------------------------------
# System factories
# ---------------------------------------------------------------------------

def default_systems():
    return [
        ("ORACLE", lambda s: Oracle()),
        ("B1_always_new", lambda s: AlwaysNew()),
        ("B2_greedy_merge", lambda s: GreedyMerge()),
        ("B3_static_theta3", lambda s: StaticThreshold(theta=3.0)),
        ("B4_spatiotemporal", lambda s: SpatioTemporal()),
        ("B5_embedding", lambda s: EmbeddingThreshold(seed=s)),
        ("B6_probabilistic", lambda s: ProbabilisticMemory(seed=s)),
        ("B7_active", lambda s: ActiveIdentification(seed=s)),
    ]


def s7_systems():
    return [
        ("ORACLE", lambda s: Oracle()),
        ("B1_always_new", lambda s: AlwaysNew()),
        ("B3_static_theta3", lambda s: StaticThreshold(theta=3.0)),
        ("B4_spatiotemporal", lambda s: SpatioTemporal()),
        ("B6_continual", lambda s: ProbabilisticMemory(seed=s, policy="continual")),
        ("B6_frozen", lambda s: ProbabilisticMemory(
            seed=s, policy="frozen", freeze_after=600)),
        ("B6_replay", lambda s: ProbabilisticMemory(seed=s, policy="replay")),
        ("B6_cap15", lambda s: ProbabilisticMemory(
            seed=s, policy="replay", capacity=15)),
        ("B7_active", lambda s: ActiveIdentification(seed=s)),
    ]


def ablation_systems():
    return [
        ("B3_static_theta2", lambda s: StaticThreshold(theta=2.0)),
        ("B3_static_theta4", lambda s: StaticThreshold(theta=4.0)),
        ("B3_hash", lambda s: HashKeyMatcher()),
        ("B6_fixed_theta", lambda s: ProbabilisticMemory(
            seed=s, calibrated=False)),
        ("B7_active_random", lambda s: ActiveIdentification(
            seed=s, strategy="random")),
    ]


def active_strategy_systems(max_actions: int = 250):
    """E9 — cinco estrategias con el MISMO presupuesto y semillas."""
    return [
        ("E9_none", lambda s: ActiveIdentification(
            seed=s, strategy="none", max_actions=max_actions)),
        ("E9_random", lambda s: ActiveIdentification(
            seed=s, strategy="random", max_actions=max_actions)),
        ("E9_deterministic", lambda s: ActiveIdentification(
            seed=s, strategy="deterministic", max_actions=max_actions)),
        ("E9_uncertainty", lambda s: ActiveIdentification(
            seed=s, strategy="uncertainty", max_actions=max_actions)),
        ("E9_oracle", lambda s: ActiveIdentification(
            seed=s, strategy="oracle", max_actions=max_actions)),
    ]


# ---------------------------------------------------------------------------
# Runner
# ---------------------------------------------------------------------------

def run_once(scenario_key: str, factory, seed: int,
             cfg_override=None) -> dict:
    cfg = cfg_override if cfg_override is not None else SCENARIOS[scenario_key]
    world = World(cfg, seed)
    system = factory(seed)
    total_frames = cfg.n_episodes * cfg.ticks_per_episode
    skip_frames = int(total_frames * cfg.eval_skip)
    eval_eps = getattr(cfg, "eval_episodes", None)

    det_log: list[dict] = []
    query_log: list[dict] = []
    frame_true: dict[int, list] = {}
    last_ep = None
    wall0 = time.perf_counter()
    rss0 = resources.rss_bytes()
    resources.start_trace()
    trace0 = resources.traced_bytes()

    while True:
        out = world.tick()
        if out is None:
            break
        public, private = out
        # contrato: cualquier fuga del evaluador al frame público rompe
        # el run inmediatamente (defensa en tiempo de ejecución)
        contract.validate_public_frame(public)
        if public["episode"] != last_ep:
            system.end_episode()
            last_ep = public["episode"]
        frame_no = system.frame_idx
        frame_true[frame_no] = private["true_entities"]
        if system.needs_ground_truth:
            frame_public = contract.oracle_view(public, private)
        else:
            frame_public = public
        t0 = time.process_time_ns()
        decisions = system.observe(frame_public)
        system.cpu_ns += time.process_time_ns() - t0
        if system.action_request is not None:
            world.apply_action(system.action_request)
        # consultas: palabras al agente, respuestas correctas al evaluador
        for q, correct in zip(public["queries"], private["query_correct"]):
            ans = system.query_language(q["words"], public["detections"])
            info = getattr(system, "_last_query_info", {}) or {}
            query_log.append({"words": q["words"], "correct": list(correct),
                              "answered": ans, "order": info.get("order"),
                              "episode": public["episode"]})
        in_eval = frame_no >= skip_frames and \
            (eval_eps is None or public["episode"] in eval_eps)
        if in_eval:
            for i, d in enumerate(decisions):
                det_log.append({
                    "frame": frame_no, "det_idx": d.det_idx,
                    "true": private["true_entities"][i],
                    "pred": d.instance, "hypothesis": d.hypothesis,
                    "action": d.action, "p": d.p,
                    "hyp_dist": [list(x) for x in (d.hyp_dist or ())],
                    "episode": public["episode"]})
    wall_s = time.perf_counter() - wall0
    trace_peak = resources.traced_peak()
    rss_now = resources.rss_bytes()

    # ---- evaluación (solo con el canal privado) ----
    res = {"scenario": scenario_key, "system": system.name, "seed": seed,
           "n_frames": system.frame_idx, "n_det_eval": len(det_log),
           "n_queries": len(query_log), "wall_s": wall_s,
           "rss_start_bytes": rss0, "rss_end_bytes": rss_now,
           "traced_peak_bytes": trace_peak}
    if det_log:
        res.update(coverage_metrics(det_log))
        res["risk_coverage_curve"] = risk_coverage_curve(det_log)
        if scenario_key == "S5_cross_episode":
            res.update(_cross_episode_split(det_log))
    if query_log:
        res.update(language_metrics(query_log))
        names = set(getattr(cfg, "names", ()) or ())

        def _acc(qs):
            qs = [q for q in qs if q["answered"] is not None]
            if not qs:
                return None
            ok = sum(1 for q in qs if q["answered"] in q["correct"])
            return ok / len(qs)

        name_qs = [q for q in query_log
                   if any(w in names for w in q["words"])]
        prop_qs = [q for q in query_log
                   if not any(w in names for w in q["words"])]
        if name_qs:
            res["lang_name_acc"] = _acc(name_qs)
            res["lang_name_n"] = len(name_qs)
        if prop_qs:
            res["lang_prop_acc"] = _acc(prop_qs)
            res["lang_prop_n"] = len(prop_qs)
    # pureza del pseudo-etiquetado (el evaluador mide la señal de train)
    if system.pseudo_pairs:
        n_ok = n_tot = 0
        for (f, pi, cj) in system.pseudo_pairs:
            prev = frame_true.get(f - 1)
            cur = frame_true.get(f)
            if prev is not None and cur is not None \
                    and pi < len(prev) and cj < len(cur):
                n_tot += 1
                if prev[pi] == cur[cj]:
                    n_ok += 1
        res["pseudo_purity"] = n_ok / n_tot if n_tot else None
        res["pseudo_n"] = n_tot
    st = system.stats()
    res["n_instances"] = st["n_instances"]
    res["params_bytes"] = st["params_bytes"]
    res["cpu_ms_per_dec"] = system.cpu_ms_per_decision()
    res["train_ms_per_dec"] = (system.train_ns / 1e6 / system.n_decisions
                               if system.n_decisions else 0.0)
    if "hypothesis_stats" in st:
        res["hypothesis_stats"] = st["hypothesis_stats"]
    if "action_costs_total" in st:
        res["active_cost_per_dec"] = st["cost_per_decision"]
        res["n_actions"] = st["n_actions"]
        res["n_actions_total"] = st.get("n_actions_total")
        res["budget_spent"] = st.get("budget_spent")
        res["strategy"] = st.get("strategy")
    if hasattr(system, "trainer") and hasattr(system.trainer,
                                              "training_audit"):
        res["training_audit"] = system.trainer.training_audit()
    if system.uses_language:
        res["lang_fed_instance_channel"] = \
            system.language.n_fed_instance_channel
        res["lang_skipped_unconfirmed"] = \
            system.language.n_skipped_unconfirmed
    if scenario_key == "S7_forgetting" and det_log:
        committed = [e for e in det_log if e["pred"] is not None]
        seg_a = [e for e in committed if e["episode"] == 3]
        seg_b = [e for e in committed if e["episode"] == 8]
        if seg_a and seg_b:
            fa = pairwise_prf([e["true"] for e in seg_a],
                              [e["pred"] for e in seg_a])
            fb = pairwise_prf([e["true"] for e in seg_b],
                              [e["pred"] for e in seg_b])
            res["f1_old_testA"] = fa["f1"]
            res["f1_old_testB"] = fb["f1"]
            split = _cross_episode_split(committed)
            res["persistence_cross"] = split["cross_f1"]
            res["f1_within_tests"] = split["within_f1"]
            res["forgetting"] = split["cross_f1"] - split["within_f1"]

        def _name_acc(eps):
            qs = [q for q in query_log if q["episode"] in eps
                  and any(w in ("veta", "nilo") for w in q["words"])]
            if not qs:
                return None
            ok = sum(1 for q in qs if q["answered"] is not None
                     and q["answered"] in q["correct"])
            return ok / len(qs)
        res["lang_name_acc_A"] = _name_acc({3})
        res["lang_name_acc_B"] = _name_acc({8})
        if res["lang_name_acc_A"] is not None and res["lang_name_acc_B"] is not None:
            res["lang_forgetting"] = res["lang_name_acc_B"] - res["lang_name_acc_A"]
    return res


def _cross_episode_split(det_log: list) -> dict:
    """Métricas por pares restringidas a pares dentro/fuera de episodio
    (solo decisiones confirmadas)."""
    from collections import Counter, defaultdict
    committed = [e for e in det_log if e.get("pred") is not None]
    ct_ep = defaultdict(Counter)
    for e in committed:
        ct_ep[(e["true"], e["pred"])][e["episode"]] += 1
    n_true_ep = defaultdict(Counter)
    n_pred_ep = defaultdict(Counter)
    for e in committed:
        n_true_ep[e["true"]][e["episode"]] += 1
        n_pred_ep[e["pred"]][e["episode"]] += 1

    def pairs_within(counter) -> int:
        return sum(c * (c - 1) // 2 for c in counter.values())

    def pairs_total(counter) -> int:
        n = sum(counter.values())
        return n * (n - 1) // 2

    tp_w = sum(pairs_within(c) for c in ct_ep.values())
    tp_all = sum(pairs_total(c) for c in ct_ep.values())
    t_w = sum(pairs_within(c) for c in n_true_ep.values())
    t_all = sum(pairs_total(c) for c in n_true_ep.values())
    p_w = sum(pairs_within(c) for c in n_pred_ep.values())
    p_all = sum(pairs_total(c) for c in n_pred_ep.values())
    out = {}
    for tag, (tp, t, p) in {
            "within": (tp_w, t_w, p_w),
            "cross": (tp_all - tp_w, t_all - t_w, p_all - p_w)}.items():
        prec = tp / p if p else 1.0
        rec = tp / t if t else 1.0
        f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
        out[f"{tag}_f1"] = f1
    return out


def run_scenario(scenario_key: str, systems, seeds) -> list[dict]:
    rows = []
    for name, factory in systems:
        for seed in seeds:
            rows.append(run_once(scenario_key, factory, seed))
    return rows


# ---------------------------------------------------------------------------
# E8 — escalado con medición REAL de memoria (v2)
# ---------------------------------------------------------------------------

def scaling_benchmark() -> list[dict]:
    """Coste por decisión y memoria POR INSTANCIA MEDIDA (no constantes).

    bytes/instancia: delta de tracemalloc y de RSS al poblar un store
    real (mediciones); nbytes del contenido (estimación teórica,
    etiquetada como tal en el campo note).
    """
    rows = []
    for n in (10, 100, 1000, 5000):
        mem = resources.measure_instance_memory(n)
        tim = resources.time_decisions(n)
        rows.append({**mem, **tim, "system": "E8_scaling",
                     "scenario": "E8_scaling", "seed": 0})
    return rows


# ---------------------------------------------------------------------------
# E9 — comparación controlada del aprendizaje activo (v2)
# ---------------------------------------------------------------------------

def run_active_comparison(seeds, scenarios=("S3_twins", "S4_similar")):
    """Cinco estrategias, mismo presupuesto, semillas emparejadas."""
    rows = []
    for key in scenarios:
        for name, factory in active_strategy_systems():
            for seed in seeds:
                rows.append(run_once(key, factory, seed))
    return rows


# ---------------------------------------------------------------------------
# E10 — persistencia SQLite medida (v2)
# ---------------------------------------------------------------------------

def persistence_benchmark() -> list[dict]:
    """Mide la persistencia real en SQLite a varias escalas.

    Los vectores almacenados son perceptivos REALES (features de
    detecciones de un mundo S1 con semilla fija); las escalas mayores
    replican cíclicamente esos vectores para medir coste de
    almacenamiento, no percepción (declarado).
    """
    from .features import appearance_features
    cfg = SCENARIOS["S1_simple"]
    world = World(cfg, 1)
    vecs = []
    while True:
        out = world.tick()
        if out is None:
            break
        for d in out[0]["detections"]:
            vecs.append(appearance_features(d["patch"],
                                            d["apparent_size"]))
    rows = []
    tmpdir = tempfile.mkdtemp(prefix="nemlab_e10_")
    for n in (10, 50, 100, 500):
        db_path = os.path.join(tmpdir, f"mem_{n}.db")
        store_sql = SQLiteMemoryStore(db_path)
        resources.start_trace()
        before = resources.traced_bytes()
        # poblar store en memoria con vectores reales replicados
        from .trackers.store import InstanceStore
        store = InstanceStore()
        for i in range(n):
            v = vecs[i % len(vecs)]
            store.add(v, frame_idx=i, t_obs=0.1 * i, episode=i // 20)
        alive = resources.traced_bytes() - before
        # persistir
        t0 = time.perf_counter()
        store_sql.upsert_instances(store.instances)
        write_s = time.perf_counter() - t0
        store_sql.checkpoint()   # WAL → archivo principal antes de medir
        sizes_no_idx = resources.sqlite_sizes(db_path)
        store_sql.create_indexes()
        store_sql.checkpoint()
        sizes_idx = resources.sqlite_sizes(db_path)
        # consulta puntual + KNN + recarga completa
        q = vecs[0]
        _ = store_sql.get_instance(0)
        query_s = store_sql.timing["query_s"] / max(
            store_sql.timing["n_queries"], 1)
        best_iid, _d2 = store_sql.knn_scan(q)
        knn_s = store_sql.timing["knn_s"] / max(
            store_sql.timing["n_knns"], 1)
        t0 = time.perf_counter()
        loaded = store_sql.load_all()
        load_s = time.perf_counter() - t0
        # verificación de round-trip (sin pérdida: blobs float64)
        ok = all(
            np.array_equal(loaded[i.iid]["proto"], i.proto)
            for i in store.instances.values())
        counts = store_sql.counts()
        rows.append({
            "n_instances": n, "n_episodes": counts["n_episodes"],
            "alive_traced_bytes": alive,
            "alive_bytes_per_instance": alive / n,
            "db_bytes": sizes_idx["db_bytes"],
            "wal_bytes": sizes_idx["wal_bytes"],
            "shm_bytes": sizes_idx["shm_bytes"],
            "index_bytes_delta": sizes_idx["db_bytes"] - sizes_no_idx["db_bytes"],
            "db_bytes_per_instance": sizes_idx["db_bytes"] / n,
            "write_s_per_episode": write_s,
            "query_s_per_get": query_s,
            "knn_scan_s": knn_s,
            "load_all_s": load_s,
            "roundtrip_lossless": bool(ok),
            "best_iid_for_vec0": int(best_iid) if best_iid is not None else None,
            "system": "E10_persistence", "scenario": "E10_persistence",
            "seed": 0,
        })
        store_sql.close()
    return rows
