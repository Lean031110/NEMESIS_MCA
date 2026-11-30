# NÉMESIS MCA — Informe de auditoría técnica

**Fases 2–3 — auditoría interna de consistencia, corrección y consolidación del diseño**
Versión: 1.2 (revisión residual y auditoría final de coherencia incorporadas) · Fecha: 27 de noviembre de 2026 · Rama: `audit/design-corrections-01`
Alcance: documentos P1–P8 de la entrega preliminar (ver `docs/archive/preliminary-v0.1/README.md`), `PROJECT_CHARTER.md`, `RESEARCH_PROTOCOL.md`, `DELIVERABLES.md`, `DESIGN_REVIEW_CHECKLIST.md`, `DECISION_LOG.md`, `SOURCE_REGISTER.md`.

Este informe audita el diseño, no la implementación. No se ha ejecutado ningún experimento. Todas las cifras de recursos siguen siendo estimaciones y están marcadas **[EST]**; las que son cálculo aritmético exacto (recuento de parámetros, potencia estadística, tamaños de tabla) están marcadas **[CALC]** y su fórmula se muestra.

**Naturaleza de esta auditoría.** Es una **auditoría interna de consistencia realizada por el mismo agente que redactó los documentos originales**. No es una revisión externa ni independiente, no es una revisión por pares y no sustituye la revisión del propietario. Se llama «interna» en todo el repositorio; la versión 1.0 de este informe y el README la describían como «independiente», lo que era incorrecto. **Corregido (R-01).**

---

## 1. Método

1. Lectura completa de los documentos reales, no de resúmenes.
2. Comprobación aritmética independiente de todo recuento de parámetros, presupuesto y calendario.
3. Revisión cruzada de cada contrato de datos contra el invariante «el cerebro no recibe estado oculto».
4. Revisión de cada hipótesis contra los cuatro requisitos del `RESEARCH_PROTOCOL` (§4): variable independiente, dependiente, baseline, falsación.
5. Comprobación de que cada afirmación científica tiene fuente registrada y de que ninguna estimación se presenta como medición.
6. Revisión de potencia estadística para los tamaños de efecto declarados, incluida la corrección por multiplicidad realmente prevista.
7. Segunda pasada (revisión residual) centrada en las contradicciones entre documentos: recuentos de parámetros, criterios de éxito duplicados, escalas de tiempo, calendario, ciclo de vida físico de la memoria y bibliografía.

**Hallazgo de partida (`AUD-12`, crítico).** El repositorio no contenía ninguno de los ocho documentos de la fase 1 ni la defensa: solo `AGENTS.md`, `README.md` y el andamiaje de `docs/`. `docs/DELIVERABLES.md` define rutas canónicas que estaban vacías. La entrega existía únicamente como artefactos fuera del repositorio. Esto invalida la afirmación «la entrega está en la raíz del repositorio» y hacía imposible que un revisor externo auditara el diseño. Se corrigió creando los nueve documentos canónicos y este informe; la entrega preliminar queda registrada, no reproducida, en `docs/archive/preliminary-v0.1/`.

---

## 2. Resumen

| Severidad | Encontrados | Corregidos en el diseño | Diferidos con condición |
|---|---:|---:|---:|
| Crítica | 13 | 13 | 0 |
| Alta | 17 | 15 | 2 |
| Media | 14 | 12 | 2 |
| Baja | 2 | 2 | 0 |
| **Total** | **46** | **42** | **4** |

Ningún hallazgo crítico queda abierto. Los cuatro diferidos son decisiones que dependen de medición (calibración fina de `MU`, tamaño de la ventana de replay, número máximo de módulos y umbral exacto de crecimiento) y están declarados como tales en `docs/planning/MVP_AND_ROADMAP.md` §7.

**Reconciliación del recuento (R-01).** La distribución correcta se obtiene contando los identificadores, que son la única autoridad:

| Severidad | Rango de IDs | Nº |
|---|---|---:|
| Crítica | AUD-01 – AUD-13 | 13 |
| Alta | AUD-14 – AUD-30 | 17 |
| Media | AUD-31 – AUD-44 | 14 |
| Baja | AUD-45 – AUD-46 | 2 |
| **Total** | | **46** |

Esta tabla coincide con la del §2. El `CLOSURE_REPORT` y la descripción del PR decían «13 / 16 / 14 / 3»: un error de transcripción de una fila de severidad, **no** un cambio de clasificación. Se corrigieron ambos textos; ninguna severidad se movió para cuadrar la suma, y AUD-14 (ensemble sin justificar) sigue siendo Alta aunque su consecuencia sea importante, porque su corrección es de alcance y no invalida el contrato experimental.

**Conclusión de la auditoría:** el diseño era internamente incoherente en cuatro puntos que habrían invalidado cualquier resultado (hipótesis duplicadas, fuga semántica en la percepción, metabolismo no medible y recuento de parámetros falso) y estaba sobredimensionado en alcance. Corregidos esos puntos, la hipótesis central sigue siendo falsable con un MVP de 240 h. La arquitectura resultante es más pequeña que la original, no más grande.

---

## 3. Tabla de hallazgos

Columnas: ID · Severidad · Documento y sección · Problema · Corrección · Estado.
«Estado» se refiere al diseño corregido en esta fase, no a la implementación.

### 3.1 Críticos

