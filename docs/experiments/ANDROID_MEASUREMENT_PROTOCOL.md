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
3. aceptar el ajuste solo si el residuo máximo es ≤ 250 ms y la deriva ≤ 20 000 ppm, y solo si hay al
   menos un par **posterior** a la carga; si no, el ajuste queda `reliable: false` con su motivo y **no se
   publica ventana**. Un ajuste hecho solo con pares previos extrapola sobre la carga sin haberlo
   comprobado nunca en ese tramo, y eso no es una correspondencia fiable;
4. publicar los dos extremos como **instantes de host mapeados por el ajuste**
   (`measurement_window.start_boot_ns` / `end_boot_ns`), no como las lecturas de `/proc/uptime`: esa
   lectura llega un ida y vuelta de `adb` **después** de que la carga haya empezado, así que usarla
   como inicio recortaría el principio de la carga;
5. declarar la ventana como **envolvente del instrumento** (§3.2) con su incertidumbre.

Con una ventana fiable, `analyze.py` calcula la energía recortando cada intervalo de contador de raíl al
intervalo de la carga. Sin ventana fiable, la energía se publica como `available: false` con el motivo:
**la energía de toda la traza no se presenta nunca como energía de la carga**.

**Qué ventana se acepta.** No basta con que la ventana se solape con la traza: se exige

```
trace_start <= workload_start < workload_end <= trace_end
```

Si la ventana empieza antes de la traza, termina después, está vacía o invertida, o los límites de la
traza (`trace_bounds`) no se pueden leer, la ventana **no se valida**: la energía, las latencias y la
energía por operación quedan `available: false` con la razón. Un solapamiento parcial describe un trozo
de la carga y publicarlo como la carga entera es una medición falsa. Si los límites no se pueden leer,
no se afirma que la ventana esté validada.

### 3.2 Qué delimita realmente la carga

El instante en que «empieza el trabajo» no es evidente, y las cuatro formas de obtenerlo **no tienen la
misma precisión**. Se compararon antes de elegir:

| Alternativa | Ventaja | Limitación | Precisión alcanzable |
|---|---|---|---|
| Marcas escritas por la carga (`atrace` / `trace_marker`, p. ej. un slice `measure:start`) | Es el único límite que cae **dentro** del reloj de Perfetto; el kernel marca la escritura en el mismo dominio temporal que la traza | Requiere que la implementación experimental las emita (no existe); una escritura de marca es asíncrona respecto al trabajo que delimita y Perfetto multiplexa ATrace en el búfer de ftrace, sin garantía de orden global | Del orden de la latencia de la escritura de la marca (decenas de µs), si la carga la escribe en el instante correcto |
| Eventos instrumentados de inicio y fin (`am instrument` / callbacks del runner) | Mismo reloj, sin depender de texto libre | Delimitan el **runner**, no la aplicación, y también necesitan una implementación que no existe | Decenas de ms (arranque del proceso de instrumentación) |
| Sincronización con el reloj de Perfetto (`clock_snapshot` / ajuste `(host, boot)`) | Disponible hoy, sin tocar la carga; su error se publica | Depende de la calidad de los pares y de la cuantización de la fuente del dispositivo | Residuo del ajuste + cuantización de `/proc/uptime` (10 ms) |
| Envolvente del instrumento (abraza el proceso `adb`) | Contiene siempre la carga; no puede perder trabajo | Incluye lanzamiento y cierre del arnés: **sobrecuenta** | Decenas de ms, declarados como incertidumbre |

Lo que hace el capturador hoy es la **cuarta**, mapeada con la tercera: la ventana se abre cuando se crea
el proceso local de `adb` de la carga y se cierra cuando se observa su salida, y ambos instantes se llevan
a tiempo de arranque del dispositivo con el ajuste. Se publica con:

- `source: "instrument_envelope"`;
- `uncertainty_budget_ms`: residuo máximo **observado** del ajuste + mitad de la latencia máxima de un par
  + 10 ms de cuantización de `/proc/uptime`; con `uncertainty_kind: "empirical_budget"` y sus hipótesis en
  `uncertainty_assumptions`. No es una cota superior demostrada: el residuo se mide en los pares y el error
  entre ellos se supone, no se acota;
- `includes`: latencia de lanzamiento y de cierre del arnés;
- `not_claimed`: **no es el tiempo de ejecución de la aplicación**. Para eso hacen falta las marcas de la
  primera alternativa, que requieren la implementación experimental autorizada.

