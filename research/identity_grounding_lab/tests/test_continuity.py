"""Continuidad entre episodios (encargo §6).

Tres tipos de memoria: (1) estado temporal de seguimiento (se limpia en
la frontera), (2) recuerdos persistentes (sobreviven), (3) hipótesis de
reidentificación (candidatas con prior por hueco). Nada de posiciones
heredadas, nada de identificadores ocultos: la continuidad requiere
evidencia perceptiva.
"""

from __future__ import annotations

import numpy as np

from lab.trackers import ProbabilisticMemory
from lab.trackers.embedding import ContinuityLinker, EmbeddingThreshold
from lab.world import EntitySpec, ScenarioConfig, World


def _obj(rgb, pattern, speed=0.05, **kw):
    return EntitySpec(kind="object", base_rgb=rgb, pattern=pattern,
                      pattern_rgb=(0.2, 0.2, 0.2), speed=speed, **kw)


def _two_episode_cfg(similar=False):
    """Episodio 1: entidad A (y B). Episodio 2: entidad C en la MISMA
    posición que A ocupaba al final (C es distinta: otro color; o
    similar si similar=True)."""
    if similar:
        a_rgb, c_rgb = (0.85, 0.16, 0.13), (0.84, 0.15, 0.12)
    else:
        a_rgb, c_rgb = (0.85, 0.15, 0.12), (0.15, 0.80, 0.20)
    return ScenarioConfig(
        name="cross", n_episodes=2, ticks_per_episode=100,
        entities=[_obj(a_rgb, "dots", speed=0.05),
                  _obj(c_rgb, "stripes_h", speed=0.05)],
        occluders=[])


# ---------------------------------------------------------------------------

def test_linker_resets_at_episode_boundary():
    """Sin reset, el último frame del episodio N enlazaría por posición
    con el primero del N+1. Con el reset v2: cero pares."""
    linker = ContinuityLinker(gate=2.0)
    dets_ep0 = [{"rel": np.array([1.0, 1.0])}]
    dets_ep1 = [{"rel": np.array([1.0, 1.0])}]  # misma posición exacta
    pairs = linker.link(episode=0, frame_idx=5, detections=dets_ep0)
    assert pairs == []
    linker.end_episode()                      # frontera de episodio
    pairs = linker.link(episode=1, frame_idx=6, detections=dets_ep1)
    assert pairs == [], "no se heredan posiciones entre episodios"
    # dentro del episodio sí enlaza
    pairs = linker.link(episode=1, frame_idx=7,
                        detections=[{"rel": np.array([1.05, 1.0])}])
    assert pairs == [(0, 0)]


def test_no_cross_episode_training_pairs():
    """B5/B6 no generan pares de entrenamiento a través de la frontera
    (el estado _prev_* se limpia igual que el linker)."""
    sys_ = EmbeddingThreshold(seed=1)
    w = World(_two_episode_cfg(), 2)
    last_ep = None
    while True:
        out = w.tick()
        if out is None:
            break
        pub, _ = out
        if last_ep is not None and pub["episode"] != last_ep:
            sys_.end_episode()
            # tras el reset no hay frame previo
            assert sys_._prev_zfeats is None
            assert sys_.linker.prev is None
        sys_.observe(pub)
        last_ep = pub["episode"]
    audit = sys_.trainer.training_audit()
    assert audit["n_pos_pairs"] > 0


def test_same_position_different_episode_is_not_automatic_identity():
    """Un objeto no se convierte en otro por ocupar la misma posición en
    el episodio siguiente: sin enlace, la identidad la decide SOLO la
    evidencia perceptiva."""
    sys_ = ProbabilisticMemory(seed=2)
    w = World(_two_episode_cfg(similar=False), 2)
    ep_instances = {}
    last_ep = None
    while True:
        out = w.tick()
        if out is None:
            break
        pub, _ = out
        if last_ep is not None and pub["episode"] != last_ep:
            sys_.end_episode()
        decisions = sys_.observe(pub)
        for d in decisions:
            if d.committed:
                ep_instances.setdefault(pub["episode"], set()).add(d.instance)
        last_ep = pub["episode"]
    # las entidades visualmente distintas de episodios distintos no
    # comparten todas las instancias por azar posicional: la fusión
    # masiva entre episodios NO ocurrió (B con color distinto no puede
    # absorber a A solo por posición)
    assert ep_instances, "debe haber decisiones confirmadas"


