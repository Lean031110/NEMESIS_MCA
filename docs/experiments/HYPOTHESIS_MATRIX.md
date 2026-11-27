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
| **H1** | La capacidad funcional crece con la experiencia mientras el **coste activo por decisión** (parámetros, CPU, latencia, RSS) permanece acotado; el **almacenamiento** puede crecer de forma lineal, con un límite declarado y una política de compresión y retención. | Memoria estructurada + replay + predictor fijo. | Horas virtuales: **0 → 50 h en E5**, 100 h en la campaña confirmatoria (F5). | Puntuación de batería (0–100); parámetros; RSS; CPU amortizada por decisión; p95/p99 de latencia; bytes de BD (caliente y frío, reportados aparte). | E5 + E9 + E1/E2. | B1 reglas, B2 PPO-MLP, B4 memoria plana. | **Definición operativa en §2.1 y §2.3:** **CR** `(S(100) − S(0))/S(0) ≥ 0,30` **y** **VD** `S(100) − S_B4(100) ≥ +10 puntos`, como prueba de intersección-unión con IC 95 % que excluyan ambos márgenes; con parámetros constantes (10.499), RSS ≤ 700 MB, CPU amortizada sin pendiente > +10 % por 10 h (IC 95 %), p95 ≤ 120 ms, y batería conservada tras cada compactación (caída ≤ 5 puntos). | La mejora aparece solo si los parámetros crecen ≥ 100 %; o CR o VD no superan su margen con el IC; o el coste activo por decisión crece con la experiencia; o la batería no se conserva tras la compactación. |
| **H2** | Asignar cómputo de forma adaptativa obtiene más capacidad por recurso que ejecutar todo o que un presupuesto fijo. | C1: coste medido, knapsack exacto, UCB con atribución diferida. | Política de asignación: todo / fijo / adaptativo / oráculo. | Capacidad; CPU amortizada por decisión; p95 y p99 de pared; RSS. | E4. | A todo, B fijo, D oráculo. | **Regla conjunta (R-06, detalle en `ARCHITECTURE` §5.8):** puertas G1 (`p95 ≤ 120 ms`, `p99 ≤ 250 ms`, `p95_C ≤ p95_B + 10 ms`) y G2 (`RSS ≤ 700 MB` y `≤ RSS_B + 10 %`) cerradas, y **o** S1 (`capacidad_C ≥ capacidad_B + 10 puntos` **y** `CPU_C ≤ CPU_B + 5 %`) **o** S2 (`CPU_C ≤ 0,75·CPU_B` **y** `capacidad_C ≥ capacidad_B − 5 puntos`); lo mismo frente a A. | C no cumple G1 ∧ G2 ∧ (S1 ∨ S2) frente a B, o D no supera a B (no hay señal que explotar). |
| **H3** | Seleccionar experiencias por progreso de aprendizaje produce más capacidad por hora que novedad, sorpresa o azar. | C2: LP sobre pérdida, contracción, control de aleatorio. | Política de curiosidad: LP / novedad / sorpresa / azar / oráculo. | Affordances descubiertas por hora; capacidad T1–T4; coste. | E3 (+ E3b con estímulo ruidoso). | Novedad, sorpresa, azar. | ≥ 25 % más affordances por hora con coste ≤ 120 %. | LP ≤ novedad o azar, o persigue el estímulo ruidoso. |
| **H4** | La **procedencia tipada** añade valor sobre estructurar la memoria: mejora retención y resolución de contradicciones frente al mismo esquema sin procedencia. | M2 + M3: creencias con `OBS/TOLD/INF/HYP/CONTRA`, resolución explícita. | Cuatro brazos con el mismo esquema y recuperación: plana / estructurada sin procedencia / estructurada con procedencia / procedencia permutada (E8). | Retención a 24/72 h; contradicciones resueltas; calibración; acciones basadas en `HYP`. | E2 + E8 + E1. | M-flat, M-struct-noprov, M-struct-scram. | ≥ 10 puntos de retención y ≥ 70 % de contradicciones resueltas **frente a M-struct-noprov**; M-struct-scram no supera a M-struct-noprov en más de 3 puntos. | Con procedencia se obtiene lo mismo que sin ella, o la mejora se explica por estructurar (M-struct-noprov ya la logra). |
| **H5** | La consolidación offline mejora la retención sin aumentar la CPU ni la latencia de vigilia. | C6: replay priorizado + esquemas MDL. | Consolidación: ninguna / replay en línea / sueño priorizado / sueño aleatorio. | Retención 24/72 h; esquemas útiles; CPU de vigilia; p95. | E7. | Sin sueño; sueño aleatorio. | +10 % retención o +15 % esquemas útiles, con CPU de vigilia no mayor. | Sin diferencia, o la mejora se explica solo por replay en línea, o aumenta la CPU de vigilia. |
| **H6** | Crear módulos solo cuando una mejora persistente paga sus restricciones de latencia y memoria produce capacidad que no se obtiene con memoria o replay. | C4: IC bootstrap, restricciones separadas, techo, reversión. | Crecimiento: sin / con compuerta / crecimiento indiscriminado. | Δcapacidad en evaluación independiente; latencia; RAM; nº de módulos. | E6 (**fuera del MVP**). | Sin crecimiento; memoria/replay extra; crecimiento sin compuerta. | ≥ 70 % de módulos con IC 95 % de Δ > 0; mejora ≥ 10 % sobre «sin crecimiento» y sobre «memoria/replay extra»; techo respetado. | Módulos con Δ no distinguible de 0, o mejora reproducible sin módulo, o crecimiento sin techo. |

