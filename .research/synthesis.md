# Síntesis de investigación — NÉMESIS Visual Research Lab — Patio

**Fecha:** 2026-12-01  
**Alcance:** integración de los diez informes entregados. No se añaden resultados propios ni se presentan cifras publicadas como predicciones para Patio.

## 1. Resumen ejecutivo

La recomendación provisional es construir Patio como un laboratorio **CPU-first, determinista, auditable y explícito sobre la incertidumbre**, no como una apuesta inicial por un único modelo aprendido. El primer sistema de referencia debe ser una cadena clásica y temporal: segmentación por reglas y componentes conectados; Canny y descriptores geométricos/paleta; SIFT u ORB sólo cuando exista textura; matching BF con métrica correcta, ratio/cross-check y validación geométrica; y Lucas–Kanade piramidal escaso con validación forward-backward. El estado `unknown/insufficient_evidence` debe ser una salida válida, no un fallo silencioso.

Sobre esa base se deben medir, con el mismo replay y presupuesto, tres familias aprendidas: **MobileNetV3-Small** como CNN compacta; **MobileViT-Small/MobileViTv2** como híbridos experimentales de baja resolución; y **Slot Attention** como hipótesis de representación composicional. MONet e IODINE, transformers globales puros, apariencia profunda tipo Deep SORT y objetivos autosupervisados costosos quedan para fases posteriores. Ninguna evidencia aportada demuestra superioridad en pixel-art, CPU, determinismo o ausencia de ground truth en Patio.

La comparación debe separar: (a) capacidad útil y generalización a paletas, sprites, oclusiones, cámaras y recombinaciones no vistas; (b) coste CPU/RAM y latencia p50/p95; (c) estabilidad entre semillas y replays; (d) incertidumbre calibrada o, cuando no sea posible, rechazo/abstención observable; y (e) riesgo de fuga entre generador, entrenamiento, selección y evaluación. Las cifras de MobileNet, trackers, RL y representación object-centric proceden de hardware, datasets y tareas externas: son referencias de diseño, no resultados de Patio.

## 2. Qué se sabe y qué no se sabe

### Evidencia relativamente firme

- Canny formaliza detección, localización y respuesta única, con un compromiso entre detección y localización. Watershed representa una inundación de niveles de gris y puede sobresegmentar; los marcadores reducen ese problema, pero no crean semántica.
- Lucas–Kanade usa constancia de intensidad y movimiento local similar; pirámides ayudan con desplazamientos grandes y el autovalor mínimo identifica puntos mal condicionados. Farneback estima flujo denso por expansión polinómica local, pero ventanas mayores suavizan el campo.
- SIFT ofrece invariancia a escala y rotación dentro de límites; matching exige la métrica del descriptor (L2 para SIFT, Hamming para binarios) y filtros contra ambigüedad.
- MobileNetV1 reduce cómputo con convoluciones separables; MobileNetV3 añade búsqueda consciente del hardware, SE, inverted residuals y hard-swish. Sus latencias y precisiones publicadas son de ImageNet/TFLite en un Pixel, no de la CPU de Patio.
- La cuantización int8 puede reducir memoria y favorecer CPUs, pero requiere calibración representativa. La documentación entregada señala que el conversor TFLite para cuantización post-entrenamiento está deprecado y remite a LiteRT Quantizer.
- La atención global escala cuadráticamente con los tokens. MobileViT y MobileViTv2 reducen o reestructuran ese coste, pero patch embedding, reshape, normalización y soporte del runtime pueden dominar la latencia real.
- Slot Attention produce slots permutables, no una garantía de objetos correctos. El número de slots puede causar sobresegmentación o fusión; la reconstrucción por sí sola no prueba composición.
- SORT es una referencia simple de tracking-by-detection; ByteTrack recupera información de detecciones débiles; OC-SORT corrige deriva desde observaciones; Deep SORT añade apariencia, pero también un descriptor CNN y dependencia de checkpoint.
- El cambio de vista puede revelar regiones ocluidas, pero la planificación de cobertura completa puede ser intratable. La acción debe valorarse por ganancia de información, coste, movimiento, CPU y riesgo.
- SimCLR depende de muchos negativos y batches grandes en su receta publicada; BYOL elimina negativos pero admite soluciones constantes en principio; VICReg controla invariancia, varianza y covarianza; Barlow Twins reduce redundancia. Ninguna receta garantiza invariancias adecuadas para pixel-art.
- La evidencia biológica apoya separar luminancia/ON-OFF, filtros centro-alrededor, señales temporales, atención y error predictivo como **principios de ingeniería**, no como equivalentes neuronales.
- En RL visual, píxeles, sensores estructurados y representaciones intermedias tienen compromisos distintos. Resultados de DMControl, CURL, OP3 y SOLAR no establecen una modalidad ganadora para Patio.
- La reproducibilidad exige controlar RNG por subsistema, orden de datos, versiones, CPU/SO, configuración y mapas. Determinismo dentro de una plataforma no implica replicabilidad entre máquinas.

