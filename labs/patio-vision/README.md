# NÉMESIS Visual Research Lab — Patio

Laboratorio CPU-first y sin dependencias externas para generar escenas deterministas, renderizar un raster PPM, entregar observaciones filtradas y medir un baseline clásico. Es infraestructura de investigación aislada; no es el producto ni el núcleo cognitivo.

## Ejecutar

Desde la raíz del repositorio:

```bash
python3 -m unittest discover -s labs/patio-vision/tests -v
python3 labs/patio-vision/run_experiment.py --seed 7 --frames 3 --out /tmp/patio-run
python3 labs/patio-vision/benchmark.py --campaign f01 --seeds 101,211,307,401,503,601 --out /tmp/patio-f01-diverse
```

El resultado separa `sensor/` —observaciones y PPM— de `private/` —manifiesto, eventos, predicciones y resumen—. El PPM P6 RGB es deliberado: permite funcionar offline sin Pillow y conserva bytes reproducibles. La separación organiza el experimento, pero no es un sandbox de seguridad contra código arbitrario.

## Extender

Los módulos están separados por contrato: `world.py` mantiene el estado verdadero, `renderer.py` dibuja máscaras geométricas y capas, `sensor.py` filtra y valida bytes, `evaluator.py` puede consultar ground truth y `runner.py` registra la corrida. Un futuro algoritmo debe consumir `Observation` y bytes recuperados por el sensor, no rutas del mundo ni `SceneState`.