| ID | Sev. | Ubicación | Problema | Corrección | Estado |
|---|---|---|---|---|---|
| AUD-01 | Crítica | `PROJECT_CHARTER` §Hipótesis vs P5 §1 vs P8 §6 | Tres numeraciones distintas de H1–H6. La H1 del charter es «computación adaptativa»; la de P5 es «crecimiento sin crecimiento proporcional». Un mismo identificador significa cosas distintas en documentos que se citan entre sí. | Una única matriz canónica en `docs/experiments/HYPOTHESIS_MATRIX.md`; H1 pasa a ser la hipótesis central y absorbe la H1/H2 del charter; tabla de correspondencia explícita con la numeración antigua. | Corregido |
| AUD-02 | Crítica | P2 §2.1 `ObservationPacket` | `"type": "cup"` entrega la categoría semántica que T1 pretende medir. El experimento de denominación sería trivial y la «mejora» estaría garantizada por el contrato de datos. | `obs/2`: sin `type`, sin nombre, sin etiqueta de affordance. Solo características perceptivas no semánticas. Ver `docs/design/ARCHITECTURE.md` §4. | Corregido |
| AUD-03 | Crítica | P2 §2.1 | `id` estable (`obj_041`) permite memorizar instancia→etiqueta; `occluded: ["obj_099"]` revela la **existencia** y la **identidad** de objetos no vistos. | Referencia opaca aleatoria por episodio, sin relación con el id del mundo; se elimina `occluded`. La ausencia de un objeto no se informa. | Corregido |
| AUD-04 | Crítica | P2 §2.1 `events` | `object_moved` incluye `from`/`to` absolutos de un objeto que puede estar fuera del campo visual: revela posición y identidad de estado oculto. | Solo se emiten eventos derivados de un estímulo percibido (visto, oído, tocado). Un movimiento fuera de FOV no genera evento hasta que se observa su consecuencia. | Corregido |
| AUD-05 | Crítica | P2 §2.1 `clock` | `day`, `hour`, `weather` son verdad del simulador, no percepción. Además permiten anticipar eventos futuros (horarios, lluvia). | Solo magnitudes sensoriales: luz ambiental, temperatura, ruido. El tiempo del agente es `t_obs` local, no el reloj del mundo. | Corregido |
| AUD-06 | Crítica | P2 §4.1–4.4, P5 §6 | `MU` no está definida contra ninguna medición; el knapsack se resuelve con «coste despreciable» sin demuestra que lo sea; `c_i` es una constante inventada. Toda la tesis metabólica descansa en una unidad no calibrada. | `MU` se define como unidad de cuenta calibrada 1 MU = 1 ms de CPU medida en una máquina de referencia declarada; las métricas primarias son físicas (CPU-s, RSS, p95). Knapsack exacto. Ver §3.4 y `docs/design/RESOURCE_BUDGET.md` §4. | Corregido |
| AUD-07 | Crítica | P2 §10, P3 §6 | La compuerta de crecimiento exige `Δ > c_módulo` con `c_módulo` en «la misma unidad (error por MU + MB)» mediante una `tasa_declarada` que convierte MB en error. No existe justificación para esa tasa; cualquier resultado depende de una constante elegida a mano. | Se elimina la conversión. Crecimiento por restricciones separadas + frontera de Pareto, con umbral de mejora pre-registrado, IC y reversión. Sin escalarización arbitraria. | Corregido |
| AUD-08 | Crítica | P2 §5, P3 §2.1, P7 §7 | Recuentos incompatibles: P2 dice «45 k × 4» para el predictor; el cálculo real da 31.619 por miembro; P7 declara «≤ 300 k» cuando el núcleo del MVP suma 10.499; P2 estima 190–260 k para v0.1. Ninguna cifra se deriva de una fórmula. | Tabla de parámetros derivada y verificable en `docs/design/RESOURCE_BUDGET.md` §2, con fórmula y dimensiones. Referencia 132.500; MVP 10.499. | Corregido |
| AUD-09 | Crítica | P3 §2.1 | `x_t = [e_t(64); a(12); h_{t-1}(64)]` introduce el estado recurrente **otra vez** en la entrada de una GRU que ya lo recibe. Duplica 64 de 140 dimensiones, infla parámetros y no aporta información. | Entrada `[e_t; a_{t-1}]` = 76 dims (referencia) y 40 (MVP). El estado solo circula por la conexión recurrente. | Corregido |
| AUD-10 | Crítica | P5 §5, P7 §5 | n = 10 semillas con umbrales de 10–15 %: la potencia para detectar d ≈ 0,4 es ≈ 0,2. Con n = 5, el efecto mínimo detectable es d ≈ 1,3. Los criterios A5–A7 no pueden decidirse con ese diseño, y aun así se usan para decidir el futuro del proyecto. | Separación exploratorio/confirmatorio; el MVP es piloto sin valores p decisorios; la campaña confirmatoria usa n = 30–34 (potencia 0,80 para d = 0,5). Ver §3.9. | Corregido |
| AUD-11 | Crítica | P7 §8 vs P6 §3 | El MVP se declara en 6 semanas y contiene mundo, puente, percepción, memoria episódica y semántica, predictor, metabolismo, curiosidad y arnés; el plan de desarrollo asigna 29 semanas-persona solo a los componentes. Ambas cifras no pueden ser ciertas. | Calendario único ascendente: 240 h ≈ 12 semanas a 20 h/semana (6 solo a jornada completa). Ver `docs/planning/MVP_AND_ROADMAP.md` §5. | Corregido |
| AUD-12 | Crítica | Repositorio, `DELIVERABLES.md` | Los ocho documentos no están en el repositorio; las rutas canónicas están vacías; `SOURCE_REGISTER.md` es una plantilla. | Documentos canónicos creados en las rutas exigidas; archivo de procedencia; registro con 35 fuentes. | Corregido |
| AUD-13 | Crítica | P2 §2.4 vs §6.3 | Los episodios se declaran «inmutables» y a la vez se «degradan, comprimen y eliminan». Dos reglas contradictorias sobre el mismo registro; ningún resultado de retención sería interpretable. | Ciclo de vida explícito `RAW→GIST→SCHEMA_REF→ARCHIVED→PURGED`, con el evento original append-only y la residencia como estado aparte, auditado en `episode_lifecycle`. | Corregido |

### 3.2 Altos

