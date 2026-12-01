# Protocolo de medición en un Android real

Este documento define **cómo se mediría** NÉMESIS en un teléfono Android real el día en que exista una
implementación experimental autorizada. No implementa el producto, no contiene resultados y no afirma
nada sobre su rendimiento: fija el procedimiento, el formato de los datos y los criterios con los que
una medición se acepta o se descarta.

Relación con el laboratorio de CI: los runners de GitHub miden el **código de planificación**, no el
teléfono. Una latencia medida en un `ubuntu-24.04` no dice nada sobre un Pixel, y al revés. Ambos
laboratorios comparten el formato de salida (`metrics.json` con procedencia) y nada más.

- Herramientas: [`tools/device_measure/`](../../tools/device_measure/)
- Documento hermano (datos del sistema real): [`REAL_DATA_PROTOCOL.md`](REAL_DATA_PROTOCOL.md)

---

## 1. Qué se mide y con qué

| Magnitud | Instrumento | Unidad | Nota de honestidad |
|---|---|---|---|
| RAM residente (RSS) y PSS | `dumpsys meminfo <pkg>` muestreado; columnas `TOTAL PSS` / `TOTAL RSS` | kB | PSS es la cifra comparable entre procesos; RSS cuenta páginas compartidas varias veces |
| CPU por núcleo | `/proc/stat` en dos lecturas + frecuencias de la traza (`cpufreq`) | ticks, kHz | Se lee `CLK_TCK` del dispositivo (`getconf CLK_TCK`); sin él no se publica utilización. La línea agregada `cpu` **no** se suma a `cpu0`, `cpu1`… |
| Latencia p50 / p95 / p99 | slices de Perfetto llamadas `task:<tipo>` (`startup`, `inference`, `decision`, `consolidation`), una por operación | ns | Solo se agregan operaciones del **mismo tipo**; mezclar arranque con decisión no es una latencia. Sin marcadores no hay percentiles, y con menos de 100 operaciones por tipo tampoco |
| Tiempo de arranque | marca del primer `onCreate`/primer frame útil hasta el primer resultado | ms | Se declara **qué** se considera arranque terminado, siempre el mismo criterio |
| Tiempo por tarea | marcas `task_begin`/`task_end` alrededor de cada tarea del banco | ms | Se reporta por tarea y por percentil; no se promedia entre tareas distintas |
| Rendimiento sostenido y throttling | serie temporal de latencia por ronda durante ≥ 20 min + `thermal_zone` + frecuencia efectiva | % de la primera ronda, °C, kHz | Se declara la ronda de referencia; sin ella «throttling» es una impresión |
| Temperatura | `/sys/class/thermal/thermal_zone*/type` y `temp`, y `dumpsys thermalservice` | °C | Se registran inicial, máxima y la temperatura ambiente declarada medida con termómetro externo |
| Energía por operación | raíles de potencia (ODPM) vía Perfetto `android.power` con `collect_power_rails: true` | µJ (µWs) | Solo si el dispositivo expone ODPM; no es energía por proceso, es por subsistema |
| Consumo de batería del escenario | contadores de batería de Perfetto (`battery_counters`) y `dumpsys batterystats` | % y mAh | Es del dispositivo completo y depende de pantalla, radio y estado de carga: se declara |

**Perfetto** es el instrumento principal: `traced` está integrado desde Android 11 (y se puede habilitar
en Android 9–10 con `setprop persist.traced.enable 1`). Se usa el binario del dispositivo con una
configuración de texto versionada, no el script `record_android_trace`, para que la configuración quede
en el repositorio y el resultado sea reproducible.

**Android Power Profiler** (Android Studio) usa los mismos datos de ODPM y sirve para inspección visual;
no se usa como fuente numérica porque sus cifras no quedan versionadas. Si se cita, se cita como
comprobación cualitativa.

**PowerStats HAL** (`android.hardware.power.stats.IPowerStats`) es la fuente de plataforma de la energía
acumulada por entidad. Se consulta primero su presencia:

```bash
adb shell service list | grep -i power.stats
adb shell dumpsys android.hardware.power.stats.IPowerStats/default
```

Si el servicio no existe o no devuelve medidores, **no hay medición directa por subsistema** y se dice
así. Las alternativas, en este orden, son: (a) instrumentación externa (medidor USB o shunt calibrado)
declarando su resolución y su punto de medida; (b) estimación a partir del porcentaje de batería,
etiquetada explícitamente como **estimación**, nunca como consumo medido. Publicar «X mW» a partir de un
porcentaje de batería es un error de método, no un redondeo.

## 2. Preparación del dispositivo (una vez)

1. Dispositivo dedicado, no el teléfono personal del propietario. Modo avión, WiFi y Bluetooth
   desactivados salvo que el escenario los requiera; brillo fijado; ahorro de batería desactivado;
   ubicación desactivada.
