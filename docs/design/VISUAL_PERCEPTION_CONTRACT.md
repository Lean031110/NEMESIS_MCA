# Contrato de percepción visual — Patio

**Versión:** `patio-vision/0.1`

## Entrada autorizada al agente

```json
{
  "contract": "patio-vision/0.1",
  "world_id": "patio-lab-0",
  "tick": 0,
  "seed": 7,
  "camera": {"width": 96, "height": 64, "orientation": "N"},
  "image": "<bytes RGB raster, canal del sensor>",
  "events": [],
  "provenance": {"sensor": "rgb-local", "renderer": "pixel-v0"}
}
```

La imagen es la única fuente visual en la condición RGB. `tick`, resolución, orientación y procedencia no contienen el estado oculto. El agente no recibe IDs, clases, coordenadas globales, bounding boxes, máscaras de evaluación, affordances, propiedades ocultas ni el estado completo del simulador.

## Salidas candidatas de percepción

Una implementación perceptiva puede producir regiones, descriptores, movimiento, tracks, incertidumbre y abstención. Estas salidas son hipótesis de módulos de percepción, no hechos del mundo. Cada predicción debe indicar versión del algoritmo, observación de origen, confianza no calibrada o intervalo, y motivo de rechazo cuando sea `unknown` o `insufficient_evidence`.

## Límites de información

El evaluador utiliza ground truth mediante una interfaz separada. Ningún adaptador de agente puede importar `SceneState` ni consultar el almacén oculto. Las pruebas de fuga deben intentar inferir variables no visibles desde observaciones autorizadas y deben quedar fuera de los datos de entrenamiento.

## Errores y versionado

Errores de sensor, resolución inválida, acción rechazada y replay inconsistente son eventos explícitos. Cambiar la geometría, paleta, semántica de oclusión, formato de imagen o campos del contrato incrementa la versión menor o mayor según compatibilidad. Un benchmark debe abortar si mezcla versiones incompatibles.

## Criterio de promoción

Ninguna representación se promueve por mejorar una reconstrucción o una demostración aislada. Debe mejorar una métrica operacional predefinida o reducir coste bajo el mismo replay, con determinismo y ausencia auditada de fuga.
