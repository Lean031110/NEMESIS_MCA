# NÉMESIS Visual Research Lab — Patio: CNN compactas para CPU

**Fecha de acceso de las fuentes:** 2026-12-01  
**Alcance:** MobileNetV3, convoluciones depthwise separable, cuantización y resolución para un mundo 2D pixel-art CPU-first, determinista y sin ground truth. No se modificó código ni ningún archivo existente.

## Conclusión operativa

La opción inicial más defendible para Patio es una CNN tipo **MobileNetV3-Small**, con convoluciones depthwise separable y un punto de partida de **alpha 0.75 o 1.0**, evaluada a **96×96 y 128×128** antes de considerar 160×160. La reducción de resolución y el alpha deben tratarse como perillas separadas: la resolución reduce el coste espacial, mientras que alpha reduce canales; ambas pueden dañar señales visuales distintas. Esta propuesta es una **hipótesis de diseño**, no una cifra de rendimiento garantizada.

Para despliegue CPU, la ruta preferida es cuantización **int8 de pesos y activaciones**, calibrada con un conjunto representativo que cubra las distribuciones de observaciones de Patio. Conviene mantener una variante float32 de referencia y medir exactitud proxy, estabilidad temporal, latencia, memoria y consistencia determinista. La documentación actual de Google advierte que la cuantización post-entrenamiento durante la conversión TensorFlow Lite está deprecada y remite a LiteRT Quantizer; por tanto, el laboratorio debe fijar explícitamente el runtime y la herramienta de cuantización usados en sus experimentos [4] [5].

## Hechos verificables

1. **MobileNetV1 factoriza una convolución estándar en dos pasos.** La convolución depthwise aplica un filtro separado a cada canal de entrada; la convolución pointwise 1×1 mezcla los canales resultantes. Para kernel `D_K`, entrada `M` canales, salida `N` canales y mapa espacial `D_F×D_F`, el paper da el coste estándar `D_K² M N D_F²` y el separable `D_K² M D_F² + M N D_F²`; para kernels 3×3 reporta entre 8 y 9 veces menos cómputo que la convolución estándar, con una pequeña reducción de precisión en sus experimentos [1]. Esto describe operaciones y resultados del estudio original, no una garantía de igual aceleración en cualquier CPU.

2. **MobileNetV3 fue diseñado con hardware en el circuito de búsqueda.** El artículo combina búsqueda de arquitectura consciente de plataforma (NAS), NetAdapt y cambios de diseño; define MobileNetV3-Large para recursos altos y MobileNetV3-Small para recursos bajos [2]. El artículo reporta, bajo su protocolo, que Large es 3.2 puntos porcentuales más precisa en ImageNet y 20% más rápida que MobileNetV2, mientras Small es 6.6 puntos más precisa que un MobileNetV2 de latencia comparable [2]. Son comparaciones del paper sobre ImageNet y hardware/protocolo concretos, no evidencia directa para Patio.

3. **La arquitectura V3 usa bloques inverted-residual con depthwise, pointwise, SE y hard-swish en posiciones específicas.** El paper explica que MobileNetV3 combina expansión 1×1, convolución depthwise, proyección 1×1 y conexiones residuales cuando coinciden los canales; integra squeeze-and-excitation y reemplaza sigmoid/swish por hard-sigmoid/hard-swish para reducir coste y problemas de precisión fija [2]. El artículo afirma que hard-swish no mostró diferencia de precisión discernible en sus experimentos y que tiene ventajas de despliegue, pero también reconoce un coste de latencia que depende de la implementación [2].

4. **Resolución y multiplicador de canales son controles de coste distintos.** En los experimentos de MobileNetV3 se probaron multiplicadores 0.35, 0.5, 0.75, 1.0 y 1.25 con resolución fija 224, y resoluciones 96, 128, 160, 192, 224 y 256 con multiplicador fijo 1.0 [2]. El paper dice que la resolución ofrecía un trade-off mejor que el multiplicador en sus curvas, pero advierte que detección y segmentación suelen exigir mayor resolución y que la resolución no siempre puede tratarse como parámetro libre [2]. Para Patio, 96/128 son candidatos de experimento, no valores demostrados óptimos.

5. **Las latencias publicadas no son una medida universal de CPU.** MobileNetV3 midió latencia con TFLite Benchmark Tool, batch 1 y un único núcleo grande de teléfonos Google Pixel; explícitamente no reportó inferencia multinúcleo porque no la consideró práctica para su caso móvil [2]. La tabla de Keras conserva esa naturaleza de referencia: por ejemplo, MobileNetV3-Small 1.0 a 224 aparece con 66M MACs, 2.9M parámetros, 68.1% Top-1 y 15.8 ms en “Pixel1 CPU” [6]. Estos números no deben extrapolarse a la CPU del laboratorio sin benchmark local.

6. **La cuantización int8 puede reducir memoria y permitir aritmética entera, pero requiere calibración para activaciones.** El trabajo de Jacob et al. propone cuantización y entrenamiento co-diseñados para inferencia sólo entera; afirma que cuantizar pesos y activaciones a int8 logra una reducción de memoria cercana a 4× frente a float32 y mejora el compromiso latencia-precisión de MobileNets en CPUs ARM en sus experimentos [3]. La documentación de Google AI Edge indica que la cuantización entera convierte valores float32 a enteros fijos de 8 bits y que la cuantización completa requiere un `RepresentativeDataset` para estimar rangos dinámicos [5]. La calidad final depende de la distribución de calibración y de que todas las operaciones tengan una implementación cuantizada.

