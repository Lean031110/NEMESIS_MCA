# Validación independiente de H2, de la Alternativa B y de la inferencia de la traza

Documento de evidencia de la revisión de 2026-12-01. Registra **qué se reconstruyó, con qué ruta
independiente, qué se reprodujo y qué queda abierto**. No sustituye a `OMEGA2_STATISTICAL_VALIDITY`
(estadística publicada) ni a `OMEGA3_REPRODUCIBILITY` (evidencia de ejecuciones).

Instrumentos: `reference_checks/h1_procedures.py` (procedimientos de H1) y `reference_checks/h2_rule.py`
(regla de H2). Ninguno importa `omega_sim.py`; el generador es `random` de la biblioteca estándar con
Box–Muller explícito y Cholesky 2×2, y la cola t sale de `reference_math.t_sf_by_quadrature` (integración
numérica de la densidad escrita desde `math.lgamma`). No se usa `numpy.random.Generator` ni
`scipy.stats.t`.

---

## 1. H1 — Alternativa B frente a Alternativa A

**Qué son.** A es el IUT unilateral con α = 0,05 por componente; B es «el límite inferior de un IC
bilateral del 95 % supera el margen», que es el mismo contraste con α = 0,025 por componente porque
`t_{0,975; n−1}` es el cuantil unilateral del 97,5 %. D-26 adoptó **A**; B se audita como comparación
metodológica, no como alternativa de rescate.

**Equivalencia estructural.** `lower_95(μ) > margen ⇔ p_unilateral ≤ 0,025`: comprobado muestra a
muestra (`worst_ci_equivalence`), con cero discrepancias en 360 muestras de 41 semillas y márgenes
{0; 0,30; 0,5}. Las dos reglas son el mismo test, no dos afirmaciones distintas.

**Reproducción de la tabla publicada** (`results/omega2_results.json`, 20 000 réplicas) con 2 000
réplicas independientes:

| Caso | n | ρ | publicado | independiente | dif. / tolerancia (4 EE combinados) |
|---|---:|---:|---:|---:|---:|
| A | 41 | 0,0 | 0,8760 | 0,8710 | 0,16 |
| A | 41 | 0,5 | 0,8843 | 0,8910 | 0,23 |
| A | 41 | 0,9 | 0,9090 | 0,9125 | 0,13 |
| B | 41 | 0,0 | 0,7665 | 0,7770 | 0,27 |
| B | 41 | 0,5 | 0,7977 | 0,7980 | 0,01 |
| B | 41 | 0,9 | 0,8443 | 0,8405 | 0,11 |
| A, δ_VD = 0,35 | 41 | 0,0 | 0,6586 | 0,6620 | 0,08 |
| A, δ_VD = 0,35 | 41 | 0,5 | 0,6926 | 0,6955 | 0,07 |
| A, δ_VD = 0,35 | 41 | 0,9 | 0,7106 | 0,7225 | 0,29 |

Ninguna celda supera su tolerancia. La conclusión «B es válida, más conservadora y menos potente» es
**aritméticamente correcta** bajo el modelo de planificación declarado. El modelo —`(CR, VD)` normal
bivariante con `SD_CR = 0,30`, `SD_VD = 20`— sigue siendo un **supuesto**: `REF-DIST-CR` no se mueve.

**Nivel.** Con ambas medias exactamente en su margen, la conjunción rechaza con probabilidad ≈ 0
(el producto de dos colas), muy por debajo de α = 0,05 y de 0,025: el procedimiento es conservador
respecto de su propia nula, en ambas variantes.

**Hallazgo: los mínimos publicados no son resolubles a un entero.** Al medir `n−1` y `n` con el
generador independiente:

| Procedimiento | ρ | mínimo publicado | potencia(n−1) | potencia(n) | ¿resuelto? |
|---|---:|---:|---:|---:|---|
| A | 0,0 | 36 | 0,799 | 0,816 | no (rango 35–36) |
| A | 0,5 | 33 | 0,793 | 0,797 | no (rango 32–33) |
| B | 0,0 | 44 | 0,798 | 0,807 | no (rango 43–44) |
| B | 0,9 | 37 | 0,793 | 0,795 | no (rango 36–37) |

La curva es casi plana en 0,80: un tamaño y su vecino son estadísticamente indistinguibles incluso con
20 000 réplicas. Además, `HYPOTHESIS_MATRIX` §2.3 publica 34 y 35 para A con ρ = 0,5 y ρ = 0 (los
resultados registran 33 y 36): la tabla del documento y la simulación no coinciden en esos dos valores.
Se declara el **rango**, no un entero. `REF-H1-MIN-RES` recoge la comprobación.

