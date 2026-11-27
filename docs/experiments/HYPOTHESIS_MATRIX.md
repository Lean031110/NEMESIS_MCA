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
| **H1** | La capacidad funcional crece con la experiencia mientras el **coste activo por decisión** (parámetros, CPU, latencia, RSS) permanece acotado; el **almacenamiento** puede crecer de forma lineal, con un límite declarado y una política de compresión y retención. | Memoria estructurada + replay + predictor fijo. | Horas virtuales: **0 → 50 h en E5**, 100 h en la campaña confirmatoria (F5). | Puntuación de batería (0–100); parámetros; RSS; CPU amortizada por decisión; p95/p99 de latencia; bytes de BD (caliente y frío, reportados aparte). | E5 + E9 + E1/E2. | B1 reglas, B2 PPO-MLP, B4 memoria plana. | **Definición operativa en §2.1:** C1 crecimiento `(S(50) − S(0))/S(0) ≥ 0,30` **y** C2 ventaja `S(50) − S_B4(50) ≥ +10 puntos`; con parámetros constantes (10.499), RSS ≤ 700 MB, CPU amortizada sin pendiente > +10 % por 10 h (IC 95 %), p95 ≤ 120 ms, y batería conservada tras la compactación (caída ≤ 5 puntos). | La mejora aparece solo si los parámetros crecen ≥ 100 %; o C1 o C2 fallan; o el coste activo por decisión crece con la experiencia; o la batería no se conserva tras la compactación. |
| **H2** | Asignar cómputo de forma adaptativa obtiene más capacidad por recurso que ejecutar todo o que un presupuesto fijo. | C1: coste medido, knapsack exacto, UCB con atribución diferida. | Política de asignación: todo / fijo / adaptativo / oráculo. | Capacidad; CPU amortizada por decisión; p95 y p99 de pared; RSS. | E4. | A todo, B fijo, D oráculo. | **Regla conjunta (R-06, detalle en `ARCHITECTURE` §5.8):** puertas G1 (`p95 ≤ 120 ms`, `p99 ≤ 250 ms`, `p95_C ≤ p95_B + 10 ms`) y G2 (`RSS ≤ 700 MB` y `≤ RSS_B + 10 %`) cerradas, y **o** S1 (`capacidad_C ≥ capacidad_B + 10 puntos` **y** `CPU_C ≤ CPU_B + 5 %`) **o** S2 (`CPU_C ≤ 0,75·CPU_B` **y** `capacidad_C ≥ capacidad_B − 5 puntos`); lo mismo frente a A. | C no cumple G1 ∧ G2 ∧ (S1 ∨ S2) frente a B, o D no supera a B (no hay señal que explotar). |
| **H3** | Seleccionar experiencias por progreso de aprendizaje produce más capacidad por hora que novedad, sorpresa o azar. | C2: LP sobre pérdida, contracción, control de aleatorio. | Política de curiosidad: LP / novedad / sorpresa / azar / oráculo. | Affordances descubiertas por hora; capacidad T1–T4; coste. | E3 (+ E3b con estímulo ruidoso). | Novedad, sorpresa, azar. | ≥ 25 % más affordances por hora con coste ≤ 120 %. | LP ≤ novedad o azar, o persigue el estímulo ruidoso. |
| **H4** | La **procedencia tipada** añade valor sobre estructurar la memoria: mejora retención y resolución de contradicciones frente al mismo esquema sin procedencia. | M2 + M3: creencias con `OBS/TOLD/INF/HYP/CONTRA`, resolución explícita. | Cuatro brazos con el mismo esquema y recuperación: plana / estructurada sin procedencia / estructurada con procedencia / procedencia permutada (E8). | Retención a 24/72 h; contradicciones resueltas; calibración; acciones basadas en `HYP`. | E2 + E8 + E1. | M-flat, M-struct-noprov, M-struct-scram. | ≥ 10 puntos de retención y ≥ 70 % de contradicciones resueltas **frente a M-struct-noprov**; M-struct-scram no supera a M-struct-noprov en más de 3 puntos. | Con procedencia se obtiene lo mismo que sin ella, o la mejora se explica por estructurar (M-struct-noprov ya la logra). |
| **H5** | La consolidación offline mejora la retención sin aumentar la CPU ni la latencia de vigilia. | C6: replay priorizado + esquemas MDL. | Consolidación: ninguna / replay en línea / sueño priorizado / sueño aleatorio. | Retención 24/72 h; esquemas útiles; CPU de vigilia; p95. | E7. | Sin sueño; sueño aleatorio. | +10 % retención o +15 % esquemas útiles, con CPU de vigilia no mayor. | Sin diferencia, o la mejora se explica solo por replay en línea, o aumenta la CPU de vigilia. |
| **H6** | Crear módulos solo cuando una mejora persistente paga sus restricciones de latencia y memoria produce capacidad que no se obtiene con memoria o replay. | C4: IC bootstrap, restricciones separadas, techo, reversión. | Crecimiento: sin / con compuerta / crecimiento indiscriminado. | Δcapacidad en evaluación independiente; latencia; RAM; nº de módulos. | E6 (**fuera del MVP**). | Sin crecimiento; memoria/replay extra; crecimiento sin compuerta. | ≥ 70 % de módulos con IC 95 % de Δ > 0; mejora ≥ 10 % sobre «sin crecimiento» y sobre «memoria/replay extra»; techo respetado. | Módulos con Δ no distinguible de 0, o mejora reproducible sin módulo, o crecimiento sin techo. |

