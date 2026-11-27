# Documento 1 — Investigación científica y estado del arte

**Proyecto NÉMESIS — Metabolic Cognitive Architecture (MCA)**
Versión del documento: 0.1 (fase de diseño, sin implementación)
Fecha: 27 de noviembre de 2026

---

## 0. Cómo leer este documento

Este documento responde a una sola pregunta: *¿qué se ha demostrado ya, qué se ha propuesto sin demostrar y qué sigue abierto?* No es un resumen promocional del campo. Cada entrada indica qué se midió, en qué condiciones y con qué límites.

Tres advertencias metodológicas que afectan a todo el proyecto:

1. **Nada de lo citado aquí demuestra que NÉMESIS vaya a funcionar.** La literatura demuestra piezas aisladas en entornos distintos de un mundo social 2D persistente. La integración es la hipótesis, no el resultado.
2. **Los números citados son de los autores originales**, no replicaciones nuestras. Cuando un resultado depende de una GPU grande, se indica, porque NÉMESIS se propone para CPU modesta.
3. **La búsqueda de patentes no se ha ejecutado** en esta fase (solo búsqueda bibliográfica y de repositorios). La sección 7 define el protocolo exacto que debe ejecutarse antes de publicar cualquier reivindicación de novedad.

Convención de etiquetas usada en todo el documento:

- **[DEMOSTRADO]** resultado empírico publicado, con métricas.
- **[PARCIAL]** demostrado en un régimen estrecho (juguete, un dominio, supervisado).
- **[PROPUESTA]** arquitectura o argumento sin validación empírica decisiva.
- **[ABIERTO]** problema reconocido sin solución general.

---

## 1. Mapa del problema

NÉMESIS persigue una relación favorable entre **capacidad cognitiva**, **recursos** y **crecimiento**. Eso descompone la pregunta en cinco subproblemas que la literatura trata por separado:

| Subproblema | Pregunta operativa | Estado del arte |
|---|---|---|
| Representación | ¿Cómo predecir y actuar sin procesar píxeles? | Modelos del mundo latentes, maduros en RL |
| Persistencia | ¿Cómo aprender sin sobrescribir? | Replay y modularidad, parcialmente resueltos |
| Asignación | ¿Qué computar y qué no? | Sparsity/MoE maduros en escala, no en agente único |
| Autonomía | ¿Qué aprender primero? | Curiosidad por progreso de aprendizaje, validada en robots |
| Crecimiento | ¿Cuándo vale la pena una capacidad nueva? | Prácticamente sin resolver con criterio económico |

La tesis de NÉMESIS es que **el cuello de botella no es el número de parámetros, sino la política de asignación de cómputo y la estructura de la memoria**. La literatura apoya esa dirección de forma indirecta (secciones 3.3, 3.5, 4.2), pero no la ha medido como variable independiente en un agente de desarrollo.

---

## 2. Método de la revisión

- **Fuentes primarias**: arXiv, PMLR, NeurIPS/ICML/ICLR proceedings, Nature, Science, PNAS, JMLR, IEEE, ACM, PLOS.
- **Criterio de inclusión**: trabajo con mecanismo descrito y, cuando se afirma un resultado, con métrica y baseline.
- **Criterio de exclusión**: preprints sin evaluación, divulgación sin detalle, resultados solo en blog.
- **Verificación**: cada referencia de esta versión fue contrastada contra el registro del editor o el repositorio del autor. Los años indican primera publicación del trabajo citado.
- **Limitación declarada**: revisión no sistemática (no hay protocolo PRISMA, no hay doble codificador). Es una revisión de diseño, suficiente para justificar decisiones, insuficiente para afirmar exhaustividad.

---

## 3. Tecnologías relevantes

### 3.1 Modelos del mundo y aprendizaje predictivo

