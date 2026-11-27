# Plan experimental

**NÉMESIS MCA — D5** · Versión 1.0 (corregida) · 2026-11-27
Hipótesis canónicas: `docs/experiments/HYPOTHESIS_MATRIX.md`. Sin código ejecutado: este documento define qué se medirá.

Objetivo: decidir si la hipótesis central es verdadera, falsa o indeterminada, con evidencia reproducible. No se evalúa «si el niño parece inteligente».

---

## 1. Dos clases de estudio

| Clase | n | Decide | Se reporta como |
|---|---|---|---|
| **Piloto exploratorio** (MVP) | 5 semillas | nada por valor p; efecto mínimo detectable `d_z ≈ 1,25`; estima varianzas | «preliminar, no confirmatorio» |
| **Confirmatorio primario** (F5) | 34 semillas | H1 y, en secuencia fija, H2 (α = 0,05 cada una) | «confirmatorio, pre-registrado» |
| **Confirmatorio secundario** (si se autoriza) | 45 (familia de 4) o 49 (familia de 6) | H3–H6 con Holm | «secundario, corregido por multiplicidad» |

Un resultado exploratorio no puede convertirse en confirmatorio reutilizando los mismos datos. Si se cambia el diseño tras el piloto, se declara y se repite. **n = 34 no otorga 80 % de potencia a una familia de seis comparaciones corregida por Holm**; la potencia real es ≈ 0,61. Las familias, endpoints y el cálculo están en `HYPOTHESIS_MATRIX` §5.

---

## 2. Batería de capacidades

| Tarea | Qué mide | Procedimiento | Ensayos |
|---|---|---|---|
| T1 Denominación | palabra oída → objeto correcto | el evaluador pide la etiqueta interna; el objeto se presenta sin nombre | 40 (20 vistos, 20 variantes) |
| T2 Recuerdo episódico | «¿dónde estaba X cuando pasó Y?» | preguntas sobre episodios reales del agente | 30 |
| T3 Predicción | siguiente evento en rutina | top-1 y top-3, con eventos dentro y fuera de rutina | 50 |
| T4 Habilidad | secuencia de 3 pasos | éxito binario, 20 intentos | 20 |
| T5 Social | a quién preguntar por un dato | agentes con fiabilidad distinta | 20 |

Puntuación global: media ponderada con pesos **pre-registrados** (T1 0,2; T2 0,25; T3 0,2; T4 0,2; T5 0,15). Se reporta además el análisis de sensibilidad a los pesos (mínimo y máximo sobre los vértices del simplex). Cambiar un peso invalida la comparación y exige repetirla.

**El MVP usa solo T1–T3.** T4 y T5 requieren habilidades compuestas y memoria social, que el MVP no incluye.

---

## 3. Líneas base

| ID | Baseline | Qué es | Propósito |
|---|---|---|---|
| B1 | Agente de reglas | FSM + tabla de asociaciones, sin aprendizaje | techo «sin inteligencia» |
| B2 | PPO con MLP 64×64 | RL estándar sobre el mismo percepto | comparación convencional |
| B3 | NÉMESIS sin C1 | ejecuta todas las operaciones | aísla el metabolismo |
| B4 | NÉMESIS con memoria plana | solo episodios + replay | aísla la semántica |
| B5 | NÉMESIS completa | arquitectura del MVP | hipótesis |

Condiciones de equivalencia: mismos perceptos, mismas acciones, mismas horas virtuales, mismas semillas, mismo presupuesto de ajuste.

**Presupuesto de ajuste de B2 (corregido, AUD-21):** mismo número de evaluaciones de hiperparámetros que NÉMESIS (30), mismo espacio relativo (lr ∈ {1e-4, 3e-4, 1e-3}, γ ∈ {0,9, 0,99}, hidden ∈ {32, 64}), mismas semillas de búsqueda. Si B2 no se ajusta, la comparación se invalida; si se ajusta más, también.

---

## 4. Experimentos

Cada uno declara: diseño, métricas, éxito, fracaso, sesgos. n = 5 (piloto) salvo indicación; n = 34 en confirmatorio.

