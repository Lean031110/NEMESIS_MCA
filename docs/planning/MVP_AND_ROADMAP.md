# MVP y hoja de ruta

**NÉMESIS MCA — D7** · Versión 1.0 (corregida) · 2026-11-27
MVP: **NÉMESIS-MVP-1 «El Patio»**. Fase: diseño; nada de esto está implementado.

---

## 1. La pregunta que el MVP debe responder

> ¿Un agente con un núcleo neuronal fijo de 10.499 parámetros (predictor 7.731 + encoder 2.768) mejora de forma medible en denominación, recuperación episódica y predicción a lo largo de 10 horas virtuales, y esa mejora depende de la memoria estructurada y de la asignación de cómputo?

Si la respuesta es **no**, no tiene sentido construir el mundo completo. Si es **sí**, hay base para la campaña de 100 h.

**Lo que el MVP no puede responder:** si la arquitectura «entiende», si el crecimiento modular funciona, si el sueño aporta, si hay composicionalidad. Nada de eso está en su alcance.

---

## 2. Alcance

### 2.1 Incluido

| Elemento | Detalle |
|---|---|
| Mundo | cocina + salón (6×6 tiles cada una) + patio; 14 objetos de 10 tipos |
| Personajes | madre (fiabilidad 0,80), hermano (0,55), protagonista |
| Tiempo | ciclo día/noche simplificado; escala única de `VIRTUAL_WORLD` §2.2: a 1×, 1 h virtual = 3.600 s reales; a 60×, 60 s (día virtual = 24 min a 60×, 24 h a 1×) |
| Acciones | 8: `move_to`, `look_at`, `take`, `drop`, `use`, `greet`, `ask`, `wait` |
| Percepción | `obs/2`; FOV 120°, radio 6, audición 4, oclusión |
| Memoria | trabajo (7 slots), episódica (SQLite append-only), semántica (creencias con procedencia), habilidades (tabla de 8) |
| Predictor | 1 × GRU-32, 7.731 parámetros + encoder 2.768 = **10.499 neuronales**; sin autoencoder de novedad |
| Metabolismo | C1 con knapsack exacto y UCB tabular; 6 operaciones |
| Curiosidad | VoI por celda (tipo inducido × acción) |
| Evaluación | T1, T2, T3; proceso separado |
| Persistencia | SQLite + `world.save` + manifiesto |
| Medición | CPU, RSS, latencia, bytes de BD |

### 2.2 Excluido, y por qué

| Excluido | Motivo |
|---|---|
| Crecimiento modular (C4) | sin señal antes de ~100 h; se mide en E6 |
| Sueño/consolidación (C6) | replay en línea basta para el MVP; E7 después |
| Planificador con rollouts (C3) | dos habitaciones no requieren secuencias > 2 |
| Introspección (C5) | sin monitores con señal en 10 h |
| Escuela, tienda, parque, clima, animales | contenido, no mecanismo |
| Habla libre | no evaluable y desvía |
| DSL completo | el MVP no mide composicionalidad |
| Embeddings | FTS5 + índices bastan; E12 lo comprueba |
| Ensemble | 4× coste; ablación E11 |
| Multijugador, audio, nube | fuera de alcance |

**Criterio de recorte:** si un elemento no cambia la respuesta del §1, está fuera. Aplicado sin excepciones.

---

## 3. Calendario: 240 horas

**Corrección (AUD-11).** La v0.1 declaraba 6 semanas. Con 20 h/semana eso son 120 h, insuficiente para los ocho componentes. El cálculo ascendente da 240 h. A jornada completa (40 h/semana) son 6 semanas; a tiempo parcial (20 h/semana), **12 semanas**. Se adopta 12 como referencia y se prohíbe presentar 6 como equivalente a tiempo parcial.

| Etapa | Semanas equiv. (20 h/sem) | Horas | Entregable | Verificación |
|---|---:|---:|---|---|
| P0 Protocolo y esqueleto | 0,8 | 16 | puente TCP, validación de esquema, manifiesto, medidor | test de conexión y de `obs/2` inválido |
| P1 Mundo mínimo | 2,0 | 40 | 3 zonas, 14 objetos, 3 NPC, percepción, determinismo por rejilla | 2.000 ticks virtuales sin desincronización; hash reproducible |
| P2 Adaptador y contrato | 1,0 | 20 | `S1`, `PerceptFrame` 24-d, T-identidad | 6/6 pares idénticos |
| P3 Memoria episódica | 1,4 | 28 | `M2`, ciclo de vida, FTS5, recuperación | 40 episodios en 30 min virtuales; consulta p95 < 50 ms |
| P4 Predictor | 1,4 | 28 | `P1`, entrenamiento por lotes, sorpresa, cuantiles | error < baseline de frecuencia en 70 % de ventanas |
| P5 Semántica y habilidades | 1,4 | 28 | `M3` con procedencia, `M4` tabla, T1/T2 | T1 ≥ 60 % en piloto |
| P6 Metabolismo y curiosidad | 1,6 | 32 | `C1`, `C2`, `budget_log` | coste estimado/real dentro de ±40 %; A6/A7 medidos |
| P7 Arnés y campaña | 1,6 | 32 | 5 condiciones × 5 semillas, T1–T3, informes, `reproduce.sh` | 25 corridas sin intervención |
| P8 Análisis y cierre | 0,8 | 16 | tabla de resultados, informe, demo de 5 min | todas las semillas reportadas |
| **Total** | **12,0** | **240** | | |