**DreamerV3 — Hafner, Pasukonis, Ba, Lillicrap (arXiv 2023; *Nature* 640:647–653, 2025).**
Problema: un mismo algoritmo de RL que no requiera reajuste de hiperparámetros por dominio. Mecanismo: modelo del mundo recurrente en espacio latente (RSSM) + actor-crítico entrenado sobre trayectorias imaginadas; técnicas de robustez (symlog, free bits, normalización por percentiles). Resultado **[DEMOSTRADO]**: una sola configuración supera o iguala especialistas en más de 150 tareas de 8 dominios; primer agente que obtiene diamantes en Minecraft sin datos humanos ni currículo. Límites: el propio artículo reporta ~0,4 % de episodios con diamante a 100 M de pasos y ~8,9 días-GPU A100 para ese dominio; el entorno usa espacio de acciones MineRL con *crafting* abstracto, no el juego crudo. Reutilización: el código es público (github.com/danijar/dreamerv3); verificar el LICENSE del commit concreto antes de incorporar. Para NÉMESIS es la referencia de **cómo estructurar un predictor latente útil**, no de costo computacional.

**World Models — Ha & Schmidhuber (NeurIPS 2018; arXiv:1803.10122).**
Problema: separar percepción/predicción (modelo grande) de control (controlador pequeño). Resultado **[DEMOSTRADO, régimen estrecho]**: política entrenada íntegramente dentro del “sueño” del modelo y transferida al entorno real. Límite crítico y muy relevante para NÉMESIS: el agente explota defectos del modelo. En *Take Cover*, con temperatura baja, la puntuación virtual fue 2.086 ± 140 frente a 193 ± 58 reales; el ajuste de temperatura cambia el resultado de forma no monotónica. **Lección de diseño**: todo “sueño” necesita un detector de explotación del modelo y validación contra el mundo.

**JEPA — LeCun (posición, OpenReview, junio 2022); I-JEPA (Assran et al., CVPR 2023).**
Problema: predecir en espacio de representación en vez de píxeles. Estado **[PROPUESTA]** en su forma completa (arquitectura cognitiva con planificación jerárquica); **[PARCIAL]** en sus instancias de representación auto-supervisada. No existe evidencia publicada de que la arquitectura completa de LeCun funcione como agente autónomo. Se adopta la idea de predecir en espacio abstracto, no el marco entero.

### 3.2 Aprendizaje continuo y olvido catastrófico

**Complementary Learning Systems — McClelland, McNaughton & O'Reilly (Psychological Review 102:419–457, 1995); actualización Kumaran, Hassabis & McClelland (Trends Cogn. Sci. 2016).**
Problema: un sistema de aprendizaje rápido y solapado interfiere con el conocimiento previo. Mecanismo: sistema rápido de representaciones separadas (hipocampo) + sistema lento distribuido (neocorteza), unidos por *replay*. **[DEMOSTRADO]** como modelo explicativo y computacional; es la justificación teórica más fuerte para la separación episódico/semántico de NÉMESIS.

**EWC — Kirkpatrick et al. (PNAS 2017); SI — Zenke et al. (2017); MAS — Aljundi et al. (2018); PNN — Rusu et al. (2016); PackNet — Mallya & Lazebnik (CVPR 2018).**
Resultado **[PARCIAL]**: reducen el olvido en secuencias de tareas con fronteras definidas. Límites documentados: EWC requiere conocer las tareas y una Fisher diagonal; su efecto se desvanece al ajustar modelos grandes (Kruengkrai & Yamagishi, COLING 2022, necesitaron λ de 10⁵–10⁷); PNN crece al menos linealmente en parámetros y de forma cuadrática en conexiones laterales; PackNet satura la capacidad y depende de poda iterativa. Kemker et al. (AAAI 2018) concluyen explícitamente que “el olvido catastrófico no está resuelto”. **Consecuencia**: NÉMESIS no debe apoyarse en una sola técnica; necesita replay + modularidad + presupuesto.

**Replay de sueño — Tadros et al. (PLOS Comput. Biol. 2022, SNN); Golden et al. (Nature Communications 2022, SRC); Bazhenov et al. (2026, replay tras secuencias).**
**[DEMOSTRADO]** en clasificación por tareas: la reactivación offline sin datos externos recupera parte del rendimiento perdido y reduce el olvido. Límite: casi toda la evidencia es en *split-MNIST/CIFAR* con fronteras de tarea; no hay demostración en agentes sociales con memoria episódica estructurada.

### 3.3 Computación dispersa y modular