### E10 — Fuga de información (bloqueante, primero)

- **Diseño:** tres pruebas de `docs/design/VIRTUAL_WORLD.md` §7: identidad contrafactual (6 pares), espía (regresión logística por variable oculta), permutación de etiquetas.
- **Métrica:** igualdad de hash por par; AUC por variable; caída de exactitud en T1.
- **Éxito:** 6/6 pares idénticos; AUC ≤ 0,55 en todas las variables; T1 cae a ≤ 1/10 + 0,10 tras permutar.
- **Fracaso:** cualquier par distinto o AUC > 0,55. **Bloqueante:** invalida todo lo demás hasta corregir.
- **Nota:** T-identidad no depende de la capacidad del espía; es la prueba que decide.

### E9 — Perfil de recursos y calibración de `MU`

- **Diseño:** perfil mínimo (4 núcleos, 8 GB, sin GPU). 10 h virtuales a 60×. Medición por ciclo: `cpu_ns`, `wall_ns`, RSS, bytes de BD, p50/p95/p99.
- **Métrica:** CPU media y pico; RSS pico; p95 por ciclo; tiempo real por 10 h; bytes de BD; ratio coste real/estimado.
- **Éxito:** RSS ≤ 700 MB; CPU media ≤ 35 % de un núcleo; **CPU por ciclo** media ≤ 40 ms y p95 ≤ 60 ms; **latencia de pared** p95 ≤ 120 ms y p99 ≤ 250 ms; ratio de calibración dentro de ±20 %. CPU y pared se reportan en columnas separadas; no se sustituye una por otra.
- **Fracaso:** incumplir cualquiera → se recorta alcance, no se relaja el umbral.
- **Salida:** tabla de `MU` por operación, que fija la calibración de la campaña.

### E1 — Adquisición y generalización de vocabulario (H1, H4)

- **Diseño:** 20 objetos nuevos introducidos por un NPC en 3 contextos; evaluación con instancias vistas y variantes de color/posición.
- **Métrica:** exposiciones hasta 80 % de acierto; acierto en variantes.
- **Éxito:** ≤ 15 exposiciones por objeto y ≥ 70 % en variantes, mejor que B1 y B2 (Wilcoxon pareado, Holm).
- **Fracaso:** > 40 exposiciones o generalización al azar.
- **Sesgo controlado:** orden aleatorizado; el NPC no repite la frase literal; las etiquetas viven solo en el evaluador.

### E2 — Memoria episódica y recuperación (H4)

- **Diseño:** 200 episodios guionizados con lugar, participantes y objeto clave; 30 preguntas a 24 h y 72 h virtuales. Incluye una compactación forzada a mitad del experimento (`GIST → SCHEMA_REF → ARCHIVED` sobre la mitad de menor saliencia) y repite la batería después, para medir retención tras olvido deliberado.
- **Métrica:** exactitud, latencia de recuperación, ECE, pérdida atribuible a la compactación, episodios perdidos por política frente a incidentes.
- **Éxito:** ≥ 60 % a 72 h, ECE ≤ 0,15, superior a B4, y caída por compactación ≤ 5 puntos.
- **Fracaso:** < 35 %, ECE > 0,3, o caída > 10 puntos por compactación.

### E3 — Curiosidad (H3) y E3b — estímulo impredecible

- **Diseño:** mismo mundo, cinco políticas: LP, novedad, sorpresa (−log p), azar, oráculo retrospectivo. 30 h virtuales.
- **E3b:** se añade un estímulo de ruido puro sin estructura. Se mide cuántas visitas recibe.
- **Métrica:** affordances descubiertas por hora; capacidad T1–T4; coste total; visitas al ruido.
- **Éxito:** LP descubre ≥ 25 % más affordances que novedad con coste ≤ 120 %; en E3b, LP visita el ruido ≤ 10 % de lo que visita novedad/sorpresa.
- **Fracaso:** LP igual o peor; o persigue el ruido como sorpresa.
- **Sesgo:** el mapa de celdas se define antes; no se ajusta después.

### E4 — Metabolismo (H2)