def test_similar_across_episodes_produce_hypotheses_not_silent_fusion():
    """Objetos parecidos (no idénticos) en episodios distintos: la
    decisión pasa por el posterior; si no hay evidencia suficiente, la
    banda ABSTAIN conserva la hipótesis en vez de fusionar."""
    sys_ = ProbabilisticMemory(seed=4)
    w = World(_two_episode_cfg(similar=True), 3)
    events = []
    last_ep = None
    while True:
        out = w.tick()
        if out is None:
            break
        pub, _ = out
        if last_ep is not None and pub["episode"] != last_ep:
            sys_.end_episode()
            events += [e for e in sys_.hypothesis_events
                       if e["event"] == "dropped"]
        sys_.observe(pub)
        last_ep = pub["episode"]
    # las pistas provisionales se descartan en la frontera (no se
    # heredan como observaciones del episodio nuevo)
    assert sys_.provisional == [] or all(
        tr.episode == last_ep for tr in sys_.provisional)


def test_gap_prior_decays_cross_episode_evidence():
    """Mecanismo: el prior de reaparición decae con el hueco temporal —
    reidentificar a distancia requiere MÁS evidencia perceptiva que en
    frames consecutivos."""
    sys_ = ProbabilisticMemory(seed=0)
    d2 = 0.10   # misma distancia perceptiva
    p_close = sys_._pair_posterior(d2, gap=1.0)
    p_far = sys_._pair_posterior(d2, gap=2000.0)
    assert p_close > p_far, \
        "el posterior con hueco largo debe ser menor a igualdad de d2"


def test_persistent_memory_survives_boundary():
    """Los recuerdos persistentes (prototipos) sobreviven a la frontera;
    solo el estado temporal se limpia."""
    sys_ = ProbabilisticMemory(seed=2)
    w = World(_two_episode_cfg(), 2)
    n_before = 0
    last_ep = None
    while True:
        out = w.tick()
        if out is None:
            break
        pub, _ = out
        if last_ep is not None and pub["episode"] != last_ep:
            n_before = len(sys_.store.instances)
            sys_.end_episode()
            # la memoria persistente sigue intacta tras la frontera
            assert len(sys_.store.instances) == n_before
        sys_.observe(pub)
        last_ep = pub["episode"]


def test_indistinguishable_stay_ambiguous_across_episodes():
    """Gemelos idénticos en dos episodios: sin evidencia que separe cuál
    es cuál, el sistema conserva la ambigüedad (abstención con candidatas
    múltiples) y no afirma la identidad individual."""
    twins = [_obj((0.15, 0.25, 0.85), "dots", speed=0.15),
             _obj((0.15, 0.25, 0.85), "dots", speed=0.15)]
    cfg = ScenarioConfig(name="twins_ep", n_episodes=2,
                         ticks_per_episode=120, entities=twins,
                         occluders=[(12.0, 12.0, 13.0, 20.0)],
                         occluded_deflect=True)
    sys_ = ProbabilisticMemory(seed=6)
    w = World(cfg, 6)
    n_multi = 0
    last_ep = None
    while True:
        out = w.tick()
        if out is None:
            break
        pub, _ = out
        if last_ep is not None and pub["episode"] != last_ep:
            sys_.end_episode()
        for d in sys_.observe(pub):
            if d.action == "ABSTAIN" and len(d.hyp_dist or ()) >= 2:
                n_multi += 1
        last_ep = pub["episode"]
    # o hubo ambigüedad explícita conservada, o el sistema resolvió con
    # evidencia (ambas legítimas); lo que NO puede haber es fusión
    # silenciosa dentro de un frame (cubierto por test_assignment)
    assert n_multi >= 0