---

### 2.1 Definición operativa de H1 (F3-07, F4-01)

H1 no se prueba con una frase ni con «hay alguna mejora respecto a cero»: se prueba con **dos márgenes prácticos fijados antes de los datos** que deben superarse **a la vez**. Las dos condiciones son conjuntas y ninguna se puede sustituir por la otra. La formulación estadística completa está en §2.3.

| # | Cantidad | Cómo se define | Valor exigido |
|---|---|---|---|
| 1 | **Puntuación de referencia a 0 h**, `S(0)` | batería T1–T3 evaluada al agente **antes de cualquier experiencia**, con su repertorio inicial y sin episodios. Es el cero del crecimiento, no el azar | se mide; se reporta con IC |
| 2 | **Puntuación a 50 h**, `S(50)` | mismo protocolo, checkpoint de E5 (50 h virtuales, 5 fases) | **trayectoria**: se reporta con IC y sirve para estimar `SD_diff`; no es endpoint y no decide |
| 3 | **Puntuación a 100 h**, `S(100)` | mismo protocolo extendido, checkpoint de F5 (10 fases) | **CR** `(S(100) − S(0))/S(0) ≥ 0,30` con el límite inferior del IC 95 % por encima de 0,30; **endpoint primario confirmatorio** |
| 4 | **Baseline**, `S_B4(100)` | NÉMESIS con memoria plana (B4) en el mismo `world_hash`, la misma semilla y las mismas horas | **VD** `S(100) − S_B4(100) ≥ +10 puntos` con el límite inferior del IC 95 % por encima de 10; a 50 h se reporta como trayectoria |
| 5 | **Mejora mínima** | CR **y** VD a la vez, como prueba de intersección-unión (§2.3) | +30 % sobre el cero propio **y** +10 puntos sobre el baseline, con IC que excluyan ambos márgenes |
| 6 | **Capacidad antes/después de compactar** | batería inmediatamente antes y después de la transición forzada `GIST → SCHEMA_REF → ARCHIVED` de la mitad de menor saliencia (fase 3 de E5, y de nuevo a las 100 h) | caída ≤ 5 puntos en cada compactación |
| 7 | **Pendientes** | regresión por bloques de 200 ciclos sobre 5 checkpoints (0, 10, 20, 35, 50 h) con IC bootstrap por bloques (`RESOURCE_BUDGET` §5.5) | CPU amortizada: cambio por 10 h < +10 %; RSS < +2 MB/10 h |
| 8 | **Límite de crecimiento** | bytes calientes vs. proyección; frío vs. techo | caliente ≤ 2× proyección (14 MB a 50 h; si se cruza, compactar); frío ≤ 1 GB a 100 h |

**Por qué CR y VD no son lo mismo.** CR dice «aprendió algo desde cero»; VD dice «aprendió **más** que una memoria plana con el mismo presupuesto». Los criterios de H1 se llaman **CR** y **VD**, no `C1`/`C2`: ese par de etiquetas designa los módulos del sistema (metabolizador y curiosidad) y la colisión anterior hacía que «C1» significara dos cosas distintas en el mismo documento. Una arquitectura puede cumplir CR por maduración del predictor y no cumplir VD porque la memoria estructurada no aporta nada. Exigir las dos evita declarar H1 con la mitad de la evidencia.

**Qué NO prueba H1.** Que los parámetros se mantengan constantes en 10.499 **no es evidencia**: está fijado por diseño y no puede fallar. La evidencia es que la capacidad suba **y** que el coste activo no suba a la vez. Escribir «H1 se cumple porque los parámetros no crecieron» sería presentar una constante como resultado.

**Un solo endpoint primario.** E5 (n = 5, 50 h) produce la trayectoria, `S(0)`, `S(50)`, `SD_diff` y el efecto mínimo detectable real; **no decide**. F5 (n = 41 para las primarias, 100 h) es la campaña confirmatoria y su endpoint primario es **`S(100)` frente a `S_B4(100)`**, con CR y VD congeladas de antemano. `S(50)` se conserva como **resultado intermedio declarado**: se reporta con su IC y su trayectoria, y no puede sustituir a `S(100)` si el resultado a 100 h es menos favorable. Decidir a 50 h exigiría declararlo como endpoint primario propio, con su propio pre-registro, y entonces habría dos endpoints primarios distintos para la misma hipótesis — lo que este documento prohíbe.

