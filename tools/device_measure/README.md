# `device_measure` — captura y análisis de una medida Android

Herramientas del protocolo [`docs/experiments/ANDROID_MEASUREMENT_PROTOCOL.md`](../../docs/experiments/ANDROID_MEASUREMENT_PROTOCOL.md).
No forman parte del producto y no se ejecutan en CI: necesitan un teléfono real.

## Qué hay

| Archivo | Qué hace |
|---|---|
| `capture.py` | Identidad y capacidades del dispositivo, traza de Perfetto con `config.pbtx`, muestreo de PSS/RSS, térmicas y `/proc/stat`, y `run.json` |
| `analyze.py` | Deriva `metrics.json` de las muestras y de la traza; cada magnitud declara método, ventana y si es medible |
| `config.pbtx` | Configuración de Perfetto versionada: `sched`, frecuencias, `atrace`, `android.power` con raíles (ODPM) y contadores de batería, `sys_stats`, `process_stats`, `android.log` |
| `test_analyze.py` | 19 pruebas de los analizadores con datos sintéticos, sin dispositivo |

## Uso

```bash
python tools/device_measure/capture.py \
  --serial <serial> --label pilot-01 --package com.example.nemesis \
  --workload "am instrument -w <runner>/<test>" --duration 120 --warmup \
  --out measurements/android/2026-11-30-pilot-01

python tools/device_measure/analyze.py --run-dir measurements/android/2026-11-30-pilot-01
python -m unittest discover -s tools/device_measure -t tools/device_measure -p "test_*.py"
```

`analyze.py` usa el paquete `perfetto` de Python cuando está instalado y hay traza; si no, la energía se
publica como `available: false` con la razón, nunca como cero.

## Reglas que el código hace cumplir

- Un `dumpsys` vacío o un `adb` fallido es un error, no un cero (`check=True` por defecto en `adb()`).
- Menos de 100 operaciones ⇒ no se publica ningún percentil (un p99 con 60 observaciones es el máximo).
- Sin raíles ODPM ⇒ `energy_per_operation.value_uj = null` y `reason` escrito.
- Un contador que retrocede (rail o `/proc/stat`) es un fallo, no un valor negativo.
- La línea agregada `cpu` no se suma a las líneas por núcleo: contar dos veces los mismos ticks es un
  error de método, no un detalle.
