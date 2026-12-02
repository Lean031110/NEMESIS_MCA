# Visión temporal: tracking, asociación, oclusión, reaparición y predicción

**Proyecto:** NÉMESIS Visual Research Lab — Patio  
**Fecha de acceso de las fuentes:** 2026-12-01  
**Alcance:** investigación de métodos temporales para un mundo 2D pixel-art, CPU-first, determinista y sin ground truth operativo. No se implementa código en esta nota.

## Conclusión operativa

Para Patio conviene comenzar con un tracker *tracking-by-detection* pequeño y explicable: estado geométrico por entidad, predicción de velocidad constante, asociación global con coste IoU o distancia de Mahalanobis y compuerta estricta. La trayectoria debe pasar por estados `tentative → confirmed → lost → removed`, con memoria limitada para permitir reaparición breve. Como mejora de oclusiones, una segunda pasada sobre detecciones de confianza baja es una hipótesis razonable inspirada en ByteTrack, pero debe validarse en el estilo pixel-art porque el resultado publicado depende de detecciones y benchmarks de personas, no del mundo Patio.

OC-SORT es la referencia más prometedora para el módulo de predicción si las oclusiones producen movimiento no lineal: conserva una formulación online basada en movimiento y corrige la deriva acumulada usando observaciones antes y después de la oclusión. Sin embargo, su cifra de velocidad es para la asociación con detecciones ya suministradas, no para todo el sistema. Deep SORT debe tratarse como comparación o futura extensión, no como requisito del MVP: la apariencia aprendida ayuda a recuperar identidades después de oclusiones largas, pero exige un descriptor CNN y un modelo preentrenado, lo que contradice el objetivo CPU-first y sin modelos pesados.

## Hechos verificables

1. **SORT formula el problema como asociación online entre detecciones de cuadros consecutivos.** Usa un filtro de Kalman para predecir el estado y el algoritmo húngaro para resolver la asignación con distancia basada en IoU; el artículo reporta 260 Hz para su tracker en el experimento descrito. La representación publicada usa centro, escala, relación de aspecto y velocidades, con un modelo de velocidad constante. [1]

2. **La predicción de velocidad constante es una aproximación local, no una solución general a oclusiones largas.** SORT indica que, sin detección asociada, propaga el estado mediante el modelo lineal; también declara que no trata explícitamente oclusiones cortas y largas ni reidentificación, porque eso añade complejidad. En consecuencia, una trayectoria perdida por muchos cuadros puede derivar o terminar en una identidad nueva. [1]

3. **SORT sí describe un mecanismo útil para oclusión corta.** Su análisis afirma que la geometría IoU puede evitar actualizar indebidamente el objetivo cubierto cuando solo el oclusor produce una detección, mientras el oclusor recibe la asociación. Esto es una propiedad empírica del caso de escala y solapamiento descrito en el artículo, no una garantía para cualquier oclusión o movimiento. [1]

4. **ByteTrack propone no descartar inmediatamente las detecciones de baja confianza.** Su asociación se realiza primero con detecciones de puntuación alta y después usa las de puntuación baja para recuperar objetos verdaderos y filtrar fondo mediante similitud con los tracklets. El artículo informa mejoras de IDF1 de 1 a 10 puntos al aplicarlo a nueve trackers, pero sus resultados son de benchmarks MOT y su velocidad publicada de 30 FPS corresponde a una GPU V100 y al sistema evaluado, no a un tracker CPU de pixel-art. [2]

5. **OC-SORT identifica la deriva del filtro durante oclusiones prolongadas como una limitación de confiar solo en el estado predicho.** Su método construye una trayectoria virtual a partir de observaciones del detector alrededor del intervalo ocluido y usa esa información para corregir el error acumulado; el artículo afirma robustez mejorada frente a oclusión y movimiento no lineal. El trabajo reporta más de 700 FPS en una CPU para OC-SORT cuando las detecciones ya están disponibles, por lo que esa cifra no incluye el coste del detector. [3]