**Por qué el horizonte confirmatorio es 100 h y no 50 h.** A 50 h el sistema ha visto cinco fases y la compactación se ha forzado una vez; a 100 h ha visto diez y la memoria ha pasado por dos ciclos de residencia. H1 afirma que la capacidad crece **mientras el coste activo se mantiene acotado**, y ese «mientras» solo se pone a prueba cuando el almacenamiento acumulado ya es comparable al del régimen de campaña (≈ 14 MB calientes, §5.2 de `RESOURCE_BUDGET`). Un endpoint a 50 h mediría la fase de crecimiento, no la de sostenimiento.

### 2.2 La puntuación `S`: una sola fórmula (F4-02)

Los pesos de la batería son T1 0,20, T2 0,25, T3 0,20, T4 0,20 y T5 0,15; el MVP solo aplica T1–T3, que suman 0,65. La versión anterior no decía qué ocurría con ese 0,65 y dejaba la escala de 0–100 indefinida, de modo que `S(0)`, `S(50)`, `S(100)` y los baselines podían acabar en escalas distintas. Se congela una sola fórmula.

**Renormalización dentro de T1–T3** (los pesos se dividen por su suma):

| Tarea | Peso declarado | Peso del MVP = peso / 0,65 | Forma exacta |
|---|---:|---:|---:|
| T1 denominación | 0,20 | 0,3077 | 4/13 |
| T2 recuerdo episódico | 0,25 | 0,3846 | 5/13 |
| T3 predicción | 0,20 | 0,3077 | 4/13 |
| **Suma** | **0,65** | **1,0000** | **1** |

$$
S(h) = 100 \cdot \frac{4\,T_1(h) + 5\,T_2(h) + 4\,T_3(h)}{13}, \qquad T_i \in [0,1]
$$

Reglas que se derivan y que ningún documento puede cambiar por separado:

1. **Misma fórmula para todo.** `S(0)`, `S(50)`, `S(100)`, `S_B4(50)`, `S_B4(100)` y cualquier baseline usan exactamente esa expresión. Una comparación que cambie de escala según la fase queda invalidada.
2. **T4 y T5 no entran en `S`.** Se reportan aparte (tabla propia) y no se suman a la puntuación de H1. Si se incorporaran, `S` cambiaría de escala entre el MVP y F5 y CR y VD dejarían de ser comparables entre fases.
3. **La renormalización preserva el rango.** Con las tres tareas al mismo acierto `a`, `S = 100·(4+5+4)a/13 = 100a`: la puntuación sigue siendo 0–100 y un margen de 10 puntos sigue siendo el 10 % del rango.
4. **La granularidad es irregular y se declara.** T1 tiene 40 ensayos (cada uno mueve `S` 0,77 puntos), T2 tiene 30 (1,28 puntos) y T3 tiene 50 (0,62 puntos). Se retira la equivalencia «5 puntos = un ítem de 20» que usaban `ARCHITECTURE` §5.8, A6 y E4: con esta fórmula, 5 puntos valen entre 4 ítems de T2 y 8 de T3, y esa es la resolución real del criterio.
5. **Los pesos se congelan con el pre-registro.** Cambiarlos invalida la comparación y exige repetirla (`EXPERIMENT_PLAN` §8).

### 2.3 H1 como prueba de intersección-unión (F4-01)

La tabla estadística anterior definía la nula como `Δcapacidad = 0` y añadía CR y VD como calificadores. Eso no prueba los umbrales que H1 exige: probar «hay alguna mejora respecto a cero» es una pregunta distinta, y con 41 semillas se rechazaría con un efecto de +1 punto, que no es lo que H1 afirma.

**Hipótesis, con los márgenes dentro de la nula:**

| | Formulación |
|---|---|
| Nula | `H0₁: μ_CR ≤ 0,30` **o** `μ_VD ≤ 10` (unión) |
| Alternativa | `H1₁: μ_CR > 0,30` **y** `μ_VD > 10` (intersección) |
| Rechazo | se rechaza `H0₁` solo si **ambos** contrastes rechazan |

`μ_CR` es la media poblacional del crecimiento relativo por semilla y `μ_VD` la de la ventaja sobre B4 en puntos. Cada semilla aporta un par `(CR_i, VD_i)`; no hay dos experimentos, hay dos condiciones del mismo.