2. Depuración USB activada; `adb devices` muestra el dispositivo como `device`.
3. Carga a un nivel declarado (p. ej. 80 %) y **conectado a la corriente durante la medida** si el
   protocolo mide rendimiento, o **desconectado** si mide batería. Nunca se mezclan las dos.
4. Comprobar capacidad de raíles antes de creer cualquier cifra de energía:

```bash
adb shell perfetto --query --long | grep -i -A2 power   # productores y fuentes disponibles
```

5. Registrar la identidad del dispositivo, que va en **todos** los artefactos: modelo, SoC, RAM,
   versión de Android, build, parche de seguridad, `nproc`, governor, estado térmico inicial.

## 3. Ejecución de una medida

```bash
python tools/device_measure/capture.py \
  --serial <serial> \
  --label nemesis-pilot-<n> \
  --package <pkg> \
  --workload "am instrument -w <runner>/<test>" \
  --duration 120 \
  --out measurements/android/<fecha>-<label>
```

El capturador hace, en este orden y sin intervención manual:

1. **Identidad y capacidades**: modelo, SoC, build, `nproc`, `CLK_TCK` del dispositivo, governor, térmicas
   iniciales, y si existe `power.stats` (ODPM).
2. **Pares de reloj** (tres): cada par lee `/proc/uptime` del dispositivo entre dos lecturas del reloj
   monotónico del ordenador. Son la base de la correspondencia descrita en §3.1; sin ellos no hay ventana.
3. **Línea base** (antes de la carga): muestra marcada `phase: "baseline"` con `meminfo`, térmicas,
   `/proc/stat` y ticks del proceso.
4. **Calentamiento** opcional (`--warmup`): una ejecución completa del banco, descartada, cuyo tiempo se
   registra. Si no se pide, `run.json` dice `warmup: false`; no se afirma que se calentó.
5. **Traza de Perfetto** con `config.pbtx` (sched, frecuencia de CPU, `atrace`, `android.power` con raíles
   y contadores de batería, `trace_marker`). El capturador exige que no haya otro `perfetto` en marcha y
   guarda el **pid del que arranca**: lo detiene con `kill -INT <pid>`, nunca con un `pkill` general.
6. **Carga en segundo plano**: el banco se lanza sin bloquear y las muestras (`meminfo`, térmicas,
   `/proc/stat`, pids y ticks del proceso) se toman **mientras corre**, con `phase: "workload"`. La
   duración se mide con reloj monotónico.
7. **Cierre**: se registra el fin, se toma una muestra `phase: "post"`, se leen dos pares de reloj más,
   se detiene la traza (**exigiendo** que el proceso haya terminado y que el archivo haya dejado de
   crecer), se extrae y se comprueba que no esté vacío ni truncado. Se comprueba además con `pidof` que
   el paquete ya no corre en el dispositivo; si sigue vivo, se lanza `am force-stop` y se vuelve a
   comprobar. Después se derivan `metrics.json` y el resumen.

### 3.1 Correspondencia entre los dos relojes

El reloj monotónico del ordenador (`time.monotonic()`) y el reloj de arranque del dispositivo
(`CLOCK_BOOTTIME`, la base de las marcas de tiempo de Perfetto en Android) **son relojes distintos**: no
comparten origen, pueden derivar y no se supone que coincidan. El capturador nunca escribe una marca de
tiempo de un reloj en el campo del otro. Lo que hace es:

1. tomar pares `(host_mono, boot_ns)`, con el tiempo de host asignado al **punto medio** de las dos
   lecturas que rodean la lectura del dispositivo, y ese intervalo guardado como incertidumbre;
2. ajustar por mínimos cuadrados `boot_ns = a + b · host_ns` sobre los pares tomados antes y después
   de la carga, y publicar `slope`, `drift_ppm` y el **residuo máximo** en `run.json.clock_sync`;
3. aceptar el ajuste solo si el residuo máximo es ≤ 250 ms y la deriva ≤ 20 000 ppm; si no, el ajuste
   queda `reliable: false` con su motivo y **no se publica ventana**;
4. escribir `work_start_boot_ns` y `work_end_boot_ns` solo cuando el ajuste es fiable.

Con una ventana fiable, `analyze.py` calcula la energía recortando cada intervalo de contador de raíl al
intervalo de la carga. Sin ventana fiable, la energía se publica como `available: false` con el motivo:
**la energía de toda la traza no se presenta nunca como energía de la carga**. Además, si la ventana cae
fuera de los límites de la propia traza, la medida de energía se rechaza por incoherente.