**MoE — Shazeer et al. (ICLR 2017); Switch Transformer — Fedus, Zoph & Shazeer (JMLR 23, 2022).**
**[DEMOSTRADO]**: coste de cómputo constante con muchos más parámetros; hasta 7× de aceleración de preentrenamiento con los mismos recursos. Límites que importan en CPU: **todos los parámetros deben residir en RAM** (un MoE 8×7B requiere memoria de un denso 47B); los routers se desbalancean sin pérdidas auxiliares; el beneficio marginal cae por encima de ~256 expertos (Fedus et al.; ST-MoE 2022). **Lección**: para NÉMESIS la modularidad debe ser de *módulos pequeños y pocos* (decenas), no de expertos masivos; el ahorro real viene de no ejecutar, no de tener muchos parámetros dormidos.

**SNN y neuromórfico.**
Davies et al., “Loihi” (IEEE Micro 2018). Backpropagation en hardware neuromórfico (Nature Communications 2024): 95,7 % en MNIST, 0,6 mJ por muestra, 1,5 ms. Benchmarking (Frontiers in Neuroscience 2022): los sistemas neuromórficos están al menos cuatro órdenes de magnitud por debajo del cerebro en eficiencia, y parte de la ventaja se paga en precisión. **[PARCIAL]** en eficiencia; **[ABIERTO]** en entrenamiento profundo estable. **Decisión**: NÉMESIS no usará SNN en la v0.1. Un SNN en CPU simulada suele ser *más* caro que una MLP pequeña; la ventaja aparece solo con event-driven hardware o entradas dispersas reales.

**HDC/VSA — Kanerva (Cognitive Computation 1:139–159, 2009); SDM — Kanerva (1988); survey Schlegel et al. (ACM CSUR 2022).**
**[DEMOSTRADO, cualitativo]**: binding/bundling/permutación permiten representar estructuras composicionales en vectores de 1.000–10.000 bits con operaciones baratas y tolerantes a ruido. Límites: capacidad limitada por dimensión, no aprende representaciones por sí mismo, el unbinding requiere búsqueda combinatoria o *resonator networks*. **Uso en NÉMESIS**: candidato para similitud y composición en la memoria semántica, no como núcleo de aprendizaje. Se adopta como *opción medida*, no como dogma.

### 3.4 Formación de conceptos

**Bayesian Program Learning — Lake, Salakhutdinov & Tenenbaum (Science 350:1332–1338, 2015).**
**[DEMOSTRADO]**: aprendizaje de conceptos de un solo ejemplo en Omniglot, con desempeño de clasificación a nivel humano y generalización generativa. Límite: el DSL es diseñado a mano para caracteres; no escala a percepción natural sin ingeniería. **Lección**: la composicionalidad explícita compra eficiencia de muestra; NÉMESIS usará un DSL restringido para conceptos y habilidades, aceptando el costo de diseño.

**NELL — Mitchell et al. (AAAI 2015; CACM 61(5), 2018).**
**[DEMOSTRADO]**: más de 120 millones de creencias con confianza y procedencia, aprendiendo 24 h/día desde 2010. **Y el dato más útil para nosotros**: los propios autores listan como limitación la ausencia de autorreflexión y de asignación de esfuerzo — NELL seguía trabajando en categorías saturadas sin notarlo. Eso es exactamente el hueco que el **metabolizador + introspector** de NÉMESIS intenta cubrir, y conviene citarlo como motivación, no como validación.

### 3.5 Curiosidad y motivación intrínseca

**Oudeyer, Kaplan & Hafner (IEEE Trans. Evol. Comput. 2007); Oudeyer & Kaplan (Frontiers in Neurorobotics 2007); R-IAC (Baranes & Oudeyer 2009).**
**[DEMOSTRADO, robots]** que una recompensa intrínseca basada en **progreso de aprendizaje** autoorganiza currículos por etapas (cuerpo → objetos → interacción vocal) sin preprogramar etapas. Es la evidencia más directa de que “aprender lo aprendible” es una política viable.

**Pathak et al. (ICML 2017); Burda et al. (2018).**
**[DEMOSTRADO]** en VizDoom/Super Mario: el error de predicción auto-supervisado sirve como curiosidad. **Límite documentado por los propios autores**: con dinámica estocástica el agente persigue entropía (“noisy TV problem”). **Consecuencia**: NÉMESIS debe usar progreso de aprendizaje o información mutua, no error bruto.

### 3.6 Arquitecturas cognitivas y espacio de trabajo global