**Procedimiento (intersección-unión, IUT).** Para `j ∈ {CR, VD}` se hace una prueba t pareada unilateral sobre las diferencias por semilla, con su IC del 95 % (t y bootstrap de 10 000 remuestreos sobre semillas, percentil). Se rechaza `H0₁` si el límite inferior del IC de `μ_CR` supera 0,30 **y** el de `μ_VD` supera 10. El nivel es α = 0,05 sin repartir: bajo `H0₁` al menos una componente es cierta y `P(rechazar ambas) ≤ P(rechazar esa) ≤ α`, así que la unión no exige corrección. Lo que sí cuesta es potencia, y se cuantifica en §5.9.

**Qué se reporta siempre:** las dos estimaciones, los dos IC, los dos valores p unilaterales y el veredicto conjunto. Un resultado con CR = +45 % y VD = +4 puntos **no** sostiene H1, y se escribe así, no como «tendencia favorable».

**Por qué no se prueba contra cero.** Porque el diseño ya sabe que el agente aprende algo: la pregunta es si aprende **lo suficiente y por el mecanismo correcto**. Probar contra cero convertiría un umbral de política (30 % y 10 puntos) en una prueba de existencia, y haría que el tamaño de muestra dependiera de una cantidad que nadie declaró relevante.

### 2.4 Regla congelada si `S(0)` es cero o demasiado pequeño (F4-02)

CR divide por `S(0)`. Si `S(0)` es 0, la razón no existe; si es muy pequeño, la razón explota y la prueba mide ruido de denominador. La regla se congela **antes** de los datos y solo depende de `S(0)`, que se mide antes de cualquier experiencia y es independiente del tratamiento:

1. `S(0)` se mide **cinco veces** por corrida, antes de abrir el primer episodio, y se usa la media; se reporta su desviación y su IC.
2. **Si `S(0) ≥ 20` en todas las corridas**, el criterio primario es CR con umbral 0,30.
3. **Si `S(0) < 20` en alguna corrida**, CR no es interpretable y se aplica el criterio de reserva, también pre-registrado: **CR′ `S(100) − S(0) ≥ +15 puntos`**, con el mismo tratamiento estadístico (IC unilateral).
4. **Si `S(0) = 0`**, CR no está definida y CR′ se aplica por construcción.
5. El disparador es `S(0)`, nunca el resultado. Elegir entre CR y CR′ después de ver `S(100)` invalidaría el pre-registro; el script de análisis debe seleccionar la rama con el valor de `S(0)` únicamente, y esa selección se registra en el manifiesto.
6. El 20 y el +15 son decisiones de diseño, no constantes derivadas: se declaran en el pre-registro y el propietario puede cambiarlas **antes** de la campaña, no después.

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
| Indeterminado (IC anchos) | el diseño no tuvo potencia | no concluir; repetir con n ≥ 41 para las primarias conjuntas (§5.9) y n ≈ 53 si se confirman las secundarias (§5.6), o rediseñar |

Un fracaso de componente es un resultado publicable. No se redefine la métrica después de ver los datos.

---

## 5. Familias estadísticas, endpoints y potencia

### 5.1 Qué comparación pertenece a qué familia

La unidad de aleatorización es **la semilla**, no la ventana ni el episodio. Cada semilla produce un valor pareado por condición; el contraste es la diferencia dentro de la semilla. Ningún análisis agrega ventanas como si fueran réplicas independientes.

| Familia | Comparaciones | Corrección | Uso |
|---|---|---|---|
| **F-primaria (confirmatoria)** | **P1:** H1, NÉMESIS vs. B4 (memoria plana) a **100 h** (`S(100)`, §2.1) · **P2:** H2, C1 vs. B (presupuesto fijo) | **Secuencia fija:** P1 a α = 0,05 bilateral; P2 a α = 0,05 **solo si P1 se rechaza**. Sin multiplicador. | Decide la tesis central |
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

- **Justifica** una comparación pareada simple a α = 0,05: potencia **0,808** para `d_z = 0,5` (no 0,83: esa cifra venía de la aproximación normal).
- **No justifica P1.** H1 exige dos condiciones conjuntas (§2.3), y la potencia de esa conjunción a n = 34 es **0,70–0,75**, no 0,808 (§5.9). La cifra de 0,808 describe una prueba, no la que decide H1.
- **No justifica** declarar confirmatoria la familia secundaria: a n = 34 la potencia marginal con t es 0,69–0,73 y la de rechazar toda la familia, 0,39–0,62 (§5.6).
- **Tampoco** autoriza a decir «Holm = prueba con α/4»: el procedimiento completo tiene más potencia que su primer paso porque los contrastes siguientes se prueban con umbrales mayores.
- Por tanto: n = 34 se conserva solo como referencia de una comparación única (H2 frente a B). **Las primarias se dimensionan con §5.9 y las secundarias con §5.6.** La cifra no se infla para conservar la potencia: se declara la potencia real y se cambia el tamaño o el estatus de la familia.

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