7. **La documentación oficial distingue cuantización de pesos de cuantización completa.** La guía de optimización de TensorFlow dice que cuantizar pesos a int8 suele recomendarse para ejecución CPU, mientras que cuantizar pesos y activaciones puede mejorar latencia, procesamiento y consumo; la segunda modalidad requiere un pequeño conjunto representativo [4]. La misma página avisa que la cuantización post-entrenamiento dentro del conversor TensorFlow Lite está deprecada y remite a LiteRT Quantizer [4].

8. **La API oficial acepta resoluciones distintas de 224, pero sus checkpoints ImageNet tienen restricciones prácticas.** `tf.keras.applications.MobileNetV3Small` documenta que `input_shape` puede ser, por ejemplo, `(160, 160, 3)` cuando no se usa la forma por defecto, y que alpha controla proporcionalmente los filtros [6]. Para pesos ImageNet, la API documenta alpha 0.75 o 1.0 en modelos no minimalistic; también documenta el rango de entrada y el preprocesado incluido por defecto [6]. Cambiar a 96/128 debe validarse como transferencia/reentrenamiento y no asumirse equivalente a un checkpoint entrenado a 224.

## Limitaciones y lectura para Patio

El trabajo de MobileNetV3 optimiza clasificación ImageNet, detección COCO y segmentación Cityscapes. Patio es un entorno 2D pixel-art con un agente sin ground truth; por ello, Top-1 de ImageNet no es una métrica suficiente. La hipótesis relevante es que una CNN compacta puede producir embeddings, estados visuales o scores de eventos útiles, pero eso debe evaluarse con señales indirectas: consistencia ante replays idénticos, estabilidad frente a pequeñas perturbaciones, capacidad de separar estados diseñados, coste por frame y memoria.

Las convoluciones depthwise separable reducen MACs y parámetros teóricos, pero la latencia real también depende de kernels optimizados, layout de memoria, tamaño de caché, hilos y runtime. Un modelo con menos MACs puede no ser más rápido si el backend no optimiza depthwise, SE o hard-swish. La determinación debe medirse con un harness fijo: misma CPU, afinidad de hilos, batch 1, warm-up documentado, número de repeticiones, versión del runtime y control de reloj si es posible.

La cuantización int8 no es automáticamente inocua. Activaciones de pixel-art pueden tener rangos muy distintos entre escenas, UI, iluminación o estados discretos; un conjunto de calibración estrecho puede saturar observaciones fuera de distribución. Para un agente sin ground truth se necesita conservar una comparación float32 y comprobar que la cuantización no altera decisiones, rankings o transiciones de estado en replays deterministas.

## Recomendación concreta

1. Construir una matriz experimental mínima, sin descargar modelos pesados en esta fase: MobileNetV3-Small con alpha 0.75 y 1.0, y entradas 96×96 y 128×128. Añadir 160×160 sólo si 96/128 pierden información visual relevante. Mantener un baseline float32 y una variante int8 completa.
2. Usar un recorte/reescalado determinista y documentar si se conserva el pixel-art con nearest-neighbor o si se aplica otro filtro. El filtro debe ser parte del contrato de entrada; no mezclar calibración y evaluación con preprocesados distintos.
3. Calibrar int8 con muestras representativas de todas las escenas y estados disponibles. Si no existe ground truth, registrar métricas proxy predefinidas: acuerdo float32-int8 por frame, acuerdo de eventos, estabilidad del embedding, latencia p50/p95, memoria y variación entre replays idénticos.
4. Medir en la CPU objetivo con batch 1 y un solo hilo como primera condición comparable con el protocolo de MobileNetV3, y repetir con el número de hilos de producción. No adoptar las cifras Pixel del paper como objetivo de producto.
5. Elegir la configuración por un presupuesto explícito: por ejemplo, primero cumplir latencia y determinismo; después maximizar separación/estabilidad de estados. Si 96×96 falla por pérdida de detalles pequeños, subir resolución antes de aumentar alpha; si la información es suficiente pero el coste es alto, reducir alpha. Esta regla es una hipótesis de decisión que debe comprobarse con los replays de Patio.

## Referencias

[1]: https://arxiv.org/html/1704.04861v1 "MobileNets: Efficient Convolutional Neural Networks for Mobile Vision Applications (2017)"

[2]: https://arxiv.org/html/1905.02244v5 "Searching for MobileNetV3 (2019)"

[3]: https://openaccess.thecvf.com/content_cvpr_2018/html/Jacob_Quantization_and_Training_CVPR_2018_paper.html "Quantization and Training of Neural Networks for Efficient Integer-Arithmetic-Only Inference (CVPR 2018)"

[4]: https://www.tensorflow.org/model_optimization/guide/quantization/post_training "Post-training quantization — TensorFlow Model Optimization (documentación oficial, consultada 2026-12-01)"

[5]: https://developers.google.com/edge/litert/conversion/tensorflow/quantization/post_training_integer_quant "Post-training integer quantization — Google AI Edge LiteRT (documentación oficial, consultada 2026-12-01)"

[6]: https://www.tensorflow.org/api_docs/python/tf/keras/applications/MobileNetV3Small "tf.keras.applications.MobileNetV3Small — TensorFlow API (documentación oficial, consultada 2026-12-01)"

[7]: https://www.tensorflow.org/api_docs/python/tf/keras/layers/SeparableConv2D "tf.keras.layers.SeparableConv2D — TensorFlow API (documentación oficial, consultada 2026-12-01)"
