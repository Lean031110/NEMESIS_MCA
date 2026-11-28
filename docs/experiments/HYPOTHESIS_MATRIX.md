# Matriz canónica de hipótesis y experimentos

**NÉMESIS MCA** · Versión 1.1 · 2026-11-28 · Revisión de coherencia de las fases 2–4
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
| Potencia conjunta a n = 41, ρ_c ∈ [0; 0,9], `δ = 0,5` | **0,873–0,912** | 0,772–0,840 |
| n para 0,80 con ρ_c = 0,5 | **34** | 41 |
| n para 0,80 con ρ_c = 0 | **35** | 44 |
| n para 0,80 con `δ_VD = 0,35` | **54–55** | 68 |

**Se adopta la Alternativa A.** La razón es estructural, no de conveniencia:

1. **H1 es una intersección, y una intersección no se reparte α.** Bajo `H0₁` (unión) al menos una componente es nula; exigir que **ambas** rechacen hace que `P(rechazar ambas) ≤ P(rechazar la nula) ≤ 0,05`. Ésa es la propiedad definitoria del IUT. Repartir α es obligatorio en una **unión** de éxitos —por eso H2 sí reparte α/2 entre S1 y S2 (§5.10)— y es innecesario aquí.
2. **La Alternativa B no compra nada inferencial y cuesta potencia.** B es exactamente «α = 0,025 por componente»: es válida, pero su error de tipo I ya está por debajo de 0,025 y su potencia conjunta a n = 41 cae a 0,772 con ρ_c = 0 —por debajo del objetivo—. La frase anterior «0,80 a n = 41» solo era cierta para ρ_c ≥ 0,4, una condición que ningún documento declaraba.
3. **Con A, n = 41 deja de ser el mínimo y pasa a ser holgado.** El mínimo con `δ = 0,5` es 34–35; 41 da 0,873–0,912. Mantener 41 **no** es consecuencia de A: es la decisión de alcance ya pendiente (§11.17 de `CLOSURE_REPORT`) y compra margen frente a ρ_c ≈ 0 y frente a un `δ_VD` menor. Si el propietario prefiere 35, A lo permite sin bajar de 0,80; con B no.

**Procedimiento normativo.** Para `j ∈ {CR, VD}` se hace una prueba t pareada **unilateral** sobre las diferencias por semilla, α = 0,05 por componente (y bootstrap de 10 000 remuestreos sobre semillas para la cota, como sensibilidad). Se rechaza `H0₁` si la cota inferior unilateral del 95 % de `μ_CR` supera 0,30 **y** la de `μ_VD` supera 10. La cota unilateral del 95 % es el límite inferior de un IC **bilateral del 90 %**; el IC bilateral del 95 % se reporta **además**, para estimación, y no se usa para decidir. Lo que cuesta la conjunción frente a una prueba única se cuantifica en §5.9.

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
7. **La rama es de campaña, no de semilla.** Si una sola de las 41 corridas tiene `S(0) < 20`, **toda** la campaña se analiza con CR′. No se elige rama por semilla ni se reportan las dos y se escoge la favorable.
8. **Registro reproducible.** El manifiesto guarda `S(0)` de cada corrida, la regla aplicada (`CR` o `CR′`), el hash del pre-registro y el orden de lectura: el selector solo puede leer la columna `S(0)`. Se publica un `branch_decision.json` con la lista de `S(0)`, el mínimo y la rama resultante.

**Las dos ramas, formalizadas.** Son dos contrastes distintos y cada uno tiene su propia nula, su propio margen y su propia potencia. No se hereda la potencia de la otra.