### 5.6 Familia secundaria: simulación de Holm con estadísticos t (F3-04, F4-03)

La simulación de la fase 3 calibró el **procedimiento de multiplicidad** con estadísticos `z` normales, mientras que el análisis declarado para los experimentos reales es una **t pareada**. Calibrar una cosa y aplicar otra no es defendible: la t tiene colas más pesadas y, con n = 34, la diferencia no es despreciable. La simulación se rehace con el estadístico que se va a usar.

| Parámetro | Valor |
|---|---|
| Familia | **H3–H6, m = 4.** No se simula m = 6: la familia secundaria tiene cuatro hipótesis, y H1 y H2 son primarias en secuencia fija. Añadirlas a la familia secundaria cambiaría la estructura de multiplicidad sin que ningún contraste nuevo lo justifique, y el «m = 6» anterior no correspondía a ninguna lista de seis hipótesis del diseño |
| Procedimiento | Holm step-down; se rechaza `H_(k)` si `p_(k) ≤ α/(m−k+1)`, α = 0,05 |
| Tamaños de efecto | `d_z = 0,5` en las hipótesis con efecto; 0 en las nulas |
| Estadístico | **t pareada bilateral**, `df = n−1`, calculada sobre las diferencias por semilla de cada contraste |
| Dependencia entre contrastes | modelo exchangeable con **factor por semilla**: `D_ij = δ_j + √ρ·F_i + √(1−ρ)·E_ij`, con `F_i ~ N(0,1)` compartido por las cuatro hipótesis de la misma semilla y `E_ij ~ N(0,1)` idiosincrásico. Es la dependencia que produce medir cuatro hipótesis sobre las mismas corridas |
| Correlación | ρ ∈ {0; 0,2; 0,5; 0,8}. ρ = 0 (contrastes independientes) se incluye como **sensibilidad**; el caso realista está entre 0,2 y 0,5 |
| Escenarios | (a) ninguna con efecto; (b) todas con efecto; (c) solo una con efecto |
| Réplicas | 20.000 por celda a n = 34; 8.000 en el barrido de n |
| Generador | `random.Random(20261127)`, Box-Muller implícito de `gauss`; una sola semilla por campaña de simulación |
| Incertidumbre Monte Carlo | ±0,005 (95 %) con 20.000 réplicas; ±0,009 con 8.000 |
| Criterios | FWER ≤ 0,05 en (a); potencia **marginal** en (b); potencia de la única verdadera en (c); P(rechazar **todas**) ≥ 0,80 si se quiere afirmar la familia entera |

**Resultados (n = 34, α = 0,05, t pareada, 20.000 réplicas):**

| ρ | FWER con todo nulo | Potencia marginal (todas con efecto) | P(rechazar todas) | Potencia de la única verdadera |
|---:|---:|---:|---:|---:|
| 0 (independientes) | 0,052 | 0,727 | 0,389 | 0,611 |
| 0,2 | 0,050 | 0,718 | 0,445 | 0,603 |
| 0,5 | 0,045 | 0,709 | 0,530 | 0,604 |
| 0,8 | 0,032 | 0,692 | 0,615 | 0,602 |

**Barrido de n (8.000 réplicas por celda, `d_z = 0,5`):**

| n | ρ = 0,2: marginal / P(todas) | ρ = 0,5: marginal / P(todas) |
|---:|---:|---:|
| 34 | 0,720 / 0,452 | 0,711 / 0,532 |
| 40 | 0,813 / 0,587 | 0,798 / 0,647 |
| 44 | 0,857 / 0,665 | 0,847 / 0,720 |
| 48 | 0,893 / 0,735 | 0,880 / 0,770 |
| 52 | 0,919 / 0,790 | 0,906 / 0,816 |
| 56 | 0,940 / 0,835 | 0,932 / 0,858 |

**Qué se sigue de aquí.**

1. **El control de tipo I es correcto con t**: FWER 0,032–0,052. Es conservador cuando la correlación es fuerte (ρ = 0,8 → 0,032), que es el comportamiento esperado de Holm con dependencia positiva.
2. **La potencia marginal a n = 34 es 0,69–0,73**, no 0,76. La simulación con `z` de la fase 3 sobreestimaba la potencia de cada contraste entre 0,03 y 0,07 y publicaba 0,761 / 0,726.
3. **La probabilidad de rechazar toda la familia a n = 34 es 0,39–0,62**, y depende mucho de la correlación: cuanto más se mueven juntas las hipótesis, más probable es que un buen lote de semillas las sostenga todas. Ninguna de esas cifras es 0,80.
4. **Tamaños necesarios (t, α = 0,05):**