| ID | Sev. | Ubicación | Problema | Corrección | Estado |
|---|---|---|---|---|---|
| AUD-14 | Alta | P2 §7, P3 §2.1, P7 §2.1 | Ensemble de 4 en la referencia y de 3 en el MVP sin justificación; la literatura de deep ensembles usa ≥ 5 y no hay evidencia de que 3 o 4 basten para calibrar. Además el ensemble triplica el coste de entrenamiento e inferencia. | MVP con **un** predictor y cuantiles de residuo empíricos (estilo conformal) para incertidumbre; ensemble de 4 solo como configuración de referencia y ablación E11. | Corregido |
| AUD-15 | Alta | P2 §7 | Se afirma que la discrepancia entre miembros mide «lo que el modelo no sabe» y que eso evita el televisor ruidoso. No es correcto: la discrepancia captura incertidumbre epistémica **y** parte de la aleatoria; un estímulo ruidoso produce discrepancia alta y estable. | Se separa epistémica (discrepancia que decrece con datos) de aleatoria (varianza entre repeticiones idénticas que no decrece). Se declara hipótesis, no resultado. | Corregido |
| AUD-16 | Alta | P2 §8 | `LP(z) = (1/w)Σ ē_z(t−j) − ē_z(t)` no define `ē`. Si es error, LP > 0 significa mejora; si es acierto, lo contrario. La condición «LP < 0 → AGOTADA» depende de esa definición ausente. | `ē` se define como pérdida media (nats) por celda y ventana; LP > 0 ⇒ mejora. Normalización y contracción bayesiana explícitas. | Corregido |
| AUD-17 | Alta | P2 §7 | «Esto evita el problema del televisor ruidoso» es una afirmación no demostrada; el propio P1 documenta que el problema existe. | Rebajado a hipótesis H3b con estímulo ruidoso de control en E3. | Corregido |
| AUD-18 | Alta | P2 §0, P8 §5 | La tesis de eficiencia contabiliza parámetros neuronales pero no el coste de la memoria externa (RAM, disco, índices, escritura, recuperación), que es donde el diseño pretende mover el conocimiento. | La métrica de eficiencia incluye `params`, bytes de base de datos, RSS y CPU por decisión. Ver `docs/design/RESOURCE_BUDGET.md` §5. | Corregido |
| AUD-19 | Alta | P2 §2.2, P3 §2.3 | Embeddings de 64-d para 48 tipos de objeto: con 48 clases y FTS5 disponible, el vector no añade información recuperable que el índice estructurado no tenga, y añade coste de mantenimiento. | Embeddings **fuera del MVP**. Se reevalúan solo si E12 muestra que la recuperación léxica falla. | Corregido |
| AUD-20 | Alta | P2 §6.2 | «Nunca se recorre la base completa» sin modelo de coste: no se proyecta el tiempo de consulta ni el tamaño de índices al crecer. | Proyecciones con fórmula y puntos de 10³/10⁴/10⁵ episodios + medición obligatoria en E9. | Corregido |
| AUD-21 | Alta | P5 §4 | «B2 tendrá ajuste de hiperparámetros permitido (búsqueda acotada, mismo presupuesto)» sin definir presupuesto, espacio ni semillas. La comparación con PPO puede ser trivialmente injusta en cualquier dirección. | Presupuesto de ajuste idéntico en evaluaciones y número de intentos; espacio declarado; mismo número de interacciones. | Corregido |
| AUD-22 | Alta | P7 §4, P5 §3 | Las etiquetas de T1 y las respuestas de T2 viven en el mismo proceso que el agente; no hay separación entre canal de evaluación y canal de observación. Riesgo de contaminación no detectable. | Canal `probe` separado, en proceso evaluador, sin socket hacia el cerebro; las etiquetas nunca cruzan el puente. Prueba de permutación de etiquetas. | Corregido |
| AUD-23 | Alta | P2 §10 vs P7 §2.2 | El crecimiento modular aparece como componente central de la arquitectura y está excluido del MVP; la defensa lo presenta como contribución candidata. No puede ser contribución y estar ausente del único experimento que decide. | Se repositiona: H6 diferida, fuera del MVP, con criterio pre-registrado y experimento propio posterior. No se reclama como contribución hasta medirse. | Corregido |
| AUD-24 | Alta | P5 §1 H5 | «Mejora la retención a coste cero en vigilia» es ambiguo: el sueño consume CPU real. Lo que puede ser cero es el coste **durante la vigilia**, no el total. | H5 reformulada: mejora la retención sin aumentar la CPU de vigilia ni la latencia p95; el coste total se reporta aparte. | Corregido |
| AUD-25 | Alta | P5 §5 E10, P4 §7.3 | La prueba de fuga es solo un AUC de un espía. Un AUC bajo no prueba ausencia de fuga: el espía puede ser débil, y la fuga puede ser determinista y no lineal. | Tres pruebas: identidad contrafactual (dos mundos, paquetes byte-idénticos), espía AUC ≤ 0,55 como secundaria, y colapso por permutación de etiquetas. | Corregido |
| AUD-26 | Alta | P5 §2 | Se controla la semilla pero no la versión del mundo ni el binario; un cambio de layout entre brazos invalida la comparación. | Manifiesto de ejecución con hash del mundo, del código y de la configuración; el mundo se versiona por release. | Corregido |
| AUD-27 | Alta | P7 §6 A6 | A6 se mide en «capacidad/MU», es decir, contra la unidad no calibrada del propio sistema. Es autorreferente. | A6 se mide como capacidad a latencia p95 igualada y CPU por decisión; `MU` solo como contabilidad interna. | Corregido |
| AUD-28 | Alta | `docs/research/SOURCE_REGISTER.md` | Plantilla vacía. Las 30 referencias de P1 no son trazables: sin DOI, sin fecha de consulta, sin afirmación asociada, sin licencia. | Registro completo de 30 entradas + declaración explícita de lo no verificado. | Corregido |
| AUD-29 | Alta | P1 §5, P8 §3 | Se usan fórmulas como «no hemos encontrado publicado» sin registrar bases, cadenas, fechas ni resultados; la búsqueda de patentes no se ejecutó. | Se conserva la formulación débil, se añade el registro de búsqueda y se declara que **la novedad no está establecida**. | Corregido |
| AUD-30 | Alta | P8 §6 | La defensa reutiliza la numeración antigua de hipótesis y umbrales que la auditoría acaba de invalidar (n = 10, 15 % en MU). | Defensa reescrita sobre la matriz canónica y el nuevo diseño estadístico. | Corregido |

