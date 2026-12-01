# NÉMESIS Visual Research Lab — Procesamiento visual biológico

**Fecha de acceso de las fuentes:** 2026-12-01  
**Alcance:** retina, vías visuales, movimiento, atención y principios computacionales aplicables a un mundo 2D pixel-art, CPU-first, determinista y sin ground truth.

## Resumen

La evidencia disponible no describe la visión biológica como una cámara seguida por un clasificador único. La retina ya transforma la señal: separa incrementos y decrementos de luminancia, mantiene canales paralelos con diferentes resoluciones y dinámicas, y produce respuestas sensibles a movimiento. En primates, además, la selectividad a movimiento de aproximación y ciertos componentes de predicción temporal aparecen antes de la corteza. Las vías posteriores agregan campos receptivos y selectividad de orientación, mientras que la atención modula la ganancia, la variabilidad y el enrutamiento de señales mediante redes distribuidas, con una contribución importante de circuitos frontoparietales y talámicos.

Para NÉMESIS, la traducción más defendible no es “copiar el cerebro”, sino construir una cadena de observables deterministas y auditables: luminancia/contraste local → canales ON/OFF y centro-alrededor → energía temporal y movimiento → agrupación por regiones/objetos → prioridad atencional explícita → memoria predictiva y acción. Debe tratarse como una hipótesis de ingeniería inspirada en biología, no como una réplica neuronal ni como evidencia de que un módulo concreto produzca inteligencia general.

## Hechos verificables

1. **La retina crea canales paralelos con funciones distintas.** La revisión de Schiller describe canales ON y OFF para incrementos y decrementos de luz, y canales midget y parasol: el primero está asociado con detalle fino, información espectral y profundidad estereoscópica; el segundo con movimiento, parpadeo y paralaje de movimiento, con subdivisiones ON/OFF. También describe el sistema óptico accesorio en la estabilización de la imagen. Esto respalda separar explícitamente señales de cambio positivo, cambio negativo y movimiento, no reducir la entrada a una sola intensidad. [1]

2. **La retina contiene circuitos de selectividad direccional y computa movimiento mediante poblaciones.** La revisión de Mauss et al. resume que células ganglionares direccionales reciben mecanismos inhibitorios y excitatorios distribuidos en circuitos especializados, y que la actividad poblacional codifica múltiples corrientes de información de movimiento. La propia revisión advierte que la selectividad depende del estímulo y de mecanismos que interactúan, por lo que una única “celda detectora de movimiento” es una simplificación. [2]

3. **En retina de macaco se observó preferencia por texturas que se aproximan.** Appleby y Manookin registraron cinco tipos de células ganglionares en preparación *in vitro* y reportaron preferencia por movimiento de aproximación; además, mostraron mediante análisis de salida de spikes y un modelo computacional que circuitos posteriores pueden detectar aproximación usando esa salida. El resultado sitúa componentes elementales de esa computación en la entrada retiniana de la vía dorsal, pero no demuestra que toda percepción de peligro o profundidad esté resuelta en la retina. [3]

4. **La codificación predictiva del movimiento puede comenzar en la retina de primate.** Liu et al. reportaron codificación predictiva de movimiento en retina de primate y estudiaron respuestas a estímulos naturales y dinámicos. Es evidencia de una transformación temporal temprana, no una prueba de que la retina mantenga un modelo semántico del mundo ni de que “predicción” implique conciencia o planificación. [4]

5. **La jerarquía visual cortical empieza a combinar campos receptivos y arquitectura funcional.** El trabajo clásico de Hubel y Wiesel caracterizó campos receptivos, interacción binocular y arquitectura funcional en corteza visual estriada del gato. Es una base experimental para hablar de selectividad espacial, orientación y organización jerárquica; sus especies, estímulos y condiciones experimentales no autorizan una equivalencia directa con un mundo pixel-art ni con el comportamiento de un agente. [5]

6. **La atención top-down mejora la selección y modifica la actividad en varias etapas.** Noudoost et al. revisan evidencia de que la atención a estímulos seleccionados mejora la percepción y se refleja en actividad neural a múltiples niveles. Los posibles mecanismos incluyen aumento de señal, cambios de eficacia sináptica, sincronía, reducción de variabilidad correlacionada y cambios en campos receptivos; el origen y la causalidad exacta de todos esos efectos siguen siendo incompletos. [6]