Referencias primarias de esta sección: la tabla estándar `android_power_rails` y el macro
`counter_leading_intervals` ([stdlib](https://perfetto.dev/docs/analysis/stdlib-docs#android-power_rails),
[`power_rails.sql`](https://android.googlesource.com/platform/external/perfetto/+/refs/heads/ui-stable/src/trace_processor/perfetto_sql/stdlib/android/power_rails.sql),
[`counters/intervals.sql`](https://android.googlesource.com/platform/external/perfetto/+/refs/heads/ui-stable/src/trace_processor/perfetto_sql/stdlib/counters/intervals.sql)),
la descripción de ODPM y su dependencia del fabricante
([Power data sources](https://perfetto.dev/docs/data-sources/battery-counters#odpm)),
las columnas de `process` (`upid` único, `pid` reutilizable, `start_ts`/`end_ts` a menudo nulos)
y de `trace_bounds` ([SQL tables](https://perfetto.dev/docs/analysis/sql-tables)),
y la semántica de los slices síncronos de ATrace ([ATrace](https://perfetto.dev/docs/getting-started/atrace)).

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

**Semántica de los intervalos y política de cobertura.** `android_power_rails_counters` se construye con
`counter_leading_intervals!`: cada fila va de una muestra del contador a la siguiente y **el último valor
se prolonga hasta el final de la traza**. Dos consecuencias se aplican aquí:

1. La transformación **no representa un hueco de muestreo como un tramo descubierto**: rellena con el
   último valor, así que una serie que dejó de reportar parece seguir consumiendo y un intervalo largo no
   es una medición larga. Por eso la cobertura se publica junto a la cifra: dice qué parte del intervalo
   descansa en muestras.
2. No documenta ningún tratamiento de timestamps duplicados, duraciones nulas o negativas, ni de un
   contador que retrocede. Un descenso **no** se repara ni se reinterpreta como desbordamiento: invalida
   ese raíl.

La política es, por raíl: se declara si su serie es válida (sin valores ausentes, con `dur > 0`, sin
solapamientos ni duplicados y sin retrocesos) y **cuánto de la ventana cubre** (`covered_ns`,
`uncovered_ns`, `coverage`). La **energía total solo se publica si todos los raíles de la traza son
válidos y cubren la ventana completa**; si alguno falta, es inválido o empieza tarde, la suma es una **cota
inferior** y se publica como diagnóstico (`per_rail_uj`, cobertura), nunca como `total_uj` de la carga.
No se rellena ningún hueco con cero. `metrics.json` mantiene explícita la diferencia entre la energía de
los subsistemas instrumentados y la energía atribuible al proceso (`scope`).

**Identidad de los procesos.** Un `pid` no es una identidad: el núcleo lo reutiliza. La traza trae `upid`
(único en toda la traza) y, cuando la creación/muerte de procesos está instrumentada, `start_ts`/`end_ts`
del proceso. La atribución exige que el `pid` sea del paquete **y** que su instancia sea única dentro de
la ventana: si un mismo `pid` lleva dos `upid`, esos slices se excluyen (pid reutilizado); si la instancia
empezó después de abrirse la ventana o terminó antes de cerrarse, se declara reinicio o desaparición y la
identidad queda `reliable: false`. En ese caso `energy_per_operation.value_uj` **no se publica**: el
denominador dejaría de ser el número de operaciones de una única instancia. Solo si la traza no trae
ninguna instancia se cae a `pid_only`, y se declara que la reutilización no se puede detectar.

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
4c. `run.json.clock_sync.reliable` es `true` con residuo máximo ≤ 250 ms y al menos un par de reloj
   posterior a la carga, `measurement_window` declara su `source` y su `uncertainty_budget_ms`, y la ventana
   está **contenida** en `trace_bounds`; si no, la energía no se publica y la medida no cumple este
   criterio. La ventana es la envolvente del instrumento: no se cita como tiempo de ejecución de la
   aplicación.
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
**148 pruebas** en tres bloques: los analizadores (funciones puras sobre texto de `adb` y sobre filas de
traza), el flujo de captura con transporte y proceso simulados (fases, `--duration`, rechazo por carga
corta, salida distinta de cero, cierre estricto del grabador, archivo que no deja de crecer, grabador que
no termina, fallo al lanzar la carga con limpieza del grabador, carga remota que sobrevive a su proceso
local, pares de reloj y su ausencia, **ventana envolvente y su incertidumbre**, y **fallos de limpieza**
que no impiden cerrar el grabador ni ocultan la excepción original) y la **integración de extremo a
extremo** `capture.py → artefactos → analyze.py → metrics.json` con una traza simulada (energía
antes/durante/después, operaciones fuera de ventana y de otro proceso, varios tipos, varios pids, ausencia
de ODPM, RSS ausente, traza ilegible, ventana **parcialmente solapada**, límites de traza ilegibles,
cobertura de raíl incompleta y pid reutilizado). Las pruebas de integración comprueban **valores del
`metrics.json`**, no solo que las funciones devuelvan algo.

Casos adversariales que fijan las reglas de esta ronda: ventana completamente dentro, que empieza antes,
que termina después, completamente fuera, vacía o invertida, y límites ilegibles; cobertura de energía con
huecos, duplicados, solapamientos, duración nula o negativa, contador que retrocede y raíles con cobertura
distinta; identidad con proceso normal, que desaparece, reinicio, pid nuevo, pid reutilizado, evento de otro
proceso en la misma ventana y evento sin identidad determinable; y excepciones en cada paso de la limpieza
(`/proc/uptime`, `dumpsys`, `/proc/stat`, térmicas, sincronización, extracción, proceso remoto) **y en la
consulta del estado del proceso local**: un `poll()` que lanza no impide cerrar el grabador, no oculta la
excepción original y no se informa como éxito. Ninguno de estos casos usa datos que pretendan ser reales.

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