---

### 2.1 Definición operativa de H1 (F3-07)

H1 no se prueba con una frase: se prueba con una comparación pre-registrada entre dos puntuaciones medidas en el mismo protocolo. Las dos condiciones son conjuntas y ninguna se puede sustituir por la otra.

| # | Cantidad | Cómo se define | Valor exigido |
|---|---|---|---|
| 1 | **Puntuación de referencia a 0 h**, `S(0)` | batería T1–T3 evaluada al agente **antes de cualquier experiencia**, con su repertorio inicial y sin episodios. Es el cero del crecimiento, no el azar | se mide; se reporta con IC |
| 2 | **Puntuación a 50 h**, `S(50)` | mismo protocolo, checkpoint de E5 (50 h virtuales, 5 fases) | `(S(50) − S(0))/S(0) ≥ 0,30` (C1) |
| 3 | **Puntuación a 100 h**, `S(100)` | mismo protocolo extendido, checkpoint de F5 (10 fases) | `(S(100) − S(0))/S(0) ≥ 0,30` (C1), endpoint primario confirmatorio |
| 4 | **Baseline**, `S_B4(h)` | NÉMESIS con memoria plana (B4) en el mismo `world_hash`, la misma semilla y las mismas horas | `S(h) − S_B4(h) ≥ +10 puntos` (C2), a 50 h y a 100 h |
| 5 | **Mejora mínima** | C1 **y** C2, ambas | +30 % sobre el cero propio **y** +10 puntos sobre el baseline |
| 6 | **Capacidad antes/después de compactar** | batería inmediatamente antes y después de la transición forzada `GIST → SCHEMA_REF → ARCHIVED` de la mitad de menor saliencia (fase 3 de E5, y de nuevo a las 100 h) | caída ≤ 5 puntos en cada compactación |
| 7 | **Pendientes** | regresión por bloques de 200 ciclos sobre 5 checkpoints (0, 10, 20, 35, 50 h) con IC bootstrap por bloques (`RESOURCE_BUDGET` §5.5) | CPU amortizada: cambio por 10 h < +10 %; RSS < +2 MB/10 h |
| 8 | **Límite de crecimiento** | bytes calientes vs. proyección; frío vs. techo | caliente ≤ 2× proyección (14 MB a 50 h; si se cruza, compactar); frío ≤ 1 GB a 100 h |