### 3.3 Medios

| ID | Sev. | Ubicación | Problema | Corrección | Estado |
|---|---|---|---|---|---|
| AUD-31 | Media | P4 §8.1 (17 acciones) vs P7 §2.1 (8) | Dos repertorios sin declarar que uno es subconjunto del otro. | Se declara `MVP_ACTIONS ⊂ WORLD_ACTIONS` y se enumeran ambas. | Corregido |
| AUD-32 | Media | P4 §2.1, P2 §3 | Tick del mundo a 20 Hz y ciclo cognitivo por disparadores sin política de latencia máxima: el mundo puede avanzar 10 ticks mientras el cerebro decide. | Contrato de decisión: el mundo congela la acción en curso, `tick_de_decisión` obligatorio y descarte de decisiones obsoletas; presupuesto de latencia por ciclo. | Corregido |
| AUD-33 | Media | P2 §2.1 `conf` | El simulador entrega `conf: 0.95` por entidad: es una calibración regalada que el agente debería estimar. | Se elimina `conf` de la observación; la confianza es interna y se mide con ECE. | Corregido |
| AUD-34 | Media | P4 §3.2 (48 tipos) vs P7 §2.1 (10) | Universo de objetos inconsistente entre documentos. | 48 tipos en el mundo de referencia, 10 en el MVP; tabla de subconjunto. | Corregido |
| AUD-35 | Media | P2 §2.5, P7 §3 | El DSL de 5 constructores se declara central y en el MVP se sustituye por una tabla de habilidades «para no bloquear». No se dice qué se pierde. | MVP: tabla de habilidades con precondiciones; DSL completo diferido a F3. Se declara que el MVP no evalúa composicionalidad. | Corregido |
| AUD-36 | Media | P3 §3.4 | Replay fijado al 30 % «obligatorio» sin ablación ni justificación. | 30 % como valor inicial [EST] con ablación E11 (10/30/50 %). | Corregido |
| AUD-37 | Media | P3 §7.4 | «El sueño no puede consumir más del 20 % del tiempo real» entra en conflicto con aceleraciones de 60×–600×, donde el tiempo real es el recurso escaso. | Presupuesto de sueño en CPU-s por hora virtual, no en fracción de tiempo real. | Corregido |
| AUD-38 | Media | P3 §3.4 | EWC aparece como «opcional, medido» pero sin experimento asignado. | EWC fuera del MVP; ablación E11 si el MVP muestra olvido. | Corregido |
| AUD-39 | Media | P2 §4.1 | Knapsack codicioso con n ≤ 12 y «coste despreciable»: la solución exacta por enumeración (4.096 subconjuntos) es más simple y no necesita justificar el ratio. | Enumeración exacta con dos restricciones (CPU y RAM); pseudocódigo en `ARCHITECTURE` §5.4. | Corregido |
| AUD-40 | Media | P5 §6 | «Capacidad/MU» y «capacidad/MB» sin definir el numerador ni cómo se agregan tareas heterogéneas. | Batería 0–100 con pesos pre-registrados, análisis de sensibilidad a los pesos, y métricas separadas por tarea. | Corregido |
| AUD-41 | Media | P4 §4.4, P5 §5 E8 | El NPC entrega `trust` y `competencia` como campos; si el agente los recibe, E8 mide lectura de campo, no inferencia de fiabilidad. | El agente solo observa aciertos y errores; `trust` es interno (Beta). Los valores del mundo son verdad del evaluador. | Corregido |
| AUD-42 | Media | P4 §2.2 | «Determinismo con semilla» con posiciones en coma flotante y física de Godot: el determinismo entre máquinas no está garantizado. | Posiciones cuantizadas a la rejilla y física propia en el tick lógico; el determinismo se exige en la misma build y arquitectura, no entre plataformas. | Corregido |
| AUD-43 | Media | P2 §12 | Las estimaciones de RAM (250–400 MB para Python + PyTorch) no se derivan de nada; el modelo de 10.499 parámetros ocupa 42 KB y el coste es el runtime. | Se separa explícitamente «coste del runtime» de «coste del modelo»; se declara que el modelo no es el factor dominante. | Corregido |
| AUD-44 | Media | P5 §3 | Pesos de la batería (0,2/0,25/0,2/0,2/0,15) sin justificación; cambiar un peso cambia el veredicto de H1. | Pesos pre-registrados + análisis de sensibilidad obligatorio (mínimo/máximo sobre vértices del simplex). | Corregido |

### 3.4 Bajos

| ID | Sev. | Ubicación | Problema | Corrección | Estado |
|---|---|---|---|---|---|
| AUD-45 | Baja | P3 §2.3 | Se habla de «48 tipos en v1» y de «matriz de embeddings» sin tabla de dimensión. | Eliminado con los embeddings del MVP. | Corregido |
| AUD-46 | Baja | Varios | Referencias cruzadas a secciones que cambian de número al consolidar. | Referencias por nombre de sección y por archivo canónico. | Corregido |

### 3.5 Diferidos (decisión que requiere medición)