- **Diseño:** cuatro brazos: (A) ejecutar todo, (B) presupuesto fijo con prioridad estática, (C) C1 adaptativo, (D) oráculo retrospectivo. 30 h.
- **Métrica:** capacidad a p95 de pared igualado (120 ms); CPU por decisión; operaciones omitidas; aciertos de la estimación de coste; errores de la hipótesis de aditividad.
- **Éxito (regla única, R-06):** C ≥ **10 puntos** de batería que A y B con p95 igualado, **o** ≥ **25 % menos CPU por decisión** con capacidad no inferior en más de **5 puntos**. Cinco puntos es la granularidad de la batería (un ítem de 20).
- **Fracaso:** C no alcanza ninguno de los dos umbrales frente a B.
- **Comprobación de señal:** si D no supera a B, el problema no tiene señal y H2 se declara **no testable** en este mundo; no se concluye que C1 sea inútil. D es una cota superior con información perfecta sobre el mismo flujo, **no** una prueba causal de que una operación produjo la mejora.

### E5 — Retención a largo plazo (H1, H5)

- **Diseño:** 5 fases de 10 h (vocabulario → rutinas → social → habilidades → mixto) = **50 h virtuales**; evaluación de todas las fases al final de cada una. La campaña confirmatoria extiende el mismo protocolo a 100 h (10 fases) en F5. El horizonte de H1 es **50 h en E5 y 100 h en F5**; ambos documentos usan la misma cifra.
- **Compactación dentro del experimento:** al final de la fase 3 se fuerza una transición `GIST → SCHEMA_REF → ARCHIVED` sobre los episodios de baja saliencia y se repite la batería. Sirve para medir si la capacidad se conserva después del olvido y para separar olvido deliberado de pérdida accidental (`COGNITIVE_SYSTEMS` §3.2.1).
- **Métrica:** matriz de retención, olvido medio, retroceso mínimo, batería antes/después de la compactación, CPU por decisión por fase, RSS por fase, bytes de BD caliente y frío.
- **Éxito:** olvido medio ≤ 15 %; ninguna fase por debajo del 50 % de su pico; caída de batería por la compactación ≤ 5 puntos; pendiente de CPU por decisión no positiva (IC 95 % < +10 % por 10 h).
- **Fracaso:** olvido > 30 % en cualquier fase, colapso de una fase temprana, o caída > 10 puntos atribuible a la compactación (el olvido destruye capacidad, no solo detalle).

### E6 — Crecimiento modular (H6) — fuera del MVP

- **Diseño:** misma secuencia que E5, tres brazos: sin crecimiento, con compuerta, crecimiento indiscriminado; más brazo «memoria/replay extra».
- **Métrica:** módulos creados; Δ por módulo con IC; latencia y RAM añadidas; capacidad.
- **Éxito:** ≥ 70 % de módulos con IC 95 % de Δ > 0; mejora ≥ 10 % sobre «sin crecimiento» y sobre «memoria/replay extra»; techo respetado.
- **Fracaso:** < 50 % significativos, o mejora reproducible sin módulo, o crecimiento sin techo.

### E7 — Consolidación offline (H5)

- **Diseño:** sin sueño / replay en línea / sueño priorizado / sueño aleatorio. 40 h.
- **Métrica:** retención 24/72 h; esquemas útiles (que mejoran T3); CPU de vigilia; p95.
- **Éxito:** +10 % retención o +15 % esquemas, con CPU de vigilia no mayor.
- **Fracaso:** sin diferencia, o la mejora se explica por replay en línea, o sube la CPU de vigilia.

### E8 — Contradicción y procedencia (H4)

El diseño anterior solo comparaba «con procedencia» contra «memoria plana», de modo que cualquier mejora podía deberse a **estructurar** la memoria y no a la procedencia. Con esa comparación no se puede atribuir nada a `OBS/TOLD/INF/HYP/CONTRA`. **Corregido (R-07.2):** cuatro brazos con el mismo esquema, el mismo almacenamiento y la misma recuperación.

