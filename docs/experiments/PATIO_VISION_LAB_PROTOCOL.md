# Protocolo del NÉMESIS Visual Research Lab — Patio

## Alcance F0.1

El propietario autorizó explícitamente esta fase el 2026-12-01. Sólo se implementan y validan mundo, geometría, cámara, renderer, sensor, oclusión, Baseline 0 clásico, evaluator, pruebas, benchmark e instrumentación CPU/RAM. No se implementan núcleo neuronal, memoria, aprendizaje, decisiones, metabolismo, tracking, CNN, MobileViT, Slot Attention ni integración con el producto cognitivo.

## Hipótesis iniciales

- **H1:** el baseline de color, geometría y componentes conectados ofrece una referencia interpretable para regiones visibles.
- **H2:** la abstención explícita (`unknown`) evita forzar una identidad semántica cuando la evidencia es insuficiente.
- **H3:** la misma semilla, configuración y secuencia de acciones reproducen la traza lógica y los bytes del raster.

Son hipótesis de laboratorio, no resultados validados.

## Variables y escenarios

Se varían seed, `patio-scenario/0.1`, layout, composición, paleta, posiciones, dimensiones, oclusores, orientación, resolución, radio, FOV y acciones. `SceneState.create()` valida límites del mundo, paredes y dimensiones. Las formas, colores, movilidad y opacidad son atributos del estado oculto; el color no es una etiqueta de categoría.

Las particiones `development`, `validation` y `sealed evaluation` se separan por semillas y composiciones completas, nunca por frames del mismo episodio. La evaluación sellada reserva semillas, layouts, posiciones, tamaños, combinaciones y oclusiones que no se usan para ajustar el baseline. La campaña ejecutada aquí es evidencia de desarrollo/validación, no una evaluación sellada.

## Flujo e integridad

El flujo obligatorio es `WORLD → RENDERER → SENSOR → AGENT/BASELINE → EVALUATOR → METRICS`. El renderer genera PPM P6 RGB. El sensor entrega una observación 0.2 y recupera los bytes mediante una referencia de nombre local validada; comprueba traversal, directorio autorizado y SHA-256. Baseline 0 recibe la observación y los bytes, no una ruta del mundo. `sensor/` contiene raster y observaciones; `private/` contiene manifiesto, eventos, predicciones y resumen.

La separación de directorios es una frontera experimental y no un sandbox de seguridad contra código arbitrario. Un proceso con permisos del sistema podría leer otros archivos. El evaluator conserva ground truth fuera de la observación y no se contabiliza como coste del agente.

## Geometría y oclusión

La cámara aplica simultáneamente alcance, FOV, orientación cardinal, límites del raster, paredes y objetos opacos. El objetivo se excluye de la consulta de oclusores. El renderer usa una máscara geométrica completa por entidad y orden de capas determinista; `alpha` regula transparencia visual y `opaque` regula bloqueo de rayos. El evaluator calcula cajas de las celdas visibles y mantiene separados `visible`, `partially-occluded`, `occluded` y `out-of-range`.

## Baseline 0 y evaluator

Baseline 0 usa segmentación por color de fondo, componentes conectados 4-conectados y descriptores geométricos. No recibe ground truth ni nombres de clase y no atribuye clasificación semántica. El evaluator usa regiones visibles, matching uno-a-uno global y umbrales predefinidos IoU `0.50` y `0.75`. Reporta precision, recall, TP, FP, FN, IoU, cobertura, abstenciones y condiciones de visibilidad. El algoritmo no se ajusta cambiando umbrales después de ver los resultados.

## Reproducibilidad y recursos

Cada corrida privada conserva `run_id`, contrato, seed, escenario, cámara, número de frames, truth hash privado, hashes de configuración/observaciones/replay y resultados. La observación nunca contiene seed, IDs, clases, coordenadas globales, máscaras ni truth hash. Se reportan por separado wall time, CPU de render, CPU de percepción, tiempo del evaluator, latencia p50/p95, render-FPS, pipeline-FPS, RSS, tamaño de observación y métricas de capacidad. RSS se expresa en bytes cuando `resource.ru_maxrss` está disponible; si la plataforma no lo permite debe declararse como ausente.

## Campañas

La campaña histórica piloto se conserva con:

```bash
python3 labs/patio-vision/benchmark.py --campaign pilot --seeds 7,11,19 --frames 5 --out /tmp/patio-f01-pilot
```

No se presenta su p95 como caracterización estable. La campaña F0.1 exige y valida al menos 30 episodios, 100 frames medidos por episodio y warm-up positivo separado:

```bash
python3 labs/patio-vision/benchmark.py --campaign f01 --seeds 101,211,307,401,503,601 --out /tmp/patio-f01-diverse
```

Cada episodio usa seed derivada, composición/variante versionada y acciones `look`, `move` y `wait`. Se conservan resultados individuales y agregados por episodio. El benchmark falla si se solicitan menos de 30 episodios, menos de 100 frames o warm-up no positivo.

## Resultado F0.1 medido el 2026-12-01

La suite ampliada contiene 17 pruebas y pasó completa. La campaña F0.1 final ejecutada tuvo 30 episodios, 100 frames medidos y 10 frames de warm-up por episodio. Precision mediana fue `0.5`, recall mediano `0.2`, IoU mediano `1.0`, p95 de render mediano aproximadamente `0.002643 s`, p95 de percepción mediano aproximadamente `0.003266 s`, render-FPS mediano aproximadamente `401.90`, pipeline-FPS mediano aproximadamente `176.31` y RSS mediana `22,216,704 bytes`. CPU de render mediana fue `0.248842 s`, CPU de percepción mediana `0.318793 s` y evaluator mediano `0.012993 s` por episodio.

El resultado es negativo en capacidad suficiente para cerrar la interpretación: el baseline produce regiones con geometría correcta cuando acierta, pero pierde cobertura en composiciones y movimientos diversos. No es una validación de visión general. La campaña histórica piloto anterior también debe conservarse como piloto, no como evidencia final.

## Controles de cierre

1. Ejecutar determinismo y replay byte-a-byte.
2. Verificar observación sin datos privilegiados.
3. Probar raster pixel-level detrás de paredes y cajas opacas.
4. Probar que el objetivo no se auto-ocluye.
5. Rechazar contrato, hash, imagen, ruta absoluta y traversal inválidos.
6. Confirmar matching global y umbrales fijos.
7. Separar filesystem experimental de la afirmación de seguridad.
8. Ejecutar campaña F0.1 completa y reportar fallos.
9. No presentar resultados externos ni resultados del baseline como cognición.
