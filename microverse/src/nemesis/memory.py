"""Memoria persistente de NEMESIS MICROVERSE (SQLite).

Cuatro categorías por agente:
- Episódica: acontecimientos experimentados (con importancia, ubicación,
  decaimiento por recencia y contador de accesos).
- Semántica: hechos y conocimientos con confianza, evidencia y detección de
  contradicciones.
- Procedimental: estrategias (tabla Q) y políticas de comunicación,
  versionadas y persistentes.
- Social: encuentros, comunicaciones, colaboraciones e intercambios.

Operaciones: escritura, recuperación por relevancia y por contexto,
actualización de conocimientos, detección de contradicciones, consolidación
de recuerdos, priorización, olvido controlado por presupuesto y persistencia
tras reinicios.

Además registra el historial global de mensajes y acontecimientos, los
snapshots reversibles de agentes y las propuestas de cambio del simulador.

Aislamiento: cada tienda pertenece a UN agente y solo consulta/escribe sus
propias filas (aislamiento lógico en un único archivo SQLite).
"""
from __future__ import annotations

import json
import os
import sqlite3
import time
from typing import Dict, List, Optional, Tuple

SCHEMA = """
CREATE TABLE IF NOT EXISTS episodic (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  agent_id TEXT NOT NULL,
  tick INTEGER NOT NULL,
  event_type TEXT NOT NULL,
  obj_type TEXT,
  location TEXT,
  content TEXT NOT NULL,
  importance REAL DEFAULT 0.5,
  consolidated INTEGER DEFAULT 0,
  access_count INTEGER DEFAULT 0,
  created_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_episodic_agent ON episodic(agent_id, tick);
CREATE INDEX IF NOT EXISTS idx_episodic_filter ON episodic(agent_id, event_type, obj_type);
CREATE TABLE IF NOT EXISTS semantic (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  agent_id TEXT NOT NULL,
  key TEXT NOT NULL,
  value TEXT NOT NULL,
  confidence REAL DEFAULT 0.5,
  evidence INTEGER DEFAULT 1,
  contradictions INTEGER DEFAULT 0,
  source TEXT DEFAULT 'experience',
  updated_at TEXT,
  UNIQUE(agent_id, key)
);
CREATE TABLE IF NOT EXISTS procedural (
  agent_id TEXT NOT NULL,
  state_key TEXT NOT NULL,
  action TEXT NOT NULL,
  q REAL DEFAULT 0.0,
  visits INTEGER DEFAULT 0,
  updated_at TEXT,
  PRIMARY KEY (agent_id, state_key, action)
);
CREATE TABLE IF NOT EXISTS social (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  agent_id TEXT NOT NULL,
  other_id TEXT NOT NULL,
  interaction TEXT,
  outcome TEXT,
  tick INTEGER,
  detail TEXT,
  created_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_social ON social(agent_id, other_id);
CREATE TABLE IF NOT EXISTS policies (
  agent_id TEXT NOT NULL,
  name TEXT NOT NULL,
  data TEXT NOT NULL,
  updated_at TEXT,
  PRIMARY KEY (agent_id, name)
);
CREATE TABLE IF NOT EXISTS messages (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  tick INTEGER,
  sender TEXT,
  receiver TEXT,
  symbol TEXT,
  context TEXT,
  choice TEXT,
  success INTEGER,
  train INTEGER,
  mode TEXT,
  created_at TEXT
);
CREATE TABLE IF NOT EXISTS events (
  seq INTEGER PRIMARY KEY,
  tick INTEGER,
  type TEXT,
  data TEXT
);
CREATE TABLE IF NOT EXISTS snapshots (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  agent_id TEXT,
  tick INTEGER,
  label TEXT,
  state TEXT,
  created_at TEXT
);
CREATE TABLE IF NOT EXISTS proposals (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  description TEXT,
  patch TEXT,
  status TEXT DEFAULT 'proposed',
  sandbox_metrics TEXT,
  created_at TEXT,
  decided_at TEXT
);
"""


def init_db(db_path: str) -> None:
    """Crea (si no existe) el esquema completo de la base de datos."""
    if db_path != ":memory:":
        os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA busy_timeout=8000")
    conn.executescript(SCHEMA)
    conn.commit()
    conn.close()


def db_size_bytes(db_path: str) -> int:
    try:
        return os.path.getsize(db_path)
    except OSError:
        return 0


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime())


