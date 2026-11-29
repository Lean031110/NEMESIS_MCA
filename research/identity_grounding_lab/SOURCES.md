# Fuentes y síntesis científica

Búsqueda exploratoria dirigida, no revisión sistemática. Se priorizaron artículos originales, páginas editoriales o repositorios de autores. Se abrieron las páginas de publicación/arXiv y el PDF del trabajo de percepción activa; el resultado del registro canónico de NÉMESIS se consultó solo como contexto y no se copió ni modificó. No se verificó en este spike la licencia de cada repositorio de código ni se replicaron resultados publicados. Las fuentes [1]–[8] sostienen mecanismos ya conocidos; este laboratorio no reclama novedad por combinarlos.

## Síntesis por enfoque

### A. Rasgos perceptivos y heurísticas manuales

Forma, color, textura, partes visibles y transformaciones simples pueden expresarse con vectores pequeños, distancias y descriptores de bajo coste. Son adecuados para un mundo de sprites con paleta limitada y CPU modesta si la percepción ya entrega regiones/rasgos estables. La limitación es que puntos de vista, iluminación y oclusión pueden cambiar esos rasgos; objetos distintos pueden colisionar en el mismo descriptor. El baseline `caracteristicas_manuales` fija una ponderación y el sistema de prototipos conserva promedios de vistas. La prueba aquí no segmenta píxeles, así que no prueba la extracción perceptiva desde imágenes. DeepSORT muestra la eficacia del término de apariencia junto con gating de movimiento, pero su descriptor de aspecto requiere entrenamiento offline con un conjunto grande de reidentificación [1].

**Recursos y adaptación.** Distancia a prototipos es O(d·E) por consulta para d rasgos y E recuerdos; con 11 rasgos es mínimo. Es software gratuito, puro CPU, sin servicios. Recomendación: conservar como baseline obligatorio y primera opción del MVP; añadir invariancias solo si se miden bajo oclusión y cambio de vista.

### B. Embeddings compactos aprendidos y aprendizaje contrastivo

SimCLR demuestra que la composición de augmentations determina la tarea positiva y que el aprendizaje contrastivo mejora con lotes grandes y más cómputo [2]. Slot Attention produce un conjunto de representaciones “slot” para objetos mediante atención competitiva y fue probado en composición no vista [3]. DINOv2 apunta a features transferibles, pero su entrenamiento escala con datos curados y modelos grandes, incluido un ViT de 1B parámetros destilado a modelos menores [4]. Es evidencia de posibilidad técnica, no evidencia de que sea razonable entrenar algo equivalente desde cero en el agente local de NÉMESIS.

**Recursos y adaptación.** Un encoder compacto de 10–100 k parámetros podría correr en CPU, pero requiere conjuntos de vistas variados, augmentations físicamente coherentes, validación incremental y una forma de evitar colisiones. La falsa pareja positiva (dos objetos iguales tratados como la misma instancia) destruye la identidad individual; usar el ID verdadero para construir positivos contradiría las reglas del proyecto. El prototipo implementado reduce el riesgo de gasto: aprende pesos diagonales desde pares de perturbaciones no etiquetadas, con 11 números y cómputo lineal. No se presenta como red contrastiva ni como SOTA. Su resultado solamente justifica experimentar con una representación aprendida más capaz si mejora al baseline con separación por entidades.

**Adecuación.** NÉMESIS no debería usar un backbone foundation pesado como requisito runtime. Si las imágenes reales muestran que las características manuales no bastan, probar encoder convolucional pequeño en CPU, entrenado offline con augmentations del motor y validación por identidad/condición; congelar una versión reproducible y medir bytes, CPU y deriva.

### C. Continuidad temporal y memoria de instancias

DeepSORT combina asociación por movimiento (filtro de Kalman/Mahalanobis) y apariencia; mantiene una galería visual por trayectoria y gestiona tracks temporales [1]. Su contribución muestra por qué el movimiento ayuda a corto plazo y la apariencia puede reidentificar tras oclusión prolongada. La continuidad solo es evidencia: dos entidades cruzándose, objetos estacionarios idénticos o un cambio largo de escena pueden romper el enlace. En los escenarios de personajes parecidos del laboratorio, se diferencia la trayectoria observada de cada actor; no se entrega su identidad persistente.

**Recursos y adaptación.** Una memoria de tracks y coincidencia bipartita/gating puede ejecutarse en CPU. Para NÉMESIS se propone conservar posición relativa, tiempo desde última observación y covarianza de predicción como evidencia probabilística, sin persistir un identificador del motor. El baseline prototípico actual usa trayectoria poco; queda como limitación experimental, no como victoria asumida.

