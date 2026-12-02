# Contrato de percepción visual — Patio

**Versión:** `patio-vision/0.2`

## Entrada autorizada al agente

```json
{
  "contract": "patio-vision/0.2",
  "world_id": "patio-lab-0",
  "episode_id": "episode-001",
  "tick": 0,
  "camera": {"width": 96, "height": 64, "orientation": "N", "radius": 6, "fov": 90},
  "image_ref": "frame-0000.ppm",
  "image_sha256": "<sha256 de los bytes PPM RGB>",
  "events": [],
  "provenance": {"sensor": "rgb-local", "renderer": "pixel-v1", "format": "ppm-p6-rgb"}
}
```

El agente puede recuperar los bytes RGB mediante la interfaz del sensor usando `image_ref`; el hash permite comprobar procedencia e integridad. La imagen es la única fuente visual en la condición RGB. `tick`, episodio, resolución, orientación, radio, FOV y procedencia no codifican el estado oculto. El contrato no entrega semilla, IDs internos, clases verdaderas, coordenadas globales, bounding boxes, máscaras del evaluator, hash del estado verdadero ni estado completo del simulador.

## Visibilidad y ausencia

La cámara local aplica alcance y FOV. El evaluador separado calcula visibilidad geométrica mediante rayos discretos y distingue `visible`, `partially-occluded`, `occluded`, `out-of-range` y `absent`. El agente sólo recibe la imagen y no recibe esas etiquetas. Ausencia de evidencia no equivale a evidencia de ausencia.

## Salidas candidatas de percepción

Una implementación perceptiva puede producir regiones, descriptores, movimiento, tracks, incertidumbre y abstención. Estas salidas son hipótesis de módulos de percepción, no hechos del mundo. Cada predicción debe indicar versión del algoritmo, observación de origen, confianza no calibrada o intervalo, y motivo de rechazo cuando sea `unknown` o `insufficient_evidence`.

## Límites de información

El evaluator utiliza ground truth mediante una interfaz separada. El adaptador del agente no importa `SceneState` ni consulta el almacén oculto. Las pruebas de fuga comprueban que las observaciones serializadas no contienen seed, IDs, clases, coordenadas globales o truth hash, y que un algoritmo externo puede operar con la interfaz de observación sin importar el mundo. El layout `sensor/` y `private/` separa artefactos por contrato, pero no es un sandbox de seguridad contra código arbitrario: un proceso con permisos del sistema podría leer otros archivos. Esta limitación se documenta explícitamente.

## Errores y versionado

Errores de sensor, resolución inválida, imagen corrupta, contrato incompatible, acción rechazada y replay inconsistente son eventos explícitos. Cambiar la geometría, paleta, semántica de oclusión, formato de imagen o campos del contrato incrementa la versión menor o mayor según compatibilidad. Un benchmark debe abortar si mezcla versiones incompatibles.

## Criterio de promoción

Ninguna representación se promueve por mejorar una reconstrucción o una demostración aislada. Debe mejorar una métrica operacional predefinida o reducir coste bajo el mismo replay, con determinismo, particiones selladas y ausencia auditada de fuga. Este contrato no autoriza implementar el núcleo cognitivo ni modelos neuronales.