**Semántica de las muestras.** Cada línea de `samples.jsonl` lleva su fase (`baseline`, `workload`,
`post`). Solo las muestras `workload` entran en máximos, medianas y deltas; la línea base y la muestra
posterior se conservan como referencia y no alteran ninguna cifra de la carga. Una muestra sin fase se
excluye y se declara, no se supone que describa la carga.

**Semántica de `--duration`.** Es la **duración máxima** de la carga. Si el banco termina antes, la
captura termina con él y no se toman muestras de un periodo inactivo. Si se alcanza el límite, la carga se
interrumpe, `run.json` registra `timeout: true` y la medida queda **rechazada** (§6). Un código de salida
distinto de cero también rechaza la medida, y el motivo se escribe en `run.json`. Una carga más corta que
el intervalo de muestreo deja menos de dos muestras `workload` y también se rechaza: con una sola lectura
no hay delta de CPU que publicar, y una carga de 0,5 s no puede aprobar un criterio que exige muestras
periódicas.

**Qué falla en voz alta.** Un `dumpsys` vacío no es un cero: la muestra no lleva `pss_kb`. Un
`adb` que falla no se ignora. Una traza vacía o truncada aborta la captura con un error. Nada se
sustituye por `|| true`.

**Una medida = un directorio.** Nada se sobrescribe y nada se resume «a mano» en Markdown.

## 4. Formato de los datos

```
measurements/android/<fecha>-<label>/
  device.json          # identidad, build, capacidades (ODPM sí/no), configuración aplicada
  run.json             # etiqueta, comando, duración, calentamiento, hora, resultado por tarea
  samples.jsonl        # una línea por muestra: phase, ts_mono, pss_kb, rss_kb, temp_c, pid/pids, proc_cpu_ticks
  trace.perfetto-trace # traza cruda, sin procesar (nunca se sustituye por un resumen)
  config.pbtx          # copia exacta de la configuración usada
  metrics.json         # cifras derivadas, con la ruta de cálculo y la fuente de cada una
  SUMMARY.md           # resumen legible generado desde metrics.json
```

`metrics.json` incluye, por magnitud: valor, unidad, método, ventana temporal usada y `available`
(`true`/`false` con `reason` cuando la magnitud no es medible en ese dispositivo). Ejemplo de la forma:

```json
{"latency_operation": {"kinds": {"decision": {"p50_ms": 41.2, "p95_ms": 88.7, "p99_ms": 132.4,
                                             "n": 512, "available": true}},
                       "total_operations": 512, "operations_with_percentiles": 512,
                       "excluded": {"outside_window": 0, "other_process": 0}},
 "energy_per_operation": {"value_uj": null, "available": false, "windowed": false,
                          "reason": "the run has no reliable workload window in trace time"}}
```

`latency_operation.total_operations` y `operations_with_percentiles` son cantidades distintas: la primera
cuenta todas las operaciones que ocurrieron en la ventana y para ese paquete (y es el denominador de la
energía por operación); la segunda, solo las de tipos que llegan a 100 observaciones y por tanto admiten
percentiles. Una categoría con 60 operaciones no publica p99, pero sus 60 operaciones **sí** cuentan.
Las latencias se atribuyen por **pid del paquete** y solo si el slice cae entero dentro de la ventana:
las operaciones de otro proceso o de otro momento se cuentan como excluidas, no se mezclan.

## 5. Procedimiento por objetivo

**Rendimiento y latencia.** Cinco repeticiones del banco en el mismo dispositivo y build, con
calentamiento previo, en el mismo estado térmico inicial (± 2 °C) y con la pantalla encendida. Se
publican las cinco, su mediana y su dispersión; no solo la mejor.

**Sostenido y throttling.** Una sesión de ≥ 20 min sin pausa, con la misma carga, registrando latencia
por ronda, temperatura y frecuencia. Se declara la ronda de referencia (la primera) y se publica la curva
completa; un `p95` que crece un 60 % en la ronda 12 es el resultado, no un valor atípico.

**Batería.** Escenario controlado de ≥ 30 min, sin carga, con el mismo brillo, en modo avión si el
escenario lo permite, midiendo el delta de contadores de batería. Se publica el porcentaje consumido, la
duración proyectada y el estado inicial. No se extrapola a «días de uso real».

**Energía por operación.** Solo con ODPM: se usan los contadores acumulados por raíl del módulo
`android.power_rails` (`ts`, `dur`, `energy_since_boot`, `energy_since_boot_at_end`) y se suman **solo
los intervalos que caen dentro de la ventana de la carga**, prorrateando la parte solapada. Restar el
mínimo y el máximo de toda la traza mediría el consumo de la grabación, no el del banco. Se declaran los
raíles incluidos, los excluidos y la ventana efectiva. Sin ODPM no hay cifra; hay una razón escrita.