| ID | Tema | Por qué no se decide ahora | Dónde se decide |
|---|---|---|---|
| AUD-D1 | Valor exacto de `MU` por operación | Requiere medir en la máquina de referencia | E9 (calibración) |
| AUD-D2 | Fracción óptima de replay (30 % es inicial) | Depende del olvido observado | E11 |
| AUD-D3 | `M_max` y umbral `δ_min` de crecimiento | Requieren coste real por módulo | E6 (posterior al MVP) |
| AUD-D4 | Necesidad de embeddings y de EWC | Requiere saber si FTS5 basta y si hay olvido | E12 / E11 |

---

## 4. Detalle de las correcciones críticas

### 4.1 Hipótesis (AUD-01)

La tabla siguiente es la reconciliación. La definición operativa completa está en `docs/experiments/HYPOTHESIS_MATRIX.md`.

| Canónica | Tema | Antes era |
|---|---|---|
| H1 | Capacidad acumulativa con coste acotado (central) | P5-H1; absorbía `PROJECT_CHARTER` H1 (computación adaptativa) y H2 (event-driven) |
| H2 | Asignación adaptativa de cómputo | `PROJECT_CHARTER` H1 + P5-H2 |
| H3 | Curiosidad por progreso de aprendizaje | `PROJECT_CHARTER` H4 + P5-H3 |
| H4 | Memoria estructurada con procedencia | `PROJECT_CHARTER` H3 + P5-H4 |
| H5 | Consolidación offline | `PROJECT_CHARTER` H6 + P5-H5 |
| H6 | Crecimiento modular justificado | `PROJECT_CHARTER` H5 + P5-H6 |

`PROJECT_CHARTER` H2 («procesamiento event-driven») **deja de ser hipótesis**: en este diseño el procesamiento ya es dirigido por eventos por construcción, de modo que no existe una condición de control sin eventos con la que compararlo. Se convierte en la propiedad de diseño `P-01` y se evalúa como parte del coste de H2, no como hipótesis independiente.

El `PROJECT_CHARTER` se actualiza para apuntar a la matriz y no repetir definiciones.

### 4.2 Percepción (AUD-02 a AUD-05, AUD-22, AUD-25, AUD-33, AUD-41)

El contrato anterior violaba el invariante que el propio documento declaraba. La corrección no es cosmética: cambia lo que el agente puede aprender.

Reglas del `obs/2`:

1. Ninguna cadena que nombre una categoría, un tipo, una affordance o una identidad de mundo.
2. Referencias opacas, aleatorias por episodio, sin relación con el id del simulador.
3. Solo geometría, color, tamaño, movimiento, fracción visible y un mapa de ocupación de baja resolución.
4. Sin lista de ocluidos: la ausencia no se comunica.
5. Sin reloj ni clima verdaderos: luz, temperatura y ruido como magnitudes.
6. Eventos solo si un estímulo los hace perceptibles.
7. Sin `conf` del simulador.
8. El texto oído llega ya transcrito: el MVP prueba **grounding palabra-referente**, no reconocimiento del habla.

Pruebas (E10, ahora bloqueante y de tres partes):

- **T-identidad:** se generan parejas de mundos que difieren solo en estado oculto (etiqueta semántica, necesidad de un NPC, clima, contenido de otra habitación, eventos futuros) y se exige `sha256(stream_A) == sha256(stream_B)`. Cualquier diferencia es fuga, sin necesidad de entrenar un espía.
- **T-espía:** clasificador simple sobre el stream; AUC ≤ 0,55 en cada variable oculta, con intervalos.
- **T-permutación:** se permutan las etiquetas de T1 entre instancias; si el rendimiento del agente no cae al azar, estaba usando la etiqueta.

La prueba cubre explícitamente las variables usadas por T1 (etiqueta), T2 (lugar/participante) y T3 (siguiente evento).

### 4.3 Metabolismo (AUD-06, AUD-27, AUD-39, AUD-40)

Lo que se conserva: la idea de que recordar, predecir, planificar y preguntar compiten por un presupuesto y que la política se aprende. Lo que se corrige:

- **Coste físico como fuente de verdad.** Cada operación registra `cpu_ns` (medido con `time.process_time_ns` alrededor del bloque), `wall_ns`, `rss_delta_bytes` y `allocs` (si el instrumento lo permite). `MU` es solo una unidad de cuenta: `1 MU ≡ 1 ms de CPU` en la máquina de referencia declarada, recalibrada al inicio de cada campaña con un microbenchmark fijo. Si la calibración cambia > 20 %, la campaña se invalida.
- **Estimación previa.** `ĉ_i` por regresión lineal sobre características de la operación (nº de candidatos, longitud de la consulta, tamaño del contexto) ajustada con los últimos 200 registros; intervalo de predicción al 80 %. El planificador usa el percentil 80, no la media, para no agotar el presupuesto.
- **Sin conversión de MB a error.** La RAM es una restricción de factibilidad (`RSS + Δ ≤ techo`), no un término de la función objetivo.
- **Knapsack exacto.** `n ≤ 12` ⇒ 4.096 subconjuntos; enumeración con poda por factibilidad. Coste [EST] < 0,5 ms, medido en E9. Se elimina el greedy y su ratio.
- **Suelo de servicio.** Un conjunto `E` de operaciones esenciales (percibir, actualizar memoria, seguridad) se financia siempre; el resto compite. El bandit no puede elegir no actuar si hay una operación con valor esperado positivo y presupuesto disponible por encima del suelo.
- **Cota de inanición.** Ninguna operación puede quedar sin financiar más de `K = 20` ciclos consecutivos si su valor estimado es positivo; al llegar a `K` se ejecuta una vez (exploración forzada). Esto evita que el asignador «aprenda» a no hacer nada.
- **Recompensa con atribución diferida.** `R_i = (ΔL_i / L_ref) / max(ĉ_i, ε)` —reducción de pérdida por milisegundo de CPU—, donde `ΔL_i` no se mide en línea sino en evaluación contrafactual offline: se registra la salida de la operación y, cuando llega el resultado a horizonte `H`, se recalcula el error con y sin esa salida sobre el mismo flujo. Las recompensas retrasadas se acumulan en una cola con descuento `γ^d`. Se elimina el término `− λ·(c_i/C)` que la versión original de este informe mantenía: ya no hay λ en la utilidad ni en la recompensa (`ARCHITECTURE` §5.5–5.6). El sesgo de esta atribución se declara: es una aproximación de primer orden, no un efecto causal exacto.
- **Bandit.** UCB1 con decaimiento, tabla `12 operaciones × 6 contextos`; sin gradientes. La comparación es contra (a) ejecutar todo, (b) presupuesto fijo con prioridad estática, (c) oráculo con retrospectiva (cota superior). Si (c) no mejora a (b), el problema no tiene señal y H2 se declara no testable en este mundo.