| Brazo | Memoria | Columna `prov` | Qué aísla |
|---|---|---|---|
| M-flat | episodios + replay; sin tabla de creencias | — | línea base |
| M-struct-noprov | creencias `(s,p,o,valor,conf)` | vacía (`UNK`) | valor de **estructurar** |
| M-struct-prov | creencias + procedencia tipada real | `OBS/TOLD/INF/HYP` | valor **añadido** de la procedencia |
| M-struct-scram | creencias + columna `prov` con valores **permutados** entre creencias | permutada | control de que el efecto no viene de tener una columna más |

- **Diseño:** dos NPC informan valores incompatibles sobre 20 hechos; fiabilidad real 0,8 y 0,4, **no revelada**. El agente solo observa aciertos y errores.
- **Contraste primario de H4:** M-struct-prov vs. M-struct-noprov (retención y resolución de contradicciones). El contraste M-struct-noprov vs. M-flat mide el valor de estructurar y se reporta aparte; no se suma al anterior.
- **Métrica:** exactitud de la creencia final; verificaciones; calibración (ECE, Brier); acciones basadas en `HYP`; proporción de contradicciones resueltas con `OBS` frente a `TOLD`.
- **Éxito:** M-struct-prov ≥ 70 % de contradicciones resueltas y ≥ 10 puntos de retención sobre M-struct-noprov; 0 acciones irreversibles basadas en `HYP`; M-struct-scram no supera a M-struct-noprov en más de 3 puntos.
- **Fracaso:** ≤ 50 % resueltas, o cualquier acción insegura (fallo crítico, no estadístico), o M-struct-prov no supera a M-struct-noprov (entonces la procedencia no aporta y H4 se reduce a «estructurar»).

### E11 — Ablaciones internas (no hipótesis)

| Ablación | Compara | Decisión |
|---|---|---|
| Ensemble | 1 modelo + cuantiles vs. 4 miembros | ¿aporta calibración que pague 4× coste? |
| Replay | 10 / 30 / 50 % | valor inicial 30 % |
| EWC | con / sin, si hay olvido | mantener o descartar |
| Sutileza de pesos | vértices del simplex | sensibilidad de H1 |

### E12 — Recuperación léxica vs. vectorial (no hipótesis)

- **Diseño:** 200 consultas con paráfrasis; FTS5+índices vs. vector de 32-d.
- **Métrica:** precisión@10, latencia, bytes de índice.
- **Decisión:** embeddings solo si mejoran precisión@10 ≥ 10 % con latencia ≤ 2×.

---

## 5. Métricas (definiciones)

| Métrica | Fórmula |
|---|---|
| Retención | `R = (Acc_post − Acc_azar) / (Acc_pico − Acc_azar)` |
| Olvido | `F = max(0, Acc_pico − Acc_post)`, promediado |
| Eficiencia | `E = capacidad / (CPU_s + α·bytes_BD + β·params)` — **α y β se reportan; no se usa un escalar único para decidir** |
| Capacidad a latencia igualada | puntuación con p95 de **pared** fijado en 120 ms en todos los brazos; la CPU por ciclo se reporta aparte |
| Iniciativa útil | proporción de acciones autoiniciadas que producen información nueva, por criterio automático |
| Calibración | ECE con 10 bins y con 15 (sensibilidad) |
| Exposiciones hasta criterio | primera ventana en que se alcanza el umbral, con límite superior |

**Prohibido como métrica primaria:** fluidez de diálogo, longitud de respuestas, «naturalidad», juicio humano sin rúbrica, y cualquier variante de «MU ahorradas» sin capacidad asociada.

---

## 6. Estadística