### Incertidumbres que deben permanecer abiertas

No está demostrado que geometría de regiones + paleta + flujo escaso supere a descriptores densos; que 96/128 píxeles conserve suficiente detalle; que int8 preserve decisiones/embeddings; que un híbrido supere a MobileNet bajo igual p95 y RAM; que slots correspondan a entidades; que ByteTrack u OC-SORT mejoren sprites; que la atención activa reduzca errores netos; ni que un objetivo autosupervisado produzca representación útil sin etiquetas. Todas son hipótesis medibles, no conclusiones.

## 3. Comparación compacta

| Familia / baseline | Capacidad esperada | CPU/RAM y latencia | Datos y generalización | Incertidumbre / fuga | Decisión provisional |
|---|---|---|---|---|---|
| Reglas + componentes + Canny + geometría/paleta | Alta trazabilidad; buena para regiones, bordes y estados explícitos; sin semántica intrínseca | CPU baja y estable; RAM baja; coste dependiente de resolución y morfología | No requiere entrenamiento; generaliza sólo a variaciones previstas de reglas/paleta | Incertidumbre por umbral, oclusión y conflicto; bajo riesgo de fuga si el generador es sellado | **Baseline 0 obligatorio** |
| SIFT/ORB + BFMatcher + validación geométrica | Correspondencias locales cuando hay textura; limitada en pixel-art plano y cambios extremos | CPU moderada; keypoints/matches pueden crecer; medir p50/p95 | Requiere textura y tolera sólo ciertos cambios de vista/iluminación | Rechazo por ratio/cross-check/inliers; riesgo de memorizar plantillas si se mezclan splits | **Baseline condicional** |
| LK escaso; Farneback comparativo | LK: movimiento local interpretable; Farneback: campo denso más flexible | LK suele ser más barato; Farneback exige más CPU/RAM y puede suavizar | LK depende de textura/constancia y tamaño de movimiento; ambos sensibles a oclusión | Validar puntos, forward-backward y confianza; flujo no equivale a identidad | LK en MVP; Farneback experimental |
| SORT + IoU/distancia | Tracking explicable con ciclo de vida y velocidad constante | Muy bajo coste; medir deriva y p95 en escenas densas | Generaliza sólo si detecciones y movimiento cumplen supuestos | Pérdidas largas fragmentan identidad; no confundir predicción con evidencia | **Tracker base** |
| ByteTrack / OC-SORT | Mejor hipótesis para detecciones débiles u oclusiones/movimiento no lineal | Asociación barata comparada con percepción; publicar coste real, no cifras externas | Transferencia a sprites no demostrada | Umbrales pueden aceptar falsos positivos; medir fragmentación y reaparición | Segunda pasada / ablación |
| MobileNetV3-Small f32, 0.75/1.0 × 96/128 | Clasificador/encoder compacto; capacidad aprendida dependiente de transferencia | Benchmark en CPU objetivo, 1 hilo y producción; int8 puede reducir RAM, pero calibrar | Necesita observaciones representativas; aumentar resolución antes que alpha si faltan detalles | Comparar f32–int8, estabilidad de embeddings/eventos y rechazo; fuga por preentrenamiento o calibración | **Primer baseline aprendido** |
| MobileViT-Small / MobileViTv2 | Híbrido local-global; posible mejora de contexto/composición | N² o atención lineal no predicen p95; medir tokens, reshape, runtime y RAM | Sensible a resolución, parches y preentrenamiento; generalización abierta | Variabilidad de runtime y sobreajuste; split de escenas sellado | Experimental posterior |
| Slot Attention + decoder por slot | Hipótesis de entidades permutables y recombinación | Iterativo y más costoso; K, decoder y resolución dominan | Requiere escenas recombinables; K incorrecto causa fusión/sobresegmentación | Medir máscaras, slots vacíos, estabilidad y composición; riesgo de fuga del generador alto | Protocolo OCL, no MVP |
| VICReg / BYOL / SimCLR reducido / Barlow | Representación sin etiquetas; no garantiza semántica ni no-colapso en Patio | SimCLR publicado es costoso; comparar bajo batch/CPU fijados | Augmentations deben preservar señales discretas; transferencia no demostrada | Medir varianza/covarianza, colapso y utilidad observacional; controlar contaminación de replays | VICReg candidato; resto controles |
| Píxeles vs sensor estructurado vs intermedio | Separar información privilegiada, robustez visual y coste | Comparar CPU/RAM por paso y latencia end-to-end | Factorial con cambios de paleta, sprites, cámara y oclusión | Sellar estados/escenarios; no atribuir ventaja a información no observable | Experimento de condiciones |
| Planificador activo discreto | Puede reducir desconocido/oclusiones si la ganancia supera movimiento | Coste de ray casting, candidatos y acción; bajo si discreto | Generalización a mapas/oclusiones no vistas | Mantener `ocluido` distinto de `desconocido`; deduplicar evidencia | Pasivo vs greedy coste-informativo |