class MemoryStore:
    """Tienda de memoria de UN agente (aislamiento lógico por agent_id)."""

    def __init__(self, db_path: str, agent_id: str, cfg: Optional[dict] = None):
        self.db_path = db_path
        self.agent_id = agent_id
        self.cfg = dict(cfg or {})
        self.enabled = bool(self.cfg.get("enabled", True))
        self.episodic_enabled = bool(self.cfg.get("episodic", True))
        self.semantic_enabled = bool(self.cfg.get("semantic", True))
        self.budget = self.cfg.get("episodic_budget", None)  # None = ilimitado
        if self.budget is not None:
            self.budget = int(self.budget)

        # check_same_thread=False: el servidor web ejecuta la simulación en
        # un hilo distinto al de creación; el acceso queda serializado por el
        # candado del host / del propio experimento.
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.conn.execute("PRAGMA busy_timeout=8000")
        self._buffer: List[Tuple] = []
        self._semantic_cache: Dict[str, dict] = {}
        self._q_cache: Dict[Tuple[str, str], Tuple[float, int]] = {}
        self._q_dirty = False
        self.retrieval_ms_total = 0.0
        self.retrieval_count = 0
        self._load_semantic_cache()

    # ------------------------------------------------------------- #
    # Episódica
    # ------------------------------------------------------------- #
    def write_episodic(self, event, importance: float) -> None:
        if not (self.enabled and self.episodic_enabled):
            return
        self._buffer.append((
            self.agent_id, event.tick, event.type,
            event.data.get("obj_type"),
            f'{event.data.get("x", -1)},{event.data.get("y", -1)}',
            json.dumps({"type": event.type, "data": event.data}, ensure_ascii=False),
            float(importance), _now(),
        ))
        if len(self._buffer) >= 40:
            self.flush()

    def flush(self) -> None:
        if self._buffer:
            self.conn.executemany(
                "INSERT INTO episodic (agent_id, tick, event_type, obj_type, location,"
                " content, importance, created_at) VALUES (?,?,?,?,?,?,?,?)",
                self._buffer)
            self._buffer.clear()
        self.conn.commit()

    def recall_relevant(self, tick: int, event_type: Optional[str] = None,
                        obj_type: Optional[str] = None, k: int = 10) -> List[dict]:
        """Recuperación por relevancia: importancia x recencia x coincidencia."""
        t0 = time.perf_counter()
        self.flush()
        q = ("SELECT id, tick, event_type, obj_type, location, content, importance"
             " FROM episodic WHERE agent_id=?")
        args: list = [self.agent_id]
        if event_type:
            q += " AND event_type=?"
            args.append(event_type)
        if obj_type:
            q += " AND obj_type=?"
            args.append(obj_type)
        q += " ORDER BY id DESC LIMIT 2000"
        rows = self.conn.execute(q, args).fetchall()

        def score(r):
            recency = 2.718281828 ** (-(tick - r[1]) / 800.0)
            return r[6] * (0.5 + 0.5 * recency)

        rows_scored = sorted(rows, key=lambda r: (-score(r), r[0]))[:k]
        if rows_scored:
            self.conn.executemany(
                "UPDATE episodic SET access_count = access_count + 1 WHERE id=?",
                [(r[0],) for r in rows_scored])
            self.conn.commit()
        out = []
        for r in rows_scored:
            try:
                content = json.loads(r[5])
            except json.JSONDecodeError:
                content = {"raw": r[5]}
            out.append({"id": r[0], "tick": r[1], "event_type": r[2], "obj_type": r[3],
                        "location": r[4], "importance": r[6], "content": content})
        self.retrieval_ms_total += (time.perf_counter() - t0) * 1000.0
        self.retrieval_count += 1
        return out

    # ------------------------------------------------------------- #
    # Semántica (con detección de contradicciones)
    # ------------------------------------------------------------- #
    def _load_semantic_cache(self) -> None:
        for row in self.conn.execute(
                "SELECT key, value, confidence, evidence, contradictions, source"
                " FROM semantic WHERE agent_id=?", (self.agent_id,)):
            try:
                value = json.loads(row[1])
            except json.JSONDecodeError:
                value = {"raw": row[1]}
            self._semantic_cache[row[0]] = {
                "value": value, "confidence": row[2], "evidence": row[3],
                "contradictions": row[4], "source": row[5],
            }

    def learn_semantic(self, key: str, value: dict, confidence: float = 0.5,
                       source: str = "experience") -> Optional[str]:
        """Escribe/actualiza un hecho. Devuelve 'new'|'reinforced'|'contradicted'|None."""
        if not (self.enabled and self.semantic_enabled):
            return None
        existing = self._semantic_cache.get(key)
        if existing is None:
            self.conn.execute(
                "INSERT OR REPLACE INTO semantic (agent_id, key, value, confidence,"
                " evidence, contradictions, source, updated_at) VALUES (?,?,?,?,?,?,?,?)",
                (self.agent_id, key, json.dumps(value, ensure_ascii=False),
                 float(confidence), 1, 0, source, _now()))
            self.conn.commit()
            self._semantic_cache[key] = {"value": value, "confidence": float(confidence),
                                         "evidence": 1, "contradictions": 0, "source": source}
            return "new"

        same_belief = (existing["value"].get("kind") == value.get("kind")
                       and existing["value"].get("obj_type") == value.get("obj_type"))
        if same_belief:
            new_conf = min(1.0, existing["confidence"] + 0.08)
            new_ev = existing["evidence"] + 1
            self.conn.execute(
                "UPDATE semantic SET confidence=?, evidence=?, updated_at=?"
                " WHERE agent_id=? AND key=?",
                (new_conf, new_ev, _now(), self.agent_id, key))
            self.conn.commit()
            self._semantic_cache[key].update(confidence=new_conf, evidence=new_ev)
            return "reinforced"

        # Contradicción: misma clave, creencia distinta.
        contradictions = existing["contradictions"] + 1
        if existing["confidence"] < 0.3 or contradictions >= 3:
            # Revisión de creencia: se sustituye por la nueva.
            self.conn.execute(
                "UPDATE semantic SET value=?, confidence=?, evidence=?, contradictions=?,"
                " source=?, updated_at=? WHERE agent_id=? AND key=?",
                (json.dumps(value, ensure_ascii=False), 0.5, 1, contradictions,
                 source, _now(), self.agent_id, key))
            self.conn.commit()
            self._semantic_cache[key] = {"value": value, "confidence": 0.5,
                                         "evidence": 1, "contradictions": contradictions,
                                         "source": source}
            return "contradicted"
        new_conf = existing["confidence"] * 0.75
        self.conn.execute(
            "UPDATE semantic SET contradictions=?, confidence=?, updated_at=?"
            " WHERE agent_id=? AND key=?",
            (contradictions, new_conf, _now(), self.agent_id, key))
        self.conn.commit()
        self._semantic_cache[key].update(contradictions=contradictions, confidence=new_conf)
        return "contradicted"

    def semantic_facts(self, prefix: Optional[str] = None) -> List[dict]:
        out = []
        for key in sorted(self._semantic_cache):
            if prefix and not key.startswith(prefix):
                continue
            f = self._semantic_cache[key]
            out.append({"key": key, **f})
        return out

    # ------------------------------------------------------------- #
    # Procedimental: tabla Q y políticas
    # ------------------------------------------------------------- #
    def q_get(self, state_key: str, action: str) -> Tuple[float, int]:
        if (state_key, action) not in self._q_cache:
            row = self.conn.execute(
                "SELECT q, visits FROM procedural WHERE agent_id=? AND state_key=? AND action=?",
                (self.agent_id, state_key, action)).fetchone()
            self._q_cache[(state_key, action)] = tuple(row) if row else (0.0, 0)
        return self._q_cache[(state_key, action)]

    def q_set(self, state_key: str, action: str, q: float, visits: int) -> None:
        self._q_cache[(state_key, action)] = (float(q), int(visits))
        self._q_dirty = True

    def q_all(self) -> Dict[str, Dict[str, List[float]]]:
        out: Dict[str, Dict[str, List[float]]] = {}
        for (s, a), (q, v) in self._q_cache.items():
            out.setdefault(s, {})[a] = [q, v]
        return out

    def persist_q(self) -> int:
        """Volcado de la tabla Q a SQLite (estrategias persistentes)."""
        if not self._q_dirty:
            return 0
        rows = [(self.agent_id, s, a, q, v, _now())
                for (s, a), (q, v) in self._q_cache.items()]
        self.conn.executemany(
            "INSERT OR REPLACE INTO procedural (agent_id, state_key, action, q, visits,"
            " updated_at) VALUES (?,?,?,?,?,?)", rows)
        self.conn.commit()
        self._q_dirty = False
        return len(rows)

    def load_q(self) -> int:
        self._q_cache.clear()
        for row in self.conn.execute(
                "SELECT state_key, action, q, visits FROM procedural WHERE agent_id=?",
                (self.agent_id,)):
            self._q_cache[(row[0], row[1])] = (row[2], row[3])
        return len(self._q_cache)

    def save_policy(self, name: str, data: dict) -> None:
        self.conn.execute(
            "INSERT OR REPLACE INTO policies (agent_id, name, data, updated_at)"
            " VALUES (?,?,?,?)",
            (self.agent_id, name, json.dumps(data, ensure_ascii=False), _now()))
        self.conn.commit()

    def load_policy(self, name: str) -> Optional[dict]:
        row = self.conn.execute(
            "SELECT data FROM policies WHERE agent_id=? AND name=?",
            (self.agent_id, name)).fetchone()
        return json.loads(row[0]) if row else None

    # ------------------------------------------------------------- #
    # Social
    # ------------------------------------------------------------- #
    def record_social(self, other_id: str, interaction: str, outcome: str,
                      tick: int, detail: str = "") -> None:
        if not self.enabled:
            return
        self.conn.execute(
            "INSERT INTO social (agent_id, other_id, interaction, outcome, tick, detail,"
            " created_at) VALUES (?,?,?,?,?,?,?)",
            (self.agent_id, other_id, interaction, outcome, tick, detail, _now()))
        self.conn.commit()

    def social_summary(self, other_id: str) -> Dict[str, int]:
        out: Dict[str, int] = {}
        for row in self.conn.execute(
                "SELECT interaction, outcome, COUNT(*) FROM social"
                " WHERE agent_id=? AND other_id=? GROUP BY interaction, outcome",
                (self.agent_id, other_id)):
            out[f"{row[0]}:{row[1]}"] = row[2]
        return out

    # ------------------------------------------------------------- #
    # Consolidación y olvido controlado
    # ------------------------------------------------------------- #
    def consolidate(self, tick: int, min_repeat: int = 3) -> dict:
        """Fusiona episodios repetidos en hechos semánticos duraderos."""
        self.flush()
        rows = self.conn.execute(
            "SELECT event_type, obj_type, location, COUNT(*) c, MAX(tick)"
            " FROM episodic WHERE agent_id=? AND consolidated=0"
            " AND event_type IN ('PICKED','SEEN_RESOURCE')"
            " GROUP BY event_type, obj_type, location HAVING c>=?",
            (self.agent_id, min_repeat)).fetchall()
        created = 0
        for event_type, obj_type, location, count, last_tick in rows:
            if not obj_type or not location:
                continue
            key = f"source:{obj_type}@{location}"
            value = {"kind": "source", "obj_type": obj_type, "location": location,
                     "last_tick": last_tick}
            res = self.learn_semantic(key, value, min(0.9, 0.2 + 0.1 * count),
                                      source="consolidation")
            if res:
                created += 1
        self.conn.execute(
            "UPDATE episodic SET consolidated=1 WHERE agent_id=? AND consolidated=0"
            " AND event_type IN ('PICKED','SEEN_RESOURCE')",
            (self.agent_id,))
        self.conn.commit()
        return {"groups": len(rows), "semantic_created_or_updated": created, "tick": tick}

    def enforce_budget(self) -> int:
        """Olvido controlado: elimina los episodios de menor valor (consolidados primero)."""
        if not self.budget:
            return 0
        self.flush()
        n = self.conn.execute(
            "SELECT COUNT(*) FROM episodic WHERE agent_id=?",
            (self.agent_id,)).fetchone()[0]
        excess = n - self.budget
        if excess <= 0:
            return 0
        # Prioriza borrar lo ya consolidado (su esencia vive en la semántica)
        # y después lo menos importante y más antiguo.
        rows = self.conn.execute(
            "SELECT id FROM episodic WHERE agent_id=?"
            " ORDER BY consolidated DESC, importance ASC, tick ASC LIMIT ?",
            (self.agent_id, excess)).fetchall()
        ids = [r[0] for r in rows]
        self.conn.executemany("DELETE FROM episodic WHERE id=?", [(i,) for i in ids])
        self.conn.commit()
        return len(ids)

    # ------------------------------------------------------------- #
    # Snapshots reversibles
    # ------------------------------------------------------------- #
    def snapshot(self, label: str, state: dict, tick: int) -> int:
        self.conn.execute(
            "INSERT INTO snapshots (agent_id, tick, label, state, created_at)"
            " VALUES (?,?,?,?,?)",
            (self.agent_id, tick, label, json.dumps(state, ensure_ascii=False), _now()))
        self.conn.commit()
        return self.conn.execute("SELECT last_insert_rowid()").fetchone()[0]

    def load_snapshot(self, snapshot_id: int) -> Optional[dict]:
        row = self.conn.execute(
            "SELECT state FROM snapshots WHERE id=? AND agent_id=?",
            (snapshot_id, self.agent_id)).fetchone()
        return json.loads(row[0]) if row else None

    def list_snapshots(self) -> List[dict]:
        return [{"id": r[0], "tick": r[1], "label": r[2], "created_at": r[3]}
                for r in self.conn.execute(
                    "SELECT id, tick, label, created_at FROM snapshots"
                    " WHERE agent_id=? ORDER BY id", (self.agent_id,))]

    # ------------------------------------------------------------- #
    # Estadísticas
    # ------------------------------------------------------------- #
    def stats(self) -> dict:
        self.flush()
        counts = {}
        for table in ("episodic", "semantic", "social"):
            counts[table] = self.conn.execute(
                f"SELECT COUNT(*) FROM {table} WHERE agent_id=?",
                (self.agent_id,)).fetchone()[0]
        counts["procedural"] = len(self._q_cache)
        counts["messages"] = self.conn.execute("SELECT COUNT(*) FROM messages").fetchone()[0]
        return {
            "counts": counts,
            "db_bytes": db_size_bytes(self.db_path),
            "retrieval_ms_avg": (self.retrieval_ms_total / self.retrieval_count
                                 if self.retrieval_count else 0.0),
            "budget": self.budget,
        }

    def close(self) -> None:
        self.flush()
        self.persist_q()
        self.conn.commit()
        self.conn.close()