La métrica decisoria no es «menos MU»: es **capacidad a latencia p95 igualada** y **CPU por decisión**.

### 4.4 Predictor (AUD-08, AUD-09, AUD-14, AUD-15)

Configuración de referencia y de MVP, con dims y parámetros calculados, en `docs/design/RESOURCE_BUDGET.md` §2. Síntesis:

| | Referencia | MVP |
|---|---|---|
| Entrada | `[e(64); a(12)]` = 76 | `[e(32); a(8)]` = 40 |
| Recurrente | GRU-64 | GRU-32 |
| Miembros | 4 | 1 |
| Parámetros del predictor | 31.619 × 4 = 126.476 | **7.731** |
| Encoder | 24→64→64 = 5.760 | **2.768** |
| Compuerta de módulos (solo referencia) | 264 | — |
| **Total neuronal** | **132.500** | **10.499** |

El autoencoder de novedad **no se contabiliza en ninguno de los dos totales**: se rechaza en `COGNITIVE_SYSTEMS` §1 y aparece entre las alternativas descartadas. La versión 1.0 de este informe sumaba sus 552 parámetros al MVP (11.051) y sus 2.128 a la referencia (134.628), contradiciendo el alcance que el propio informe declara. **Corregido (R-02).** Desglose obligatorio del MVP: predictor 7.731 · encoder 2.768 · total 10.499.

El límite de 300 k del MVP no es vinculante: el núcleo real usa el 3,5 % de ese techo. Se mantiene el techo como restricción de seguridad, pero se declara que el cuello de botella es el runtime de Python y la base de datos, no los parámetros. La afirmación «≤ 300 k» deja de presentarse como logro.

Entrenamiento: por lotes de 64 transiciones cada 200 ciclos, Adam `lr=1e-3`, recorte de gradiente 1,0, 30 % de replay priorizado, pérdida CE + λ₁·MSE(symlog) + λ₂·MSE(Δpos). Coste [EST] 1–3 s por lote en CPU; se medirá en E9 y se reportará como coste de entrenamiento separado del de inferencia.

Incertidumbre en el MVP: cuantiles empíricos del residuo absoluto por clase de evento (q50, q90), actualizados por ventana; no se afirma que sean epistémicos. La separación epistémica/aleatoria se estima con repeticiones y se usa solo en E3.

### 4.5 Memoria (AUD-13, AUD-18, AUD-19, AUD-20)

- **Tres niveles en el MVP:** trabajo (7 slots), episódica (SQLite append-only), semántica (tabla de creencias con procedencia). Procedimental = tabla de habilidades con precondiciones. Social = un escalar de fiabilidad Beta por agente, no un nivel.
- **Ciclo de vida:** `RAW → GIST → SCHEMA_REF → ARCHIVED → PURGED`. El **contenido** de la fila del episodio nunca se reescribe; solo cambian columnas de residencia y punteros, y cada transición deja una fila en `episode_lifecycle` con fecha, motivo, hashes y bytes movidos. `ARCHIVED` mueve el payload a un fichero frío; `PURGED` borra el payload y conserva el agregado y el hash. Así «inmutable» se refiere al contenido original y «olvido» a la residencia, sin contradicción.
- **Coste:** 2 kB por episodio [EST] (600 B cabecera + ~1,2 kB eventos + índice); proyección a 10³, 10⁴, 10⁵ episodios en `RESOURCE_BUDGET` §5. La eficiencia se reporta como `capacidad / (params + bytes_db + CPU-s)`.
- **Sin embeddings** en el MVP. Recuperación por FTS5/BM25 + índices `(place,t0)`, `(s,p)` + recencia. Si E12 muestra que la recuperación semántica falla, se evalúa un vector de 32-d con coste medido.

### 4.6 Crecimiento (AUD-07, AUD-23)

Fuera del MVP. Criterio pre-registrado para cuando se evalúe (E6), sin escalarización:

1. `Δ ≥ δ_min = 5` puntos en la tarea objetivo, en evaluación independiente.
2. IC bootstrap 95 % del `Δ` con límite inferior > 0, con n ≥ 30 ventanas de evaluación **disjuntas** (la unidad es la ventana pre-registrada; no se combinan ventanas solapadas).
3. Coste de inferencia añadido ≤ 10 % del presupuesto de ciclo y RAM añadida ≤ 64 MB.
4. `módulos < M_max = 12`.
5. La mejora no se reproduce añadiendo memoria/replay/entrenamiento extra (brazo de control obligatorio).

Reversión: tras dos ventanas de evaluación, si la contribución marginal medida es < 0, el módulo se desactiva; el registro queda. La decisión se expresa como región de Pareto admisible, no como una resta de unidades heterogéneas.

### 4.7 Estadística (AUD-10)

**Cálculo corregido (F3-03).** La versión 1.1 usaba la aproximación normal `n ≈ (z_{1−α/2}+z_{1−β})²/d_z² = 7,849/d_z²` y de ahí salían 0,83 con n = 34 y `d_z ≈ 1,25` como efecto mínimo detectable del piloto. Ambas cifras eran optimistas. El mínimo exigible para comparaciones pareadas es la **t no central** bilateral. Calculado por cuadratura numérica:

| `d_z` | n para 0,80 (α = 0,05) | Potencia n = 5 | n = 10 | n = 34 |
|---:|---:|---:|---:|---:|
| 1,3 | 7 | 0,594 | 0,954 | ≈ 1,000 |
| 0,9 | 12 | 0,339 | 0,717 | 0,999 |
| 0,5 | **34** | 0,141 | 0,293 | **0,808** |
| 0,3 | 90 | 0,082 | 0,136 | 0,397 |

Con α corregido: n = 48 para α/4 y n = 52 para α/6 con `d_z = 0,5`; con n = 34 y esos mismos α la potencia es 0,610 y 0,549.

Consecuencia: el MVP con 5 semillas solo detecta efectos enormes: **`d_z ≈ 1,68`** con potencia 0,80 (no 1,25), 0,141 de potencia para `d_z = 0,5`, y semiancho del IC ≈ 1,24 `d_z`. Se redefine como **estudio piloto exploratorio**: produce `SD_diff`, estimaciones e intervalos, no decisiones por valor p.

**Holm, simulado (F3-04).** No se afirma la potencia de la familia secundaria con α/4 o α/6. La simulación del procedimiento completo (20.000 réplicas, `d_z = 0,5`, ρ = 0,2 y 0,5, escenarios de ninguna/todas/una con efecto) da, con n = 34: FWER 0,040–0,048; potencia marginal 0,761 (m = 4) y 0,726 (m = 6); probabilidad de rechazar **toda** la familia 0,50 y 0,38. A n = 34 la familia H3–H6 queda **exploratoria**. Detalle en `HYPOTHESIS_MATRIX` §5.6.

**Fase 4 (F4-03, F4-04, F4-05).** Las cifras de Holm de este apartado se obtuvieron con estadísticos `z`. Rehecha la simulación con **t pareada** (m = 4, factor común por semilla, 20.000 réplicas, semilla 20261127), el FWER queda en **0,032–0,052**, la potencia marginal en **0,69–0,73** y la de rechazar toda la familia en **0,39–0,62**; hacen falta **≈ 53** semillas para 0,80 de familia y la variante m = 6 se retira. Y la potencia que decide H1 no es 0,808: es la de la **conjunción** de CR y VD, **0,695–0,754** a n = 34, con **n ≈ 41** para 0,80. Las cifras t de la tabla de arriba siguen siendo válidas para **una** comparación pareada, que es lo que describen, no para H1. *(Ronda de reconciliación, 2026-11-28: el procedimiento vigente de H1 es el IUT unilateral, con 0,789–0,856 a n = 34 y 0,873–0,912 a n = 41; el 0,695–0,754 de este párrafo es la Alternativa B y queda como historial. Véanse `FINAL_COHERENCE_REVIEW` §9, F4-18 y F4-21.)*

**Corrección del diseño estadístico (R-03).** La versión 1.0 afirmaba que n = 34 conservaba 0,80 de potencia «con Holm-Bonferroni dentro de familia». No es cierto para una familia de seis: con α/6 = 0,0083 y `d_z = 0,5`, la potencia de ese primer contraste con n = 34 es ≈ **0,61**, y harían falta **n ≈ 52** (o 48 para α/4). Además, la tabla anterior subestimaba la potencia en efectos pequeños. *(Las cifras de esta fila son el registro de la fase 2; la fase 3 las sustituyó por t no central y por la simulación de Holm: ver §4.7 y F3-03/F3-04 en `FINAL_COHERENCE_REVIEW`.)* El diseño corregido está en `HYPOTHESIS_MATRIX` §5: **dos comparaciones primarias en secuencia fija a α = 0,05** (H1 y, solo si H1 se rechaza, H2), una familia secundaria H3–H6 con Holm que no se usa para afirmar la tesis, endpoints separados, semillas pareadas y regla de fallo técnico predefinida. n = 34 se conserva como hipótesis de planificación **solo para las primarias**.

### 4.8 Calendario (AUD-11)

Cálculo ascendente en `docs/planning/MVP_AND_ROADMAP.md` §5: 240 h. A 20 h/semana son 12 semanas; a 40 h/semana, 6. Las 6 semanas de la v0.1 solo eran ciertas en jornada completa y sin depuración, lo que contradice el propio plan de desarrollo. Se adopta 12 semanas como cifra de referencia y se prohíbe presentar 6 como equivalente a tiempo parcial.

### 4.9 Fuentes (AUD-28, AUD-29)

El registro se completa con 30 entradas. Cada una declara: identificador, título, autores, año, venue/estado, identificador estable, fecha de consulta, tipo de evidencia, afirmación respaldada, limitaciones y licencia del código cuando aplica.

Lo que **no** se pudo verificar y se declara: los DOI de varias entradas no se comprobaron uno a uno en esta fase; se conserva el identificador arXiv o el venue y se marca `DOI: pendiente`. La búsqueda de patentes (CPC G06N3/04, G06N3/08, G06N5/02, G06N5/022, A63F13/67) **no se ejecutó**. Por tanto: **la novedad no está establecida** y ninguna frase del proyecto puede afirmar primacía.

---

## 5. Qué se eliminó y qué se conservó

### Eliminado del MVP (no de la visión)

