# Plan experimental

**NÉMESIS MCA — D5** · Versión 1.0 (corregida) · 2026-11-27
Hipótesis canónicas: `docs/experiments/HYPOTHESIS_MATRIX.md`. Sin código ejecutado: este documento define qué se medirá.

Objetivo: decidir si la hipótesis central es verdadera, falsa o indeterminada, con evidencia reproducible. No se evalúa «si el niño parece inteligente».

---

## 1. Dos clases de estudio

| Clase | n | Decide | Se reporta como |
|---|---|---|---|
| **Piloto exploratorio** (MVP) | 5 semillas | nada por valor p; efecto mínimo detectable **`d_z ≈ 1,68`** (t no central); estima `SD_diff` | «preliminar, no confirmatorio» |
| **Confirmatorio primario** (F5) | **41 semillas** | H1 = **F-B** (CR y VD conjuntas, IUT unilateral) sobre la población elegible por `S(0) ≥ 20`, con la tasa de exclusión publicada, y, en secuencia fija, H2; potencia de la conjunción **0,871–0,910** a n = 41 con `δ = 0,5` y mínimos de 30–35 (`HYPOTHESIS_MATRIX` §5.9) | «confirmatorio, pre-registrado» |
| **Secundario** | 41 en F5 | **nada**: H3–H6 quedan **exploratorias** | «exploratorio, sin corrección interpretativa» |
| **Secundario confirmatorio** (solo si el propietario lo autoriza) | **53** para rechazar toda la familia con 0,80 **solo si ρ ≥ 0,2** (54–55 con ρ = 0); 40 para 0,80 marginal, con Holm y t pareada | H3–H6 con Holm | «confirmatorio secundario, corregido» |

Un resultado exploratorio no puede convertirse en confirmatorio reutilizando los mismos datos. Si se cambia el diseño tras el piloto, se declara y se repite.

**Tamaños vigentes y su estatus.** La campaña primaria es **n = 41** para H1 y, en secuencia fija, H2; la potencia conjunta con el procedimiento adoptado (IUT de dos pruebas unilaterales, `HYPOTHESIS_MATRIX` §2.3) es **0,871–0,910** para ρ_c de 0 a 0,9, con intervalos de Wilson por celda, y el mínimo para 0,80 es 30–35 según ρ_c. **n = 34** es el tamaño histórico de planificación: con el procedimiento adoptado queda en el límite (0,781–0,858) y con la alternativa del IC bilateral **no alcanza 0,80** (0,654–0,757), por lo que no se usa como tamaño de la campaña primaria. H3–H6 son **exploratorias** a 41 (§5.6 de la matriz: 0,69–0,73 marginales y 0,39–0,61 de rechazar toda la familia); **n ≈ 53** es la planificación de potencia de la familia secundaria completa bajo los supuestos declarados —**válida para ρ ≥ 0,2**; con ρ = 0 hacen falta 54–55—, **no** un resultado. Los 0,808, los 48/52 y los 50/56 de las revisiones anteriores describían una prueba única o una simulación con `z`, y quedan retirados como tamaños de planificación.

**Reclamación primaria y elegibilidad (D-26, adoptada el 2026-11-30).** La campaña F5 se analiza con **una reclamación fija** elegida antes de los datos: **F-B**, `H1: E[CR] > 0,30 AND E[VD] > 10`, con IUT unilateral, α = 0,05 por componente sin repartirlo, y cotas inferiores unilaterales del 95 %. `S(0) ≥ 20` es **condición de elegibilidad basal**, no una rama: una corrida que no la cumple se registra, se identifica antes del análisis confirmatorio, queda fuera de la población confirmatoria elegible y se cuenta en el informe de selección. **La conclusión primaria se limita a la población elegible y se publica con la tasa de casos excluidos**; presentar la población elegible como la campaña completa es un error de informe. **F-A** (`μ_ΔS > 15` y `μ_VD > 10`) y **F-C** (las tres) quedan como **análisis secundarios de sensibilidad**, con su propio nivel IUT, y no sustituyen a F-B ni rescatan una H1 que no haya cumplido sus criterios.