6. **La apariencia puede ayudar a la reaparición tras oclusiones largas, pero tiene un coste de sistema.** Deep SORT combina distancia de movimiento de Mahalanobis con distancia coseno de descriptores visuales y mantiene una galería de descriptores por track; el artículo atribuye a esa extensión la capacidad de seguir durante oclusiones más largas y una reducción del 45% en cambios de identidad en su evaluación. El repositorio oficial requiere un descriptor CNN y un checkpoint para generar esos rasgos, una dependencia que no es necesaria para SORT/OC-SORT y que no encaja de entrada con CPU-first. [4] [5]

## Lectura específica para Patio

### Tracking y asociación

La unidad temporal debe ser una entidad observada por el detector o por el sistema de percepción del mundo. El estado mínimo recomendado es `(cx, cy, w, h, vx, vy)` más edad, número de aciertos consecutivos, cuadros desde la última observación y estado de ciclo de vida. La predicción se ejecuta antes de asociar el cuadro actual. La matriz de coste debe ser determinista y auditable: IoU para solapamiento y, si se conserva covarianza, distancia de Mahalanobis con compuerta. Resolver la asignación global con húngaro evita que decisiones locales dependan del orden de iteración.

Para evitar identidades espurias, una detección nueva debe permanecer tentativa durante varios aciertos. Un track confirmado pasa a `lost` al perder una observación, conserva una predicción acotada durante una ventana corta y se elimina después de un máximo explícito de cuadros perdidos. Todos los empates deben romperse por un orden estable —por ejemplo, ID ascendente y luego índice de detección— para preservar la determinación entre ejecuciones.

### Oclusión y detecciones débiles

La propuesta concreta para el primer experimento es comparar dos políticas con la misma semilla y el mismo flujo de cuadros: (A) una sola pasada con detecciones por encima del umbral y (B) una segunda pasada sobre detecciones de confianza baja, solo contra tracks confirmados no asociados y con compuerta geométrica más estricta. La política B es una adaptación de la idea de ByteTrack, no una afirmación de que su rendimiento se transfiera automáticamente a sprites pixel-art. Debe medirse si reduce fragmentaciones sin introducir falsos positivos del fondo.

En el mundo 2D, el orden de profundidad puede aportar una señal barata: cuando una entidad está marcada como ocluida por otra, no debe destruirse su identidad de inmediato; se conserva su estado y se restringe la búsqueda de reaparición a una región predicha expandida de forma limitada. Esta es una hipótesis de diseño para Patio, no un resultado demostrado por las fuentes consultadas.

### Reaparición

Se recomienda distinguir “continuidad durante pérdida corta” de “reidentificación”. Durante una pérdida corta, la identidad se conserva por movimiento y compuerta. Para reaparición posterior, el MVP debe intentar primero posición, tamaño, clase/rol y consistencia de trayectoria; solo si la escena produce colisiones de identidades debe evaluarse una firma de apariencia ligera y determinista, por ejemplo un histograma de color cuantizado o parches pixelados, con peso subordinado a la geometría. No se debe presentar esa firma como equivalente a Deep SORT: no tiene su entrenamiento, invariancia ni evidencia de rendimiento.

### Predicción

La predicción de velocidad constante es adecuada como baseline por coste, interpretabilidad y facilidad de prueba. Si Patio incluye giros bruscos, aceleraciones o patrones de movimiento discretos, la siguiente prueba debe ser OC-SORT o una variante local basada en observaciones, no un filtro más complejo por defecto. En particular, conviene registrar durante la oclusión la última dirección observada y comparar la dirección de reaparición con la dirección interpolada; la corrección debe estar acotada para no convertir una observación tardía en un salto de identidad.

## Plan de evaluación sin ground truth

Sin ground truth no se puede afirmar MOTA, IDF1, HOTA ni precisión de identidad del agente en su mundo. Sí se puede medir de forma reproducible: número de tracks activos; nacimientos, terminaciones y fragmentaciones; duración de pérdidas; tiempo hasta reaparición; cambios de identidad detectables por reglas sintéticas; distancia entre predicción y siguiente observación cuando esta vuelve; porcentaje de asociaciones rechazadas por compuerta; coste CPU; y divergencia entre dos ejecuciones idénticas.

