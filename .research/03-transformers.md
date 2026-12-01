# NÉMESIS Visual Research Lab — Patio
## Transformers visuales ligeros: ViT, MobileViT, híbridos y coste de tokens

**Fecha de acceso de las fuentes:** 2026-12-01  
**Alcance:** revisión bibliográfica y de documentación/repositorios oficiales sobre Vision Transformer (ViT), MobileViT, variantes de atención lineal y diseños híbridos orientados a dispositivos con recursos limitados. No se implementó código ni se descargaron modelos pesados. La evidencia de los artículos procede principalmente de ImageNet, COCO, PASCAL VOC, TPU o teléfonos concretos; no demuestra rendimiento en Patio.

## Conclusión operativa

Para un mundo 2D pixel-art, CPU-first, determinista y sin ground truth, un ViT global “puro” no debe ser el primer baseline. Su atención global estándar escala cuadráticamente con el número de tokens, y el trabajo original advierte que los ViT tienen menos sesgos inductivos visuales que una CNN y pueden generalizar peor cuando se entrenan con datos insuficientes [1]. Eso encaja mal con un laboratorio pequeño, con observaciones discretas y presupuesto de cómputo limitado.

La opción experimental más defendible es comparar un **híbrido CNN–Transformer de baja resolución**, empezando por una configuración tipo MobileViT-Small o un híbrido aún más conservador, contra el baseline CNN de `.research/02-cnn.md`. MobileViT conserva convoluciones para localidad y usa Transformers en mapas de características para relaciones globales; su propio artículo muestra que el tamaño de parche y la resolución intermedia cambian tanto el coste como la latencia [2]. Como segunda rama, MobileViTv2 sustituye la multi-head self-attention por atención separable lineal en el número de tokens, pero la afirmación de eficiencia debe medirse en la CPU concreta de Patio: reducir FLOPs o cambiar la complejidad asintótica no garantiza menor latencia si aumenta el tráfico de memoria o introduce operaciones poco optimizadas [3].

La hipótesis de trabajo no es que un Transformer sea “más inteligente” que una CNN. Es que una pequeña cantidad de mezcla global podría ayudar a distinguir configuraciones espaciales o estados visuales que no se separan bien con localidad estricta, siempre que se limite el número de tokens y se mantengan salidas auditables. Esa hipótesis debe competir contra CNN y contra reglas clásicas, no aceptarse por las métricas publicadas en ImageNet.

## Hechos verificables

1. **ViT convierte la imagen en una secuencia de parches y aplica atención global.** El artículo original divide la imagen en parches, proyecta cada parche a un vector y procesa la secuencia con un Transformer. Una atención a nivel de píxel sería cuadrática en el número de píxeles; el uso de parches reduce la longitud de la secuencia, pero mantiene la atención global entre los tokens resultantes [1]. El artículo también reporta que, sin suficiente preentrenamiento o regularización, ViT puede quedar por debajo de ResNet de tamaño comparable; su ventaja aparece con preentrenamiento a gran escala. Esto es un resultado de sus experimentos, no una garantía para datos sintéticos pequeños.

2. **La atención estándar tiene un coste cuadrático en tokens.** Para `N` tokens y dimensión de características `D`, la literatura citada por MobileViTv2 expresa el coste dominante de la self-attention multi-cabeza como `O(N²D)` [3]. Por tanto, duplicar la longitud de la secuencia puede multiplicar aproximadamente por cuatro la parte cuadrática de la atención, aunque el coste total de la red también incluye proyecciones, MLP, convoluciones, normalización y movimiento de memoria. El número de tokens debe registrarse por etapa, no sólo a nivel de entrada.

3. **MobileViT es un híbrido que combina localidad convolucional y mezcla global.** Su bloque aplica convoluciones sobre una representación local, la reorganiza en `N` parches de `P = h×w` posiciones y aplica el Transformer sobre relaciones entre parches para cada posición correspondiente; luego vuelve a plegar la representación y la fusiona con la rama convolucional [2]. El artículo describe este diseño como “transformers as convolutions” y afirma que conserva sesgos espaciales de tipo convolucional mientras obtiene un campo receptivo efectivo global. Es una descripción arquitectónica, no evidencia de superioridad en pixel-art.