**Por qué C1 y C2 no son lo mismo.** C1 dice «aprendió algo desde cero»; C2 dice «aprendió **más** que una memoria plana con el mismo presupuesto». Una arquitectura puede cumplir C1 por maduración del predictor y no cumplir C2 porque la memoria estructurada no aporta nada. Exigir las dos evita declarar H1 con la mitad de la evidencia.

**Qué NO prueba H1.** Que los parámetros se mantengan constantes en 10.499 **no es evidencia**: está fijado por diseño y no puede fallar. La evidencia es que la capacidad suba **y** que el coste activo no suba a la vez. Escribir «H1 se cumple porque los parámetros no crecieron» sería presentar una constante como resultado.

**Reparto entre E5 y F5.** E5 (n = 5, 50 h) produce la trayectoria, la desviación típica pareada y el efecto mínimo detectable real; **no decide**. F5 (n = 34, 100 h) es la campaña confirmatoria y su endpoint primario es `S(100)` frente a `S_B4(100)`, con C1 y C2 congeladas de antemano. Si en F5 el propietario quiere decidir también a 50 h, se declara como endpoint secundario pre-registrado, no como el primario.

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
| Indeterminado (IC anchos) | el diseño no tuvo potencia | no concluir; repetir con n ≥ 34 para las primarias, n = 50 o 56 si se confirman las secundarias (§5.6), o rediseñar |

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

**Por qué una secuencia fija y no Holm sobre seis.** Porque las comparaciones que deciden la tesis son dos y no deben pagar la corrección de cuatro hipótesis mecanísticas. Con Holm sobre seis, el umbral más pequeño es α/6 = 0,0083 y la potencia de cada contraste individual cae; además el resultado de la familia depende de cuántas secundarias sean verdaderas, de modo que la potencia de H1 quedaría condicionada por H3–H6. La secuencia fija controla el error de tipo I de la familia primaria sin repartir α entre hipótesis que no son confirmatorias.

### 5.2 Cálculo con t no central [CALC]

La revisión anterior usaba la aproximación normal `n ≈ (z_{1−α/2} + z_{1−β})²/d_z²`, que sobreestima la potencia con muestras pequeñas. El mínimo exigible es la **t no central** bilateral, `T' ~ t_{n−1}(δ)`, `δ = d_z·√n`: `potencia = P(T' > t_{1−α/2,n−1}) + P(T' < −t_{1−α/2,n−1})`. Los valores siguientes se calcularon por integración numérica de la distribución t no central (cuadratura de Simpson sobre la densidad chi, 1.200 nodos; error < 10⁻⁶) y no copiando una tabla.

| `d_z` | n para 0,80 (α = 0,05) | Potencia n = 5 | n = 10 | n = 34 |
|---:|---:|---:|---:|---:|
| 1,3 | 7 | 0,594 | 0,954 | ≈ 1,000 |
| 0,9 | 12 | 0,339 | 0,717 | 0,999 |
| 0,6 | 24 | 0,181 | 0,396 | 0,924 |
| 0,5 | **34** | 0,141 | 0,293 | **0,808** |
| 0,4 | 52 | 0,108 | 0,205 | 0,620 |
| 0,3 | 90 | 0,082 | 0,136 | 0,397 |

**Coste de la corrección de multiplicidad** (t no central, α bilateral):

| `d_z` | n con α/4 = 0,0125 | n con α/6 = 0,00833 | Potencia n = 34, α/4 | n = 34, α/6 |
|---:|---:|---:|---:|---:|
| 0,9 | 17 | 19 | 0,994 | 0,990 |
| 0,6 | 35 | 38 | 0,798 | 0,750 |
| 0,5 | **48** | **52** | 0,610 | 0,549 |
| 0,4 | 73 | 80 | 0,392 | 0,334 |