| | **Rama CR** (por defecto) | **Rama CR′** (reserva) |
|---|---|---|
| Hipótesis nula | `H0_CR: μ_CR ≤ 0,30` | `H0_CR′: μ_ΔS ≤ 15` |
| Hipótesis alternativa | `H1_CR: μ_CR > 0,30` | `H1_CR′: μ_ΔS > 15` |
| Variable | `CR_i = (S_i(100) − S_i(0)) / S_i(0)` (adimensional) | `ΔS_i = S_i(100) − S_i(0)` (puntos, 0–100) |
| Mejora alternativa | +30 % relativo al cero propio | **+15 puntos** absolutos (reserva, no equivalente al 30 %) |
| Umbral de éxito | 0,30 | 15 puntos |
| Regla de rechazo | t pareada unilateral, α = 0,05; cota inferior unilateral del 95 % > 0,30 | ídem, cota > 15 |
| Potencia (procedimiento) | `δ_CR = (μ_CR − 0,30)/SD_CR`; simulación de la conjunción con VD (§5.9) | `δ_CR′ = (μ_ΔS − 15)/SD_ΔS`; simulación de la conjunción con VD (§5.9) |
| Potencia a `δ = 0,5`, n = 41, ρ_c = 0,5 | **0,880** | **0,880** (mismo valor por construcción del modelo estandarizado; ver más abajo) |
| n para 0,80 con `δ = 0,5` | 34 (ρ_c = 0,5) / 35 (ρ_c = 0) | 34 / 35 |
| n para 0,80 con `δ = 0,35` | 54–55 | 54–55 |
| Estado | aprobable; umbral propuesto pendiente del propietario | **pendiente del propietario** (suelo 20 y reserva +15) |

**Por qué las potencias coinciden y por qué eso no es reutilizar la de CR.** Bajo el modelo declarado, la potencia depende solo de `δ_j`, de n y de ρ_c: si `δ_CR = δ_CR′ = 0,5`, los dos contrastes son el mismo cálculo estandarizado. La coincidencia es un **resultado derivado**, no una herencia: lo que no se hereda es el supuesto sobre la desviación. `SD_CR` es adimensional y `SD_ΔS` está en puntos de `S`; no son intercambiables y ninguna de las dos está medida (véase §5.8). Si `SD_ΔS` resulta ser 25 puntos en vez de 20, `δ = 0,5` ya no corresponde a `μ_ΔS = 25` sino a 27,5, y la potencia para un margen de 15 puntos sube; si es 15, baja. La tabla de sensibilidad de §5.9 se aplica con el `δ` que salga del piloto.

**Lo que falta para cerrar la potencia de CR′ sin supuestos.** (i) `SD_ΔS`, que el piloto estima con n = 5 y un IC ancho; (ii) `ρ_c` entre `ΔS` y `VD`; (iii) la distribución de `S(0)`, que decide **con qué probabilidad** se entra en la rama. Ninguno de los tres es un parámetro del proyecto: son cantidades por medir. Sin ellas, la potencia de CR′ es condicional, y así se reporta.

**Consecuencia de la regla «alguna corrida».** Con 41 semillas independientes y probabilidad por semilla `p` de que `S(0) < 20`, la probabilidad de que la campaña entera caiga en CR′ es `1 − (1 − p)^41`: con `p = 0,02` es 0,56; con `p = 0,05`, 0,88; con `p = 0,10`, 0,99. Es aritmética, no una estimación de `p`. Si el piloto sugiere que `S(0)` ronda el suelo en una fracción no despreciable de semillas, CR′ deja de ser una reserva y se convierte en la rama probable; el propietario debería decidirlo **antes** de la campaña, porque cambia qué margen se está probando. La regla actual se conserva tal como está y no se aprueba aquí.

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

- **Justifica** una comparación pareada simple: potencia **0,808** bilateral (0,811 unilateral al 5 %) para `d_z = 0,5` (no 0,83: esa cifra venía de la aproximación normal).
- **No justifica P1.** H1 exige dos condiciones conjuntas (§2.3). La potencia de la conjunción a n = 34 es **0,789–0,856** con el procedimiento adoptado (IUT unilateral, ρ_c de 0 a 0,9) y **0,646–0,758** si se usara el IC bilateral (§5.9). La cifra de 0,808 describe una prueba, no la que decide H1.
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
| Incertidumbre Monte Carlo | intervalo de Wilson al 95 % sobre cada probabilidad simulada: **±0,005 como máximo** con 20.000 réplicas en el rango 0,03–0,95, y ±0,009 con 8.000 |
| Criterios | FWER ≤ 0,05 en (a); potencia **marginal** en (b); potencia de la única verdadera en (c); P(rechazar **todas**) ≥ 0,80 si se quiere afirmar la familia entera |

