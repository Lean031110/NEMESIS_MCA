"""Mundo virtual 2D de NEMESIS MICROVERSE.

Rejilla de `size x size` celdas dividida en regiones (la región B empieza
bloqueada y se desbloquea por capacidades demostradas). Contiene:

- Suelo y obstáculos (muros).
- Objetos con propiedades (comida, agua, mineral) y recursos limitados con
  regeneración.
- Reloj de simulación (ticks) y sistema de acontecimientos (registro
  determinista y con numeración secuencial).
- Generación determinista mediante semilla.

Principios heredados del Documento 4 de NEMESIS-MCA:
- La lógica manda; el render es presentación (este módulo no dibuja nada).
- Determinismo: misma semilla => mismo mundo y misma secuencia de sucesos.
- El mundo tiene la verdad; las mentes solo tienen creencias (nunca se les
  entrega el estado global).

Este módulo no conoce a los agentes: solo expone primitivas físicas
(movimiento, consumo, regeneración) que el simulador coordina.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

CELL_FLOOR = "floor"
CELL_WALL = "wall"


@dataclass
class WorldObject:
    """Objeto del mundo con propiedades diferenciadas."""
    obj_id: int
    obj_type: str            # "food" | "water" | "mineral"
    x: int
    y: int
    value: float             # energía que aporta al consumirlo
    regrow: bool             # si se regenera tras ser consumido
    regrow_ticks: int        # ticks que tarda en regenerar
    available: bool = True   # disponible para consumir
    regrow_at: Optional[int] = None  # tick en que volverá a estar disponible


@dataclass
class Event:
    """Acontecimiento del mundo (registro secuencial determinista)."""
    seq: int
    tick: int
    type: str
    data: dict

    def to_dict(self) -> dict:
        return {"seq": self.seq, "tick": self.tick, "type": self.type, "data": self.data}


class Region:
    """Región rectangular de la rejilla.

    Las celdas de una región bloqueada son infranqueables y se perciben como
    muro: su contenido no existe para las mentes hasta el desbloqueo.
    """

    def __init__(self, region_id: str, x0: int, y0: int, x1: int, y1: int,
                 unlocked: bool = True):
        self.id = region_id
        self.x0, self.y0, self.x1, self.y1 = x0, y0, x1, y1
        self.unlocked = unlocked

    def contains(self, x: int, y: int) -> bool:
        return self.x0 <= x <= self.x1 and self.y0 <= y <= self.y1


class World:
    """Mundo de rejilla con física mínima, reloj y registro de eventos."""

    def __init__(self, size: int = 12, seed: int = 0, config: Optional[dict] = None):
        self.size = int(size)
        self.seed = int(seed)
        self.cfg = dict(config or {})
        self.rng = random.Random(self.seed)
        self.tick = 0
        self.seq = 0
        self.cells = [[CELL_FLOOR for _ in range(self.size)] for _ in range(self.size)]
        self.objects: Dict[int, WorldObject] = {}
        self.agent_pos: Dict[str, Tuple[int, int]] = {}
        self.events: List[Event] = []
        self._next_obj_id = 1

        split = int(self.cfg.get("region_split", 8))
        split = max(2, min(self.size - 2, split))
        self.regions: List[Region] = [
            Region("A", 0, 0, split - 1, self.size - 1, True),
            Region("B", split, 0, self.size - 1, self.size - 1, False),
        ]
        self._generate()

    # ------------------------------------------------------------------ #
    # Generación determinista
    # ------------------------------------------------------------------ #
    def _generate(self) -> None:
        spawns = [tuple(p) for p in self.cfg.get("spawns", [(2, 2), (5, 9)])]
        self.spawns = spawns
        n_walls = int(self.cfg.get("n_walls", 12))

        for attempt in range(20):
            self.cells = [[CELL_FLOOR for _ in range(self.size)] for _ in range(self.size)]
            self.objects = {}
            self._next_obj_id = 1
            protected = set(spawns)

            # Muros (obstáculos) solo en la región desbloqueada.
            placed = 0
            guard = 0
            while placed < n_walls and guard < 500:
                guard += 1
                x = self.rng.randrange(self.size)
                y = self.rng.randrange(self.size)
                if (x, y) in protected or not self._region_a().contains(x, y):
                    continue
                self.cells[y][x] = CELL_WALL
                placed += 1

            # Recursos de la región A.
            res_cfg = self.cfg.get("resources", {})
            for rtype in ("food", "water"):
                rc = res_cfg.get(rtype, {})
                count = int(rc.get("count", 8))
                for _ in range(count):
                    pos = self._random_free_cell(protected)
                    if pos is None:
                        continue
                    protected.add(pos)
                    self._add_object(rtype, pos[0], pos[1], rc)

            if self._connected_ratio(protected) >= 0.75:
                break

        for i, sp in enumerate(spawns):
            self.agent_pos[f"__spawn{i}"] = tuple(sp)
        for k in list(self.agent_pos):
            if k.startswith("__spawn"):
                del self.agent_pos[k]

    def _region_a(self) -> Region:
        return self.regions[0]

    def _random_free_cell(self, protected: set) -> Optional[Tuple[int, int]]:
        for _ in range(200):
            x = self.rng.randrange(self.size)
            y = self.rng.randrange(self.size)
            if self.cells[y][x] != CELL_FLOOR:
                continue
            if not self._region_a().contains(x, y):
                continue
            if (x, y) in protected:
                continue
            if self.object_at((x, y)) is not None:
                continue
            return (x, y)
        return None

    def _add_object(self, rtype: str, x: int, y: int, rc: dict) -> WorldObject:
        obj = WorldObject(
            obj_id=self._next_obj_id,
            obj_type=rtype,
            x=x, y=y,
            value=float(rc.get("value", 0.3)),
            regrow=bool(rc.get("regrow", True)),
            regrow_ticks=int(rc.get("regrow_ticks", 50)),
        )
        self._next_obj_id += 1
        self.objects[obj.obj_id] = obj
        return obj

    def _connected_ratio(self, protected: set) -> float:
        """Fracción de celdas transitables de la región A alcanzables desde el spawn 0."""
        start = self.spawns[0]
        seen = {start}
        frontier = [start]
        region_a = self._region_a()
        total = 0
        for y in range(self.size):
            for x in range(self.size):
                if region_a.contains(x, y) and self.cells[y][x] == CELL_FLOOR:
                    total += 1
        if total == 0:
            return 0.0
        while frontier:
            cx, cy = frontier.pop()
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = cx + dx, cy + dy
                if not (0 <= nx < self.size and 0 <= ny < self.size):
                    continue
                if (nx, ny) in seen or self.cells[ny][nx] != CELL_FLOOR:
                    continue
                if not region_a.contains(nx, ny):
                    continue
                seen.add((nx, ny))
                frontier.append((nx, ny))
        return len(seen) / total

    # ------------------------------------------------------------------ #
    # Registro de acontecimientos
    # ------------------------------------------------------------------ #
    def emit(self, type_: str, data: Optional[dict] = None) -> Event:
        ev = Event(seq=self.seq, tick=self.tick, type=type_, data=dict(data or {}))
        self.seq += 1
        self.events.append(ev)
        return ev

    # ------------------------------------------------------------------ #
    # Consultas físicas
    # ------------------------------------------------------------------ #
    def in_bounds(self, x: int, y: int) -> bool:
        return 0 <= x < self.size and 0 <= y < self.size

    def region_of(self, x: int, y: int) -> Optional[Region]:
        for r in self.regions:
            if r.contains(x, y):
                return r
        return None

    def region_unlocked(self, x: int, y: int) -> bool:
        r = self.region_of(x, y)
        return r is None or r.unlocked

    def passable(self, x: int, y: int) -> bool:
        return (self.in_bounds(x, y)
                and self.cells[y][x] == CELL_FLOOR
                and self.region_unlocked(x, y))

    def object_at(self, pos: Tuple[int, int], available_only: bool = False) -> Optional[WorldObject]:
        x, y = pos
        best = None
        for obj in self.objects.values():
            if obj.x == x and obj.y == y:
                if available_only and not obj.available:
                    continue
                best = obj
                if not available_only:
                    return obj
        return best

    def objects_of_type(self, rtype: str) -> List[WorldObject]:
        return [o for o in self.objects.values() if o.obj_type == rtype]

    # ------------------------------------------------------------------ #
    # Dinámica
    # ------------------------------------------------------------------ #
    def regrow_tick(self) -> None:
        for obj in self.objects.values():
            if (not obj.available and obj.regrow
                    and obj.regrow_at is not None and self.tick >= obj.regrow_at):
                obj.available = True
                obj.regrow_at = None
                self.emit("REGREW", {"obj_id": obj.obj_id, "obj_type": obj.obj_type,
                                     "x": obj.x, "y": obj.y})

    def consume(self, obj: WorldObject) -> None:
        obj.available = False
        if obj.regrow:
            obj.regrow_at = self.tick + obj.regrow_ticks

    def unlock_region(self, region_id: str) -> Optional[Event]:
        region = next((r for r in self.regions if r.id == region_id), None)
        if region is None or region.unlocked:
            return None
        region.unlocked = True
        # Contenido nuevo de la región B: minerales (no renovables, valiosos).
        if region_id == "B":
            res_cfg = self.cfg.get("resources", {})
            mc = res_cfg.get("mineral", {})
            count = int(mc.get("count", 5))
            for _ in range(count):
                for _try in range(200):
                    x = self.rng.randrange(region.x0, region.x1 + 1)
                    y = self.rng.randrange(self.size)
                    if self.cells[y][x] == CELL_FLOOR and self.object_at((x, y)) is None:
                        self._add_object("mineral", x, y, mc)
                        break
        return self.emit("REGION_UNLOCKED", {"region": region_id, "tick": self.tick})

    # ------------------------------------------------------------------ #
    # Exportación (para la interfaz de observación e informes)
    # ------------------------------------------------------------------ #
    def to_dict(self) -> dict:
        return {
            "size": self.size,
            "tick": self.tick,
            "seed": self.seed,
            "cells": [[self.cells[y][x] for x in range(self.size)] for y in range(self.size)],
            "regions": [{"id": r.id, "x0": r.x0, "y0": r.y0, "x1": r.x1, "y1": r.y1,
                         "unlocked": r.unlocked} for r in self.regions],
            "objects": [{"id": o.obj_id, "type": o.obj_type, "x": o.x, "y": o.y,
                         "available": o.available, "value": o.value} for o in self.objects.values()],
            "agents": {aid: list(pos) for aid, pos in self.agent_pos.items()},
            "events": [e.to_dict() for e in self.events[-200:]],
        }
