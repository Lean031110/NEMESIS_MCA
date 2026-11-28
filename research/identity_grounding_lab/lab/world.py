"""Synthetic pixel-art world for the identity-grounding experiments.

Design contract (mirrors NÉMESIS `obs/2`, ARCHITECTURE §4):

* The public observation frame contains ONLY sensory magnitudes: an 8x8 RGB
  patch, egocentric relative position, apparent motion, facing vector,
  apparent size and elapsed episode time. No entity id, no kind, no name,
  no colour label, no ground-truth anything.
* Ground-truth identities exist only in the world and in the evaluator.
  They never enter rendering, ordering, noise draws or language generation.
* Two worlds built from the same (config, seed) with different id labels
  (`id_offset`) produce byte-identical public streams — this is the lab's
  T-identity test.
* Entities move, appear and disappear behind occluders, change appearance
  (lighting drift, wear, accessories, growth) and, in some scenarios,
  deflect randomly while occluded.
* Characters emit utterances whose words correlate with observable
  properties (colour, pattern family) or with individual identity (names).
  The correlation is the learning signal; the semantics are never labelled.
"""

from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass, field

import numpy as np

from .utils import make_rng, stable_seed

GRID = 32.0
TICK_SECONDS = 0.1
PATCH = 8

COLOR_ANCHORS = {
    "roja": (0.85, 0.15, 0.12),
    "verde": (0.15, 0.80, 0.20),
    "azul": (0.15, 0.25, 0.85),
    "amarilla": (0.90, 0.85, 0.15),
}
KIND_PATTERNS = {"copa": "dots", "caja": "stripes_h"}

# ---------------------------------------------------------------------------
# Scenario configuration
# ---------------------------------------------------------------------------


@dataclass
class EntitySpec:
    kind: str                     # 'object' | 'character'
    base_rgb: tuple
    pattern: str                  # solid | stripes_h | stripes_v | dots | ring
    pattern_rgb: tuple
    size: float = 1.0
    speed: float = 0.05
    turn_bias: float = 0.0
    wobble: float = 0.0
    jitter: float = 0.02
    name: str | None = None
    micro_mark: bool = False
    growth: bool = False
    accessory_start: int | None = None   # episode index from which accessory may appear
    presence: list | None = None         # bool per episode; None = always present
    wear_rate: float = 0.5
    spawn_near: int | None = None        # index of a companion entity to spawn next to


@dataclass
class ScenarioConfig:
    name: str
    n_episodes: int
    ticks_per_episode: int
    entities: list                     # list[EntitySpec]
    occluders: list                    # list[(x0,y0,x1,y1)]
    names: tuple = ()                  # vocabulary of proper names used
    lighting_drift_amp: float = 0.05
    lighting_gain_sigma: float = 0.06
    p_speak: float = 0.03
    query_episodes: tuple = ()         # episode indices where queries are issued
    query_every: int = 25
    occluded_deflect: bool = False     # S3: random deflection while occluded
    noise_dist_coeff: float = 0.10
    wear_rate: float = 0.5             # default wear per episode
    growth_rate: float = 0.03


# ---------------------------------------------------------------------------
# Entities and genomes
# ---------------------------------------------------------------------------


class Entity:
    """One persistent entity. `eid` is ground truth; it is never observable."""

    def __init__(self, spec: EntitySpec, eid: int, build_rng: np.random.Generator):
        self.spec = spec
        self.eid = eid
        self.kind = spec.kind
        self.base_rgb = np.array(spec.base_rgb, dtype=float)
        self.pattern_rgb = np.array(spec.pattern_rgb, dtype=float)
        self.pos = np.zeros(2)
        self.heading = 0.0
        self.wear = 0.0
        self.accessory = False
        self.apparent_size = spec.size
        # per-entity phase for the gait wobble (genome, not id, dependent)
        self.wobble_phase = float(build_rng.uniform(0, 2 * math.pi))
        self.accessory_roll = float(build_rng.uniform())  # genome-fixed roll
        self.prev_visible_pos: np.ndarray | None = None
        self.prev_visible_tick: int = -10**9
        self.gait_hist: list = []

    # -- colour / kind semantics (used by the world to generate language and
    #    by the evaluator to score queries; NEVER emitted as a label) --------
    @property
    def color_word(self) -> str | None:
        best, best_d = None, 1e9
        for w, a in COLOR_ANCHORS.items():
            d = float(np.sum((self.base_rgb - np.array(a)) ** 2))
            if d < best_d:
                best, best_d = w, d
        return best

    @property
    def kind_word(self) -> str | None:
        for w, pat in KIND_PATTERNS.items():
            if self.spec.pattern == pat:
                return w
        return None


