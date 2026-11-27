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
| **H1** | La capacidad funcional crece a lo largo del desarrollo mientras el coste total (parámetros, memoria, CPU) permanece acotado y no crece proporcionalmente. | Memoria estructurada + replay + predictor fijo. | Horas virtuales (0 → 100 h); arquitectura vs. baseline. | Puntuación de batería (0–100); parámetros; RSS; CPU-s por decisión; bytes de BD. | E5 (retención) + E9 (perfil) + E1/E2 (capacidad). | B1 reglas, B2 PPO-MLP, B4 memoria plana. | +30 % relativo en batería con crecimiento de parámetros ≤ 20 %, RSS ≤ 1 GB y CPU-s por decisión no creciente. | La mejora aparece solo si los parámetros crecen ≥ 100 %, o la puntuación se estanca, o el coste por decisión crece con la experiencia. |
| **H2** | Asignar cómputo de forma adaptativa obtiene más capacidad por recurso que ejecutar todo o que un presupuesto fijo. | C1: coste medido, knapsack exacto, UCB con atribución diferida. | Política de asignación: todo / fijo / adaptativo / oráculo. | Capacidad a p95 igualado; CPU-s por decisión; operaciones omitidas. | E4. | A todo, B fijo, D oráculo. | ≥ 10 % más capacidad que A y B a p95 igualado, o ≥ 15 % menos CPU con capacidad igual. | C ≤ B en capacidad/MU, o D no supera a B (no hay señal que explotar). |
| **H3** | Seleccionar experiencias por progreso de aprendizaje produce más capacidad por hora que novedad, sorpresa o azar. | C2: LP sobre pérdida, contracción, control de aleatorio. | Política de curiosidad: LP / novedad / sorpresa / azar / oráculo. | Affordances descubiertas por hora; capacidad T1–T4; coste. | E3 (+ E3b con estímulo ruidoso). | Novedad, sorpresa, azar. | ≥ 25 % más affordances por hora con coste ≤ 120 %. | LP ≤ novedad o azar, o persigue el estímulo ruidoso. |
| **H4** | La memoria estructurada con procedencia tipada mejora retención y resolución de contradicciones frente a memoria plana con replay. | M2 + M3: creencias con `OBS/TOLD/INF/HYP/CONTRA`, resolución explícita. | Memoria: plana (episodios) / estructurada / estructurada sin procedencia. | Retención a 24/72 h; exactitud en contradicciones; muestras hasta criterio; ECE. | E2 + E8 + E1. | B4 memoria plana; ablación sin procedencia. | +10 puntos de retención y ≥ 70 % de contradicciones resueltas; sin procedencia, peor o igual con más coste. | Sin procedencia se obtiene el mismo rendimiento con menos coste, o la retención no supera a B4. |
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
| Indeterminado (IC anchos) | el diseño no tuvo potencia | no concluir; repetir con n ≥ 34 o rediseñar |

Un fracaso de componente es un resultado publicable. No se redefine la métrica después de ver los datos.

---

## 5. Potencia y tamaño de muestra

Aproximación normal para prueba pareada bilateral, potencia 0,80, α = 0,05:
`n ≈ (1,96 + 0,8416)² / d_z² = 7,849 / d_z²` **[CALC]**.

| `d_z` | n requerido | Potencia con n = 5 | con n = 10 | con n = 34 |
|---:|---:|---|---|---|
| 1,3 | 5 | ≈ 0,80 | — | — |
| 0,9 | 10 | ≈ 0,45 | ≈ 0,80 | — |
| 0,5 | 32 | ≈ 0,10 | ≈ 0,28 | ≈ 0,82 |
| 0,3 | 88 | ≈ 0,06 | ≈ 0,08 | ≈ 0,20 |

Consecuencias:

- **MVP (5 semillas):** estudio **piloto exploratorio**. Produce estimaciones e intervalos; no produce decisiones por valor p. Se etiqueta como tal en todo informe.
- **Campaña confirmatoria (F7):** n = 34 por comparación principal, pre-registro, Holm-Bonferroni por familia.
- Un efecto del 10 % es detectable con n = 10 solo si `d_z ≈ 1`. Si la variabilidad es la del efecto (`d_z ≈ 0,5`), hacen falta 32–34.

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
