# Matriz canónica de hipótesis y experimentos

**NÉMESIS MCA** · Versión 1.2 · 2026-11-28 · Revisión de coherencia de las fases 2–4 y auditoría OMEGA
Esta tabla es la **única** definición válida de H1–H6. Cualquier otro documento que use estos identificadores se remite aquí.

---

## 1. Pregunta central

> ¿Puede una arquitectura cognitiva aprender progresivamente, mantener capacidades útiles y administrar sus recursos de modo que su coste no crezca proporcionalmente con todo lo que aprende?

H1 es la hipótesis que responde a esa pregunta. H2–H6 son los mecanismos que la harían posible. Si H1 cae, el proyecto cae aunque H2–H6 pasen.

---

## 2. Matriz

| ID | Hipótesis (una frase) | Mecanismo responsable | Variable independiente | Variable dependiente | Experimento | Baselines | Criterio de éxito | Criterio de falsación |
|---|---|---|---|---|---|---|---|---|
| **H1** | La capacidad funcional crece con la experiencia mientras el **coste activo por decisión** (parámetros, CPU, latencia, RSS) permanece acotado; el **almacenamiento** puede crecer de forma lineal, con un límite declarado y una política de compresión y retención. | Memoria estructurada + replay + predictor fijo. | Horas virtuales: **0 → 50 h en E5**, 100 h en la campaña confirmatoria (F5). | Puntuación de batería (0–100); parámetros; RSS; CPU amortizada por decisión; p95/p99 de latencia; bytes de BD (caliente y frío, reportados aparte). | E5 + E9 + E1/E2. | B1 reglas, B2 PPO-MLP, B4 memoria plana. | **Definición operativa en §2.1 y §2.3:** **CR** `(S(100) − S(0))/S(0) ≥ 0,30` **y** **VD** `S(100) − S_B4(100) ≥ +10 puntos`, como prueba de intersección-unión con cotas unilaterales del 95 % que excluyan ambos márgenes (§2.3); con parámetros constantes (10.499), RSS ≤ 700 MB, CPU amortizada sin pendiente > +10 % por 10 h (IC 95 %), p95 ≤ 120 ms, y batería conservada tras cada compactación (caída ≤ 5 puntos). | La mejora aparece solo si los parámetros crecen ≥ 100 %; o CR o VD no superan su margen con la cota inferior unilateral; o el coste activo por decisión crece con la experiencia; o la batería no se conserva tras la compactación. |
| **H2** | Asignar cómputo de forma adaptativa obtiene más capacidad por recurso que ejecutar todo o que un presupuesto fijo. | C1: coste medido, knapsack exacto, UCB con atribución diferida. | Política de asignación: todo / fijo / adaptativo / oráculo. | Capacidad; CPU amortizada por decisión; p95 y p99 de pared; RSS. | E4. | A todo, B fijo, D oráculo. | **Regla conjunta (R-06, detalle en `ARCHITECTURE` §5.8):** puertas G1 (`p95 ≤ 120 ms`, `p99 ≤ 250 ms`, `p95_C ≤ p95_B + 10 ms`) y G2 (`RSS ≤ 700 MB` y `≤ RSS_B + 10 %`) cerradas, y **o** S1 (`capacidad_C ≥ capacidad_B + 10 puntos` **y** `CPU_C ≤ CPU_B + 5 %`) **o** S2 (`CPU_C ≤ 0,75·CPU_B` **y** `capacidad_C ≥ capacidad_B − 5 puntos`). **B es el comparador primario**; A se reporta como comprobación secundaria pre-registrada y **no decide**; D es oráculo retrospectivo, no comparador causal (§5.10). | C no cumple G1 ∧ G2 ∧ (S1 ∨ S2) frente a B, o D no supera a B (no hay señal que explotar). |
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
| 3 | **Puntuación a 100 h**, `S(100)` | mismo protocolo extendido, checkpoint de F5 (10 fases) | **CR** `(S(100) − S(0))/S(0) ≥ 0,30` con la **cota inferior unilateral del 95 %** por encima de 0,30; **endpoint primario confirmatorio** |
| 4 | **Baseline**, `S_B4(100)` | NÉMESIS con memoria plana (B4) en el mismo `world_hash`, la misma semilla y las mismas horas | **VD** `S(100) − S_B4(100) ≥ +10 puntos` con la **cota inferior unilateral del 95 %** por encima de 10; a 50 h se reporta como trayectoria |
| 5 | **Mejora mínima** | CR **y** VD a la vez, como prueba de intersección-unión (§2.3) | +30 % sobre el cero propio **y** +10 puntos sobre el baseline, con cotas unilaterales que excluyan ambos márgenes |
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

**Reclamación primaria adoptada (D-26).** De las tres formulaciones fijas de `OMEGA2_STATISTICAL_VALIDITY` §8 —F-A (`μ_ΔS > 15 ∧ μ_VD > 10`), F-B (`μ_CR > 0,30 ∧ μ_VD > 10`) y F-C (las tres)— la **primaria es F-B**, que es exactamente la tabla de arriba: el estimando normativo de D-23 con las dos condiciones de H1. La nula es la unión, el IUT es unilateral con α = 0,05 por componente sin repartir α, y la regla de decisión es la de esta sección. **F-A y F-C son análisis secundarios de sensibilidad**: se reportan con su propio nivel IUT y jamás sustituyen a F-B ni rescatan una H1 primaria que no haya satisfecho sus criterios. La elección de F-B no cambia ningún umbral ni el tamaño de la campaña; lo que fija es **qué frase** se somete a contraste.

**El estimando de `μ_CR`, declarado (OMEGA2-REV-001).** «Media poblacional del crecimiento relativo por semilla» significa **`μ_CR = E[(S_i(100) − S_i(0))/S_i(0)]`**: la media de las razones individuales, y **no** la razón de medias `E[ΔS]/E[S(0)]`. Las dos no son la misma cantidad (con `ρ_{S0,CR} = −0,5` difieren en 0,045; bajo un modelo de razones de normales, en 0,055) y la prueba que las contrasta es distinta: una t sobre `CR_i − 0,30`, o un contraste lineal sobre `ΔS_i − 0,30·S(0)_i`. Esta es la definición **vigente** y es la que el motor simula. La razón de medias se documenta como alternativa y **su elección es D-23**, del propietario: cambia el significado de la frase de H1, no su umbral. Consecuencia que hay que declarar: el estimando 1 exige `S(0) > 0` en todas las semillas y sufre la cola de `1/S(0)`, de modo que el suelo de §2.4 (D-18) **no es opcional** bajo esta definición (`docs/review/OMEGA2_STATISTICAL_VALIDITY.md` §3.4).

**Dos lecturas posibles de «IC del 95 %» (resuelto aquí, no por redacción).** La versión anterior decía a la vez «pruebas unilaterales» (§2.3), «α = 0,05 bilateral» (§5.1) y simulaba dos pruebas bilaterales (§5.9). Son tres procedimientos distintos. Se evaluaron las dos alternativas coherentes:

| | **Alternativa A — IUT unilateral** | **Alternativa B — IC bilateral del 95 %** |
|---|---|---|
| Nula por componente | `H0_j: μ_j ≤ margen_j` | la misma |
| Alternativa por componente | `H1_j: μ_j > margen_j` | la misma |
| Regla de rechazo de cada componente | `t_j > t_{0,95; n−1}` | `t_j > t_{0,975; n−1}` (límite inferior del IC bilateral del 95 %) |
| α efectivo por componente | **0,05** | **0,025** |
| Regla de aceptación de la conjunción | ambas componentes rechazan | ambas componentes rechazan |
| Error de tipo I de la conjunción | ≤ 0,05 | ≤ 0,025 |
| Cota que se reporta | inferior **unilateral del 95 %** | inferior del IC **bilateral del 95 %** |
| Potencia conjunta a n = 41, ρ_c ∈ [0; 0,9], `δ = 0,5` | **0,871–0,910** | 0,765–0,840 |
| n para 0,80 con ρ_c = 0,5 | **34** | 41 |
| n para 0,80 con ρ_c = 0 | **35** | 44 |
| n para 0,80 con `δ_VD = 0,35` | **52–56** | 66–70 |

**Se adopta la Alternativa A.** La razón es estructural, no de conveniencia:

1. **H1 es una intersección, y una intersección no se reparte α.** Bajo `H0₁` (unión) al menos una componente es nula; exigir que **ambas** rechacen hace que `P(rechazar ambas) ≤ P(rechazar la nula) ≤ 0,05`. Ésa es la propiedad definitoria del IUT. Repartir α es obligatorio en una **unión** de éxitos —por eso H2 sí reparte α/2 entre S1 y S2 (§5.10)— y es innecesario aquí.
2. **La Alternativa B no compra nada inferencial y cuesta potencia.** B es exactamente «α = 0,025 por componente»: es válida, pero su error de tipo I ya está por debajo de 0,025 y su potencia conjunta a n = 41 cae a 0,772 con ρ_c = 0 —por debajo del objetivo—. La frase anterior «0,80 a n = 41» solo era cierta para ρ_c ≥ 0,4, una condición que ningún documento declaraba.
3. **Con A, n = 41 deja de ser el mínimo y pasa a ser holgado.** El mínimo con `δ = 0,5` es 30–35 según ρ_c (35 con ρ_c = 0, 34 en 0,3–0,5, 30 con ρ_c = 0,9), o 30–36 si se exige que el **límite inferior** del IC de Wilson supere 0,80 (§5.9); 41 da 0,871–0,910. Mantener 41 **no** es consecuencia de A: es la decisión de alcance ya pendiente (§11.17 de `CLOSURE_REPORT`) y compra margen frente a ρ_c ≈ 0 y frente a un `δ_VD` menor. Si el propietario prefiere 35, A lo permite sin bajar de 0,80; con B no.

**Procedimiento normativo.** Para `j ∈ {CR, VD}` se hace una prueba t pareada **unilateral** sobre las diferencias por semilla, α = 0,05 por componente (y bootstrap de 10 000 remuestreos sobre semillas para la cota, como sensibilidad). Se rechaza `H0₁` si la cota inferior unilateral del 95 % de `μ_CR` supera 0,30 **y** la de `μ_VD` supera 10. La cota unilateral del 95 % es el límite inferior de un IC **bilateral del 90 %**; el IC bilateral del 95 % se reporta **además**, para estimación, y no se usa para decidir. Lo que cuesta la conjunción frente a una prueba única se cuantifica en §5.9.

**Qué se reporta siempre:** las dos estimaciones, los dos IC, los dos valores p unilaterales y el veredicto conjunto. Un resultado con CR = +45 % y VD = +4 puntos **no** sostiene H1, y se escribe así, no como «tendencia favorable».

**Por qué no se prueba contra cero.** Porque el diseño ya sabe que el agente aprende algo: la pregunta es si aprende **lo suficiente y por el mecanismo correcto**. Probar contra cero convertiría un umbral de política (30 % y 10 puntos) en una prueba de existencia, y haría que el tamaño de muestra dependiera de una cantidad que nadie declaró relevante.