**Por qué el selector no decide (diagnóstico que motivó la decisión).** El selector no puede sostener la reclamación de dos condiciones: con `E[ΔS] ≤ 15` y `μ_CR > 0,30` declaraba H1 en el 67 % de las campañas y sólo 0,06 % sobrevivía a la lectura anidada (`HYPOTHESIS_MATRIX` §2.4.3), y la tasa condicional a `min S(0) ≥ 20` no es una probabilidad de tipo I. Con D-26 el contraste CR′ `μ_ΔS > 15` sobrevive solo como escenario de investigación y análisis secundario declarado; **no hereda la potencia de CR** (con `ΔS = CR·S(0)`, `(μ_CR·E[S(0)] − 15)/SD_ΔS` da 0,17–0,56 a n = 41, `HYPOTHESIS_MATRIX` §2.4.2), y ninguna cifra suya se publica como confirmatoria.

**n = 41 es referencia de diseño, no una garantía.** Se mantiene 41 porque los parámetros reales (`SD_CR`, `SD_VD`, `ρ_c`, `δ_VD`) no se han medido, y no se baja a 33–34 a partir de mínimos del modelo ideal. Las potencias publicadas —0,887 para F-B a n = 41 bajo los supuestos declarados, con banda de sensibilidad 0,38–0,93— son del modelo normativo `normal_ratio`, no del sistema. El motor que produce estas cifras está en `tools/statistical-audit/` (ratificado por **D-24**); `REF-DIST-CR` sigue pendiente de datos reales y no se declara normalidad de `CR`.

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

**La puntuación `S` del MVP, explícita (F4-02).** Los pesos de T1–T3 suman 0,65, no 1. Se renormalizan dentro del MVP y la fórmula es única para todas las fases y baselines:

$$
S(h) = 100 \cdot \frac{4\,T_1(h) + 5\,T_2(h) + 4\,T_3(h)}{13}
$$

Es decir, pesos efectivos 4/13 (0,308) para T1, 5/13 (0,385) para T2 y 4/13 (0,308) para T3, con `T_i` en `[0,1]`. Se cumple que tres aciertos iguales `a` dan `S = 100a`, así que la escala sigue siendo 0–100 y el margen de 10 puntos sigue siendo el 10 % del rango. **T4 y T5 no entran en `S`**: se reportan en tabla aparte y no se suman. La derivación y las consecuencias están en `HYPOTHESIS_MATRIX` §2.2.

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

### 3.3 Matriz de correspondencia MVP ↔ brazos experimentales (F3-15)

Las condiciones del MVP y los brazos de E4/E8 eran dos listas que no se tocaban. Esta es la única correspondencia válida y la usan ambos documentos.

| Condición del MVP | Brazo de E4 | Brazo de E8 | Qué aísla | Semillas | Horas virtuales |
|---|---|---|---|---:|---:|
| **M1** MVP completo | **C** (adaptativo) | **M-struct-prov** | la arquitectura propuesta | 5 piloto / 41 F5 | 10 h piloto / 30 h E4-F5 |
| **M2** sin memoria semántica | — | **M-flat** | valor de estructurar + procedencia | 5 / 41 | 10 / 30 |
| **M3** metabolismo fijo | **B** (presupuesto fijo, prioridad estática) | M-struct-prov (igual que M1) | valor de C1 | 5 / 41 | 10 / 30 |
| **M4** curiosidad aleatoria | C (igual que M1) | M-struct-prov (igual que M1) | valor de C2 | 5 / 41 | 10 / 30 |
| **B1** agente de reglas | — | — | techo sin aprendizaje | 5 / 41 | 10 / 30 |
| **B3** = **A** ejecutar todo | **A** | — | coste de ejecutar sin política | 5 / 41 | 10 / 30 |
| — | **D** oráculo retrospectivo | — | cota superior (no requiere corridas: se calcula sobre los registros de A y B) | — | — |
| — | — | **M-struct-noprov** | valor de la procedencia frente a estructurar | 5 / 41 | 10 / 30 |
| — | — | **M-struct-scram** | control de la columna permutada | 5 / 41 | 10 / 30 |

**Constantes en todas las celdas:** `world_hash`, `build_hash`, semilla, orden de tareas e ítems, presupuesto de ajuste, horizonte, número de evaluaciones y política de exclusión. Un brazo que cambie cualquiera de ellas se declara como experimento distinto.