| Elemento | Motivo |
|---|---|
| Ensemble de 3–4 predictores | 3× coste sin evidencia de que 3–4 calibren; sustituido por 1 modelo + cuantiles |
| Embeddings de 64-d | 48 tipos y FTS5 disponible; coste sin beneficio demostrable |
| Autoencoder de novedad | La novedad se calcula con distancia a perceptos vistos en el índice; una red para 5.000 perceptos no se justifica |
| Pizarra global de 7 slots | En el MVP el contexto es una lista de entidades visibles + 3 creencias; el cuello de botella se conserva como límite de atención, no como componente |
| Seis niveles de memoria | Tres niveles + dos tablas; los niveles restantes no tienen contenido propio en el MVP |
| Metabolizador aprendido | **Se conserva en el MVP como condición experimental** (A6), pero con knapsack exacto y bandit tabular, no con la maquinaria anterior |
| Planificador con rollouts | El mundo de dos habitaciones no lo requiere; reflejo + recuperación bastan |
| Crecimiento modular | Sin señal antes de 100 h; diferido con criterio pre-registrado |
| Introspección | Sin mecanismos que monitorizar en el MVP; diferida |
| Sueño computacional | Replay en línea; el sueño se prueba en E7 sobre la base ya validada |
| DSL completo | Tabla de habilidades con precondiciones; el DSL se prueba cuando haya composicionalidad que medir |
| EWC | Sin evidencia de olvido en 10 h; ablación posterior |

### Conservado

- La pregunta central y la separación conocimiento/pesos/política de gasto.
- La memoria estructurada con procedencia tipada como mecanismo medible.
- El metabolismo como condición experimental del MVP (A6), con coste físico.
- El replay obligatorio.
- La separación estricta mundo/cerebro y el determinismo.
- La Regla de honestidad: lo programado no cuenta como aprendido.

---

## 6. Limitaciones de esta auditoría

1. No se ejecutó ningún experimento ni se midió ningún recurso. Todo coste es [EST] salvo los cálculos aritméticos marcados [CALC].
2. La revisión bibliográfica sigue siendo no sistemática; el registro es trazable pero no exhaustivo. La búsqueda de patentes no se ejecutó.
3. La auditoría la firma el mismo agente que escribió el diseño original. Es una **revisión interna de consistencia** con checklist explícita, no una revisión por pares ni una auditoría independiente. Los puntos que un revisor externo debería atacar primero están en `docs/DESIGN_REVIEW.md` §7.
4. Los recuentos de parámetros son exactos para las arquitecturas declaradas, pero dependen de que la implementación use exactamente esas dimensiones.
5. Las proyecciones de base de datos usan supuestos de tamaño por episodio no medidos.

---

## 7. Estado de resolución

| Criterio de finalización | Estado | Evidencia |
|---|---|---|
| Hipótesis coherentes | Cumplido en definición; H1 reformulada (R-04) | `HYPOTHESIS_MATRIX.md` §2, charter actualizado |
| Recuento de hallazgos reconciliado por ID | Cumplido | §2 y §3 de este informe |
| Configuración neuronal única en todos los documentos | Cumplido (10.499) | R-02, `RESOURCE_BUDGET` §2.3 |
| Diseño estadístico con familias y potencia real | Cumplido | `HYPOTHESIS_MATRIX` §5 |
| CPU y latencia como restricciones separadas | Cumplido | `ARCHITECTURE` §5.3, `RESOURCE_BUDGET` §4 |
| Criterio de H2 único | Cumplido | R-06 |
| Ciclo de vida físico de la memoria | Cumplido en diseño | `COGNITIVE_SYSTEMS` §3.2.1 |
| Escala de tiempo y calendario unificados | Cumplido | `VIRTUAL_WORLD` §2.2, `MVP_AND_ROADMAP` §3 |
| Bibliografía: autores y DOI de las dos entradas pendientes | Cumplido para SRC-0014/0015; 33 DOI siguen pendientes | `SOURCE_REGISTER` |
| Sin fugas conocidas en el contrato | Cumplido en diseño; pendiente de prueba ejecutada | `ARCHITECTURE.md` §4, E10 |
| Metabolismo con costes medibles y comparación justa | Cumplido en diseño | `ARCHITECTURE.md` §5, `RESOURCE_BUDGET.md` §4 |
| Modelo neuronal con dims y parámetros calculados | Cumplido | `RESOURCE_BUDGET.md` §2 |
| Memoria con ciclo de vida y costes | Cumplido en diseño | `COGNITIVE_SYSTEMS.md` §5, `RESOURCE_BUDGET.md` §5 |
| Crecimiento con criterio defendible o fuera | Cumplido (fuera del MVP, criterio por restricciones) | `COGNITIVE_SYSTEMS.md` §7 |
| Experimentos falsables | Cumplido | `EXPERIMENT_PLAN.md` |
| Registro científico completo y trazable | Cumplido con limitaciones declaradas | `SOURCE_REGISTER.md` |
| MVP con alcance y calendario realistas | Cumplido | `MVP_AND_ROADMAP.md` |
| Sin contradicciones importantes | Cumplido en los documentos canónicos tras la fase 3 | `docs/review/FINAL_COHERENCE_REVIEW.md` |
| Escala temporal derivada de una definición única | Cumplido (fase 3) | `VIRTUAL_WORLD` §2.2; F3-02 |
| Criterio H2 conjunto (capacidad, CPU, latencia, RSS) | Cumplido (fase 3) | `ARCHITECTURE` §5.8; F3-01 |
| Reidentificación perceptiva especificada | Cumplido en diseño (fase 3) | `COGNITIVE_SYSTEMS` §2.3; F3-08 |
| Compactación que libera espacio y hashes separados | Cumplido en diseño (fase 3) | `COGNITIVE_SYSTEMS` §3.2.1; F3-11 |
| Entrenamiento contabilizado y ciclo limitado | Cumplido (fase 3) | `ARCHITECTURE` §5.3, §6; F3-13 y F3-14 |
| MVP y brazos experimentales con correspondencia | Cumplido (fase 3) | `EXPERIMENT_PLAN` §3.3; F3-15 |
| Suma única del calendario | Cumplido (fase 3) | `MVP_AND_ROADMAP` §8; F3-16 |
| Entregables en rutas canónicas | Cumplido | ver `README.md` |
| Checklist completada | Cumplido | `DESIGN_REVIEW_CHECKLIST.md` |
| PR con el paquete | Publicado en borrador | [PR #2](https://github.com/Lean031110/NEMESIS_MCA/pull/2), rama `audit/design-corrections-01` |
