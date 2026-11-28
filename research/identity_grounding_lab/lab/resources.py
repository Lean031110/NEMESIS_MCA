"""Medición REAL de memoria y recursos (corrección del encargo nº 10).

La v1 presentaba una constante fija (32*4 + 3*8 + 64 = 216 B) como
"bytes por instancia" y hablaba de SQLite sin implementarlo. La v2 MIDE
y etiqueta como estimación lo que sea estimación:

* RSS del proceso (psutil): memoria residente completa (intérprete,
  numpy, bibliotecas y datos) → cota superior del coste real.
* Bytes trazados por tracemalloc: solo las asignaciones de Python que
  el trazador observa (incluye los arrays numpy como objetos Python) →
  cota inferior de la memoria propia del código del laboratorio.
  La DIFERENCIA entre ambas es estructural (proceso frente a código
  propio), no un error de medición; por eso se reportan juntas y nunca
  se mezclan.
* nbytes de arrays: tamaño teórico del contenido — se etiqueta como
  estimación, nunca como medición de proceso.

Ninguna constante fija se presenta como resultado experimental.
"""

from __future__ import annotations

import os
import sqlite3
import time

import numpy as np

try:
    import psutil
    _HAS_PSUTIL = True
except ImportError:            # pragma: no cover
    _HAS_PSUTIL = False

import tracemalloc


def rss_bytes() -> int | None:
    """RSS del proceso actual en bytes (None sin psutil)."""
    if not _HAS_PSUTIL:
        return None
    return psutil.Process(os.getpid()).memory_info().rss


def rss_peak_bytes() -> int | None:
    """Pico de RSS del proceso (mide desde el arranque del proceso)."""
    if not _HAS_PSUTIL:
        return None
    return psutil.Process(os.getpid()).memory_info().peak_wset \
        if hasattr(psutil.Process(os.getpid()).memory_info(), "peak_wset") \
        else None


def start_trace() -> None:
    if not tracemalloc.is_tracing():
        tracemalloc.start()


def stop_trace() -> None:
    if tracemalloc.is_tracing():
        tracemalloc.stop()


def traced_bytes() -> int | None:
    """Bytes actualmente trazados por tracemalloc (None si no trazando)."""
    if not tracemalloc.is_tracing():
        return None
    return tracemalloc.get_traced_memory()[0]


def traced_peak() -> int | None:
    if not tracemalloc.is_tracing():
        return None
    return tracemalloc.get_traced_memory()[1]


class TraceScope:
    """Contexto que mide el delta de memoria trazada de un bloque."""

    def __enter__(self):
        start_trace()
        tracemalloc.reset_peak()
        self._before = tracemalloc.get_traced_memory()[0]
        self._rss_before = rss_bytes()
        return self

    def __exit__(self, *exc):
        cur, peak = tracemalloc.get_traced_memory()
        self.traced_delta = cur - self._before
        self.traced_peak_delta = peak - self._before
        rss_now = rss_bytes()
        self.rss_delta = (rss_now - self._rss_before) \
            if (rss_now is not None and self._rss_before is not None) else None
        return False


# ---------------------------------------------------------------------------
# Medición real del coste por instancia (E8)
# ---------------------------------------------------------------------------

def measure_instance_memory(n_instances: int, dim: int = 32) -> dict:
    """Añade n_instances reales a un InstanceStore y MIDE el coste.

    Devuelve: delta tracemalloc por instancia (medido), delta RSS por
    instancia (medido, puede ser 0 por granularidad de páginas) y el
    nbytes teórico del contenido (ETIQUETADO como estimación).
    """
    from .trackers.store import InstanceStore
    start_trace()
    tracemalloc.reset_peak()
    store = InstanceStore()
    before = tracemalloc.get_traced_memory()[0]
    rss_before = rss_bytes()
    rng = np.random.default_rng(0)
    for i in range(n_instances):
        store.add(rng.normal(0, 0.3, dim).astype(np.float64),
                  frame_idx=i, t_obs=0.1 * i, episode=i // 100)
    cur, peak = tracemalloc.get_traced_memory()
    rss_now = rss_bytes()
    # nbytes teóricos del contenido: prototipo + historial (8) + campos
    inst = next(iter(store.instances.values()))
    est_bytes = (inst.proto.nbytes + sum(h.nbytes for h in inst.history)
                 + inst.proto.nbytes)  # proto + historial + copia
    return {
        "n_instances": n_instances,
        "traced_delta_bytes": cur - before,
        "traced_peak_delta_bytes": peak - before,
        "traced_bytes_per_instance": (cur - before) / n_instances,
        "rss_delta_bytes": (rss_now - rss_before)
        if (rss_now is not None and rss_before is not None) else None,
        "rss_bytes_per_instance": ((rss_now - rss_before) / n_instances)
        if (rss_now is not None and rss_before is not None) else None,
        "estimated_content_bytes_per_instance": float(est_bytes),
        "note": "traced/rss = medidos; estimated_content = estimación "
                "teórica de nbytes, no una medición de proceso",
    }


def time_decisions(n_instances: int, n_patches: int = 200,
                   dim: int = 32) -> dict:
    """µs por decisión (extracción de características + embedding +
    distancia a todos los prototipos) con n_instances en memoria."""
    from .features import appearance_features
    from .trackers.embedding_net import DIM_OUT, EmbeddingNet
    rng = np.random.default_rng(0)
    net = EmbeddingNet(seed=0)
    protos = rng.normal(0, 0.3, (n_instances, DIM_OUT))
    patches = (rng.random((n_patches, 8, 8, 3)) * 255).astype(np.uint8)
    t0 = time.process_time_ns()
    for p in patches:
        f = appearance_features(p, 1.0)
        e = net.embed(f)
        d2 = np.sum((protos - e) ** 2, axis=1)
        k = int(np.argmin(d2))
    dt = (time.process_time_ns() - t0) / n_patches / 1e3  # µs
    return {"n_instances": n_instances, "us_per_decision": dt}


# ---------------------------------------------------------------------------
# SQLite sizes
# ---------------------------------------------------------------------------

def sqlite_sizes(path: str) -> dict:
    """Tamaños FÍSICOS reales de una base SQLite: archivo principal,
    WAL, SHM, páginas y freelist."""
    out = {"db_bytes": os.path.getsize(path) if os.path.exists(path) else 0}
    for suffix, key in (("-wal", "wal_bytes"), ("-shm", "shm_bytes")):
        p = path + suffix
        out[key] = os.path.getsize(p) if os.path.exists(p) else 0
    if os.path.exists(path):
        con = sqlite3.connect(path)
        try:
            page_size = con.execute("PRAGMA page_size").fetchone()[0]
            page_count = con.execute("PRAGMA page_count").fetchone()[0]
            freelist = con.execute("PRAGMA freelist_count").fetchone()[0]
            out.update({"page_size": page_size, "page_count": page_count,
                        "freelist_pages": freelist,
                        "logical_bytes": page_size * page_count})
        finally:
            con.close()
    return out