**Reglas que se derivan:**

1. **E4 no tiene un brazo nuevo**: A = B3, B = M3, C = M1, D = cálculo offline. No se añade ninguna condición al MVP.
2. **D no consume semillas**: se computa retrospectivamente sobre las trazas registradas de A y B; por eso no aparece con n.
3. **E8 comparte corridas con E4** en M1/M3/M4 (mismo `nemo.db` y misma traza), pero M2, M-struct-noprov y M-struct-scram requieren corridas propias: 3 condiciones adicionales × 5 semillas en el piloto.
4. **Si el piloto no puede ejecutar todos los brazos, se separa el experimento** y se declara: el piloto ejecuta M1, M2, M3, M4, B1 (25 corridas de 10 h); E8 completo (cuatro brazos) y E4 a 30 h se ejecutan en F5. No se presenta E4 de 30 h como parte de una campaña de 10 h.
5. **H4 mide retención en los cuatro brazos de E8**, no solo contra memoria plana (E2, abajo).

**Relación operacional entre H1 y H2 (OMEGA-AUD-007).** Las dos primarias se miden sobre **las mismas 41 semillas confirmatorias y la misma campaña F5**:

1. **Mismas semillas.** P1 (H1) y P2 (H2) usan las 41 semillas de F5, con el mismo `world_hash`, `build_hash` y orden de tareas. No hay un juego de semillas para H1 y otro para H2.
2. **E4 mide H2 a las 30 h dentro de esas mismas corridas.** El checkpoint de 30 h se registra y se congela en la misma ejecución que continúa hasta 100 h; no es una campaña aparte.
3. **H1 usa `S(100)` de esas mismas corridas.** `S(30)` y `S(50)` son resultados intermedios declarados; `S(100)` es el endpoint primario de P1.
4. **Dos horizontes, una campaña.** 30 h y 100 h son dos mediciones de la misma corrida. La única campaña distinta es la del piloto (5 semillas, 10 h).
5. **Emparejamiento por semilla.** Cada contraste es una diferencia dentro de la semilla: H1 compara M1 con M2 (B4) en `S(100)`; H2 compara C (= M1) con B (= M3) en capacidad y en las magnitudes de CPU/latencia/RSS a 30 h. El bloque es la semilla; el brazo es el tratamiento.
6. **Ninguna semilla cuenta dos veces como muestra independiente.** n = 41 en las dos pruebas y **no** se suma 41 + 41. Las dos pruebas **no** son independientes entre sí; lo que protege la familia es la **secuencia fija** (P2 solo si P1 rechaza, `HYPOTHESIS_MATRIX` §5.7), no la independencia. Compartir corridas aumenta su correlación y, con una secuencia fija, eso no infla el error de tipo I.

Si el propietario prefiere campañas separadas para H2 —por ejemplo 30 h propias con otro `world_hash`— hay que declararlo y dimensionar cada una: serían 41 corridas adicionales y la afirmación de eficiencia dejaría de apoyarse en el mismo estado del sistema. El diseño vigente es **una campaña, dos horizontes**; las 30 h de E4 en el piloto (5 semillas, 10 h) siguen siendo una campaña distinta y así se reportan.

**Presupuesto de ajuste de B2 (corregido, AUD-21):** mismo número de evaluaciones de hiperparámetros que NÉMESIS (30), mismo espacio relativo (lr ∈ {1e-4, 3e-4, 1e-3}, γ ∈ {0,9, 0,99}, hidden ∈ {32, 64}), mismas semillas de búsqueda. Si B2 no se ajusta, la comparación se invalida; si se ajusta más, también.

---

## 4. Experimentos

Cada uno declara: diseño, métricas, éxito, fracaso, sesgos. n = 5 (piloto) salvo indicación; n = 41 en la campaña confirmatoria.

### E10 — Fuga de información (bloqueante, primero)

