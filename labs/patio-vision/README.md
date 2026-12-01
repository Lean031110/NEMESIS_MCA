# NÉMESIS Visual Research Lab — Patio

Laboratorio CPU-first y sin dependencias externas para generar escenas deterministas, renderizar un raster PPM, entregar observaciones filtradas y medir un baseline clásico. Es infraestructura de investigación aislada; no es el producto ni el núcleo cognitivo.

## Ejecutar

Desde la raíz del repositorio:

```bash
python3 -m unittest discover -s labs/patio-vision/tests -v
python3 labs/patio-vision/run_experiment.py --seed 7 --frames 3 --out /tmp/patio-run
```

El resultado contiene `manifest.json`, `observations.jsonl`, `events.jsonl`, imágenes PPM y `summary.json`. El PPM es deliberado: permite funcionar offline sin Pillow y conserva bytes reproducibles.

## Extender

Los módulos están separados por contrato: `world.py` mantiene el estado verdadero, `renderer.py` sólo dibuja, `sensor.py` filtra, `evaluator.py` puede consultar ground truth y `runner.py` registra la corrida. Un futuro algoritmo debe consumir `Observation` y no importar `SceneState`.
