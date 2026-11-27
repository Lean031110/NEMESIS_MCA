# Informe de cierre — Fase 2

**NÉMESIS MCA** · Auditoría, corrección y consolidación del diseño · 2026-11-27
Rama: `audit/design-corrections-01`. Documento de cierre; no autoriza implementación.

---

## 1. ¿Qué problemas encontré?

46 hallazgos: 13 críticos, 16 altos, 14 medios y 3 bajos. Los cinco que habrían invalidado cualquier resultado:

1. **Tres numeraciones distintas de H1–H6** en el charter, el plan experimental y la defensa. El mismo identificador significaba cosas diferentes en documentos que se citan entre sí.
2. **El contrato de percepción filtraba la respuesta**: `"type": "cup"` entregaba la categoría que T1 debía medir; `id` estable permitía memorizar instancias; `occluded` revelaba objetos no vistos; los eventos daban posiciones absolutas de cosas fuera de FOV; el reloj y el clima eran verdad del simulador.
3. **El metabolismo no era medible**: `MU` no estaba calibrada contra ninguna magnitud física y el knapsack se declaraba «de coste despreciable» sin comprobarlo. Toda la tesis central descansaba en una unidad inventada.
4. **Los recuentos de parámetros eran falsos**: la v0.1 decía 45 k por miembro de predictor; el cálculo da 31.619. El MVP declaraba 300 k cuando su núcleo suma 11.051. La restricción «≤ 300 k» no era vinculante y se presentaba como logro.
5. **El MVP de 6 semanas y el plan de 38 semanas no podían ser ambos ciertos**, y el diseño estadístico no tenía potencia para los umbrales que pretendía decidir (n = 5 detecta solo `d_z ≈ 1,3`).

A ellos se suman: la compuerta de crecimiento que convertía megabytes en unidades de error con una constante arbitraria; la contradicción entre episodios «inmutables» y episodios borrados; la ausencia de los ocho documentos en el repositorio; y un registro de fuentes vacío.

Detalle completo, con ubicación y corrección: `TECHNICAL_AUDIT.md` §3.

---

## 2. ¿Cuáles corregí?

42 de 46. Los 13 críticos, todos.

| Área | Corrección |
|---|---|
| Hipótesis | Matriz canónica única H1–H6; la H2 del charter baja a propiedad de diseño |
| Percepción | `obs/2` sin categorías, sin identidades estables, sin ocluidos, sin reloj/clima, sin eventos no percibidos; tres pruebas bloqueantes |
| Metabolismo | Coste en CPU medida; `MU` calibrada; knapsack exacto; recompensa con atribución diferencial; suelo de servicio y cota de inanición |
| Predictor | Un modelo en el MVP; entrada sin `h_{t−1}`; parámetros calculados |
| Memoria | Tres niveles; ciclo de vida explícito; sin embeddings; coste proyectado |
| Crecimiento | Fuera del MVP; criterio por restricciones separadas y Pareto |
| Estadística | Piloto exploratorio vs. confirmatorio; n = 34; análisis de potencia |
| Calendario | 240 h / 12 semanas a 20 h/semana |
| Documentos | Nueve canónicos en las rutas de `DELIVERABLES.md` + archivo de procedencia |
| Fuentes | Registro de 35 entradas con afirmación, limitación y estado de verificación |

Los cuatro restantes son **diferidos con condición**, no olvidados: valor exacto de `MU` (E9), fracción de replay (E11), `M_max` y umbral de crecimiento (E6), necesidad de embeddings y EWC (E12/E11).

---

## 3. ¿Qué eliminé de la arquitectura inicial?

Del MVP, no de la visión: ensemble de 3–4 predictores, embeddings de 64-d, autoencoder de novedad, pizarra global como componente, tres de los seis niveles de memoria, planificador con rollouts, crecimiento modular, introspección, sueño, DSL completo y EWC.

Motivo común: **no cambian la respuesta a la pregunta del MVP** o su coste no está justificado por evidencia. La lista completa, con la justificación de cada uno, está en `TECHNICAL_AUDIT.md` §5 y `DESIGN_REVIEW.md` §9.