- **Diseño:** tres pruebas de `docs/design/VIRTUAL_WORLD.md` §7: identidad contrafactual (6 pares), **espía (las tres familias: logística, árbol de profundidad 4 y gradient boosting de 100 árboles, por variable oculta)** y las tres permutaciones P-verdad / P-texto / P-ambos.
- **Métrica:** igualdad de hash por par; AUC **con su IC** por variable y por modelo; caída de exactitud en T1 en cada prueba de permutación.
- **Éxito:** 6/6 pares byte-idénticos; **límite superior del IC 95 % del AUC ≤ 0,55** en todas las variables y en los tres espías; en P-verdad, exactitud ≤ 1/10 + 0,10; en P-texto, la exactitud **cae** al nivel del azar (es lo esperado: la asociación enseñada ya no es válida); en P-ambos, la caída no difiere de la de P-texto.
- **Fracaso:** cualquier par distinto, o límite superior del IC del AUC > 0,55 en algún modelo y variable, o que P-verdad supere el azar (fuga), o que P-texto **no** caiga (el agente usa otra fuente que la enseñanza: hay que investigarla antes de seguir). **Bloqueante:** invalida todo lo demás hasta corregir.
- **Selección de modelo y optimismo (F4-13).** Elegir «el mejor de tres espías» y quedarse con su AUC sobreestima la fuga potencial. El criterio se aplica así: el modelo se elige **por validación cruzada dentro del conjunto de calibración** y el AUC que se compara con 0,55 se mide en un conjunto de episodios **no usado para elegir ni ajustar**; los tres AUC se reportan igual. Si se prefiere un solo criterio conservador para los tres, se aplica el **máximo** de los tres límites superiores y se compara con 0,55, sin selección.
- **Nota:** T-identidad no depende de la capacidad del espía; es la prueba que decide. Un AUC bajo no prueba ausencia de fuga no lineal: reduce la sospecha hasta donde alcanza la familia de modelos.

### E9 — Perfil de recursos y calibración de `MU`

- **Diseño:** perfil mínimo (4 núcleos, 8 GB, sin GPU). 10 h virtuales a 60×. Medición por ciclo: `cpu_ns`, `wall_ns`, RSS, bytes de BD, p50/p95/p99.
- **Métrica:** CPU media y pico; RSS pico; p95 por ciclo; tiempo real por 10 h; bytes de BD; ratio coste real/estimado.
- **Éxito:** RSS ≤ 700 MB; CPU media ≤ 35 % de un núcleo; **CPU por ciclo** media ≤ 40 ms y p95 ≤ 60 ms; **latencia de pared** p95 ≤ 120 ms y p99 ≤ 250 ms; ratio de calibración dentro de ±20 %; **p95 de consultas T1 ≤ 20 ms a 50.000 episodios** (las FTS5 top-50 de corpus completo son T2 y se miden aparte, `RESOURCE_BUDGET` §5.3). CPU y pared se reportan en columnas separadas; no se sustituye una por otra.
- **Coste de aprendizaje:** se reporta la CPU de entrenamiento y consolidación, el coste **amortizado** por decisión y la frecuencia efectiva de lotes (`train_deferred`). Excluir el entrenamiento del total invalida la tabla de eficiencia.
- **Tasa de observación (F4-09):** `dropped_obs` ≤ **1 % de los frames generados** (no de los ticks del mundo) y ciclos/s ≤ 8; si se supera, la corrida se invalida. Contadores obligatorios, con su definición cerrada en `VIRTUAL_WORLD` §2.1: `world_ticks_processed`, `obs_frames_generated`, `obs_frames_delivered`, `obs_frames_coalesced`, `obs_frames_lost`, `events_aggregated`, `critical_events_lost`. Una coalescencia intencionada no es una pérdida; `critical_events_lost` debe ser 0.
- **Cinco magnitudes de CPU (F4-08):** CPU del ciclo, CPU de entrenamiento y consolidación, CPU total de la sesión, CPU amortizada por decisión y **CPU total por horizonte virtual fijo** (por 10 h virtuales y por 1.000 ticks). La tabla de E9 las reporta separadas; ninguna se sustituye por otra y la comparación de eficiencia entre brazos se hace sobre el horizonte fijo, porque el denominador por decisión cambia si cambia el número de decisiones (`HYPOTHESIS_MATRIX` §5.10).
- **Fracaso:** incumplir cualquiera → se recorta alcance, no se relaja el umbral.
- **Salida:** tabla de `MU` por operación, que fija la calibración de la campaña.

### E1 — Adquisición y generalización de vocabulario (H1, H4)

