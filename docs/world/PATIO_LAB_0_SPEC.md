# NÉMESIS WORLD — El Patio: Patio-Lab 0

**Estado:** especificación experimental implementable, separada del producto y del núcleo cognitivo.

## Objetivo

Patio-Lab 0 es un microentorno 2D cenital y determinista para estudiar percepción visual bajo CPU. Tiene una habitación conectada a un patio, un agente, obstáculos estáticos, oclusiones reproducibles y pocos objetos con diferencias de forma, color, tamaño y movilidad. El laboratorio no implementa cognición, memoria ni aprendizaje general.

## Geometría

La escena usa una cuadrícula rectangular de celdas. Las paredes son sólidas; una abertura conecta la habitación con el patio. El agente ocupa una celda y la cámara produce una ventana raster local centrada en él, con orientación cardinal. La escala de render es fija dentro de cada experimento.

El layout por defecto es una habitación de 12×8 celdas unida por una abertura de 2 celdas a un patio de 12×8. Una caja y un muro bajo crean oclusiones deliberadas. `patio-scenario/0.1` versiona variantes de layout y composición independientes de la seed. El renderer `pixel-v1` es una presentación con máscaras geométricas por entidad; el evaluador conserva el estado verdadero por separado.

## Familias de objetos

1. **Pelotas:** pequeñas, circulares y móviles; variación de color y radio.
2. **Cajas:** rectangulares, grandes y desplazables; pueden ocultar objetos pequeños.
3. **Vasos:** pequeños, con silueta diferenciable y estado lleno/vacío oculto al agente hasta una acción observable.
4. **Llaves:** pequeñas y alargadas; sirven para probar detalle y distractores.
5. **Plantas:** grandes, estáticas y con forma irregular; sirven como obstáculo/oclusor.

El agente no recibe la familia, ID, coordenada verdadera ni atributos ocultos. El evaluador sí los conserva para medir localización, oclusión y fugas. `opaque` controla si una entidad bloquea rayos y `alpha` controla su transparencia visual; no son campos sensoriales.

## Acciones y reglas

El laboratorio expone propuestas `look`, `move`, `approach`, `take`, `drop`, `use` y `wait`. El mundo valida precondiciones y devuelve un resultado. La implementación inicial sólo necesita `look`, `move` y `wait`; las demás permanecen como extensiones versionadas. Una acción nunca escribe directamente en el estado.

## Cámara y sensor

El sensor entrega una imagen RGB real de una ventana local de 96×64 píxeles, con FOV de 90 grados, radio configurable y orientación N/S/E/O. El contrato `patio-vision/0.2` referencia los bytes mediante `image_ref` e `image_sha256`, además de tick, episodio, resolución, orientación y procedencia. No entrega semillas, etiquetas, bounding boxes, IDs, coordenadas globales, hash del estado verdadero ni estados internos. La condición estructurada y las representaciones intermedias son variantes experimentales separadas, no parte de la observación RGB por defecto.

## Oclusión

La visibilidad se calcula mediante línea de visión discreta tipo Bresenham desde el agente hacia cada celda del objeto. La cámara aplica primero radio y FOV; después una pared u objeto opaco puede bloquear el rayo. El evaluador distingue `visible`, `partially-occluded`, `occluded`, `out-of-range` y `absent`; el sensor no entrega esas etiquetas al agente. La ausencia de evidencia no se convierte en `absent`.

## Determinismo y replay

La semilla se divide por subsistemas (`world`, `objects`, `camera`) y se combina con una configuración de escenario versionada. El manifiesto privado conserva configuración, semilla, versión y hashes; la observación no. Misma configuración y mismas acciones producen la misma traza lógica y los mismos bytes PPM. `sensor/` contiene raster/observaciones y `private/` contiene manifiesto/replay/predicciones. Esta separación organiza el experimento, pero no constituye un sandbox de seguridad.

## Fuera de alcance

No incluye ciudad, NPCs, diálogo libre, clima complejo, física continua, economía, aprendizaje general, memoria, personalidad, conciencia, decisiones autónomas de producción ni integración con el núcleo cognitivo.

## Etapas posteriores

- **Lab 0.1:** tracking temporal geométrico y oclusión en secuencias.
- **Lab 0.2:** comparación RGB, sensor estructurado y representación intermedia bajo el mismo replay.
- **Lab 0.3:** algoritmos aprendidos compactos, sólo con benchmark de coste y splits sellados.
- **Lab 1:** acciones de percepción activa y experimentos de composición; requiere cierre del protocolo anterior.