**CPU: dos alcances que no se mezclan.** `cpu_device` es el dispositivo completo, por núcleo, con la
ventana entre la primera y la última lectura. `cpu_process` son los ticks `utime+stime` del proceso del
paquete (`/proc/<pid>/stat`), y es la única cifra atribuible a la aplicación. Si el proceso desaparece o
no se observó, `cpu_process` queda `available: false` con su motivo; no se etiqueta la CPU del
dispositivo como CPU del proceso.

## 6. Criterios de aceptación de una medida

Una medida se **acepta** si y solo si:

1. `device.json` identifica modelo, SoC, RAM, build y `nproc`; y declara si hay ODPM.
2. La traza cruda y la configuración usada están en el directorio, con hash.
3. Cada cifra de `metrics.json` tiene método, ventana y fuente; las no medibles llevan `available: false`
   y su razón.
4. El estado térmico inicial está dentro de ± 2 °C del declarado y la temperatura ambiente está medida.
4b. `CLK_TCK` se leyó del dispositivo, hay al menos **dos muestras `workload`** y `sample_span_s` no
   supera `work_s` por más de un intervalo.
4c. `run.json.clock_sync.reliable` es `true` con residuo máximo ≤ 250 ms, y `work_start_boot_ns`/
   `work_end_boot_ns` existen; si no, la energía no se publica y la medida no puede aprobar el criterio 7.
5. Cada tipo de operación con percentiles publicados tiene ≥ 100 observaciones; los tipos con menos no
   publican p50/p95/p99, aunque sus operaciones sí cuentan en `total_operations`.
6. La medida se repite cinco veces (rendimiento) o cubre la duración declarada (batería, sostenido).

Se **rechaza** y se repite si: el dispositivo se suspendió, hubo llamada o notificación, la temperatura
inicial se desvió más de 2 °C, el banco falló en alguna tarea, se alcanzó el límite de duración
(`timeout: true`), la carga fue más corta que el intervalo de muestreo, el paquete seguía corriendo tras
el `force-stop`, la traza se truncó o el propio `run.json` trae `rejected`. Un rechazo se registra; no se
borra.

**Qué no se publica aunque la medida se acepte.** La energía de los raíles ODPM es la de los subsistemas
**instrumentados** (los que el HAL expone), no la energía atribuible al proceso de la aplicación: el
`metrics.json` lo dice en `method`. La CPU del proceso es una magnitud separada de la CPU del dispositivo,
y si el pid cambió, no se pudo leer el contador o el paquete tiene varios procesos, `cpu_process` queda
`available: false` con el motivo en lugar de restar contadores de vidas distintas.

## 6.1 Pruebas de la instrumentación (sin teléfono)

`python -m unittest discover -s tools/device_measure -t tools/device_measure -p "test_*.py"` ejecuta
**98 pruebas** en tres bloques: los analizadores (funciones puras sobre texto de `adb`), el flujo de
captura con transporte y proceso simulados (fases, `--duration`, rechazo por carga corta, salida distinta
de cero, cierre estricto del grabador, archivo que no deja de crecer, grabador que no termina, fallo al
lanzar la carga con limpieza del grabador, carga remota que sobrevive a su proceso local, pares de reloj
y su ausencia) y la **integración de extremo a extremo** `capture.py → artefactos → analyze.py →
metrics.json` con una traza simulada (energía antes/durante/después, operaciones fuera de ventana y de
otro proceso, varios tipos, varios pids, ausencia de ODPM, RSS ausente, traza ilegible o fuera de la
ventana, error de extracción). Las pruebas de integración comprueban **valores del `metrics.json`**, no
solo que las funciones devuelvan algo.

Estas pruebas corren en CI (workflows `statistical-audit-fast` y `-full`) y **no** miden ningún teléfono:
que pasen no demuestra que exista una medición real. La medición real sigue pendiente de un dispositivo
con una implementación experimental autorizada.

## 7. Seguridad

- El teléfono **nunca** se conecta a un self-hosted runner que ejecute código de PR externos: GitHub
  advierte que ese código puede comprometer la máquina.
- Si en el futuro se automatiza por ADB, será una máquina aislada, con ejecuciones **manuales** desde
  ramas confiables, sin credenciales del repositorio en el dispositivo y sin datos personales.
- Las trazas y los `dumpsys` pueden contener identificadores del dispositivo y nombres de paquetes:
  se revisan antes de publicarlas y se excluyen del repositorio público si identifican al propietario.

## 8. Lo que este protocolo no hace

No mide NÉMESIS: no hay producto que medir. No produce cifras de energía, batería ni latencia. No
sustituye al protocolo de datos reales (`REAL_DATA_PROTOCOL.md`), que es el que puede mover `REF-DIST-CR`
y los parámetros de planificación. Y no convierte una medición de un teléfono en una afirmación sobre
«móvil en general»: un dispositivo, un build y una fecha son el alcance de lo medido.