**GWT — Baars (1988); Dehaene, Kerszberg & Changeux (PNAS 1998); LIDA — Franklin et al. (tutorial, BICA 2016); Global Latent Workspace — VanRullen & Kanai (Trends Neurosci. 2021).**
**[PARCIAL]**: existen implementaciones funcionales (LIDA, Java, código abierto) con ciclo cognitivo, codelets, memoria episódica y broadcasting. **[ABIERTO]**: no hay evidencia publicada de que la GWT produzca ventajas medibles sobre arquitecturas modulares sin cuello de botella en tareas de agente. Se adopta como **mecanismo de compresión de atención** (capacidad limitada, broadcast), justificable por costo, no por teoría de la conciencia.

### 3.7 Memoria externa y recuperación

**kNN-LM — Khandelwal et al. (ICLR 2020); RETRO — Borgeaud et al. (ICML 2022).**
**[DEMOSTRADO]**: RETRO iguala a GPT-3 y Jurassic-1 en The Pile con ~25× menos parámetros, usando una base de 2 billones de tokens. **Lección central para la hipótesis de NÉMESIS**: parte de la “capacidad” se puede externalizar a memoria recuperable en lugar de pesos. Nuestro caso es cualitativamente distinto (memoria episódica propia, no corpus), pero el principio —**conocimiento en índice, no en parámetros**— es el mismo y está respaldado.

### 3.8 Inferencia activa

**Friston (Nature Rev. Neurosci. 2010); deep active inference (Ueltzhöffer 2018); validación in vitro (Nature Communications 2023).**
**[PARCIAL]**: principio unificador con validación en sistemas pequeños; implementaciones en robótica de prueba de concepto (PR2 simulado, 2016). Límite explícito en la literatura: el paso más costoso es la búsqueda de políticas, que “puede ser significativamente caro” en espacios de alta dimensión. **Decisión**: se toma el vocabulario (sorpresa, valor de información) y no el formalismo completo.

---

## 4. Síntesis: qué está resuelto, qué no

### 4.1 Resuelto (con condiciones)

| Capacidad | Evidencia | Condición |
|---|---|---|
| Predecir en espacio latente | DreamerV3, World Models | muchos datos, GPU |
| Externalizar conocimiento a memoria | RETRO, kNN-LM | corpus/indexación |
| Currículo por progreso | Oudeyer et al. | espacios sensoriomotores simples |
| Reducir olvido con replay | SRC, CLS | tareas delimitadas |
| Ejecutar solo una fracción del modelo | MoE | parámetros en RAM |
| Aprender de pocos ejemplos con estructura | BPL | DSL diseñado |

### 4.2 No resuelto

1. **[ABIERTO] Crecimiento con criterio económico.** No hay literatura que defina *cuándo* un módulo nuevo paga su costo en un agente que aprende en línea. PNN y DEN crecen; nadie mide el retorno por parámetro en el mismo agente a lo largo del desarrollo.
2. **[ABIERTO] Metabolismo como política aprendida.** La sparsity existe (MoE, poda, activación condicional), pero se decide por arquitectura o por router entrenado con la tarea, no por un presupuesto explícito de recursos con costo medido.
3. **[ABIERTO] Procedencia y contradicción.** Los KB tipo NELL tienen confianza y procedencia, pero no hay mecanismos publicados que usen el *tipo* de procedencia (observado/contado/inferido/hipótesis) para modular aprendizaje y curiosidad en un agente encarnado.
4. **[ABIERTO] Consolidación sin renderizado.** El replay existe; la consolidación selectiva sobre memoria episódica estructurada y con modelo del mundo (sin reconstruir píxeles) está poco explorada.
5. **[ABIERTO] Olvido catastrófico en flujos sin fronteras.** Casi toda la evidencia usa tareas separadas.
6. **[ABIERTO] Medir comprensión vs. comportamiento.** No hay métrica aceptada que distinga “parece que sabe” de “tiene un modelo utilizable”.

### 4.3 Tecnologías descartadas para la v0.1 (y por qué)

| Descartado | Motivo |
|---|---|
| SNN como núcleo | costo de simulación en CPU, entrenamiento inestable, sin hardware neuromórfico |
| LLM como núcleo | consumo y dependencia; no necesitamos lenguaje abierto para la hipótesis |
| Meta-learning tipo MAML | coste de segundo orden; el presupuesto no lo justifica |
| Inferencia activa completa | búsqueda de políticas demasiado cara en tiempo real |
| HDC como sustrato único | capacidad limitada; útil solo como índice/composición |