7. **La codificación eficiente ofrece un principio computacional plausible, pero no una ley suficiente.** Price y Gavornik resumen que las escenas naturales tienen redundancias espacio-temporales y que filtros retinales centro-alrededor y bipásicos pueden reducir correlaciones previsibles, haciendo resaltar cambios o sorpresas. El mismo artículo subraya que las teorías de codificación eficiente y predicción son difíciles de probar de forma completa en sistemas con poblaciones grandes, dinámica temporal y realimentación. [7]

8. **Los modelos computacionales de atención no equivalen a mecanismos establecidos.** Una revisión de atención sostenida señala que las rutas precisas entre corteza frontal, cíngulo y estructuras subcorticales no están completamente identificadas; además, distintos paradigmas miden contenidos cognitivos distintos y muchos modelos de aprendizaje automático sacrifican interpretabilidad neuronal. [8]

## Implicaciones para NÉMESIS Visual Research Lab — Patio

### Recomendación concreta

Implementar como objeto de investigación un **pipeline perceptivo determinista de seis etapas**, sin modelos pesados y con cada salida registrada para replay:

1. **Preprocesado retinal:** convertir el frame a luminancia fija y calcular dos mapas separados de incremento/decremento temporal (ON/OFF), más un filtro centro-alrededor con kernels enteros o racionales normalizados. Mantener los bordes y saturación documentados.
2. **Movimiento:** calcular energía temporal local usando pares de diferencias espaciales y temporales en varias orientaciones discretas; conservar magnitud, dirección, persistencia y divergencia/convergencia aproximada. No afirmar que esto sea una implementación de la retina: es una aproximación ingenieril inspirada en sus canales.
3. **Vías paralelas:** mantener al menos una vía de detalle lento/espacial y otra de cambio rápido/movimiento. Comparar ablaciones: intensidad sola, ON/OFF, movimiento sin ON/OFF y combinación completa.
4. **Agrupación sin ground truth:** formar regiones candidatas mediante conectividad, consistencia temporal y coherencia de movimiento. La etiqueta debe ser “hipótesis de entidad” o “track”, no objeto verdadero. El agente sólo recibe estas observaciones, nunca coordenadas o estados ocultos del mundo.
5. **Atención explícita:** calcular una prioridad auditable como combinación ponderada de novedad, contraste, movimiento, aproximación, persistencia, incertidumbre y relevancia de la tarea. Separar saliencia bottom-up de objetivos top-down; un objetivo puede cambiar los pesos, pero el replay debe registrar ese cambio.
6. **Memoria predictiva y decisión:** mantener estados de corto plazo con límites fijos, predecir el siguiente observación y medir error de predicción. Usar el error como señal de sorpresa/actualización, no como prueba de que el agente “comprende” la escena.

### Experimentos falsables y métricas

- **Ablación de canales:** si ON/OFF aporta algo, debería mejorar detección de cambios de luminancia con igual presupuesto CPU frente a intensidad sola. Medir precisión operacional, falsos positivos, latencia, operaciones, RAM y estabilidad ante cambios de paleta.
- **Movimiento:** presentar traslaciones, expansiones, contracciones y fondos con textura. La hipótesis es que un canal de divergencia mejora la detección de aproximación; medir tasa de detección, anticipación temporal y falsas alarmas. No extrapolar automáticamente desde el macaco *in vitro* al agente.
- **Atención:** introducir distractores salientes y objetivos persistentes. Medir tiempo hasta seleccionar el objetivo, switches atencionales, pérdida de eventos raros y coste computacional. Comparar atención sólo bottom-up, sólo top-down y combinación.
- **Predicción:** reproducir secuencias deterministas con regularidades y violaciones controladas. La hipótesis es que el error de predicción concentra recursos de actualización; medir compresión de estado, detección de novedad y recuperación después de una sorpresa.
- **Robustez y límites:** variar resolución, tasa de frames, oclusión, paleta, iluminación y velocidad. Registrar qué falla y bajo qué supuestos; no presentar una mejora en una tarea sintética como evidencia de similitud biológica.

## Limitaciones, incertidumbres e hipótesis

**Hecho:** la retina y las vías visuales tempranas realizan transformaciones no triviales antes de la corteza. **Hipótesis de ingeniería:** una descomposición ON/OFF, centro-alrededor y movimiento puede producir observaciones más útiles y baratas que un frame RGB sin procesar en Patio. Esa hipótesis debe compararse con baselines simples y con un presupuesto equivalente.

