# Matriz canónica de hipótesis y experimentos

**NÉMESIS MCA** · Versión 1.0 · 2026-11-27
Esta tabla es la **única** definición válida de H1–H6. Cualquier otro documento que use estos identificadores se remite aquí.

---

## 1. Pregunta central

> ¿Puede una arquitectura cognitiva aprender progresivamente, mantener capacidades útiles y administrar sus recursos de modo que su coste no crezca proporcionalmente con todo lo que aprende?

H1 es la hipótesis que responde a esa pregunta. H2–H6 son los mecanismos que la harían posible. Si H1 cae, el proyecto cae aunque H2–H6 pasen.

---

## 2. Matriz

| ID | Hipótesis (una frase) | Mecanismo responsable | Variable independiente | Variable dependiente | Experimento | Baselines | Criterio de éxito | Criterio de falsación |
|---|---|---|---|---|---|---|---|---|
| **H1** | La capacidad funcional crece con la experiencia mientras el **coste activo por decisión** (parámetros, CPU, latencia, RSS) permanece acotado; el **almacenamiento** puede crecer de forma lineal, con un límite declarado y una política de compresión y retención. | Memoria estructurada + replay + predictor fijo. | Horas virtuales: **0 → 50 h en E5**, 100 h en la campaña confirmatoria (F5). | Puntuación de batería (0–100); parámetros; RSS; CPU por decisión; p95 de latencia; bytes de BD (caliente y frío, reportados aparte). | E5 + E9 + E1/E2. | B1 reglas, B2 PPO-MLP, B4 memoria plana. | +30 % relativo en batería con parámetros constantes (10.499), RSS ≤ 700 MB, CPU por decisión sin pendiente positiva (IC 95 % del cambio por 10 h < +10 %), p95 ≤ 120 ms y `nemo.db` en caliente ≤ 120 MB a 50 h. | La mejora aparece solo si los parámetros crecen ≥ 100 %; o la puntuación se estanca; o el coste activo por decisión crece con la experiencia; o el almacenamiento supera la política sin que la batería se conserve tras la compactación. |
| **H2** | Asignar cómputo de forma adaptativa obtiene más capacidad por recurso que ejecutar todo o que un presupuesto fijo. | C1: coste medido, knapsack exacto, UCB con atribución diferida. | Política de asignación: todo / fijo / adaptativo / oráculo. | Capacidad a p95 de pared igualado; CPU por decisión; operaciones omitidas. | E4. | A todo, B fijo, D oráculo. | **Regla única (R-06):** ≥ **10 puntos** absolutos de batería (escala 0–100) que A y B con p95 de pared igualado a 120 ms, **o** ≥ **25 % menos CPU por decisión** con capacidad no inferior en más de **5 puntos**. | C no alcanza ninguno de los dos umbrales frente a B, o D no supera a B (no hay señal que explotar). |
| **H3** | Seleccionar experiencias por progreso de aprendizaje produce más capacidad por hora que novedad, sorpresa o azar. | C2: LP sobre pérdida, contracción, control de aleatorio. | Política de curiosidad: LP / novedad / sorpresa / azar / oráculo. | Affordances descubiertas por hora; capacidad T1–T4; coste. | E3 (+ E3b con estímulo ruidoso). | Novedad, sorpresa, azar. | ≥ 25 % más affordances por hora con coste ≤ 120 %. | LP ≤ novedad o azar, o persigue el estímulo ruidoso. |
| **H4** | La **procedencia tipada** añade valor sobre estructurar la memoria: mejora retención y resolución de contradicciones frente al mismo esquema sin procedencia. | M2 + M3: creencias con `OBS/TOLD/INF/HYP/CONTRA`, resolución explícita. | Cuatro brazos con el mismo esquema y recuperación: plana / estructurada sin procedencia / estructurada con procedencia / procedencia permutada (E8). | Retención a 24/72 h; contradicciones resueltas; calibración; acciones basadas en `HYP`. | E2 + E8 + E1. | M-flat, M-struct-noprov, M-struct-scram. | ≥ 10 puntos de retención y ≥ 70 % de contradicciones resueltas **frente a M-struct-noprov**; M-struct-scram no supera a M-struct-noprov en más de 3 puntos. | Con procedencia se obtiene lo mismo que sin ella, o la mejora se explica por estructurar (M-struct-noprov ya la logra). |
| **H5** | La consolidación offline mejora la retención sin aumentar la CPU ni la latencia de vigilia. | C6: replay priorizado + esquemas MDL. | Consolidación: ninguna / replay en línea / sueño priorizado / sueño aleatorio. | Retención 24/72 h; esquemas útiles; CPU de vigilia; p95. | E7. | Sin sueño; sueño aleatorio. | +10 % retención o +15 % esquemas útiles, con CPU de vigilia no mayor. | Sin diferencia, o la mejora se explica solo por replay en línea, o aumenta la CPU de vigilia. |
| **H6** | Crear módulos solo cuando una mejora persistente paga sus restricciones de latencia y memoria produce capacidad que no se obtiene con memoria o replay. | C4: IC bootstrap, restricciones separadas, techo, reversión. | Crecimiento: sin / con compuerta / crecimiento indiscriminado. | Δcapacidad en evaluación independiente; latencia; RAM; nº de módulos. | E6 (**fuera del MVP**). | Sin crecimiento; memoria/replay extra; crecimiento sin compuerta. | ≥ 70 % de módulos con IC 95 % de Δ > 0; mejora ≥ 10 % sobre «sin crecimiento» y sobre «memoria/replay extra»; techo respetado. | Módulos con Δ no distinguible de 0, o mejora reproducible sin módulo, o crecimiento sin techo. |