---

## 2. H2 — reconstrucción de la regla y auditoría de su nivel

**Regla, tal como está escrita** (`HYPOTHESIS_MATRIX` §2, fila H2; `ARCHITECTURE` §5.8):

    G1: p95_C ≤ 120 ms, p99_C ≤ 250 ms, p95_C ≤ p95_B + 10 ms
    G2: RSS_C ≤ 700 MB, RSS_C ≤ 1,10 · RSS_B
    S1: capacidad_C ≥ capacidad_B + 10  y  CPU_C ≤ 1,05 · CPU_B
    S2: CPU_C ≤ 0,75 · CPU_B             y  capacidad_C ≥ capacidad_B − 5
    decisión: G1 ∧ G2 ∧ (S1 ∨ S2)

`h2_rule.decide` reproduce exactamente esa expresión y las pruebas cubren el caso que pasa por G1∧G2∧S1,
el que pasa por G1∧G2∧S2, el que falla las puertas y el que no cumple ninguna ruta.

**Multiplicidad de la unión.** S1 y S2 son dos **rutas de éxito**, no dos condiciones de una
intersección. Con α por ruta y rutas independientes, `P(S1 ∪ S2) = 1 − (1 − α)² = 0,0975`, no 0,05; con
α/2 por ruta, `≈ 0,0494` y la cota de unión garantiza ≤ α. La simulación lo confirma (0,0976 y 0,0496 en
20 000 réplicas) y la aritmética es la que manda: el reparto α/2 que la documentación propone es
**necesario**, no conservadurismo opcional.

**Nivel en el margen.** Con la media de cada ruta exactamente en su umbral (capacidad +10 y CPU +5 % para
S1; CPU −25 % y capacidad −5 para S2), la tasa de rechazo medida es 0 en 1 200 campañas de 41 semillas,
frente a un máximo permitido de 0,025 por ruta. Es un IUT dentro de cada ruta: no se reparte α entre sus
dos componentes.

**Un nulo inútil, y por qué se documenta.** Simular «C igual a B» da rechazo 0 por construcción: ninguna
ruta puede pasar. Ese cero no es evidencia de nada, y por eso la prueba de nivel se hace en el margen.

**Potencia: no se puede declarar.** La distribución conjunta de capacidad, CPU, latencia y RSS del sistema
real **no está documentada ni medida**. Lo único publicable es una sensibilidad declarada como escenario,
con `SD` entre semillas elegidas por el auditor:

| SD de `capacidad_C − capacidad_B` | ganancia +12 | +15 | +20 |
|---:|---:|---:|---:|
| 4 puntos | 0,813 | 0,860 | 0,893 |
| 8 puntos | 0,340 | 0,880 | 0,893 |
| 12 puntos | 0,153 | 0,640 | 0,853 |
| 20 puntos | 0,087 | 0,327 | 0,793 |

Lectura honesta: con una dispersión entre semillas de 12 puntos, una ganancia real de 12 puntos deja la
regla en ~0,15 de potencia a n = 41; haría falta una ganancia de ~20 puntos o una dispersión de ~4 para
acercarse a 0,80. **Esto no es una propiedad de NÉMESIS**: es el comportamiento de la regla bajo un
escenario. `REF-H2-POWER` queda **PENDIENTE**.

**Secuencia H1 → H2.** H2 solo se ejecuta si H1 pasó. La probabilidad conjunta es
`P(H1 pasa) · P(H2 pasa | H1 pasó)`; la primera viene del modelo de planificación (0,871–0,910 a n = 41),
la segunda no tiene evidencia. `h1_sequence` devuelve `overall: null` cuando falta el condicional, en
lugar de inventarlo. Ninguna cifra de potencia conjunta se publica.

---

## 3. Traza de mínimos: qué significa cada mínimo y qué hace el muestreo adaptativo

Tres cantidades distintas, ahora separadas en `engine_min.minima`:

| Campo | Qué es | Qué NO es |
|---|---|---|
| `point` | primer tamaño cuya potencia estimada alcanza 0,80 | no lleva incertidumbre |
| `wilson_base` | primer tamaño cuya **cota inferior Wilson individual** alcanza 0,80, al número base de réplicas | no es una afirmación simultánea sobre la curva |
| `simultaneous` | primer tamaño cuya cota inferior alcanza 0,80 con una **banda de Bonferroni** (α/m sobre los m tamaños) | es conservador, y puede ser `null` |