### D. Memoria probabilística de identidad e incertidumbre

Una arquitectura de datos asociativos debe guardar hipótesis, evidencia a favor/en contra, fuentes de evidencia, tiempo y conflictos. El score de similitud no es automáticamente una probabilidad. DeepSORT aplica umbrales/gating a distancias, mientras Guo et al. muestran que las confidencias de clasificadores modernos pueden estar mal calibradas y evalúan calibración post hoc como temperature scaling [5]. El ECE de este spike es únicamente descriptivo, de bins fijos y cinco semillas; no ofrece garantía de cobertura ni probabilidad calibrada.

**Recursos y adaptación.** Prototipos y medias/varianzas ocupan unos cientos de bytes de payload lógico por entidad, con recuperación lineal. El agente probabilístico del código calcula una distribución normalizada sobre unas pocas hipótesis, pero sus priors/temperatura son heurísticos: la etiqueta “probabilística” designa forma de representación, no calibración demostrada. En una integración, mantener hipótesis separadas y usar calibración conformal/posterior en validación retenida. Una opción técnicamente segura es responder solo cuando la hipótesis supera umbral y margen, y abstenerse en caso contrario.

### E. Grounding referencial lingüístico

Los trabajos de comprensión de expresiones referenciales muestran que comparar objetos dentro del contexto visual ayuda a seleccionar el referente, en benchmarks con imágenes y lenguaje [6]. En la prueba actual se simplifica a una palabra transcrita y una escena: gaze observable enseña una asociación de palabra a características, y luego la observación se compara contra candidatos presentes. No hay ASR, pragmática, composicionalidad, diálogo abierto ni aprendizaje de vocabulario libre. Si dos candidatos tienen percepto idéntico, la referencia no queda identificada por la señal provista.

**Recursos y adaptación.** Léxico con promedios de rasgos de 11 dimensiones y búsqueda por candidatos visibles: CPU mínima, almacenamiento O(vocabulario×dimensión). El protocolo de NÉMESIS debe separar palabra percibida, objeto atendido y verdad evaluativa. Las palabras no deben mapearse a una categoría que el mundo adjunte como etiqueta.

### F. Identificación activa

Le, Saxena y Ng proponen elegir acciones de manipulación/navegación que maximicen información mutua respecto de la detección de objetos y describen el cociente información/coste; en sus pruebas con 35 objetos, reportaron identificación correcta de 23 con percepción pasiva y 34 con su método activo [7]. Es un informe técnico con robótica y detector específicos; sus cifras no son transferibles a este simulador ni validan la política actual.

**Recursos y adaptación.** El método local usa una regla simple: solicitar una vista posterior cuando el score de confianza cae bajo el umbral. Una futura política puede estimar `E[entropía antes − entropía después] / coste_cpu_y_accion` para opciones disponibles. Sin modelo de efectos de acción aprendido ni costos físicos, la prueba activa de este spike es una demostración de interfaz, no una prueba de planificación informativa. La acción no puede fabricar información si los candidatos son observacionalmente idénticos.

### G. Aprendizaje secuencial, replay y compresión

El replay puede reducir el olvido en aprendizaje continuo sin etiquetas de frontera de tarea, y un buffer aleatoriamente limitado puede acercarse a uno ilimitado en los dominios reportados por Rolnick et al. [8]. El trabajo ICCV sobre C2ASR selecciona ejemplos para replay usando estabilidad de augmentations, con experimentos en benchmarks de aprendizaje auto-supervisado continuo [9]. Aquí no se entrenan pesos neuronales secuencialmente: se actualizan medias de prototipos, luego se cuantiza una copia de memoria. Por tanto, este escenario mide deriva de prototipos y coste lógico, no olvido catastrófico de una red.

**Recursos y adaptación.** Replay de episodios selectos o gists puede mantenerse offline y CPU-local. Antes de considerar replay o consolidación como mecanismo del producto, hay que mostrar ventaja contra memoria por instancia y medir almacenamiento real, recuperación, retención y latencia. Cuantización reduce la representación en el experimento solo si la representación reconstruida conserva desempeño.

## Fuentes consultadas