**Resultados (n = 34, α = 0,05, t pareada, 20.000 réplicas):**

| ρ | FWER con todo nulo (IC 95 %) | Potencia marginal (todas con efecto) | P(rechazar todas) (IC 95 %) | Potencia de la única verdadera (IC 95 %) |
|---:|---|---|---|---|
| 0 (independientes) | **0,049** [0,046; 0,052] | 0,726 | 0,393 [0,387; 0,400] | 0,606 [0,599; 0,613] |
| 0,2 | **0,0475** [0,0446; 0,0505] | 0,719 | 0,446 [0,439; 0,453] | 0,610 [0,603; 0,616] |
| 0,5 | **0,0431** [0,0404; 0,0460] | 0,712 | 0,535 [0,528; 0,542] | 0,607 [0,600; 0,614] |
| 0,8 | **0,0339** [0,0315; 0,0365] | 0,694 | 0,619 [0,612; 0,626] | 0,610 [0,603; 0,617] |

**Barrido de n (8.000 réplicas por celda, `d_z = 0,5`):**

| n | ρ = 0,2: marginal / P(todas) | ρ = 0,5: marginal / P(todas) |
|---:|---:|---:|
| 34 | 0,719 / 0,446 | 0,712 / 0,535 |
| 40 | 0,817 / 0,594 | 0,801 / 0,654 |
| 44 | 0,857 / 0,666 | 0,847 / 0,721 |
| 48 | 0,893 / 0,730 | 0,889 / 0,780 |
| 52 | 0,924 / 0,793 | 0,912 / 0,823 |
| 53 | 0,929 / **0,807** | 0,916 / 0,829 |
| 56 | 0,945 / 0,846 | 0,931 / 0,854 |

**Qué se sigue de aquí.**

1. **El control de tipo I es compatible con α, con la incertidumbre declarada.** Las cuatro estimaciones de FWER son 0,049, 0,0475, 0,0431 y 0,0339; sus intervalos de Wilson al 95 % son [0,046; 0,052], [0,0446; 0,0505], [0,0404; 0,0460] y [0,0315; 0,0365]. Ninguna supera 0,05 en el límite superior, y las dos primeras **incluyen** 0,05, que es lo esperable: la cifra de 0,052 publicada en la fase 4 está a 1,3 errores típicos de 0,05 (`SE = √(0,05·0,95/20.000) = 0,0015`) y **no es una infracción**, es ruido de Monte Carlo. Lo que se afirma es «compatible con α», no «0,052 < 0,05».
2. **La simulación no demuestra el control fuerte.** Holm controla el FWER en el sentido fuerte porque, bajo cualquier configuración de hipótesis nulas, el primer rechazo exige `p_(1) ≤ α/m` y la comparación siguiente se hace al nivel que corresponde a las que quedan; eso es una propiedad matemática del procedimiento bajo independencia o dependencia positiva, no el resultado de contar rechazos en 20.000 réplicas. La simulación **ilustra** el control en los escenarios simulados y puede descubrir un error de implementación —de hecho descubrió uno, el factor compartido entre semillas que infló el FWER a 0,34—, pero no sustituye la demostración. Se reportan las dos cosas por separado: propiedad (matemática) y comprobación (empírica, limitada a los escenarios simulados).
3. **La potencia marginal a n = 34 es 0,69–0,73**, no 0,76. La simulación con `z` de la fase 3 sobreestimaba la potencia de cada contraste entre 0,03 y 0,07 y publicaba 0,761 / 0,726. La reproducción con otro generador da 0,726 / 0,719 / 0,712 / 0,694, dentro de ±0,004 de las cifras de la fase 4 (0,727 / 0,718 / 0,709 / 0,692): la diferencia es ruido, no una corrección.
4. **La probabilidad de rechazar toda la familia a n = 34 es 0,39–0,62**, y depende mucho de la correlación: cuanto más se mueven juntas las hipótesis, más probable es que un buen lote de semillas las sostenga todas. Ninguna de esas cifras es 0,80.
5. **Tamaños necesarios (t, α = 0,05):**