Duplicar réplicas mientras el intervalo Wilson individual contiene el objetivo es una regla de
**precisión**, no un procedimiento secuencial con cobertura nominal: inspeccionar muchos intervalos y
quedarse con el primero que cruza no da una garantía del 95 % sobre la curva. Por eso el mínimo de cota
individual se compara **al mismo número de réplicas** que el motor, el valor con réplicas duplicadas se
publica aparte, y la banda simultánea se reporta como tercera cantidad. En la traza comprometida:

| Búsqueda | punto | Wilson individual (base) | banda simultánea |
|---|---:|---:|---:|
| `fb_minn/rho0.0` | 35 | 36 | 36 |
| `fb_minn/rho0.5` | 34 | 34 | 35 |
| `minn/F_A_abs_vd` | 126 | 129 | 130 |
| `minn/F_B_rel_vd` | 34 | 34 | 35 |
| `minn/F_C_all3` | 126 | 128 | 130 |

La banda simultánea cuesta uno o dos tamaños: es el precio de poder decir «con confianza del 95 % **en
toda la curva**», no en un punto elegido después de mirarla. `REF-ENGINE-MIN` sigue apoyado en la traza
completa; ninguna cifra de la traza cambió.

## 4. Fusión de shards: metadatos, no solo cobertura

`engine_min.merge` ahora **rechaza**: índices duplicados o fuera de `0..count−1`, recuento de shards
distinto del esperado (8), shards con semilla, réplicas base, réplicas máximas, objetivo, regla de
comparación, ruta o intervalo distintos, un tamaño en dos shards, y un tamaño declarado que falte tras la
fusión. Antes solo se detectaba lo último, y solo en el paso de `coverage`.

El workflow dejó de aceptar un número de shards por `workflow_dispatch` mientras la matriz estaba fija en
ocho: una ejecución con otro número producía slices que no teselaban el rango. Ahora hay ocho shards
fijos y el merge exige `--expected-shards 8`.

## 5. Estado

| Referencia | Estado | Motivo |
|---|---|---|
| `REF-H1-ALT-B` | **contrastada** | tabla publicada reproducida en 9 celdas; equivalencia CI ↔ α = 0,025 comprobada |
| `REF-H1-MIN-RES` | **contrastada (negativa)** | los mínimos publicados son rangos de dos tamaños, no enteros |
| `REF-H2-RULE` | **contrastada** | regla, reparto α/2 y nivel en el margen |
| `REF-H2-POWER` | **PENDIENTE** | no hay distribución conjunta documentada ni campaña de H2 |
| `REF-DIST-CR` | **PENDIENTE** | sigue bloqueada por datos reales (`REAL_DATA_PROTOCOL.md`) |

Nada de esto declara validado el sistema: valida **aritmética de procedimientos** bajo modelos
declarados. La distancia entre un modelo declarado y el sistema real es exactamente lo que `REF-DIST-CR`
y `REF-H2-POWER` siguen midiendo como pendiente.

## 9. Entradas de H2: lo que ahora se rechaza antes de contrastar

`h2_rule.validate_arm` comprueba, antes de cualquier estadístico, que las series estén emparejadas
(misma longitud, ≥ 2 observaciones), que todos los valores sean finitos, que los denominadores de razón
(`rss_b`, `cpu_b`) sean estrictamente positivos y, cuando el registro incluye semillas, que C y B tengan
las mismas semillas, sin duplicados y en el mismo orden. El motivo es concreto: `zip()` trunca a la serie
más corta, de modo que un desajuste de una observación entraba como una campaña más pequeña sin decirlo.
Ningún margen ni la regla `G1 ∧ G2 ∧ (S1 ∨ S2)` cambian: validar la entrada no es reinterpretar la
hipótesis. Las 11 pruebas de `H2InputValidation` cubren longitudes incompatibles, series ausentes, una
sola observación, `NaN`, `inf`, denominador cero, semillas duplicadas, incompletas y desalineadas.

## 10. Alcance de Fieller (sin cambio de decisión)

Fieller **no** es necesario para el estimando primario de H1: D-23 fija `E[CR]` (media de razones
individuales) y ese contraste no lo requiere. Solo sería pertinente para el estimando **secundario** de
razón de medias, que no decide y cuyo intervalo (Fieller, delta o bootstrap) tendría que declarar su
condición de no acotación. No se implementa aquí y no se amplía su alcance sin una decisión del
propietario.
