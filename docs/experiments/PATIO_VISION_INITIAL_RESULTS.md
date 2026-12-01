# Resultados iniciales — Patio Vision Lab

**Fecha:** 2026-12-01  
**Estado:** smoke test de infraestructura; no es una validación de percepción.

## Ejecución

Se ejecutó localmente con Python 3 y sin dependencias externas:

```bash
python3 -m unittest discover -s labs/patio-vision/tests -v
python3 labs/patio-vision/run_experiment.py --seed 7 --frames 3 --out /tmp/patio-run-a
python3 labs/patio-vision/run_experiment.py --seed 7 --frames 3 --out /tmp/patio-run-b
```

Las tres pruebas automatizadas pasaron: misma semilla y acciones producen el mismo hash de estado verdadero; la observación serializada no contiene IDs de objetos ni el resumen del evaluador; y dos ejecuciones producen los mismos bytes para imágenes PPM, eventos y observaciones.

La ejecución generó tres frames, tres eventos `wait`, un manifiesto, observaciones JSONL y un resumen. El evaluador registró `ground_truth_visible_objects = 2` en la configuración usada, pero esa cifra sólo comprueba que el evaluador separado puede consultar ground truth. El baseline todavía no detecta ni clasifica objetos.

## Interpretación y límites

Esto demuestra que la infraestructura mínima corre offline y que el control de información y el replay básico funcionan para este caso. No demuestra exactitud visual, generalización, calibración, rendimiento estadístico, superioridad del baseline, ni ausencia total de fugas. Faltan baterías multi-semilla, oclusiones sistemáticas, detección de regiones, tracking y mediciones CPU/RAM p50/p95.

El resultado debe tratarse como evidencia de integración técnica, no como evidencia de que NÉMESIS ve, reconoce o comprende el entorno.
