"""Persistencia SQLite real (E10): round-trip sin pérdida, WAL presente,
tamaños medidos."""

import os
import tempfile

import numpy as np
import pytest

from lab.storage import SQLiteMemoryStore
from lab.trackers.store import InstanceStore


def _store_with(n, dim=20):
    store = InstanceStore()
    rng = np.random.default_rng(0)
    for i in range(n):
        store.add(rng.normal(0, 0.3, dim), frame_idx=i,
                  t_obs=0.1 * i, episode=i // 10)
    return store


def test_roundtrip_lossless():
    with tempfile.TemporaryDirectory() as td:
        db = SQLiteMemoryStore(os.path.join(td, "m.db"))
        store = _store_with(30)
        db.upsert_instances(store.instances)
        loaded = db.load_all()
        assert set(loaded.keys()) == set(store.instances.keys())
        for iid, inst in store.instances.items():
            got = loaded[iid]
            assert np.array_equal(got["proto"], inst.proto)
            assert got["n_obs"] == inst.n_obs
            assert got["last_frame"] == inst.last_frame
        db.close()


def test_wal_mode_active():
    with tempfile.TemporaryDirectory() as td:
        path = os.path.join(td, "m.db")
        db = SQLiteMemoryStore(path)
        mode = db.con.execute("PRAGMA journal_mode").fetchone()[0]
        assert mode.lower() == "wal"
        store = _store_with(5)
        db.upsert_instances(store.instances)
        # WAL y SHM existen físicamente mientras la conexión está abierta
        assert os.path.exists(path + "-wal")
        db.close()


def test_sizes_measured_not_constant():
    """Los tamaños son MEDIDAS reales: crecen con el número de entidades
    (la v1 reportaba una constante fija de 216 B). Escalas separadas por
    encima de la granularidad de página (4 KiB)."""
    sizes = {}
    with tempfile.TemporaryDirectory() as td:
        for n in (5, 300):
            db = SQLiteMemoryStore(os.path.join(td, f"m{n}.db"))
            db.upsert_instances(_store_with(n).instances)
            db.checkpoint()   # WAL → archivo principal antes de medir
            from lab.resources import sqlite_sizes
            sizes[n] = sqlite_sizes(os.path.join(td, f"m{n}.db"))
            db.close()
    assert sizes[300]["db_bytes"] > sizes[5]["db_bytes"]
    assert sizes[300]["db_bytes"] > 4096
    assert sizes[5]["page_count"] >= 1


def test_counts_and_knn():
    with tempfile.TemporaryDirectory() as td:
        db = SQLiteMemoryStore(os.path.join(td, "m.db"))
        store = _store_with(20)
        db.upsert_instances(store.instances)
        counts = db.counts()
        assert counts["n_instances"] == 20
        assert counts["n_episodes"] == 2   # i // 10
        # KNN: la consulta exacta debe recuperar el propio vector
        iid, d2 = db.knn_scan(store.instances[7].proto)
        assert iid == 7
        assert d2 == pytest.approx(0.0, abs=1e-12)
        db.close()


def test_index_creation_grows_file():
    with tempfile.TemporaryDirectory() as td:
        path = os.path.join(td, "m.db")
        db = SQLiteMemoryStore(path)
        db.upsert_instances(_store_with(100).instances)
        from lab.resources import sqlite_sizes
        before = sqlite_sizes(path)["db_bytes"]
        db.create_indexes()
        after = sqlite_sizes(path)["db_bytes"]
        assert after >= before
        db.close()


def test_query_timing_measured():
    with tempfile.TemporaryDirectory() as td:
        db = SQLiteMemoryStore(os.path.join(td, "m.db"))
        db.upsert_instances(_store_with(50).instances)
        db.get_instance(3)
        assert db.timing["n_queries"] == 1
        assert db.timing["query_s"] >= 0.0
        db.close()
