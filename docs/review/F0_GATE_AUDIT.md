# Auditoría de la puerta F0 — preparación de Percepción

**Fecha:** 2026-12-02
**Rama:** `docs/f0-gate-audit` (documento solo; no implementa nada)
**Fuente normativa:** `docs/planning/SEQUENTIAL_MODULE_ROADMAP.md` §3 (PR #9) y los 15 requisitos de la
misión de auditoría.
**Punta auditada del PR #10:** `10458af475c47692ecd37410eec3dd4fe2fb7e9a` (incluye F0.3-I.3). El PR #10
está recibiendo commits de otro frente mientras se escribe esto: las cifras de este documento están
ancladas a ese SHA y no pretenden describir una punta móvil.
**Veredicto:** **F0 NO superada.** Siete requisitos están cubiertos por el laboratorio de Patio, cuatro
están incompletos y cuatro no tienen ninguna evidencia en el repositorio.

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
| 12 | Pruebas de fuga de información | **PASS** | `test_contract_has_pixels_but_no_privileged_data` prohíbe `seed`, `truth_hash`, `objects`, `object_id`, `global_x`, `global_y`; `test_sensor_rejects_absolute_and_traversal_references`; validación de hash y contrato | No cubre fugas por canal lateral (tiempo, orden de eventos, tamaño) | Una fuga de temporización pasaría las pruebas actuales |
| 13 | Contrato del artefacto `.nca` | **NOT EVIDENCED** | Solo DEC-004 (`docs/DECISION_LOG.md`) y §9 de `MODULAR_COGNITIVE_ARCHITECTURE.md`, ambos de diseño | No hay esquema, versión de contenedor, campos obligatorios, hashes ni prueba de carga | Sin contrato no se puede congelar la interfaz del primer módulo; el formato se definiría después de implementarlo |
| 14 | Almacén de persistencia externo y versionado | **NOT EVIDENCED** | Descripción conceptual en DEC-005 | No hay esquema, migraciones, integridad ni prueba de reapertura | La memoria episódica (módulo 3) no tendría dónde persistir con garantías |
| 15 | Integración verificable entre componentes de F0 | **FAIL (parcial)** | `runner.py` integra world → renderer → sensor → baseline → evaluator y publica manifiesto con `git_head`, `source_sha256`, hashes de configuración y artefactos (`manifest.json`, `f03-instrumentation-closure/`) | La integración existe **dentro del laboratorio**. No hay integración mundo ↔ host ↔ módulo ↔ almacén, ni verificador que recorra el manifiesto y falle si un hash no cuadra | Un manifiesto que se escribe pero nadie verifica no es procedencia verificable |

**Recuento:** 7 `PASS` · 4 `FAIL` (1, 6, 10, 11) · 1 `FAIL (parcial)` (15) · 3 `NOT EVIDENCED` (2, 13, 14).
Los 15 requisitos incluyen el parcial en el debe: **9 de 15 no están cubiertos**.

### 2.1 La puerta de cuatro frases del roadmap, evaluada aparte

`SEQUENTIAL_MODULE_ROADMAP.md` §3 enuncia la puerta F0 como cuatro condiciones:

| Condición del roadmap | Estado | Motivo |
|---|---|---|
| Dos ejecuciones con la misma semilla y configuración producen la misma traza lógica | **FAIL** | Se demuestra igualdad de bytes del raster y de las observaciones en dos corridas, no la re-ejecución de una traza lógica grabada (requisito 6) |
| Las pruebas de schema pasan | **PASS** | `validate_observation` y las 24 pruebas |
| El agente de prueba no puede leer estado oculto | **PASS** | Requisito 12, con la limitación de canal lateral |
| Los medidores generan un informe verificable | **PASS (parcial)** | Manifiesto con hashes y procedencia; falta el verificador que recorra el manifiesto y el IO (requisitos 10 y 15) |

Por tanto la puerta F0 **no se declara superada** ni por la lista de 15 entregables ni por su propia
formulación de cuatro condiciones. Lo que el laboratorio de Patio sí demuestra es la mitad visual de F0:
mundo determinista, renderer, sensor con frontera de información, oclusión, evaluador y presupuesto de
render/percepción.

## 3. Unidad mínima de trabajo que falta (F0.4)

La unidad que desbloquea el resto es pequeña y no es cognitiva: **bucle Host + cola de eventos + verificador
de replay**, sobre el mundo de Patio que ya existe.

| Elemento | Contrato mínimo propuesto | Prueba que lo aceptaría |
|---|---|---|
| Sobre bidireccional versionado | `world-host/0.1`: `Observation` (ya existe como `patio-vision/0.2`) + `ActionProposal{action_id, tick, kind, args, idempotency_key, contract}` + `ActionResult{action_id, status: accepted/rejected/pending, reason, postconditions}` | Un `ActionProposal` con contrato incompatible, `tick` atrasado o `idempotency_key` repetida se rechaza con motivo; el rechazo queda en el log |
| Cola de eventos | FIFO determinista, orden total por `(tick, seq)`, tamaño máximo y política al desbordar declarada | Dos corridas con la misma semilla producen la misma secuencia `(tick, seq, kind)`; desbordar falla en vez de descartar en silencio |
| Log append-only correlacionado | JSONL con `event_id`, `tick`, `source`, `causation_id` | Todo `ActionResult` se puede rastrear hasta su `ActionProposal` y su observación de origen |
| Verificador de replay | `replay <run_dir>` re-aplica la traza de acciones y compara: traza lógica, hashes de raster y `observations_sha256` | Una mutación deliberada de una acción produce un fallo de replay; una corrida intacta reproduce byte a byte |
| Contadores de IO | bytes leídos/escritos y latencia por operación, por etapa | El informe distingue IO de mundo, de observación y de artefactos; sin lectura disponible se declara ausente, no cero |
| Aislamiento y fuga adversarios | prueba que intenta abrir `private/` desde el lado del agente y prueba de temporización básica | La prueba falla si el agente consigue el dato; la fuga por tiempo se mide y se declara |

**Criterio de cierre de F0.4:** los 15 requisitos en `PASS` o `NOT APPLICABLE` justificado, con los
artefactos de una corrida de referencia (manifiesto, hashes, replay verificado, informe de IO) y revisión
del propietario. Nada de esto se implementa en esta misión: la autorización vigente cubre documentación y
el laboratorio aislado, no el Host.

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

- La siguiente unidad autorizable es **F0.4**, no Percepción.
- El laboratorio de Patio no debe presentarse como F0 completa: cubre la mitad visual y de medición.
- Ningún módulo cognitivo entra en implementación hasta que F0.4 cierre y el propietario lo apruebe.