### 2.4 Regla congelada si `S(0)` es cero o demasiado pequeño (F4-02)

CR divide por `S(0)`. Si `S(0)` es 0, la razón no existe; si es muy pequeño, la razón explota y la prueba mide ruido de denominador. La regla se congela **antes** de los datos y solo depende de `S(0)`, que se mide antes de cualquier experiencia y es independiente del tratamiento:

> **Estado vigente desde D-26 (2026-11-30).** `S(0) ≥ 20` es una **condición de elegibilidad basal**, no una rama que cambia la hipótesis. La reclamación primaria es F-B con `μ_CR` en **toda** la población elegible; una corrida con `S(0) < 20` no se reemplaza por CR′, se **excluye** del análisis confirmatorio, se identifica **antes** de leer `S(100)` y se contabiliza en el informe de selección, cuya tasa de exclusión se publica junto con la conclusión. El contraste CR′ `μ_ΔS > 15` sobrevive como escenario de investigación (§2.4.1, §2.4.2, §5.13) y como análisis secundario declarado, nunca como sustituto de la H1 primaria. Lo que sigue se conserva porque documenta **por qué** el selector no puede gobernar la inferencia; la regla operativa es la de esta lista.

1. `S(0)` se mide **cinco veces** por corrida, antes de abrir el primer episodio, y se usa la media; se reporta su desviación y su IC.
2. **`S(0) ≥ 20` es requisito de elegibilidad**: la población confirmatoria es el conjunto de corridas que lo cumplen. El umbral se fija en el pre-registro, antes de la experiencia.
3. **Una corrida con `S(0) < 20` queda fuera de la población confirmatoria.** No se analiza con otro criterio, no se sustituye y no se reasigna: se registra con su `S(0)`, la causa y la marca temporal de la exclusión, que es anterior a la lectura de `S(100)`.
4. **`S(0) = 0`** es el caso límite de la misma regla: CR no está definida y la corrida es inelegible por construcción.
5. El disparador es `S(0)`, nunca el resultado. Elegir criterio después de ver `S(100)` invalidaría el pre-registro; el script de análisis solo puede leer la columna `S(0)` para decidir elegibilidad, y esa lectura se registra en el manifiesto.
6. El 20 es una decisión de diseño, no una constante derivada: se declara en el pre-registro y el propietario puede cambiarla **antes** de la campaña, no después.
7. **La elegibilidad es de corrida y su efecto se declara a nivel de campaña.** La conclusión primaria se limita expresamente a la población elegible y se publica con la **tasa de casos excluidos**; si la exclusión es grande, la conclusión es más estrecha, no más favorable. Prohibido presentar la población elegible como si fuera la campaña completa.
8. **Registro reproducible.** El manifiesto guarda `S(0)` de cada corrida, la elegibilidad (`elegible` / `excluida`), el hash del pre-registro y el orden de lectura. `branch_decision.json` pasa a ser un **registro descriptivo de elegibilidad** (lista de `S(0)`, mínimo, recuento y tasa de exclusión): ya no selecciona una hipótesis.

**Las dos formulaciones, formalizadas.** Se conservan como derivación porque documentan dos contrastes con nulas, márgenes y potencias distintas, y porque la segunda es el análisis secundario que D-26 permite reportar. Bajo D-26 **no** hay rama: la primera es la primaria y la segunda no la sustituye.

| | **Rama CR** (por defecto) | **Rama CR′** (reserva) |
|---|---|---|
| Hipótesis nula | `H0_CR: μ_CR ≤ 0,30` | `H0_CR′: μ_ΔS ≤ 15` |
| Hipótesis alternativa | `H1_CR: μ_CR > 0,30` | `H1_CR′: μ_ΔS > 15` |
| Variable | `CR_i = (S_i(100) − S_i(0)) / S_i(0)` (adimensional) | `ΔS_i = S_i(100) − S_i(0)` (puntos, 0–100) |
| Mejora alternativa | +30 % relativo al cero propio | **+15 puntos** absolutos (reserva, no equivalente al 30 %) |
| Umbral de éxito | 0,30 | 15 puntos |
| Regla de rechazo | t pareada unilateral, α = 0,05; cota inferior unilateral del 95 % > 0,30 | ídem, cota > 15 |
| Potencia (procedimiento) | `δ_CR = (μ_CR − 0,30)/SD_CR`; simulación de la conjunción con VD (§5.9) | `δ_CR′ = (μ_ΔS − 15)/SD_ΔS`; simulación de la conjunción con VD (§5.9) |
| Potencia a `δ = 0,5`, n = 41, ρ_c = 0,5 | **0,8865** | **no derivable de `δ = 0,5`**: con `ΔS = CR·S(0)` sale 0,17–0,56 según el modelo (§2.4.2) |
| n para 0,80 con `δ = 0,5` | 34 (ρ_c = 0,5) / 35 (ρ_c = 0) | no aplicable sin `SD_ΔS` |
| n para 0,80 con `δ = 0,35` | 52–56 | no aplicable sin `SD_ΔS` |
| Estado | **adoptada por D-26 (DEC-024)**: es la reclamación primaria, con la elegibilidad basal de §2.4 | **secundaria declarada (D-26)**: se reporta como sensibilidad; nunca sustituye a la primaria ni la rescata. Sigue sin `SD_ΔS` medida |

**Por qué la potencia de CR′ no se hereda de la de CR.** La versión anterior afirmaba que las dos potencias coinciden «por construcción del modelo estandarizado». Eso solo vale si `δ_CR = δ_CR′ = 0,5` se postula **dos veces, por separado**, y si las dos ramas se aplicaran a datos distintos. Sobre los mismos datos no es así: por definición `ΔS_i = CR_i · S(0)_i`, de modo que

    δ_CR′ = (μ_CR · E[S(0)] − 15) / SD_ΔS

y el numerador no vale 10 puntos salvo por coincidencia. Con `μ_CR = 0,45` y `E[S(0)] ≈ 40`, el exceso sobre el margen es 18 − 15 = **3 puntos**; para que `δ_CR′` fuera 0,5 haría falta `SD_ΔS = 6` puntos. Con los valores de planificación que este mismo documento ya usa (`SD_CR = 0,30`, `S(0) ∼ N(40; 12²)`, cinco mediciones con SD 3), el `SD_ΔS` inducido es **11–16 puntos** y `δ_CR′` queda en **0,11–0,30**, no en 0,5 (§2.4.2). La rama de reserva **no** tiene la potencia que se le atribuía.

Ninguna de las dos `δ` está medida. Lo que se corrige aquí no es su valor: es la afirmación de que una se deduce de la otra.

### 2.4.1 Definición completa de H1 en cada rama

> **Estado desde D-26.** Esta subsección se conserva como **derivación histórica** del segundo contraste y como justificación documental de por qué el selector no puede gobernar la inferencia. Bajo el procedimiento vigente **no hay rama**: la primaria es la columna CR sobre la población elegible (§2.3) y la columna CR′ es un análisis secundario declarado. Las dos columnas siguen siendo dos contrastes completos, con nulas, márgenes y potencias distintas, y por eso se documentan por separado.

Cada columna es un contraste completo con su nula, su alternativa y su margen. Las definiciones son éstas y no otras:

| | **Rama CR** (todas las `S(0) ≥ 20`) | **Rama CR′** (alguna `S(0) < 20`) |
|---|---|---|
| Nula de la componente relativa | `H0_CR: μ_CR ≤ 0,30` | `H0_CR′: μ_ΔS ≤ 15` |
| Alternativa de la componente relativa | `H1_CR: μ_CR > 0,30` | `H1_CR′: μ_ΔS > 15` |
| Nula de H1 (global de la rama) | `H0₁,CR: μ_CR ≤ 0,30` **o** `μ_VD ≤ 10` | `H0₁,CR′: μ_ΔS ≤ 15` **o** `μ_VD ≤ 10` |
| Alternativa de H1 (global de la rama) | `H1₁,CR: μ_CR > 0,30` **y** `μ_VD > 10` | `H1₁,CR′: μ_ΔS > 15` **y** `μ_VD > 10` |
| Unidades | `μ_CR` adimensional; `μ_VD` en puntos de `S` (0–100) | `μ_ΔS` y `μ_VD` en puntos de `S` (0–100) |
| Márgenes | 0,30 (30 % del cero propio) y 10 puntos | 15 puntos y 10 puntos |

**H1 es condicional a la rama, y eso hay que escribirlo.** La rama la fija `S(0)`, que se mide antes de la experiencia; el contraste que decide es el de la rama elegida. La consecuencia, que ningún documento declaraba: **el contenido de H1 depende de una cantidad pre-tratamiento** —«+30 % sobre el cero propio» en una rama, «+15 puntos absolutos» en la otra— y la probabilidad de cada rama es parte del diseño, no un detalle de implementación.

### 2.4.2 Calibración del procedimiento adaptativo (OMEGA-AUD-001)

**Una notación por pareja de variables.** El símbolo `ρ_c` se usaba para cualquier correlación. Se fija:

| Símbolo | Pareja | Dónde se usa |
|---|---|---|
| `ρ_{S0,CR}` | `corr(S(0), CR)` | selección y sesgo de la rama CR |
| `ρ_{S0,ΔS}` | `corr(S(0), ΔS)` | selección y sesgo de la rama CR′ |
| `ρ_{S0,VD}` | `corr(S(0), VD)` | selección frente a VD |
| `ρ_{CR,VD}` | `corr(CR, VD)` | conjunción de §5.9 (**es lo que antes se llamaba `ρ_c`**) |
| `ρ_{ΔS,VD}` | `corr(ΔS, VD)` | conjunción en la rama CR′ |

`ρ_c` se conserva como alias de `ρ_{CR,VD}` en §5.9 y en los documentos que ya lo citan; **no** se usa para ninguna otra pareja. `ρ_{S0,ΔS}` **no** es independiente de `ρ_{S0,CR}`: con `ΔS = CR·S(0)`, `corr(S(0), ΔS)` es positiva aunque `ρ_{S0,CR}` sea 0 (en la simulación, 0,28–0,34). Ésa es la razón por la que medir `S(0)` antes del tratamiento **no** basta para tratar la selección como independiente.

**Modelo declarado (detalle en §5.11).** Por semilla: `S(0)_i ∼ N(μ0, σ0²)`, cinco mediciones `S(0)_i + N(0; 3²)` y la media de las cinco; `CR_i` y `VD_i` normales con `SD_CR = 0,30`, `SD_VD = 20` y correlaciones `ρ_{S0,CR}`, `ρ_{S0,VD}`, `ρ_{CR,VD} = 0,5`; `ΔS_i = CR_i · S(0)_i`. Se simulan las 41 semillas, se elige **una** rama por el mínimo de `S(0)`, se aplica la t unilateral de esa rama y se cuenta el rechazo de la conjunción. 20.000 réplicas por celda.