- **Diseño:** **20 etiquetas** enseñadas por un NPC en 3 contextos, sobre el contenido que el MVP ya tiene: las **14 instancias de 10 tipos** del catálogo más 6 variantes de color y posición de esas mismas instancias (el MVP no tiene 20 tipos ni un mundo ampliado). No se añade contenido al MVP para E1: si se quisieran 20 tipos habría que declarar un mundo distinto y otro `world_hash`.
- **Métrica:** exposiciones hasta 80 % de acierto; acierto en variantes.
- **Éxito:** ≤ 15 exposiciones por objeto y ≥ 70 % en variantes, mejor que B1 y B2 (Wilcoxon pareado; resultado **exploratorio**, sin corrección de familia).
- **Fracaso:** > 40 exposiciones o generalización al azar.
- **Sesgo controlado:** orden aleatorizado; el NPC no repite la frase literal; las etiquetas viven solo en el evaluador.

### E2 — Memoria episódica y recuperación (H4)

- **Diseño:** 200 episodios guionizados con lugar, participantes y objeto clave; 30 preguntas a 24 h y 72 h virtuales. Incluye **tres** transiciones forzadas a mitad del experimento, sobre la mitad de menor saliencia, y repite la batería después de cada una (F4-11): **(1) `GIST`** (compresión reversible: mide coste, no pérdida); **(2) `ARCHIVED`** (movimiento a frío con restauración: mide coste de acceso y recuperación); **(3) `PURGED`** (borrado irreversible de detalle, conservando agregados: es el único que mide olvido irreversible). Llamar «olvido» a un archivado que se puede restaurar era un error de vocabulario con consecuencias experimentales: sin `PURGED` la prueba no distingue olvido de almacenamiento.
- **Los cuatro brazos son los de E8** (F3-15): M-flat, M-struct-noprov, M-struct-prov, M-struct-scram, con el mismo esquema, almacenamiento y recuperación. **La retención se mide en los cuatro**, y el contraste primario de H4 es M-struct-prov frente a M-struct-noprov. Comparar solo contra memoria plana mide el valor de estructurar, no el de la procedencia, y ya no se acepta como prueba de H4.
- **Métrica:** retención a 24/72 h **por brazo**; exactitud; latencia de recuperación; ECE y Brier; pérdida atribuible a **cada** una de las tres transiciones, por separado; episodios perdidos por política frente a incidentes; `id_error_rate` (reidentificación, `COGNITIVE_SYSTEMS` §2.3.3); **y el consumo físico real de SQLite** en cada checkpoint (`COGNITIVE_SYSTEMS` §3.2.1): bytes vivos, `page_count`, `freelist_count`, tamaño de `nemo.db`, de `nemo.db-wal` y de `nemo.db-shm`.
- **Qué transición mide qué (F4-11, F4-12).** La batería antes/después se aplica a las tres por separado y los resultados no se suman: una caída tras `GIST` indicaría un fallo de compresión (no debería haber ninguna), tras `ARCHIVED` un fallo de restauración, y tras `PURGED` el olvido que la política acepta. Solo la tercera es «olvido irreversible».
- **Éxito:** M-struct-prov ≥ 60 % a 72 h y ≥ 10 puntos sobre M-struct-noprov; ECE ≤ 0,15; caída por compactación ≤ 5 puntos; M-struct-scram no supera a M-struct-noprov en más de 3 puntos.
- **Fracaso:** < 35 % en M-struct-prov, ECE > 0,3, caída > 10 puntos por compactación, o M-struct-prov no supera a M-struct-noprov (entonces H4 se reduce a «estructurar»).

### E3 — Curiosidad (H3) y E3b — estímulo impredecible

- **Diseño:** mismo mundo, cinco políticas: LP, novedad, sorpresa (−log p), azar, oráculo retrospectivo. 30 h virtuales.
- **E3b:** se añade un estímulo de ruido puro sin estructura. Se mide cuántas visitas recibe.
- **Métrica:** affordances descubiertas por hora; capacidad T1–T4; coste total; visitas al ruido.
- **Éxito:** LP descubre ≥ 25 % más affordances que novedad con coste ≤ 120 %; en E3b, LP visita el ruido ≤ 10 % de lo que visita novedad/sorpresa.
- **Fracaso:** LP igual o peor; o persigue el ruido como sorpresa.
- **Sesgo:** el mapa de celdas se define antes; no se ajusta después.