---

## 5. Análisis de originalidad (con humildad explícita)

Esta sección distingue cuatro categorías y **no afirma novedad mundial**. Una búsqueda bibliográfica no sistemática no puede establecer primacía.

**a) Ya desarrollado y disponible para reutilizar**
Memoria episódica indexada, replay priorizado, EWC, gating top-k, curiosidad por error de predicción, modelos del mundo latentes, DSL de habilidades, GWT como cuello de botella atencional.

**b) Parcialmente resuelto**
Curiosidad por progreso (robots, no agentes sociales persistentes); modularidad con poda (clasificación, no desarrollo); procedencia en KB (texto, no percepción); sueño/replay (tareas delimitadas).

**c) Abierto**
Crecimiento modular con criterio coste-beneficio medido en el mismo agente; metabolismo computacional aprendido y evaluado contra presupuesto fijo; consolidación selectiva sin render; resolución de contradicciones con procedencia tipada.

**d) Combinaciones que no hemos encontrado publicadas**
1. Un **asignador de presupuesto** que trata operaciones cognitivas (recordar, predecir, planificar, preguntar) como acciones con costo medido en el mismo bucle que la política de comportamiento.
2. **Curiosidad modulada por procedencia**: el valor de una experiencia depende de si la creencia involucrada es observada, contada o inferida, y de su grado de conflicto.
3. **Compuerta de crecimiento con prueba estadística y techo duro de costo** (no “crece si mejora”, sino “crece si mejora lo suficiente para pagar su RAM y su latencia”).
4. **Sueño que opera sobre eventos estructurados** y no sobre observaciones, con detección de explotación del modelo.

Estas cuatro son **hipótesis de investigación**, no contribuciones. Cada una tiene un experimento falsable en el Documento 5.

**Riesgo de originalidad**: cualquiera de estas combinaciones puede existir en literatura gris, tesis no indexadas o patentes. El protocolo de la sección 7 es obligatorio antes de cualquier publicación.

---

## 6. Fuentes y verificabilidad

Referencias primarias citadas (formato abreviado; todas contrastadas):

1. Hafner, Pasukonis, Ba, Lillicrap. *Mastering diverse control tasks through world models.* Nature 640:647–653 (2025); arXiv:2301.04104.
2. Ha, Schmidhuber. *Recurrent World Models Facilitate Policy Evolution.* NeurIPS 2018; arXiv:1803.10122.
3. LeCun. *A Path Towards Autonomous Machine Intelligence.* OpenReview, 2022 (position paper).
4. McClelland, McNaughton, O'Reilly. *Why there are complementary learning systems…* Psychological Review 102(3):419–457 (1995).
5. Kumaran, Hassabis, McClelland. *What learning systems do intelligent agents need?* Trends Cogn. Sci. 20(7) (2016).
6. Kirkpatrick et al. *Overcoming catastrophic forgetting in neural networks.* PNAS 114(13) (2017).
7. Rusu et al. *Progressive Neural Networks.* arXiv:1606.04671 (2016).
8. Mallya, Lazebnik. *PackNet.* CVPR 2018.
9. Kemker et al. *Measuring Catastrophic Forgetting in Neural Networks.* AAAI 2018.
10. Fedus, Zoph, Shazeer. *Switch Transformers.* JMLR 23 (2022).
11. Shazeer et al. *Outrageously Large Neural Networks.* ICLR 2017.
12. Davies et al. *Loihi: A Neuromorphic Manycore Processor.* IEEE Micro 38(1) (2018).
13. *The backpropagation algorithm implemented on spiking neuromorphic hardware.* Nature Communications (2024).
14. *Benchmarking Neuromorphic Hardware and Its Energy Expenditure.* Frontiers in Neuroscience (2022).
15. Kanerva. *Hyperdimensional Computing…* Cognitive Computation 1:139–159 (2009).
16. Kanerva. *Sparse Distributed Memory.* MIT Press (1988).
17. Lake, Salakhutdinov, Tenenbaum. *Human-level concept learning through probabilistic program induction.* Science 350:1332–1338 (2015).
18. Mitchell et al. *Never-Ending Learning.* AAAI 2015; CACM 61(5):103–115 (2018).
19. Oudeyer, Kaplan, Hafner. *Intrinsic Motivation Systems for Autonomous Mental Development.* IEEE TEC 11(2) (2007).
20. Baranes, Oudeyer. *R-IAC.* ICDL 2009.
21. Pathak, Agrawal, Efros, Darrell. *Curiosity-driven Exploration by Self-supervised Prediction.* ICML 2017.
22. Dehaene, Kerszberg, Changeux. *A neuronal model of a global workspace…* PNAS 95(24) (1998).
23. Franklin et al. *A LIDA cognitive model tutorial.* BICA 16:105–130 (2016).
24. VanRullen, Kanai. *Deep learning and the Global Workspace Theory.* Trends Neurosci. (2021).
25. Khandelwal et al. *Generalization through Memorization: Nearest Neighbor Language Models.* ICLR 2020.
26. Borgeaud et al. *Improving Language Models by Retrieving from Trillions of Tokens.* ICML 2022.
27. Friston. *The free-energy principle: a unified brain theory?* Nature Rev. Neurosci. 11 (2010).
28. Tadros et al. *Sleep prevents catastrophic forgetting in spiking neural networks…* PLOS Comput. Biol. (2022).
29. Golden et al. *Sleep-like unsupervised replay reduces catastrophic forgetting…* Nature Communications (2022).
30. Kruengkrai, Yamagishi. *Mitigating the Diminishing Effect of EWC.* COLING 2022.