| Criterio | ρ = 0,2 | ρ = 0,5 | Adoptado |
|---|---:|---:|---:|
| Potencia marginal ≥ 0,80 | n ≈ 40 | n ≈ 40 | 40 |
| P(rechazar todas) ≥ 0,80 | n ≈ 53 | n ≈ 52 | **53** |

6. **Nulidad parcial: qué ocurre cuando solo una de las cuatro es verdadera.** Es el escenario (c) y es el que revela si Holm se comporta como debe:

| ρ | P(rechazar la única verdadera) | FWER parcial (≥ 1 falso rechazo entre las 3 nulas) | P(≥ 2 falsos rechazos) | Falsos rechazos esperados | P(rechazar las 4) |
|---:|---|---|---|---|---|
| 0 | 0,606 [0,599; 0,613] | **0,0442** [0,0415; 0,0472] | 0,0008 | 0,045 | 0,0001 |
| 0,2 | 0,610 [0,603; 0,616] | **0,0423** [0,0396; 0,0452] | 0,0021 | 0,045 | 0,0001 |
| 0,5 | 0,607 [0,600; 0,614] | **0,0401** [0,0375; 0,0429] | 0,0057 | 0,048 | 0,0011 |
| 0,8 | 0,610 [0,603; 0,617] | **0,0333** [0,0309; 0,0359] | 0,0138 | 0,054 | 0,0048 |

El FWER parcial queda **por debajo de 0,05 en los cuatro escenarios**, que es exactamente lo que exige el control fuerte: la garantía no depende de cuántas nulas sean verdaderas. Con dos verdaderas y dos nulas (comprobación adicional) el FWER es 0,0385 / 0,0379 / 0,0350 para ρ = 0 / 0,2 / 0,5 y la probabilidad de rechazar las cuatro, 0,0006 / 0,0013 / 0,0039. Los falsos rechazos son raros pero no imposibles, y cuando ocurren casi siempre son **uno**: con ρ alta, el factor común hace que un lote afortunado de semillas arrastre a la vez la verdadera y una nula.
7. **De dónde sale `n ≈ 53` y de dónde no.** Sale de: `d_z = 0,5` en las cuatro hipótesis con efecto, 0 en las nulas; modelo exchangeable con factor por semilla; ρ ∈ {0,2; 0,5}; t pareada bilateral, `df = n−1`; m = 4; criterio «P(rechazar las cuatro) ≥ 0,80»; 8.000 réplicas por celda (IC ±0,009). **No** sale de una medición, ni de NÉMESIS, ni de un supuesto de independencia entre las cuatro. Con ρ = 0 la familia necesitaría más semillas que con ρ = 0,2; el valor adoptado es el mayor de los dos escenarios simulados y **no es universal**: un `d_z` menor o una ρ menor lo aumentan.
8. **Decisión de diseño:** a n = 41 la familia H3–H6 se declara **exploratoria**, con sus IC y sin corrección interpretativa, y no se usa para afirmar la tesis (a n = 34, el tamaño histórico, también lo era). Convertirla en confirmatoria exige **n ≈ 53** y el criterio que elija el propietario (`CLOSURE_REPORT` §11.13). Los 50/56 de la fase 3 se retiran: eran la salida de una simulación con `z`, y la variante m = 6 no corresponde a ninguna lista de seis hipótesis del diseño.