### E4 — Metabolismo (H2)

- **Diseño:** cuatro brazos: (A) ejecutar todo = B3, (B) presupuesto fijo con prioridad estática = M3, (C) C1 adaptativo = M1, (D) oráculo retrospectivo calculado sobre las trazas de A y B. **10 h en el piloto** (n = 5, exploratorio) y **checkpoint de 30 h dentro de las corridas de 100 h de F5** (n = 41, confirmatorio; §3.3, «dos horizontes, una campaña»). La versión anterior presentaba las 30 h como parte de la campaña del MVP de 10 h; son dos campañas distintas.
- **Métrica:** capacidad; **CPU amortizada por decisión** (incluye entrenamiento y consolidación); p95 **y** p99 de pared; RSS; operaciones omitidas; aciertos de la estimación de coste; errores de la hipótesis de aditividad.
- **Comparador (F4-06):** el contraste que decide es **C frente a B** (presupuesto fijo), que es la política que H2 afirma superar. **A** (ejecutar todo) se reporta como comprobación secundaria pre-registrada, con su IC, y no decide; **D** no se compara. El criterio anterior («frente a A y frente a B») convertía una hipótesis de eficiencia en dos pruebas con el mismo α y no decía cuál manda. La decisión de adoptar B como único comparador primario es del propietario (§11.19); hasta su aprobación, se reporta también frente a A con los mismos márgenes y **sin** usarlo para declarar éxito.
- **Éxito (procedimiento de `HYPOTHESIS_MATRIX` §5.10):** cada puerta se juzga por el **límite de su IC**, no por la media: G1a `p95_C ≤ 120 ms`, G1b `p95_C − p95_B ≤ +10 ms`, G1c `p99_C ≤ 250 ms`, G2a `RSS_C ≤ 700 MB`, G2b `RSS_C/RSS_B ≤ 1,10`, y **o** S1 (S1a `cap_C − cap_B ≥ +10` **y** S1b `CPU_C/CPU_B ≤ 1,05`) **o** S2 (S2a `CPU_C/CPU_B ≤ 0,75` **y** S2b `cap_C − cap_B ≥ −5`), con **2,5 % por ruta**. La CPU es la del **horizonte fijo** (§5), no solo la amortizada por decisión.
- **Fracaso:** C no cumple G1 ∧ G2 ∧ (S1 ∨ S2) frente a B con las cotas de sus IC.
- **Granularidad (F4-02, corregida).** Se retira «5 puntos = un ítem de 20»: con `S = 100·(4T1+5T2+4T3)/13`, un ítem de T2 mueve la puntuación 1,28 puntos y uno de T3, 0,62. El margen de 5 puntos vale entre 4 ítems de T2 y 8 de T3; el de 10 puntos, entre 8 y 16. Se declara así porque el margen se fija en puntos de `S`, no en ítems.
- **Comprobación de señal:** si D no supera a B, el problema no tiene señal y H2 se declara **no testable** en este mundo; no se concluye que C1 sea inútil. D es una cota superior con información perfecta sobre el mismo flujo, **no** una prueba causal de que una operación produjo la mejora.

### E5 — Retención a largo plazo (H1, H5)