---

## 7. Protocolo obligatorio antes de reivindicar novedad

1. **Bibliográfica**: OpenAlex + Semantic Scholar + arXiv con cadenas en inglés: `"compute budget" AND "cognitive architecture"`, `"learning progress" AND "modular growth"`, `"provenance" AND "episodic memory" AND agent`, `"metabolic" AND "neural network" AND allocation`. Ventana 2015–2026, más citación hacia atrás de los 10 trabajos más cercanos.
2. **Tesis**: ProQuest y repositorios DART-Europe; las tesis contienen arquitecturas que nunca se publican como artículo.
3. **Código**: GitHub con `topic:cognitive-architecture`, `topic:developmental-robotics`, `topic:world-model`, filtrando por actividad y licencia.
4. **Patentes**: Google Patents y Espacenet; CPC `G06N3/04`, `G06N3/08`, `G06N5/02`, `G06N5/022`, `A63F13/67`, `G06F9/50`. Registrar número, fecha, reivindicación independiente y si cubre “asignación de recursos computacionales en agente”.
5. **Registro**: tabla con fecha de consulta, cadena, base y resultados; guardar en el repositorio del proyecto (fase posterior).
6. **Regla**: ninguna afirmación del tipo “no existe” o “somos los primeros” se permite hasta completar 1–4 con registro. La formulación aceptable es la de la sección 5: “no hemos encontrado”.

---

## 8. Consecuencias directas para el diseño

Cinco decisiones quedan justificadas por esta revisión y se desarrollan en el Documento 2:

1. **Memoria antes que pesos.** El conocimiento generalizado vivirá en un grafo semántico y en habilidades ejecutables; los pesos se reservan para percepción y predicción. Evidencia: RETRO/kNN-LM, CLS, BPL, NELL.
2. **Replay obligatorio, no opcional.** Sin replay, el olvido es la predicción por defecto. Evidencia: CLS, SRC, Kemker et al.
3. **Modularidad pequeña y con techo.** Decenas de módulos de miles de parámetros, no expertos masivos. Evidencia: costos de MoE en RAM y rendimientos decrecientes.
4. **Curiosidad por progreso, no por sorpresa bruta.** Evidencia: Oudeyer; noisy-TV de Pathak/Burda.
5. **Sin SNN ni LLM en el núcleo.** No hay evidencia de que aporten a la hipótesis bajo el presupuesto objetivo, y ambos encarecen la v0.1.

Lo que **no** puede decidirse todavía por falta de evidencia: tamaño exacto del predictor, dimensión de los embeddings, número óptimo de módulos, y si la procedencia tipada mejora realmente la muestra necesaria. Esos cuatro puntos son variables experimentales, no constantes de diseño (Documento 5).