| Criterio | ρ = 0,2 | ρ = 0,5 | Adoptado |
|---|---:|---:|---:|
| Potencia marginal ≥ 0,80 | n ≈ 40 | n ≈ 40 | 40 |
| P(rechazar todas) ≥ 0,80 | n ≈ 53 | n ≈ 51 | **53** |

5. **Decisión de diseño:** a n = 34 la familia H3–H6 se declara **exploratoria**, con sus IC y sin corrección interpretativa, y no se usa para afirmar la tesis. Convertirla en confirmatoria exige **n ≈ 53** y el criterio que elija el propietario (`CLOSURE_REPORT` §11.13). Los 50/56 de la fase 3 se retiran: eran la salida de una simulación con `z`.

**Cómo se comprobó la propia simulación.** Una simulación de multiplicidad solo vale si reproduce lo que ya se sabe: (i) con ρ = 0 la potencia marginal debe coincidir con la de una t pareada única menos el coste de Holm, y da 0,727 frente a 0,808 sin corrección; (ii) el FWER debe quedar en α o por debajo, y queda en 0,032–0,052; (iii) al aumentar n la potencia debe crecer de forma monótona, y crece. Una primera versión de esta simulación compartía **un solo** factor entre todas las semillas, lo que rompía la independencia dentro de cada columna e inflaba el FWER hasta 0,34; se detectó por (ii) y se corrigió antes de publicar ninguna cifra.

### 5.7 Secuencia de las pruebas primarias (F3-05, F4-05)

La frase «H2 se prueba si H1 se rechaza» era ambigua: no distinguía entre rechazar una hipótesis sustantiva y rechazar una hipótesis nula. Definición completa:

| | P1 (H1) | P2 (H2) |
|---|---|---|
| **Hipótesis nula** | `H0₁: μ_CR ≤ 0,30` **o** `μ_VD ≤ 10` — unión de los dos márgenes (§2.3), no «Δ = 0» | `H0₂: ¬G1 ∨ ¬G2 ∨ (¬S1 ∧ ¬S2)` frente a **B**, con cada puerta definida por su margen (§5.10) |
| **Hipótesis alternativa** | `H1₁: μ_CR > 0,30` **y** `μ_VD > 10` | `H1₂: G1 ∧ G2 ∧ (S1 ∨ S2)` frente a **B** |
| **Qué significa rechazar** | que **ambas** condiciones superan su margen con un IC que lo respalda; **no** que la arquitectura sea buena | que C supera las cuatro magnitudes exigidas frente a B, con los márgenes respaldados por IC; no que C1 sea causalmente responsable |
| **Cuándo se ejecuta P2** | siempre (es la primaria de la tesis) | **solo si P1 rechaza**. Si P1 no rechaza, P2 no se ejecuta y no se reporta como prueba |
| **Control de tipo I** | α = 0,05 bilateral; IUT de las dos condiciones sin repartir α (§2.3) | 0,05 condicionado a P1; **2,5 % por ruta** de S1/S2 (Bonferroni sobre la unión) e IUT dentro de cada ruta (§5.10) |
| **Si P1 no rechaza** | se declara H1 no sostenida (o indeterminada si el IC es ancho) y **no** se prueba H2 | se reporta «no ejecutada por secuencia», nunca «H2 falsada» |

**Reglas de lenguaje, vinculantes.** «Rechazar H1» significa rechazar `H0₁`; nunca se escribe «rechazar la hipótesis» para referirse a la sustantiva. Un resultado no significativo no es evidencia de la nula: se reporta el IC y se distingue «no sostenida» de «falsada» con el criterio de §2 (C1/C2 y el IC de la diferencia).

**Multiplicidad de CR y VD.** Son dos condiciones conjuntas de la misma prueba, no dos pruebas independientes: se rechaza `H0₁` solo si ambas se cumplen y no se reparte α entre ellas. El precio es que la potencia de P1 es menor que la de una sola comparación: **0,70–0,75** a n = 34 frente a 0,808 de una prueba única, y **0,80 a partir de n ≈ 41** (§5.9). Ese precio está calculado, no supuesto.

### 5.8 De `d_z` a la importancia práctica (F3-06)

`d_z = 0,5` no es un umbral de importancia: es una convención de tamaño. La cadena que las conecta es explícita y **no** supone equivalencia entre puntos y desviaciones típicas:

1. **Umbral de importancia, fijado antes de los datos:** +10 puntos de batería sobre B4 (C2) y +30 % sobre `S(0)` (C1). Estos son los números que deciden.
2. **`d_z` depende de la varianza, que no se conoce:** `d_z = Δ/SD_diff`. Con Δ = 10 puntos, `d_z = 0,5` implica `SD_diff = 20 puntos`; `d_z = 1,0` implica `SD_diff = 10 puntos`. **No se puede asumir `SD_diff`.**
3. **El piloto estima `SD_diff`** (n = 5, IC bootstrap) y con ella se fija el `d_z` que se usará para dimensionar F5. La regla anti-sesgo: el numerador es siempre el umbral de importancia Δ = 10 puntos, **nunca el efecto observado en el piloto**. Si el piloto muestra un efecto mayor, no se usa para reducir n.
4. **Si `SD_diff` del piloto es alta**, el `d_z` resultante baja y n sube: con `SD_diff = 20` → `d_z = 0,5` → n = 34; con `SD_diff = 25` → `d_z = 0,4` → n = 52; con `SD_diff = 14` → `d_z = 0,71` → n ≈ 18. La tabla de §5.2 da el tamaño para cualquier valor intermedio.
5. **Si el tamaño resultante supera 60 semillas**, el propietario decide entre ampliar la campaña o aceptar menor potencia con un IC más ancho; no se recorta el umbral para que quepa.
6. El piloto **puede** estimar `SD_diff`, pero **no** puede fijar Δ: si al ver los datos se cambiara Δ, el pre-registro quedaría invalidado.

### 5.9 Potencia de la conjunción de H1 (F4-04)

Los 0,808 de §5.2 son la potencia de **una** comparación pareada. H1 exige **dos** condiciones a la vez (§2.3), y la potencia de una conjunción no es la de sus partes: es menor, y depende de cómo se muevan juntas.

**Modelo declarado.** Por semilla se observan dos diferencias pareadas, `(CR_i, VD_i)`, con correlación `ρ_c`. Cada condición se estandariza por su propia desviación: `δ_CR = (μ_CR − 0,30)/SD_CR` y `δ_VD = (μ_VD − 10)/SD_VD`, de modo que «`δ = 0,5`» significa «el efecto verdadero está medio desvío típico por encima del margen», que es la misma convención de §5.8 con `SD_diff = 20` puntos. Se aplica el IUT de §2.3: dos t pareadas bilaterales a α = 0,05 y se exige que **ambas** rechacen. La simulación usa el mismo generador y la misma semilla que §5.6, con 15.000 réplicas por celda (±0,006 al 95 %).

**Potencia de la conjunción con `δ_CR = δ_VD = 0,5`:**

| n | ρ_c = 0,5 | ρ_c = 0,7 | ρ_c = 0,9 |
|---:|---:|---:|---:|
| 34 | 0,695 | 0,719 | 0,754 |
| 40 | 0,792 | 0,808 | 0,836 |
| 44 | 0,834 | 0,849 | 0,871 |
| 48 | 0,870 | 0,878 | 0,896 |
| 52 | 0,900 | 0,906 | 0,920 |
| 56 | 0,926 | 0,932 | 0,943 |
| 64 | 0,960 | 0,962 | 0,967 |
| 80 | 0,987 | 0,988 | 0,989 |

**Lectura.**

1. **n = 34 no da 0,80 para H1.** Da 0,695–0,754 según la correlación. La cifra de 0,808 describe una comparación simple y no se puede seguir presentando como la potencia de P1.
2. **La pérdida por exigir las dos condiciones es de 0,05 a 0,09** a n = 34 (0,808 → 0,719 con ρ_c = 0,7) y se reduce al crecer n (0,044 a n = 48; 0,015 a n = 64). No es un defecto del diseño: es el precio de no declarar H1 con la mitad de la evidencia.
3. **n ≈ 41 da 0,80** con ρ_c = 0,5; con ρ_c = 0,9 bastan 38. Se adopta **41** como planificación conservadora.
4. **Si VD se queda en `δ = 0,35`** (el margen de 10 puntos es más difícil de alcanzar que el 30 % relativo, que es el escenario probable: VD depende del baseline, CR del propio agente), la conjunción a n = 34 cae a **0,485** y haría falta **n ≈ 73**. Es la sensibilidad que justifica no prometer 0,80 sin el piloto.
5. **Nada de esto es una medición.** `SD_CR`, `SD_VD` y `ρ_c` son desconocidas; el piloto las estima y con ellas se **revisa n al alza**. La regla anti-sesgo de §5.8 sigue vigente: el numerador es el margen, nunca el efecto observado, y el piloto no puede reducir n por debajo de 41 con un efecto grande.

**Decisión de alcance pendiente.** Planificar F5 con **n = 41** (100 h por corrida) en lugar de 34 es una decisión del propietario (`CLOSURE_REPORT` §11.17), porque cambia el coste de la campaña. Lo que este documento ya no permite es presentar n = 34 como potencia suficiente para H1.

### 5.10 H2 como procedimiento estadístico (F4-05, F4-06, F4-07)

La regla `G1 ∧ G2 ∧ (S1 ∨ S2)` era un criterio, no un procedimiento: no decía qué comparador decide, cómo se controla el error al ofrecer dos rutas, ni qué intervalo debe superar cada puerta. Se cierra aquí.

