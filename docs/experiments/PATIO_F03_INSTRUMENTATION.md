# NÉMESIS MCA — F0.3-I: Exact Ground Truth, Instrumentation & Observability

## Estado de la misión

F0.3-I añade instrumentación experimental privada sin implementar percepción nueva, tracking, memoria, aprendizaje, redes neuronales ni Perception. Baseline 0.2 y `Baseline0Candidate` permanecen sin promoción.

La rama parte de `0ccb482` y conserva intactos los resultados F0.1/F0.2. Los checkpoints de esta fase son `8bab036`, `cce4ab9` y `1838a93`.

## Hashes canónicos

`SceneState` separa ahora:

- `object_geometry_hash`: tipo, forma, posición y dimensiones ordenadas de los objetos;
- `world_geometry_hash`: dimensiones, abertura/paredes estáticas y objetos;
- `agent_pose_hash`: posición y orientación del agente;
- `appearance_hash`: color, alpha y opacidad;
- `scenario_config_hash`: configuración normalizada;
- `camera_config_hash`: resolución, FOV, radio y escala;
- `action_trace_hash`: secuencia serializada de eventos;
- `frame_records.jsonl`: SHA-256 del PPM, hashes de estado antes/después de la acción y pose renderizada.

La geometría no cambia al cambiar color, pose u orientación. El orden de objetos se canoniza por geometría y el orden de dibujo usa el mismo desempate. La composición `overlap` permite explícitamente sólo `ball_0`–`box_1`; cualquier colisión no declarada se rechaza.

## Ground truth raster privado

`Renderer.render(..., instrument=True)` produce, fuera de `sensor/`, registros por instancia con silueta raster real, píxeles recortados, descartados por FOV/distancia, bloqueados por pared, bloqueados por objetos opacos, visibles, escritos y contribución final por capas. La imagen instrumentada y no instrumentada conserva los mismos bytes; el piloto comprobó igualdad SHA-256 en todos los casos comparados.

El fondo ya respeta la línea de visión: las celdas detrás de una pared u oclusor opaco no se pintan. El evaluator usa las máscaras rasterizadas para obtener bounding boxes, en vez de construirlas a partir de celdas visibles cuando la instrumentación está disponible. La información privilegiada sólo se guarda en `private/frame_records.jsonl` y en el resumen privado; no entra en `Observation`, PPM, eventos sensoriales ni Baseline.

Para alpha y solapamientos se distinguen píxeles escritos durante cada pasada de contribuciones finales por capas. No se fuerza una propiedad exclusiva cuando varias capas contribuyen a un píxel compuesto.

## Evaluación y casos vacíos

Se conservan los umbrales IoU `0.50` y `0.75`. Precision y recall ahora son `null` cuando su denominador no existe, con estados `valid`, `no_visible_ground_truth`, `no_predictions` o `empty_frame`. Una escena vacía no se presenta como perfecta.

El diagnóstico privado tiene colecciones separadas para entidades verdaderas y predicciones. Las predicciones no emparejadas aparecen como FP con bounding box y área. La fragmentación y la fusión quedan como `null` cuando las cajas disponibles no permiten demostrarlas, en lugar de inventar causalidad. Las condiciones observadas y las causas demostradas no se mezclan.

## Telemetría

El runner usa `perf_counter_ns()`/`process_time_ns()` para registrar etapas. El resumen incluye muestras, mediana, media, p90, p95, mínimo, máximo y total para raster, escritura, observación, lectura/hash, baseline, evaluator, acción y ciclo de frame. También registra `baseline_fps`, render-FPS y un pipeline-FPS end-to-end del ciclo de frame.

RSS mantiene su fuente y alcance explícitos: `resource.ru_maxrss` es un máximo del proceso, no una medición aislada por episodio. Se registra por separado el pico de asignaciones Python mediante `tracemalloc`, junto con bytes de observaciones e imágenes. La medición RSS queda en `null` si la plataforma no ofrece `resource`.

## Campaña ejecutada

La campaña completa ejecutada conserva 30 episodios, 100 frames medidos por episodio, 10 frames de warm-up y las seis seeds F0.2. La ejecución instrumentada obtuvo, en esta plataforma Linux, medianas aproximadas de render-FPS `23.94`, pipeline-FPS `13.05`, RSS `41,676,800` bytes y p95 de render por episodio `0.0486 s`. El benchmark completo está en `labs/patio-vision/results/f03-instrumentation/benchmark.json`.

