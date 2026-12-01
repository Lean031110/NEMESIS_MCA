# NÉMESIS WORLD — El Patio: Patio-Lab 0

**Estado:** especificación experimental implementable, separada del producto y del núcleo cognitivo.

## Objetivo

Patio-Lab 0 es un microentorno 2D cenital y determinista para estudiar percepción visual bajo CPU. Tiene una habitación conectada a un patio, un agente, obstáculos estáticos, oclusiones reproducibles y pocos objetos con diferencias de forma, color, tamaño y movilidad. El laboratorio no implementa cognición, memoria ni aprendizaje general.

## Geometría

La escena usa una cuadrícula rectangular de celdas. Las paredes son sólidas; una abertura conecta la habitación con el patio. El agente ocupa una celda y la cámara produce una ventana raster local centrada en él, con orientación cardinal. La escala de render es fija dentro de cada experimento.

El layout por defecto es una habitación de 12×8 celdas unida por una abertura de 2 celdas a un patio de 12×8. Una caja y un muro bajo crean oclusiones deliberadas. El renderer es una presentación: el evaluador conserva el estado verdadero por separado.

## Familias de objetos

1. **Pelotas:** pequeñas, circulares y móviles; variación de color y radio.
2. **Cajas:** rectangulares, grandes y desplazables; pueden ocultar objetos pequeños.
3. **Vasos:** pequeños, con silueta diferenciable y estado lleno/vacío oculto al agente hasta una acción observable.
4. **Llaves:** pequeñas y alargadas; sirven para probar detalle y distractores.
5. **Plantas:** grandes, estáticas y con forma irregular; sirven como obstáculo/oclusor.

El agente no recibe la familia, ID, coordenada verdadera ni atributos ocultos. El evaluador sí los conserva para medir localización, oclusión y fugas.

## Acciones y reglas

El laboratorio expone propuestas `look`, `move`, `approach`, `take`, `drop`, `use` y `wait`. El mundo valida precondiciones y devuelve un resultado. La implementación inicial sólo necesita `look`, `move` y `wait`; las demás permanecen como extensiones versionadas. Una acción nunca escribe directamente en el estado.

## Cámara y sensor

El sensor entrega una imagen RGB de la ventana autorizada y metadatos no privilegiados: versión de contrato, tick, resolución, orientación y procedencia. No entrega etiquetas, bounding boxes, IDs, coordenadas globales ni estados internos. La condición estructurada y las representaciones intermedias son variantes experimentales separadas, no parte de la observación RGB por defecto.

## Oclusión

La visibilidad se calcula por rayos discretos desde el centro de la cámara hacia las celdas observadas. Una pared o un objeto opaco puede marcar una región como `occluded`; la ausencia de evidencia no se convierte en `absent`. El mismo layout y semilla producen la misma máscara de oclusión.

## Determinismo y replay

La semilla se divide por subsistemas (`world`, `objects`, `camera`). El manifiesto conserva configuración, semilla, versión y hashes. Misma configuración y mismas acciones producen la misma traza lógica y los mismos bytes PPM. El replay se guarda como JSONL y no contiene el ground truth destinado sólo al evaluador.

## Fuera de alcance

No incluye ciudad, NPCs, diálogo libre, clima complejo, física continua, economía, aprendizaje general, memoria, personalidad, conciencia, decisiones autónomas de producción ni integración con el núcleo cognitivo.

## Etapas posteriores

- **Lab 0.1:** tracking temporal geométrico y oclusión en secuencias.
- **Lab 0.2:** comparación RGB, sensor estructurado y representación intermedia bajo el mismo replay.
- **Lab 0.3:** algoritmos aprendidos compactos, sólo con benchmark de coste y splits sellados.
- **Lab 1:** acciones de percepción activa y experimentos de composición; requiere cierre del protocolo anterior.
