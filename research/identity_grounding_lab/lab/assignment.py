"""Asignación global de correspondencias con restricción uno-a-uno.

Corrección del defecto "varias detecciones de un mismo fotograma terminan
asignadas a una misma identidad": todos los emparejamientos simultáneos
(linker de continuidad, matchers B2/B3/B5/B6/B7) pasan por aquí.

Implementación: algoritmo húngaro (Kuhn-Munkres / Jonker-Volgenant) en
Python puro, O(n^3), sin dependencias externas. En este laboratorio
n <= ~70 (instancias) y m <= ~10 (detecciones), por lo que el coste es
despreciable frente al render; una red neuronal o un solver externo no
aportarían nada (regla de mínima complejidad del encargo).

Semántica de la puerta (gate): solo son elegibles los pares con coste
<= max_cost (versión minimización) o puntuación >= min_score (versión
maximización). Los pares por debajo de la puerta se excluyen ANTES de
resolver la asignación global, de modo que la solución óptima nunca
depende de un emparejamiento inadmisible.
"""

from __future__ import annotations

BIG = 1e18


def hungarian_min(cost: list[list[float]]) -> list[tuple[int, int]]:
    """Asignación bipartita de coste mínimo (rectangular).

    Devuelve [(fila, columna)] con cada fila usada como máximo una vez y
    cada columna como máximo una vez. Implementación JV con potenciales
    (e-maxx), O(n^2·m).
    """
    n = len(cost)
    if n == 0:
        return []
    m = len(cost[0])
    if m == 0:
        return []
    transposed = False
    if n > m:
        cost = [[cost[i][j] for i in range(n)] for j in range(m)]
        n, m = m, n
        transposed = True
    INF = float("inf")
    u = [0.0] * (n + 1)
    v = [0.0] * (m + 1)
    p = [0] * (m + 1)
    way = [0] * (m + 1)
    for i in range(1, n + 1):
        p[0] = i
        j0 = 0
        minv = [INF] * (m + 1)
        used = [False] * (m + 1)
        while True:
            used[j0] = True
            i0 = p[j0]
            delta = INF
            j1 = -1
            for j in range(1, m + 1):
                if not used[j]:
                    cur = cost[i0 - 1][j - 1] - u[i0] - v[j]
                    if cur < minv[j]:
                        minv[j] = cur
                        way[j] = j0
                    if minv[j] < delta:
                        delta = minv[j]
                        j1 = j
            if j1 < 0:  # no hay columna libre alcanzable
                break
            for j in range(0, m + 1):
                if used[j]:
                    u[p[j]] += delta
                    v[j] -= delta
                else:
                    minv[j] -= delta
            j0 = j1
            if p[j0] == 0:
                break
        while j0 != 0:
            j1 = way[j0]
            p[j0] = p[j1]
            j0 = j1
    out = []
    for j in range(1, m + 1):
        if p[j] != 0:
            out.append((p[j] - 1, j - 1))
    if transposed:
        out = [(c, r) for (r, c) in out]
    return out


def hungarian_max(score: list[list[float]]) -> list[tuple[int, int]]:
    """Asignación bipartita de puntuación máxima."""
    if not score or not score[0]:
        return []
    cost = [[-s for s in row] for row in score]
    return hungarian_min(cost)


def assign_one_to_one_cost(cost: list[list[float]],
                           max_cost: float) -> list[tuple[int, int]]:
    """Emparejamiento uno-a-uno con puerta de rechazo (minimización).

    `cost[i][k]` es el coste de asignar la detección i al candidato k.
    Solo se aceptan pares con coste <= max_cost. Garantiza:
      - cada detección aparece como máximo una vez;
      - cada candidato aparece como máximo una vez;
      - el conjunto aceptado es el de coste total mínimo entre los
        emparejamientos que usan solo pares admisibles.
    """
    if not cost or not cost[0]:
        return []
    blocked = [[c if c <= max_cost else BIG for c in row] for row in cost]
    pairs = hungarian_min(blocked)
    return [(i, k) for (i, k) in pairs if cost[i][k] <= max_cost]


def assign_one_to_one_score(score: list[list[float]],
                            min_score: float) -> list[tuple[int, int]]:
    """Emparejamiento uno-a-uno con puerta de rechazo (maximización).

    `score[i][k]` es la puntuación de asignar la detección i al candidato
    k (p. ej. un posterior). Solo se aceptan pares con score >= min_score.
    """
    if not score or not score[0]:
        return []
    blocked = [[s if s >= min_score else -BIG for s in row] for row in score]
    pairs = hungarian_max(blocked)
    return [(i, k) for (i, k) in pairs if score[i][k] >= min_score]