**Resultado 1 — la probabilidad de cada rama es una cantidad de diseño.** Con `S(0) ∼ N(40; 12²)` la rama CR′ aparece en el **87,1 %** de las campañas; con `N(45; 12²)`, en el 54,1 %; con `N(30; 10²)`, en el 99,9 %. La aritmética de más abajo describe lo mismo por semilla; lo que aporta la simulación es que el mínimo de 41 valores **no** se comporta como el de uno: la cola izquierda se explora 41 veces.

| Media de `S(0)` | SD entre semillas `σ0` | SD de las 5 mediciones | P(rama CR′), 41 semillas (recuento/20.000) [IC 95 %] |
|---:|---:|---:|---|
| 40 | 12 | 3 | 0,8700 (17.399/20.000) [0,8652; 0,8745] |
| 30 | 10 | 3 | 0,9992 (19.984/20.000) [0,9987; 0,9995] |
| 45 | 12 | 3 | 0,5528 (11.057/20.000) [0,5459; 0,5597] |
| 35 | 8 | 3 | 0,7380 (14.760/20.000) [0,7319; 0,7440] |

**Se corrige la parametrización (OMEGA2-AUD-004).** La columna anterior «SD entre semillas» (1,8700; 1,5600; 1,8900; 1,2700) **no era la SD entre semillas**: la SD del mínimo de 41 `S(0)` con `σ0 = 12` es ≈ 4,8, y con esos valores la probabilidad de la rama sería indistinguible de 0. La fila 35 tampoco correspondía a `σ0 = 12`: con `N(35; 12²)` la probabilidad es **0,9906 [0,9892; 0,9918]**, y el 0,7339 publicado exige **σ0 ≈ 7,98** (reproducido: 0,7380). Las filas 30, 40 y 45 sí corresponden a `σ0 = 10`, 12 y 12 (inferidos: 10,07; 11,99; 11,95). Se publica `σ0`, que es lo que el modelo usa, y no una columna cuyo significado no se puede reconstruir.

**Resultado 2 — la tasa condicional no es un nivel, y con `ρ_{S0,CR} > 0` supera α (OMEGA2-AUD-002).** Se mide, en la rejilla `μ_CR = 0,30`, `μ_VD = 10` (ambas nulas verdaderas en el margen), `S(0) ∼ N(40; 12²)`, `ρ_{S0,CR} ∈ {−0,5; −0,25; 0; 0,5}`, `ρ_{S0,VD} ∈ {0; 0,3}`, 20.000 réplicas. La versión anterior publicaba 0,0059–0,0263 «por debajo de 0,05 en todas las celdas»; **no se reproduce**: la tasa condicional va de **0,0208 a 0,0918** y **supera α en cuanto `ρ_{S0,CR} ≥ 0`**. El motivo no es una fuga del contraste: condicionar sobre `min_i S(0)_i ≥ 20` **cambia el estimando**, porque selecciona campañas con `S(0)` alto y, cuando `S(0)` y `CR` correlacionan positivamente, con `CR` alto. La tasa condicional no es por tanto una probabilidad de error de tipo I, y presentarla como tal era un error de categoría además de un número equivocado. **La cantidad que sí es un nivel** es la decisión conjunta incondicional: **0,0020 (40/20.000) [0,0015; 0,0027]** con `ρ_{S0,CR} = 0` y **0,0037 (73/20.000)** con `ρ_{S0,CR} = +0,5`; es decir, el procedimiento es **conservador respecto de su propia nula**.

| ρ(S(0), CR) | ρ(S(0), VD) | P(rama CR) | Tasa condicional en CR (recuento / n_CR) [IC 95 %] | Tasa condicional en CR′ (recuento / n_CR′) [IC 95 %] |
|---:|---:|---|---|---|
| −0,5 | 0 | 0,1253 | 0,0208 (52/2.505) [0,0159; 0,0271] | 0,0000 (0/17.495) [0,0000; 0,0002] |
| −0,5 | 0,3 | 0,1290 | 0,0217 (56/2.580) [0,0168; 0,0281] | 0,0000 (0/17.420) [0,0000; 0,0002] |
| −0,25 | 0 | 0,1288 | 0,0326 (84/2.575) [0,0264; 0,0402] | 0,0001 (1/17.425) [0,0000; 0,0004] |
| −0,25 | 0,3 | 0,1298 | 0,0339 (88/2.595) [0,0276; 0,0416] | 0,0001 (2/17.405) [0,0000; 0,0004] |
| 0 | 0 | 0,1320 | **0,0580 (153/2.639) [0,0497; 0,0676]** | 0,0010 (18/17.361) [0,0007; 0,0016] |
| 0 | 0,3 | 0,1273 | 0,0487 (124/2.545) [0,0410; 0,0578] | 0,0005 (8/17.455) [0,0002; 0,0009] |
| 0,5 | 0 | 0,1274 | **0,0918 (234/2.548) [0,0812; 0,1037]** | 0,0091 (159/17.452) [0,0078; 0,0106] |
| 0,5 | 0,3 | 0,1255 | **0,0916 (230/2.510) [0,0810; 0,1036]** | 0,0085 (149/17.490) [0,0073; 0,0100] |

**Resultado 3 — la unión de las dos nulas no está controlada; ése es el defecto real.** Las dos ramas no son dos pruebas de la misma cantidad: son dos operacionalizaciones de la misma afirmación sustantiva, y el selector decide cuál se juzga. Si H1 se lee como «la rama aplicable supera su margen **y** la otra condición también se cumple» —lectura que invita el llamar «hipótesis global» a cada nula y el declarar la reserva como criterio de H1—, el procedimiento puede rechazar con la condición de reserva incumplida:

| Media de `S(0)` (SD) | μ_CR | E[ΔS] | μ_VD | P(rama CR) | Decisión (recuento/20.000) [IC 95 %] | De ellas en CR | De ellas en CR′ | Salvadas (`e_abs` también rechaza) |
|---|---:|---:|---:|---|---|---:|---:|---:|
| 32 (3) | 0,40 | 12,8 | 25 | 0,9944 | **0,6700 (13.400) [0,6635; 0,6765]** | 13.400 | **0** | **0,0006 (11)** |
| 25 (2) | 0,55 | 13,8 | 25 | 0,4592 | **0,4607 (9.214) [0,4538; 0,4676]** | 9.172 | 42 | 0,0039 (77) |
| 40 (4) | 0,375 | 15,0 | 30 | 0,9999 | **0,4776 (9.552) [0,4707; 0,4845]** | 9.552 | 0 | 0,0489 (978) |

Estas tres filas **reproducen** las cifras publicadas (0,6695 / 0,4577 / 0,4739) dentro de Monte Carlo, y añaden la descomposición que faltaba (OMEGA2-AUD-001): **todas las decisiones de las filas 1 y 3 provienen de la rama CR y ninguna de la rama CR′**; en la fila 2, 42 de 9.214. Son, por tanto, rechazos **correctos de la nula equivocada**: en la fila 1, `μ_CR = 0,40 > 0,30` es verdad y `E[ΔS] = 12,8 ≤ 15` también, y el procedimiento declara la segunda. Sólo 11 de 20.000 campañas sobreviven a la lectura anidada.

En la primera fila `E[ΔS] = 12,8 ≤ 15`: la condición de reserva **no** se cumple y, sin embargo, el procedimiento declara H1 en el **67,0 %** de las campañas, porque la rama CR se elige el 99,5 % de las veces y allí se prueba el 30 % relativo. En la tercera fila `E[ΔS] = 15,0`, exactamente el margen: cualquier rechazo es un falso rechazo, y se rechaza el **47,4 %**. Con la lectura contraria —H1 estrictamente condicional a la rama— esas mismas cifras **no** son errores de tipo I, porque la nula pertinente es la de la rama aplicada.

Las dos lecturas son incompatibles y ninguna está escrita. Hay tres salidas, y **ninguna la adopta este documento**:

1. **H1 estrictamente condicional a la rama.** Se declara que la hipótesis probada es la de la rama elegida; el 67 % deja de ser un error de tipo I, y el precio es que el contenido de H1 depende de `S(0)` y que la potencia de la campaña es la **mezcla** de las dos ramas.
2. **Condiciones anidadas.** Aplicar el 30 % relativo solo si la mejora absoluta también supera los 15 puntos (o al revés), de forma que no puedan contradecirse.
3. **Las dos condiciones en las dos ramas.** Cuadruplica las comparaciones y exige repartir α.

**Estado: parcial / no verificado.** El procedimiento no se valida con los datos disponibles: la distribución de `S(0)` no está medida (la simulación usa normales declaradas); `SD_ΔS`, `ρ_{S0,CR}` y `ρ_{S0,VD}` los estima el piloto; y la lectura de H1 que se adopte es una decisión del propietario (**D-22**). El umbral `S(0) < 20` y la reserva `+15` siguen pendientes (**D-18**) y **no se cambian aquí**.

**Consecuencia de la regla «alguna corrida».** Con 41 semillas independientes y probabilidad por semilla `p` de que `S(0) < 20`, la probabilidad de que la campaña entera caiga en CR′ es `1 − (1 − p)^41`: con `p = 0,02` es 0,56; con `p = 0,05`, 0,88; con `p = 0,10`, 0,99. Es aritmética, no una estimación de `p`. Si el piloto sugiere que `S(0)` ronda el suelo en una fracción no despreciable de semillas, CR′ deja de ser una reserva y se convierte en la rama probable; el propietario debería decidirlo **antes** de la campaña, porque cambia qué margen se está probando. La regla actual se conserva tal como está y no se aprueba aquí.


### 2.4.4 Tamaño de la campaña: qué significa exactamente `n = 41`

La ambigüedad anterior permitía tres lecturas del mismo número. Se fija una:

1. **41 es el número de semillas elegibles** que entran en H1. No es el número de intentos, ni el de
   evaluaciones del banco, ni una garantía de potencia.
2. **La lista de semillas se genera y se registra antes de la campaña** (semillas, no resultados). Se
   recluta y se mide hasta obtener 41 semillas elegibles; no se elige ninguna después de ver `S(100)`.
3. **Las semillas excluidas por `S(0) < 20` no se sustituyen ni se repiten.** Se registran con su `S(0)`,
   la causa y el instante, y su recuento y tasa se publican con la conclusión.
4. **Si la campaña termina con menos de 41 elegibles**, se analiza la población elegible disponible y se
   declara que la potencia es la que corresponde a ese `n`. No se completa el número con exclusiones ni
   con reemplazos.
5. **La potencia publicada (0,871–0,910 a n = 41) es del modelo de planificación**, no del sistema real.
   Con `SD_CR` y `ρ_{CR,VD}` no medidos no hay potencia real que declarar.

### 2.4.3 Diagnóstico del selector y formulaciones de reclamación fija (OMEGA-2)