- **Diseño:** 5 fases de 10 h (vocabulario → rutinas → social → habilidades → mixto) = **50 h virtuales**; evaluación de todas las fases al final de cada una. La campaña confirmatoria extiende el mismo protocolo a 100 h (10 fases) en F5. El horizonte de H1 es **50 h en E5 y 100 h en F5**; ambos documentos usan la misma cifra.
- **Compactación dentro del experimento (F4-11):** al final de la fase 3 se fuerzan **tres** transiciones sobre los episodios de baja saliencia —`GIST`, después `ARCHIVED`, después `PURGED`— y se repite la batería después de cada una. Sirve para medir si la capacidad se conserva en cada paso y para separar compresión de archivado y archivado de olvido irreversible (`COGNITIVE_SYSTEMS` §3.2.1).
- **Métrica:** matriz de retención, olvido medio, retroceso mínimo, batería antes/después de la compactación, CPU por decisión por fase, RSS por fase, bytes de BD caliente y frío.
- **Criterios de E5 (exploratorios, `HYPOTHESIS_MATRIX` §2.1):** **CR** `(S(50) − S(0))/S(0) ≥ 0,30` y **VD** `S(50) − S_B4(50) ≥ +10 puntos` se reportan como **trayectoria** con su IC, no como veredicto; olvido medio ≤ 15 %; ninguna fase por debajo del 50 % de su pico; caída de batería ≤ 5 puntos en **cada** una de las tres transiciones; pendiente de CPU **amortizada** por decisión no positiva (IC 95 % < +10 % por 10 h); RSS < +2 MB/10 h.
- **Fracaso:** CR o VD en la dirección contraria; olvido > 30 % en cualquier fase; colapso de una fase temprana; o caída > 10 puntos atribuible a cualquiera de las transiciones (el olvido destruye capacidad, no solo detalle).
- **Qué produce y qué no:** E5 (n = 5) produce la trayectoria, `S(0)`, `S(50)`, `SD_diff`, `ρ_c` entre CR y VD, y el efecto mínimo detectable; **no decide**. F5 repite el protocolo a 100 h con **n = 41** y su endpoint primario es `S(100)` frente a `S_B4(100)`, con CR y VD congeladas y la regla de `S(0)` de §2.4. `S(50)` queda como resultado intermedio declarado y no sustituye al endpoint.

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
| Capacidad a latencia igualada | puntuación con el **plazo común** de 120 ms en todos los brazos; se reportan además CPU amortizada por decisión, p99 y RSS, y la comparación exige que ninguno de los tres empeore (`ARCHITECTURE` §5.8) |
| CPU amortizada por decisión | `(cpu_ciclos + cpu_entrenamiento + cpu_consolidacion) / n_decisiones`; métrica de eficiencia de H1, y de H2 solo como dato acompañante |
| CPU total por horizonte virtual fijo | `cpu_sesion / horas_virtuales` (y por 1.000 ticks del mundo); **es la métrica que decide la eficiencia de H2**, porque no cambia de denominador cuando un brazo decide menos |
| Iniciativa útil | proporción de acciones autoiniciadas que producen información nueva, por criterio automático |
| Calibración | ECE con 10 bins y con 15 (sensibilidad) |
| Exposiciones hasta criterio | primera ventana en que se alcanza el umbral, con límite superior |

**Prohibido como métrica primaria:** fluidez de diálogo, longitud de respuestas, «naturalidad», juicio humano sin rúbrica, y cualquier variante de «MU ahorradas» sin capacidad asociada.

---

## 6. Estadística

