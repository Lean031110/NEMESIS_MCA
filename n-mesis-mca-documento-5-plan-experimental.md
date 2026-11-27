# Documento 5 — Plan experimental

**Objetivo:** decidir si la hipótesis de NÉMESIS es verdadera, falsa o indeterminada, con evidencia reproducible. No se evalúa “si el niño parece inteligente”.

---

## 1. Hipótesis

### H1 — Crecimiento sin crecimiento proporcional (hipótesis principal)
> La capacidad funcional de NÉMESIS aumenta a lo largo del desarrollo mientras el número de parámetros del núcleo neuronal permanece acotado y aproximadamente constante.

**Forma operativa:** entre la fase 1 y la fase 6 (100 h virtuales), la puntuación en la batería de capacidades sube ≥ 30 % relativos, mientras el conteo de parámetros crece ≤ 20 % y la RAM pico ≤ 1 GB.

**Falsación:** si la mejora solo aparece cuando los parámetros crecen > 100 %, o si la puntuación se estanca, H1 se rechaza.

### H2 — El metabolismo aprendido supera al presupuesto fijo
> Un asignador que aprende qué operaciones financiar obtiene mejor relación capacidad/cómputo que un presupuesto fijo o que ejecutar siempre todo.

**Falsación:** si el metabolizador no mejora la métrica por MU frente a “ejecutar todo” y frente a “presupuesto fijo calibrado”, es un componente innecesario y debe eliminarse.

### H3 — La curiosidad por progreso supera a la curiosidad por novedad/sorpresa
> Seleccionar experiencias por progreso de aprendizaje produce más capacidades adquiridas por hora virtual que seleccionar por novedad o por sorpresa bruta.

**Falsación:** si la novedad o el azar igualan o superan, H3 se rechaza.

### H4 — La memoria estructurada con procedencia reduce el olvido y las muestras necesarias
> Registrar procedencia (observado/contado/inferido/hipótesis) y resolver contradicciones explícitamente mejora la retención y reduce el número de experiencias necesarias para una habilidad.

**Falsación:** si sin procedencia se obtiene el mismo rendimiento con menos costo, el mecanismo no se justifica.

### H5 — El sueño computacional mejora la retención a coste cero en vigilia
> La consolidación offline (replay + esquemas) mejora la retención a largo plazo sin aumentar el coste de la vigilia.

**Falsación:** si no hay mejora en retención, o si la mejora se explica solo por replay en línea, el componente se reduce a replay simple.

### H6 — El crecimiento modular con criterio económico es selectivo y beneficial
> Los módulos creados con la compuerta del Documento 3 §6 aportan mejora medible y su coste está justificado; el sistema no crece indefinidamente.

**Falsación:** si se crean módulos sin mejora estadísticamente distinguible, o si el número crece sin techo, el criterio falla.

---

## 2. Variables

| Tipo | Variable | Niveles / medición |
|---|---|---|
| Independiente (principal) | arquitectura | B1–B5 (ver §4) |
| Independiente (ablación) | componente activo | metabolismo sí/no, curiosidad LP/sorpresa/azar, procedencia sí/no, sueño sí/no, crecimiento sí/no |
| Dependiente (aprendizaje) | muestras hasta criterio | episodios y horas virtuales |
| Dependiente (memoria) | retención a 24 h y 72 h virtuales | % de acierto |
| Dependiente (autonomía) | iniciativas útiles / hora | ratio |
| Dependiente (eficiencia) | MU por decisión, CPU %, RAM pico | medido |
| Dependiente (crecimiento) | parámetros, módulos, Δ por módulo | conteo y medición |
| Control | semilla, hora virtual, versión del mundo, orden de tareas | fijado |
| Control | condición de hardware | misma máquina, misma carga |

**Regla:** ninguna comparación se hace entre ejecuciones con distinta versión del mundo o distinta semilla sin declararlo.

---

## 3. Batería de capacidades (medición común)

Cinco tareas estandarizadas, cada una con puntuación 0–100 y ejecución automática:

| Tarea | Qué mide | Procedimiento |
|---|---|---|
| T1 Denominación | asociar palabra oída → objeto correcto | 40 ensayos, objetos vistos y no vistos |
| T2 Recuerdo episódico | “¿dónde estaba X cuando pasó Y?” | 30 preguntas sobre episodios reales |
| T3 Predicción | anticipar el siguiente evento en rutina | 50 predicciones, top-1 y top-3 |
| T4 Habilidad | completar una secuencia de 3 pasos | 20 intentos, éxito binario |
| T5 Social | elegir a quién preguntar por un dato | 20 ensayos con agentes de distinta fiabilidad |

Puntuación global = media ponderada (pesos declarados *a priori*: T1 0,2; T2 0,25; T3 0,2; T4 0,2; T5 0,15). Los pesos se fijan antes de ver resultados y no se cambian; si se cambian, se reporta el cambio y ambas versiones.

---

## 4. Líneas base

| ID | Línea base | Qué es | Propósito |
|---|---|---|---|
| B1 | Agente de reglas | FSM + tabla de asociaciones, sin aprendizaje | techo “sin inteligencia” |
| B2 | Red pequeña convencional | PPO con MLP 64×64 sobre el mismo percepto | comparación estándar de RL |
| B3 | Memoria externa sin metabolismo | NÉMESIS sin C1 (ejecuta todo) | aísla el valor del metabolismo |
| B4 | Activación selectiva sin memoria estructurada | NÉMESIS con memoria plana (solo episodios) | aísla el valor de la semántica |
| B5 | NÉMESIS MCA integrada | arquitectura completa | hipótesis |

**Condiciones de equivalencia:** mismos perceptos, mismas acciones disponibles, mismo presupuesto de tiempo real por decisión (salvo B3, que por definición gasta más), mismas semillas y mismos episodios iniciales. B1 y B2 reciben el mismo número de horas virtuales, no el mismo número de gradientes.

**Justicia:** B2 tendrá ajuste de hiperparámetros permitido (búsqueda acotada, mismo presupuesto de cómputo que el ajuste de NÉMESIS). Si no se le permite, la comparación es inválida.

---

## 5. Experimentos

Cada experimento se ejecuta con **n = 10 semillas** independientes (mundo y inicialización). Es suficiente para detectar efectos grandes con un diseño pareado; **no** para efectos pequeños. Se declara esa limitación en cada informe.

### E1 — Adquisición y generalización de vocabulario (H1, H4)
- **Diseño:** 20 objetos nuevos introducidos por un NPC en 3 contextos (casa, escuela, tienda). Medición en T1 con objetos vistos y con variantes de color/posición.
- **Métrica:** ensayos hasta 80 % de acierto; acierto en variantes.
- **Éxito:** ≤ 15 exposiciones por objeto y ≥ 70 % en variantes, mejor que B1 y B2 (Wilcoxon pareado, p < 0,05, corrección Holm).
- **Fracaso:** > 40 exposiciones o generalización al azar.
- **Sesgo controlado:** el orden de presentación se aleatoriza; el NPC no repite la misma frase literal.

### E2 — Memoria episódica y recuperación (H4)
- **Diseño:** 200 episodios guionizados con lugar, participantes y un objeto clave. A las 24 h y 72 h virtuales, 30 preguntas.
- **Métrica:** exactitud, latencia de recuperación, calibración (ECE).
- **Éxito:** ≥ 60 % a 72 h y ECE ≤ 0,15; superior a B4.
- **Fracaso:** < 35 % o ECE > 0,3.

### E3 — Curiosidad (H3)
- **Diseño:** mismo mundo, tres políticas de selección de experiencia: LP (NÉMESIS), novedad, azar. 30 h virtuales.
- **Métrica:** número de affordances descubiertas, capacidades T1–T4 ganadas, diversidad de celdas visitadas, coste total.
- **Éxito:** LP descubre ≥ 25 % más affordances que novedad con coste ≤ 120 %.
- **Fracaso:** LP igual o peor, o descubre más pero a coste > 200 %.
- **Sesgo:** el mapa de celdas se define antes; no se ajusta después para favorecer a LP.

