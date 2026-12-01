# NÉMESIS Visual Research Lab — Patio
## Aprendizaje autosupervisado y contrastivo para representaciones visuales compactas

**Fecha de acceso de las fuentes:** 2026-12-01.  
**Alcance:** investigación documental para un mundo 2D pixel-art, CPU-first, determinista y con un agente que no recibe ground truth. No se implementó código ni se descargaron modelos pesados. Los resultados cuantitativos citados pertenecen a los artículos y a sus protocolos originales; no son resultados de NÉMESIS.

## Resumen

El aprendizaje autosupervisado puede producir representaciones visuales sin etiquetas humanas al imponer consistencia entre dos vistas aumentadas de la misma observación. En contraste, SimCLR obtiene señales negativas comparando cada vista positiva con otras vistas del lote. Esa formulación es clara y útil como baseline, pero su configuración publicada depende de batches grandes y muchos negativos. Para Patio, esa dependencia entra en tensión con CPU-first, memoria acotada y ejecución determinista.

La recomendación concreta es comenzar con una familia de pérdidas de embeddings conjuntos de lote pequeño, con invariancia entre dos vistas y regularización explícita contra el colapso. VICReg es el candidato principal porque separa tres objetivos interpretables —invariancia, varianza mínima por dimensión y descorrelación— y declara que no requiere negativos, memory bank, batch grande, normalización por batch, predictor ni stop-gradient. BYOL debe mantenerse como comparación no contrastiva, porque elimina negativos pero añade una red target de media móvil y un predictor, y el artículo reconoce que su objetivo admite soluciones colapsadas aunque no las observe en sus experimentos. Barlow Twins es una segunda comparación útil, pero su preferencia publicada por embeddings muy dimensionales no encaja de forma obvia con la meta de representaciones compactas.

Estas conclusiones no prueban qué método funciona mejor en pixel-art, con imágenes pequeñas o con un agente que actúa sin ground truth. La transferencia a Patio debe tratarse como hipótesis falsable y medirse con reconstrucción de consistencia entre vistas, estabilidad de la representación, calidad de agrupamiento/recuperación sobre episodios y utilidad para tareas autónomas definidas desde observaciones accesibles.

## Hechos verificables

1. **SimCLR aprende acuerdo entre dos vistas aumentadas y usa el resto del lote como negativos.** El artículo construye dos vistas correlacionadas de cada ejemplo, aplica un encoder y un projection head, y define una pérdida NT-Xent en la que las otras `2(N−1)` vistas del lote actúan como negativos. También informa que la composición de augmentations es crítica, que el projection head no lineal mejora la representación y que el método se beneficia de batches mayores y más pasos de entrenamiento. [1]

2. **La configuración publicada de SimCLR no es CPU-first.** En el artículo, los experimentos varían el batch entre 256 y 8192; el ejemplo destacado usa batch 8192 para obtener 16382 negativos por pareja positiva y el entrenamiento de ResNet-50 con batch 4096, 100 épocas, usa 128 TPU v3 durante aproximadamente 1.5 horas. Esto no demuestra que una versión pequeña sea inútil, pero sí que el resultado publicado no puede trasladarse a Patio como si su coste fuera bajo. [1]

3. **BYOL elimina las parejas negativas, pero usa dos redes asimétricas.** La red online predice la representación de una vista producida por la red target; los parámetros target se actualizan como una media móvil lenta de los parámetros online. El artículo reporta 74.3% top-1 en ImageNet con ResNet-50 bajo evaluación lineal y declara que no usa negativos. [2]

4. **BYOL tiene una solución colapsada admisible en su objetivo y atribuye empíricamente la prevención a la asimetría.** El artículo señala que una representación constante satisface el objetivo, pero observa que BYOL no converge a ella en sus experimentos. Los autores plantean como explicación la combinación del predictor online y la actualización por media móvil de la red target. Esto es una explicación/hipótesis de los autores, no una garantía matemática general para Patio. [2]

5. **VICReg hace explícita la prevención del colapso con tres términos.** Minimiza la distancia entre embeddings de dos vistas, mantiene la desviación estándar de cada dimensión por encima de un umbral y penaliza covarianzas entre dimensiones para descorrelacionarlas. El artículo afirma que no requiere contrastive samples, memory bank, batch grande, normalización por batch o por feature, cuantización, predictor ni stop-gradient. [3]

