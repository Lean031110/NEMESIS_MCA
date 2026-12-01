# Protocolo del NÉMESIS Visual Research Lab — Patio

## Hipótesis iniciales

- **H1:** el baseline de color, geometría y componentes conectados ofrece una referencia interpretable y reproducible para regiones visibles.
- **H2:** la abstención explícita (`unknown`) reduce falsos positivos en oclusiones frente a forzar una etiqueta.
- **H3:** la misma semilla, configuración y secuencia de acciones reproducen la traza lógica y los bytes del raster.

Son hipótesis de laboratorio, no resultados validados.

## Variables

Se varían semilla, layout, paleta, posiciones, oclusores, orientación, resolución y secuencia de acciones. Se mantienen constantes la versión del mundo, contrato, algoritmo, hardware y configuración de evaluación dentro de cada comparación.

## Particiones

`train`, `validation` y `test` se separan por semillas y composiciones completas, nunca por frames del mismo episodio. El MVP determinista no entrena modelos, pero conserva las particiones para que los futuros adaptadores no filtren escenarios.

## Baseline 0

El baseline extrae regiones por coincidencia de colores no pertenecientes al fondo, componentes conectados 4-conectados y descriptores geométricos. No recibe ground truth ni nombres de clase. La evaluación compara regiones con el ground truth fuera del canal de observación.

## Métricas

Se reportan cobertura de regiones, precisión de correspondencia cuando existe referencia, error de localización, IoU, tasa de abstención, errores ante oclusión, latencia, RSS, tamaño de observación, número de muestras, seed y hash de configuración. No se colapsan capacidad y coste en una única puntuación.

## Reproducibilidad

Cada ejecución conserva `run_id`, commit, versión, semilla, configuración, hash de escena, hash de replay, número de frames, resultados, tiempo y limitaciones. Dos ejecuciones idénticas deben producir el mismo JSON de resumen y los mismos bytes de imagen.

## Controles

1. Ejecutar smoke test de determinismo.
2. Verificar que la observación no contiene IDs ni etiquetas.
3. Ejecutar el evaluador sólo sobre ground truth separado.
4. Mantener `occluded`, `unknown` y `out-of-range` distintos.
5. No descargar checkpoints ni depender de servicios remotos.
6. Reportar resultados negativos y límites.

## Benchmark F0 y particiones operativas

`development`, `validation` y `sealed evaluation` se separan por semillas y composiciones completas. La evaluación sellada debe reservar semillas, layouts, posiciones, tamaños, combinaciones de objetos, paletas y oclusiones que no se hayan usado para ajustar el baseline. Cambiar sólo el color de una escena no constituye diversidad suficiente.

La corrida conserva commit, seed, episodio, contrato, resolución, radio, FOV, orientación, acciones, hashes de imágenes y configuración. El runner separa render, percepción y evaluación; el tiempo del evaluator no se contabiliza como coste del agente.

Las métricas mínimas son precisión, recall, IoU, cobertura/error de regiones y abstención por condición de cobertura. Tracking añadirá fragmentación e ID switches cuando exista una implementación temporal. Recursos se reportan por separado: latencia p50/p95, FPS, RSS máxima, CPU y tamaño de observación. También se reportan hashes, igualdad byte-a-byte y variación entre seeds.

## Resultado F0 medido el 2026-12-01

En la corrida final con seeds `7, 11, 19` y 5 frames por seed, Baseline 0 obtuvo precisión mediana 1.0 y recall mediano 1.0 en la escena sintética controlada; el IoU mediano fue 0.5. La mediana de p95 de render fue aproximadamente 0.002020 s y la de percepción aproximadamente 0.003366 s. La RSS mediana fue 19,087,360 bytes. Estos valores describen esta implementación y entorno, no validan percepción general ni constituyen un presupuesto universal.

La evidencia negativa también queda registrada: el baseline no identifica clases semánticas, puede unir regiones conectadas del mismo color, no implementa tracking ni ID switches y su matching depende de geometría del evaluator. No se autoriza avanzar a CNN, MobileViT, Slot Attention o núcleo cognitivo a partir de esta corrida.