## 4. Orden de baselines y plan de decisión

1. **Instrumentación y protocolo:** manifiesto JSON versionado, commit, configuración, CPU/SO/dependencias, seeds derivadas por subsistema, hash de generador/mapa/trayectoria y evaluación sellada. Implementar replay idéntico y estados `unknown`, `occluded`, `out-of-range` y `insufficient_evidence`.
2. **Baseline determinista de percepción:** reglas, umbralado/morfología, componentes conectados, Canny, descriptores de región/paleta y métricas de rechazo. Watershed sólo con marcadores; no usarlo como segmentador por defecto.
3. **Movimiento y tracking:** LK piramidal escaso con calidad de puntos y forward-backward; asociación húngara con IoU/distancia, estados tentative/confirmed/lost/removed y ventana de pérdida. Registrar Farneback, ByteTrack y OC-SORT como comparativas aisladas.
4. **Benchmark de condiciones:** RGB 32×32/48×48, sensor estructurado observable y representación intermedia pequeña; variaciones controladas de paleta, sprites, oclusión, cámara y velocidad. Al menos cinco semillas y, si el coste lo permite, diez.
5. **CNN compacta:** MobileNetV3-Small alpha 0.75/1.0 a 96/128, float32 e int8 completo con calibración representativa. Medir 1 hilo y configuración productiva, warm-up separado, p50/p95, RAM pico, pasos/s y estabilidad.
6. **Híbridos:** MobileViT-Small y MobileViTv2 sólo si MobileNet no cumple capacidad o generalización bajo presupuesto. Atención en etapas de baja resolución y pocos tokens; rechazar si FLOPs bajan pero p95/RAM/variabilidad suben.
7. **Representación composicional:** Slot Attention con K fijo, fondo explícito, decoder por slot y baseline distribuido sin slots. MONet/IODINE después, sólo si fallan las hipótesis mínimas.
8. **Autosupervisión:** VICReg compacto primero; BYOL, SimCLR reducido y Barlow Twins como controles, misma arquitectura, vistas, actualizaciones, seeds y presupuesto. No seleccionar por reconstrucción o loss interna: exigir utilidad observable.
9. **Percepción activa:** comparar pasivo, aleatorio, greedy por desconocido, greedy por entropía y greedy informativo-coste; introducir planificación no miope sólo tras un fallo reproducible de la base.