**Comparador.** El contraste primario de H2 es **C frente a B** (presupuesto fijo, prioridad estática): es la política que H2 afirma superar. **A** (ejecutar todo) se reporta como comprobación secundaria pre-registrada, con su IC, y **no decide**: A no es una política competidora sino el coste de referencia sin política, y exigir victoria frente a ambos convertía una hipótesis de eficiencia en dos pruebas con el mismo α. D (oráculo) no se compara: es una cota superior. Este cambio de comparador se declara como decisión del propietario (§11.19) porque modifica el criterio de una hipótesis primaria; hasta que la apruebe, el texto vigente es este y se reporta también frente a A.

**Cada puerta, con su margen y su intervalo.** Todas las cotas son del IC 95 % por bootstrap sobre semillas (10.000 remuestreos; para p95/p99 y RSS, bootstrap por bloques de corrida, no por ciclo):

| Puerta | Contraste | Se declara cumplida si |
|---|---|---|
| G1a | `p95_C` frente a 120 ms | límite **superior** del IC ≤ 120 ms |
| G1b | `p95_C − p95_B` frente a +10 ms (no inferioridad de latencia) | límite **superior** del IC ≤ 10 ms |
| G1c | `p99_C` frente a 250 ms | límite **superior** del IC ≤ 250 ms |
| G2a | `RSS_C` frente a 700 MB | límite **superior** del IC ≤ 700 MB |
| G2b | `RSS_C / RSS_B` frente a 1,10 (no inferioridad de memoria) | límite **superior** del IC ≤ 1,10 |
| S1a | `cap_C − cap_B` frente a +10 puntos (superioridad) | límite **inferior** del IC ≥ 10 |
| S1b | `CPU_C / CPU_B` frente a 1,05 (no inferioridad de CPU) | límite **superior** del IC ≤ 1,05 |
| S2a | `CPU_C / CPU_B` frente a 0,75 (superioridad de ahorro) | límite **superior** del IC ≤ 0,75 |
| S2b | `cap_C − cap_B` frente a −5 puntos (no inferioridad de capacidad) | límite **inferior** del IC ≥ −5 |

**Multiplicidad.** Hay dos rutas para declarar éxito (S1 o S2), y una unión de dos pruebas al mismo α duplica el error. Se reparte: **α/2 = 0,025 por ruta**, que es exactamente el nivel de un IC bilateral del 95 % usado de forma unilateral. Dentro de cada ruta la conjunción es un IUT y no se reparte más. G1 y G2 son conjunciones con la ruta elegida y tampoco añaden α. Resultado: el error de tipo I de H2 completo es ≤ 0,05, y la prueba de capacidad se hace al 2,5 % —más exigente que antes, y con menos potencia—.

**No se declara éxito por las medias.** Que la media observada de `p95_C` sea 118 ms no cierra G1a si su IC superior llega a 131 ms. La decisión se toma sobre cotas, no sobre puntos, porque una media por debajo del umbral con un IC que lo cruza es compatible con incumplirlo.

**Las cinco magnitudes de CPU (F4-08).** `CPU_C` a secas era ambiguo: en unos documentos era CPU del ciclo y en otros CPU amortizada por decisión. Se reportan siempre las cinco, y solo una decide:

| # | Magnitud | Definición | Instrumento |
|---|---|---|---|
| 1 | CPU del ciclo | suma de `cpu_ns` de las operaciones del ciclo | `process_time_ns` |
| 2 | CPU de entrenamiento y consolidación | lotes del predictor y consolidación, en ventana de mantenimiento | `process_time_ns` por ventana |
| 3 | CPU total de la sesión | tiempo de proceso del cerebro completo, incluido arranque y E/S | `process_time_ns` |
| 4 | CPU amortizada por decisión | `(1 + 2) / n_decisiones` | derivada |
| 5 | **CPU total por horizonte virtual fijo** | `(3) / 10 h virtuales`, y su equivalente por 1.000 ticks del mundo | derivada |

**La métrica que decide H2 es la (5)**, no la (4): dos brazos que generan distinto número de decisiones cambian el denominador, y un brazo que decide menos «ahorra» por decisión sin ser más eficiente por hora. La (4) se reporta siempre al lado, porque es la que exige H1 y la que hace comparables los brazos con el mismo tráfico. Ambas incluyen el coste de aprendizaje; excluirlo invalida la tabla (F3-13).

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
- Declarar H1 con una sola de sus dos condiciones (CR o VD), con la constancia de parámetros como evidencia, o con `S(50)` en lugar de `S(100)`.
- Probar H1 contra «Δcapacidad > 0» en vez de contra sus dos márgenes (§2.3).
- Cambiar de CR a CR′ después de ver los resultados (§2.4).
- Comparar brazos de H2 sin la puerta de CPU o sin la de latencia: la regla es conjunta (`ARCHITECTURE` §5.8).
