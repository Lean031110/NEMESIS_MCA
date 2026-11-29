"""Evolución de agentes en NEMESIS MICROVERSE.

Tres mecanismos diferenciados:

1. Aprendizaje individual: cada mente modifica sus estrategias y
   conocimientos durante su existencia (tabla Q + semántica, en el propio
   agente).

2. Aprendizaje colectivo: `transfer_knowledge` permite comunicar
   descubrimientos entre mentes (con degradación de confianza según la
   relación).

3. Evolución generacional: `create_child` genera descendientes que heredan
   combinaciones seleccionadas (episodios, semántica, estrategias o
   combinación). Las versiones previas se conservan para detectar
   regresiones.

Integridad: la herencia copia datos entre bases; nunca fusiona memorias
automáticamente ni modifica al padre.
"""
from __future__ import annotations

import json
import os
import sqlite3
from typing import Optional

from .memory import SCHEMA, init_db
from .cognitive import clamp01

INHERITANCE_MODES = ("scratch", "episodic", "semantic", "procedural", "combined")


def create_child(parent_db_path: str, parent_id: str, child_db_path: str,
                 child_id: str, mode: str, episodic_topk: int = 60) -> dict:
    """Crea la base de un agente descendiente heredando del padre.

    modos:
    - scratch: nada (línea base).
    - episodic: los `episodic_topk` episodios más importantes.
    - semantic: todos los hechos semánticos (confianza x0.9, origen marcado).
    - procedural: tabla Q y políticas de comunicación.
    - combined: semántica + procedimental.
    """
    if mode not in INHERITANCE_MODES:
        raise ValueError(f"Modo de herencia desconocido: {mode!r}")
    init_db(child_db_path)
    copied = {"mode": mode, "episodic": 0, "semantic": 0, "procedural": 0,
              "policies": 0}

    src = sqlite3.connect(parent_db_path)
    src.execute("PRAGMA busy_timeout=8000")
    dst = sqlite3.connect(child_db_path)
    dst.execute("PRAGMA busy_timeout=8000")

    want_episodic = mode in ("episodic",)
    want_semantic = mode in ("semantic", "combined")
    want_procedural = mode in ("procedural", "combined")

    if want_episodic:
        rows = src.execute(
            "SELECT tick, event_type, obj_type, location, content, importance"
            " FROM episodic WHERE agent_id=? ORDER BY importance DESC, tick DESC LIMIT ?",
            (parent_id, episodic_topk)).fetchall()
        dst.executemany(
            "INSERT INTO episodic (agent_id, tick, event_type, obj_type, location,"
            " content, importance, created_at) VALUES (?,?,?,?,?,?,?,datetime('now'))",
            [(child_id, r[0], r[1], r[2], r[3], r[4], r[5]) for r in rows])
        copied["episodic"] = len(rows)

    if want_semantic:
        rows = src.execute(
            "SELECT key, value, confidence, evidence, contradictions"
            " FROM semantic WHERE agent_id=?", (parent_id,)).fetchall()
        dst.executemany(
            "INSERT OR REPLACE INTO semantic (agent_id, key, value, confidence,"
            " evidence, contradictions, source, updated_at)"
            " VALUES (?,?,?,?,?,?,?,datetime('now'))",
            [(child_id, r[0], r[1], min(1.0, r[2] * 0.9), r[3], r[4],
              f"inherited:{parent_id}") for r in rows])
        copied["semantic"] = len(rows)

    if want_procedural:
        rows = src.execute(
            "SELECT state_key, action, q, visits FROM procedural WHERE agent_id=?",
            (parent_id,)).fetchall()
        dst.executemany(
            "INSERT OR REPLACE INTO procedural (agent_id, state_key, action, q,"
            " visits, updated_at) VALUES (?,?,?,?,?,datetime('now'))",
            [(child_id, r[0], r[1], r[2], r[3]) for r in rows])
        copied["procedural"] = len(rows)
        rows = src.execute(
            "SELECT name, data FROM policies WHERE agent_id=?",
            (parent_id,)).fetchall()
        dst.executemany(
            "INSERT OR REPLACE INTO policies (agent_id, name, data, updated_at)"
            " VALUES (?,?,?,datetime('now'))",
            [(child_id, r[0], r[1]) for r in rows])
        copied["policies"] = len(rows)

    dst.commit()
    src.close()
    dst.close()
    return copied


def transfer_knowledge(sender, receiver, tick: int, topic_limit: int = 3) -> dict:
    """Aprendizaje colectivo: compartir descubrimientos semánticos.

    El receptor guarda los hechos con confianza degradada y registra el
    origen. La relación entre ambos mejora si el receptor acepta el
    conocimiento.
    """
    facts = sender.memory.semantic_facts(prefix="source:")
    facts.sort(key=lambda f: (-f["confidence"], f["key"]))
    transferred = []
    for fact in facts[:topic_limit]:
        res = receiver.memory.learn_semantic(
            fact["key"], fact["value"],
            min(1.0, fact["confidence"] * 0.8),
            source=f"shared:{sender.id}")
        if res in ("new", "reinforced", "contradicted"):
            transferred.append({"key": fact["key"], "result": res})
    sender.update_relation(receiver.id, "teach", True, tick,
                           {"trust": 0.04, "affinity": 0.02})
    receiver.update_relation(sender.id, "teach", True, tick,
                             {"trust": 0.06, "affinity": 0.03, "familiarity": 0.02})
    # Recompensa social pequeña para el que comparte.
    sender.add_reward(0.05)
    return {"from": sender.id, "to": receiver.id, "items": transferred,
            "tick": tick}
