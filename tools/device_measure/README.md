# `device_measure` — captura y análisis de una medida Android

Herramientas del protocolo [`docs/experiments/ANDROID_MEASUREMENT_PROTOCOL.md`](../../docs/experiments/ANDROID_MEASUREMENT_PROTOCOL.md).
No forman parte del producto y no miden ningún teléfono en CI: necesitan un dispositivo real.

## Qué hay

| Archivo | Qué hace |
|---|---|
| `capture.py` | Identidad y capacidades, pares de reloj host↔dispositivo, traza de Perfetto con `config.pbtx`, muestras **con fase** (`baseline`/`workload`/`post`) de PSS/RSS, térmicas, `/proc/stat` y ticks del proceso, cierre estricto del grabador y `run.json` |
| `analyze.py` | Deriva `metrics.json` de las muestras y de la traza; cada magnitud declara método, ventana y si es medible |
| `config.pbtx` | Configuración de Perfetto versionada: `sched`, frecuencias, `atrace`, `android.power` con raíles (ODPM) y contadores de batería, `sys_stats`, `process_stats`, `android.log` |
| `test_analyze.py` | Analizadores sobre datos sintéticos |
| `test_capture.py` | Flujo de captura con transporte, carga y reloj simulados |
| `test_integration.py` | Extremo a extremo: `capture.py` → artefactos → `analyze.py` → valores de `metrics.json`, con una traza simulada |

## Uso

```bash
python tools/device_measure/capture.py \
  --serial <serial> --label pilot-01 --package com.example.nemesis \
  --workload "am instrument -w <runner>/<test>" --duration 120 --warmup \
  --out measurements/android/2026-11-30-pilot-01

python tools/device_measure/analyze.py --run-dir measurements/android/2026-11-30-pilot-01
python -m unittest discover -s tools/device_measure -t tools/device_measure -p "test_*.py"   # 137 pruebas
```

`analyze.py` usa el paquete `perfetto` de Python cuando está instalado y hay traza; si no, la energía y las
latencias se publican como `available: false` con la razón, nunca como cero.

## Reglas que el código hace cumplir

- **Los dos relojes no se confunden.** El reloj monotónico del ordenador no es el de arranque del
  dispositivo. La ventana de trabajo se obtiene de pares `(host_mono, boot_ns)` tomados antes y después de
  la carga (`/proc/uptime`), ajustados por mínimos cuadrados; el ajuste publica `slope`, `drift_ppm` y el
  residuo máximo. Sin un ajuste fiable (≤ 250 ms de residuo, ≤ 20 000 ppm de deriva) **no hay ventana** y
  la energía queda `available: false`: la energía de toda la traza nunca se publica como energía de la carga.
  Un ajuste hecho solo con pares previos a la carga no es fiable: extrapola sobre la carga sin comprobarla
  en ese tramo.
- **La ventana es una envolvente, y lo dice.** Los extremos son los instantes de host del proceso `adb`
  de la carga mapeados por el ajuste, no las lecturas de `/proc/uptime` (que llegan un ida y vuelta más
  tarde y recortarían el principio). `measurement_window` publica `source`, `uncertainty_budget_ms`
  (residuo máximo observado + mitad de la latencia máxima de un par + 10 ms de cuantización),
  `uncertainty_kind: "empirical_budget"`, sus hipótesis (`uncertainty_assumptions`), qué incluye y qué
  **no** afirma: no es el tiempo de ejecución de la aplicación. Tampoco es una cota superior demostrada:
  el residuo se mide en los pares y el error entre ellos es una hipótesis, no una garantía. Las alternativas (marcas `trace_marker`, eventos instrumentados, reloj de
  Perfetto) están comparadas en el protocolo §3.2.
- **La ventana debe estar contenida en la traza.** Se exige
  `trace_start <= workload_start < workload_end <= trace_end`. Un solapamiento parcial, una ventana vacía o
  invertida, o unos `trace_bounds` ilegibles no validan nada: energía, latencias y energía por operación
  quedan `available: false` con la razón.
- **Las fases no se mezclan.** Solo las muestras `phase: "workload"` entran en máximos, medianas y deltas;
  `baseline` y `post` se conservan como referencia. Una fila sin fase se excluye y se declara.
- **Las latencias son de la aplicación y de la ventana.** Se atribuyen por `pid` del paquete y solo si el
  slice cae entero dentro del intervalo; las operaciones de otro proceso o de otro momento se cuentan como
  excluidas. Los tipos nunca se agrupan entre sí.