---

## 4. ¿Qué conservé?

- La pregunta central y la separación conocimiento / percepción-predicción / política de gasto.
- La memoria estructurada con procedencia tipada como mecanismo medible.
- El metabolismo como **condición experimental** del MVP (A6), ahora con coste físico.
- El replay obligatorio.
- La separación estricta mundo/cerebro y el determinismo.
- El contrato de honestidad: lo programado no cuenta como aprendido.
- La disposición a publicar resultados negativos y a reducir el sistema si los componentes no pagan su coste.

---

## 5. ¿Qué sigue siendo hipótesis débil?

| Hipótesis | Por qué es débil | Qué la decidiría |
|---|---|---|
| **H2** metabolismo | Un presupuesto fijo bien elegido es difícil de batir; el bandit puede no aportar | E4, con oráculo como control de señal |
| **H1** coste acotado | El coste real lo domina el runtime; externalizar a SQLite puede ser más caro que una red con replay | E5 + E9 |
| **H3** curiosidad por progreso | Evidencia en robots, no en agentes sociales; el ruido puede engañarla | E3 + E3b |
| **H4** procedencia | No hay literatura que muestre que el *tipo* de procedencia module el aprendizaje de un agente encarnado | E8 |
| **H6** crecimiento | Sin señal antes de 100 h; el criterio puede ser demasiado conservador o demasiado laxo | E6, fuera del MVP |
| **Originalidad** | Búsqueda no sistemática y patentes no ejecutadas | protocolo del `STATE_OF_THE_ART` §7 |

---

## 6. ¿Qué afirmaciones científicas no pude verificar?

1. **La novedad.** No se ejecutó la búsqueda de patentes ni una revisión sistemática. Las cuatro «combinaciones no encontradas» son hipótesis de trabajo, no un resultado de prior art.
2. **Los DOI.** 29 de 35 fuentes quedan con `DOI pendiente`; título, autores, año y venue sí están comprobados.
3. **Las licencias.** Ninguna licencia de repositorio de terceros se verificó en un commit concreto. No se adoptó código de terceros.
4. **Cualquier cifra de rendimiento.** No se ha ejecutado nada. Todo coste es [EST] salvo la aritmética de parámetros, potencia y tamaños [CALC].
5. **La eficacia de los mecanismos.** La literatura respalda piezas aisladas; la integración no está demostrada por nadie, incluido este diseño.

---

## 7. ¿El MVP permite probar la hipótesis central?

**Parcialmente, y con una condición.**

Sí permite: medir si la capacidad (T1–T3) crece con parámetros fijos (11.051), si la memoria semántica aporta sobre episodios (A5), si la asignación adaptativa aporta sobre presupuesto fijo (A6) y si la curiosidad por VoI aporta sobre azar (A7). Eso es exactamente el núcleo de H1 y H2.

No permite: decidir H1 con potencia estadística (5 semillas solo detectan efectos grandes), probar H5 (sueño) ni H6 (crecimiento), ni afirmar nada sobre comprensión. El MVP es un **instrumento de señal**, no una confirmación.

Condición para que la prueba sea válida: **E10 debe pasar entero**. Con una fuga, todo lo demás es ruido. Por eso es bloqueante y va primero.

---

## 8. ¿Qué recursos necesitaría?

| Recurso | Cantidad | Estado |
|---|---|---|
| Trabajo del MVP | 240 h (12 semanas a 20 h/semana) | estimación ascendente |
| Programa completo | 48–58 semanas-persona | estimación |
| Hardware | 4 núcleos, 8 GB, sin GPU | mínimo de validación |
| RAM en ejecución | 250–400 MB (cerebro) | [EST] |
| Disco | < 1 GB para 10 h; 20 GB libres | [EST] |
| Dinero | 0 € | software libre |
| Personas | 1 (los tres roles a costa de duplicar calendario) | — |

---

## 9. ¿Cuánto tiempo de desarrollo requiere?