# ---------------------------------------------------------------------------
# Patch rendering
# ---------------------------------------------------------------------------


def render_base_pattern(spec: EntitySpec, wear: int, accessory: bool) -> np.ndarray:
    base = np.zeros((PATCH, PATCH, 3))
    base[:, :] = spec.base_rgb
    p = spec.pattern_rgb
    if spec.pattern == "stripes_h":
        base[::2, :] = p
    elif spec.pattern == "stripes_v":
        base[:, ::2] = p
    elif spec.pattern == "dots":
        base[2:4, 2:4] = p
        base[5:7, 5:7] = p
    elif spec.pattern == "ring":
        base[0, :] = p
        base[-1, :] = p
        base[:, 0] = p
        base[:, -1] = p
    if spec.micro_mark:
        base[2, 5] *= 0.35
        base[5, 2] *= 0.35
    if wear > 0:
        # deterministic dark pixels from the genome content hash
        g = int(hashlib.sha256(
            f"{spec.base_rgb}|{spec.pattern}|wear".encode()).hexdigest()[:8], 16)
        r = np.random.default_rng(g)
        for _ in range(wear):
            i, j = r.integers(0, PATCH, 2)
            base[i, j] *= 0.25
    if accessory:
        base[0:2, :] = (0.45, 0.45, 0.50)
    return np.clip(base, 0.0, 1.0)


def segment_blocked(p: np.ndarray, q: np.ndarray, occluders) -> bool:
    """True if the segment p->q crosses any occluder rectangle."""
    for (x0, y0, x1, y1) in occluders:
        # cheap test: does the segment intersect the rectangle? Use the
        # separating-axis / Liang-Barsky clip test.
        if _liang_barsky(p, q, x0, y0, x1, y1):
            return True
    return False


def _liang_barsky(p, q, x0, y0, x1, y1) -> bool:
    """True if segment p->q intersects the rectangle (Liang-Barsky clip)."""
    dx, dy = q[0] - p[0], q[1] - p[1]
    t0, t1 = 0.0, 1.0
    for pp, qq in ((-dx, p[0] - x0), (dx, x1 - p[0]),
                   (-dy, p[1] - y0), (dy, y1 - p[1])):
        if pp == 0:
            if qq < 0:
                return False        # parallel and outside this boundary
            continue
        r = qq / pp
        if pp < 0:                  # entering
            if r > t1:
                return False
            if r > t0:
                t0 = r
        else:                       # leaving
            if r < t0:
                return False
            if r < t1:
                t1 = r
    return t0 <= t1


# ---------------------------------------------------------------------------
# World
# ---------------------------------------------------------------------------


