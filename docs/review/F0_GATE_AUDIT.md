# Auditoría de la puerta F0 — preparación de Percepción

**Fecha:** 2026-12-02
**Rama:** `docs/f0-gate-audit` (documento solo; no implementa nada)
**Fuente normativa:** `docs/planning/SEQUENTIAL_MODULE_ROADMAP.md` §3 (PR #9) y los 15 requisitos de la
misión de auditoría.
**Punta auditada del PR #10:** `10458af475c47692ecd37410eec3dd4fe2fb7e9a` (incluye F0.3-I.3). El PR #10
está recibiendo commits de otro frente mientras se escribe esto: las cifras de este documento están
ancladas a ese SHA y no pretenden describir una punta móvil.
**Veredicto:** **F0 NO superada.** Seis requisitos están cubiertos por el laboratorio de Patio, cuatro
están incompletos, dos lo están solo en parte y tres no tienen ninguna evidencia en el repositorio. En
total: **9 de 15 requisitos sin cubrir**.

Este documento no declara validado NÉMESIS ni Percepción. No sustituye la revisión del propietario. No
modifica PR #9 ni PR #10, y no fusiona nada.

---

## 1. Método y regla de evidencia

Se auditó el árbol real de las ramas `docs/modular-architecture-and-agent-workstreams-2026-11-30` (PR #9) y
`research/patio-vision-lab` (PR #10), no sus descripciones. Para cada requisito se ejecutó o se leyó la
prueba que lo sostiene:

- suite del laboratorio ejecutada en esta sesión sobre `10458af`:
  `python3 -m unittest discover -s labs/patio-vision/tests` → **38 pruebas, OK** (29,4 s);
- artefactos de campaña leídos de `labs/patio-vision/results/*` (manifiestos, `README.json`,
  `worker-isolation.json`, `memory-report.json`, `stage-metrics.json`, `frame-metrics.jsonl`);
- código leído: `world.py`, `renderer.py`, `sensor.py`, `baseline.py`, `evaluator.py`, `runner.py`,
  `benchmark.py`, `closure_campaign.py`, `tests/test_lab.py`.

Regla aplicada: **un documento que describe un componente no es un componente que funciona.** Un requisito
solo es `PASS` si existe código y una prueba o un artefacto reproducible que lo demuestre en esta rama.

Estados: `PASS` (cubierto y verificado), `FAIL` (existe algo, pero no cumple el requisito), `BLOCKED` (no
se puede completar sin una decisión o autorización externa), `NOT EVIDENCED` (no hay nada en el
repositorio).

## 2. Matriz de los 15 requisitos

| # | Requisito | Estado | Evidencia exacta | Qué falta | Riesgo de avanzar sin resolverlo |
|---|---|---|---|---|---|
| 1 | Protocolo versionado Mundo ↔ Host ↔ módulo | **FAIL** | `sensor.py:65` valida `patio-vision/0.2`; `validate_observation` comprueba contrato, cámara, tipos y hash. Solo existe el canal **mundo → agente** | No hay Host, ni sobre de acción (`ActionProposal` con `idempotency_key`), ni resultado aceptada/rechazada con motivo, ni versión negociada en ambos sentidos. Las acciones son `dict` directos a `SceneState.step` (`runner.py:34`) | Percepción se ajustaría contra un canal que cambiará al aparecer el Host; los rechazos de acción no quedan registrados |
| 2 | Event queue mínimo | **NOT EVIDENCED** | `runner.py:28` pasa `events=[]`; el mundo devuelve un evento por frame y se escribe `events.jsonl` | No hay cola, bus, orden garantizado, prioridad, backpressure ni cancelación; no hay consumidor | La activación selectiva (DEC-003) no se puede probar; el orden de eventos no es un contrato |
| 3 | Mundo headless pequeño | **PASS** | `runner.py` escribe PPM a disco sin display; campañas de 30 episodios × 100 frames; 38 pruebas en 29,4 s | Nada esencial para F0 | — |
| 4 | Fixtures sintéticos | **PASS** | `SceneState.create(seed)` determinista; `patio-scenario/0.1` versiona variantes; `validate_layout()` sobre 120 combinaciones; `test_visibility_reference_scenes_are_exact` fija escenas de referencia | Falta un conjunto de fixtures **congelado** con nombre y versión para comparaciones entre módulos | Comparaciones futuras podrían usar escenas distintas sin declararlo |
| 5 | Registro JSONL | **PASS (alcance laboratorio)** | `events.jsonl`, `observations.jsonl`, `frame_records.jsonl` y `frame-metrics.jsonl` en `private/` y en `results/` | No hay log único append-only con `event_id`/correlación entre componentes (lo que el Observer necesita) | Reconstruir «por qué se tomó una acción» requerirá unir ficheros por posición, no por identificador |
| 6 | Replay determinista | **FAIL** | `test_replay_images_observations_hashes_are_stable` compara bytes PPM y `observations.jsonl` de dos corridas con la misma semilla | No existe **ejecutor de replay**: no se re-aplica una traza de acciones grabada. `replay_sha256` (`runner.py:43`) es el hash del texto de eventos, no una reproducción verificada | Se llama «replay» a un hash; un cambio de código podría alterar la traza lógica sin que nada lo detecte |
| 7 | Medición de CPU | **PASS** | `time.process_time()` por etapa en `runner.py:25,30`; `cpu_render_seconds`, `cpu_perception_seconds`; `stage-metrics.json` | Nada esencial | — |
| 8 | Medición de RSS/RAM | **PASS (con reserva)** | `resource.ru_maxrss` en `runner.py:45`; `worker-isolation.json`: 30 workers, 30 pids únicos, `warmup_in_worker: true`; `memory-report.json` con mediana y p95; F0.3-I.3 convierte KiB→bytes en Linux, deja bytes en macOS y devuelve `null` si falta `resource` (`test_rss_*`) | `ru_maxrss` es máximo de vida del proceso, no del episodio aislado: la reserva sigue declarada | Comparar RSS entre plataformas sin la reserva declarada daría cifras incomparables |
| 9 | Latencia | **PASS** | p50/p95 de render y percepción por episodio y agregados; `percentiles_basis` declarado; `stage-metrics.json` con 10 etapas | Nada esencial | — |
| 10 | IO y almacenamiento | **FAIL** | Solo se mide `observation_bytes` (`runner.py:49`) y el tamaño de los artefactos | No hay bytes leídos/escritos, ni latencia de IO, ni tamaño de almacén persistente. `grep` de `bytes_written`/`read_bytes` en `results/` no devuelve nada | La jerarquía de memoria de DEC-005 (NVMe vs RAM) no se puede evaluar; un módulo futuro podría «ahorrar RAM» a costa de IO no medido |
| 11 | Pruebas de aislamiento | **FAIL** | Un worker nuevo por episodio (`worker-isolation.json`), 30 pids únicos | El aislamiento es de **medición**, no de módulos. `PATIO_VISION_LAB_PROTOCOL.md` declara que la separación `sensor/`–`private/` **no** es sandbox, y no hay prueba adversaria de que el agente no pueda abrir `private/` | Presentar la separación de directorios como aislamiento sería una afirmación de seguridad falsa |
| 12 | Pruebas de fuga de información | **FAIL (parcial)** | Evidencia existente: `test_contract_has_pixels_but_no_privileged_data` prohíbe `seed`, `truth_hash`, `objects`, `object_id`, `global_x`, `global_y` en el contrato; `test_sensor_rejects_absolute_and_traversal_references` rechaza rutas absolutas y `..`; se validan hash y contrato | **No demostrado:** que el proceso del agente no pueda **abrir** `private/`, leer archivos, usar memoria compartida o inferir por canal lateral. Una prueba de schema no es una prueba de sandbox. Tampoco hay modelo de amenaza, permisos de sistema de archivos ni prueba adversaria desde el lado del agente | Presentar el contrato como aislamiento convertiría una garantía de interfaz en una afirmación de seguridad falsa; una fuga por ruta, tiempo, tamaño u orden pasaría las pruebas actuales |
| 13 | Contrato del artefacto `.nca` | **NOT EVIDENCED** | Solo DEC-004 (`docs/DECISION_LOG.md`) y §9 de `MODULAR_COGNITIVE_ARCHITECTURE.md`, ambos de diseño | No hay esquema, versión de contenedor, campos obligatorios, hashes ni prueba de carga | Sin contrato no se puede congelar la interfaz del primer módulo; el formato se definiría después de implementarlo |
| 14 | Almacén de persistencia externo y versionado | **NOT EVIDENCED** | Descripción conceptual en DEC-005 | No hay esquema, migraciones, integridad ni prueba de reapertura | La memoria episódica (módulo 3) no tendría dónde persistir con garantías |
| 15 | Integración verificable entre componentes de F0 | **FAIL (parcial)** | `runner.py` integra world → renderer → sensor → baseline → evaluator y publica manifiesto con `git_head`, `source_sha256`, hashes de configuración y artefactos (`manifest.json`, `f03-instrumentation-closure/`) | La integración existe **dentro del laboratorio**. No hay integración mundo ↔ host ↔ módulo ↔ almacén, ni verificador que recorra el manifiesto y falle si un hash no cuadra | Un manifiesto que se escribe pero nadie verifica no es procedencia verificable |

**Recuento:** 6 `PASS` (3, 4, 5, 7, 8, 9) · 4 `FAIL` (1, 6, 10, 11) · 2 `FAIL (parcial)` (12, 15) ·
3 `NOT EVIDENCED` (2, 13, 14). Los parciales cuentan en el debe: **9 de 15 no están cubiertos**, y la
categoría «sin cubrir» no es lo mismo que «sin ninguna evidencia»: tres requisitos no tienen evidencia
alguna y dos tienen evidencia parcial que no alcanza el criterio.

El requisito 11 (aislamiento) y el 12 (fuga) tienen criterios distintos a propósito: el 11 evalúa que la
ejecución esté separada y que un módulo no pueda afectar a otro; el 12 evalúa que el canal sensorial no
entregue información privilegiada **y** que el proceso no pueda obtenerla por otra vía. El laboratorio
satisface la primera mitad del 12 y ninguna del 11, y por eso no pueden compartir estado.

### 2.1 La puerta de cuatro frases del roadmap, evaluada aparte

`SEQUENTIAL_MODULE_ROADMAP.md` §3 enuncia la puerta F0 como cuatro condiciones:

| Condición del roadmap | Estado | Motivo |
|---|---|---|
| Dos ejecuciones con la misma semilla y configuración producen la misma traza lógica | **FAIL** | Se demuestra igualdad de bytes del raster y de las observaciones en dos corridas, no la re-ejecución de una traza lógica grabada (requisito 6) |
| Las pruebas de schema pasan | **PASS** | `validate_observation` y las 38 pruebas de la suite del laboratorio, ejecutadas sobre `10458af` |
| El agente de prueba no puede leer estado oculto | **FAIL (parcial)** | El contrato no entrega campos privilegiados y rechaza rutas absolutas y traversal, pero no está demostrado que el proceso no pueda leer `private/` directamente, ni que no haya fuga por temporización, tamaño u orden (requisito 12) |
| Los medidores generan un informe verificable | **PASS (parcial)** | Manifiesto con hashes y procedencia; falta el verificador que recorra el manifiesto y el IO (requisitos 10 y 15) |

Por tanto la puerta F0 **no se declara superada** ni por la lista de 15 entregables ni por su propia
formulación de cuatro condiciones. Lo que el laboratorio de Patio sí demuestra es la mitad visual de F0:
mundo determinista, renderer, sensor con frontera de información, oclusión, evaluador y presupuesto de
render/percepción.

## 3. Unidad mínima de trabajo que falta (F0.4, en tres subunidades)

La unidad que desbloquea el resto sigue siendo pequeña y no es cognitiva, pero **no cabe en una sola
entrega**: F0 exige además el contrato `.nca` y el almacén persistente versionado, que la versión anterior
de este plan omitía. Se divide en tres subunidades secuenciales. La dependencia es real y no una
preferencia de estilo: A define el sobre y el log que B tiene que persistir; B define el artefacto y su
verificación de integridad, que C tiene que probar bajo aislamiento; C no puede demostrar nada sobre
formatos que no existen todavía.

### 3.1 F0.4-A — Host, protocolo y eventos

| Elemento | Contrato mínimo propuesto | Prueba que lo aceptaría | Requisito |
|---|---|---|---|
| Sobre bidireccional versionado | `world-host/0.1`: `Observation` (ya existe como `patio-vision/0.2`) + `ActionProposal{action_id, tick, kind, args, idempotency_key, contract}` + `ActionResult{action_id, status: accepted/rejected/pending, reason, postconditions}`; versión negociada en ambos sentidos | Contrato incompatible, `tick` atrasado o `idempotency_key` repetida se rechazan **con motivo**, y el rechazo queda en el log | 1 |
| Validación e idempotencia de acciones | Toda acción se valida antes de tocar el mundo; una repetición de `idempotency_key` devuelve el resultado anterior, no lo ejecuta dos veces | Reenviar una acción aceptada no cambia el estado; reenviarla tras un rechazo devuelve el mismo rechazo | 1 |
| Cola de eventos determinista | FIFO con orden total por `(tick, seq)`, tamaño máximo y política de desbordamiento declarada | Dos corridas con la misma semilla producen la misma secuencia `(tick, seq, kind)`; desbordar **falla**, no descarta en silencio | 2 |
| Log append-only correlacionado | JSONL con `event_id`, `tick`, `source`, `causation_id` | Todo `ActionResult` se puede rastrear hasta su `ActionProposal` y su observación de origen | 5 |
| Verificador de replay | `replay <run_dir>` re-aplica la traza de acciones grabada y compara traza lógica, hashes de raster y `observations_sha256` | Una mutación deliberada de una acción produce fallo de replay; una corrida intacta reproduce byte a byte | 6 |

### 3.2 F0.4-B — Persistencia y artefacto `.nca`

| Elemento | Contrato mínimo propuesto | Prueba que lo aceptaría | Requisito |
|---|---|---|---|
| Esquema mínimo `.nca` versionado | Cabecera con `nca_version`, `created_at`, `git_head`, `source_sha256`, tipo de contenido y longitud; cuerpo con pesos/configuración **separados** de la memoria persistente | Un archivo sin campo obligatorio, con versión desconocida o con hash que no cuadra se rechaza al abrir | 13 |
| Separación pesos/configuración ↔ memoria persistente | Dos secciones con contrato propio; la memoria no se reescribe al cargar pesos | Cargar pesos no altera el contenido de la sección de memoria (hash antes/después) | 13 |
| Almacén externo versionado | Formato mínimo del almacén (registro + índice), versión de esquema y migración declarada | Reabrir un almacén de la versión anterior lo migra o lo rechaza con motivo, nunca lo corrompe | 14 |
| Integridad y recuperación | Hash por registro y por sección; reapertura que verifica y falla cerrado | Truncar o alterar un byte produce error de integridad explícito, no una lectura parcial silenciosa | 13, 14 |
| Compatibilidad | Pruebas con un artefacto y un almacén de la versión anterior y congelados como fixtures | La suite falla si el formato cambia sin subir la versión | 13, 14 |

### 3.3 F0.4-C — Aislamiento y evidencia

| Elemento | Contrato mínimo propuesto | Prueba que lo aceptaría | Requisito |
|---|---|---|---|
| Modelo de amenaza | Declaración explícita de qué amenaza se bloquea (lectura directa de `private/`, ejecución de código del agente con permisos del host, canal lateral trivial) y qué **no** se cubre (canal lateral fino, ataques al kernel, agente malicioso con acceso al sistema de archivos) | El documento y las pruebas usan la misma lista; una amenaza fuera de alcance se declara, no se omite | 11, 12 |
| Separación de procesos | Mundo, Host y agente en procesos distintos con contrato IPC exacto (mensajes, tamaños, timeout, cierre) | Una prueba adversaria intenta abrir `private/` desde el proceso del agente y **falla**; otra intenta inyectar un mensaje fuera de contrato y se rechaza | 11, 12 |
| Permisos del sistema de archivos | Directorios y permisos declarados por proceso; el agente no tiene lectura sobre `private/` | La prueba comprueba el permiso efectivo, no la intención declarada | 11, 12 |
| Contadores de IO reales | Bytes leídos/escritos y latencia por operación y por etapa | El informe distingue IO de mundo, observación, artefacto y almacén; sin lectura disponible se declara ausente, no cero | 10 |
| Presupuesto de recursos | CPU, RAM, IO y latencia con umbrales por unidad | El informe compara contra el presupuesto y falla si lo excede, con la medición adjunta | 7, 8, 9, 10 |
| Manifiesto verificable | Verificador que recorre el manifiesto y falla si un hash no cuadra | Mutar un artefacto y verificar produce fallo | 15 |
| Reproducibilidad de referencia | Corrida de referencia congelada: replay verificado, hashes, informe de IO y de recursos | Repetir la corrida reproduce los mismos hashes y el mismo veredicto de replay | 6, 15 |

**Sobre el aislamiento, sin adornos.** Directorios separados **no** son aislamiento de seguridad: separan
la *medición* y evitan que el agente reciba el estado oculto por el contrato, que es exactamente lo que ya
demuestra el requisito 12 en su mitad de interfaz. Lo que no demuestran es que el proceso del agente no
pueda abrir `private/`, leer memoria compartida o inferir por temporización, tamaño u orden. Eso requiere
un modelo de amenaza, procesos separados, permisos comprobados y pruebas adversarias; F0.4-C es la unidad
que lo aporta, y hasta que exista el requisito 11 sigue en `FAIL` y el 12 en `FAIL (parcial)`.

### 3.4 Criterios de cierre de F0 (completos)

F0 no se cierra por pasar Host, cola y replay. El cierre exige, para **cada** requisito original, evidencia
verificable o un `NOT APPLICABLE` formal:

1. protocolo bidireccional versionado, con validación, idempotencia y rechazo con motivo;
2. cola de eventos determinista, con orden total y política de desbordamiento;
3. replay de una traza **grabada**, no solo igualdad de bytes entre dos corridas;
4. integridad y verificación del manifiesto por un verificador que falla si algo no cuadra;
5. IO real medido (bytes y latencia por etapa), o ausencia declarada;
6. aislamiento definido en un modelo de amenaza y probado de forma adversaria;
7. contrato `.nca` con esquema, versión, campos obligatorios e integridad;
8. almacén persistente externo con esquema versionado;
9. reapertura y recuperación probadas (incluido el caso de archivo corrupto);
10. reproducibilidad de una corrida de referencia (replay + hashes);
11. evaluación de recursos contra presupuesto (CPU, RAM, IO, latencia);
12. revisión y aprobación del propietario sobre la evidencia anterior.

Un `NOT APPLICABLE` no se decide unilateralmente: se propone con justificación y queda pendiente de la
aprobación del propietario. Eliminar un requisito para que F0 «parezca» superada sería exactamente el
fallo que esta auditoría existe para impedir.

**Estado de estas unidades en esta misión:** diseño y criterios de aceptación, **sin implementación**. La
autorización vigente cubre documentación y el laboratorio aislado; el Host, la cola ejecutable, el almacén,
el runtime y el artefacto `.nca` funcional requieren autorización expresa del propietario.

## 4. Evaluación del laboratorio de Patio (PR #10)

| Aspecto | Hallazgo verificado |
|---|---|
| Fases ejecutadas | F0.1 (geometría, cámara, renderer, sensor, oclusión, Baseline 0, evaluador), F0.2 (composición y análisis de error), F0.3-I (instrumentación por etapas), F0.3-I.1 (cierre de medición), F0.3-I.2 (endurecimiento de benchmark y portabilidad de workers), F0.3-I.3 (campaña de cobertura de calidad, métricas micro y RSS portable) |
| Pruebas | 38 pruebas sobre `10458af`, ejecutadas en esta sesión: **OK** en 29,4 s |
| Campañas | `f0.1-diverse` y `f0.2-diversity`: 30 episodios × 100 frames, semillas 101/211/307/401/503/601, warm-up 10. `f03-instrumentation*`: 30 episodios con workers nuevos. **Todas son corpus de validación con semillas conocidas, no evaluación sellada** (`note` de cada `README.json`) |
| Artefactos y procedencia | `manifest.json` con `git_head`, `source_sha256` de los módulos, cámara, semillas históricas y `artifact_files`; `frame-metrics.jsonl` por frame; `worker-isolation.json`; `memory-report.json`; `instrumentation-overhead.json` |
| Qué es piloto | Los resultados de etapa y de sobrecarga se declaran piloto salvo marca explícita; el piloto 3×5 se conserva como piloto. F0.3-I.3 es una campaña de cobertura de calidad, no una evaluación sellada |
| Limitaciones abiertas | Baseline 0 no clasifica semánticamente, puede fusionar regiones del mismo color, no hace tracking ni ID switches; boxes por celdas aproximadas; `ru_maxrss` dependiente de plataforma (mitigado por la conversión portable, no eliminado); la separación de directorios no es sandbox |
| Nota de coordinación | El PR #10 recibió `10458af` (F0.3-I.3) mientras se ejecutaba esta auditoría. Se auditó esa punta y se re-ejecutó la suite completa; ningún commit de ese PR se modificó desde aquí |
| Partes que no deben entrar en el producto | `labs/patio-vision/` completo, `.research/`, `results/`; nada de esto es núcleo cognitivo ni formato `.nca` |

### 4.1 Autorización

`AGENTS.md` en la rama del PR #10 concede una **excepción limitada a F0.1** (DEC-010, DEC-013) para
geometría, cámara, renderer, sensor, oclusión, baseline clásico, evaluador, pruebas, benchmark e
instrumentación; excluye núcleo cognitivo, memoria, aprendizaje, decisiones, metabolismo, modelos
neuronales, dependencias pagas, infraestructura cloud, workflows, `main` y fusiones.

Los commits posteriores implementan **F0.2 y F0.3**, que no aparecen nombrados en esa excepción. El informe
de misión cita «prompts del propietario» que no están registrados en el repositorio. Por tanto:

- la autorización de F0.1 está registrada y es verificable;
- la de F0.2/F0.3 **no está registrada** en ningún documento de la rama;
- no se ejecutó ni se amplió nada de ese alcance en esta misión; se reporta como hueco de trazabilidad,
  no como falta de calidad del trabajo.

**Qué se conserva y qué se pide.** No se escribe ninguna modificación retroactiva que haga parecer que
F0.2/F0.3 estaban autorizadas desde el principio: eso falsificararía el registro. La evidencia disponible
se deja tal cual y la decisión es del propietario. Los elementos que podrían probar el alcance autorizado
son, por este orden: (i) los prompts del propietario, que **no están en el repositorio** y por tanto no son
verificables desde aquí; (ii) `AGENTS.md` de la rama del PR #10 (excepción F0.1 y DEC-010/DEC-013);
(iii) el registro de decisiones `DECISION_LOG.md`. Si el propietario aporta los prompts, se adjuntan al
registro; si no, el hueco queda declarado.

**Esta misión no autoriza F0.4.** Se preparan contrato, tablas, criterios de aceptación y plan; no se crea
el Host, ni la cola ejecutable, ni el almacén, ni el runtime, ni un artefacto `.nca` funcional. Tampoco se
modifica `AGENTS.md` para ampliar permisos propios.

## 5. Preparación de Percepción (condicionada a F0)

No se propone implementar Percepción: la puerta no está superada. Lo que ya está determinado y lo que falta
para poder congelar su contrato:

| Elemento del contrato de Percepción | Estado | Fuente o pendiente |
|---|---|---|
| Entrada: `patio-vision/0.2` (RGB 96×64, PPM P6, `image_ref` + SHA-256, tick, cámara, procedencia) | **Fijado** | `docs/design/VISUAL_PERCEPTION_CONTRACT.md` |
| Tipos de observación permitidos (píxeles; sin semilla, IDs, clases, coordenadas globales) | **Fijado** | Requisito 12 verificado |
| Límites del campo visual (radio 6, FOV 90°, orientación cardinal, resolución) | **Fijado, parametrizable** | `PATIO_LAB_0_SPEC.md` |
| Reglas de oclusión (`visible`/`partially-occluded`/`occluded`/`out-of-range`, objetivo excluido) | **Fijado en el evaluador, no en el agente** | Las etiquetas no se entregan al agente; Percepción debe inferir |
| Atributos realmente observables | **Pendiente de definir** | Requiere decidir qué es observable sin ground truth (forma, color, tamaño relativo, movimiento) |
| Separación estado del mundo / observación sensorial | **Fijado** | `SceneState` fuera del canal; pruebas de fuga |
| Modelo de estado interno de Percepción | **Pendiente** | Debe declarar memoria de trabajo mínima y versionado |
| Baseline determinista | **Parcial** | Baseline 0 existe, pero es del laboratorio y no del módulo |
| Pruebas de fuga y reproducibilidad | **Parciales** | Existen para el sensor; faltan para el módulo |
| Métricas y presupuesto (CPU/RAM/latencia) | **Parciales** | Hay medidores; faltan umbrales de aceptación del módulo |
| Criterios de aceptación y plan de ablación | **Pendientes** | Deben fijarse antes de ver resultados |

**Tareas previas imprescindibles** (en orden): (1) cerrar F0.4; (2) congelar el sobre de acción y el log
correlacionado; (3) definir «observable» sin ground truth; (4) fijar métricas, umbrales y ablación de
Percepción **antes** de implementarla; (5) aprobación del propietario.

La primera versión debe ser determinista y pequeña, y compararse contra una alternativa más compleja solo
si una carencia medida lo justifica (DEC-009).

## 6. Consecuencia operativa

- La siguiente unidad autorizable es **F0.4**, en el orden A → B → C, y no Percepción.
- El laboratorio de Patio no debe presentarse como F0 completa: cubre la mitad visual y de medición.
- Ningún módulo cognitivo entra en implementación hasta que F0 cierre con los doce criterios de §3.4 y el
  propietario lo apruebe.
- Este documento **no** implementa F0.4, no crea el Host, la cola, el almacén, el runtime ni el artefacto
  `.nca`, y no modifica `AGENTS.md` para ampliar autorizaciones.

## 7. Matriz de preparación para la decisión del propietario

| Unidad | Diseño | Implementación | Pruebas | Autorización |
|---|---|---|---|---|
| F0.4-A — Host, protocolo y eventos | Contrato de sobre, validación, idempotencia, cola y replay definidos en §3.1 | **Pendiente** | Criterios de aceptación definidos, sin escribir | **Pendiente** |
| F0.4-B — Persistencia y artefacto `.nca` | Esquema, separación pesos/memoria, almacén versionado y recuperación definidos en §3.2 | **Pendiente** | Criterios de aceptación definidos, sin escribir | **Pendiente** |
| F0.4-C — Aislamiento y evidencia | Modelo de amenaza, separación de procesos, permisos, IO, manifiesto y presupuesto definidos en §3.3 | **Pendiente** | Criterios de aceptación definidos, sin escribir | **Pendiente** |
| Percepción | Contrato de entrada parcialmente fijado (§5); atributos observables y modelo interno pendientes | **Bloqueada** por F0 | No procede todavía | **Pendiente** |

**Qué está listo para autorizarse:** F0.4-A tiene contrato y criterios suficientes para una autorización de
implementación acotada; F0.4-B y F0.4-C están diseñadas pero dependen de A (B) y de A y B (C), de modo que
conviene autorizarlas en secuencia, no en bloque.

**Qué requiere investigación antes de autorizarse:** qué es «observable» sin ground truth para Percepción,
el modelo de canal lateral que se va a medir y las cifras reales de IO del mundo actual, que nadie ha
medido todavía.

Ninguna de estas unidades está implementada. Este documento no adelanta Percepción ni abre OMEGA-3.3.
