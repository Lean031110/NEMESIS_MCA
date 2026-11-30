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
| CPU por núcleo | `/proc/stat` en dos lecturas + `cpufreq/scaling_cur_freq` | ticks, kHz | Un contenedor o un `cpuset` puede limitar los núcleos visibles: se registra `nproc` real |
| Latencia p50 / p95 / p99 | marcas propias en Perfetto (`atrace`/`trace_marker`) alrededor de cada operación | ns | Solo se agregan operaciones del **mismo tipo**; mezclar arranque con decisión no es una latencia |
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

1. **Calentamiento** declarado (una ejecución completa del banco, descartada).
2. Instantánea inicial: identidad, térmicas, `/proc/stat`, `meminfo`.
3. Traza de Perfetto con `config.pbtx` (sched, frecuencia de CPU, `atrace`, `android.power` con raíles y
   contadores de batería, `trace_marker`).
4. Lanzamiento del banco con marcas `atrace` de inicio y fin por tarea, y muestreo de `meminfo`,
   térmicas y `/proc/stat` cada segundo.
5. Al terminar: se detiene la traza, se extrae, se calcula `metrics.json` y se escribe un resumen.

**Una medida = un directorio.** Nada se sobrescribe y nada se resume «a mano» en Markdown.

## 4. Formato de los datos

```
measurements/android/<fecha>-<label>/
  device.json          # identidad, build, capacidades (ODPM sí/no), configuración aplicada
  run.json             # etiqueta, comando, duración, calentamiento, hora, resultado por tarea
  samples.jsonl        # una línea por muestra: ts, pss_kb, rss_kb, temp_c, cpu_ticks{cpu:...}, freq_khz{...}
  trace.perfetto-trace # traza cruda, sin procesar (nunca se sustituye por un resumen)
  config.pbtx          # copia exacta de la configuración usada
  metrics.json         # cifras derivadas, con la ruta de cálculo y la fuente de cada una
  SUMMARY.md           # resumen legible generado desde metrics.json
```

`metrics.json` incluye, por magnitud: valor, unidad, método, ventana temporal usada y `available`
(`true`/`false` con `reason` cuando la magnitud no es medible en ese dispositivo). Ejemplo de la forma:

```json
{"latency_decision": {"p50_ms": 41.2, "p95_ms": 88.7, "p99_ms": 132.4, "n": 512,
                      "window": [123456, 245678], "method": "atrace slices task_begin/task_end",
                      "available": true},
 "energy_per_operation": {"value_uj": null, "available": false,
                          "reason": "no ODPM power rails exposed by this device"}}
```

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

**Energía por operación.** Solo con ODPM: se integra la energía de los raíles relevantes en la ventana de
la tarea y se divide por el número de operaciones, declarando qué raíles se sumaron y cuáles se
excluyeron. Sin ODPM no hay cifra; hay una razón escrita.

## 6. Criterios de aceptación de una medida

Una medida se **acepta** si y solo si:

1. `device.json` identifica modelo, SoC, RAM, build y `nproc`; y declara si hay ODPM.
2. La traza cruda y la configuración usada están en el directorio, con hash.
3. Cada cifra de `metrics.json` tiene método, ventana y fuente; las no medibles llevan `available: false`
   y su razón.
4. El estado térmico inicial está dentro de ± 2 °C del declarado y la temperatura ambiente está medida.
5. El número de operaciones por celda es ≥ 100 para percentiles (p99 con menos de 100 no se publica).
6. La medida se repite cinco veces (rendimiento) o cubre la duración declarada (batería, sostenido).

Se **rechaza** y se repite si: el dispositivo se suspendió, hubo llamada o notificación, la temperatura
inicial se desvió más de 2 °C, el banco falló en alguna tarea, o la traza se truncó. Un rechazo se
registra; no se borra.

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