> **HISTÓRICO — DIAGNÓSTICO YA RESUELTO POR D-26.** Esta sección documenta, con fecha 2026-11-29, un defecto demostrado y las alternativas, cuando la elección entre F-A, F-B y F-C seguía abierta. **El 2026-11-30 el propietario adoptó F-B como reclamación primaria (D-26)**, fijó `S(0) ≥ 20` como elegibilidad basal y retiró el selector del procedimiento inferencial; lo vigente es §2.3 más §2.4 (elegibilidad) y §2.4.2 (diagnóstico del selector, conservado como registro). Lo que sigue se lee como historia del diagnóstico, no como propuesta abierta: las cifras se conservan, su estatus ya no está pendiente.

**Las cuatro cosas, separadas (OMEGA2-REV-002).**

| | Qué es | Dónde |
|---|---|---|
| 1. **Diseño anterior, diagnosticado** | Rama CR/CR′ elegida por `min S(0)`, dos condiciones, una contrastada. Fue el procedimiento vigente hasta D-26 (2026-11-30); hoy es el diseño diagnosticado que la decisión sustituyó | §2.3, §2.4, §2.4.1, §2.4.2 |
| 2. **Opciones estadísticas alternativas** | A (piloto), B (basal independiente), C (división), D (selector calibrado, inviable), E (reclamación fija: F-A, F-B, F-C) | §5.12 y `OMEGA2` §4 |
| 3. **Procedimiento normativo vigente** | §2.3: IUT unilateral de `E[CR] > 0,30` y `E[VD] > 10` con **α = 0,05 por componente, sin repartir**; la reclamación es **F-B**, fija; `S(0) ≥ 20` es **elegibilidad basal** (§2.4) y el selector no conmuta la hipótesis. Ratificado por D-26 | §2.3, §2.4, `DECISION_LOG` DEC-024 |
| 4. **Decisiones del propietario** | **Adoptadas el 2026-11-29**: D-21 (IUT unilateral), D-22 (lectura conjunta y conservadora), D-23 (`E[CR]` normativo), D-25 (`normal_ratio` normativo), D-17 (41 como tamaño de referencia), D-18 (suelo y reserva como reglas operativas). **Adoptada el 2026-11-30**: D-26 — F-B es la reclamación primaria, `S(0) ≥ 20` es elegibilidad basal, F-A/F-C son secundarias, n = 41 sigue como referencia de diseño y `REF-DIST-CR` sigue pendiente | `DECISION_LOG` DEC-021 y DEC-024, `OMEGA2` §8 y §11.7 |

La ronda OMEGA-2 cerró el diagnóstico de §2.4.2. El detalle —recuentos, denominadores e intervalos de Wilson de cada evento— está en `docs/review/OMEGA2_STATISTICAL_VALIDITY.md` §1, y el motor que lo produce en `tools/statistical-audit/`. Aquí quedan sólo las conclusiones del diagnóstico, que son las que no se retiran: el 0,6695 es el rechazo de una componente y no de la conjunción; la tasa condicional no es un nivel; y los umbrales del propietario no se tocan.

**Qué se contabilizó.** La cifra de 0,6695 cuenta `p_comp ≤ 0,05 ∧ p_VD ≤ 0,05`, donde `p_comp` es el valor p de **la componente que la rama seleccionada decide**. Es el rechazo de una **hipótesis componente**, no el de la conjunción que H1 enuncia. La descomposición lo muestra sin ambigüedad: en la celda `(32; 3)`, `μ_CR = 0,40`, `E[ΔS] = 12,8`, las **13.400** decisiones de 20.000 provienen **todas** de la rama CR y **ninguna** de CR′; sólo **11** (0,0006) sobreviven a la lectura anidada. Son rechazos correctos de la nula equivocada.

**Por qué no es un problema de nivel.** La decisión conjunta, incondicional, ocurre en **40/20.000 (0,0020)** con `ρ_{S0,CR} = 0` y **73/20.000 (0,0037)** con `ρ_{S0,CR} = +0,5`: el procedimiento es **conservador** respecto de su propia nula. Endurecer α no lo arregla —lo vuelve más conservador y le quita toda la potencia—, porque el defecto es de **definición de la hipótesis**, no de calibración.

**Los tres mecanismos, separados.**

1. *Selección de la tesis*: la rama elige **qué cantidad** se contrasta (`μ_CR`, adimensional, frente a `μ_ΔS`, en puntos). Una hipótesis cuyo contenido depende del dato no tiene nivel que acote el error de una afirmación fija.
2. *Desplazamiento del estimando*: condicionar sobre `min_i S(0)_i ≥ 20` cambia la distribución del estimando. La tasa condicional en la rama CR va de **0,0208** (ρ = −0,5) a **0,0918** (ρ = +0,5), y vale **0,0580 [0,0497; 0,0676]** con ρ = 0 — **por encima de α** (OMEGA2-AUD-002).
3. *Inversión de márgenes*: por debajo de `S(0) = 50`, `CR > 0,30` pide **menos** que 15 puntos (a `S(0) = 40`, 12). El selector, al buscar el mínimo de `S(0)`, prefiere el régimen de margen flojo en el **87 %** de las campañas planificadas, y desplaza `E[ΔS]` hacia abajo 0,70 puntos. `corr(S(0), ΔS) = 0,41` aunque `ρ_{S0,CR} = 0`: medir `S(0)` antes del tratamiento **no** hace la selección independiente del resultado.

**Qué se propone, y qué no se ha hecho.** Se **propone** que la regla de §2.4 deje de usarse como conmutador de la hipótesis y que `S(0) < 20` se conserve como bandera descriptiva. **No se ha hecho**: §2.4 sigue redactada como procedimiento y `branch_decision.json` sigue siendo el registro obligatorio. La diferencia entre «propuesta» y «vigente» no es redaccional y por eso se repite en §2.3, aquí y en `OMEGA2` §5.0: si el propietario mantiene la lectura condicional, el precio está medido y es el de §2.4.2, y no hay ningún defecto que lo impida.

**Las tres reclamaciones fijas posibles.** Ninguna cambia un umbral del propietario; las tres eliminan el selector y tienen nivel exacto por ser intersección-unión de conjuntos fijos del espacio de parámetros:

| | Reclamación | Contraste | Potencia a n = 41 | n para 0,80 | Coste |
|---|---|---|---:|---:|---|
| **F-A** | `μ_ΔS > 15` **y** `μ_VD > 10` | IUT de dos pruebas unilaterales, α = 0,05 cada una | 0,3800 | **125 / 129** | ×3 |
| **F-B** | `μ_CR > 0,30` **y** `μ_VD > 10` | ídem | **0,8865** | **33 / 34** | el actual |
| **F-C** | `μ_CR > 0,30` **y** `μ_ΔS > 15` **y** `μ_VD > 10` | IUT de tres | 0,3800 | **125 / 129** | ×3 |

Potencia con `μ_CR = 0,45`, `S(0) ∼ N(40; 12²)`, `μ_VD = 20`, `ρ_{CR,VD} = 0,5`, `SD_CR = 0,30`, `SD_VD = 20`, 20.000 réplicas, **estimando media de razones bajo el modelo normativo** `normal_ratio` (D-25) y **sin** el error de medición de `S(0)`. F-A y F-C coinciden porque la cláusula absoluta los domina. El tamaño se busca sobre **todos los enteros** (`step = 1`) con la correlación propagada; los dos n de la tabla son el primero cuya estimación puntual llega a 0,80 y el primero cuya **cota inferior de Wilson** llega a 0,80 (OMEGA3-001).

**Esas potencias son condicionales a cuatro parámetros que no están medidos.** La banda de F-B, con un factor cada vez, va de **0,70** (`SD_VD = 28`) a **0,94** (`SD_CR = 0,20`) y cae a **0,38** en el conjunto pesimista (`SD_VD = 28`, `μ_CR = 0,40`, `μ_VD = 18`, `ρ = 0`); el detalle está en `OMEGA2` §4.7. **0,887 es el mejor de los escenarios plausibles, no el esperado**, y no puede citarse como potencia del sistema real. El error de medición de `S(0)` contribuye un 1,3 % a la varianza de `ΔS` y no explica ninguna de estas cifras.

**Cuál se adopta lo decidió el propietario el 2026-11-30: F-B (D-26)**, con la lectura conjunta de **D-22** (reclamación relativa fija + VD) y `E[CR]` como estimando según **D-23**; F-A y F-C quedan como análisis secundarios de sensibilidad. Lo que este documento ya no permite es presentar la rama condicional como un procedimiento con garantía.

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
| **F-primaria (confirmatoria)** | **P1:** H1, NÉMESIS vs. B4 (memoria plana) a **100 h** (`S(100)`, §2.1) · **P2:** H2, C1 vs. B (presupuesto fijo) | **Secuencia fija:** P1 es un **IUT de dos pruebas unilaterales a α = 0,05, sin repartir** (§2.3); P2 a α = 0,05 **solo si P1 se rechaza**. Sin multiplicador entre P1 y P2. | Decide la tesis central |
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

- **Justifica** una comparación pareada simple: potencia **0,808** bilateral y **0,888** unilateral al 5 % para `d_z = 0,5` (no 0,83: esa cifra venía de la aproximación normal; el «0,811 unilateral» que publicaban las versiones anteriores era el valor bilateral con otra etiqueta).
- **No justifica P1.** H1 exige dos condiciones conjuntas (§2.3). La potencia de la conjunción a n = 34 es **0,781–0,858** con el procedimiento adoptado (IUT unilateral, ρ_c de 0 a 0,9) y **0,654–0,757** si se usara el IC bilateral (§5.9). La cifra de 0,808 describe una prueba, no la que decide H1.
- **No justifica** declarar confirmatoria la familia secundaria: a n = 34 la potencia marginal con t es 0,69–0,73 y la de rechazar toda la familia, 0,39–0,62 (§5.6).
- **Tampoco** autoriza a decir «Holm = prueba con α/4»: el procedimiento completo tiene más potencia que su primer paso porque los contrastes siguientes se prueban con umbrales mayores.
- Por tanto: n = 34 se conserva solo como referencia de una **prueba única**, no de la campaña. **Las primarias se dimensionan con §5.9 y las secundarias con §5.6.** La cifra no se infla para conservar la potencia: se declara la potencia real y se cambia el tamaño o el estatus de la familia.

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
| Generador | generador PCG64 con semilla fija 20261127, una corriente por celda derivada de `(n, ρ, escenario)` |
| Incertidumbre Monte Carlo | **el intervalo de Wilson al 95 % de cada celda**, con su recuento y su denominador (§5.11). No se usa un margen genérico: el semiancho va de 0,002 (p ≈ 0,90) a 0,003 (p ≈ 0,05) con 20.000 réplicas, y es mayor en valores extremos |
| Criterios | FWER ≤ 0,05 en (a); potencia **marginal** en (b); potencia de la única verdadera en (c); P(rechazar **todas**) ≥ 0,80 si se quiere afirmar la familia entera |

**Resultados (n = 34, α = 0,05, t pareada, 20.000 réplicas):**

