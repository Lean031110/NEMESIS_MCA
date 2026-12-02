# Registro de trabajo de OMEGA-3

Este archivo es el registro **versionado** de los hitos de la auditoría OMEGA-3 sobre la rama
`fix/omega3-statistical-audit` (PR #8). Existe para que una tarea no se repita por olvido y para que
cada afirmación tenga fecha, SHA y evidencia ejecutada. Se actualiza al cerrar cada hito, no antes.

Reglas de lectura:

- **Un hito termina cuando su criterio de aceptación está verificado con una ejecución**, no cuando el
  código compila. Un pendiente no pasa a superado por existir un workflow.
- **Los bloqueos externos se nombran.** Lo que depende de datos que no existen se queda bloqueado y se
  dice; no se rellena con cifras plausibles.
- Los enlaces a Actions apuntan a ejecuciones reales de este repositorio; los SHA son los del commit que
  las produjo.
- Este registro **no** declara OMEGA-3 cerrado ni NÉMESIS validado.

| Hito | Alcance | Estado | Commit de cierre |
|---|---|---|---|
| 1 | Contrato del motor, comparador, manifiesto y laboratorio de medición en CI | **cerrado** | `a7beb92` |
| 2 | D-26 y reconciliación científica (F-B primaria, elegibilidad basal, estimando) | **cerrado** | `65ee82b` |
| 3 | Re-derivación independiente de las trazas **completas** de mínimos | **cerrado** | ver §3 |
| 4 | Protocolo de datos reales (pilotaje prospectivo) y de medición en Android | **cerrado** (protocolos y herramientas; los datos siguen bloqueados) | ver §4 |
| 5 | Revisión integral y preparación de integración | **cerrado** (verificación; sin fusiones) | `fix/omega3-statistical-audit` @ §5 |
| 6 | Instrumentación Android: captura concurrente, CPU, latencias, energía, pruebas | **cerrado** (instrumento corregido; sin teléfono) | `555a289` |
| 7 | H2 y Alternativa B: reconstrucción y reproducción independientes | **cerrado** (REF-H2-RULE, REF-H1-ALT-B, REF-H1-MIN-RES) | `aaafb73` |
| 8 | Validez de la inferencia de la traza y coherencia de shards | **cerrado** | `aaafb73` |
| 9 | Reconciliación documental y pruebas Android en CI | **cerrado** | `55beedf` |

---

## 1. Hito 1 — Endurecimiento del contrato, del comparador, del manifiesto y del laboratorio de medición

**Problema.** El contrato del motor admitía conversiones silenciosas y campos sobrescribibles; el
comparador afirmaba comparar versiones exactas comprobando solo mayor y menor; el manifiesto hasheaba 16
de 31 bloques sin declararlo; y el laboratorio de CI recogía `/usr/bin/time -v` pero no lo convertía en
métricas estructuradas, hasta el punto de que un fallo de extracción podía pasar inadvertido. La primera
ejecución real con el recolector nuevo falló, y ese fallo era real, no de infraestructura.

**Archivos afectados.** `tools/statistical-audit/omega_sim.py`, `verify_manifest.py`, `make_manifest.py`,
`compare_runs.py`, `check_documents.py`, `collect_metrics.py`, `tests/test_*.py`,
`.github/workflows/statistical-audit-{fast,full,benchmark}.yml`.

**SHA inicial.** `a31c26c638b21860b3ef0847be03914b10e7e5ae`.

**Cambios realizados (commits).**

| Commit | Cambio |
|---|---|
| `9f4a103` | Las mediciones dejan de vivir en `env` del job (`runner` no existe ahí) y pasan a `ci-artifacts/measurements`, porque `upload-artifact` prohíbe rutas con `..` |
| `d908b2b` | Ruta interna de los artefactos dentro del workspace, sin `..` |
| `61b91b8` | El detector de BLAS recorre el árbol de NumPy 2 (antes no encontraba `openblas64_`), `cgroup` con límite `max` se declara `unlimited` en vez de fallar, y las ausencias obligatorias emiten anotación `::error::` legible sin permisos de administrador |
| `a7beb92` | Etiqueta real de los fallos de página (`Minor (reclaiming a frame) page faults`), comparación de etiquetas por núcleo y no por texto exacto, y pruebas herméticas del recolector |

**Decisiones registradas.** Los campos cuya ausencia **es** la medición (`runner_image`,
`memory_limit_bytes`) se registran con su razón en `unavailable_environment_fields` en lugar de
inventarse; los campos obligatorios de verdad (tiempos, RSS, versión de las bibliotecas, `pip freeze`)
siguen haciendo fallar el job. Una etiqueta de `time -v` se compara por su núcleo entre paréntesis, no
por su texto completo, porque la redacción cambia entre versiones de GNU time.

**Pruebas ejecutadas y resultado.** `python -m unittest discover -s tests` → 207 pruebas OK (25 del
recolector); `check_documents.py` → 31 filas / 68 valores, 0 discrepancias; `verify_manifest.py` → 9/9;
`compare_runs.py` con `--tol 1e-9` sobre las dos ejecuciones del runner.

**Ejecuciones de GitHub (SHA `a7beb92`).**

| Ejecución | Workflow | Evento | Resultado |
|---|---|---|---|
| [`46511162708`](https://github.com/Lean031110/NEMESIS_MCA/actions/runs/46511162708) | full | push | **éxito** (`reproduce (a)`, `reproduce (b)`, `compare`, subida de artefactos en todos los jobs) |
| [`46511172584`](https://github.com/Lean031110/NEMESIS_MCA/actions/runs/46511172584) | full | pull_request | **éxito** |
| [`46511162736`](https://github.com/Lean031110/NEMESIS_MCA/actions/runs/46511162736) | fast | push | **éxito** (artefacto de mediciones subido) |

Ejecuciones en rojo que se corrigieron en este hito: `46509926168` y `46509926089` (fallo por la
etiqueta de fallos de página). Se conservan como registro de que el fallo era del laboratorio.

**Mediciones obtenidas.** En cada job de reproducción: `metrics.json`, `metrics.csv`,
`environment.json`, `time.txt` y resumen de paso con tiempo de pared, CPU de usuario y de sistema, % de
CPU, RSS máximo, fallos de página, cambios de contexto voluntarios e involuntarios, versiones exactas de
CPython/NumPy/SciPy, `pip freeze`, configuración BLAS e hilos. La diferencia máxima entre los dos
runners en los estadísticos fue de 4,77·10⁻¹⁵ con recuentos exactos.

**Artefactos.** `statistical-audit-measurements-<sha>-<run>` y los resultados `omega2_results.json` de
cada job, con retención explícita; nombres estables y SHA de origen en el nombre.

**Criterio de aceptación.** Dos ejecuciones completas verdes con artefactos verificables → **cumplido**
(`46511162708`, `46511172584`). Sin conversiones silenciosas ni campos sobrescribibles → **cumplido**
(pruebas negativas en `tests/`, incluidas `cell()` con tipos inválidos, colisión de `extra`, `wilson()`
fuera de `0 ≤ k ≤ n` y bloque alterado). Manifiesto sin cobertura ambigua → **cumplido** (31 bloques,
`EXCLUDED_BLOCKS` vacío y declarado).

**Pendiente en este hito.** La lectura de logs de Actions sigue requiriendo permisos de administrador
(`GET /actions/jobs/{id}/logs` → `403 Must have admin rights`), de modo que la evidencia se comprobó por
la API pública de check-runs, el HTML de la ejecución y los artefactos, no por el log crudo.

---

## 2. Hito 2 — D-26 y reconciliación científica

**Problema.** `OMEGA2_STATISTICAL_VALIDITY` §8 dejaba tres reclamaciones fijas (F-A, F-B, F-C) y
ninguna adoptada: el selector `S(0) ≥ 20` podía leerse como una rama que cambiaba la hipótesis, F-A y
F-C podían presentarse como rescate de una H1 fallida y las cifras de potencia de las tres formulaciones
convivían como si fueran intercambiables.

**Cambios realizados.** Se registra **DEC-024 (D-26)** en `docs/DECISION_LOG.md` y se reconcilian
`docs/experiments/HYPOTHESIS_MATRIX.md` (§2.3, §2.4, §5.12, §5.13, con la sección del selector marcada
como histórica), `docs/experiments/EXPERIMENT_PLAN.md`, `docs/review/OMEGA2_STATISTICAL_VALIDITY.md`
(§8, §11.7, §12), `docs/review/OMEGA3_REPRODUCIBILITY.md` (§I, §J), `docs/review/CLOSURE_REPORT.md` y
los dos `README` del motor.

**Decisiones registradas (D-26).**

1. H1 primaria **F-B**: `E[CR] > 0,30 AND E[VD] > 10`, nula como unión, IUT unilateral con α = 0,05
   **por componente** (sin dividir α), cotas inferiores del 95 % publicadas.
2. El selector **no decide**: `S(0) ≥ 20` es elegibilidad basal fijada antes de la campaña; los casos
   que no la cumplen se registran, se identifican antes del análisis confirmatorio, quedan fuera de la
   población elegible y su **tasa de exclusión se publica** con la conclusión.
3. F-A y F-C son **secundarias** de sensibilidad; no sustituyen a F-B ni rescatan una H1 fallida.
4. `n = 41` sigue como referencia de diseño; no se rebaja a 33/34 con las simulaciones ideales, y no se
   presenta como garantía de potencia real.
5. `E[CR]` (media de razones individuales) es el estimando primario; Fieller no es necesario para la
   primaria y, si se implementa para la razón de medias, es secundario y con intervalos no acotados
   tratados explícitamente.
6. `normal_ratio` sigue siendo el modelo de planificación y **no** demuestra normalidad de `CR`:
   `REF-DIST-CR` permanece pendiente y no se inventan `SD_CR`, `SD_VD`, `ΔS`, `S(0)` ni correlaciones.

**Pruebas ejecutadas.** `check_documents.py` sobre el JSON registrado (0 discrepancias, incluidas las
secciones de `HYPOTHESIS_MATRIX` que citan las potencias de las tres formulaciones) y `grep` de
contradicciones sobre el corpus: toda mención a «qué reclamación es primaria» está ahora marcada como
resuelta o como histórica, y la única lista de pendientes que sigue nombrando `REF-ENGINE-MIN` se corrige
en el Hito 3.

**Criterio de aceptación.** Ninguna contradicción entre H1, F-B, el selector, la elegibilidad y el
estimando → **cumplido**; el procedimiento vigente y la decisión dicen lo mismo en los siete documentos.

---

## 3. Hito 3 — Re-derivación independiente de las trazas completas

**Problema.** `reference_checks/engine_min.py` reproducía una ventana de cinco tamaños alrededor de cada
mínimo publicado. Eso no demuestra el mínimo global: la traza del motor no tenía segunda implementación y
los recuentos eran del motor auditado, de modo que `REF-ENGINE-MIN` no podía declararse superado.

**Archivos afectados.** `reference_checks/engine_min.py` (reescrito), `reference_checks/checks.py`
(fichas `REF-ENGINE-MIN` y `REF-ENGINE-MIN-1`), `reference_checks/test_reference_checks.py`,
`reference_checks/engine_min_trace.json` (evidencia nueva), `reference_checks/ENGINE_MIN_TRACE.md`
(informe generado), `.github/workflows/statistical-audit-trace.yml` (nuevo), `reference_checks/README.md`,
`docs/review/OMEGA3_REPRODUCIBILITY.md` §E, `docs/DECISION_LOG.md` (actualización de DEC-023 §5) y
`docs/review/OMEGA2_STATISTICAL_VALIDITY.md` §8.

**Cambios realizados.**

1. **Búsquedas descubiertas, no codificadas.** `discover_searches()` recorre los resultados registrados y
   devuelve cada búsqueda de mínimos con su formulación, su correlación, su intervalo `n_lo .. n_hi` y sus
   parámetros. Una búsqueda nueva aparece sin tocar el módulo (hay prueba de ello con un bloque inventado).
2. **Traza completa.** `trace --shard i/N` re-simula **todos** los enteros de cada intervalo, sin huecos
   (1 105 tamaños: 233 + 233 + 213 + 213 + 213 en cinco búsquedas), y `merge` fusiona los shards
   comprobando que no se solapan ni dejan hueco.
3. **Independencia mantenida.** No se importa `omega_sim.py` ni se copia su implementación: el modelo se
   re-deriva de los documentos, el par correlacionado se genera con un factor de Cholesky propio, la
   varianza se calcula en dos pasadas, la cola t se obtiene por la función beta incompleta y cada tamaño
   usa su propia `SeedSequence`.
4. **Regla de comparación declarada antes de ver el resultado**, en `COMPARISON_RULE`: cada tamaño del
   motor dentro de 4 errores estándar de Monte Carlo combinados; mínimos puntuales a ≤ 1 tamaño; mínimos
   de Wilson a ≤ 2 tamaños **al mismo número de réplicas**.
5. **Incertidumbre declarada, no redondeada.** `power_resolved()` duplica las réplicas de un tamaño
   (20 000 → 160 000) mientras su intervalo de Wilson contenga el objetivo. Si lo sigue conteniendo, el
   tamaño se publica como **no resuelto**; no se convierte en un entero exacto.
6. **Dos mínimos separados.** Se publican el mínimo **puntual** (primer `n` cuyo estimador alcanza 0,80)
   y el mínimo de **Wilson** (primer `n` cuya cota inferior alcanza 0,80), comparado este último a
   igualdad de réplicas y con su valor resuelto aparte.
7. **Workflow propio y separado del de corrección científica.** `statistical-audit-trace.yml` reparte la
   traza en ocho jobs, descarga los shards, verifica la cobertura contra la traza comprometida, compara
   con los resultados registrados y sube la traza fusionada y el informe como artefactos.

**Decisiones registradas.** `REF-ENGINE-MIN` pasa de `PENDIENTE` a **superado** con esta evidencia y
`REF-ENGINE-MIN-1` se mantiene como la comprobación de los mínimos publicados sobre la misma traza; la
única comprobación pendiente del laboratorio queda siendo `REF-DIST-CR`, que necesita datos del sistema
real. Se documenta un hallazgo que la ventana anterior no podía ver: **el mínimo de Wilson no es estable
frente al número de réplicas** (F-A: 129 con 20 000 frente a 127 con réplicas aumentadas; F-C: 128 frente
a 126), de modo que un «mínimo de Wilson» sin declarar la precisión no es un número bien definido.

**Mediciones (traza local, semillas 20261130, base 20 000 réplicas).**

| Búsqueda | ρ | Tamaños | Mínimo puntual motor → independiente | Wilson motor → independiente (base / resuelto) | No resueltos | Peor desacuerdo |
|---|---:|---:|---:|---:|---|---:|
| `fb_minn/rho0.0` | 0,0 | 233 (28..260) | 35 → 35 | 36 → 36 / 36 | 35 | 1,89 EE |
| `fb_minn/rho0.5` | 0,5 | 233 (28..260) | 33 → 34 | 34 → 34 / 34 | 33 | 1,91 EE |
| `minn/F_A_abs_vd` | 0,5 | 213 (28..240) | 125 → 126 | 129 → 129 / 127 | 126 | 2,84 EE |
| `minn/F_B_rel_vd` | 0,5 | 213 (28..240) | 33 → 34 | 34 → 34 / 34 | 33 | 1,91 EE |
| `minn/F_C_all3` | 0,5 | 213 (28..240) | 125 → 126 | 129 → 128 / 126 | — | 2,69 EE |

Conclusión medida: **0 problemas** según la regla declarada. El mínimo puntual se reproduce dentro de un
tamaño en las cinco búsquedas; el cruce **no** está resuelto a un entero en cuatro tamaños y así se
publica.

**Reproducción en CI.** La traza se regeneró desde cero en ocho jobs independientes y se fusionó en un
noveno ([`46513597068`](https://github.com/Lean031110/NEMESIS_MCA/actions/runs/46513597068), workflow
`statistical-audit-trace`, push, SHA `65ee82bdc812fe6a6c217b7f95f1abd61b4f976e`, **éxito**):
shards 0..7 entre 38 s y 56 s cada uno, `merge and report the whole trace` en 29 s. La primera ejecución
([`46513211513`](https://github.com/Lean031110/NEMESIS_MCA/actions/runs/46513211513)) falló con los ocho
shards en verde: `download-artifact` descomprime cada artefacto en su propio directorio, de modo que el
glob de fusión no encontraba ningún shard. Se corrigió con `merge-multiple: true`, que es el defecto
que el fallo exponía, no un parche al síntoma; la ejecución en rojo se conserva como registro.

**Artefactos.** `tools/statistical-audit/reference_checks/engine_min_trace.json` (355 647 bytes,
comprometido en Git), `reference_checks/ENGINE_MIN_TRACE.md` (informe legible) y, en cada ejecución del
workflow, los artefactos `engine-min-trace-shard-<i>-<sha>-<run>` (ocho, ~6 KB comprimidos cada uno) y
`engine-min-trace-<sha>-<run>` (46 942 bytes comprimidos, con la traza fusionada y el informe), con
retención de 90 días hasta el 2027-02-28. El job de fusión verifica con `engine_min.py coverage` que la
traza fusionada cubre **exactamente** los tamaños de la traza comprometida antes de comparar, así que un
shard que no llegue no produce un hueco silencioso.

**Criterio de aceptación.** Toda la traza re-simulada, sin tamaños omitidos, con cruces e incertidumbres
documentados y evidencia conservada → **cumplido**; `REF-ENGINE-MIN` solo cambia a superado con esa
evidencia → **cumplido** (la comprobación lee la traza comprometida y falla si falta un tamaño).

**Bloqueos y límites.** La traza valida el **modelo de planificación**, no el sistema real: no mide
`SD_CR`, `SD_VD`, `ΔS`, `S(0)` ni la normalidad de `CR`. Que dos implementaciones coincidan dentro del
error de Monte Carlo no es una demostración exacta, y el registro no la presenta como tal.

---

## 4. Hito 4 — Protocolo de datos reales y de medición en Android

**Problema.** No existía ningún procedimiento para obtener del sistema real las cantidades que hoy son
supuestos (`SD_CR`, `SD_VD`, `ΔS`, `S(0)`, `ρ_c`, distribución de `CR`), ni para medir en un teléfono
sin confundir el teléfono con el runner. Sin ese procedimiento, `REF-DIST-CR` no tenía ni siquiera una
forma de cerrarse, y cualquier cifra de «rendimiento en móvil» sería una impresión.

**Cambios realizados.**

| Archivo | Contenido |
|---|---|
| `docs/experiments/REAL_DATA_PROTOCOL.md` | definiciones operativas de `S`, `S(0)`, `S(100)`, `CR`, `VD`, `ΔS`, `ρ_c`; unidad de observación independiente (la semilla); elegibilidad basal D-26 registrada antes de leer `S(100)`; cómo se mide `S(0)` cinco veces con error de medición publicado; cómo se deciden `n` del piloto **por precisión** y antes de ver resultados; qué se hace si `CR` no es normal (gráficos, Shapiro-Wilk/Anderson-Darling, colas, bootstrap y sensibilidad, con decisión declarada por adelantado); formato de registro y criterios de aceptación para cerrar `REF-DIST-CR` |
| `docs/experiments/ANDROID_MEASUREMENT_PROTOCOL.md` | qué se mide y con qué (PSS/RSS, CPU por núcleo, p50/p95/p99, arranque, tiempo por tarea, sostenido y throttling, temperatura, energía por operación, batería), Perfetto y `android.power` con `collect_power_rails`, Android Power Profiler como inspección visual, PowerStats HAL y comprobación de ODPM; alternativas declaradas cuando no hay raíles; formato del directorio de medida; procedimiento por objetivo; criterios de aceptación y de rechazo; seguridad de ADB en un repositorio público |
| `tools/device_measure/capture.py` | captura: identidad y capacidades, térmicas, muestreo periódico, traza cruda y `run.json`; `adb` falla en voz alta, nunca con `\|\| true` |
| `tools/device_measure/analyze.py` | derivación de `metrics.json`: cuantiles por interpolación lineal (sin depender del numpy del analista), PSS/RSS, CPU por núcleo, térmicas, energía por raíl; cada magnitud con método, ventana y `available`/`reason` |
| `tools/device_measure/config.pbtx` | configuración de Perfetto versionada (`sched`, frecuencias, `atrace`, `android.power` con raíles y contadores de batería, `sys_stats`, `process_stats`, log) |
| `tools/device_measure/test_analyze.py` | 19 pruebas con datos sintéticos: cuantiles, `dumpsys meminfo`, `/proc/stat` (incluido el error de sumar la línea agregada a las de núcleo), térmicas en mili-grados y grados, energía acumulada, contador que retrocede, <100 operaciones sin percentiles, ausencia de ODPM declarada |
| `tools/device_measure/README.md` | uso y reglas que el código hace cumplir |

**Mediciones.** Ninguna: no hay producto que medir y este hito entrega el instrumento, no el resultado.
El código no fabrica cifras: sin ODPM la energía es `null` con su razón, y con menos de 100 operaciones
no se publica ningún percentil.

**Pruebas ejecutadas.** `python -m unittest discover -s tools/device_measure -t tools/device_measure
-p "test_*.py"` → **19 pruebas OK**; `check_documents.py` → 0 discrepancias y los dos documentos nuevos
declarados fuera de alcance con su razón (no contienen cifras de ninguna ejecución); las 207 pruebas
internas siguen OK.

**Criterio de aceptación.** Protocolos reproducibles con scripts de captura, formato de datos,
procedimiento y criterios → **cumplido**. Datos reales de `CR`/`VD`/`S(0)` → **sigue bloqueado por datos
externos**: no existe campaña ejecutada y `REF-DIST-CR` permanece `PENDIENTE`. Ninguna tabla se rellenó
con parámetros inventados.

**Lo que este hito no hace.** No implementa NÉMESIS, no mide ningún teléfono y no convierte el modelo de
planificación en una medición.

## 5. Hito 5 — Revisión integral y preparación de integración

**Problema.** Antes de proponer la integración había que comprobar el estado real del PR, el alcance de
sus cambios, las dependencias, los workflows y las demás ramas abiertas, sin fusionar ninguna.

**Estado verificado el 2026-11-30 (consulta a la API de GitHub, no a la memoria).**

| Elemento | Estado |
|---|---|
| PR #8 | **abierto, borrador, no fusionado**; base `audit/design-corrections-01` @ `4f0a9c9b1c01a29adec70678f31a19bf8fc6456d`; cabeza `fix/omega3-statistical-audit` @ `a26fa7a278258236fa9729a1ea240cb2285ed669`; 35 commits, 42 archivos, +41 216 / −4 952 |
| Divergencia | la rama está **35 commits por delante y 0 por detrás** de su base; la base está **23 por delante y 0 por detrás** de `main` (`863cfcd60050ced1114f23b915f0c186bd906a14`). **No hay conflicto con la base** |
| Alcance de #8 | solo `tools/statistical-audit/`, `tools/device_measure/`, `docs/` y los cuatro workflows `statistical-audit-*`: **ningún cambio de producto ni de infraestructura ajena** |
| Otros PR abiertos | #2 (`main` ← `audit/design-corrections-01`, 28 archivos), #3 (habilidad de auditoría), #4 (licencia PolyForm Strict), #5 (laboratorio de identidad), #6 (director de simulación de vida), #9 (arquitectura modular). Todos en borrador |
| Riesgo de conflicto real | #8, #6 y #9 tocan `docs/DECISION_LOG.md` y #8, #6 y #9 tocan `README.md`/`dossiers comunes`; #8 y #2 tocan los mismos dos workflows. La secuencia sin conflictos es **#8 → base → #2**, y después #6, #3, #5, #9 con rebase sobre `main` actualizado. No se ha fusionado nada |
| Licencia | **no existe `LICENSE` en la raíz** del repositorio: el uso de los documentos y del código no está licenciado. El PR #4 propone PolyForm Strict y no está fusionado. Es un hueco real de un repositorio público, y su resolución es decisión del propietario |
| Dependencias | `numpy==2.5.5`, `scipy==1.18.1` fijadas; CPython 3.12.3 fijado en los cuatro workflows; ninguna dependencia fuera de esas. El código de medición Android usa solo la biblioteca estándar y `adb`; `perfetto` es opcional y su ausencia se declara |
| Workflows | cuatro (`fast`, `full`, `benchmark`, `trace`), todos con `permissions: contents: read`, **sin secretos**, sin runners self-hosted, y las cuatro acciones fijadas por SHA completo con la versión legible en comentario: `checkout` v7 `3d3c42e5…`, `setup-python` v7 `6d4fd22b…`, `upload-artifact` v7 `cf430e03…`, `download-artifact` v8 `9000827c…`. El benchmark es solo `workflow_dispatch`; el de traza es `workflow_dispatch` más push a las dos ramas de auditoría |

> **Actualización 2026-12-01.** La captura de estado de esta sección (cabeza `d0bfda4`, 36 commits,
  `mergeable: clean`) quedó sustituida por los hitos 6–9, que añadieron trabajo sobre la misma rama; se
  conserva como registro histórico. La verificación vigente es la de §10.

**Cambios realizados.** Ninguno de producto: este hito es verificación. La revisión se limita a
constatar el estado y a documentar el orden de integración; no se fusiona, no se hace force-push y no se
toca `main`.

**Pruebas ejecutadas.** Consulta a la API de GitHub de PR, archivos, ramas, comparaciones y
check-runs; parseo YAML de los cuatro workflows; inventario de acciones y permisos; `check_documents.py`
y las 207 + 25 + 19 pruebas del laboratorio y del capturador. Los checks de la cabeza final se verifican
antes de informar el cierre, y sus enlaces quedan en el comentario de cierre del PR #8 (no en este
archivo, para que el registro no provoque una ejecución nueva por cada enlace añadido).

**Criterio de aceptación.** PR #8 verificado, dependencias y workflows revisados, estado de las demás
ramas informado y **ningún conflicto real silenciado** → **cumplido**, con dos conclusiones que el
propietario debe conocer: (a) falta `LICENSE` y el PR #4 es el que lo propone; (b) #6 y #9 comparten
`DECISION_LOG.md` con #8, de modo que el orden de merge importa.

**Lo que este hito no hace.** No fusiona, no aprueba, no elige licencia y no declara OMEGA-3 cerrado:
la validación independiente de H2 y de la alternativa B, y todos los datos reales, siguen pendientes.

---

## 6. Hito 6 — instrumentación Android corregida

**Problema.** El capturador ejecutaba la carga con `subprocess.run` y **después** tomaba las muestras: la
memoria, la temperatura y `/proc/stat` describían un periodo inactivo. El analizador buscaba `op_ms`, un
campo que el capturador nunca producía, de modo que las latencias no podían existir; la energía se
calculaba con el mínimo y el máximo de los contadores de **toda** la traza; y un `dumpsys` sin RSS se
convertía en `0 kB`.

**Cambios.**

| Archivo | Cambio |
|---|---|
| `tools/device_measure/capture.py` | carga lanzada sin bloquear con `Popen` y muestreo **mientras** corre; reloj monotónico y anclas de pared; `--duration` como máximo que interrumpe y **rechaza** (`timeout: true`); código de salida ≠ 0 rechaza con motivo; `CLK_TCK` leído del dispositivo; `pidof <pkg>` + `/proc/<pid>/stat` para CPU del proceso; traza iniciada exigiendo que no hubiera otra y detenida con `kill -INT <pid>` (nunca `pkill`); espera a que el archivo deje de crecer, extracción y comprobación de tamaño no vacío/no truncado; calentamiento opcional registrado con su tiempo |
| `tools/device_measure/analyze.py` | `parse_meminfo_total` devuelve `None` por total ausente (no cero); CPU del dispositivo por núcleo sin sumar la línea agregada y **sin** suponer 100 Hz; `cpu_process` separada y con alcance declarado; latencias por `task:<tipo>` desde la traza, sin mezclar tipos y sin percentiles con < 100 operaciones; energía por raíl **recortada a la ventana** de la carga con raíles excluidos declarados; `is not None` en lugar de truthiness (una energía medida de 0 µJ ya no se etiqueta «operaciones desconocidas») |
| `tools/device_measure/test_capture.py` | 11 pruebas de flujo completo con `adb` y proceso simulados |
| `tools/device_measure/test_analyze.py` | casos nuevos: RSS ausente, tick distinto de 100, proceso que desaparece, energía 0, tipos de operación, ventana de energía |
| `docs/experiments/ANDROID_MEASUREMENT_PROTOCOL.md` | §3 reescrito (orden real, semántica de `--duration`, qué falla en voz alta), §1 y §5 alineados, §6 con `timeout` y ventana de muestras, §6.1 con las pruebas y su límite |

**Pruebas y resultado.** `python -m unittest discover -s tools/device_measure -t tools/device_measure
-p "test_*.py"` → **51 pruebas OK**, incluidas carga corta, carga que supera el intervalo, tiempo
agotado, salida distinta de cero, proceso desaparecido, `dumpsys` sin PSS, PSS sin RSS, sin ODPM, varios
raíles, contador que retrocede, traza vacía, traza truncada, < 100 y > 100 operaciones, tipos distintos,
energía medida 0 y ausencia de marcadores.

**Limitación.** No se ha medido ningún teléfono: no existe una implementación experimental autorizada.
Que las pruebas pasen demuestra que el instrumento calcula lo que dice calcular, no que exista una
medición.

## 7. Hito 7 — H2 y Alternativa B, reconstruidas

**Problema.** La regla de H2 y la comparación A/B de H1 eran afirmaciones documentadas sin
reconstrucción independiente: nadie había comprobado que B es el mismo contraste con α = 0,025, que la
unión S1∨S2 necesita α/2, ni que la tabla de potencia publicada fuera aritméticamente correcta.

**Cambios.** `reference_checks/h1_procedures.py` y `reference_checks/h2_rule.py` (generador `random` +
Box–Muller + Cholesky 2×2, varianza en dos pasadas, cola t integrada desde la densidad; sin
`numpy.random.Generator`, sin `scipy.stats.t`, sin importar el motor). Nuevas comprobaciones
`REF-H1-ALT-B`, `REF-H1-MIN-RES`, `REF-H2-RULE` (contrastadas) y `REF-H2-POWER` (pendiente). Evidencia en
`docs/review/OMEGA3_INDEPENDENT_VALIDATION.md`.

**Resultados.** Las 9 celdas publicadas de potencia se reproducen dentro de 4 errores estándar combinados
(peor desviación 0,29 de su tolerancia). Los mínimos publicados **no son resolubles a un entero**: en
todos los casos `n−1` ya está a ~0,79–0,80, así que se declaran rangos de dos tamaños. La unión de rutas
de H2 da 0,0975 con α por ruta y 0,0494 con α/2; el nivel en el margen queda en 0 (≤ 0,025). La potencia
de H2 se publica como rejilla de sensibilidad porque la distribución conjunta real no está documentada.

**Limitación.** Todo esto valida aritmética de procedimientos bajo modelos **declarados**. `REF-H2-POWER`
y `REF-DIST-CR` siguen pendientes por falta de datos del sistema.

## 8. Hito 8 — validez de la traza y coherencia de shards

**Problema doble.** (a) Duplicar réplicas mientras un intervalo Wilson individual contiene el objetivo es
una regla de precisión, y presentar el cruce resultante como «mínimo global con confianza del 95 %» no es
una afirmación válida sobre la curva. (b) El workflow aceptaba un número de shards por
`workflow_dispatch` mientras la matriz estaba fija en ocho: otra cifra producía slices que no teselaban el
rango.

**Cambios.** `engine_min.minima` separa `point`, `wilson_base` (cota individual al número base de
réplicas) y `simultaneous` (banda de Bonferroni α/m). `engine_min.merge` valida índices únicos y
completos, recuento esperado, semilla, réplicas base y máximas, objetivo, regla de comparación, ruta,
intervalos y pasos idénticos, ausencia de tamaños duplicados y de tamaños declarados ausentes.
`statistical-audit-trace.yml` fija 8 shards y pasa `--expected-shards 8`.

**Resultados.** Banda simultánea frente a cota individual en la traza comprometida: 36→36, 34→35,
129→130, 34→35, 128→130. Sin cambios en las cifras de la traza (`0 problem(s)`), regenerado el informe
desde la traza comprometida. 17 pruebas nuevas de fusión y de semántica de mínimos.

## 9. Hito 9 — reconciliación y CI

**Cambios.** `HYPOTHESIS_MATRIX` §2.4 (estado de la rama de reserva ya no «pendiente») y nueva §2.4.4 con
la definición única de `n = 41`; `EXPERIMENT_PLAN` §6 (D-23 resuelta; tamaño de campaña); `DECISION_LOG`
(«D-026» → «D-26, registrada como DEC-024»); recuentos vigentes en `OMEGA3_REPRODUCIBILITY`,
`OMEGA2_STATISTICAL_VALIDITY` y los dos README; `check_documents.py` declara el documento nuevo fuera de
alcance con su razón. Los workflows `fast` y `full` ejecutan las pruebas de `tools/device_measure` y
reaccionan a cambios en esa ruta.

**Pruebas.** 207 internas OK, 60 de referencia OK, 24 comprobaciones (22/0/2), 4 de conformidad, 0
discrepancias documentales, 0 fallos de manifiesto, 51 de instrumentación OK.

**Lo que sigue pendiente.** `REF-DIST-CR` y `REF-H2-POWER` (datos reales inexistentes), el condicional
`P(H2 | H1)` de la secuencia, `LICENSE` (decisión legal del propietario) y la medición en un dispositivo.

---

## 10. Verificación vigente (2026-12-01)

| Elemento | Estado verificado |
|---|---|
| Rama | `fix/omega3-statistical-audit`; puntas verificadas **`299ceb8`** (OMEGA-3.2), **`1c7c968`** (revisión 2: unión de H2, prorrateo, presupuesto de reloj y limpieza) y **`a1b79d7`** (revisión 3: punto cruzado del nulo de H2 y `remote.poll()` protegido; este registro se añade después, en un commit solo de documentación: el SHA de este archivo no se cita a sí mismo) |
| PR #8 | abierto y **en borrador**; base `audit/design-corrections-01` @ `4f0a9c9b`; sin fusionar, sin cambiar de rama base |
| Commits de esta fase | `555a289` (Android), `aaafb73` (H2 / Alternativa B / traza), `55beedf` (documentos y CI), `584d79c` (medición Android de extremo a extremo), `79e5344` (validación de entradas de H2), `b0c0655` (documentación de OMEGA-3.1), `5fc77a6` (envolvente y limpieza), `b18d801` (ventana, cobertura e identidad), `51385f6` (contrato de H2), `ae33d61` (dos casos límite) y un commit posterior solo de documentos (OMEGA-3.2) |
| Suites locales | 207 internas · 91 de referencia · 24 comprobaciones (22/0/2) · 4 de conformidad · 148 de instrumentación (OMEGA-3.2, revisiones 2 y 3, §12) |
| Datos reales | **no existen**; `REF-DIST-CR` y `REF-H2-POWER` siguen pendientes |
| Licencia | sigue sin `LICENSE` en la raíz; no se elige ni se incorpora |

Esta tabla sustituye a la captura de §5. Los enlaces de Actions de esta fase se registran en el comentario
del PR #8, no aquí, para no generar una ejecución nueva por cada enlace añadido. OMEGA-3.1 está en §11; la
lista de limitaciones abiertas, al final de esa sección.

---

## 11. OMEGA-3.1 — validación de extremo a extremo de la medición Android

**Por qué.** La revisión del propietario de `def3e2f` encontró que el laboratorio Android no medía lo que
afirmaba medir. `capture.py` escribía `work_start_mono`/`work_end_mono` y `analyze.py` buscaba
`work_start_boot_ns`/`work_end_boot_ns`: la ventana era siempre `None`, `query_trace` analizaba la energía
de **toda** la traza y el resultado se publicaba como energía de la carga. Además, las muestras previa,
periódicas y final iban al mismo flujo sin fase, las latencias no se filtraban por proceso ni por ventana,
el denominador de la energía por operación excluía las categorías con menos de 100 observaciones, y el
cierre de Perfetto se daba por bueno con enviar `kill -INT`.

**Defectos y gravedad.**

| # | Defecto | Gravedad | Estado |
|---|---|---|---|
| 1 | La ventana de energía no existía: se publicaba la energía de la traza completa como energía de la carga | **crítico (evidencia falsa)** | corregido |
| 2 | Muestras `baseline`, `workload` y `post` mezcladas en máximos, medianas y deltas | **alto** | corregido |
| 3 | Latencias sin filtrar por ventana ni por proceso; categorías de otra app podían entrar | **alto** | corregido |
| 4 | `energy_per_operation` dividía solo por las categorías con percentiles | **alto (sesgo)** | corregido |
| 5 | CPU del proceso restaba el primer y el último tick sin comprobar el pid | **alto** | corregido |
| 6 | `kill -INT` sin confirmar la salida del grabador; se extraía un archivo que podía seguir creciendo | **alto** | corregido |
| 7 | Una carga que no arrancaba dejaba un `perfetto` huérfano | medio | corregido |
| 8 | Un proceso remoto podía sobrevivir al final del `adb` local y darse por terminado | medio | corregido |
| 9 | `h2_rule` usaba `zip()` sin validar longitudes, finitud ni denominadores | **alto (podía truncar en silencio)** | corregido |
| 10 | La tabla de verificación de §10 citaba `55beedf` como punta con el PR en `def3e2f` | bajo (registro) | corregido |

**Correcciones, por archivo.**

- `capture.py`: pares de reloj `(host_mono, boot_ns)` leídos de `/proc/uptime` con el tiempo de host en el
  punto medio; ajuste por mínimos cuadrados con `slope`, `drift_ppm` y residuo máximo; la ventana se
  publica solo si el ajuste es fiable (residuo ≤ 250 ms, deriva ≤ 20 000 ppm). Fases en cada muestra y
  recuentos separados en `run.json` (`samples`, `samples_total`, `samples_baseline`, `samples_post`).
  Rechazo de cargas con menos de dos muestras `workload`. Cierre estricto de Perfetto (salida del pid,
  tamaño estable, extracción y comprobación de truncamiento, escalada a `kill -9` y error explícito) y
  limpieza del grabador si la carga no arranca. Comprobación del proceso remoto con `pidof` y
  `am force-stop`. `pids` completos por muestra (no solo el primero).
- `analyze.py`: `window_from_run` devuelve `None` sin ajuste fiable y `window_reason` lo explica;
  `query_trace` **no** calcula energía sin ventana y rechaza una ventana fuera de los límites de la traza;
  `filter_operation_events` atribuye por pid y exige el slice completo dentro de la ventana; dos recuentos
  de operaciones (`total_operations`, `operations_with_percentiles`) con denominador independiente del
  umbral; `process_cpu_metrics` declara no disponible si el pid cambia, hay varios procesos, el contador
  no se lee o retrocede; `metrics_from_samples` usa solo muestras `workload` y publica `sampling` con los
  recuentos por fase; `run_analysis` es la ruta única, con consulta de traza inyectable.
- `h2_rule.py`: `validate_arm`/`validate_seeds` antes de cualquier contraste (longitudes emparejadas,
  ≥ 2 observaciones, valores finitos, denominadores positivos, semillas únicas, completas y en el mismo
  orden), con `InputError` nombrado; márgenes y regla intactos.
- `test_analyze.py`, `test_capture.py`, `test_integration.py`: **98 pruebas** (antes 51), con integración
  `capture → artefactos → analyze → metrics.json` sobre 14 escenarios y una regresión por defecto de la
  tabla anterior. `test_h2_h1.py`: **11 pruebas** nuevas de validación de entradas.

**Pruebas ejecutadas (todas locales, sin teléfono).**

| Suite | Resultado |
|---|---|
| `python -m unittest discover -s tools/device_measure` | **98 pruebas, OK** |
| `python -m unittest discover -s reference_checks` | **71 pruebas, OK** |
| `reference_checks/checks.py` | 24 comprobaciones: 22 superadas, 0 fallidas, 2 pendientes |
| `reference_checks/conformance.py` | 4 OK, 0 fallidas |
| `check_documents.py` | 0 discrepancias |
| `verify_manifest.py` | 0 fallos |
| `tests/` | 207 pruebas, OK |

**Commits.** `584d79c` (instrumentación y pruebas), `79e5344` (entradas de H2), `b0c0655`
(documentación). Los enlaces de los workflows sobre esa punta están en el comentario de evidencia del
PR #8.

**Limitaciones abiertas (PENDING / BLOCKED).**

| Elemento | Estado | Qué falta exactamente |
|---|---|---|
| Medición en un dispositivo | **BLOCKED** | Un teléfono con la implementación experimental autorizada; no existe. El instrumento está corregido y probado contra `adb` simulado. |
| `REF-DIST-CR` | **BLOCKED** | `SD_CR`, `SD_VD`, `ΔS`, `S(0)`, `ρ_c` y normalidad reales de una campaña que no se ha ejecutado. |
| `REF-H2-POWER` | **BLOCKED** | Distribución conjunta de capacidad, CPU, latencia y RSS del sistema; los escenarios son sensibilidad, no potencia demostrada. |
| `P(H2 | H1)` | **PENDING** | No hay campaña de H1 que produzca el condicional; no se supone. |
| Fieller | **PENDING (no bloqueante)** | Solo afecta al estimando secundario de razón de medias; el primario `E[CR]` no lo requiere (D-23). |
| `LICENSE` | **PENDING (propietario)** | Decisión legal del propietario; no se elige ni se incorpora. |

**Lo que esta corrección no hace.** No mide ningún teléfono: no hay dispositivo ni implementación
experimental autorizada. Que las 98 pruebas pasen demuestra que el instrumento calcula lo que dice
calcular y que los defectos tienen regresión, no que exista una medición. `REF-DIST-CR` y `REF-H2-POWER`
siguen bloqueados por datos inexistentes, y la energía de los raíles ODPM es la de los subsistemas
instrumentados, no la del proceso.

---

## 12. OMEGA-3.2 — auditoría adversarial y congelación del instrumento

**Por qué.** OMEGA-3.1 demostró que el instrumento calcula lo que dice calcular. La revisión del
dueño preguntó algo distinto: si publica una medición **incompleta como completa** y cómo se comporta
cuando algo falla. Seis riesgos residuales se investigaron contra documentación y código primario de
Perfetto; **cinco eran defectos reales** y el sexto era una prueba sin contenido.

**Defectos y gravedad.**

| # | Defecto | Gravedad | Estado |
|---|---|---|---|
| 1 | La ventana se aceptaba con solo solaparse con la traza, y con `trace_bounds` ilegibles se daba por validada | **alto (medición truncada)** | corregido |
| 2 | La energía sumaba los intervalos solapados sin comprobar que cubren la ventana; un raíl ausente o inválido entraba en silencio | **crítico (cota inferior como total)** | corregido |
| 3 | El inicio de la ventana era un `/proc/uptime` leído un RTT de `adb` después de lanzar la carga, sin incertidumbre declarada | **alto** | corregido |
| 4 | Atribución de slices solo por `pid`, que el núcleo reutiliza | **alto (denominador sesgado)** | corregido |
| 5 | La limpieza era un `finally` secuencial: un fallo en la muestra posterior o en el ajuste saltaba el cierre del grabador | **alto (recurso huérfano)** | corregido |
| 6 | H2 validaba una copia `float()` y calculaba con los originales; `dict`/`set` pasaban como series; `at_least(...) or True` no afirmaba nada | medio-alto | corregido |

**Correcciones, por archivo.**

- `analyze.py`: `validate_window()` exige `trace_start <= start < end <= trace_end` y no valida nada si
  `trace_bounds` no se puede leer; `energy_from_rail_counters()` publica `rails`, `coverage` y
  `uncovered_ns` por raíl y **retiene `total_uj`** salvo que todos los raíles sean válidos y cubran la
  ventana; `SLICES_SQL` trae `upid` y la vida del proceso, y `filter_operation_events()` declara
  `identity` (pid reutilizado, reinicio, desaparición, `pid_only`) y excluye lo que no puede atribuir;
  `metrics_from_samples` no publica energía por operación con identidad no fiable y expone la ventana
  (`window`, `window_validated`, `window_bounds_ns`).
- `capture.py`: la ventana son los instantes de host mapeados por el ajuste, publicados como
  `measurement_window` con `source`, `uncertainty_budget_ms`, `uncertainty_kind`, hipótesis, `includes` y
  `not_claimed`; sin par posterior a la
  carga el ajuste no es fiable; la limpieza se ejecuta por pasos independientes con `_Steps`, acumula
  `teardown_errors`, no devuelve éxito y relanza el error original encadenado; `remote_process_alive()`
  ya no convierte un fallo de transporte en «terminado»; si la carga no arrancó, no se hace `force-stop`.
- `h2_rule.py`: `normalise_arm()` devuelve tuplas inmutables ya convertidas y es lo que se calcula;
  `provenance="campaign"` exige semillas únicas y alineadas, `synthetic` puede omitirlas y un conjunto sin
  procedencia nunca se informa como campaña validada; se validan los niveles de significación;
  la unión de H2 se separa en teorema (Bonferroni sobre dos IUT, sin independencia) y simulación local
  (`boundary_campaign()`: una campaña por réplica con las dos rutas sobre ella); la aritmética de
  independencia queda etiquetada como aritmética y no como cota.
- Revisión 2 (erratum): `type_one_at_margin()` se **retiró** porque dibujaba una muestra para S1 y otra para
  S2 y las unía con `a or b`; `uncertainty_ms` pasó a `uncertainty_budget_ms` con
  `uncertainty_kind: "empirical_budget"`; la energía de un intervalo parcial se separa en observada y
  prorrateada; los valores `NaN`/`±inf` invalidan el raíl; `clock()` al cierre, `fit_clock()` y
  `measurement_window()` son pasos independientes de la limpieza; y la espera de salida del grabador tiene
  presupuesto distinto del de estabilización del archivo.
- Pruebas: **48 nuevas** de instrumentación (98 → 146) y **17 nuevas** de referencia (71 → 88), cada una
  sobre el resultado final o la condición de fallo: ventanas parciales, cobertura incompleta, pid
  reutilizado, excepciones en cada paso de la limpieza, incertidumbre de reloj, tipos incompatibles en H2
  y campañas sin procedencia. Ninguna usa datos que pretendan ser reales.

**Pruebas ejecutadas (todas locales, sin teléfono).**

| Suite | Resultado |
|---|---|
| `python -m unittest discover -s tools/device_measure` | **146 pruebas, OK** |
| `python -m unittest discover -s reference_checks` | **91 pruebas, OK** |
| `reference_checks/checks.py` | 24 comprobaciones: 22 superadas, 0 fallidas, 2 pendientes |
| `reference_checks/conformance.py` | 4 OK, 0 fallidas |
| `check_documents.py` | 0 discrepancias |
| `verify_manifest.py` | 0 fallos |
| `tests/` | 207 pruebas, OK |

**Commits.** `5fc77a6` (ventana envolvente y limpieza), `b18d801` (ventana contenida, cobertura de
raíles, identidad de procesos), `51385f6` (contrato de entradas de H2), `ae33d61` y `299ceb8`
(documentación); la revisión 2 va en los commits de esta corrección (unión de H2, prorrateo, presupuesto
de reloj y limpieza) y la revisión 3 en el commit del punto cruzado y el estado del proceso, con la punta
exacta en §10.

**Revisión 3.** El nulo de la regla es `¬(G1 ∧ G2) ∪ (¬S1 ∧ ¬S2)`, y sus componentes de frontera son los
cuatro márgenes. La sonda de la revisión 2 solo visitaba las dos configuraciones en que una ruta tiene sus
dos componentes en el margen; allí la otra ruta rechaza con probabilidad ≈ 0, de modo que la unión medida
salía de orden `alpha_route²/4`. Esa cifra describía los puntos elegidos y queda retirada. Se añade el punto
**cruzado** (`capacity_gain = +10`, `cpu_relative = −0,25`), donde S1 es nula por capacidad y S2 por CPU a
la vez. Medición (n = 41, 2 000 réplicas, semilla 13, una campaña por réplica, ambas rutas sobre ella): S1
57/2000 = 0,0285, S2 45/2000 = 0,0225, unión **96/2000 = 0,0480**, compuertas 2000/2000. El intervalo de
Wilson de la unión es [0,0395; 0,0583]: la simulación **no** demuestra que el nivel baje de 0,05, lo
demuestra el teorema de Bonferroni, condicionado a que cada contraste t sea válido en su margen
(`t_test_assumptions`, `t_test_is_not_a_universal_guarantee`). Y sigue sin ser el supremo: tres puntos no
son un máximo sobre el nulo. En la captura Android, `remote.poll()` se llamaba fuera de `steps.run()`: una
excepción ahí escapaba de la limpieza y saltaba el cierre del grabador. Ahora es un paso registrado y hay
dos pruebas nuevas (`PollThatRaises`). Los enlaces de los workflows sobre la punta están en el
comentario de evidencia del PR #8, no aquí, para no generar ejecuciones nuevas por cada enlace.

**Revisión.** Esta ronda **no tuvo revisión independiente**: no había segundo revisor ni segundo agente.
La inspección adversarial la hizo quien implementó el código y así se declara en
`docs/review/OMEGA3_2_INSTRUMENT_CLOSURE.md` §4. El informe de cierre técnico de la instrumentación, la
lista de limitaciones abiertas y la congelación del alcance están en ese documento.

**Limitaciones que siguen abiertas.** Ninguna de las anteriores cambia: medición en dispositivo
(**BLOCKED**), `REF-DIST-CR` y `REF-H2-POWER` (**BLOCKED**), `P(H2 | H1)` (**PENDING**), Fieller
(PENDING no bloqueante) y `LICENSE` (decisión del propietario). Se añade una limitación técnica nueva y
no corregible aquí: la transformación de intervalos de Perfetto **rellena hacia delante**, así que la
cobertura de un raíl es condición necesaria y no prueba de muestreo continuo del hardware.