**Corrección del calendario (R-10).** Las semanas de la etapa sumaban 13 mientras el total declaraba 12: la columna anterior redondeaba cada etapa hacia arriba y después no cuadraba con `240 h / 20 h`. Ahora las semanas son **horas divididas por 20** (0,8 + 2,0 + 1,0 + 1,4 + 1,4 + 1,4 + 1,6 + 1,6 + 0,8 = 12,0). No hay solapamiento que justificar: **el trabajo es de una sola persona y es secuencial**; se retira la frase «P5 y P6 pueden solaparse con P4» porque presuponía paralelismo. Los hitos caen a mitad de semana, así que el calendario se compromete **en horas**; la cifra en semanas es una media, no una promesa de fecha.

Ruta crítica: P0 → P1 → P2 → P3 → P4 → P7 → P8. P5 y P6 se ejecutan **después** de P4, en serie.

### 3.1 Qué se construye primero y por qué

1. **Medidor y manifiesto** antes que el mundo: sin medición, el resto no es interpretable (lección de la v0.1).
2. **Percepción y T-identidad** antes que cualquier aprendizaje: una fuga invalida todo.
3. **Memoria episódica** antes que semántica: la semántica se induce de episodios.
4. **Predictor** antes que metabolismo: el metabolismo necesita una señal de valor que provenga de algo.
5. **Metabolismo y curiosidad** al final: son las hipótesis que se prueban, no los cimientos.

### 3.2 Pruebas bloqueantes

| Prueba | Cuándo | Si falla |
|---|---|---|
| T-identidad (6 pares) | P2 | no se avanza; se corrige el contrato |
| T-espía (límite superior del IC del AUC ≤ 0,55, tres modelos) | P2 | no se avanza |
| Fuga por reloj (`t_obs`) | P2 | no se avanza |
| Determinismo (mismo hash) | P1 | no se avanza |
| Presupuesto de CPU (media ≤ 40 ms) y latencia (p95 ≤ 120 ms) | P4 | se recorta alcance |
| Reproducibilidad (misma semilla ⇒ misma traza) | P7 | la campaña no cuenta |

---

## 4. Criterios de aceptación

| ID | Criterio | Umbral | Si falla |
|---|---|---|---|
| A1 | T1 supera a B1 | ≥ 70 % vs. ≤ 40 % | revisar percepción/grounding |
| A2 | T1 con pocas exposiciones | ≤ 20 por objeto | revisar codificador |
| A3 | T2 exactitud | ≥ 55 % | revisar M2/recuperación |
| A4 | T3 supera baseline de frecuencia | +15 puntos top-3 | revisar P1 |
| A5 | M1 > M2 en T2 (semántica vs. solo episodios) | ≥ 10 puntos | la semántica no aporta: eliminarla |
| A6 | M1 > M3 (adaptativo vs. presupuesto fijo) | **Criterio de `HYPOTHESIS_MATRIX` §5.10, juzgado por cotas de IC, no por medias:** G1a `p95 ≤ 120 ms`, G1b `p95 − p95_M3 ≤ 10 ms`, G1c `p99 ≤ 250 ms`, G2a `RSS ≤ 700 MB`, G2b `RSS/RSS_M3 ≤ 1,10`, y **o** S1 (S1a `+10 puntos` **y** S1b `CPU/CPU_M3 ≤ 1,05`) **o** S2 (S2a `CPU/CPU_M3 ≤ 0,75` **y** S2b `≥ −5 puntos`), con 2,5 % por ruta. La CPU decisiva es la del **horizonte virtual fijo**; la amortizada por decisión se reporta al lado | el metabolismo no aporta: eliminarlo |
| A7 | M1 > M4 (VoI vs. curiosidad aleatoria) | ≥ 10 puntos en T1+T3 | la curiosidad por VoI no aporta |
| A8 | RAM pico (cerebro) | ≤ 700 MB | recortar |
| A9a | CPU por ciclo | media ≤ 40 ms; p95 ≤ 60 ms | optimizar o recortar |
| A9b | Latencia de pared por ciclo | p95 ≤ 120 ms; p99 ≤ 250 ms | optimizar o recortar |
| A10a | T-identidad | 6/6 pares byte-idénticos | **bloqueante** |
| A10b | T-espía | **límite superior del IC 95 % del AUC ≤ 0,55** en todas las variables ocultas y en los **tres** modelos (logística, árbol, boosting), con el modelo elegido en calibración y el AUC medido en episodios de prueba no usados para elegir | **bloqueante** |
| A10c | T-permutación | en **P-verdad** la exactitud no supera 1/10 + 0,10; en **P-texto** la exactitud **cae** al azar; en **P-ambos**, igual que en P-texto | **bloqueante** |
| A11 | Reproducibilidad | misma semilla ⇒ mismo hash de traza | **bloqueante** |

