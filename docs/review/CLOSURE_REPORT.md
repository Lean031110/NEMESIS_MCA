# Informe de cierre — Fases 2, 3 y 4

**NÉMESIS MCA** · Auditoría interna, corrección y consolidación del diseño · 2026-11-28
Versión 1.4 (fases 2–4, reconciliación estadística y revisión OMEGA) · Rama: `audit/design-corrections-01`
**Este documento no cierra la fase y no autoriza implementación.**

---

## 0. Estado del documento

La versión 1.0 emitió el veredicto «APROBADO CON OBSERVACIONES». La revisión del propietario encontró doce contradicciones residuales entre documentos que ese veredicto no podía sostener. Se corrigieron, y el veredicto se retira: **la fase queda abierta** hasta la revisión explícita del propietario. El detalle de cada corrección residual está en `docs/review/RESIDUAL_REVIEW.md`.

La **fase 3** (auditoría final de coherencia) encontró dieciocho problemas más, incluidos dos que invalidaban cifras que la fase 2 había publicado como correctas: el efecto mínimo detectable del piloto (`d_z = 1,25` era 1,68 con t no central) y la potencia de Holm (0,61 era el primer paso, no el procedimiento). También encontró que la tabla de escala de tiempo estaba desplazada un factor 60, que la compactación `RAW → GIST` no liberaba espacio, que el criterio de H2 permitía ganar capacidad gastando más CPU, y que la suma de 48–58 semanas contaba F5 dos veces. El detalle está en `docs/review/FINAL_COHERENCE_REVIEW.md`.

La **fase 4** (validez estadística, protocolo temporal y persistencia) encontró **dieciséis problemas más**, y ninguno era de redacción: H1 seguía con dos endpoints y con una nula de `Δ = 0` que no probaba sus umbrales; la puntuación `S` no estaba definida para el MVP porque los pesos de T1–T3 suman 0,65; la potencia de la conjunción de H1 no estaba calculada y n = 34 se presentaba con los 0,808 de una prueba simple; la simulación de Holm usaba `z` mientras el análisis declara t; H2 no tenía contrastes con márgenes ni control de la unión `S1 ∨ S2`; `CPU_C` era ambiguo; `dropped_obs ≤ 1 % de los ticks` era aritméticamente imposible; el protocolo de acción podía rechazar **todas** las acciones por llegar «obsoletas»; y se afirmaba que SQLite reduce su archivo al comprimir filas, que es falso con `auto_vacuum = NONE`.