La recomendación es construir escenas sintéticas controladas del propio Patio con oclusión programada, cruces, aparición por borde, desaparición temporal, detección débil y movimiento no lineal. Las etiquetas de la escena pueden usarse para pruebas internas, pero no deben entrar en el agente durante la ejecución. Reportar por separado “señales observables sin ground truth” y “evaluación de prueba sintética” evita confundir la ausencia de ground truth operativo con ausencia total de capacidad de validación.

## Hipótesis y límites

- **Hipótesis H1:** en un mundo pixel-art con pocos objetos y cámara controlada, IoU + velocidad constante + ciclo de vida explícito puede dar continuidad suficiente sin apariencia aprendida.
- **Hipótesis H2:** la segunda pasada de detecciones débiles reducirá fragmentaciones cuando la oclusión solo baje la confianza; si las detecciones débiles son principalmente fondo, aumentará falsos positivos.
- **Hipótesis H3:** una corrección centrada en observaciones, inspirada en OC-SORT, será más estable que prolongar indefinidamente el estado de Kalman cuando el movimiento sea no lineal.
- **Límite principal:** los artículos citados evalúan detección y tracking de personas/vehículos en benchmarks convencionales. No prueban directamente sprites, paletas discretas, reglas de profundidad ni el régimen CPU determinista de NÉMESIS.
- **Límite de las cifras:** las velocidades y mejoras numéricas pertenecen a las configuraciones experimentales de cada publicación. No deben copiarse como promesa de rendimiento para Patio.

## Recomendación concreta para el laboratorio

Adoptar como experimento base un tracker determinista de cuatro capas: (1) predicción de velocidad constante con estado geométrico; (2) asociación húngara con IoU y compuerta de distancia; (3) máquina de estados `tentative/confirmed/lost/removed` con ventana de pérdida limitada; y (4) modo experimental ByteTrack-like de segunda pasada con detecciones débiles. Añadir un experimento OC-SORT-like solo después de registrar deriva durante oclusiones no lineales. Posponer apariencia profunda y reidentificación aprendida; si las métricas sintéticas muestran fallos persistentes de reaparición, probar primero una firma visual ligera y determinista. Cada ejecución debe guardar un registro de decisiones de asociación, razones de rechazo, estado de cada track y un hash de configuración para demostrar determinismo.

## Referencias

[1]: https://arxiv.org/abs/1602.00763 "Simple Online and Realtime Tracking" (Bewley et al., 2016; consultado 2026-12-01)

[2]: https://arxiv.org/abs/2110.06864 "ByteTrack: Multi-Object Tracking by Associating Every Detection Box" (Zhang et al., 2022; consultado 2026-12-01)

[3]: https://openaccess.thecvf.com/content/CVPR2023/html/Cao_Observation-Centric_SORT_Rethinking_SORT_for_Robust_Multi-Object_Tracking_CVPR_2023_paper.html "Observation-Centric SORT: Rethinking SORT for Robust Multi-Object Tracking" (Cao et al., CVPR 2023; consultado 2026-12-01)

[4]: https://arxiv.org/abs/1703.07402 "Simple Online and Realtime Tracking with a Deep Association Metric" (Wojke, Bewley, Paulus, 2017; consultado 2026-12-01)

[5]: https://github.com/nwojke/deep_sort "nwojke/deep_sort: Simple Online Realtime Tracking with a Deep Association Metric" (repositorio oficial; consultado 2026-12-01)

[6]: https://github.com/FoundationVision/ByteTrack "FoundationVision/ByteTrack: ByteTrack official repository" (repositorio oficial; consultado 2026-12-01)

[7]: https://github.com/noahcao/OC_SORT "noahcao/OC_SORT: official OC-SORT repository" (repositorio oficial; consultado 2026-12-01)