---

## 3. Correspondencia con la numeración anterior

| Canónica | `PROJECT_CHARTER` v1 | Documento 5 v0.1 | Destino |
|---|---|---|---|
| H1 | H1 (computación adaptativa) + H2 (event-driven) | H1 (crecimiento sin crecimiento proporcional) | **H1 canónica**; la H2 del charter pasa a propiedad de diseño P-01 |
| H2 | H1 | H2 (metabolismo) | H2 canónica |
| H3 | H4 (curiosidad selectiva) | H3 (curiosidad por progreso) | H3 canónica |
| H4 | H3 (consolidación episódico→semántico) | H4 (memoria con procedencia) | H4 canónica |
| H5 | H6 (consolidación offline) | H5 (sueño) | H5 canónica |
| H6 | H5 (crecimiento modular) | H6 (crecimiento modular) | H6 canónica |

**Propiedad de diseño P-01 (ya no es hipótesis).** «Procesar solo cambios relevantes reduce cómputo.» El diseño es dirigido por eventos por construcción: no existe una condición de control sin eventos con la que compararlo, así que no es falsable como hipótesis separada. Se evalúa como parte del coste de H2 (operaciones omitidas y CPU por ciclo).

---

## 4. Regla de decisión del proyecto

| Resultado | Interpretación | Acción |
|---|---|---|
| H1 y ≥ 2 de H2–H6 | la tesis se sostiene en su forma actual | continuar a la campaña completa |
| H1 sí, H2–H6 no | el aprendizaje funciona; los mecanismos no aportan | reducir a «predictor + episodios + replay» |
| H1 no | la tesis central es falsa en este mundo | publicar el resultado negativo y cerrar la línea |
| Indeterminado (IC anchos) | el diseño no tuvo potencia | no concluir; repetir con n ≥ 34 para las primarias, n ≥ 45–49 si se corrigen las secundarias, o rediseñar |

Un fracaso de componente es un resultado publicable. No se redefine la métrica después de ver los datos.

---

## 5. Familias estadísticas, endpoints y potencia

### 5.1 Qué comparación pertenece a qué familia