### Criterio de promoción provisional

Promover una alternativa únicamente si mejora una métrica conductual predefinida o reduce incertidumbre/errores bajo el mismo presupuesto de CPU, RAM y p95, sin perder trazabilidad ni determinismo del replay. Si dos métodos empatan, preferir el más simple, auditable y con menor dependencia de datos/checkpoints. No convertir una mejora de una métrica proxy en afirmación de capacidad general.

## 5. Métricas y diseño de evaluación

**Coste:** latencia p50/p95 y p5, warm-up separado, CPU total y por etapa, pasos/s, RAM pico, tamaño de modelo, hilos, batch y runtime. Publicar hardware y afinidad; no extrapolar Pixel/V100/TPU a Patio.

**Capacidad:** detección/localización, regiones, correspondencias válidas, inliers, flujo válido, fragmentaciones, pérdidas, reaparición, error de predicción, éxito/retorno y pasos al umbral. Para slots: reconstrucción, calidad de máscaras sólo cuando haya evaluación, slots vacíos, fusión/sobresegmentación y operaciones insertar/quitar/intercambiar.

**Generalización:** particiones por escenas, mapas, combinaciones de sprites, paletas, oclusión, cámara y velocidad. Usar recombinaciones no vistas y escenarios procedurales sellados. Separar world-only, policy-only y end-to-end.

**Incertidumbre:** cobertura de abstenciones, tasa de `unknown`, calibración si existe etiqueta de evaluación, estabilidad de confianza ante perturbaciones, acuerdo float32/int8, variación entre semillas y sensibilidad a umbrales. Nunca tratar una confianza interna no calibrada como probabilidad.

**Reproducibilidad:** replay idéntico, orden de datos, seeds por subsistema, versiones, hashes, configuración completa, al menos cinco seeds (diez cuando el coste lo permita), media/mediana/desviación y percentiles. Repetir en la misma CPU para determinismo; separar explícitamente replicación entre máquinas.

## 6. Riesgo de fuga y controles

El riesgo principal no es sólo la contaminación de un benchmark externo: es que generador, mapas, seeds, trayectorias, plantillas o calibración filtren la evaluación. También puede haber fuga por preentrenamiento ImageNet o checkpoints, por seleccionar hiperparámetros mirando la evaluación sellada, o por usar sensores estructurados/estado latente que entreguen información privilegiada.

Controles mínimos: mantener evaluación fuera del proceso de entrenamiento y selección; congelar y hashear generadores, mapas y trayectorias; separar dev/validación/evaluación por combinaciones y no sólo por frames; derivar seeds independientemente; no reutilizar episodios de calibración int8 en la evaluación; registrar procedencia de checkpoints y datos; auditar overlap de plantillas y sprites; comparar píxeles con sensores bajo una declaración explícita de observabilidad; y conservar resultados crudos inmutables con manifest. La evidencia citada sobre contaminación de LLM justifica estos controles como advertencia metodológica, pero **no demuestra leakage en Patio**.

## 7. Hipótesis falsables