6. **Barlow Twins aproxima a la identidad la matriz de correlación cruzada de dos vistas.** El término diagonal fuerza invariancia entre vistas y el término fuera de la diagonal reduce la redundancia entre componentes. El artículo afirma que no requiere batches grandes ni asimetrías como predictor, stop-gradient o moving average, pero también informa que el método se beneficia de vectores de salida muy dimensionales. Esa última propiedad es una tensión directa con una representación compacta y debe comprobarse, no asumirse. [4]

7. **La elección de augmentations define qué cambios debe ignorar la representación.** SimCLR identifica la composición de augmentations como un componente crítico de la tarea predictiva; BYOL también estudia la robustez ante cambios en el conjunto de augmentations. Por tanto, que dos capturas de Patio compartan identidad semántica no se sigue automáticamente de aplicar crop, blur o distorsión de color: en pixel-art esos cambios pueden borrar el sprite, alterar una señal discreta o convertir una diferencia relevante en una supuesta invariancia. La última frase es una implicación de diseño para Patio, no un resultado experimental de los artículos. [1] [2]

8. **Determinismo de software no equivale a reproducibilidad universal.** La documentación oficial de PyTorch advierte que no garantiza resultados completamente reproducibles entre releases, commits o plataformas, ni necesariamente entre CPU y GPU con la misma semilla. También documenta `torch.use_deterministic_algorithms()` para solicitar algoritmos deterministas cuando existen y fallar ante operaciones conocidas como no deterministas. Para Patio, el contrato correcto debe fijar versión, plataforma CPU, semillas, orden de datos, transformaciones, precisión y operaciones permitidas, en vez de prometer reproducibilidad entre cualquier máquina. [5]

## Limitaciones y lectura crítica

Los números de ImageNet de [1]–[4] no son comparables directamente con Patio. Cambian el dataset, la resolución, la arquitectura, el optimizador, la duración, el protocolo de evaluación y, en varios casos, el hardware. No deben convertirse en una predicción de precisión para sprites 2D.

La literatura suele evaluar con un clasificador lineal, fine-tuning o tareas de transferencia. Patio no recibe ground truth durante su interacción. Por eso, el laboratorio necesita separar el aprendizaje de la representación de la evaluación: durante preentrenamiento no usar etiquetas del estado interno del mundo; durante evaluación, usar tareas observables y reproducibles como recuperación de la misma escena/objeto bajo transformaciones permitidas, consistencia temporal, agrupamiento de episodios o éxito de una tarea de navegación definida por observaciones. Ninguna de esas métricas demuestra por sí sola que la representación sea semánticamente correcta.

VICReg no elimina el coste de un encoder ni garantiza que un lote pequeño tenga estimaciones de varianza y covarianza estables. Su covarianza forma una matriz entre dimensiones; aunque una dimensión compacta reduce el coste cuadrático, todavía debe medirse memoria y latencia. Barlow Twins puede ser conceptualmente simple, pero su beneficio publicado con salidas muy dimensionales puede oponerse al objetivo de compactación. BYOL evita negativos, pero introduce estado adicional —la red target y su media móvil— y requiere verificar que el predictor y el schedule de actualización no causen inestabilidad en el régimen pequeño.

La invariancia aprendida puede ser incorrecta. Si una augmentation elimina una marca que el agente necesita para decidir, el entrenamiento premia precisamente la pérdida de esa información. No hay evidencia en estas fuentes de que las augmentations estándar de ImageNet sean válidas para pixel-art, paletas discretas, interfaces pequeñas o señales de interacción de Patio.

## Recomendación concreta para el laboratorio

Adoptar un **protocolo de comparación compacto y determinista**, no una implementación todavía:

1. **Baseline A — identidad temporal/geométrica mínima:** dos vistas de la misma observación generadas por una lista fija y auditable de transformaciones que preserven la semántica pixel-art. Empezar con transformaciones discretas y seguras para el dominio, por ejemplo pequeñas oclusiones sintéticas, desplazamientos enteros limitados y cambios de ventana que no reescalen suavemente los píxeles. No asumir que blur, crop agresivo o color jitter son seguros; cada transformación debe pasar una prueba de preservación de tarea.

2. **Baseline B — SimCLR reducido:** usar NT-Xent con batch pequeño y negativos solo dentro del lote. Registrar explícitamente el número de negativos efectivos, la memoria y la degradación frente a la referencia. El objetivo es medir el coste de negativos, no reproducir la escala ImageNet de [1].