Las cifras de referencia del propietario (n = 34, α = 0,05 → 0,81; α = 0,0125 → 0,61; α = 0,00833 → 0,55; n = 34, 48, 52 para 0,80) coinciden con este cálculo: 0,808 / 0,610 / 0,549 y 34 / 48 / 52. La aproximación normal daba 0,83, 0,66, 0,61 y `n = 32`: sobreestimaba la potencia entre 0,02 y 0,06 y redondeaba el tamaño hacia abajo.

### 5.3 Qué justifica y qué no justifica n = 34

- **Justifica** las dos comparaciones primarias en secuencia fija a α = 0,05: potencia **0,808** para `d_z = 0,5` (no 0,83: esa cifra era normal).
- **No justifica** declarar confirmatoria la familia secundaria con α/4 o α/6: con n = 34 la potencia por contraste es 0,610 (α/4) y 0,549 (α/6). Para 0,80 hacen falta **n = 48** (α/4) y **n = 52** (α/6).
- **Tampoco** autoriza a decir «Holm = prueba con α/4»: el procedimiento Holm completo tiene más potencia que su primer paso porque los contrastes siguientes se prueban con umbrales mayores. La simulación de §5.6 da 0,76 por hipótesis (m = 4) y 0,73 (m = 6) con n = 34, no 0,61. Ninguna de las dos cifras es la potencia de la familia: son potencias marginales.
- Por tanto: n = 34 se conserva como **hipótesis de planificación de las comparaciones primarias**. La familia secundaria queda **exploratoria** a n = 34 (§5.6) y su tamaño confirmatorio es una decisión del propietario, no un supuesto. **La cifra no se infla para conservar la potencia: se declara la potencia real y se cambia el estatus de la familia.**

### 5.4 El piloto de cinco semillas: qué efecto mínimo detecta

Con n = 5, α = 0,05 bilateral y t no central:

| Cantidad | Valor |
|---|---|
| Efecto mínimo detectable con potencia 0,80 | **`d_z ≈ 1,68`** |
| Efecto con potencia 0,50 | `d_z ≈ 1,15` |
| Potencia para `d_z = 0,5` | **0,141** |
| Semiancho del IC 95 % de la diferencia, en unidades `d_z` | ≈ 1,24 (`t_{0,975;4}/√5 = 2,776/2,236`) |

La versión anterior daba `d_z ≈ 1,25` y potencia 0,20: ambos venían de la aproximación normal y eran optimistas. Con la t no central, el piloto solo detecta efectos **más** que enormes. Se reporta como **estimación exploratoria** con su intervalo; **nunca** como resultado confirmatorio, y un intervalo estrecho por casualidad no lo convierte en confirmatorio.

### 5.5 Apareamiento de semillas y fallos técnicos

1. **Misma semilla en todos los brazos.** `world_seed`, layout de objetos, horario y `rng` de error de los NPC, orden de tareas y orden de los ítems de evaluación. La semilla es el bloque; el brazo es el tratamiento.
2. **Análisis principal predefinido:** t pareada sobre las diferencias por semilla. **Sensibilidad predefinida:** Wilcoxon de rangos con signo y bootstrap de 10.000 remuestreos. La normalidad de las diferencias se reporta como descriptiva y **no** se usa para elegir la prueba después de ver los datos.
3. **Fallos técnicos:** una corrida se excluye solo si (a) se interrumpe antes del 10 % del horizonte, (b) el manifiesto (`build_hash`, `world_hash`, `config_hash`) no coincide con el pre-registrado, (c) la calibración deriva más del 20 %, o (d) se descartan más del 1 % de ciclos por `obs/2` inválido. La regla es independiente del resultado.
4. **Sustitución:** las semillas de reemplazo se extraen en el orden de una lista pre-generada; se reporta cuántas se usaron y por qué. Se incluye un análisis de sensibilidad con todas las corridas, incluidas las fallidas, cuando existan datos parciales.
5. **Prohibido:** contar ventanas, episodios o repeticiones de una misma ejecución como semillas independientes para aumentar n.

### 5.6 Familia secundaria: simulación del procedimiento Holm completo (F3-04)

