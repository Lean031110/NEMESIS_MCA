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
python -m unittest discover -s tools/device_measure -t tools/device_measure -p "test_*.py"   # 98 pruebas
```

`analyze.py` usa el paquete `perfetto` de Python cuando está instalado y hay traza; si no, la energía y las
latencias se publican como `available: false` con la razón, nunca como cero.

## Reglas que el código hace cumplir

- **Los dos relojes no se confunden.** El reloj monotónico del ordenador no es el de arranque del
  dispositivo. La ventana de trabajo se obtiene de pares `(host_mono, boot_ns)` tomados antes y después de
  la carga (`/proc/uptime`), ajustados por mínimos cuadrados; el ajuste publica `slope`, `drift_ppm` y el
  residuo máximo. Sin un ajuste fiable (≤ 250 ms de residuo, ≤ 20 000 ppm de deriva) **no hay ventana** y
  la energía queda `available: false`: la energía de toda la traza nunca se publica como energía de la carga.
- **Las fases no se mezclan.** Solo las muestras `phase: "workload"` entran en máximos, medianas y deltas;
  `baseline` y `post` se conservan como referencia. Una fila sin fase se excluye y se declara.
- **Las latencias son de la aplicación y de la ventana.** Se atribuyen por `pid` del paquete y solo si el
  slice cae entero dentro del intervalo; las operaciones de otro proceso o de otro momento se cuentan como
  excluidas. Los tipos nunca se agrupan entre sí.
- **Dos recuentos distintos.** `total_operations` cuenta todas las operaciones reales (y es el denominador
  de la energía por operación); `operations_with_percentiles` solo las de tipos con ≥ 100 observaciones.
  Un tipo con 60 operaciones no publica percentiles, pero sus 60 operaciones sí cuentan.
- **El grabador se cierra de verdad.** `kill -INT` al pid propio, espera a que el proceso desaparezca, a que
  el archivo deje de crecer, y comprobación de que la copia extraída no está vacía ni truncada. Si algo no
  ocurre dentro del límite, escala a `kill -9` y **falla**; no extrae una traza inacabada. Si la carga no
  llega a arrancar, el grabador ya iniciado se limpia.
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
