# Informe técnico — Misión NÉMESIS Visual Research Lab — Patio F0.1

**Fecha:** 2026-12-01  
**Rama:** `research/patio-vision-lab`  
**PR:** [#10](https://github.com/Lean031110/NEMESIS_MCA/pull/10), basado en [PR #9](https://github.com/Lean031110/NEMESIS_MCA/pull/9)

## Estado y alcance

`main` conserva `52137de99856070a1bff44a5a3d99c097c9d4d32`. PR #4 fue el único PR fusionado; PR #5, #6, #9 y #10 no se fusionan. La autorización F0.1 del propietario permite únicamente infraestructura aislada de Patio: geometría, cámara, renderer, sensor, oclusión, Baseline 0, evaluator, pruebas, benchmarks y recursos. No autoriza núcleo cognitivo, memoria, aprendizaje, decisiones, metabolismo, tracking, modelos neuronales ni integración con producto.

## Correcciones implementadas

`renderer.py` ahora usa máscaras geométricas completas por entidad para círculos, rectángulos, trapezoides, llaves y plantas irregulares. El orden de capas es determinista. `opaque` controla bloqueo de visión y `alpha` controla mezcla visual. La línea de visión del renderer excluye el objetivo y bloquea por paredes u objetos opacos.

`sensor.py` calcula visibilidad con el objetivo excluido de oclusores, entrega PPM P6 RGB mediante `image_ref`/`image_sha256`, valida tipos y rangos del contrato, rechaza hashes no hexadecimales, rutas absolutas y traversal, y limita la recuperación al directorio sensorial autorizado.

`baseline.py` recibe una observación y bytes, valida contrato y SHA-256, parsea PPM en memoria y no acepta rutas. `runner.py` separa `sensor/` de `private/`, conserva hashes de configuración, observaciones y replay, y mide render, percepción, CPU, RSS, render-FPS, pipeline-FPS y evaluator por separado.

`evaluator.py` deriva boxes de celdas visibles, excluye objetos sin región visible, utiliza matching global uno-a-uno exhaustivo y umbrales fijos IoU `0.50` y `0.75`, y reporta TP, FP, FN, precision, recall, cobertura, abstenciones y condiciones.

El generador versionado `patio-scenario/0.1` varía orientación inicial, ubicación del agente, posiciones, dimensiones, composiciones, colores y acciones. `validate_layout()` verificó 120 combinaciones de variantes/seeds sin objetos fuera del mundo ni sobre paredes.

## Evidencia ejecutada

La suite actual tiene 17 pruebas y pasa completa:

```bash
python3 -m unittest discover -s labs/patio-vision/tests -v
```

También pasan `compileall`, `git diff --check`, el rechazo de campañas F0.1 inferiores a 30 episodios/100 frames/warm-up positivo y la campaña piloto histórica.

La campaña F0.1 se ejecutó con:

```bash
python3 labs/patio-vision/benchmark.py --campaign f01 --seeds 101,211,307,401,503,601 --out /tmp/patio-f01-diverse
```

Tuvo 30 episodios, 100 frames medidos por episodio y 10 frames de warm-up. Precision mediana `0.5`, recall mediano `0.2`, IoU mediano `1.0`, p95 render mediano `0.002643 s`, p95 percepción mediano `0.003266 s`, render-FPS mediano `401.90`, pipeline-FPS mediano `176.31` y RSS mediana `22,216,704 bytes`. CPU de render mediana `0.248842 s`, CPU de percepción mediana `0.318793 s` y evaluator mediano `0.012993 s` por episodio.

## Revisión independiente

Una revisión independiente de los componentes confirmó la exclusión del auto-oclusor, el bloqueo por paredes/cajas opacas, el consumo de bytes con hash y el matching global. La revisión identificó y se corrigieron las lagunas de defaults del benchmark, agregados CPU/evaluator, pruebas pixel-level, validación estricta del contrato y cobertura del matching. También se documentó que la separación de filesystem no es un sandbox de seguridad.

## Límites restantes

Baseline 0 no clasifica semánticamente, puede fusionar regiones del mismo color y no implementa tracking, fragmentación ni ID switches. La campaña F0.1 no es evaluación sellada porque sus semillas y composiciones son conocidas. La RSS depende de la disponibilidad y unidades de `resource.ru_maxrss`; el runner documenta la convención y debe declarar ausencia en plataformas sin esa métrica. La geometría de boxes visibles es una aproximación por celdas y requiere una futura validación más fina si se cambia la resolución o el modelo espacial.

F0.1 queda técnicamente implementada y validada dentro de este alcance, pero sus resultados no autorizan avanzar automáticamente a ningún modelo neuronal o módulo cognitivo.
