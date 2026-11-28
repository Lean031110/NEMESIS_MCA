"""Persistencia REAL de memorias en SQLite (corrección del encargo nº 10).

La v1 mencionaba SQLite en la arquitectura propuesta sin implementarlo
ni medirlo. La v2 implementa la persistencia de verdad (modo WAL) y la
MIDE por separado (E10):

* bytes vivos de recuerdos (tracemalloc del store en memoria);
* tamaño físico de la base (archivo, WAL, SHM, páginas, freelist);
* tamaño de índices (delta de archivo antes/después de crearlos);
* número de entidades y episodios persistidos;
* coste de escritura (upsert por episodio), consulta puntual (por iid),
  recuperación completa y escaneo KNN.

La matriz principal sigue usando el store en memoria (documentado); la
persistencia SQLite se ejercita y mide en E10 y en los tests de
round-trip.
"""

from __future__ import annotations

import os
import sqlite3
import time

import numpy as np

SCHEMA = """
CREATE TABLE IF NOT EXISTS instances (
    iid INTEGER PRIMARY KEY,
    born_frame INTEGER NOT NULL,
    last_frame INTEGER NOT NULL,
    last_t_obs REAL NOT NULL,
    episode_last_seen INTEGER NOT NULL,
    n_obs INTEGER NOT NULL,
    proto BLOB NOT NULL
);
CREATE TABLE IF NOT EXISTS memories (
    seq INTEGER PRIMARY KEY AUTOINCREMENT,
    iid INTEGER NOT NULL,
    frame INTEGER NOT NULL,
    episode INTEGER NOT NULL,
    emb BLOB NOT NULL
);
"""


def _blob(vec: np.ndarray) -> bytes:
    # float64: round-trip sin pérdida (el coste de float32 se nota en la
    # docu; medimos la variante lossless)
    return np.asarray(vec, dtype=np.float64).tobytes()


def _unblob(blob: bytes) -> np.ndarray:
    return np.frombuffer(blob, dtype=np.float64).astype(np.float64)


class SQLiteMemoryStore:
    """Persistencia de la memoria de instancias (WAL, synchronous NORMAL)."""

    def __init__(self, path: str):
        self.path = path
        fresh = not os.path.exists(path)
        self.con = sqlite3.connect(path)
        self.con.execute("PRAGMA journal_mode=WAL")
        self.con.execute("PRAGMA synchronous=NORMAL")
        if fresh:
            self.con.executescript(SCHEMA)
            self.con.commit()
        self.timing = {"write_s": 0.0, "query_s": 0.0, "load_s": 0.0,
                       "knn_s": 0.0, "n_writes": 0, "n_queries": 0,
                       "n_loads": 0, "n_knns": 0}

    # ------------------------------------------------------------------
    def upsert_instances(self, instances: dict) -> int:
        """Persiste (INSERT OR REPLACE) todas las instancias del store."""
        t0 = time.perf_counter()
        rows = [(int(i.iid), int(i.born_frame), int(i.last_frame),
                 float(i.last_t_obs), int(i.episode_last_seen),
                 int(i.n_obs), _blob(i.proto))
                for i in instances.values()]
        self.con.executemany(
            "INSERT OR REPLACE INTO instances VALUES (?,?,?,?,?,?,?)", rows)
        self.con.commit()
        self.timing["write_s"] += time.perf_counter() - t0
        self.timing["n_writes"] += 1
        return len(rows)

    def append_memory(self, iid: int, frame: int, episode: int,
                      emb: np.ndarray) -> None:
        t0 = time.perf_counter()
        self.con.execute(
            "INSERT INTO memories (iid, frame, episode, emb) VALUES (?,?,?,?)",
            (int(iid), int(frame), int(episode), _blob(emb)))
        self.con.commit()
        self.timing["write_s"] += time.perf_counter() - t0
        self.timing["n_writes"] += 1

    def get_instance(self, iid: int) -> dict | None:
        t0 = time.perf_counter()
        row = self.con.execute(
            "SELECT iid, born_frame, last_frame, last_t_obs, "
            "episode_last_seen, n_obs, proto FROM instances WHERE iid=?",
            (int(iid),)).fetchone()
        self.timing["query_s"] += time.perf_counter() - t0
        self.timing["n_queries"] += 1
        if row is None:
            return None
        return {"iid": row[0], "born_frame": row[1], "last_frame": row[2],
                "last_t_obs": row[3], "episode_last_seen": row[4],
                "n_obs": row[5], "proto": _unblob(row[6])}

    def load_all(self) -> dict[int, dict]:
        t0 = time.perf_counter()
        rows = self.con.execute(
            "SELECT iid, born_frame, last_frame, last_t_obs, "
            "episode_last_seen, n_obs, proto FROM instances").fetchall()
        out = {r[0]: {"iid": r[0], "born_frame": r[1], "last_frame": r[2],
                      "last_t_obs": r[3], "episode_last_seen": r[4],
                      "n_obs": r[5], "proto": _unblob(r[6])}
               for r in rows}
        self.timing["load_s"] += time.perf_counter() - t0
        self.timing["n_loads"] += 1
        return out

    def knn_scan(self, query: np.ndarray) -> tuple[int, float]:
        """Escaneo lineal KNN completo sobre la tabla (sin índice ANN)."""
        t0 = time.perf_counter()
        best, best_d2 = None, float("inf")
        for (iid, blob) in self.con.execute(
                "SELECT iid, proto FROM instances"):
            v = _unblob(blob)
            d2 = float(np.sum((v - query) ** 2))
            if d2 < best_d2:
                best, best_d2 = int(iid), d2
        self.timing["knn_s"] += time.perf_counter() - t0
        self.timing["n_knns"] += 1
        return best, best_d2

    # ------------------------------------------------------------------
    def checkpoint(self) -> None:
        """Fuerza el vaciado del WAL al archivo principal (para medir
        tamaños físicos reales del archivo)."""
        self.con.execute("PRAGMA wal_checkpoint(TRUNCATE)")

    def create_indexes(self) -> None:
        self.con.executescript(
            "CREATE INDEX IF NOT EXISTS idx_instances_last_frame "
            "ON instances(last_frame);"
            "CREATE INDEX IF NOT EXISTS idx_memories_iid "
            "ON memories(iid);")
        self.con.commit()

    def counts(self) -> dict:
        n_inst = self.con.execute(
            "SELECT COUNT(*) FROM instances").fetchone()[0]
        n_mem = self.con.execute(
            "SELECT COUNT(*) FROM memories").fetchone()[0]
        n_eps = self.con.execute(
            "SELECT COUNT(DISTINCT episode_last_seen) FROM instances"
        ).fetchone()[0]
        return {"n_instances": n_inst, "n_memories": n_mem,
                "n_episodes": n_eps}

    def close(self) -> None:
        try:
            self.con.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        except sqlite3.Error:
            pass
        self.con.close()