Además se añadieron a la rama los ocho documentos originales del propietario (PR #1). **Los ocho documentos originales están presentes en la rama con contenido y SHA de blob idénticos a los de `main`. Sin embargo, los dos commits correspondientes no están integrados en la historia Git de esta rama: la rama sigue dos commits por detrás de `main`.** Verificado con `git ls-tree f88b064` y `git ls-tree HEAD`: los blobs `b4f5109`, `3afe706`, `030a858`, `63722f4`, `6a5650a`, `b383811`, `df00984` y `3197b00` coinciden, y también `AGENTS.md` y `.gitignore`. Esos documentos quedan marcados como superados y no normativos en el `README`, con la lista de divergencias.

Una **quinta pasada**, la de reconciliación estadística y auditoría final de coherencia (2026-11-28), encontró **diez problemas más** y ninguno era de redacción: los tamaños de muestra seguían mezclando 34, 41 y 50/56 en el mismo plan; H1 declaraba a la vez pruebas unilaterales, α bilateral y una simulación de dos pruebas bilaterales; CR′ no estaba en la hipótesis nula ni tenía potencia propia; la desviación de CR se tomaba de la de VD; la tabla de potencia conjunta no cubría ρ_c = 0 ni 0,3 y no reportaba incertidumbre Monte Carlo; las cifras de Holm se publicaban sin intervalo y el 0,052 se presentaba como «inferior a 0,05»; la fila de H2 en la matriz seguía exigiendo victoria frente a A mientras §5.10 decía que A no decide; el informe conservaba 50/56 y m = 6; la narrativa de la checklist contradecía sus propios recuentos; y el inventario del PR se citaba de memoria. El detalle está en `docs/review/FINAL_COHERENCE_REVIEW.md` §9 (F4-17 a F4-26).

Una **sexta pasada**, la revisión **OMEGA** (2026-11-28) sobre el commit `4ca5f64`, encontró **diez hallazgos** (5 altos, 4 medios, 1 bajo) y ninguno de redacción. Cinco eran defectos estadísticos reales: la regla adaptativa CR/CR′ **no estaba calibrada como procedimiento** —y la unión de sus dos nulas no controla el error, hasta 0,67 en un escenario declarado—, la rama de reserva **no tiene la potencia de CR** (0,17–0,56 a n = 41, no 0,880), la garantía de Holm se había escrito «bajo independencia o dependencia positiva», que es falso, la interpretación de los intervalos FWER contradecía los propios intervalos, y los márgenes genéricos de Monte Carlo (±0,005, ±0,009) no eran límites válidos. Los demás eran de trazabilidad: falta de una sección de reproducibilidad, ambigüedad en la relación operacional entre H1 y H2, y una formulación engañosa sobre la integración de `main`. El detalle está en `docs/review/FINAL_COHERENCE_REVIEW.md` §11 (OMEGA-AUD-001 a OMEGA-AUD-010).

Una **séptima pasada**, **OMEGA-2** (2026-11-28), encontró **nueve hallazgos** (6 altos, 2 medios, 1 bajo) sobre la validez del procedimiento adaptativo. El principal cierra el diagnóstico que OMEGA había dejado abierto: la cifra de 0,6695 **no es un falso rechazo de la conjunción** sino el rechazo **correcto de una nula componente** mientras se afirma la otra cláusula, que es falsa —13.400 de 13.400 decisiones provienen de la rama CR y ninguna de CR′; sólo 11 de 20.000 sobreviven a la lectura anidada—, y el error de tipo I del propio procedimiento es **conservador** (0,0020). Los demás: la tasa condicional de la tabla de §2.4.2 Result 2 **no se reproduce** y supera α en cuanto `ρ_{S0,CR} ≥ 0` (0,0208–0,0918), porque condicionar sobre `min S(0) ≥ 20` cambia el estimando; la «reserva» resulta **más estricta** que la rama por defecto por debajo de `S(0) = 50` (12 puntos frente a 15 a `S(0) = 40`); la fila 35 de la tabla de ramas no correspondía a `σ0 = 12`; el cálculo ya **se conserva y se reejecuta** (`tools/statistical-audit/`; en aquella pasada, 9 filas publicadas y 22 valores contrastados, 0 discrepancias, 27 pruebas — hoy 31 filas / 68 valores y 151 pruebas internas, ver `FINAL_COHERENCE_REVIEW` §14 y `OMEGA3_REPRODUCIBILITY` §C); la rama CR′ **no tiene potencia utilizable** para su umbral (0,0006 con `E[ΔS] = 12,8`); el estimando de `CR` no estaba declarado; y el piloto independiente no puede representar una regla de mínimo sobre 41 semillas (discrepancia de rama 0,71 con 5 semillas). El detalle está en `docs/review/FINAL_COHERENCE_REVIEW.md` §12 y en `docs/review/OMEGA2_STATISTICAL_VALIDITY.md`.

Una **octava pasada**, la **segunda auditoría de OMEGA-2** (2026-11-28), encontró **nueve inconsistencias** (3 altas, 6 medias) en esa entrega: el informe recomendaba un estimando de `CR` que contradecía la definición normativa de H1 y que el motor no implementaba; la retirada del selector se presentaba como decisión adoptada cuando es D-22; la comparación de la opción D usaba dos reglas distintas; faltaba el error de medición de `S(0)`; el 0,887 de F-B no tenía banda; una prueba no comprobaba lo que su nombre decía; el verificador podía asignar un mismo número a dos comprobaciones; el 0,0523 se leía como «≤ 0,05»; y `EXPERIMENT_PLAN` §1 y el README se contradecían. Las nueve están corregidas o declaradas, el procedimiento normativo **no se ha tocado** y la propuesta sigue pendiente. Registro: `docs/review/FINAL_COHERENCE_REVIEW.md` §13.

La auditoría es **interna**: la realizó el mismo agente que redactó los documentos originales. No es una revisión independiente ni una revisión por pares, y la ronda OMEGA, aunque se ejecutó con el método de auditoría independiente de la skill `nemesis-omega`, **tampoco lo es**: la firma el mismo agente.

---

## 1. ¿Qué problemas encontré?

46 hallazgos: **13 críticos, 17 altos, 14 medios y 2 bajos**. La distribución se obtiene contando los identificadores AUD-01 a AUD-46 (críticos 01–13, altos 14–30, medios 31–44, bajos 45–46) y coincide con la tabla de `TECHNICAL_AUDIT.md` §2. La versión 1.0 de este informe decía «16 altos y 3 bajos»: era un error de transcripción, no una reclasificación, y se corrige sin mover ninguna severidad.

Los cinco que habrían invalidado cualquier resultado:

1. **Tres numeraciones distintas de H1–H6** en el charter, el plan experimental y la defensa. El mismo identificador significaba cosas diferentes en documentos que se citan entre sí.
2. **El contrato de percepción filtraba la respuesta**: `"type": "cup"` entregaba la categoría que T1 debía medir; `id` estable permitía memorizar instancias; `occluded` revelaba objetos no vistos; los eventos daban posiciones absolutas de cosas fuera de FOV; el reloj y el clima eran verdad del simulador.
3. **El metabolismo no era medible**: `MU` no estaba calibrada contra ninguna magnitud física y el knapsack se declaraba «de coste despreciable» sin comprobarlo.
4. **Los recuentos de parámetros eran falsos**: la v0.1 decía 45 k por miembro de predictor; el cálculo da 31.619. El MVP declaraba 300 k cuando su núcleo suma 10.499.
5. **El MVP de 6 semanas y el plan de 38 semanas no podían ser ambos ciertos**, y el diseño estadístico no tenía potencia para los umbrales que pretendía decidir.

A ellos se suman la compuerta de crecimiento que convertía megabytes en unidades de error con una constante arbitraria, la contradicción entre episodios «inmutables» y episodios borrados, la ausencia de los ocho documentos en el repositorio y un registro de fuentes vacío.

---

## 2. ¿Cuáles corregí?

**42 de 46** hallazgos originales (los 13 críticos, todos), más **13 correcciones residuales** R-01 a R-13 detectadas en la revisión del propietario, más **18 correcciones de coherencia** F3-01 a F3-18 de la auditoría final, más **16 correcciones** F4-01 a F4-16 de la revisión de validez estadística, protocolo temporal y persistencia, más **10 correcciones** F4-17 a F4-26 de la ronda de reconciliación estadística y auditoría final (`FINAL_COHERENCE_REVIEW` §9), más **10 correcciones** de los diez hallazgos OMEGA —uno de ellos, OMEGA-AUD-001, queda en estado **parcial** y abre la decisión D-22— (`FINAL_COHERENCE_REVIEW` §11).

| Área | Corrección | Tipo |
|---|---|---|
| Recuento de hallazgos | Reconciliado por identificador: 13/17/14/2 | Residual R-01 |
| Auditoría | Se declara interna, no independiente | Residual R-01 |
| Configuración neuronal | 10.499 = encoder 2.768 + predictor 7.731; autoencoder fuera de todo total | Residual R-02 |
| Estadística | Familias, endpoints, secuencia fija primaria, Holm secundaria, potencia real, MDES del piloto, pareo y fallos | Residual R-03 |
| H1 | Horizonte 50 h (E5) / 100 h (F5); coste activo acotado vs. almacenamiento creciente | Residual R-04 |
| Metabolismo | CPU y latencia como restricciones separadas; `λ` eliminada; dependencias, no aditividad, déficit esencial, oráculo como cota | Residual R-05 |
| H2 | Una sola regla de éxito en cinco documentos | Residual R-06 |
| Confianza | Beta con pseudo-conteos, deduplicación, sin nombre bayesiano, sin `(1−κ)` | Residual R-07 |
| Procedencia | Ablación de cuatro brazos que separa estructura de procedencia | Residual R-07 |
| Curiosidad | `c₀`, `rel(z)`, error por celda con reserva temporal, sin separar incertidumbres | Residual R-08 |
| Memoria física | Una sola sede del payload, transiciones ordenadas, hash verificable, pérdida accidental distinguible | Residual R-09 |
| Tiempo y calendario | Escala única 1×/10×/60×/600×/turbo; semanas = horas/20; trabajo serial | Residual R-10 |
| Bibliografía | SRC-0014 y SRC-0015 con autores y DOI; SRC-0034 descrito sin sobreafirmar | Residual R-11 |
| Checklist | Taxonomía de siete estados; ningún «aprobado» por el hecho de estar descrito | Residual R-12 |

Los cuatro hallazgos originales restantes son **diferidos con condición**, no olvidados: valor exacto de `MU` (E9), fracción de replay (E11), `M_max` y umbral de crecimiento (E6), necesidad de embeddings y EWC (E12/E11).

---

## 3. ¿Qué eliminé de la arquitectura inicial?

Del MVP, no de la visión: ensemble de 3–4 predictores, embeddings de 64-d, **autoencoder de novedad**, pizarra global como componente, tres de los seis niveles de memoria, planificador con rollouts, crecimiento modular, introspección, sueño, DSL completo y EWC.

Motivo común: no cambian la respuesta a la pregunta del MVP o su coste no está justificado por evidencia.

El autoencoder de novedad tiene una consecuencia aritmética que la versión 1.0 no aplicó: si se elimina, sus 552 parámetros salen del total. El total del MVP es **10.499**, no 11.051.

---

## 4. ¿Qué conservé?

- La pregunta central y la separación conocimiento / percepción-predicción / política de gasto.
- La memoria estructurada con procedencia tipada como mecanismo medible, ahora con una ablación que permite atribuirle valor.
- **Una sola interpretación estadística para H1:** IUT de dos pruebas unilaterales (α = 0,05 por componente, sin reparto), con cotas unilaterales del 95 %. La alternativa del IC bilateral (α efectivo 0,025) se documenta con sus cifras y **no se usa**; cambiarla altera la potencia publicada y el tamaño mínimo. La conjunción a n = 41 da **0,871–0,910** (ρ_c 0–0,9), cada celda con su intervalo de Wilson; el mínimo para 0,80 es **30–35** y n = 41 es una decisión de alcance, no el mínimo.
- **La familia secundaria H3–H6 como exploratoria a 41 semillas.** Convertirla en confirmatoria exige **≈ 53 solo si ρ ≥ 0,2** (54–55 con ρ = 0) y autorización del propietario; no se dimensiona dentro de la campaña primaria.
- El metabolismo como condición experimental del MVP (A6), con coste físico y dos presupuestos separados.
- El replay obligatorio.
- La separación estricta mundo/cerebro y el determinismo.
- El contrato de honestidad: lo programado no cuenta como aprendido.
- La disposición a publicar resultados negativos.

---

## 5. ¿Qué sigue siendo hipótesis débil?

| Hipótesis | Por qué es débil | Qué la decidiría |
|---|---|---|
| **H1** capacidad con coste acotado | El coste real lo domina el runtime; externalizar a SQLite puede ser más caro que una red con replay; el almacenamiento crece por diseño | E5 + E9 |
| **H2** metabolismo | Un presupuesto fijo bien elegido es difícil de batir; el bandit puede no aportar | E4, con el oráculo como control de señal, no como prueba causal |
| **H3** curiosidad por progreso | Evidencia en robots, no en agentes sociales; el ruido puede engañarla | E3 + E3b |
| **H4** procedencia | No hay literatura que muestre que el *tipo* de procedencia module el aprendizaje de un agente encarnado; la mejora puede venir de estructurar | E8 con cuatro brazos |
| **H5** consolidación | El replay en línea puede explicar todo | E7 |
| **H6** crecimiento | Sin señal antes de 100 h; el criterio puede ser demasiado conservador o demasiado laxo | E6, fuera del MVP |
| **H-Originalidad** | Búsqueda no sistemática y patentes no ejecutadas | protocolo del `STATE_OF_THE_ART` §7 |

---

## 6. ¿Qué afirmaciones científicas no pude verificar?

1. **La novedad.** No se ejecutó la búsqueda de patentes ni una revisión sistemática. Las cuatro «combinaciones no encontradas» son hipótesis de trabajo.
2. **Los DOI.** 33 de 35 fuentes quedan en N2 (metadatos comprobados, DOI pendiente). Solo SRC-0014 y SRC-0015 están en N3.
3. **Las licencias.** Ninguna licencia se verificó en un commit concreto (ninguna entrada es N4). No se adoptó código de terceros.
4. **Cualquier cifra de rendimiento.** No se ha ejecutado nada. Todo coste es [EST] salvo la aritmética de parámetros, potencia y tamaños [CALC].
5. **La eficacia de los mecanismos.** La literatura respalda piezas aisladas; la integración no está demostrada por nadie.
6. **Ningún resultado replicado.** Ninguna fuente es N5 en este proyecto.

---

## 7. ¿El MVP permite probar la hipótesis central?

**Parcialmente, y con dos condiciones.**

Sí permite medir si la capacidad (T1–T3) crece con 10.499 parámetros fijos, si la memoria semántica aporta sobre episodios (A5), si la asignación adaptativa aporta sobre presupuesto fijo (A6) y si la curiosidad por VoI aporta sobre azar (A7).

No permite decidir H1 con potencia estadística: con 5 semillas el efecto mínimo detectable es **`d_z ≈ 1,68`** (t no central), la potencia para `d_z = 0,5` es 0,141 y el semiancho del IC es ≈ 1,24 `d_z`. El MVP es un **instrumento de señal**, no una confirmación.

Condiciones para que la prueba sea válida:

1. **E10 debe pasar entero.** Con una fuga, todo lo demás es ruido.
2. **La batería debe repetirse tras una compactación** forzada (E2 y E5). Un sistema que conserva capacidad solo mientras nada se archiva no ha demostrado H1.

---

## 8. ¿Qué recursos necesitaría?

| Recurso | Cantidad | Estado |
|---|---|---|
| Trabajo del MVP | 240 h (12 semanas a 20 h/semana) | estimación ascendente |
| Programa completo | **48 semanas-persona** = MVP 12 + F1–F5 36 | suma única (F3-16); el «48–58» anterior contaba F5 dos veces |
| Hardware | 4 núcleos, 8 GB, sin GPU | mínimo de validación |
| RAM en ejecución | 250–400 MB (cerebro) | [EST] |
| Disco | < 1 GB para 10 h; 20 GB libres | [EST] |
| Dinero | 0 € | software libre |
| Personas | 1 (trabajo en serie) | — |

---

## 9. ¿Cuánto tiempo de desarrollo requiere?

- **MVP:** 240 h. 12 semanas a tiempo parcial, 6 a jornada completa.
- **Campaña confirmatoria:** ~200 h adicionales para las dos comparaciones primarias (dentro de las 10 semanas de F5); más si se dimensionan las secundarias a **≈ 53** semillas con ρ ≥ 0,2 —54–55 con ρ = 0— (m = 4; la variante m = 6 se retira).
- **Programa hasta H1:** **48 semanas-persona** (12 + 36). No hay una segunda suma: las 10 semanas de F5 ya están en las 36.
- **Ruta crítica:** medidor → mundo → contrato → memoria episódica → predictor → campaña, en serie.

Las semanas de la tabla de etapas sumaban 13 aunque el total declaraba 12. Ahora son horas/20 y suman 12,0. Los hitos caen a mitad de semana: el compromiso se expresa **en horas**.

---

## 10. ¿Qué riesgos siguen abiertos?

| Riesgo | Impacto | Estado |
|---|---|---|
| Fuga perceptiva no detectada por las pruebas | crítico | mitigado en diseño; **no ejecutado** |
| El coste de la memoria supera el ahorro | alto | contabilizado; no medido |
| El metabolismo no supera un presupuesto fijo | alto | es una hipótesis, no un fallo |
| Olvido tardío en flujos sin fronteras | alto | replay + campaña de 50–100 h |
| Autoengaño en la medición | alto | pre-registro + canal separado |
| Almacenamiento creciente mal contabilizado como coste acotado | alto | H1 separa coste activo de almacenamiento |
| Potencia insuficiente si se reclaman confirmatorias las cuatro secundarias | medio | secuencia fija para las dos primarias (IUT unilateral) + familia H3–H6 declarada exploratoria a 41; ≈ 53 si se confirman |
| Una sola persona, 20 h/semana | medio | trabajo serial y recortes definidos |
| Novedad no establecida | medio | protocolo pendiente |

---

## 11. Los 22 puntos: estado real tras la ronda OMEGA-3

Estados usados: **ADOPTADO POR EL PROPIETARIO**, **CORREGIDO TÉCNICAMENTE**, **RESUELTO DOCUMENTALMENTE**, **PENDIENTE DE EVIDENCIA**, **PENDIENTE DE DECISIÓN DEL PROPIETARIO**, **NO APLICABLE O SUPERADO**.

Un punto marcado como adoptado lo está porque el propietario lo decidió el 2026-11-29 (`DECISION_LOG` DEC-021); no porque este informe lo haya reescrito. Un punto corregido técnicamente no queda aprobado: sólo deja de ser un defecto de cálculo.

| # | Punto | Estado | Evidencia y resto pendiente |
|---|---|---|---|
| 1 | Reducción del MVP y techo de 30 k parámetros | **PENDIENTE DE DECISIÓN DEL PROPIETARIO** | Sin decisión registrada. Depende de la revisión de `MVP_AND_ROADMAP`. |
| 2 | Calendario de 240 h / 12 semanas y jornada | **PENDIENTE DE DECISIÓN DEL PROPIETARIO** | Sin decisión registrada; el cálculo es interno. |
| 3 | Reformulación de H1 (coste activo + almacenamiento lineal) | **PENDIENTE DE DECISIÓN DEL PROPIETARIO** | La formulación está documentada; no hay adopción explícita. |
| 4 | Diseño estadístico: primarias en secuencia fija + H3–H6 exploratoria | **ADOPTADO POR EL PROPIETARIO (parcial)** | D-21 (IUT unilateral), D-22 (lectura conjunta), D-17 (41) y D-23 (estimando) están adoptadas. Sigue abierta la secuencia de dos comparaciones primarias y el estatus confirmatorio de la familia secundaria (punto 13). |
| 5 | Tamaño de campaña: 41 frente al mínimo 30–35 | **ADOPTADO POR EL PROPIETARIO** | D-17: 41 es el tamaño de referencia. No aprueba coste económico: no hay datos de coste verificables. |
| 6 | Contrato `obs/2` (sin identidades estables ni reloj) | **PENDIENTE DE DECISIÓN DEL PROPIETARIO** | Corrección de diseño documentada; sin ratificación. |
| 7 | Incertidumbre no descompuesta y ablación de procedencia | **PENDIENTE DE DECISIÓN DEL PROPIETARIO** | Sin decisión registrada. |
| 8 | Retención (120 MB caliente / 1 GB frío) | **PENDIENTE DE DECISIÓN DEL PROPIETARIO** | Sin decisión registrada. |
| 9 | Búsqueda de patentes y verificación de los 33 DOI | **PENDIENTE DE EVIDENCIA** | No ejecutada; además requiere autorización del propietario. |
| 10 | Autorización de implementación | **PENDIENTE DE DECISIÓN DEL PROPIETARIO** | La fase sigue abierta; nada de este informe autoriza implementación. |
| 11 | Regla conjunta de H2 | **PENDIENTE DE DECISIÓN DEL PROPIETARIO** | Documentada y sin contradicciones internas; no adoptada. |
| 12 | Mecanismo de reidentificación (`iid`, umbrales, abstención) | **PENDIENTE DE DECISIÓN DEL PROPIETARIO** | Documentado; sin ratificación. |
| 13 | Estatus de la familia secundaria (exploratoria o ≈53 semillas) | **PENDIENTE DE DECISIÓN DEL PROPIETARIO** | Afecta al coste de la campaña; no decidido. |
| 14 | Entrenamiento en la CPU amortizada | **PENDIENTE DE DECISIÓN DEL PROPIETARIO** | Sin decisión registrada. |
| 15 | E4 con el brazo A en el piloto | **PENDIENTE DE DECISIÓN DEL PROPIETARIO** | Sin decisión registrada. |
| 16 | Separación E5 (50 h) / F5 (100 h) y endpoint `S(100)` | **PENDIENTE DE DECISIÓN DEL PROPIETARIO** | Sin decisión registrada. |
| 17 | n = 41 como campaña confirmatoria | **ADOPTADO POR EL PROPIETARIO** | D-17. El mínimo reproducido de F-B es 35/36 con ρ = 0 y 33/34 con ρ = 0,5; 41 conserva margen sobre la formulación más exigente. |
| 18 | Suelo `S(0)` = 20 y reserva `S(100) − S(0) ≥ 15` | **ADOPTADO POR EL PROPIETARIO** | D-18: reglas **operativas de selección**, no truncación de la distribución; no se usan para justificar momentos poblacionales. El modelo truncado queda como escenario alternativo de investigación. |
| 19 | B como único comparador primario de H2 | **PENDIENTE DE DECISIÓN DEL PROPIETARIO** | Sin decisión registrada. |
| 20 | Protocolo de acción sin pausa y `auto_vacuum = INCREMENTAL` | **PENDIENTE DE DECISIÓN DEL PROPIETARIO** | Sin decisión registrada. |
| 21 | IUT unilateral frente al IC bilateral | **ADOPTADO POR EL PROPIETARIO** | D-21: IUT unilateral sobre cláusulas fijadas; los intervalos bilaterales son descriptivos y no sustituyen la regla de decisión. |
| 22 | Lectura de H1 entre ramas | **ADOPTADO POR EL PROPIETARIO (lectura y formulación)** | D-22 adopta la lectura conjunta y conservadora y exige distinguir reclamación global / cláusulas respaldadas / no respaldadas / inconclusas. **D-26 (2026-11-30) elige F-B**: `E[CR] > 0,30 AND E[VD] > 10`, IUT unilateral con α = 0,05 por componente, `S(0) ≥ 20` como elegibilidad basal, F-A/F-C secundarias, n = 41 como referencia de diseño. |

### 11.1 Decisiones adoptadas que no estaban en la lista de 22

| Decisión | Estado | Alcance |
|---|---|---|
| **D-23** — `E[CR]` como estimando normativo principal; razón de medias secundaria | **ADOPTADO POR EL PROPIETARIO** | El motor implementa los dos y los compara pareados; no se mezclan distribuciones distintas. |
| **D-24** — ratificación de `tools/statistical-audit/` | **ADOPTADO POR EL PROPIETARIO** | Herramienta de investigación aislada; **no** es componente del producto ni del runtime cognitivo. |
| **D-25** — `normal_ratio` normativo; `ratio_of_normals` diagnóstico; truncado alternativo; adaptativo como escenario independiente | **ADOPTADO POR EL PROPIETARIO** | Bajo el modelo de razones no se publican momentos poblacionales ni potencias; no se cambia el modelo normativo sin nueva decisión. |
| **D-26** — reclamación primaria F-B; `S(0) ≥ 20` como elegibilidad basal; selector fuera del procedimiento inferencial; F-A/F-C secundarias; n = 41 como referencia; `REF-DIST-CR` pendiente | **ADOPTADO POR EL PROPIETARIO (2026-11-30)** | Fija la hipótesis que decide y prohíbe cambiar de formulación para salvar una campaña. La tasa de exclusiones por elegibilidad debe publicarse; los casos excluidos no se sustituyen ni se eligen por resultados. No autoriza a afirmar normalidad de `CR` ni a declarar NÉMESIS validado. |

### 11.2 Lo que sigue siendo exclusivamente del propietario

1. ~~Elegir la reclamación primaria entre **F-A**, **F-B** y **F-C**~~ **Resuelto: D-26 adoptó F-B (2026-11-30).**
2. ~~Decidir si el selector adaptativo se retira del procedimiento inferencial~~ **Resuelto: D-26 lo retira del procedimiento inferencial; queda como diagnóstico de un escenario.**
3. Aprobar los puntos 1, 2, 3, 6, 7, 8, 11, 12, 13, 14, 15, 16, 19 y 20 de la tabla.
4. Autorizar la búsqueda de patentes, la verificación de DOI y cualquier implementación.

---

## 12. Veredicto

**AUDITORÍA FINAL DE COHERENCIA ENTREGADA — FASE NO CERRADA**

No se emite «aprobado». Las trece contradicciones de la revisión del propietario, los dieciocho problemas de la fase 3, los dieciséis de la fase 4, los diez de la reconciliación y los diez hallazgos OMEGA están corregidos o explícitamente declarados como parciales, pero el paquete no ha sido revisado por el propietario, quedan las limitaciones del §6 y las decisiones del §11 (**22 puntos**). La documentación es ahora internamente coherente **en los puntos revisados**; eso no la convierte en validada. Tres cosas siguen sin ser defendibles sin datos: la **distribución real de `CR`** —D-26 fija F-B como reclamación y el modelo `normal_ratio` como normativo (D-25), pero ninguno de los dos demuestra que el `CR` del sistema sea normal: `REF-DIST-CR` sigue bloqueado hasta que existan datos reales—, el valor de la **potencia de F-B** (banda 0,38–0,93 con los supuestos declarados, no un valor esperado) y la potencia de H2. La rama CR′ ya no está en el procedimiento vigente; su potencia medida (0,17–0,56 con los supuestos declarados, 0,0006 en el punto de planificación) se conserva como registro del diagnóstico que motivó la decisión. Y ninguno de sus umbrales ha sido medido. La banda medida de F-B (0,38–0,93) dice lo mismo por otra vía: **0,887 es el mejor de los escenarios plausibles, no el esperado**, y sus cuatro parámetros los tiene que medir el piloto.

**No es autorización para programar.** Tras la revisión explícita del propietario, el siguiente paso sería P0 del MVP: medidor, manifiesto y puente, con E10 como primera prueba bloqueante.

---

## 13. Archivos de esta fase

| Archivo | Contenido |
|---|---|
| `docs/review/TECHNICAL_AUDIT.md` | 46 hallazgos, reconciliación por ID, estado |
| `docs/review/CLOSURE_REPORT.md` | este informe |
| `docs/review/RESIDUAL_REVIEW.md` | tabla problema → corrección → evidencia de la revisión residual |
| `docs/review/FINAL_COHERENCE_REVIEW.md` | auditorías de fases 3, 4, reconciliación, OMEGA y OMEGA-2: **18 + 16 + 10 + 10 + 9 problemas**, severidad, archivo, corrección, comprobación, pendientes y decisiones |
| `docs/review/OMEGA2_STATISTICAL_VALIDITY.md` | informe OMEGA-2: diagnóstico del selector, reproducción, alternativas A–E, diseño corregido, garantías y decisiones |
| `tools/statistical-audit/` | motor de cálculo reproducible, verificador de documentos (**31 filas / 68 valores**, asignación uno a uno), comparador estructural de dos ejecuciones (`compare_runs.py`), manifiesto de resultados validado por `verify_manifest.py` (**9 comprobaciones**, incluido el inventario exacto de bloques y de celdas y el contrato `n = 0`) y **151 pruebas internas** más **21** de la suite de referencia independiente (`reference_checks/`, 20 comprobaciones con ruta de cálculo propia, 18 superadas y 2 pendientes); incluye los dos estimandos de `CR`, la comparación corregida de D, las bandas de sensibilidad y los cuatro escenarios separados. Instrumentación de auditoría aislada de la aplicación, **ratificada por el propietario (D-24)**; no es parte del producto |
| `docs/research/STATE_OF_THE_ART.md` | estado del arte corregido |
| `docs/research/SOURCE_REGISTER.md` | 35 fuentes con escala N1–N5 |
| `docs/design/ARCHITECTURE.md` | arquitectura, `obs/2`, metabolismo de dos presupuestos |
| `docs/design/COGNITIVE_SYSTEMS.md` | confianza, memoria física, curiosidad, predictor |
| `docs/design/VIRTUAL_WORLD.md` | mundo, fronteras de información, escala de tiempo |
| `docs/design/RESOURCE_BUDGET.md` | parámetros, RAM, CPU, latencia, almacenamiento |
| `docs/experiments/EXPERIMENT_PLAN.md` | E1–E12, familias estadísticas |
| `docs/experiments/HYPOTHESIS_MATRIX.md` | matriz canónica H1–H6 y potencia |
| `docs/planning/MVP_AND_ROADMAP.md` | MVP de 240 h |
| `docs/DESIGN_REVIEW.md` | defensa actualizada |
| `docs/DESIGN_REVIEW_CHECKLIST.md` | checklist con siete estados |
| `docs/archive/preliminary-v0.1/README.md` | procedencia de la entrega preliminar |