No se afirma nada sobre la potencia de Holm a partir de α/4 o α/6: se simula el procedimiento completo. Protocolo, declarado para que sea reproducible:

| Parámetro | Valor |
|---|---|
| Procedimiento | Holm step-down sobre m contrastes pareados; se rechaza `H_(k)` si `p_(k) ≤ α/(m−k+1)`, α = 0,05 |
| Tamaños de efecto | `d_z = 0,5` para las hipótesis con efecto; 0 para las nulas |
| Correlación entre contrastes | **positiva fuerte ρ = 0,5** y **débil ρ = 0,2** (factor común entre semillas: `X_j = √ρ·F + √(1−ρ)·E_j + δ_j√n`) |
| Escenarios | (a) ninguna secundaria con efecto; (b) todas con efecto; (c) solo una con efecto |
| Simulaciones | 20.000 por celda (8.000 en el barrido de n) |
| Estadístico | `z` normal por contraste (la simulación calibra el **procedimiento de multiplicidad**; la potencia de los contrastes primarios se calcula con t no central en §5.2) |
| Criterios de éxito | FWER ≤ 0,05 en (a); potencia **marginal** por hipótesis en (b); potencia de la única verdadera en (c); y, si se quiere afirmar la familia entera, P(rechazar **todas**) ≥ 0,80 |

**Resultados (n = 34, α = 0,05, 20.000 simulaciones):**

| m | ρ | FWER con todo nulo | Potencia marginal, todas con efecto | P(rechazar todas) | Potencia de la única verdadera |
|---:|---:|---:|---:|---:|---:|
| 4 | 0,2 | 0,046 | 0,761 | 0,499 | 0,664 |
| 4 | 0,5 | 0,040 | 0,751 | 0,580 | 0,663 |
| 6 | 0,2 | 0,048 | 0,726 | 0,377 | 0,605 |
| 6 | 0,5 | 0,040 | 0,711 | 0,489 | 0,610 |

**Qué se sigue de aquí.**

1. El control de tipo I es correcto (FWER ≈ α, algo conservador con correlación positiva).
2. La potencia marginal de Holm a n = 34 (0,71–0,76) es **mayor** que la de una prueba con α/4 (0,61) y **menor** que 0,80. Depende del escenario y de la correlación: no es un número único.
3. La probabilidad de rechazar **toda** la familia es solo 0,38–0,58. Si la afirmación que se quiere hacer es «las cuatro (o seis) se sostienen», n = 34 no basta:

| Criterio | m = 4 | m = 6 |
|---|---:|---:|
| Potencia marginal ≥ 0,80 | n ≈ 36 | n ≈ 40 |
| P(rechazar todas) ≥ 0,80 | **n ≈ 50** | **n ≈ 56** |

4. **Decisión de diseño:** a n = 34 la familia H3–H6 se declara **exploratoria**, con sus IC y sin corrección interpretativa, y no se usa para afirmar la tesis. Convertirla en confirmatoria exige una campaña con el tamaño de la tabla anterior y el criterio que elija el propietario (`CLOSURE_REPORT` §11.13).

### 5.7 Secuencia de las pruebas primarias (F3-05)

La frase «H2 se prueba si H1 se rechaza» era ambigua: no distinguía entre rechazar una hipótesis sustantiva y rechazar una hipótesis nula. Definición completa:

| | P1 (H1) | P2 (H2) |
|---|---|---|
| **Hipótesis nula** | `H0₁: Δcapacidad = 0` (diferencia pareada media entre NÉMESIS y B4 en `S(100)`, con C1 y C2 expresadas como dos pruebas conjuntas: `H0₁a: (S−S(0))/S(0) ≤ 0,30` y `H0₁b: S − S_B4 ≤ 10`) | `H0₂: Δcapacidad = 0` **y** `H0₂': ΔCPU = 0` frente a B (regla conjunta de H2) |
| **Hipótesis alternativa** | `H1₁: Δcapacidad > 0` con C1 y C2 simultáneamente | `H1₂:` se cumple G1 ∧ G2 ∧ (S1 ∨ S2) frente a B |
| **Qué significa rechazar** | que la mejora observada es incompatible con «no hay mejora» al nivel pre-registrado, **no** que la arquitectura sea buena | que la diferencia en capacidad **o** en CPU es incompatible con la nula **y** que la puerta correspondiente se cumple; no que C1 sea causalmente responsable |
| **Cuándo se ejecuta P2** | siempre (es la primaria de la tesis) | **solo si P1 rechaza**. Si P1 no rechaza, P2 no se ejecuta y no se reporta como prueba |
| **Control de tipo I** | α = 0,05 bilateral, familia primaria de dos en secuencia fija | α = 0,05 bilateral, condicionado a P1; el gasto global de la familia es ≤ 0,05 |
| **Si P1 no rechaza** | se declara H1 no sostenida (o indeterminada si el IC es ancho) y **no** se prueba H2 | se reporta «no ejecutada por secuencia», nunca «H2 falsada» |

**Reglas de lenguaje, vinculantes.** «Rechazar H1» significa rechazar `H0₁`; nunca se escribe «rechazar la hipótesis» para referirse a la sustantiva. Un resultado no significativo no es evidencia de la nula: se reporta el IC y se distingue «no sostenida» de «falsada» con el criterio de §2 (C1/C2 y el IC de la diferencia).

**Multiplicidad de C1 y C2.** Son dos condiciones conjuntas de la misma prueba, no dos pruebas: se rechaza `H0₁` solo si ambas se cumplen, y no se reparte α entre ellas. El precio es que la potencia de P1 es menor que la de una sola comparación; se reporta la potencia de la conjunción en E5 (estimada) y en F5 (observada).

### 5.8 De `d_z` a la importancia práctica (F3-06)

`d_z = 0,5` no es un umbral de importancia: es una convención de tamaño. La cadena que las conecta es explícita y **no** supone equivalencia entre puntos y desviaciones típicas:

1. **Umbral de importancia, fijado antes de los datos:** +10 puntos de batería sobre B4 (C2) y +30 % sobre `S(0)` (C1). Estos son los números que deciden.
2. **`d_z` depende de la varianza, que no se conoce:** `d_z = Δ/SD_diff`. Con Δ = 10 puntos, `d_z = 0,5` implica `SD_diff = 20 puntos`; `d_z = 1,0` implica `SD_diff = 10 puntos`. **No se puede asumir `SD_diff`.**
3. **El piloto estima `SD_diff`** (n = 5, IC bootstrap) y con ella se fija el `d_z` que se usará para dimensionar F5. La regla anti-sesgo: el numerador es siempre el umbral de importancia Δ = 10 puntos, **nunca el efecto observado en el piloto**. Si el piloto muestra un efecto mayor, no se usa para reducir n.
4. **Si `SD_diff` del piloto es alta**, el `d_z` resultante baja y n sube: con `SD_diff = 20` → `d_z = 0,5` → n = 34; con `SD_diff = 25` → `d_z = 0,4` → n = 52; con `SD_diff = 14` → `d_z = 0,71` → n ≈ 18. La tabla de §5.2 da el tamaño para cualquier valor intermedio.
5. **Si el tamaño resultante supera 60 semillas**, el propietario decide entre ampliar la campaña o aceptar menor potencia con un IC más ancho; no se recorta el umbral para que quepa.
6. El piloto **puede** estimar `SD_diff`, pero **no** puede fijar Δ: si al ver los datos se cambiara Δ, el pre-registro quedaría invalidado.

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
- Presentar la familia secundaria como confirmatoria a n = 34: es exploratoria (§5.6).
- Sustituir «no se rechazó» por «se demostró que no hay efecto».
- Declarar H1 con una sola de sus dos condiciones (C1 o C2), o con la constancia de parámetros como evidencia.
- Comparar brazos de H2 sin la puerta de CPU o sin la de latencia: la regla es conjunta (`ARCHITECTURE` §5.8).