- **H1 — percepción:** geometría de regiones + paleta + LK escaso obtiene menor coste y igual o mejor estabilidad operacional que descriptores densos en pixel-art controlado. Falla si los descriptores densos mejoran la métrica primaria con presupuesto equivalente.
- **H2 — resolución:** para MobileNetV3-Small, subir 96→128 mejora separación/estabilidad más que subir alpha manteniendo resolución, cuando 96 pierde detalle. Falla si alpha aporta más o si 128 no mejora bajo el mismo p95.
- **H3 — cuantización:** int8 completo reduce RAM y p95 sin degradar más allá del margen predefinido de eventos, embeddings y replay. Falla si cambia decisiones o aumenta variabilidad.
- **H4 — híbridos:** MobileViT-Small/MobileViTv2 mejora la separación o generalización bajo el mismo presupuesto CPU/RAM. Falla si sólo reduce FLOPs o pierde p95/determinismo.
- **H5 — slots:** Slot Attention con fondo explícito mejora recombinación no vista y estabilidad de entidades frente a un encoder distribuido con coste comparable. Falla si sólo mejora reconstrucción o depende críticamente de K.
- **H6 — tracking:** segunda pasada ByteTrack reduce fragmentaciones durante oclusiones sin aumentar falsos positivos por encima del margen fijado; OC-SORT reduce error de retorno en movimiento no lineal. Falla si la recuperación de detecciones débiles empeora identidad o coste.
- **H7 — activo:** greedy informativo-coste reduce tiempo/acciones para resolver estados ocluidos frente a pasivo y greedy por desconocido. Falla si la ganancia no compensa movimiento, CPU o riesgo.
- **H8 — autosupervisión:** VICReg compacto produce menor colapso y mejor utilidad observacional que SimCLR reducido/BYOL/Barlow Twins bajo iguales actualizaciones y CPU. Falla si la mejora sólo aparece con más recursos o augmentations no preservadoras.
- **H9 — modalidad:** una representación intermedia observable supera a RGB puro en eficiencia o robustez sin usar estado privilegiado. Falla si no mejora bajo el mismo presupuesto o si su procedencia no es auditable.
- **H10 — incertidumbre:** permitir abstención explícita reduce falsos positivos graves más de lo que reduce cobertura. Falla si la abstención no discrimina casos ambiguos o perjudica el objetivo primario.

## 8. Decisiones provisionales y límites

**Adoptar ahora:** cadena clásica auditable; LK escaso; tracker geométrico tipo SORT; replays y manifiestos; splits sellados; estados de incertidumbre; benchmark de coste; MobileNetV3-Small como primer aprendido; VICReg como candidato de investigación; percepción activa discreta sólo como experimento.

**Mantener experimental:** int8 y resolución 96/128 hasta benchmark; MobileViT/MobileViTv2; Slot Attention, MONet e IODINE; ByteTrack/OC-SORT; apariencia profunda; SimCLR/BYOL/Barlow; módulos bioinspirados; planificador no miope; cualquier afirmación de generalización composicional.

**No afirmar todavía:** que cualquier método supera a otro en Patio; que cifras de papers se conservan en CPU local; que un slot es un objeto; que una confianza es una probabilidad; que determinismo local equivale a replicabilidad; que el sensor estructurado es una comparación justa con píxeles; o que no existe fuga sin una auditoría de procedencia y splits.

## 9. Fuentes proporcionadas

Las siguientes fuentes son las incluidas en los informes de investigación y sustentan las afirmaciones anteriores; las referencias se mantienen agrupadas por línea de trabajo para facilitar auditoría.

### Visión clásica, flujo y matching

- Canny (1986), *A Computational Approach to Edge Detection*: https://doi.org/10.1109/TPAMI.1986.4767851
- Beucher (1992), *The Watershed Transformation Applied to Image Segmentation*: https://digitalcommons.usu.edu/microscopy/vol1992/iss6/28/
- OpenCV, *Image Segmentation with Watershed Algorithm*: https://docs.opencv.org/3.3.1/d3/db4/tutorial_py_watershed.html
- Lucas & Kanade (1981), *An Iterative Image Registration Technique*: https://publications.ri.cmu.edu/storage/publications/pub_files/pub3/lucas_bruce_d_1981_1/lucas_bruce_d_1981_1.pdf
- OpenCV, *Optical Flow*: https://docs.opencv.org/4.13.0/db/d7f/tutorial_js_lucas_kanade.html
- Farnebäck (2003), *Two-Frame Motion Estimation Based on Polynomial Expansion*: https://doi.org/10.1007/3-540-45103-X_50
- Lowe (2004), *Distinctive Image Features from Scale-Invariant Keypoints*: https://www.cs.ubc.ca/~lowe/papers/ijcv04.pdf
- OpenCV, *Feature Matching*: https://docs.opencv.org/3.3.0/dc/dc3/tutorial_py_matcher.html