- **Un pid no es una identidad.** La traza trae `upid` (único en toda la traza) y, si está instrumentado,
  el intervalo de vida del proceso. Si un `pid` lleva dos instancias dentro de la ventana, sus slices se
  excluyen (`pid_reused`) y la identidad queda `reliable: false`; un proceso que empezó después o terminó
  antes se declara como reinicio o desaparición. Solo sin ninguna instancia en la traza se cae a
  `pid_only`, y entonces se dice que la reutilización no se puede detectar. Con identidad no fiable, la
  energía **por operación** no se publica (sí la energía total del subsistema).
- **La energía de los raíles declara su cobertura.** `android_power_rails_counters` rellena los huecos de
  muestreo con el último valor y no documenta ningún tratamiento de duraciones nulas, solapamientos o
  retrocesos. Cada raíl declara si su serie es válida y cuánto de la ventana cubre; **el total solo se
  publica si todos los raíles son válidos y cubren la ventana entera**. Si falta uno, si empieza tarde o si
  su contador retrocede, lo publicado es una cota inferior declarada como tal, sin `total_uj` y sin rellenar
  huecos con cero. Un valor `NaN` o `±inf` en un timestamp, una duración o un contador invalida el raíl: no
  se publica.
- **La energía de un intervalo parcial es un prorrateo, y lo dice.** Un intervalo que solo se solapa en
  parte con la ventana se reparte proporcionalmente a su duración, suponiendo **potencia media uniforme**
  dentro del intervalo. `energy_observed_uj` (intervalos completos) y `energy_prorated_uj` (parte
  proporcional) se publican por separado, y el bloque `prorating` declara la hipótesis y que la parte
  prorrateada es una estimación, no una lectura exacta de esa fracción de tiempo.
- **Dos recuentos distintos.** `total_operations` cuenta todas las operaciones reales (y es el denominador
  de la energía por operación); `operations_with_percentiles` solo las de tipos con ≥ 100 observaciones.
  Un tipo con 60 operaciones no publica percentiles, pero sus 60 operaciones sí cuentan.
- **El grabador se cierra de verdad.** `kill -INT` al pid propio, espera a que el proceso desaparezca, a que
  el archivo deje de crecer, y comprobación de que la copia extraída no está vacía ni truncada. La espera de
  salida y la de estabilización del archivo tienen **presupuestos independientes**: un grabador lento no
  consume el tiempo reservado para comprobar el archivo. Si algo no ocurre dentro de su límite, escala a
  `kill -9` y **falla**; no extrae una traza inacabada. Si la carga no llega a arrancar, el grabador ya
  iniciado se limpia.
- **La limpieza no depende del orden ni oculta el error.** Estado del proceso local, muestra posterior,
  pares de reloj, ajuste, cierre del grabador y comprobación del proceso remoto se intentan **cada uno por
  separado**: un fallo en el primero no salta el último. `remote.poll()` también es un paso: si consultar
  el estado lanza una excepción, se registra, se intenta terminar el proceso (que esta captura inició), el
  grabador se cierra igual y la captura no declara éxito. Los fallos se acumulan en `run.json.teardown_errors` y en `rejected`, la
  captura **no devuelve éxito**, y la excepción original se vuelve a lanzar encadenada al informe de
  limpieza (`raise ... from`). Un `pidof` que no responde no se interpreta como «el paquete ya no corre».
  Si la carga nunca llegó a arrancar, no se envía `am force-stop` a un proceso que esta captura no inició.
  La lectura del reloj de host, el ajuste de relojes y la derivación de la ventana también son pasos: si
  fallan, el grabador se cierra igual y la ventana se publica como `source: "unavailable"`.
- **El proceso remoto no se da por muerto.** Tras terminar la carga se comprueba con `pidof` que el paquete
  ya no corre; si sigue vivo, se envía `am force-stop` y se vuelve a comprobar. Un proceso local de `adb`
  que termina no prueba que el dispositivo esté inactivo.
- **La CPU del proceso no mezcla vidas.** Si el pid cambia, el paquete tiene varios procesos, el contador no
  se puede leer o retrocede, `cpu_process` es `available: false` con el motivo. La CPU del dispositivo y la
  del proceso son magnitudes separadas.
- **Nada ausente se convierte en cero.** Un `dumpsys` sin `TOTAL PSS` no es 0 kB, un RSS ausente queda
  `null` con `rss_reason`, y sin raíles ODPM la energía es `null` con su razón. La energía de los raíles es
  la de los subsistemas instrumentados, no la atribuible al proceso.
- **Una carga de 0,5 s no mide nada.** Menos de dos muestras `workload` rechazan la medida en lugar de
  publicar una cifra con una sola lectura.
- La línea agregada `cpu` no se suma a las líneas por núcleo: contar dos veces los mismos ticks es un error
  de método, no un detalle.