### E4 — Metabolismo (H2)
- **Diseño:** cuatro condiciones: (a) ejecutar todo, (b) presupuesto fijo calibrado, (c) metabolizador aprendido, (d) metabolizador con oráculo (techo). Mismas 30 h.
- **Métrica:** puntuación global / MU; MU por decisión; CPU media; RAM pico.
- **Éxito:** (c) ≥ 15 % mejor que (a) y (b) en puntuación por MU.
- **Fracaso:** (c) ≤ (b). En ese caso, C1 se sustituye por un presupuesto fijo y se documenta.

### E5 — Retención a largo plazo y olvido (H1, H5)
- **Diseño:** 5 fases secuenciales de 10 h (vocabulario → rutinas → social → habilidades → mixto). Evaluación de todas las fases al final de cada una.
- **Métrica:** matriz de retención, olvido medio, retroceso mínimo.
- **Éxito:** olvido medio ≤ 15 % y ninguna fase cae por debajo del 50 % de su pico.
- **Fracaso:** olvido > 30 % en cualquier fase o colapso de una fase temprana.

### E6 — Crecimiento modular (H6)
- **Diseño:** misma secuencia que E5, con y sin C4. Registro de cada módulo, su Δ y su costo.
- **Métrica:** módulos creados, Δ medio por módulo, % de módulos con Δ significativo, capacidad antes/después.
- **Éxito:** ≥ 70 % de módulos con IC 95 % de Δ > 0; techo respetado; mejora ≥ 10 % sobre “sin crecimiento”.
- **Fracaso:** < 50 % significativos o crecimiento sin techo → el criterio se revisa y se reporta.

### E7 — Sueño y consolidación (H5)
- **Diseño:** con sueño vs. sin sueño vs. sueño aleatorio (sin priorización). 40 h.
- **Métrica:** retención a 24/72 h, calibración, número de esquemas útiles (esquemas que mejoran T3).
- **Éxito:** +10 % de retención o +15 % de esquemas útiles, sin aumentar CPU de vigilia.
- **Fracaso:** sin diferencia → el sueño se reduce a replay en línea.

### E8 — Contradicción y procedencia (H4)
- **Diseño:** dos NPC informan valores incompatibles sobre 20 hechos; uno es fiable (80 %) y otro no (40 %). Se mide a quién cree y qué hace.
- **Métrica:** exactitud de la creencia final, número de verificaciones, calibración, daño (acciones basadas en `HYP`).
- **Éxito:** ≥ 70 % resuelve correctamente; 0 acciones irreversibles basadas en `HYP`; mejor que B4.
- **Fracaso:** ≤ 50 % o alguna acción insegura (esto último es fallo crítico, no estadístico).

### E9 — Eficiencia bajo perfil mínimo (transversal)
- **Diseño:** mismas 10 semillas en el perfil mínimo (4 núcleos, 8 GB, sin GPU).
- **Métrica:** CPU media y pico, RAM pico (RSS), latencia p95 por ciclo, tiempo real para 10 h virtuales, energía estimada (si hay medidor).
- **Éxito:** RAM pico ≤ 1 GB; CPU media ≤ 30 % de un núcleo a 60×; latencia p95 ≤ 100 ms.
- **Fracaso:** incumplir cualquiera → se recorta alcance, no se maquilla la métrica.

### E10 — Prueba de fuga de información
- **Diseño:** agente espía (clasificador simple) intenta predecir variables ocultas desde los paquetes de percepción.
- **Criterio:** AUC ≤ 0,55 en variables ocultas. Si se supera, **todos** los resultados que dependan de la percepción quedan invalidados hasta corregir la fuga.

---

## 6. Métricas y definiciones

- **Muestras hasta criterio:** número de exposiciones necesarias para alcanzar el umbral, con límite superior declarado.
- **Retención:** `R = (Acc_post − Acc_azar) / (Acc_pico − Acc_azar)`.
- **Olvido:** `F = max(0, Acc_pico − Acc_post)` promediado.
- **Iniciativa útil:** proporción de acciones autoiniciadas que producen información nueva o avanzan un objetivo declarado, juzgadas por un criterio automático (no por un humano que “vea intención”).
- **Eficiencia:** `capacidad / MU` y `capacidad / MB`.
- **Calibración:** ECE con 10 bins.
- **Coste de crecimiento:** `Δcapacidad / (Δparámetros + ΔMB + ΔMU)`.