El piloto A/B de seis episodios y dos frames por condición midió una mediana de `0.1083 s` sin instrumentación frente a `0.1542 s` instrumentado; todas las imágenes comparadas conservaron el mismo hash. Esta diferencia es evidencia de overhead piloto, no una caracterización definitiva de todos los escenarios.

## Limitaciones y trabajo pendiente

El benchmark existente aún conserva algunos agregados históricos por episodio y necesita una campaña pareada completa Baseline/Candidate sobre los 3,000 frames medidos para satisfacer el criterio G sin usar sólo un frame por episodio. El p95 de campaña debe consolidarse directamente sobre muestras de frames, no como p95 de p95 por episodio. La separación RSS por episodio requeriría procesos independientes o una instrumentación de RSS actual con alcance claramente delimitado.

Por esas limitaciones, este documento no declara validada la percepción, superioridad de Candidate, generalización ni eficiencia final. La siguiente corrección recomendada es completar el benchmark pareado de todos los frames y separar el worker de cada episodio para memoria comparable. No iniciar tracking ni Perception automáticamente.

## Cierre formal F0.3-I.1 — Measurement Integrity & Benchmark Closure

Esta sección añade el cierre sin sobrescribir la historia anterior. La campaña reproducible está en `labs/patio-vision/results/f03-instrumentation-closure/` y se ejecutó offline con `python3 labs/patio-vision/closure_campaign.py --episodes 30 --frames 100 --warmup 10`.

### Implementado y verificado

- La contribución raster final se calcula por píxel con alpha normalizado y producto de opacidades posteriores. Se distinguen `written_pixels`, `visible_pixels`, `final_contribution_pixels` y `contribution_weights`; el agente se incluye como capa opaca posterior. La igualdad PPM normal/instrumentada fue `3000/3000` pares.
- El ground truth usa la contribución final privada. Las máscaras de componentes Baseline/Candidate son píxeles realmente segmentados desde los bytes, no rectángulos inventados. `bbox_iou` y `mask_iou` permanecen separados; si falta una máscara, `mask_iou` es `null`. Fusión y fragmentación son `null/unknown` sin evidencia de máscaras predichas suficientes.
- Se conservaron los umbrales `0.50` y `0.75`, los denominadores vacíos y los estados explícitos. No se añadió tracking, percepción ni capacidad cognitiva.

### Medido sobre 3.000 frames

Los percentiles del cierre se calcularon directamente sobre 3.000 muestras individuales de frames. TP/FP/FN globales son: Baseline0 `0.50 = 819/76/7`, `0.75 = 736/159/90`; Candidate experimental `0.50 = 819/79/7`, `0.75 = 733/165/93` (orden TP/FP/FN). No se interpreta esta diferencia como mejora del algoritmo.

La mediana/p95 de render normal fue `0.002900/0.003545 s`; con instrumentación `0.011310/0.015551 s`, con overhead medido por separado. `normal_pipeline_wall` suma render normal, observación, lectura, hash, ambas predicciones, ambas evaluaciones y acción, excluyendo la pasada instrumentada de verificación. Estos tiempos incluyen las etapas explicitadas en `stage-metrics.json`; no se activó `tracemalloc` en la campaña normal.

### RSS y aislamiento

Cada episodio se ejecutó en un proceso `spawn` nuevo, con warm-up incluido. `memory-report.json` conserva PID, unidad bytes y `ru_maxrss` del proceso completo. La mediana fue `34,332,672` bytes y p95 `45,617,152` bytes. La serie presenta variación creciente entre workers; por eso se publica por PID y no se presenta como una constante del algoritmo ni como RSS del proceso padre.

### Reconciliación F0.2/F0.3-I

Los resultados históricos permanecen intactos y el cierre usa las seeds históricas `[101, 211, 307, 401, 503, 601]` en ciclo reproducible. La discontinuidad con ellos se explica por el cambio de medición: antes se agregaban cajas/visibilidad y percentiles por episodio, mientras el cierre usa contribución raster alfa final, máscaras disponibles, muestras directas de frame y RSS aislado por worker. No es una mejora algorítmica atribuible a Baseline0 o Candidate. `manifest.json` y `benchmark.json` conservan HEAD, versión Python/plataforma, cámara y hashes SHA-256 de los archivos fuente.

### Veredicto

F0.3-I.1 queda **cerrado en medición e integridad del laboratorio**, con limitación explícita de que Candidate sigue siendo experimental y no se promociona. La memoria observada es atribuible a workers completos, pero su variación entre episodios requiere cautela al comparar escenarios. Se detiene el trabajo aquí; no se inicia F0.4, tracking, Perception ni módulos cognitivos.