| ρ | FWER con todo nulo (recuento / 20.000; IC 95 %) | Potencia marginal (N = 80.000) | P(rechazar todas) (recuento / 20.000; IC 95 %) | P(rechazar la única verdadera) (recuento / 20.000; IC 95 %) |
|---:|---|---|---|---|
| 0 (independientes) | **0,0495 (990/20.000) [0,0466; 0,0526]** | 0,7284 | 0,3919 (7.838/20.000) [0,3852; 0,3987] | 0,6108 (12.216/20.000) [0,6040; 0,6175] |
| 0,2 | **0,0464 (928/20.000) [0,0436; 0,0494]** | 0,7194 | 0,4479 (8.957/20.000) [0,4410; 0,4548] | 0,6100 (12.201/20.000) [0,6033; 0,6168] |
| 0,5 | **0,0430 (861/20.000) [0,0403; 0,0460]** | 0,7101 | 0,5302 (10.604/20.000) [0,5233; 0,5371] | 0,6126 (12.252/20.000) [0,6058; 0,6193] |
| 0,8 | **0,0328 (655/20.000) [0,0304; 0,0353]** | 0,6882 | 0,6125 (12.250/20.000) [0,6057; 0,6192] | 0,6076 (12.152/20.000) [0,6008; 0,6143] |

**Barrido de n (8.000 réplicas por celda, `d_z = 0,5`; ρ = 0 añadido en esta ronda — OMEGA-AUD-005):**

| n | ρ = 0: P(todas) (8.000 réplicas) | ρ = 0: marginal | ρ = 0,2: P(todas) | ρ = 0,2: marginal | ρ = 0,5: P(todas) | ρ = 0,5: marginal |
|---:|---|---|---|---|---|---|
| 34 | 0,3884 (3.107/8.000) [0,3778; 0,3991] | 0,7270 | 0,4454 (3.563/8.000) [0,4345; 0,4563] | 0,7202 | 0,5367 (4.294/8.000) [0,5258; 0,5477] | 0,7120 |
| 40 | 0,5437 (4.350/8.000) [0,5328; 0,5546] | 0,8202 | 0,5821 (4.657/8.000) [0,5713; 0,5929] | 0,8127 | 0,6494 (5.195/8.000) [0,6388; 0,6598] | 0,7991 |
| 44 | 0,6332 (5.066/8.000) [0,6226; 0,6437] | 0,8663 | 0,6670 (5.336/8.000) [0,6566; 0,6772] | 0,8579 | 0,7252 (5.802/8.000) [0,7154; 0,7349] | 0,8506 |
| 48 | 0,7154 (5.723/8.000) [0,7054; 0,7252] | 0,9032 | 0,7352 (5.882/8.000) [0,7255; 0,7448] | 0,8946 | 0,7766 (6.213/8.000) [0,7674; 0,7856] | 0,8824 |
| 52 | 0,7750 (6.200/8.000) [0,7657; 0,7840] | 0,9276 | 0,7927 (6.342/8.000) [0,7837; 0,8015] | 0,9215 | 0,8196 (6.557/8.000) [0,8110; 0,8279] | 0,9100 |
| 53 | 0,7855 (6.284/8.000) [0,7764; 0,7944] | 0,9318 | 0,8107 (6.486/8.000) [0,8020; 0,8192] | 0,9299 | 0,8341 (6.673/8.000) [0,8258; 0,8421] | 0,9182 |
| 56 | 0,8327 (6.662/8.000) [0,8244; 0,8408] | 0,9482 | 0,8419 (6.735/8.000) [0,8337; 0,8497] | 0,9444 | 0,8665 (6.932/8.000) [0,8589; 0,8738] | 0,9379 |
| 60 | 0,8778 (7.022/8.000) [0,8704; 0,8847] | 0,9635 | 0,8742 (6.994/8.000) [0,8668; 0,8813] | 0,9575 | 0,8934 (7.147/8.000) [0,8864; 0,9000] | 0,9513 |

**Qué se sigue de aquí.**

1. **Los intervalos no demuestran que el FWER quede por debajo de 0,05 en todas las celdas.** Las cuatro estimaciones son 0,0495, 0,0464, 0,0430 y 0,0328 (990, 928, 861 y 655 rechazos sobre 20.000), con intervalos de Wilson [0,0466; 0,0526], [0,0436; 0,0494], [0,0403; 0,0460] y [0,0304; 0,0353]. El de ρ = 0 **incluye 0,05 y su límite superior (0,0526) está por encima**; el de ρ = 0,2 queda por debajo en esta ejecución (0,0494) y quedaba por encima en la registrada en la reconciliación ([0,0446; 0,0505]). Por tanto **la simulación es compatible con FWER ≤ 0,05 y no establece que se cumpla en todas las celdas**: con 20.000 réplicas, un FWER verdadero de 0,05 produce límites superiores por encima de 0,05 con probabilidad no despreciable. La cifra histórica de 0,052 de la fase 4 está a 1,3 errores típicos (`SE = sqrt(0,05·0,95/20.000) = 0,0015`) y **no es una infracción ni una confirmación**: es ruido de Monte Carlo en torno a 0,05, del lado alto.

2. **Garantía matemática: Holm controla el FWER bajo dependencia arbitraria.** El procedimiento escalonado de Holm garantiza `FWER ≤ α` para **cualquier** estructura de dependencia entre los valores p, con la única condición de que cada valor p marginal sea válido para su propia nula (uniforme, o estocásticamente mayor que uniforme, bajo `H0_j`). Holm (1979, *Scandinavian Journal of Statistics* **6**(2):65–70, JSTOR 4615733) lo demuestra «for any combination of true hypotheses»; la prueba corta está en Lehmann y Romano (2005, *Testing Statistical Hypotheses*, 3.ª ed., §9.1). La frase anterior de este documento —«bajo independencia o dependencia positiva»— describía **Hochberg y Hommel**, no Holm, y era falsa. Lo que sí hay que exigir aquí es la validez de los cuatro valores p: (i) el supuesto de la t pareada (diferencias aproximadamente normales, o n suficiente para el teorema central del límite; con n = 34 se reporta Shapiro-Wilk como descriptivo y la sensibilidad por Wilcoxon); (ii) la prueba fijada de antemano (bilateral, `df = n−1`, sin parada opcional y sin elegir la transformación después de ver los datos); (iii) una nula propia por contraste, con el efecto declarado en 0; (iv) la familia definida antes de mirar los valores p; (v) las cuatro diferencias calculadas sobre las mismas 41 corridas —la dependencia inducida **no** hay que modelarla para la garantía, solo para la potencia—.

3. **La simulación es una comprobación de la implementación, no una demostración.** Comprueba que el código aplica los umbrales en el orden correcto y que los estadísticos tienen la distribución supuesta; de hecho descubrió un error real (un factor compartido entre semillas que inflaba el FWER a 0,34). Su alcance son los escenarios simulados: ρ ∈ {0; 0,2; 0,5; 0,8}, m = 4, n = 34, `d_z = 0,5`. No dice nada de configuraciones no simuladas ni sustituye al punto 2.

4. **La potencia marginal a n = 34 es 0,688–0,728**, no 0,76. La simulación con `z` de la fase 3 publicaba 0,761 / 0,726. Las reproducciones con t pareada dan 0,7284 / 0,7194 / 0,7101 / 0,6882 en esta ronda (0,727 / 0,718 / 0,709 / 0,692 en la fase 4): coinciden dentro de Monte Carlo.

5. **La probabilidad de rechazar toda la familia a n = 34 es 0,392–0,613** y depende mucho de la correlación: cuanto más se mueven juntas las hipótesis, más probable es que un buen lote de semillas las sostenga todas. Ninguna de esas cifras es 0,80.

6. **Tamaños necesarios (t, α = 0,05), con ρ = 0 incluido:**

| Criterio | ρ = 0 | ρ = 0,2 | ρ = 0,5 | Adoptado |
|---|---:|---:|---:|---:|
| Potencia marginal ≥ 0,80 | n ≈ 40 | n ≈ 40 | n ≈ 40 | 40 |
| P(rechazar todas) ≥ 0,80 | n ≈ 54–55 | n ≈ 53 | n ≈ 52 | **53**, condicionado (§8) |

7. **Nulidad parcial: qué ocurre cuando solo una de las cuatro es verdadera.** Es el escenario que revela si Holm se comporta como debe:

| ρ | P(rechazar la única verdadera) | FWER parcial (≥ 1 falso rechazo entre las 3 nulas) | P(≥ 2 falsos rechazos) | Falsos rechazos esperados | P(rechazar las 4) |
|---:|---|---|---|---|---|
| 0 | 0,6108 (12.216/20.000) [0,6040; 0,6175] | **0,0439 (877/20.000) [0,0411; 0,0468]** | 0,0013 | 0,0452 | 0,0010 |
| 0,2 | 0,6100 (12.201/20.000) [0,6033; 0,6168] | **0,0435 (869/20.000) [0,0407; 0,0464]** | 0,0023 | 0,0460 | 0,0020 |
| 0,5 | 0,6126 (12.252/20.000) [0,6058; 0,6193] | **0,0405 (810/20.000) [0,0379; 0,0433]** | 0,0060 | 0,0481 | 0,0034 |
| 0,8 | 0,6076 (12.152/20.000) [0,6008; 0,6143] | **0,0321 (641/20.000) [0,0297; 0,0346]** | 0,0137 | 0,0536 | 0,0092 |

El FWER parcial queda **por debajo de 0,05 en los cuatro escenarios**, que es lo que exige el control fuerte: la garantía no depende de cuántas nulas sean verdaderas. Con dos verdaderas y dos nulas, el FWER es 0,0397 / 0,0398 / 0,0362 / 0,0312 para ρ = 0 / 0,2 / 0,5 / 0,8 y la probabilidad de rechazar las cuatro, 0,0010 / 0,0020 / 0,0034 / 0,0093. Los falsos rechazos son raros pero no imposibles, y cuando ocurren casi siempre son **uno**.

8. **De dónde sale `n ≈ 53` y de dónde no.** Sale de: `d_z = 0,5` en las cuatro hipótesis con efecto y 0 en las nulas; modelo exchangeable con factor por semilla; t pareada bilateral; m = 4; criterio «P(rechazar las cuatro) ≥ 0,80»; 8.000 réplicas por celda. **No** sale de una medición, ni de NÉMESIS, ni de un supuesto de independencia. Y **no es universal**: con ρ = 0, `n = 53` da 0,7855 [0,7764; 0,7944] y el objetivo se alcanza en **n = 54** (0,8059 [0,8003; 0,8113]). Por tanto la conclusión se limita expresamente a **ρ ≥ 0,2**: con ρ = 0 hacen falta 54–55 semillas, y con un `d_z` menor o un m mayor, más.