class SimulationLog:
    """Registro global del simulador: eventos, mensajes y propuestas."""

    def __init__(self, db_path: str):
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.conn.execute("PRAGMA busy_timeout=8000")
        self._pending_events: List[Tuple] = []

    def log_events(self, events) -> None:
        for e in events:
            self._pending_events.append(
                (e.seq, e.tick, e.type, json.dumps(e.data, ensure_ascii=False)))
        if len(self._pending_events) >= 200:
            self.flush_events()

    def flush_events(self) -> None:
        if self._pending_events:
            self.conn.executemany(
                "INSERT OR REPLACE INTO events (seq, tick, type, data) VALUES (?,?,?,?)",
                self._pending_events)
            self._pending_events.clear()
            self.conn.commit()

    def log_message(self, tick, sender, receiver, symbol, context, choice,
                    success, train=True, mode="grounded") -> None:
        self.conn.execute(
            "INSERT INTO messages (tick, sender, receiver, symbol, context, choice,"
            " success, train, mode, created_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
            (tick, sender, receiver, symbol, context, choice, int(success),
             int(train), mode, _now()))
        self.conn.commit()

    def recent_messages(self, k: int = 50, sender: Optional[str] = None) -> List[dict]:
        q = ("SELECT tick, sender, receiver, symbol, context, choice, success, mode"
             " FROM messages")
        args = []
        if sender:
            q += " WHERE sender=? OR receiver=?"
            args = [sender, sender]
        q += " ORDER BY id DESC LIMIT ?"
        args.append(k)
        return [{"tick": r[0], "sender": r[1], "receiver": r[2], "symbol": r[3],
                 "context": r[4], "choice": r[5], "success": bool(r[6]), "mode": r[7]}
                for r in self.conn.execute(q, args)]

    def recent_events(self, k: int = 50) -> List[dict]:
        self.flush_events()
        return [{"seq": r[0], "tick": r[1], "type": r[2], "data": json.loads(r[3])}
                for r in self.conn.execute(
                    "SELECT seq, tick, type, data FROM events ORDER BY seq DESC LIMIT ?",
                    (k,))]

    # ------- propuestas de cambio (pruebas en entorno aislado) ------- #
    def propose(self, description: str, patch: dict) -> int:
        self.conn.execute(
            "INSERT INTO proposals (description, patch, status, created_at)"
            " VALUES (?,?, 'proposed', ?)",
            (description, json.dumps(patch, ensure_ascii=False), _now()))
        self.conn.commit()
        return self.conn.execute("SELECT last_insert_rowid()").fetchone()[0]

    def get_proposal(self, pid: int) -> Optional[dict]:
        row = self.conn.execute(
            "SELECT id, description, patch, status, sandbox_metrics FROM proposals"
            " WHERE id=?", (pid,)).fetchone()
        if not row:
            return None
        return {"id": row[0], "description": row[1],
                "patch": json.loads(row[2]), "status": row[3],
                "sandbox_metrics": json.loads(row[4]) if row[4] else None}

    def set_proposal_status(self, pid: int, status: str,
                            sandbox_metrics: Optional[dict] = None) -> None:
        self.conn.execute(
            "UPDATE proposals SET status=?, sandbox_metrics=COALESCE(?, sandbox_metrics),"
            " decided_at=? WHERE id=?",
            (status, json.dumps(sandbox_metrics) if sandbox_metrics else None,
             _now(), pid))
        self.conn.commit()

    def close(self) -> None:
        self.flush_events()
        self.conn.commit()
        self.conn.close()