La unidad de aleatorización es **la semilla**, no la ventana ni el episodio. Cada semilla produce un valor pareado por condición; el contraste es la diferencia dentro de la semilla. Ningún análisis agrega ventanas como si fueran réplicas independientes.

| Familia | Comparaciones | Corrección | Uso |
|---|---|---|---|
| **F-primaria (confirmatoria)** | **P1:** H1, NÉMESIS vs. B4 (memoria plana) a 50 h · **P2:** H2, C1 vs. B (presupuesto fijo) | **Secuencia fija:** P1 a α = 0,05 bilateral; P2 a α = 0,05 **solo si P1 se rechaza**. Sin multiplicador. | Decide la tesis central |
| **F-secundaria** | H3 (LP vs. novedad), H4 (con procedencia vs. sin ella), H5 (sueño vs. replay en línea), H6 (crecimiento con compuerta) | **Holm** dentro de la familia, α = 0,05 (4 comparaciones) | Apoyo mecanístico; **no** se usa para afirmar H1 |
| **F-ablación** | E11 y E12 (ensemble, replay, EWC, recuperación léxica vs. vectorial) | Sin corrección; exploratorias declaradas | Decisiones de ingeniería |

**Endpoints.** El endpoint primario es la **puntuación de batería T1–T3 (0–100)** al final del horizonte, con la regla de agregación pre-registrada (media de los tres últimos bloques de evaluación). Los endpoints secundarios son específicos y no se suman en un índice único para decidir: H3 = affordances descubiertas por hora; H4 = retención a 24/72 h y proporción de contradicciones resueltas; H5 = retención y CPU de vigilia; H6 = Δ de capacidad por módulo con IC. Reportar los secundarios no autoriza a reclamar la hipótesis central.

**Por qué una secuencia fija y no Holm sobre seis.** Con Holm sobre seis comparaciones el umbral más pequeño es α/6 = 0,0083 y la potencia cae; con una secuencia fija jerárquica se controla el error de tipo I de la familia sin repartir α entre hipótesis que no son confirmatorias. Es la única forma de que n = 34 signifique algo.

### 5.2 Cálculo [CALC]

Aproximación normal para prueba pareada bilateral: `n ≈ (z_{1−α/2} + z_{1−β})² / d_z²`.

| `d_z` | n (α = 0,05) | Potencia con n = 5 | con n = 10 | con n = 34 |
|---:|---:|---|---|---|
| 1,3 | 5 | 0,83 | ≈ 1,00 | ≈ 1,00 |
| 0,9 | 10 | 0,52 | 0,81 | ≈ 1,00 |
| 0,5 | 32 | 0,20 | 0,35 | 0,83 |
| 0,3 | 88 | 0,10 | 0,16 | 0,42 |

La tabla anterior de este documento subestimaba la potencia en los efectos pequeños (daba 0,10 con n = 5 y d_z = 0,5; el valor correcto es 0,20). La conclusión no cambia —el piloto no puede decidir— pero la cifra se corrige. **[CALC]**

**Coste de la corrección de multiplicidad.** Con α corregido, el tamaño necesario crece:

| `d_z` | n con α/4 = 0,0125 (familia de 4) | n con α/6 = 0,0083 (familia de 6) | Potencia con n = 34, α/4 | con n = 34, α/6 |
|---:|---:|---:|---:|---:|
| 0,9 | 14 | 15 | ≈ 1,00 | ≈ 1,00 |
| 0,5 | 45 | 49 | 0,66 | 0,61 |
| 0,3 | 124 | 135 | 0,36 | 0,32 |

### 5.3 Qué justifica y qué no justifica n = 34

