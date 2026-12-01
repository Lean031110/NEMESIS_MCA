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