**Cambios respecto a la v0.1:**

- A6 ya no se mide en «capacidad/MU» (autorreferente) sino con la regla conjunta de `ARCHITECTURE` §5.8: capacidad, CPU amortizada, p95/p99 y RSS, todas reportadas (AUD-27, F3-01).
- A10 se desdobla en tres pruebas; el AUC solo era insuficiente (AUD-25).
- Se añade el techo de parámetros al presupuesto (30 k), no como criterio de aceptación separado.
- **A5, A6 y A7 siguen siendo los criterios que deciden.** Si los tres fallan, la conclusión es que la hipótesis no se sostiene en su forma actual.

Los umbrales se congelan antes de la campaña. Cambiarlos reinicia la campaña y se documenta.

---

## 5. Condiciones y campaña

| Condición | Descripción |
|---|---|
| M1 | MVP completo |
| M2 | sin memoria semántica (solo episodios + replay) |
| M3 | metabolismo fijo (sin bandit) |
| M4 | curiosidad aleatoria |
| B1 | agente de reglas (tabla) |

5 condiciones × 5 semillas = 25 corridas de 10 h virtuales. La campaña confirmatoria posterior usa **41 semillas** para las dos primarias (potencia conjunta 0,871–0,910, `HYPOTHESIS_MATRIX` §5.9) y ≈ 53 si las secundarias se confirman (54–55 con ρ = 0). A 60×, 10 h virtuales son 10 min de pared nominales; con entrenamiento por lotes y arranque, **[EST]** 15–20 min por corrida ≈ **6–8 h** en total. El tiempo real medido sustituye esta estimación en E9.

**Correspondencia con los brazos experimentales (F3-15).** Las cinco condiciones no son cinco brazos nuevos: M1 = brazo C de E4 = M-struct-prov de E8; M2 = M-flat; M3 = brazo B de E4; M4 = C con curiosidad aleatoria; B1 = agente de reglas. El brazo A de E4 (ejecutar todo) es B3, que **no** está entre las cinco condiciones del MVP y requiere 5 corridas adicionales si se quiere A en el piloto; el oráculo D no consume corridas. La matriz completa está en `EXPERIMENT_PLAN` §3.3. **E4 a 30 h y E8 con sus cuatro brazos pertenecen a F5**, no a esta campaña de 10 h.

**Estas 25 corridas son un piloto exploratorio.** No producen valores p decisorios: con n = 5, t no central, el efecto mínimo detectable es **`d_z ≈ 1,68`** (potencia 0,80) y la potencia para `d_z = 0,5` es 0,141; el IC 95 % de la diferencia tiene un semiancho de ≈ 1,24 `d_z`. Producen `SD_diff`, estimaciones, intervalos y detección de fallos graves. La confirmación requiere **n = 41** para las dos condiciones conjuntas de H1 en la campaña F5 (`HYPOTHESIS_MATRIX` §5.9): con el IUT unilateral adoptado da **0,871–0,910**; a n = 34 queda en 0,781–0,858 y su intervalo inferior no alcanza 0,80 en el peor caso de correlación, y con la alternativa del IC bilateral ni siquiera 41 llega a 0,80 con ρ_c = 0. **H2 se mide a las 30 h dentro de esas mismas 41 corridas** (`EXPERIMENT_PLAN` §3.3): una campaña, dos horizontes, n = 41 en las dos pruebas y ninguna semilla contada dos veces.

---

## 6. Presupuesto del MVP

| Recurso | Límite | Medición |
|---|---|---|
| Parámetros | ≤ 30.000 (calculado **10.499**: predictor 7.731 + encoder 2.768) | `sum(p.numel())` al inicio |
| RAM pico (cerebro) | ≤ 700 MB | RSS cada 100 ms |
| CPU media | ≤ 35 % de un núcleo | `psutil` |
| CPU por ciclo | media ≤ 40 ms; p95 ≤ 60 ms | `process_time_ns` |
| Latencia p95 de pared | ≤ 120 ms (p99 ≤ 250 ms) | `perf_counter_ns` |
| `nemo.db` tras 10 h | ≤ 40 MB (proyección 1,4 MB de página) | `page_count`, `freelist_count` y tamaño real del archivo, por separado |
| Tiempo real por 10 h virtuales | ≤ 25 min | reloj |
| Coste monetario | 0 € | — |