[1] Nicolai Wojke, Alex Bewley y Dietrich Paulus. “Simple Online and Realtime Tracking with a Deep Association Metric.” 2017, preprint arXiv:1703.07402. Describe fusión de movimiento y descriptor de apariencia para el tracking/reidentificación online. DOI arXiv: [10.48550/arXiv.1703.07402](https://doi.org/10.48550/arXiv.1703.07402). [Página y texto](https://arxiv.org/abs/1703.07402).

[2] Ting Chen, Simon Kornblith, Mohammad Norouzi y Geoffrey Hinton. “A Simple Framework for Contrastive Learning of Visual Representations.” ICML 2020, PMLR 119, pp. 1597–1607. Analiza augmentations, proyección y coste de entrenamiento contrastivo. DOI arXiv: [10.48550/arXiv.2002.05709](https://doi.org/10.48550/arXiv.2002.05709). [arXiv](https://arxiv.org/abs/2002.05709), [PMLR](https://proceedings.mlr.press/v119/chen20j.html).

[3] Francesco Locatello et al. “Object-Centric Learning with Slot Attention.” NeurIPS 2020. Propone slots que se especializan mediante atención competitiva para descomponer escenas. DOI arXiv: [10.48550/arXiv.2006.15055](https://doi.org/10.48550/arXiv.2006.15055). [arXiv](https://arxiv.org/abs/2006.15055), [código del grupo de autores](https://github.com/google-research/google-research/tree/master/slot_attention).

[4] Maxime Oquab et al. “DINOv2: Learning Robust Visual Features without Supervision.” 2023, arXiv:2304.07193. Reporta features visuales transferibles obtenidas por preentrenamiento autosupervisado a gran escala y destilación. DOI arXiv: [10.48550/arXiv.2304.07193](https://doi.org/10.48550/arXiv.2304.07193). [arXiv](https://arxiv.org/abs/2304.07193), [implementación oficial](https://github.com/facebookresearch/dinov2).

[5] Chuan Guo, Geoff Pleiss, Yu Sun y Kilian Q. Weinberger. “On Calibration of Modern Neural Networks.” ICML 2017, PMLR 70, pp. 1321–1330. Estudia descalibración y temperature scaling. DOI arXiv: [10.48550/arXiv.1706.04599](https://doi.org/10.48550/arXiv.1706.04599). [arXiv](https://arxiv.org/abs/1706.04599), [PMLR](https://proceedings.mlr.press/v70/guo17a.html).

[6] Licheng Yu, Patrick Poirson, Shan Yang, Alexander C. Berg y Tamara L. Berg. “Modeling Context in Referring Expressions.” ECCV 2016, pp. 69–85. Evalúa el papel del contexto y comparación visual entre objetos para expresión referencial. DOI arXiv: [10.48550/arXiv.1608.00272](https://doi.org/10.48550/arXiv.1608.00272). [arXiv](https://arxiv.org/abs/1608.00272).

[7] Quoc V. Le, Ashutosh Saxena y Andrew Y. Ng. “Active Perception: Interactive Manipulation for Improving Object Detection.” Stanford University Technical Report, 2010. El autor lista el trabajo como informe técnico; la estrategia maximiza información mutua ajustada por coste de acción. DOI: no localizado en la página bibliográfica consultada. [PDF de autores](https://ai.stanford.edu/~quocle/activevision.pdf), [lista de publicaciones](https://cs.stanford.edu/~quocle/publications.html).

[8] David Rolnick, Arun Ahuja, Jonathan Schwarz, Timothy P. Lillicrap y Greg Wayne. “Experience Replay for Continual Learning.” NeurIPS 2019. Evalúa replay y buffers limitados en secuencias de tareas de Atari/DMLab. DOI arXiv: [10.48550/arXiv.1811.11682](https://doi.org/10.48550/arXiv.1811.11682). [arXiv](https://arxiv.org/abs/1811.11682).

[9] H. Cheng et al. “Contrastive Continuity on Augmentation Stability Rehearsal for Continual Self-Supervised Learning.” ICCV 2023. Propone selección de ejemplos de replay basada en estabilidad de augmentations. DOI: no verificado en esta consulta. [ICCV Open Access](https://openaccess.thecvf.com/content/ICCV2023/html/Cheng_Contrastive_Continuity_on_Augmentation_Stability_Rehearsal_for_Continual_Self-Supervised_Learning_ICCV_2023_paper.html), [PDF del congreso](https://openaccess.thecvf.com/content/ICCV2023/papers/Cheng_Contrastive_Continuity_on_Augmentation_Stability_Rehearsal_for_Continual_Self-Supervised_Learning_ICCV_2023_paper.pdf).

## Verificación y límites bibliográficos

Los títulos/autores de [1]–[6], [8] y [9] se cotejaron en arXiv, PMLR, CVF Open Access o en la página de autores correspondiente; el informe de percepción activa se verificó en la bibliografía del autor. Los DOI de arXiv se escriben como DOI de registro arXiv/DataCite y no como DOI de conferencia cuando no se comprobó este último. No se inspeccionaron licencia ni commit de cada código enlazado. La selección no es exhaustiva y no demuestra novedad de NÉMESIS.