class World:
    def __init__(self, config: ScenarioConfig, seed: int, id_offset: int = 0):
        self.cfg = config
        self.seed = seed
        self.rng = make_rng(stable_seed("world", config.name, seed))
        build_rng = make_rng(stable_seed("build", config.name, seed))
        self.entities: list[Entity] = []
        for i, spec in enumerate(config.entities):
            e = Entity(spec, eid=(i + id_offset) % len(config.entities),
                       build_rng=build_rng)
            self.entities.append(e)
        self.agent_pos = np.array([GRID / 2, GRID / 2])
        self.episode = -1
        self.tick_in_ep = 0
        self.total_ticks = 0
        self.lighting_base = np.ones(3)
        self.lighting_phase = 0.0
        self.illuminate_left = 0
        self._patch_cache: dict = {}
        self._episode_names_used = set()
        self.next_episode()

    # ---------------- episode management ----------------
    def next_episode(self) -> None:
        self.episode += 1
        self.tick_in_ep = 0
        ep_rng = make_rng(stable_seed("ep", self.cfg.name, self.seed, self.episode))
        self.lighting_base = 1.0 + ep_rng.normal(0, self.cfg.lighting_gain_sigma, 3)
        self.lighting_phase = float(ep_rng.uniform(0, 2 * math.pi))
        for e in self.entities:
            e.wear += e.spec.wear_rate
            if e.spec.accessory_start is not None and self.episode >= e.spec.accessory_start:
                e.accessory = e.accessory or (e.accessory_roll < 0.5)
            if e.spec.growth:
                e.apparent_size += self.cfg.growth_rate
            e.prev_visible_pos = None
            e.prev_visible_tick = -10**9
            e.gait_hist = []
        # reposition present entities (id-free order: entity list order)
        present = [e for e in self.entities if self._present(e)]
        placed = []
        for e in present:
            if e.spec.spawn_near is not None:
                # companion entity: spawn within ~2.5 units of its companion
                # (referenced by entity-list index; only if both are present)
                host = self.entities[e.spec.spawn_near] \
                    if e.spec.spawn_near < len(self.entities) else None
                if host is not None and host is not e and self._present(host):
                    for _ in range(100):
                        p = host.pos + ep_rng.normal(0, 1.2, 2)
                        p = np.clip(p, 1.5, GRID - 1.5)
                        if any(_inside_rect(p, r) for r in self.cfg.occluders):
                            continue
                        if any(np.linalg.norm(p - q) < 1.0 for q in placed):
                            continue
                        break
                    e.pos = p
                    placed.append(p)
                    e.heading = float(ep_rng.uniform(0, 2 * math.pi))
                    continue
            for _ in range(200):
                p = ep_rng.uniform(1.5, GRID - 1.5, 2)
                if any(_inside_rect(p, r) for r in self.cfg.occluders):
                    continue
                if any(np.linalg.norm(p - q) < 1.0 for q in placed):
                    continue
                break
            e.pos = p
            placed.append(p)
            e.heading = float(ep_rng.uniform(0, 2 * math.pi))

    def _present(self, e: Entity) -> bool:
        if e.spec.presence is None:
            return True
        if self.episode >= len(e.spec.presence):
            return e.spec.presence[-1]
        return bool(e.spec.presence[self.episode])

    def _visible(self, e: Entity) -> bool:
        if not self._present(e):
            return False
        d = np.linalg.norm(e.pos - self.agent_pos)
        if d > 10.0 or d < 1e-6:
            return False
        return not segment_blocked(self.agent_pos, e.pos, self.cfg.occluders)

    # ---------------- physics ----------------
    def _step(self) -> None:
        t = self.tick_in_ep
        for e in self.entities:  # fixed entity-list order (id-free)
            if not self._present(e):
                continue
            visible = self._visible(e)
            if e.kind == "character":
                e.heading += e.spec.turn_bias + e.spec.wobble * math.sin(
                    2 * math.pi * 0.05 * t + e.wobble_phase) \
                    + float(self.rng.normal(0, e.spec.jitter))
                # social companion: slowly turn toward the companion so the
                # pair stays together and faces each other often
                if e.spec.spawn_near is not None \
                        and e.spec.spawn_near < len(self.entities):
                    host = self.entities[e.spec.spawn_near]
                    if host is not e and self._present(host):
                        target = math.atan2(host.pos[1] - e.pos[1],
                                            host.pos[0] - e.pos[0])
                        delta = (target - e.heading + math.pi) \
                            % (2 * math.pi) - math.pi
                        e.heading += 0.12 * delta
            elif visible or not self.cfg.occluded_deflect:
                # straight drift for objects
                pass
            else:
                # hidden deflection (S3): unobservable random turn
                e.heading += float(self.rng.uniform(-1.2, 1.2))
            v = np.array([math.cos(e.heading), math.sin(e.heading)]) * e.spec.speed
            new = e.pos + v
            if new[0] < 1 or new[0] > GRID - 1:
                e.heading = math.pi - e.heading
                new[0] = min(max(new[0], 1.0), GRID - 1)
            if new[1] < 1 or new[1] > GRID - 1:
                e.heading = -e.heading
                new[1] = min(max(new[1], 1.0), GRID - 1)
            e.pos = new

    # ---------------- rendering ----------------
    def _patch(self, e: Entity) -> np.ndarray:
        key = (id(e.spec), int(e.wear), e.accessory)
        if key not in self._patch_cache:
            self._patch_cache[key] = render_base_pattern(
                e.spec, int(e.wear), e.accessory)
        return self._patch_cache[key]

    def _lighting(self, t: int) -> np.ndarray:
        amp = self.cfg.lighting_drift_amp if self.illuminate_left <= 0 else 0.0
        s = amp * math.sin(2 * math.pi * t / max(self.cfg.ticks_per_episode, 1)
                           + self.lighting_phase)
        return self.lighting_base * (1.0 + s)

    def _frame_public(self, t_obs: float):
        vis = [e for e in self.entities if self._visible(e)]
        # deterministic, id-free ordering: by position then genome content
        vis.sort(key=lambda e: (round(float(e.pos[0]), 3), round(float(e.pos[1]), 3),
                                _genome_hash(e)))
        gains = self._lighting(self.tick_in_ep)
        detections, true_ids = [], []
        for e in vis:
            base = self._patch(e)
            dist = float(np.linalg.norm(e.pos - self.agent_pos))
            sigma = 0.02 + self.cfg.noise_dist_coeff * (dist / 10.0)
            patch = base * gains + self.rng.normal(0.0, sigma, base.shape)
            patch = np.clip(patch, 0.0, 1.0)
            rel = e.pos - self.agent_pos
            if e.prev_visible_pos is not None:
                motion = (e.pos - e.prev_visible_pos) / TICK_SECONDS
            else:
                motion = np.zeros(2)
            if e.kind == "character":
                facing = np.array([math.cos(e.heading), math.sin(e.heading)])
            else:
                facing = np.zeros(2)
            detections.append({
                "patch": (patch * 255).astype(np.uint8),
                "rel": rel.astype(float),
                "motion": motion.astype(float),
                "facing": facing.astype(float),
                "apparent_size": float(e.apparent_size),
                "t_obs": t_obs,
            })
            true_ids.append(e.eid)
        audibles = self._audibles(vis, detections, t_obs)
        queries, query_answers = self._queries(vis, detections, t_obs)
        frame = {"t_obs": t_obs, "episode": self.episode,
                 "detections": detections, "audibles": audibles,
                 "queries": queries}
        return frame, vis, true_ids, query_answers

    def _audibles(self, vis, detections, t_obs) -> list:
        aud = []
        if self.cfg.p_speak <= 0:
            return aud
        det_by_entity = {e.eid: d for e, d in zip(vis, detections)}
        for e, d in zip(vis, detections):  # position-sorted order (id-free)
            if e.kind != "character":
                continue
            if float(self.rng.random()) > self.cfg.p_speak:
                continue
            # referent: visible entity in the gaze cone (excluding self)
            best, best_cos = None, 0.5
            for o, od in zip(vis, detections):
                if o.eid == e.eid:
                    continue
                dd = o.pos - e.pos
                n = np.linalg.norm(dd)
                if n < 1e-6 or n > 6.0:
                    continue
                c = float(np.dot(d["facing"], dd / n))
                if c > best_cos:
                    best, best_cos = o, c
            if best is None:
                continue
            words = []
            if best.spec.name and float(self.rng.random()) < 0.7:
                words = [best.spec.name]
            elif best.kind == "object":
                if float(self.rng.random()) < 0.5 or best.kind_word is None:
                    words = [best.color_word]
                else:
                    words = [best.kind_word]
                    if float(self.rng.random()) < 0.35:
                        words = [best.kind_word, best.color_word]
            else:
                words = [best.color_word]
            src = d["rel"] + self.rng.normal(0, 0.3, 2)
            aud.append({"words": words, "src_rel": src.astype(float), "t_obs": t_obs})
        return aud

    def _queries(self, vis, detections, t_obs) -> tuple[list, list]:
        """Devuelve (consultas_públicas, respuestas_privadas).

        CORRECCIÓN v2: la consulta pública solo contiene las palabras y el
        instante; la respuesta correcta (índices de detecciones que
        satisfacen la referencia) viaja por el canal privado del evaluador
        y jamás entra en el frame que recibe el agente (lab/contract.py).
        """
        qs, answers = [], []
        if (self.episode in self.cfg.query_episodes
                and self.tick_in_ep > 0
                and self.tick_in_ep % self.cfg.query_every == 0):
            r = self.rng.random()
            named = [(e, i) for i, e in enumerate(vis) if e.spec.name]
            objects = [(e, i) for i, e in enumerate(vis) if e.kind == "object"]
            if named and r < 0.4:
                e, i = named[int(self.rng.integers(0, len(named)))]
                qs.append({"words": [e.spec.name], "t_obs": t_obs})
                answers.append([i])
            elif objects:
                kind_objs = [(e, i) for e, i in objects if e.kind_word]
                if r < 0.7 and kind_objs:  # colour + kind combo
                    e, i = kind_objs[int(self.rng.integers(0, len(kind_objs)))]
                    qs.append({"words": [e.kind_word, e.color_word],
                               "t_obs": t_obs})
                    answers.append([j for j, o in enumerate(vis)
                                    if o.kind == "object"
                                    and o.color_word == e.color_word
                                    and o.kind_word == e.kind_word])
                elif r < 0.85:  # colour only
                    e, i = objects[int(self.rng.integers(0, len(objects)))]
                    qs.append({"words": [e.color_word], "t_obs": t_obs})
                    answers.append([j for j, o in enumerate(vis)
                                    if o.kind == "object"
                                    and o.color_word == e.color_word])
                elif kind_objs:   # kind only
                    e, i = kind_objs[int(self.rng.integers(0, len(kind_objs)))]
                    qs.append({"words": [e.kind_word], "t_obs": t_obs})
                    answers.append([j for j, o in enumerate(vis)
                                    if o.kind == "object"
                                    and o.kind_word == e.kind_word])
        return qs, answers

    # ---------------- public API ----------------
    def tick(self):
        """Advance one tick and render. Returns (public, private) or None."""
        if self.episode >= self.cfg.n_episodes:
            return None
        self._step()
        self.tick_in_ep += 1
        self.total_ticks += 1
        if self.illuminate_left > 0:
            self.illuminate_left -= 1
        t_obs = self.tick_in_ep * TICK_SECONDS
        public, vis, true_ids, query_answers = self._frame_public(t_obs)
        # update visibility memory AFTER rendering, on the SAME sorted list
        # so ground truth stays aligned with detections
        for e in vis:
            e.prev_visible_pos = e.pos.copy()
            e.prev_visible_tick = self.total_ticks
            e.gait_hist.append(e.pos.copy())
            if len(e.gait_hist) > 40:
                e.gait_hist.pop(0)
        private = {"true_entities": true_ids,
                   "query_correct": query_answers}
        if self.tick_in_ep >= self.cfg.ticks_per_episode:
            self.next_episode()
        return public, private

    def apply_action(self, action: dict) -> None:
        """Active-identification actions. Called by the runner between ticks."""
        if "approach" in action and action["approach"] is not None:
            target = np.asarray(action["approach"], dtype=float)
            step = self.agent_pos + target
            d = np.linalg.norm(target)
            if d > 1e-6:
                move = min(3.0, 0.6 * d)
                new_pos = self.agent_pos + target / d * move
                new_pos = np.clip(new_pos, 1.0, GRID - 1.0)
                self.agent_pos = new_pos
        if action.get("illuminate"):
            self.illuminate_left = 20


def _inside_rect(p, r) -> bool:
    x0, y0, x1, y1 = r
    return x0 <= p[0] <= x1 and y0 <= p[1] <= y1


def _genome_hash(e: Entity) -> str:
    s = f"{e.spec.base_rgb}|{e.spec.pattern}|{e.spec.pattern_rgb}|{e.spec.size}|{e.spec.micro_mark}"
    return hashlib.sha256(s.encode()).hexdigest()[:8]