**Cómo se comprobó la propia simulación.** Una simulación de multiplicidad solo vale si reproduce lo que ya se sabe: (i) con ρ = 0 la potencia marginal debe coincidir con la de una t pareada única menos el coste de Holm, y da 0,726 frente a 0,808 sin corrección; (ii) el FWER debe quedar en α o por debajo dentro de su intervalo, y queda en 0,0339–0,049 con límites superiores ≤ 0,052; (iii) al aumentar n la potencia debe crecer de forma monótona, y crece; (iv) en el escenario de nulidad parcial el FWER debe seguir ≤ α, y queda en 0,033–0,044. Una primera versión de esta simulación compartía **un solo** factor entre todas las semillas, lo que rompía la independencia dentro de cada columna e inflaba el FWER hasta 0,34; se detectó por (ii) y se corrigió antes de publicar ninguna cifra.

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

**Multiplicidad de CR y VD.** Son dos condiciones conjuntas de la misma prueba, no dos pruebas independientes: se rechaza `H0₁` solo si ambas se cumplen y no se reparte α entre ellas, porque una intersección no lo exige (§2.3). El precio es que la potencia de P1 es menor que la de una sola comparación: **0,789–0,811** a n = 34 según ρ_c, frente a 0,808 bilateral (0,811 unilateral) de una prueba única; y **0,873–0,912 a n = 41** (§5.9). Ese precio está calculado, no supuesto.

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
4. **Si la `SD` del piloto es alta**, el `δ` resultante baja y n sube: para VD, `SD_VD = 20` → `δ = 0,5` → n = 34–35; `SD_VD = 25` → `δ = 0,4` → n ≈ 50; `SD_VD = 14` → `δ = 0,71` → n ≈ 18. La tabla de §5.2 da el tamaño de una prueba única y §5.9 el de la conjunción, que es la que decide.
5. **Si el tamaño resultante supera 60 semillas**, el propietario decide entre ampliar la campaña o aceptar menor potencia con un IC más ancho; no se recorta el umbral para que quepa.
6. El piloto **puede** estimar `SD_diff`, pero **no** puede fijar Δ: si al ver los datos se cambiara Δ, el pre-registro quedaría invalidado.

### 5.9 Potencia de la conjunción de H1 (F4-04)

Los 0,808 de §5.2 son la potencia de **una** comparación pareada. H1 exige **dos** condiciones a la vez (§2.3), y la potencia de una conjunción no es la de sus partes: es menor, y depende de cómo se muevan juntas.

**Modelo declarado.** Por semilla se observan dos diferencias pareadas, `(CR_i, VD_i)`, con correlación `ρ_c`. Cada condición se estandariza por **su propia** desviación: `δ_CR = (μ_CR − 0,30)/SD_CR` y `δ_VD = (μ_VD − 10)/SD_VD` (§5.8). «`δ = 0,5`» significa «el efecto verdadero está medio desvío típico por encima del margen»; **no** afirma que las dos desviaciones valgan 20 puntos. Se aplica el procedimiento adoptado en §2.3 —Alternativa A: dos t pareadas **unilaterales** a α = 0,05, exigiendo que ambas rechacen— y se compara con la Alternativa B. Simulación propia con generador de semilla fija (20261127), 20.000 réplicas por celda; el intervalo Monte Carlo al 95 % es de ±0,006 como máximo en el rango de potencias 0,65–0,95 (Wilson).

**Potencia de la conjunción — Alternativa A adoptada — con `δ_CR = δ_VD = 0,5`:**

| n | ρ_c = 0 | ρ_c = 0,3 | ρ_c = 0,5 | ρ_c = 0,7 | ρ_c = 0,9 |
|---:|---:|---:|---:|---:|---:|
| 34 | 0,789 | 0,800 | 0,811 | 0,826 | 0,856 |
| 41 | **0,873** | **0,880** | **0,880** | **0,896** | **0,912** |
| 44 | 0,896 | 0,904 | 0,907 | 0,916 | 0,926 |
| 48 | 0,925 | 0,931 | 0,934 | 0,937 | 0,947 |
| 52 | 0,948 | 0,948 | 0,949 | 0,955 | 0,961 |
| 56 | 0,958 | 0,961 | 0,962 | 0,966 | 0,970 |