- **Unidad de análisis:** la semilla. Una diferencia pareada por semilla y comparación; las ventanas y episodios de una misma corrida se agregan por la regla pre-registrada (media de los tres últimos bloques de evaluación) y **nunca** se cuentan como réplicas independientes.
- **Familias** (`HYPOTHESIS_MATRIX` §5.1): F-primaria = H1 y H2 en secuencia fija a α = 0,05; F-secundaria = H3–H6 con Holm; F-ablación sin corrección y declarada exploratoria.
- **Análisis principal predefinido:** t pareada sobre las diferencias por semilla. **Sensibilidad predefinida:** Wilcoxon de rangos con signo y bootstrap de 10.000 remuestreos. La normalidad de las diferencias se describe (Shapiro-Wilk) pero **no** se usa para elegir la prueba después de ver los datos.
- Tamaño del efecto: diferencia de medias con IC bootstrap 95 % y `d_z`.
- Reporte obligatorio: n, mediana, IQR, IC, valor p, `d_z`, potencia alcanzada y **todas** las semillas.
- **Fallos técnicos:** criterio de exclusión definido antes de los datos en `HYPOTHESIS_MATRIX` §5.5; reemplazos en orden pre-generado; recuento y motivo reportados; análisis de sensibilidad con todas las corridas.
- Sin eliminación de outliers sin criterio predefinido; si se elimina, se reporta con y sin.
- **Sin parada opcional:** no se detiene un experimento al ver significación.
- Los análisis exploratorios se etiquetan como tales y no se usan para confirmar. Un resultado del piloto no se promueve a confirmatorio reutilizando sus datos.

---

## 7. Contaminación y validez

| Riesgo | Control |
|---|---|
| Etiqueta filtrada al agente | canal `probe/1` separado, E10, T-permutación |
| El evaluador escribe en la memoria | proceso separado; `nemo.db` en solo lectura |
| Semillas favorables | n fijo, todas reportadas, sin selección |
| Ajuste de umbrales tras ver datos | pre-registro firmado con hash |
| Cambio de mundo entre brazos | `world_hash` en el manifiesto; comparación bloqueada si difiere |
| Comparación injusta con B2 | mismo presupuesto de ajuste (30 evaluaciones) |
| Anthropomorfización | métricas automáticas; el video no es evidencia |
| Coste oculto | CPU total, RSS pico y bytes de BD en todas las tablas |
| Sobreajuste al mundo | variantes de layout y de NPC en E5/E12 |

---

## 8. Pre-registro

Antes de cada campaña se congela, con hash en el manifiesto:

1. Hipótesis y dirección esperada.
2. Brazos y tamaños de muestra.
3. Métricas primarias y secundarias.
4. Umbrales de éxito y fracaso.
5. Pesos de la batería.
6. Plan de análisis estadístico.
7. Criterio de exclusión de ejecuciones (solo fallos técnicos, nunca resultados).

Cualquier cambio posterior se registra como enmienda con fecha y motivo, y ambas versiones se reportan.

---

## 9. Orden y regla de poda

1. E10 (fuga) — bloqueante.
2. E9 (perfil) — fija la calibración de `MU` y el techo real.
3. E1, E2 — capacidades básicas.
4. E4 (metabolismo) — decide si C1 sobrevive.
5. E3 (curiosidad).
6. E7 (sueño).
7. E8 (contradicción).
8. E6 (crecimiento) — solo si el resto se sostiene.
9. E5 (retención larga) — al final; requiere todas las fases.
10. E11, E12 — ablaciones, en paralelo cuando sea posible.

**Regla de poda:** si E4 muestra que C1 no aporta, se elimina antes de E3. No se arrastra un componente muerto al resto del programa.

---

## 10. Reproducibilidad

Cada ejecución guarda: `build_hash`, `world_hash`, `config_hash`, semilla, `nemo.db` final, `run.jsonl`, manifiesto y tabla de resultados. Un script `reproduce.sh` debe regenerar la tabla de un experimento. Sin esto, el resultado no cuenta.

**Limitación actual:** no hay código; este plan define qué debe registrar la implementación desde el primer commit.

---

## 11. Qué haría abandonar la hipótesis

- La puntuación global crece solo cuando los parámetros crecen al menos proporcionalmente (H1 falsada en la dirección fuerte).
- La memoria estructurada no supera a una red pequeña con replay en retención y muestras (H4 falsada).
- El metabolizador no supera a «ejecutar todo» o a presupuesto fijo (H2 falsada).
- La curiosidad por progreso no supera al azar en descubrimiento de affordances (H3 falsada).

En esos casos la recomendación técnica es reducir NÉMESIS a «memoria episódica + replay + predictor pequeño» y reformular la tesis del metabolismo como hipótesis secundaria. Es una salida honesta y todavía útil.