- **Justifica** las dos comparaciones primarias en secuencia fija a α = 0,05: potencia 0,83 para `d_z = 0,5`.
- **No justifica** afirmar 0,80 de potencia después de Holm sobre seis hipótesis: con n = 34 y α/6 la potencia es ≈ 0,61. Para 0,80 con α/6 y `d_z = 0,5` hacen falta **n ≈ 49**; con α/4, **n ≈ 45**.
- Por tanto: n = 34 se conserva como **hipótesis de planificación de las comparaciones primarias**. Las secundarias se reportan como secundarias y, si el propietario quiere convertirlas en confirmatorias, la campaña debe dimensionarse a 45 (familia de cuatro) o 49 (familia de seis). **La cifra no se infla para conservar la potencia: se declara la potencia real.**

### 5.4 El piloto de cinco semillas: qué efecto mínimo detecta

Con n = 5, α = 0,05 bilateral:

| Cantidad | Valor |
|---|---|
| Efecto mínimo detectable con potencia 0,80 | `d_z ≈ 1,25` |
| Efecto con potencia 0,50 | `d_z ≈ 0,88` |
| Semiancho del IC 95 % de la diferencia, en unidades `d_z` | ≈ 1,24 |

Consecuencia: el piloto solo distingue «efecto enorme» de «no hay efecto enorme». Se reporta como **estimación exploratoria** con su intervalo; **nunca** como resultado confirmatorio, y un intervalo estrecho por casualidad no lo convierte en confirmatorio.

### 5.5 Apareamiento de semillas y fallos técnicos

1. **Misma semilla en todos los brazos.** `world_seed`, layout de objetos, horario y `rng` de error de los NPC, orden de tareas y orden de los ítems de evaluación. La semilla es el bloque; el brazo es el tratamiento.
2. **Análisis principal predefinido:** t pareada sobre las diferencias por semilla. **Sensibilidad predefinida:** Wilcoxon de rangos con signo y bootstrap de 10.000 remuestreos. La normalidad de las diferencias se reporta como descriptiva y **no** se usa para elegir la prueba después de ver los datos.
3. **Fallos técnicos:** una corrida se excluye solo si (a) se interrumpe antes del 10 % del horizonte, (b) el manifiesto (`build_hash`, `world_hash`, `config_hash`) no coincide con el pre-registrado, (c) la calibración deriva más del 20 %, o (d) se descartan más del 1 % de ciclos por `obs/2` inválido. La regla es independiente del resultado.
4. **Sustitución:** las semillas de reemplazo se extraen en el orden de una lista pre-generada; se reporta cuántas se usaron y por qué. Se incluye un análisis de sensibilidad con todas las corridas, incluidas las fallidas, cuando existan datos parciales.
5. **Prohibido:** contar ventanas, episodios o repeticiones de una misma ejecución como semillas independientes para aumentar n.

---

## 6. Variables

| Tipo | Variable | Medición |
|---|---|---|
| Independiente principal | arquitectura / política | brazos de §2 |
| Dependiente (aprendizaje) | puntuación de batería; muestras hasta criterio | 0–100; exposiciones |
| Dependiente (memoria) | retención 24/72 h; ECE | %; índice |
| Dependiente (eficiencia) | CPU-s/decisión; RSS pico; p95; bytes de BD | instrumentos |
| Dependiente (crecimiento) | parámetros; módulos; Δ por módulo | conteo; evaluación |
| Control | semilla, versión del mundo, build, orden de tareas, hardware | manifiesto |

**Regla:** ninguna comparación entre ejecuciones con distinto `world_hash`, `build_hash` o semilla sin declararlo.

---

## 7. Lo que la matriz no permite

- Usar H1 para hablar de metabolismo (eso es H2).
- Presentar H3 como validada por evidencia en robots (eso es evidencia externa, no de este sistema).
- Reclamar H6 como contribución sin E6 ejecutado.
- Cambiar un umbral después de ver resultados sin registrar ambas versiones.
- Reclamar H4 comparando solo con memoria plana: eso mide estructura, no procedencia.
- Convertir un resultado del piloto en confirmatorio reutilizando sus datos.
- Llamar «epistémica» a la incertidumbre del MVP: no se descompone (ver `COGNITIVE_SYSTEMS` §4.2).