4. **El coste de atención de MobileViT depende de cómo se distribuyen `N` y `P`.** El artículo de MobileViT da `O(N²Pd)` para su atención y `O(N²d)` para el ViT comparable, donde `d` es la dimensión latente, `N = HW/P` es el número de parches y `P` es el número de posiciones dentro de cada parche [2]. Esto significa que variar el tamaño de parche no es un detalle cosmético: cambia la longitud de la secuencia y dónde se paga el coste. En su estudio de MobileViT-S, distintas configuraciones de tamaños de parche mantuvieron parámetros y coste teórico de atención iguales, pero produjeron tiempos y Top-1 distintos; el artículo reporta, por ejemplo, 9.85 ms/78.4 para tamaños 2,2,2 y 8.23 ms/77.6 para 4,4,4 bajo su hardware y protocolo [2]. Es evidencia de sensibilidad a la implementación y a la configuración, no un objetivo reproducible para Patio.

5. **MobileViTv2 reemplaza la atención cuadrática por atención separable de complejidad lineal en tokens.** El artículo define una atención separable con complejidad `O(k)` respecto al número de tokens `k`, usando operaciones elemento a elemento en lugar de las multiplicaciones matriciales por lotes de la MHA estándar [3]. En los experimentos publicados, un modelo de aproximadamente tres millones de parámetros alcanzó 75.6% Top-1 en ImageNet y fue reportado como 3.2 veces más rápido que MobileViT en un dispositivo móvil concreto. Estos números son resultados de ImageNet y de un teléfono/protocolo concretos; no prueban la misma relación en CPU x86/ARM, en entradas pequeñas ni en estados perceptivos sin etiquetas.

6. **La atención lineal no elimina todos los compromisos de capacidad y coste.** Mobile Attention, publicado en ICML 2024, resume el coste de la atención estándar como `O(N²D)` y el de una familia de atención lineal como `O(NDd)`, donde `d` es la dimensión por cabeza; el trabajo señala que reducir `d` favorece la latencia pero puede debilitar las subespacios aprendidos, mientras aumentarlo recupera capacidad a costa de cómputo [4]. Por tanto, “lineal” describe la dependencia asintótica, no una promesa automática de mejor calidad, menor memoria o menor tiempo absoluto.

7. **La latencia real depende de operadores y del hardware, no sólo de FLOPs.** EfficientFormer identifica el patch embedding con convoluciones grandes como posible cuello de botella en móviles, y observa que reshape, normalización, soporte del compilador y activaciones pueden dominar diferencias de latencia [5]. También propone stems convolucionales de `3×3` y una organización que mantiene dimensiones consistentes. El repositorio oficial de Apple CVNets confirma que MobileViT, MobileViTv2 y ViT están disponibles como modelos soportados, pero la disponibilidad del código no convierte sus benchmarks en una medición del laboratorio [6].

## Limitaciones y lectura para Patio

**Datos y objetivo.** Los resultados principales de ViT/MobileViT se obtienen con tareas supervisadas y datasets grandes, sobre todo ImageNet. Patio es un entorno generado o controlado, con pixel-art, agente sin ground truth y posible interés en estados, eventos, memoria y estabilidad temporal. No se debe usar Top-1 de ImageNet como sustituto de percepción útil. La salida de cualquier encoder debe conservar señales de confianza, estabilidad y rechazo; una representación no debe convertirse automáticamente en una verdad semántica.

**Pixel-art.** Los parches grandes pueden mezclar bordes, colores y sprites pequeños; los parches muy pequeños disparan `N` y, con atención cuadrática, el coste. Esta tensión es una hipótesis de diseño para Patio, no una conclusión demostrada por las fuentes. Conviene probar nearest-neighbor y resolución nativa como contratos de entrada, porque un reescalado interpolado puede inventar colores o suavizar contornos que son informativos en pixel-art.

**Determinismo.** Los artículos miden rendimiento medio o latencia en plataformas específicas y no garantizan igualdad bit-a-bit entre runtimes, kernels, arquitecturas o números de hilos. El laboratorio debe fijar versión del runtime, CPU, afinidad de hilos, batch 1, tipo numérico, orden de preprocesado, número de iteraciones de warm-up, número de repeticiones y semillas cuando haya entrenamiento. La evaluación debe incluir replays idénticos y registrar variación entre ejecuciones.

**Sin ground truth durante la inferencia.** La ausencia de ground truth no impide una evaluación externa. Se puede generar un banco sintético con truth sólo para medir, fuera del agente, pérdida de identidad de sprites, consistencia de estados, estabilidad ante transformaciones controladas y detección de cambios. Durante la ejecución del agente, el encoder no debe consultar esa verdad; debe producir observaciones y una marca `unknown` o `insufficient_evidence` cuando no haya soporte.