9. **Decisión de diseño:** a n = 41 la familia H3–H6 se declara **exploratoria**, con sus IC y sin corrección interpretativa, y no se usa para afirmar la tesis. Convertirla en confirmatoria exige **n ≈ 53 con ρ ≥ 0,2** (54–55 con ρ = 0) y el criterio que elija el propietario (`CLOSURE_REPORT` §11.13). Los 50/56 de la fase 3 se retiran: eran la salida de una simulación con `z`, y la variante m = 6 no corresponde a ninguna lista de seis hipótesis del diseño.

**Cómo se comprobó la propia simulación.** Una simulación de multiplicidad solo vale si reproduce lo que ya se sabe: (i) con ρ = 0 la potencia marginal debe coincidir con la de una t pareada única menos el coste de Holm, y da 0,726 frente a 0,808 sin corrección; (ii) el FWER debe quedar compatible con α dentro de su intervalo, y queda en 0,0328–0,0495 con límites superiores de hasta 0,0526 —lo que **no** demuestra FWER ≤ 0,05 y sí descarta una infracción grande, que es lo que la comprobación busca—; (iii) al aumentar n la potencia debe crecer de forma monótona, y crece; (iv) en el escenario de nulidad parcial el FWER debe seguir ≤ α, y queda en 0,033–0,044. Una primera versión de esta simulación compartía **un solo** factor entre todas las semillas, lo que rompía la independencia dentro de cada columna e inflaba el FWER hasta 0,34; se detectó por (ii) y se corrigió antes de publicar ninguna cifra.

### 5.7 Secuencia de las pruebas primarias (F3-05, F4-05)

La frase «H2 se prueba si H1 se rechaza» era ambigua: no distinguía entre rechazar una hipótesis sustantiva y rechazar una hipótesis nula. Definición completa:

| | P1 (H1) | P2 (H2) |
|---|---|---|
| **Hipótesis nula** | `H0₁: μ_CR ≤ 0,30` **o** `μ_VD ≤ 10` — unión de los dos márgenes (§2.3), no «Δ = 0» | `H0₂: ¬G1 ∨ ¬G2 ∨ (¬S1 ∧ ¬S2)` frente a **B**, con cada puerta definida por su margen (§5.10) |
| **Hipótesis alternativa** | `H1₁: μ_CR > 0,30` **y** `μ_VD > 10` | `H1₂: G1 ∧ G2 ∧ (S1 ∨ S2)` frente a **B** |
| **Qué significa rechazar** | que **ambas** condiciones superan su margen con un IC que lo respalda; **no** que la arquitectura sea buena | que C supera las cuatro magnitudes exigidas frente a B, con los márgenes respaldados por IC; no que C1 sea causalmente responsable |
| **Cuándo se ejecuta P2** | siempre (es la primaria de la tesis) | **solo si P1 rechaza**. Si P1 no rechaza, P2 no se ejecuta y no se reporta como prueba |
| **Control de tipo I** | α = 0,05 **unilateral por componente**; IUT de las dos condiciones sin repartir α (§2.3) | 0,05 condicionado a P1; **2,5 % por ruta** de S1/S2 (Bonferroni sobre la unión de éxitos) e IUT dentro de cada ruta (§5.10) |
| **Si P1 no rechaza** | se declara H1 no sostenida (o indeterminada si el IC es ancho) y **no** se prueba H2 | se reporta «no ejecutada por secuencia», nunca «H2 falsada» |

**Reglas de lenguaje, vinculantes.** «Rechazar H1» significa rechazar `H0₁`; nunca se escribe «rechazar la hipótesis» para referirse a la sustantiva. Un resultado no significativo no es evidencia de la nula: se reporta la cota y se distingue «no sostenida» de «falsada» con el criterio de §2 (CR/VD y la cota de la diferencia).

**Multiplicidad de CR y VD.** Son dos condiciones conjuntas de la misma prueba, no dos pruebas independientes: se rechaza `H0₁` solo si ambas se cumplen y no se reparte α entre ellas, porque una intersección no lo exige (§2.3). El precio es que la potencia de P1 es menor que la de una sola comparación: **0,781–0,809** a n = 34 según ρ_c, frente a 0,808 bilateral (0,888 unilateral) de una prueba única; y **0,871–0,910 a n = 41** (§5.9). Ese precio está calculado, no supuesto.

### 5.8 De `d_z` a la importancia práctica (F3-06)

`d_z = 0,5` no es un umbral de importancia: es una convención de tamaño. La cadena que las conecta es explícita y **no** supone equivalencia entre puntos y desviaciones típicas:

1. **Umbral de importancia, fijado antes de los datos:** +10 puntos de batería sobre B4 (**VD**) y +30 % sobre `S(0)` (**CR**). Estos son los números que deciden.
2. **`d_z` depende de la varianza, que no se conoce:** `d_z = Δ/SD_diff`. Con Δ = 10 puntos, `d_z = 0,5` implica `SD_diff = 20 puntos`; `d_z = 1,0` implica `SD_diff = 10 puntos`. **No se puede asumir `SD_diff`.**

**Las dos desviaciones no son la misma y no se intercambian.**

| | **CR** | **VD** |
|---|---|---|
| Escala | **adimensional**: razón `(S(100) − S(0))/S(0)` | **puntos de batería** (0–100) |
| Margen | 0,30 (30 % del cero propio) | 10 puntos |
| `SD` que define `δ` | `SD_CR`, desviación entre semillas de la razón | `SD_VD`, desviación entre semillas de la diferencia en puntos |
| Qué significa `δ_CR = 0,5` | que la mejora media verdadera está **medio desvío típico de la razón** por encima de 0,30; p. ej. `μ_CR = 0,45` ⇒ `SD_CR = 0,30` | que la ventaja media verdadera está **medio desvío típico en puntos** por encima de 10; `μ_VD = 20` ⇒ `SD_VD = 20` |
| Origen de la referencia | **ninguna referencia previa**: `SD_CR` es un supuesto de planificación sin datos | 20 puntos: es el único supuesto de planificación escrito en el proyecto y **no está medido**; sirve para fijar la convención, no como hecho |
| Validez | un `SD_CR` de 20 «puntos» no significa nada: la razón no está en puntos | 20 puntos es plausible para una diferencia de batería, pero ningún piloto lo ha producido todavía |

La versión anterior aplicaba a CR la desviación de VD («la misma convención de §5.8 con `SD_diff = 20` puntos»), lo que solo tiene sentido si CR estuviera en puntos. No lo está. Los dos `δ` se declaran por separado y el piloto estima cada uno; mientras no haya estimación, **los dos son supuestos de planificación**, no parámetros observados.
3. **El piloto estima `SD_CR`, `SD_VD`, `SD_ΔS` y `ρ_c`** (n = 5, IC bootstrap) y con ellas se fija el `δ` que se usará para dimensionar F5. La regla anti-sesgo: el numerador es siempre el umbral de importancia Δ = 10 puntos, **nunca el efecto observado en el piloto**. Si el piloto muestra un efecto mayor, no se usa para reducir n.
4. **Si la `SD` del piloto es alta**, el `δ` resultante baja y n sube: para VD, `SD_VD = 20` → `δ = 0,5` → n = 30–35; `SD_VD = 25` → `δ = 0,4` → n ≈ 50; `SD_VD = 14` → `δ = 0,71` → n ≈ 18. La tabla de §5.2 da el tamaño de una prueba única y §5.9 el de la conjunción, que es la que decide.
5. **Si el tamaño resultante supera 60 semillas**, el propietario decide entre ampliar la campaña o aceptar menor potencia con un IC más ancho; no se recorta el umbral para que quepa.
6. El piloto **puede** estimar `SD_diff`, pero **no** puede fijar Δ: si al ver los datos se cambiara Δ, el pre-registro quedaría invalidado.

### 5.9 Potencia de la conjunción de H1 (F4-04)

Los 0,808 de §5.2 son la potencia de **una** comparación pareada. H1 exige **dos** condiciones a la vez (§2.3), y la potencia de una conjunción no es la de sus partes: es menor, y depende de cómo se muevan juntas.

**Modelo declarado.** Por semilla se observan dos diferencias pareadas, `(CR_i, VD_i)`, con correlación `ρ_{CR,VD}` (alias `ρ_c`, §2.4.2). Cada condición se estandariza por **su propia** desviación: `δ_CR = (μ_CR − 0,30)/SD_CR` y `δ_VD = (μ_VD − 10)/SD_VD` (§5.8). «`δ = 0,5`» significa «el efecto verdadero está medio desvío típico por encima del margen»; **no** afirma que las dos desviaciones valgan 20 puntos. Se simulan las 41 semillas, se calculan las dos t pareadas **unilaterales** a α = 0,05 sobre las diferencias por semilla (Alternativa A de §2.3) y se exige que **ambas** rechacen; se compara con la Alternativa B (α = 0,025 por componente). 20.000 réplicas por celda, **cada celda con su intervalo de Wilson y su recuento**.

Esta tabla es la conjunción de las dos componentes **dentro de una rama**, con la rama ya fijada. La rama CR′ y la selección por `S(0)` **no** se leen de aquí: se calibran en §2.4.2, y su potencia no es la de esta tabla.

**Potencia de la conjunción — Alternativa A adoptada — con `δ_CR = δ_VD = 0,5` (p̂ [IC 95 %], 20.000 réplicas):**

| n | ρ_c = 0 | ρ_c = 0,3 | ρ_c = 0,5 | ρ_c = 0,7 | ρ_c = 0,9 |
|---:|---|---|---|---|---|
| 34 | 0,7815 [0,7757; 0,7872] | 0,8031 [0,7975; 0,8085] | 0,8086 [0,8031; 0,8140] | 0,8273 [0,8219; 0,8324] | 0,8578 [0,8528; 0,8625] |
| 41 | **0,8714** [0,8667; 0,8760] | **0,8751** [0,8704; 0,8796] | **0,8871** [0,8826; 0,8914] | **0,8989** [0,8946; 0,9030] | **0,9096** [0,9055; 0,9135] |
| 44 | 0,8940 [0,8897; 0,8982] | 0,9032 [0,8990; 0,9072] | 0,9045 [0,9004; 0,9085] | 0,9090 [0,9049; 0,9129] | 0,9298 [0,9262; 0,9333] |
| 48 | 0,9238 [0,9200; 0,9274] | 0,9281 [0,9244; 0,9315] | 0,9331 [0,9295; 0,9364] | 0,9344 [0,9309; 0,9377] | 0,9459 [0,9427; 0,9490] |
| 52 | 0,9435 [0,9402; 0,9466] | 0,9473 [0,9441; 0,9503] | 0,9515 [0,9484; 0,9544] | 0,9537 [0,9507; 0,9565] | 0,9631 [0,9604; 0,9657] |
| 56 | 0,9609 [0,9582; 0,9635] | 0,9597 [0,9568; 0,9623] | 0,9625 [0,9598; 0,9650] | 0,9645 [0,9618; 0,9670] | 0,9703 [0,9679; 0,9726] |

**La misma tabla con la Alternativa B (IC bilateral del 95 %, rechazada), para que el coste sea visible:**