**Prohibido como métrica primaria:** fluidez de diálogo, longitud de respuestas, “naturalidad”, juicio humano de inteligencia sin rúbrica.

---

## 7. Criterios de éxito y fracaso del proyecto

| Nivel | Éxito | Fracaso |
|---|---|---|
| Componente | mejora medida y replicada en 2 de 3 experimentos con IC | no supera su ablación |
| Hipótesis | H1–H6 con la dirección predicha y p < 0,05 corregido | dirección contraria o nula |
| Proyecto | H1 y al menos 2 de H2–H6 confirmadas | H1 rechazada, o ningún componente supera su ablación |

**Un fracaso de componente es un resultado publicable**, no un motivo para redefinir la métrica. El proyecto se considera exitoso si produce conclusiones claras, aunque sean negativas.

---

## 8. Estadística

- Comparaciones pareadas por semilla; Wilcoxon signed-rank si no hay normalidad; t pareada si la hay (verificado con Shapiro-Wilk).
- Corrección de comparaciones múltiples: Holm-Bonferroni dentro de cada familia de experimentos.
- Tamaño del efecto: diferencia de medias con IC bootstrap al 95 % (10.000 remuestreos).
- Reporte obligatorio: n, mediana, IQR, valor p, tamaño del efecto, y **todos** los seeds (no solo los mejores).
- **No** se eliminan outliers sin criterio predefinido; si se eliminan, se reporta con y sin.
- **No** se para un experimento al ver significación (no *optional stopping*).

---

## 9. Sesgos y su control

| Sesgo | Cómo se manifiesta | Control |
|---|---|---|
| Selección de escenarios | usar solo los fáciles | batería fija antes de ver resultados |
| Ajuste de métricas | cambiar pesos tras ver datos | pre-registro de pesos |
| Semillas favorables | reportar la mejor | n=10, todas reportadas |
| Comparación injusta | B2 sin ajuste | mismo presupuesto de ajuste |
| Fuga de información | el cerebro “sabe” de más | E10 obligatorio |
| Antropomorfización | juzgar “parece que entiende” | métricas automáticas |
| Complejidad creciente | añadir mecanismos hasta que algo funcione | congelar arquitectura entre experimentos |
| Sobreajuste al mundo | funciona solo en “Barrio de los Álamos” | E5 con variantes de layout y NPC |
| Coste oculto | contar solo CPU activa | medir CPU total y RAM pico |

---

## 10. Reproducibilidad

Cada ejecución guarda: `git commit` (cuando exista código), semilla, configuración completa, versión del mundo, `nemo.db` final, `run.jsonl`, y un manifiesto con hashes. Un script `reproduce.sh` debe regenerar la tabla de resultados de un experimento. Sin esto, un resultado no cuenta.

**Limitación actual:** no hay código todavía; este plan define qué deberá registrar la implementación desde el primer commit.

---

## 11. Calendario experimental (orden, no fechas)

1. E10 (fuga) — antes que nada, porque invalida todo.
2. E9 (eficiencia base) — establece el presupuesto real.
3. E1, E2 — capacidades básicas.
4. E4 (metabolismo) — decide si C1 sobrevive.
5. E3 (curiosidad).
6. E7 (sueño).
7. E6 (crecimiento).
8. E8 (contradicción).
9. E5 (retención larga) — al final, porque requiere todas las fases.

**Regla de poda:** si E4 muestra que el metabolizador no aporta, se elimina antes de E3; no se arrastra un componente muerto al resto del programa.

---

## 12. Qué resultado haría abandonar la hipótesis

Sea explícito desde ahora, para no racionalizar después:

- Si la puntuación global crece solo cuando los parámetros crecen al menos proporcionalmente (H1 falsada en la dirección fuerte).
- Si la memoria estructurada no supera a una red pequeña con replay en retención y muestras (H4 falsada).
- Si el metabolizador no supera a “ejecutar todo” en capacidad por MU (H2 falsada).
- Si la curiosidad por progreso no supera al azar en descubrimiento de affordances (H3 falsada).

En cualquiera de esos casos, la recomendación técnica sería: **reducir NÉMESIS a “memoria episódica + replay + predictor pequeño”** y abandonar la tesis del metabolismo como contribución central. Esa es una salida honesta y todavía útil.