**Complejidad frente a latencia.** Las fórmulas `O(N²D)` y `O(NDd)` son útiles para diseñar una matriz de experimentos, pero no sustituyen la medición. Atención lineal puede mover el coste a proyecciones, normalización o accesos a memoria. Del mismo modo, menos parámetros no implica menos tiempo, y menos FLOPs no implica menor consumo o mayor determinismo.

## Recomendación concreta para el laboratorio

Construir un benchmark interno pequeño y reproducible con cuatro familias, sin descargar modelos pesados en esta fase: (A) reglas/descriptor clásico ya documentado; (B) MobileNetV3-Small del baseline CNN; (C) MobileViT-Small o una réplica equivalente con sólo las etapas de menor resolución; y (D) MobileViTv2 como variante de atención lineal. Añadir un híbrido tipo EfficientFormer sólo si el coste de implementación o el runtime permite compararlo de forma justa. Mantener una versión float32 como referencia y no introducir cuantización hasta tener una traza estable de decisiones.

La primera matriz debe variar independientemente **resolución de entrada**, **resolución de la etapa Transformer**, **tamaño de parche**, **número de bloques**, **dimensión latente** y **tipo de atención**. Registrar por etapa `N`, `P`, `d`, parámetros, memoria pico, tiempo CPU p50/p95, uso medio de CPU, tiempo de preprocesado, tiempo de postprocesado, y número de operaciones de reshape o conversiones de layout si el runtime las expone. Para cada replay registrar además acuerdo entre ejecuciones idénticas, estabilidad del embedding, cambios de ranking, consistencia temporal y porcentaje de salidas rechazadas.

La recomendación inicial es empezar con pocos tokens en las capas globales y con convoluciones a resolución más alta para conservar localidad. Como hipótesis falsable: **en escenas Patio de 96×96 o 128×128, un híbrido con atención global sólo en etapas reducidas podría mejorar la separación de estados o la detección de relaciones entre objetos frente a MobileNetV3-Small, sin superar el presupuesto de latencia CPU y sin perder determinismo**. Variables independientes: familia de encoder, `N`, `d`, tamaño de parche y atención estándar/lineal. Variables controladas: mismo frame, preprocesado nearest-neighbor, CPU, runtime, batch 1, hilos, warm-up y número de repeticiones. Dependientes: latencia p50/p95, memoria, estabilidad de replay, separación de estados del banco externo y rechazo de evidencia insuficiente. Baselines: reglas clásicas y MobileNetV3-Small. Hipótesis nula: el mezclador global no añade separación útil y sólo añade coste o variabilidad. Criterio de fallo: no adoptar el híbrido si no supera al baseline en una métrica proxy predefinida bajo el mismo presupuesto o si produce divergencia en replays idénticos.

No se puede concluir todavía que MobileViT, MobileViTv2 o EfficientFormer sean la arquitectura óptima para Patio. Sí se puede concluir que la comparación correcta debe ser por **capacidad útil por unidad de recurso y estabilidad**, con el número de tokens y la implementación del runtime explícitamente controlados.

## Referencias

[1]: https://arxiv.org/abs/2010.11929 "An Image is Worth 16x16 Words: Transformers for Image Recognition at Scale, Alexey Dosovitskiy et al., 2020"

[2]: https://arxiv.org/html/2110.02178v2 "MobileViT: Light-weight, General-purpose, and Mobile-friendly Vision Transformer, Sachin Mehta and Mohammad Rastegari, 2022 / ICLR 2022"

[3]: https://arxiv.org/abs/2206.02680 "Separable Self-attention for Mobile Vision Transformers, Sachin Mehta and Mohammad Rastegari, 2022"

[4]: https://proceedings.mlr.press/v235/yao24c.html "Mobile Attention: Mobile-Friendly Linear-Attention for Vision Transformers, Zhiyu Yao et al., ICML 2024"

[5]: https://arxiv.org/abs/2206.01191 "EfficientFormer: Vision Transformers at MobileNet Speed, Yanyu Li et al., 2022"

[6]: https://github.com/apple-aiml-research/ml-cvnets "CVNets: A library for training computer vision networks, Apple Machine Learning Research, repositorio oficial"

Todas las fuentes y el repositorio fueron consultados el **2026-12-01**.