| n | ρ_c = 0 | ρ_c = 0,3 | ρ_c = 0,5 | ρ_c = 0,7 | ρ_c = 0,9 |
|---:|---|---|---|---|---|
| 34 | 0,6541 [0,6474; 0,6606] | 0,6754 [0,6688; 0,6818] | 0,7000 [0,6936; 0,7063] | 0,7168 [0,7106; 0,7231] | 0,7570 [0,7510; 0,7629] |
| 41 | 0,7652 [0,7593; 0,7710] | 0,7863 [0,7806; 0,7919] | 0,7984 [0,7928; 0,8040] | 0,8133 [0,8078; 0,8186] | 0,8399 [0,8348; 0,8449] |
| 44 | 0,8124 [0,8069; 0,8177] | 0,8191 [0,8137; 0,8244] | 0,8318 [0,8266; 0,8369] | 0,8477 [0,8426; 0,8526] | 0,8676 [0,8628; 0,8722] |
| 48 | 0,8573 [0,8524; 0,8621] | 0,8646 [0,8597; 0,8692] | 0,8707 [0,8659; 0,8752] | 0,8795 [0,8749; 0,8839] | 0,8949 [0,8905; 0,8990] |

**Sensibilidad a la correlación y al efecto de VD:**

| Escenario (n = 41, Alternativa A) | ρ_c = 0 | ρ_c = 0,3 | ρ_c = 0,5 | ρ_c = 0,7 | ρ_c = 0,9 | n para 0,80 |
|---|---|---|---|---|---|---|
| `δ_CR = δ_VD = 0,5` | 0,8714 | 0,8751 | 0,8871 | 0,8989 | 0,9096 | 35 (ρ_c = 0) – 30 (ρ_c = 0,9); 34 en 0,3–0,5 |
| `δ_CR = 0,5`; `δ_VD = 0,35` | 0,6674 | 0,6731 | 0,6886 | 0,7022 | 0,7118 | 56 (ρ_c = 0) – 52 (ρ_c = 0,9) ± 1 |

**Cómo se lee «n para 0,80».** La columna anterior es el menor `n` en el que la **estimación puntual** de la potencia alcanza 0,80 (20.000 réplicas por celda, pasos de 1). Ese criterio **no garantiza** 0,80: una estimación puntual de 0,8038 tiene límite inferior de Wilson 0,7982. Con la regla más exigente —límite inferior del IC de Wilson ≥ 0,80— el mínimo sube una o dos semillas: **30–36** con `δ_VD = 0,5` y **52–56** con `δ_VD = 0,35`, según ρ_c. Ninguna de las dos columnas es una garantía, y **±1 semilla está dentro del ruido de Monte Carlo** (error típico ≈ 0,003 con 20.000 réplicas en esta zona de potencia): los mínimos deben leerse como rangos, no como cuentas exactas. Dependen además de supuestos que no están medidos (`SD_CR`, `SD_VD`, `ρ_{CR,VD}`).

**Lectura.**

1. **Con el procedimiento adoptado, n = 34 roza 0,80 y no lo alcanza en el peor caso**: 0,7815 [0,7757; 0,7872] con ρ_c = 0 y 0,8086 [0,8031; 0,8140] con ρ_c = 0,5. El intervalo de ρ_c = 0 **no contiene 0,80**, así que con n = 34 y correlación baja la potencia no está establecida; hace falta n = 35 (0,8009) para que la estimación puntual cruce 0,80 en ese extremo.
2. **Con la Alternativa B, n = 34 da 0,654–0,757 y n = 41 da 0,765–0,840**: el objetivo de 0,80 solo se alcanza a partir de n = 41 y con ρ_c alta. Ésa es la razón por la que B no se adopta, no el tamaño.
3. **La correlación importa en la dirección contraria a la intuición.** Para una conjunción, ρ_c **baja** es el caso malo (ambas condiciones deben cruzar su margen por separado); ρ_c alta concentra el riesgo en una sola dimensión. El peor caso con A es ρ_c = 0 y a n = 41 sigue dando 0,8714 [0,8667; 0,8760].
4. **Un `δ_VD = 0,35` cambia el plan, no la conclusión.** A n = 41 la conjunción cae a 0,667–0,712 y harían falta **52–56** semillas. Ningún tamaño razonable protege a la vez contra ρ_c = 0 y `δ_VD = 0,35` sin declararlo; por eso el piloto estima ambas y el propietario decide el coste.
5. **No se describe n = 41 como conservador sin límite.** Lo es frente a ρ_c: 41 supera el mínimo 30–35 y da ≥ 0,871 en todo el rango, con intervalos que no tocan 0,80. **No** lo es frente a `δ_VD`: si VD cae a 0,35, 41 no llega a 0,80. Y nada de esto demuestra un límite inferior de ρ_c: el piloto de cinco semillas da una estimación con un IC muy ancho, no una cota poblacional.
6. **Nada de esto es una medición.** `SD_CR`, `SD_VD`, `SD_ΔS` y `ρ_{CR,VD}` son supuestos de planificación; el piloto las estima y con ellas se **revisa n al alza**. La regla anti-sesgo de §5.8 sigue vigente: el numerador es el margen, nunca el efecto observado. Y la rama de reserva **no** hereda esta potencia (§2.4.2).

**Decisión de alcance pendiente.** Planificar F5 con **n = 41** (100 h por corrida) en lugar del mínimo 30–35 es una decisión del propietario (`CLOSURE_REPORT` §11.17), porque cambia el coste. Lo que este documento ya no permite es presentar n = 34 como potencia suficiente para H1 **bajo la Alternativa B**, ni presentar 41 como el mínimo bajo la Alternativa A.

### 5.10 H2 como procedimiento estadístico (F4-05, F4-06, F4-07)

La regla `G1 ∧ G2 ∧ (S1 ∨ S2)` era un criterio, no un procedimiento: no decía qué comparador decide, cómo se controla el error al ofrecer dos rutas, ni qué intervalo debe superar cada puerta. Se cierra aquí.

**Comparador: uno solo, y la jerarquía es la misma en todos los documentos.**

| Elemento | Función | ¿Decide H2? |
|---|---|---|
| **B** (presupuesto fijo, prioridad estática) | **comparador primario** | **sí**: es la política que H2 afirma superar |
| **A** (ejecutar todo) | comprobación secundaria **pre-registrada**, con su IC | **no**: se reporta, no se exige |
| **D** (oráculo retrospectivo) | oráculo/cota superior, no comparador causal | no |

El contraste primario de H2 es **C frente a B**. **A** no es una política competidora sino el coste de referencia sin política, y exigir victoria frente a ambos convertía una hipótesis de eficiencia en dos pruebas con el mismo α. D no se compara: es una cota superior calculada sobre las trazas de A y B. Este cambio de comparador se declara como decisión del propietario (§11.19) porque modifica el criterio de una hipótesis primaria; hasta que la apruebe, el texto vigente es éste —B decide, A se reporta— y la fila de la matriz §2 se ha corregido para que no exija «lo mismo frente a A».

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

### 5.11 Reproducibilidad estadística (OMEGA-AUD-006)

Los cálculos de planificación de esta matriz se ejecutaron primero **fuera del repositorio**, en un directorio temporal que no se conservó. Desde la ronda OMEGA-2 viven en `tools/statistical-audit/` —motor, verificador y pruebas—, añadidos **sin autorización expresa** y registrados como ampliación de alcance (`docs/review/OMEGA2_STATISTICAL_VALIDITY.md` §7.2). Esta sección existe para que un revisor pueda reejecutarlos y para que no se confunda «reconstruible» con «reproducido». El motor es una **reimplementación** del modelo declarado, no el programa original.

| Elemento | Valor exacto |
|---|---|
| Intérprete | CPython 3.12.3 (GCC 13.3.0), Linux x86-64 |
| NumPy | 2.5.5 |
| SciPy | 1.18.1 |
| Generador | `numpy.random.Generator(numpy.random.PCG64)`, instanciado con `numpy.random.SeedSequence([20261128, c])` |
| Semilla maestra | `20261128`; `c` es un entero distinto por celda |
| Regla por celda | numeración correlativa por sección: 1–4 Holm (ρ = 0), 5–8 (ρ = 0,2), 9–12 (ρ = 0,5), 13–16 (ρ = 0,8), en el orden ninguna / todas / una / dos; 100+ el barrido de n; 200+ la conjunción; 300+ los mínimos; 400+ el adaptativo; 500+ las probabilidades de rama; 600+ las nulas de la rama CR; 700+ las de CR′; 800+ la potencia; 900+ la nula global de §2.4.2 |
| Distribuciones | normal estándar para factores y errores; t de Student para los estadísticos y los valores críticos (`df = n−1`) |
| Réplicas | 20.000 por celda en §2.4.2, §5.6 (tabla principal), §5.9 y en cada n de las búsquedas de mínimo; 8.000 por celda en los barridos de n |
| Wilson | `p̂_w = (p̂ + z²/2n)/(1 + z²/n)`, semiancho `h = z·sqrt(p̂(1−p̂)/n + z²/(4n²))/(1 + z²/n)`, `z = 1,959964`; sin corrección de continuidad |
| Mínimos | búsqueda sobre **todos los enteros** (`step = 1`), con la correlación propagada; se publican por separado el menor n cuya **estimación puntual** ≥ 0,80 y el menor n cuya **cota inferior de Wilson** ≥ 0,80. F-B: 33/34 con ρ = 0,5 y 35/36 con ρ = 0 |
| Clasificación de la evidencia | recalculado independientemente · simulado y documentado por el agente · verificado matemáticamente · no reproducido · pendiente de medición |

**Fórmulas.** (i) t pareada por semilla: `t_j = (d̄_j − m_j)/(s_{d,j}/sqrt(n))`, con `m_CR = 0,30`, `m_ΔS = 15`, `m_VD = 10`, `df = n−1`; rechazo si `t_j > t_{0,95;n−1}` (A) o `t_j > t_{0,975;n−1}` (B). (ii) Holm: `p_(k) ≤ α/(m−k+1)` de forma escalonada, `p = 2(1 − F_t(|t|; n−1))`. (iii) Dependencia de la familia: `D_ij = δ_j + sqrt(ρ)·F_i + sqrt(1−ρ)·E_ij`, con `F_i` compartido por las cuatro hipótesis de la misma semilla. (iv) Conjunción: `X_ij = δ_j + sqrt(ρ_{CR,VD})·Z_i + sqrt(1−ρ_{CR,VD})·ε_ij`. (v) Adaptativo: `S(0)_i ∼ N(μ0, σ0²)`, mediciones `S(0)_i + N(0; 3²)`, `CR_i = μ_CR + ρ_{S0,CR}·SD_CR·Z_i + sqrt(1−ρ²_{S0,CR})·SD_CR·W1_i`, `VD_i` análogo con `ρ_{S0,VD}` y `ρ_{CR,VD}`, `ΔS_i = CR_i·S(0)_i`; rama `CR′` si `min_i S(0)_i < 20`. **(vi)** El estimando de la rama relativa es `E[CR_i] > 0,30` —**media de razones**, §2.3—, no `E[ΔS]/E[S(0)]`; la alternativa de razón de medias se contrasta con `E[ΔS_i − 0,30·S(0)_i] > 0` y su elección es D-23 (`OMEGA2` §3.4). **(vii)** El error de medición de `S(0)` (cinco mediciones, SD 3) entra sólo en `ΔS`: aporta `3²/5` de varianza y su efecto medido sobre la potencia es < 0,002 (`OMEGA2` §4.5).