**Hecho:** hay evidencia de predicción y selectividad temprana para movimiento en preparaciones y especies concretas. **Límite:** los resultados no establecen un algoritmo universal del cerebro, ni resuelven atención, memoria episódica, semántica o planificación. Las diferencias de especie, tarea, estímulo y preparación experimental son materialmente relevantes.

**Hecho:** la atención puede modular señal y ruido en varias áreas. **Hipótesis de ingeniería:** una prioridad con memoria y realimentación puede aproximar una función útil de selección. **Límite:** “atención” en el agente es un mecanismo de asignación de cómputo; no debe describirse como experiencia subjetiva ni como equivalente neuronal.

**Hipótesis de laboratorio:** para un agente sin ground truth, la combinación de sorpresa temporal, coherencia de movimiento y persistencia debería ser un mejor criterio de selección que la saliencia instantánea. Debe aceptarse como hipótesis sólo si supera ablaciones con métricas predefinidas y replay determinista.

## Fuentes

[1] Peter H. Schiller, “Parallel information processing channels created in the retina,” 2010, *PNAS*. https://pmc.ncbi.nlm.nih.gov/articles/PMC2951406/  
Afirmación respaldada: existencia y funciones diferenciadas de canales ON/OFF, midget/parasol y sistema óptico accesorio.

[2] Alex S. Mauss, Anna L. Vlasits, Alexander Borst, Marla B. Feller, “Visual Circuits for Direction Selectivity,” 2017, *Annual Review of Neuroscience*. https://doi.org/10.1146/annurev-neuro-072116-031335  
Afirmación respaldada: circuitos y mecanismos de selectividad direccional; la revisión de movimiento consultada también está disponible en https://www.annualreviews.org/doi/10.1146/annurev-vision-091517-034048.

[3] Todd R. Appleby, Michael B. Manookin, “Selectivity to approaching motion in retinal inputs to the dorsal visual pathway,” 2020, *eLife*. https://doi.org/10.7554/eLife.51144  
Afirmación respaldada: preferencia de células ganglionares de retina de macaco por texturas en aproximación y modelo de computación downstream.

[4] Belle Liu, Arthur S. Hong, Fred M. Rieke, Michael B. Manookin, “Predictive encoding of motion begins in the primate retina,” 2021, *Nature Neuroscience*. https://doi.org/10.1038/s41593-021-00899-1  
Afirmación respaldada: evidencia de codificación predictiva del movimiento en retina de primate.

[5] David H. Hubel, T. N. Wiesel, “Receptive fields, binocular interaction and functional architecture in the cat’s visual cortex,” 1962, *The Journal of Physiology*. https://doi.org/10.1113/jphysiol.1962.sp006837  
Afirmación respaldada: caracterización experimental de campos receptivos, interacción binocular y arquitectura funcional cortical.

[6] Behrad Noudoost, Mindy H. Chang, Nicholas A. Steinmetz, Tirin Moore, “Top-down control of visual attention,” 2010, *Current Opinion in Neurobiology*. https://pmc.ncbi.nlm.nih.gov/articles/PMC2901796/  
Afirmación respaldada: efectos de atención top-down, señal/ruido, variabilidad, sincronía y redes de control; incluye límites sobre causalidad y circuitos.

[7] Byron H. Price, Jeffrey P. Gavornik, “Efficient Temporal Coding in the Early Visual System: Existing Evidence and Future Directions,” 2022, *Frontiers in Computational Neuroscience*. https://doi.org/10.3389/fncom.2022.929348  
Afirmación respaldada: relación entre redundancia natural, filtros retinales, codificación eficiente/predictiva y dificultades de validación.

[8] Huimin Huang, Rui Li, Junsong Zhang, “A review of visual sustained attention: neural mechanisms and computational models,” 2023, *PeerJ*. https://doi.org/10.7717/peerj.15351  
Afirmación respaldada: estado de modelos de atención sostenida, incertidumbre sobre vías neurales y limitaciones de modelos computacionales.

## Registro de calidad de evidencia

Las fuentes [1], [2], [5], [6], [7] y [8] son revisiones o artículos de síntesis; [3] y [4] son trabajos experimentales primarios. Se priorizaron DOI, PubMed/PMC y páginas de editor. No se encontraron razones para afirmar que un único mecanismo explique toda la visión biológica. Las recomendaciones de arquitectura y las métricas propuestas son hipótesis de diseño para NÉMESIS, no resultados demostrados por esas fuentes.