- **Unidad de análisis:** la semilla. Una diferencia pareada por semilla y comparación; las ventanas y episodios de una misma corrida se agregan por la regla pre-registrada (media de los tres últimos bloques de evaluación) y **nunca** se cuentan como réplicas independientes.
- **Familias** (`HYPOTHESIS_MATRIX` §5.1): F-primaria = H1 y H2 en secuencia fija a α = 0,05; F-secundaria = H3–H6 con Holm; F-ablación sin corrección y declarada exploratoria.
- **Análisis principal predefinido:** t pareada sobre las diferencias por semilla. **Sensibilidad predefinida:** Wilcoxon de rangos con signo y bootstrap de 10.000 remuestreos. La normalidad de las diferencias se describe (Shapiro-Wilk) pero **no** se usa para elegir la prueba después de ver los datos.
- **Potencia:** t **no central**, no aproximación normal (`HYPOTHESIS_MATRIX` §5.2). Una prueba única a n = 34 → 0,808 bilateral (0,888 unilateral al 5 %) para `d_z = 0,5`; la **conjunción** de H1 se calcula con el procedimiento adoptado (IUT unilateral, §2.3): a n = 34, **0,781–0,858** según ρ_c; a n = 41, **0,871–0,910**; mínimo 30–35 (§5.9). 5 semillas → potencia 0,141 y `d_z` detectable 1,68.
- **Familia secundaria:** Holm **simulado con t pareada**, no aproximado por α/m ni simulado con `z` (`HYPOTHESIS_MATRIX` §5.6). Marginal 0,69–0,73 y familia completa 0,39–0,62 a n = 34; FWER 0,033–0,0495 con intervalos de Wilson que **alcanzan 0,05** en ρ = 0 (límite superior 0,0526); FWER parcial 0,032–0,044. **n ≈ 53** para 0,80 de familia bajo los supuestos declarados y **solo con ρ ≥ 0,2** (54–55 con ρ = 0); no es un valor universal. A n = 34 se declara **exploratoria**.
- **Control fuerte y comprobación empírica no son lo mismo:** el control fuerte de Holm es una propiedad matemática del procedimiento; la simulación lo ilustra en los escenarios simulados y detecta errores de implementación, pero no lo demuestra. Ambas cosas se reportan por separado.
- **Incertidumbre de toda probabilidad simulada:** se reporta con intervalo de Wilson al 95 % y número de réplicas; un porcentaje redondeado sin intervalo no se acepta como resultado.
- **Tamaño de campaña (D-26):** `n = 41` es el número de **semillas elegibles** que entran en H1, con la lista de semillas pre-registrada, sin reemplazos y con la tasa de exclusión publicada; si la campaña termina con menos elegibles, se declara la potencia de ese `n` en lugar de completarlo (`HYPOTHESIS_MATRIX` §2.4.4).
- **Reclamación fija, no rama (D-26, adoptada):** la primaria es **F-B** y la prueba de H1 exige **todas** sus condiciones sobre la población elegible. Un IUT de condiciones fijas controla α sin repartirlo y no necesita selector; ningún resultado se publica como «H1 sostenida» si alguna condición no rechazó, y la tasa de exclusiones por `S(0) < 20` se publica con el veredicto.
- **Estimando de `CR` (OMEGA2-REV-001):** la definición **vigente** de H1 es la **media de razones**, `μ_CR = E[(S(100) − S(0))/S(0)]` (`HYPOTHESIS_MATRIX` §2.3), y así se reporta. La **razón de medias** `E[ΔS]/E[S(0)]` se reporta como **estimación secundaria declarada**, con su método de intervalo (Fieller, delta o bootstrap; el intervalo no está acotado cuando el denominador no se distingue de cero) y **no decide**: D-23 ya resolvió que el estimando primario es `E[CR]`, y la razón de medias queda como estimación secundaria declarada. Ninguna de las dos se presenta como equivalente a la otra: difieren 0,045–0,055 según la correlación y el modelo.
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

**Limitación actual:** no hay código de NÉMESIS; este plan define qué debe registrar la implementación desde el primer commit. Existe instrumentación de **auditoría estadística** aislada en `tools/statistical-audit/` (motor de planificación, verificador de documentos y pruebas), que no es producto, no importa nada de la aplicación y no produce evidencia sobre el sistema; su creación no estuvo autorizada expresamente y está registrada como ampliación de alcance (`OMEGA2` §7.2).

Los cálculos de planificación de este plan —potencia, Holm y las propiedades del selector de rama— **se conservan y se reejecutan**: el motor está en `tools/statistical-audit/` (dependencias fijadas y gratuitas, semilla maestra, corriente PCG64 por celda), con `check_documents.py` para contrastar los valores publicados (**31 filas / 68 valores**) y **202 pruebas automatizadas** internas más **21** de la suite de referencia independiente (`reference_checks/`). `HYPOTHESIS_MATRIX` §5.11 describe el modelo, las fórmulas y los recuentos. Lo que el motor **no** hace es medir: `SD_CR`, `SD_VD`, `SD_ΔS`, las correlaciones y la distribución de `S(0)` siguen siendo supuestos hasta el piloto.

---

## 11. Qué haría abandonar la hipótesis

- La puntuación global crece solo cuando los parámetros crecen al menos proporcionalmente (H1 falsada en la dirección fuerte).
- La memoria estructurada no supera a una red pequeña con replay en retención y muestras (H4 falsada).
- El metabolizador no supera a «ejecutar todo» o a presupuesto fijo (H2 falsada).
- La curiosidad por progreso no supera al azar en descubrimiento de affordances (H3 falsada).

En esos casos la recomendación técnica es reducir NÉMESIS a «memoria episódica + replay + predictor pequeño» y reformular la tesis del metabolismo como hipótesis secundaria. Es una salida honesta y todavía útil.