**Conteos y denominadores.** Están en cada celda de §2.4.2, §5.6 y §5.9: recuento de rechazos, denominador (réplicas, o réplicas × 4 en la potencia marginal) y denominador efectivo cuando la celda es condicional a una rama.

**Comandos.** El código se conserva en `tools/statistical-audit/` (aislado de la aplicación; instalación y alcance en su `README.md`): `python3 -m venv .venv`, `pip install -r requirements.txt`, `python omega_sim.py --sections all` (4 min 26 s en una CPU; escribe `results/omega2_results.json` con `script_sha256` y `results_body_sha256`), `python make_manifest.py` (escribe `results/omega2_manifest.json` con hashes, versiones, semillas, corrientes, recuentos y denominadores), `python check_documents.py` (contrasta **31 filas / 68 valores** publicados con una ejecución nueva y falla ante discrepancia), `python compare_runs.py` (compara dos ejecuciones: cada recuento exacto, cada flotante dentro de una tolerancia escalada de 1e-9), `python verify_manifest.py` (integridad del manifiesto y del inventario de celdas) y `python -m unittest discover -s tests` (**151 pruebas** internas; otras **21** en `reference_checks/`). Semilla maestra 20261128; una corriente PCG64 por celda; cada celda guarda `k`, `n`, estimación, intervalo y la procedencia (`model`, `rho`, `measure_sd`). El JSON registra `script_sha256` y `results_body_sha256` para que una edición del motor o del registro sea detectable.

**Qué se reprodujo y qué no.**

| Clasificación | Qué abarca |
|---|---|
| **Recalculado independientemente en esta ronda** | Todas las tablas de §2.4.2, §5.6 y §5.9, y los mínimos de n. Recuentos nuevos, no copiados |
| **Verificado matemáticamente** | Fórmula de Wilson; garantía de Holm bajo dependencia arbitraria (Holm 1979); cota `P(rechazo de la conjunción) ≤ P(rechazo de una componente) ≤ α` del IUT; valores críticos `t_{0,95;33} = 1,6924`, `t_{0,975;33} = 2,0345`, `t_{0,975;4} = 2,7764`; `1 − (1−p)^41` |
| **Simulado y documentado por el agente** | Todas las probabilidades de Monte Carlo de esta matriz. Comprueban la implementación, no los teoremas |
| **No reproducido** | Las cifras de la fase 3 y de la fase 4 cuyo generador y semilla no se conservaron. Están marcadas como superadas donde aparecen y **no** deben citarse como vigentes |
| **Pendiente de medición** | `SD_CR`, `SD_VD`, `SD_ΔS`, `ρ_{S0,CR}`, `ρ_{S0,VD}`, `ρ_{CR,VD}`, `ρ_{ΔS,VD}`, la distribución de `S(0)`, y toda cifra de NÉMESIS |

**Estado de la reproducibilidad (OMEGA2-AUD-005).** La limitación anterior —«el programa era temporal y no se conserva»— queda retirada. El motor se conserva en `tools/statistical-audit/`, con dependencias fijadas y gratuitas, semilla maestra, corriente por celda y un verificador que contrasta **31 filas publicadas (68 valores)** con una ejecución nueva —**0 discrepancias** dentro de Monte Carlo— y un manifiesto con hashes, versiones, semillas y recuentos. En la ronda OMEGA-2 eran 16 filas y 40 valores. Lo que sí hay que decir con precisión: el programa nuevo es una **reimplementación** del modelo declarado, no el programa original de la ronda OMEGA, que se perdió; reproduce sus valores, y eso es lo que se afirma. Las cifras de las fases 3 y 4, cuyo generador no se conservó, siguen marcadas como superadas y no deben citarse.


### 5.12 Alternativas al selector (OMEGA-2)

El diagnóstico de §2.4.3 obliga a comparar salidas, no a elegir una. El detalle matemático de cada alternativa —formulación, nula, garantía, potencia, semillas, coste, supuestos, ventajas, desventajas y riesgos residuales— está en `docs/review/OMEGA2_STATISTICAL_VALIDITY.md` §4. Aquí queda la tabla que permite decidir.

| | A — piloto | B — basal independiente | C — división | D — calibrado | E — reclamación fija |
|---|---|---|---|---|---|
| ¿α ≤ 0,05 para la **reclamación completa**? | **no** | **no** | **no** | **no** en los escenarios estudiados | **sí** (IUT) |
| α de su propia nula | sí | sí | sí | sí, por construcción | sí |
| Potencia a n = 41 | 0,69–0,78 | ≈ 0,89 | 0,84 / 0,77 / 0,69 (k = 5/10/15) | ≈ 0,89, pero a un α inservible | **0,8865** (F-B) / 0,3800 (F-A, F-C) |
| Semillas para 0,80 | 41 + n_p | 41 | 41 (−k) | — | **33–34** (F-B) / **125–129** (F-A, F-C) |
| Coste extra | piloto | 41 baterías basales | potencia | ninguno | ninguno / ×3 |
| Riesgo residual | discrepancia de rama **0,71** (5) / **0,58** (10); sigue afirmando la cláusula falsa en 0,40 / 0,31 | discrepancia ≈ 0,23 (aritmética) | discrepancia + menos potencia | potencia legítima ≈ 0 | alcance de la reclamación |

**Resultados de imposibilidad, no de preferencia.**

- **D no funciona en los escenarios estudiados.** Con `μ0 = 20`, `μ_CR = 0,75` (`E[ΔS] = 15`, cláusula absoluta falsa) la decisión se produce en **0,9789** de las campañas y **0,9414** afirman la cláusula falsa. Con la **misma regla**, cuando las dos cláusulas son verdaderas (`μ_CR = 0,45`), la potencia es **0,4102**: el selector no elige la mejor de las dos ramas, mezcla una rama con potencia 0,887 y otra con 0,389. Bajar la cláusula falsa a ≤ 0,05 exige `α_c ≈ 10⁻⁸` —medido: 0,0257— y allí la potencia legítima es **0,0001**. El alcance es el de la simulación, no una imposibilidad general: el nivel necesario depende de `μ_ΔS`, que no se conoce, y la calibración usa el mismo contraste para la cláusula cierta y la falsa.
- **A y B no cumplen el objetivo obligatorio** porque la rama sigue eligiendo qué se contrasta. A añade un problema propio: la regla es un **mínimo sobre n**, y un piloto de 5 semillas estima `P(min_{5} S(0) ≥ 20)` (0,78), no `P(min_{41} S(0) ≥ 20)` (0,13). Se arreglaría con una regla sobre la **proporción** de semillas bajo el suelo, no sobre el mínimo.
- **C** es el reparto honesto si se insiste en adaptar, y es el que más potencia cuesta por unidad de información.

**Conclusión, con la decisión ya tomada (D-26).** Sólo la familia E alcanza el objetivo obligatorio **bajo los supuestos declarados**, y dentro de ella la elección entre F-A, F-B y F-C es de coste y de alcance, no de validez: F-B conserva el plan de 41 semillas y renuncia a la cláusula **absoluta** como confirmatoria; F-A y F-C la conservan y piden ≈126. El propietario **adoptó F-B** en D-26: es la reclamación primaria y es la tabla de §2.3. F-A y F-C quedan como análisis secundarios de sensibilidad con su propio nivel IUT, sin capacidad de sustituir a F-B ni de rescatar una H1 que no haya cumplido sus criterios. La consecuencia de haber elegido F-B —y no F-A o F-C— es que la cláusula absoluta `μ_ΔS > 15` **no** es confirmatoria; sigue siendo un análisis secundario declarado, y su potencia a n = 41 (0,3800) se publica para que nadie la lea como confirmatoria.

### 5.13 Los cuatro escenarios, separados (D-25, ronda OMEGA-3)

Las cifras de esta matriz pertenecen a **uno** de estos cuatro escenarios y no se mezclan entre ellos:

| # | Escenario | Estatus | Qué aporta | Qué no se le puede pedir |
|---|---|---|---|---|
| 1 | `normal_ratio` (`CR` normal, `ΔS = CR·S(0)`) | **Modelo normativo** | Potencia, nivel, estimandos y dimensionamiento principales | Nada fuera del modelo declarado |
| 2 | `ratio_of_normals` (`ΔS` y `S(0)` normales, `CR = ΔS/S(0)`) | **Diagnóstico** | Colas, inestabilidad, sensibilidad, correlaciones generadas | Momentos poblacionales (no existen: `φ_{S(0)}(0) > 0`) ni potencia válida de una media inexistente |
| 3 | `S(0) ≥ 20` truncado | **Alternativa exploratoria** | Consecuencias de restringir de verdad el soporte del denominador | Ser el procedimiento vigente o equivaler al suelo operativo |
| 4 | Procedimiento adaptativo de §2.4 | **Escenario operativo independiente; fuera del procedimiento inferencial desde D-26** | Sus dos contrastes, su regla de selección y su estimando propios, y la demostración de que la unión de sus nulas no controla el error | Confundirse con el escenario 3 (seleccionar semillas según `S(0)` **no** trunca la distribución); gobernar la hipótesis primaria (D-26 lo prohíbe: el selector es elegibilidad) |

En el escenario 4, `rho_cr_vd` es la correlación **total** `corr(CR, VD)` y el generador invierte analíticamente el residual que exige el factor de línea base compartido; las combinaciones no alcanzables se rechazan en lugar de generar una muestra con otra correlación (OMEGA3-012). Las filas de §2.4.2 con correlaciones de línea base no nulas se regeneraron y siguen siendo las publicadas.

El modelo normativo no se cambia sin una nueva decisión expresa del propietario. El detalle de la justificación y las limitaciones está en `OMEGA2` §11.7; las decisiones, en `DECISION_LOG` DEC-021.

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
- Presentar la familia secundaria como confirmatoria a n = 41: es exploratoria (§5.6); confirmarla exige ≈ 53.
- Sustituir «no se rechazó» por «se demostró que no hay efecto».
- Declarar H1 con una sola de sus dos condiciones (CR o VD), con la constancia de parámetros como evidencia, o con `S(50)` en lugar de `S(100)`.
- Probar H1 contra «Δcapacidad > 0» en vez de contra sus dos márgenes (§2.3).
- Cambiar de CR a CR′ después de ver los resultados (§2.4).
- Comparar brazos de H2 sin la puerta de CPU o sin la de latencia: la regla es conjunta (`ARCHITECTURE` §5.8).