Si se incumple, se recorta alcance (menos objetos, menos NPC), **no** se relajan los umbrales.

---

## 7. Decisiones que el MVP deja abiertas

| Decisión | Se resuelve en |
|---|---|
| Valor exacto de `MU` por operación | E9 |
| Fracción de replay (30 % inicial) | E11 |
| Necesidad de embeddings | E12 |
| Necesidad de EWC | E11 |
| `M_max` y `δ_min` de crecimiento | E6 |
| Si el sueño aporta | E7 |

Ninguna de estas bloquea el MVP; todas están declaradas para que no se conviertan en supuestos silenciosos.

---

## 8. Hoja de ruta posterior (si el MVP pasa)

| Fase | Semanas-persona [EST] | Contenido | Puerta |
|---|---:|---|---|
| F1 | 6 | consolidación/sueño, E7 | ¿aporta retención? |
| F2 | 6 | crecimiento modular, E6 | ¿algún módulo paga su coste? |
| F3 | 6 | planificador, introspección | ¿mejora decisiones? |
| F4 | 8 | mundo de referencia completo | ¿generaliza? |
| F5 | 10 | campaña confirmatoria **n = 41** para H1/H2 en secuencia fija, 100 h virtuales; E4 a 30 h y E8 completo; informe | ¿H1 se sostiene? |
| **Total F1–F5** | **36** | | |

**Suma única (F3-16, aritmética corregida en F4-21).** `MVP 12 + F1–F5 36 = 48 semanas-persona` a 20 h/semana, es decir, **240 h** el MVP y **720 h** el resto (12 × 20 = 240; 36 × 20 = 720). La versión anterior escribía «2.400 h el MVP», que es un factor 10 de más y contradecía las 240 h de §3. Las 48 son la cifra del programa; no hay una segunda suma.

La versión anterior decía «48–58». El extremo superior salía de **contar F5 dos veces**: sus 10 semanas ya están dentro de las 36 de la tabla y se volvían a sumar como si fueran una campaña aparte. No faltaba trabajo ni sobraba: era un error de suma. Se retira el rango y se publica la suma desglosada, con lo que queda incluido y lo que no:

| Incluido en las 48 | No incluido |
|---|---|
| MVP (240 h), F1 consolidación, F2 crecimiento, F3 planificador e introspección, F4 mundo completo, F5 confirmatoria de 100 h | campaña de patentes y verificación de los 33 DOI; conversión de las secundarias en confirmatorias (**≈ 53** semillas, +6 a +8 semanas [EST]); redacción de artículos; reserva de contingencia |

Si el propietario quiere una reserva, se declara **aparte** (por ejemplo +20 % = 58) y se etiqueta como reserva, no como trabajo. **No se reduce el calendario para que cuadre**: los 36 de F1–F5 y los 12 del MVP siguen intactos; lo que desaparece es la duplicación.

---

## 9. Riesgos del MVP

| Riesgo | Señal temprana | Mitigación |
|---|---|---|
| El mundo es tan pequeño que todo se memoriza | T1 perfecto con instancias vistas y azar con variantes | posiciones variables, T1 con variantes |
| El predictor aprende la rutina y parece comprender | T3 alto dentro de rutina, nulo fuera | T3 con eventos fuera de rutina |
| El metabolizador «ahorra» no haciendo nada | CPU baja y capacidad plana | A6 exige capacidad no inferior **y** CPU no superior; ahorrar sin capacidad no puntúa |
| 5 semillas dan falso positivo | efecto grande con IC ancho | se reporta como piloto; no se decide por p |
| El agente explota el guion | resultados sensibles al orden | orden y posiciones aleatorizados |
| Coste de memoria mayor que el previsto | BD > 40 MB o p95 alto | auditar índices; recortar retención |
| Una sola persona, 20 h/semana | retraso acumulado | priorizar P0–P4; P5/P6 recortables |

---

## 10. Definición de terminado

`make mvp` ejecuta las 25 corridas y genera `results/mvp.csv` y `results/mvp.md` con todas las métricas, todas las semillas y el manifiesto, sin intervención manual. Un resultado sin `reproduce.sh` no cuenta.

---

## 11. Qué autoriza el MVP y qué no

**Autoriza:** decidir si la tesis merece una campaña de 100 h.

**No autoriza:** afirmar que NÉMESIS es eficiente, que crece modularmente, que consolida como un cerebro, que entiende, ni que su arquitectura es novedosa. Nada de eso se mide aquí.
