"""Sistema de percepción de NEMESIS MICROVERSE.

Cada mente recibe únicamente una observación parcial del mundo:

- Ventana espacial limitada (radio en distancia Chebyshev).
- Ruido de percepción configurable (confusiones de tipo de objeto).
- Diferenciación implícita entre información conocida y desconocida (la mente
  mantiene su propio mapa cognitivo; lo que no ha observado no existe para
  ella, salvo lo que conserve en memoria).

El contrato de percepción es el más importante del proyecto (Documento 4,
sección 7): nunca se envían posiciones de objetos fuera del radio, ni el
estado global, ni el contenido de regiones bloqueadas (se perciben como
muro). La prueba automatizada de fuga de información verifica esto.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from .world import World, CELL_WALL

# Tipos con los que el ruido puede confundir una observación.
NOISE_TYPES = (None, "food", "water")


@dataclass
class Observation:
    """Observación parcial de un agente en un tick."""
    agent_id: str
    tick: int
    x: int
    y: int
    radius: int
    # pos -> {"cell": "floor"|"wall", "obj": tipo|None, "obj_id": id|None,
    #         "available": bool, "value": float}
    cells: Dict[Tuple[int, int], dict] = field(default_factory=dict)
    # Otros agentes visibles: {"id":..., "dx":..., "dy":...}
    others: List[dict] = field(default_factory=list)

    def visible_objects(self, available_only: bool = True) -> List[Tuple[Tuple[int, int], dict]]:
        """Celdas con objetos visibles, ordenadas por saliencia."""
        items = []
        for pos, info in self.cells.items():
            if info.get("obj") is None:
                continue
            if available_only and not info.get("available", False):
                continue
            items.append((pos, info))
        return items


def observe(world: World, agent_id: str, radius: int = 2, noise: float = 0.0,
            rng: Optional[random.Random] = None) -> Observation:
    """Construye la observación parcial del agente.

    Reglas:
    - Solo celdas dentro del radio (Chebyshev) y dentro del mundo.
    - Las celdas de regiones bloqueadas se perciben como muro: no filtran
      información de su contenido.
    - Con probabilidad `noise` el tipo de objeto percibido se confunde.
    """
    rng = rng or random
    pos = world.agent_pos[agent_id]
    ax, ay = pos
    obs = Observation(agent_id=agent_id, tick=world.tick, x=ax, y=ay, radius=radius)

    for dy in range(-radius, radius + 1):
        for dx in range(-radius, radius + 1):
            x, y = ax + dx, ay + dy
            if not world.in_bounds(x, y):
                continue
            if not world.region_unlocked(x, y):
                # Región bloqueada: percepción opaca (muro), sin filtrar contenido.
                obs.cells[(x, y)] = {"cell": CELL_WALL, "obj": None, "obj_id": None,
                                     "available": False, "value": 0.0}
                continue
            obj = world.object_at((x, y))
            otype = obj.obj_type if obj is not None else None
            if otype is not None and noise > 0 and rng.random() < noise:
                otype = rng.choice(NOISE_TYPES)
            obs.cells[(x, y)] = {
                "cell": world.cells[y][x],
                "obj": otype,
                "obj_id": obj.obj_id if obj is not None else None,
                "available": obj.available if obj is not None else False,
                "value": obj.value if obj is not None else 0.0,
            }

    for other_id, opos in sorted(world.agent_pos.items()):
        if other_id == agent_id:
            continue
        if max(abs(opos[0] - ax), abs(opos[1] - ay)) <= radius:
            obs.others.append({"id": other_id, "dx": opos[0] - ax, "dy": opos[1] - ay})

    return obs


def zone_of(y: int, size: int) -> str:
    """Zona vertical usada como característica de contexto en el juego de lenguaje."""
    if y < size / 3:
        return "north"
    if y > 2 * size / 3:
        return "south"
    return "center"


def salience_ranking(obs: Observation, k: int = 3) -> List[Tuple[Tuple[int, int], dict, float]]:
    """Atención: rankea objetos visibles por valor / (1 + distancia)."""
    scored = []
    for pos, info in obs.visible_objects():
        dist = max(abs(pos[0] - obs.x), abs(pos[1] - obs.y))
        score = info.get("value", 0.0) / (1.0 + dist)
        scored.append((pos, info, score))
    scored.sort(key=lambda t: (-t[2], t[0]))
    return scored[:k]


def direction_to(fx: int, fy: int, tx: int, ty: int) -> str:
    """Dirección cardinal dominante de (fx,fy) hacia (tx,ty); 'on' si coincide."""
    dx, dy = tx - fx, ty - fy
    if dx == 0 and dy == 0:
        return "on"
    if abs(dx) >= abs(dy):
        return "e" if dx > 0 else "w"
    return "s" if dy > 0 else "n"