3. **Candidato principal — VICReg compacto:** usar la misma pareja de vistas, un encoder pequeño y una cabeza de embedding de dimensión baja/moderada. Mantener separados los términos de invariancia, varianza y covarianza en los logs. Comparar varias dimensiones, por ejemplo una rejilla pequeña como 16/32/64, y no afirmar que una dimensión sea óptima antes de medir estabilidad, latencia, memoria y utilidad de tareas.

4. **Comparación no contrastiva — BYOL:** incluirla solo después de establecer la línea base, con actualización target por media móvil y predictor, registrando la norma, varianza por dimensión y similitud entre muestras distintas. Si la varianza entre muestras cae hacia cero, marcar colapso aunque la pérdida de vistas parezca baja.

5. **Barlow Twins como control de redundancia:** probar una dimensión compacta y una mayor únicamente como ablación. El resultado esperado no está predeterminado: la fuente indica beneficio con alta dimensionalidad, lo que podría hacerla menos adecuada para el contrato compacto de Patio.

6. **Contrato de determinismo:** fijar versión de Python/framework, plataforma CPU, semilla global y por componente, orden estable de dataset y episodios, generador de augmentations con estado registrado, número de hilos, precisión, orden de reducción y operaciones deterministas. Guardar configuración, hashes de observaciones de entrada, embeddings, pérdidas por término, normas, varianzas y decisión de tie-break. Ejecutar dos veces la misma secuencia y exigir igualdad bit a bit o definir de antemano una tolerancia numérica justificada; no extrapolar la garantía entre releases o plataformas, conforme a [5].

7. **Evaluación sin ground truth del agente:** separar métricas de representación y comportamiento. Medir (a) estabilidad ante dos vistas permitidas, (b) colapso y diversidad efectiva de embeddings, (c) recuperación de observaciones/episodios repetidos, (d) separación de eventos perceptualmente distintos y (e) CPU, RAM, latencia y tamaño de la representación. Para conducta, comparar una política que usa la representación contra píxeles o descriptores deterministas, bajo las mismas semillas y presupuesto.

### Hipótesis falsables

- **H-SSL-1:** en el régimen de batch pequeño y CPU limitado, VICReg compacto ofrece mejor utilidad por milisegundo y menor memoria que SimCLR reducido, manteniendo una diversidad de embeddings no colapsada.
- **H-SSL-2:** una política de augmentations discretas y preservadoras de señales supera a augmentations estándar fuertes en recuperación y tareas de interacción de pixel-art, porque no fuerza invariancias contra señales relevantes.
- **H-SSL-3:** BYOL puede alcanzar consistencia entre vistas sin negativos, pero será más sensible que VICReg a la configuración del predictor y de la media móvil en el régimen pequeño; se considera no demostrada hasta una ablación pre-registrada.
- **H-SSL-4:** reducir la dimensión del embedding mejora memoria y latencia hasta un punto de saturación, pero una dimensión excesivamente baja aumenta colisiones entre estados visuales. El punto de compromiso debe medirse, no inferirse de ImageNet.

La decisión inicial recomendada es **VICReg compacto como candidato principal, SimCLR reducido como baseline de coste, BYOL como comparación sin negativos y Barlow Twins como control de redundancia**. Ningún método debe declararse ganador hasta que las cuatro familias se evalúen con el mismo encoder, vistas, número de actualizaciones, presupuesto CPU, semillas, métricas de colapso y tareas observables.

## Fuentes

[1]: https://arxiv.org/abs/2002.05709 "A Simple Framework for Contrastive Learning of Visual Representations — Chen, Kornblith, Norouzi, and Hinton, 2020"

[2]: https://arxiv.org/abs/2006.07733 "Bootstrap Your Own Latent: A New Approach to Self-Supervised Learning — Grill et al., 2020"

[3]: https://arxiv.org/abs/2105.04906 "VICReg: Variance-Invariance-Covariance Regularization for Self-Supervised Learning — Bardes, Ponce, and LeCun, 2022"

[4]: https://arxiv.org/abs/2103.03230 "Barlow Twins: Self-Supervised Learning via Redundancy Reduction — Zbontar et al., 2021"

[5]: https://docs.pytorch.org/docs/stable/notes/randomness.html "Reproducibility — PyTorch documentation"

[6]: https://github.com/google-research/simclr "google-research/simclr — official SimCLR repository, Google Research"

[7]: https://github.com/deepmind/deepmind-research/tree/master/byol "deepmind-research/byol — official BYOL repository, DeepMind"

[8]: https://github.com/facebookresearch/barlowtwins "facebookresearch/barlowtwins — official Barlow Twins repository"
