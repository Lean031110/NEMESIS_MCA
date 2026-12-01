# Resultados iniciales — Patio Vision Lab

**Fecha:** 2026-12-01  
**Rama:** `research/patio-vision-lab`
**Estado:** infraestructura F0 ejecutable; no es validación de percepción general.

## Ejecución reproducible

Desde la raíz del repositorio, sin dependencias externas obligatorias:

```bash
python3 -m unittest discover -s labs/patio-vision/tests -v
python3 labs/patio-vision/run_experiment.py --seed 7 --frames 3 --out /tmp/patio-f0-run
python3 labs/patio-vision/benchmark.py --seeds 7,11,19 --frames 5 --out /tmp/patio-benchmark
```

La batería actual contiene 12 pruebas y cubre determinismo, replay byte-a-byte, contrato RGB, aislamiento de seed/IDs/clases/coordenadas, cambios de radio y orientación, detección de regiones, acciones inválidas, imagen corrupta, contrato incompatible, colores compartidos, IDs intercambiables, replay incompleto y separación del coste del evaluator. El benchmark conserva resultados por seed y separa render, percepción, CPU y evaluación.

## Resultados F0 observados

Con seeds `7, 11, 19` y 5 frames por seed, la precisión mediana fue 1.0, el recall mediano 1.0 y el IoU mediano 0.5. La mediana de p95 de render fue aproximadamente 0.002020 s y la mediana de p95 de percepción aproximadamente 0.003366 s. La RSS mediana fue 19,087,360 bytes. La implementación usa PPM P6 RGB de 96×64 y no requiere red, GPU ni servicio externo.

La evaluación se realiza por frame contra el estado de ese frame, antes de aplicar su acción posterior. El tiempo de evaluación se mide en un campo separado y no se suma al tiempo de percepción. El hash de imagen y el manifiesto permiten auditar el replay.

## Resultados positivos y negativos

Funciona el aislamiento básico del canal sensorial: no se serializan seed, IDs internos, clases verdaderas, coordenadas globales, máscaras ni truth hash. Misma configuración y seed reproducen los bytes del raster y la traza. La cámara cambia la observación con radio y orientación; el evaluator distingue visibilidad, oclusión y fuera de alcance.

El resultado negativo es importante: Baseline 0 segmenta por color y componentes conectados, pero no identifica clases; puede fusionar objetos conectados del mismo color; no hay tracking, fragmentación ni ID switches; la escena y el número de seeds son pequeños; y el matching IoU depende de información del evaluator. Por tanto, precisión/recall 1.0 no demuestran generalización ni una capacidad visual general.

## Límite de interpretación

Esto demuestra infraestructura técnica local, no que NÉMESIS vea, reconozca, comprenda o tenga una arquitectura perceptiva validada. No se implementan CNN, MobileViT, Slot Attention, memoria, aprendizaje, decisiones, metabolismo ni integración con el núcleo cognitivo.