### CNN, cuantización y MobileNet

- Howard et al. (2017), *MobileNets*: https://arxiv.org/html/1704.04861v1
- Howard et al. (2019), *Searching for MobileNetV3*: https://arxiv.org/html/1905.02244v5
- Jacob et al. (2018), *Quantization and Training of Neural Networks for Efficient Integer-Arithmetic-Only Inference*: https://openaccess.thecvf.com/content_cvpr_2018/html/Jacob_Quantization_and_Training_CVPR_2018_paper.html
- TensorFlow Model Optimization, *Post-training quantization*: https://www.tensorflow.org/model_optimization/guide/quantization/post_training
- Google AI Edge LiteRT, *Post-training integer quantization*: https://developers.google.com/edge/litert/conversion/tensorflow/quantization/post_training_integer_quant
- TensorFlow API, *MobileNetV3Small*: https://www.tensorflow.org/api_docs/python/tf/keras/applications/MobileNetV3Small
- TensorFlow API, *SeparableConv2D*: https://www.tensorflow.org/api_docs/python/tf/keras/layers/SeparableConv2D

### Transformers ligeros

- Dosovitskiy et al. (2020), *An Image is Worth 16x16 Words*: https://arxiv.org/abs/2010.11929
- Mehta & Rastegari (2022), *MobileViT*: https://arxiv.org/html/2110.02178v2
- Mehta & Rastegari (2022), *Separable Self-attention for Mobile Vision Transformers*: https://arxiv.org/abs/2206.02680
- Yao et al. (2024), *Mobile Attention*: https://proceedings.mlr.press/v235/yao24c.html
- Li et al. (2022), *EfficientFormer*: https://arxiv.org/abs/2206.01191
- Apple CVNets: https://github.com/apple-aiml-research/ml-cvnets

### Object-centric y composición

- Locatello et al. (2020), *Object-Centric Learning with Slot Attention*: https://arxiv.org/html/2006.15055v2
- Burgess et al. (2019), *MONet*: https://arxiv.org/abs/1901.11390
- Greff et al. (2019/2020), *IODINE*: https://arxiv.org/abs/1903.00450
- Google Research, *Slot Attention reference implementation*: https://raw.githubusercontent.com/google-research/google-research/master/slot_attention/README.md
- Jung et al. (2024), *Learning to Compose*: https://arxiv.org/abs/2405.00646
- Zimmermann et al. (2023), *Sensitivity of Slot-Based Object-Centric Models to their Number of Slots*: https://arxiv.org/html/2305.18890
- Wiedemer et al. (2023/2024), *Provable Compositional Generalization for Object-Centric Learning*: https://arxiv.org/abs/2310.05327

### Tracking y percepción activa

- Bewley et al. (2016), *SORT*: https://arxiv.org/abs/1602.00763
- Zhang et al. (2022), *ByteTrack*: https://arxiv.org/abs/2110.06864
- Cao et al. (2023), *OC-SORT*: https://openaccess.thecvf.com/content/CVPR2023/html/Cao_Observation-Centric_SORT_Rethinking_SORT_for_Robust_Multi-Object_Tracking_CVPR_2023_paper.html
- Wojke et al. (2017), *Deep SORT*: https://arxiv.org/abs/1703.07402
- Deep SORT repository: https://github.com/nwojke/deep_sort
- OC-SORT repository: https://github.com/noahcao/OC_SORT
- Bajcsy et al. (2017), *Revisiting active perception*: https://pmc.ncbi.nlm.nih.gov/articles/PMC6954017/
- Zeng et al. (2020), *View planning in robot active vision*: https://www.sciopen.com/local/article_pdf/10.1007/s41095-020-0179-3.pdf
- Charrow et al. (2015), *Information-Theoretic Planning*: https://www.roboticsproceedings.org/rss11/p03.pdf
- Schlotfeldt et al. (2019), *Maximum Information Bounds*: https://natanaso.github.io/ref/Schlotfeldt_InfoBounds_IROS19.pdf
- Le, Saxena & Ng (2011), *Active Perception*: http://ai.stanford.edu/~quocle/activevision.pdf