- **MVP:** 240 h. 12 semanas a tiempo parcial, 6 a jornada completa.
- **Campaña confirmatoria:** ~200 h adicionales.
- **Programa hasta H1 con 34 semillas:** 48–58 semanas-persona.
- **Ruta crítica:** medidor → mundo → contrato → memoria episódica → predictor → campaña.

La cifra de 6 semanas de la v0.1 solo era válida a jornada completa y sin depuración; se retira como referencia de tiempo parcial.

---

## 10. ¿Qué riesgos siguen abiertos?

| Riesgo | Impacto | Estado |
|---|---|---|
| Fuga perceptiva no detectada por las pruebas | crítico | mitigado en diseño; **no verificado** |
| El coste de la memoria supera el ahorro | alto | contabilizado; no medido |
| El metabolismo no supera un presupuesto fijo | alto | es una hipótesis, no un fallo |
| Olvido tardío en flujos sin fronteras | alto | replay + campaña de 100 h |
| Autoengaño en la medición | alto | pre-registro + canal separado |
| Deriva de alcance | medio | documentos congelados y puertas |
| Una sola persona, 20 h/semana | medio | recortes definidos |
| Novedad no establecida | medio | protocolo pendiente |

---

## 11. Decisiones que requieren aprobación del propietario

Ninguna de estas se toma por defecto:

1. **Aprobar la reducción del MVP** (sin ensemble, sin embeddings, sin sueño, sin crecimiento, sin introspección) y el techo de 30 k parámetros.
2. **Aprobar el calendario de 240 h / 12 semanas** como referencia, y si el trabajo será a 20 o 40 h/semana.
3. **Aprobar el cambio de la hipótesis central** y la retirada de H2 (event-driven) como hipótesis independiente.
4. **Aprobar el contrato `obs/2`**, en particular la eliminación de identidades estables y del reloj, que hace T2 más difícil.
5. **Aprobar que el MVP sea exploratorio** y que las decisiones por valor p se aplacen a la campaña de 34 semillas.
6. **Autorizar (o no) la búsqueda de patentes** y la verificación de DOI antes de cualquier publicación.
7. **Autorizar (o no) la implementación** cuando el PR se revise. Esta fase no lo hace.

---

## 12. Veredicto

**APROBADO CON OBSERVACIONES**

El diseño es ahora internamente coherente, falsable y de alcance realista. Las observaciones son las limitaciones del §6 y las decisiones del §11: la novedad no está establecida, nada se ha medido y la auditoría es interna.

**No es autorización para programar.** Tras la revisión del propietario y la aprobación explícita, el siguiente paso sería P0 del MVP: medidor, manifiesto y puente, con E10 como primera prueba bloqueante.

---

## 13. Archivos de esta fase

| Archivo | Contenido |
|---|---|
| `docs/review/TECHNICAL_AUDIT.md` | 46 hallazgos con severidad, corrección y estado |
| `docs/review/CLOSURE_REPORT.md` | este informe |
| `docs/research/STATE_OF_THE_ART.md` | estado del arte corregido |
| `docs/research/SOURCE_REGISTER.md` | 35 fuentes trazables |
| `docs/design/ARCHITECTURE.md` | arquitectura y `obs/2` |
| `docs/design/COGNITIVE_SYSTEMS.md` | memoria, curiosidad, crecimiento |
| `docs/design/VIRTUAL_WORLD.md` | mundo y fronteras de información |
| `docs/design/RESOURCE_BUDGET.md` | parámetros, RAM, CPU, licencias |
| `docs/experiments/EXPERIMENT_PLAN.md` | E1–E12 y estadística |
| `docs/experiments/HYPOTHESIS_MATRIX.md` | matriz canónica H1–H6 |
| `docs/planning/MVP_AND_ROADMAP.md` | MVP de 240 h |
| `docs/DESIGN_REVIEW.md` | defensa actualizada y veredicto |
| `docs/DESIGN_REVIEW_CHECKLIST.md` | checklist completada |
| `docs/archive/preliminary-v0.1/README.md` | procedencia de la entrega preliminar |