**La misma tabla con la Alternativa B (IC bilateral del 95 %, rechazada), para que el coste sea visible:**

| n | ρ_c = 0 | ρ_c = 0,3 | ρ_c = 0,5 | ρ_c = 0,7 | ρ_c = 0,9 |
|---:|---:|---:|---:|---:|---:|
| 34 | 0,646 | 0,679 | 0,697 | 0,726 | 0,758 |
| 41 | 0,772 | 0,787 | 0,798 | 0,817 | 0,840 |
| 44 | 0,812 | 0,825 | 0,829 | 0,851 | 0,865 |
| 48 | 0,853 | 0,860 | 0,870 | 0,879 | 0,899 |

**Sensibilidad a la correlación y al efecto de VD (Alternativa A, n = 41):**

| Escenario | ρ_c = 0 | ρ_c = 0,3 | ρ_c = 0,5 | ρ_c = 0,7 | ρ_c = 0,9 | n para 0,80 |
|---|---:|---:|---:|---:|---:|---:|
| `δ_CR = δ_VD = 0,5` | 0,873 | 0,880 | 0,880 | 0,896 | 0,912 | 34 (ρ_c ≥ 0,5) / 35 (ρ_c ≤ 0,3) |
| `δ_CR = 0,5`; `δ_VD = 0,35` | 0,662 | 0,677 | 0,691 | 0,706 | 0,714 | 54–55 |

**Lectura.**

1. **Con el procedimiento adoptado, n = 34 ya roza 0,80** (0,789 con ρ_c = 0 y 0,811 con ρ_c = 0,5). La cifra de 0,808 describe una comparación simple; la conjunción no es gratis, pero cuesta menos de lo que la versión anterior publicaba, porque aquella simulaba la Alternativa B sin declararlo.
2. **Con la Alternativa B, n = 34 da 0,646–0,758 y n = 41 da 0,772–0,840**: el objetivo de 0,80 solo se alcanza para ρ_c ≥ 0,4. Ésa es la razón por la que B no se adopta, no el tamaño.
3. **La correlación importa en la dirección contraria a la intuición.** Para una conjunción, ρ_c **baja** es el caso malo (ambas condiciones deben cruzar su margen por separado); ρ_c alta concentra el riesgo en una sola dimensión. El peor caso con A es ρ_c = 0, y a n = 41 sigue dando 0,873.
4. **Un `δ_VD = 0,35` cambia el plan, no la conclusión.** A n = 41 la conjunción cae a 0,66–0,71 y harían falta **54–55** semillas. Ningún tamaño razonable protege a la vez contra ρ_c = 0 y `δ_VD = 0,35` sin declararlo; por eso el piloto estima ambas y el propietario decide el coste.
5. **No se describe n = 41 como conservador sin límite.** Lo es frente a ρ_c: 41 supera el mínimo 34–35 y da ≥ 0,873 en todo el rango. **No** lo es frente a `δ_VD`: si VD cae a 0,35, 41 no llega a 0,80. Y nada de esto demuestra un límite inferior de ρ_c: el piloto de cinco semillas da una estimación con un IC muy ancho, no una cota poblacional.
6. **Nada de esto es una medición.** `SD_CR`, `SD_VD`, `SD_ΔS` y `ρ_c` son supuestos de planificación; el piloto las estima y con ellas se **revisa n al alza**. La regla anti-sesgo de §5.8 sigue vigente: el numerador es el margen, nunca el efecto observado.

**Decisión de alcance pendiente.** Planificar F5 con **n = 41** (100 h por corrida) en lugar del mínimo 34–35 es una decisión del propietario (`CLOSURE_REPORT` §11.17), porque cambia el coste. Lo que este documento ya no permite es presentar n = 34 como potencia suficiente para H1 **bajo la Alternativa B**, ni presentar 41 como el mínimo bajo la Alternativa A.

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