### Autosupervisión y principios biológicos

- Chen et al. (2020), *SimCLR*: https://arxiv.org/abs/2002.05709
- Grill et al. (2020), *BYOL*: https://arxiv.org/abs/2006.07733
- Bardes et al. (2022), *VICReg*: https://arxiv.org/abs/2105.04906
- Zbontar et al. (2021), *Barlow Twins*: https://arxiv.org/abs/2103.03230
- PyTorch, *Reproducibility*: https://docs.pytorch.org/docs/stable/notes/randomness.html
- Schiller (2010), *Parallel information processing channels created in the retina*: https://pmc.ncbi.nlm.nih.gov/articles/PMC2951406/
- Mauss et al. (2017), *Visual Circuits for Direction Selectivity*: https://doi.org/10.1146/annurev-neuro-072116-031335
- Appleby & Manookin (2020), *Selectivity to approaching motion*: https://doi.org/10.7554/eLife.51144
- Liu et al. (2021), *Predictive encoding of motion begins in the primate retina*: https://doi.org/10.1038/s41593-021-00899-1
- Hubel & Wiesel (1962), *Receptive fields, binocular interaction and functional architecture*: https://doi.org/10.1113/jphysiol.1962.sp006837
- Noudoost et al. (2010), *Top-down control of visual attention*: https://pmc.ncbi.nlm.nih.gov/articles/PMC2901796/
- Price & Gavornik (2022), *Efficient Temporal Coding*: https://doi.org/10.3389/fncom.2022.929348
- Huang et al. (2023), *A review of visual sustained attention*: https://doi.org/10.7717/peerj.15351

### RL visual, benchmarking y reproducibilidad

- Tassa et al. (2018), *DeepMind Control Suite*: https://arxiv.org/abs/1801.00690
- Srinivas et al. (2020), *CURL*: https://arxiv.org/abs/2004.04136
- Veerapaneni et al. (2020), *Entity Abstraction in Visual Model-Based RL*: https://proceedings.mlr.press/v100/veerapaneni20a.html
- Yoon et al. (2023), *Pre-Training Object-Centric Representations for RL*: https://proceedings.mlr.press/v202/yoon23c.html
- Zhang et al. (2019), *SOLAR*: https://proceedings.mlr.press/v97/zhang19m/zhang19m.pdf
- Cobbe et al. (2020), *Procgen*: https://proceedings.mlr.press/v119/cobbe20a.html
- Nagarajan, Warnell & Stone, *Deterministic Implementations for Reproducibility in Deep RL*: https://arxiv.org/html/1809.05676v5
- Islam et al. (2017), *Reproducibility of Benchmarked Deep RL*: https://arxiv.org/abs/1708.04133
- Reddi et al. (2019/2020), *MLPerf Inference Benchmark*: https://arxiv.org/abs/1911.02549
- pyperf documentation: https://pyperf.readthedocs.io/en/latest/
- Gymnasium utilities: https://gymnasium.farama.org/api/utils/
- Deng et al. (2024), *Investigating Data Contamination in Modern Benchmarks for LLMs*: https://aclanthology.org/2024.naacl-long.482/
- DeepMind `dm_control` pixel wrapper: https://github.com/google-deepmind/dm_control/blob/main/dm_control/suite/wrappers/pixels.py

## Conclusión

Patio debe avanzar por evidencia acumulativa: primero una base determinista explicable y un protocolo de medición; después modelos compactos sólo cuando exista una carencia concreta; y finalmente representación composicional, autosupervisión y percepción activa como líneas experimentales. La regla de gobierno es sencilla: **ninguna complejidad se promueve por novedad, FLOPs o una cifra externa; se promueve sólo por mejora reproducible, coste medido, incertidumbre controlada y ausencia auditada de fuga**.
