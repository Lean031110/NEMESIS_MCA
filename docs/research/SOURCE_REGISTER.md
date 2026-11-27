# Registro de fuentes científicas

Proyecto NÉMESIS MCA · Registro v1.1 · Fecha de consulta: 2026-11-27
Método y criterios: `docs/RESEARCH_PROTOCOL.md`; síntesis: `docs/research/STATE_OF_THE_ART.md`.

## Cómo leer este registro

- **Tipo:** `PR` revisado por pares · `PP` preprint · `TR` informe técnico · `IMPL` implementación · `PAT` patente · `SEC` revisión/secundaria.
- **Verificación:** escala de cinco niveles, sin saltos:
  - `N1` **localizada** (existe una referencia con título y venue plausibles, sin comprobar metadatos).
  - `N2` **metadatos comprobados** (título, autores, año y venue contra el registro del editor).
  - `N3` **DOI comprobado** (el identificador resuelve al artículo y coincide con los metadatos).
  - `N4` **licencia de código comprobada** en un commit concreto.
  - `N5` **resultado replicado** por NÉMESIS.

  Ninguna entrada de este registro supera **N3**. Ninguna es **N4** (no se verificó licencia en commit) ni **N5** (no se replicó nada). Marcar `N2` no significa «verificado»: significa «autores y venue comprobados, DOI pendiente».
- **Ninguna entrada de este registro demuestra que NÉMESIS funcione.** Cada una respalda una afirmación local, listada en la columna «Afirmación respaldada».
- Las licencias de código se refieren al repositorio del proyecto citado, no a los pesos ni a los datos. Deben re-verificarse en el commit que se use.

## Búsqueda ejecutada

| Campo | Valor |
|---|---|
| Bases | arXiv, PMLR, NeurIPS/ICML/ICLR proceedings, Nature, Science, PNAS, JMLR, IEEE Xplore, ACM DL, PLOS, OpenReview |
| Ventana | 1988–2026 (por mecanismo, no por fecha de publicación) |
| Cadenas | `world model`; `catastrophic forgetting`; `continual learning replay`; `conditional computation`; `mixture of experts`; `neuromorphic efficiency`; `hyperdimensional computing`; `Bayesian program learning`; `intrinsic motivation learning progress`; `global workspace`; `retrieval augmented`; `active inference` |
| Criterio de inclusión | mecanismo descrito + métrica y baseline cuando se afirma un resultado |
| Criterio de exclusión | preprint sin evaluación, divulgación sin detalle, resultado solo en blog |
| Exhaustividad | **no sistemática**; sin PRISMA, sin doble codificador |
| Patentes | **no ejecutada**. CPC previstos: G06N3/04, G06N3/08, G06N5/02, G06N5/022, A63F13/67, G06F9/50 |

## Registro

| ID | Título | Autores | Año | Venue/estado | DOI/arXiv/URL | Tipo | Verif. | Afirmación respaldada | Limitaciones | Código/licencia |
|---|---|---|---:|---|---|---|---|---|---|---|
| SRC-0001 | Mastering diverse control tasks through world models | Hafner, Pasukonis, Ba, Lillicrap | 2025 | Nature 640:647–653 (arXiv 2023) | arXiv:2301.04104 | PR | N2 | Un RSSM único con una sola configuración resuelve >150 tareas de 8 dominios; referencia de predictor latente | ~8,9 días-GPU A100 en el dominio Minecraft; ~0,4 % de episodios con diamante a 100 M pasos; no es un resultado de CPU | github.com/danijar/dreamerv3; licencia a verificar en commit |
| SRC-0002 | Recurrent World Models Facilitate Policy Evolution | Ha, Schmidhuber | 2018 | NeurIPS 2018 | arXiv:1803.10122 | PR | N2 | Entrenar la política dentro del modelo y transferirla es viable | El agente explota defectos del modelo: 2.086 ± 140 virtual vs 193 ± 58 real en *Take Cover* | Código del autor; licencia a verificar |
| SRC-0003 | A Path Towards Autonomous Machine Intelligence | LeCun | 2022 | OpenReview, posición | OpenReview id pendiente | PP | N2 | Predicción en espacio de representación (JEPA) como alternativa a predecir píxeles | Documento de posición; sin validación de la arquitectura completa como agente | n/a |
| SRC-0004 | Why there are complementary learning systems in the hippocampus and neocortex | McClelland, McNaughton, O'Reilly | 1995 | Psychological Review 102(3):419–457 | DOI pendiente | PR | N2 | Justifica separar sistema rápido episódico y sistema lento semántico unidos por replay | Modelo explicativo, no una arquitectura de ingeniería; sin métricas de agente | n/a |
| SRC-0005 | What learning systems do intelligent agents need? Complementary learning systems theory updated | Kumaran, Hassabis, McClelland | 2016 | Trends Cogn. Sci. 20(7) | DOI pendiente | PR | N2 | Actualización de CLS para agentes que aprenden de forma continua | Revisión teórica | n/a |
| SRC-0006 | Overcoming catastrophic forgetting in neural networks | Kirkpatrick et al. | 2017 | PNAS 114(13) | DOI pendiente | PR | N2 | EWC reduce olvido en secuencias con fronteras de tarea | Requiere Fisher diagonal y conocer las tareas; efecto se desvanece al crecer el modelo | n/a |
| SRC-0007 | Continual Learning with Deep Generative Replay | Shin et al. | 2017 | NeurIPS 2017 | arXiv pendiente | PR | N2 | El replay generativo mitiga olvido sin almacenar datos crudos | Coste de generar; Degeneración del generador | A verificar |
| SRC-0008 | Progressive Neural Networks | Rusu et al. | 2016 | arXiv | arXiv:1606.04671 | PP | N2 | Congelar columnas y añadir módulos evita olvido | Crecimiento al menos lineal en parámetros y cuadrático en conexiones laterales | A verificar |
| SRC-0009 | PackNet: Adding Multiple Tasks to a Single Network by Iterative Pruning | Mallya, Lazebnik | 2018 | CVPR 2018 | DOI pendiente | PR | N2 | La poda iterativa permite reutilizar capacidad con un presupuesto fijo | Satura la capacidad; depende de poda y orden de tareas | A verificar |
| SRC-0010 | Measuring Catastrophic Forgetting in Neural Networks | Kemker et al. | 2018 | AAAI 2018 | DOI pendiente | PR | N2 | El olvido catastrófico no está resuelto en flujos reales | Benchmark con fronteras de tarea | A verificar |
| SRC-0011 | Outrageously Large Neural Networks: The Sparsely-Gated Mixture-of-Experts Layer | Shazeer et al. | 2017 | ICLR 2017 | arXiv pendiente | PR | N2 | El gating disperso desacopla parámetros de cómputo | Todos los parámetros deben residir en RAM; routers se desbalancean sin pérdida auxiliar | A verificar |
| SRC-0012 | Switch Transformers: Scaling to Trillion Parameter Models with Simple and Efficient Sparsity | Fedus, Zoph, Shazeer | 2022 | JMLR 23 | arXiv pendiente | PR | N2 | Cómputo constante con muchos más parámetros; beneficio marginal decrece | Escala de lenguaje; no transferible directamente a un agente pequeño en CPU | A verificar |
| SRC-0013 | Loihi: A Neuromorphic Manycore Processor with On-Chip Learning | Davies et al. | 2018 | IEEE Micro 38(1) | DOI pendiente | PR | N2 | Existe hardware neuromórfico con aprendizaje en chip | No es hardware de consumo; no hay evidencia de ventaja en tareas cognitivas complejas | n/a |
| SRC-0014 | The backpropagation algorithm implemented on spiking neuromorphic hardware | Renner, Sheldon, Zlotnik, Tao, Sornborger | 2024 | Nature Communications 15:9691 | 10.1038/s41467-024-53827-9 | PR | N3 | Backprop en hardware neuromórfico (Intel Loihi), red 400-400-10: **95,7 % de exactitud media tras 60 épocas**; **96,3 % como mejor resultado**; **97,3 % de media y 97,5 % como mejor resultado** en la lectura top-1 **previa al umbral** (Tabla 1); **≈0,6 mJ (0,59 mJ reportado) y 1,5 ms por muestra** en los núcleos Loihi | Prueba de concepto: red pequeña, MNIST/Fashion-MNIST y hardware Loihi concreto; no demuestra la eficiencia de una arquitectura cognitiva general ni se extrapola a este proyecto | n/a |
| SRC-0015 | Benchmarking Neuromorphic Hardware and Its Energy Expenditure | Ostrau, Klarhorst, Thies, Rückert | 2022 | Frontiers in Neuroscience 16:873935 | 10.3389/fnins.2022.873935 | PR | N3 | Con su modelo de energía, los sistemas neuromórficos actuales son **al menos cuatro órdenes de magnitud** menos eficientes que el cerebro; aun con fabricación moderna quedarían 2–3 órdenes | Extrapolación desde benchmarks y un modelo de energía, **no** una medición de cerebro completo; depende de la carga y de la plataforma; parte de la ventaja se paga en precisión | n/a |
| SRC-0016 | Hyperdimensional Computing: An Introduction to Computing in Distributed Representation with High-Dimensional Random Vectors | Kanerva | 2009 | Cognitive Computation 1:139–159 | DOI pendiente | PR | N2 | Binding/bundling con vectores de 1.000–10.000 bits representan estructura composicional con operaciones baratas | Capacidad limitada por dimensión; no aprende representaciones | n/a |
| SRC-0017 | Sparse Distributed Memory | Kanerva | 1988 | MIT Press (libro) | ISBN pendiente | SEC | N2 | Memoria asociativa direccionable por contenido con tolerancia a ruido | No es un mecanismo de aprendizaje profundo | n/a |
| SRC-0018 | Human-level concept learning through probabilistic program induction | Lake, Salakhutdinov, Tenenbaum | 2015 | Science 350:1332–1338 | DOI pendiente | PR | N2 | Un DSL explícito permite aprendizaje de conceptos con muy pocos ejemplos | DSL diseñado a mano para caracteres; no escala a percepción natural sin ingeniería | A verificar |
| SRC-0019 | Never-Ending Learning | Mitchell et al. | 2015 / 2018 | AAAI 2015; CACM 61(5):103–115 | DOI pendiente | PR | N2 | >120 M creencias con confianza y procedencia aprendidas de forma continua | Los autores señalan ausencia de autorreflexión y de asignación de esfuerzo | A verificar |
| SRC-0020 | Intrinsic Motivation Systems for Autonomous Mental Development | Oudeyer, Kaplan, Hafner | 2007 | IEEE Trans. Evol. Comput. 11(2) | DOI pendiente | PR | N2 | La recompensa por progreso de aprendizaje autoorganiza currículos | Robots con espacios sensoriomotores simples | A verificar |
| SRC-0021 | What is Intrinsic Motivation? A Typology of Computational Approaches | Oudeyer, Kaplan | 2007 | Frontiers in Neurorobotics | DOI pendiente | PR | N2 | Taxonomía de motivación intrínseca; distingue novedad, sorpresa y progreso | Revisión teórica | n/a |
| SRC-0022 | R-IAC: Robust Intrinsically Motivated Exploration and Active Learning | Baranes, Oudeyer | 2009 | ICDL 2009 | DOI pendiente | PR | N2 | El progreso de aprendizaje con bandit robusto funciona en exploración real | Dominio robótico acotado | A verificar |
| SRC-0023 | Curiosity-driven Exploration by Self-supervised Prediction | Pathak, Agrawal, Efros, Darrell | 2017 | ICML 2017 | arXiv pendiente | PR | N2 | El error de predicción auto-supervisado sirve como curiosidad en VizDoom/Super Mario | El propio trabajo documenta el problema del estímulo estocástico («noisy TV») | A verificar |
| SRC-0024 | Large-Scale Study of Curiosity-Driven Learning | Burda et al. | 2018 | arXiv | arXiv pendiente | PP | N2 | La curiosidad por error de predicción no supera sistemáticamente baselines en 54 entornos | Confirma que la señal bruta es frágil | A verificar |
| SRC-0025 | A neuronal model of a global workspace in effortful cognitive tasks | Dehaene, Kerszberg, Changeux | 1998 | PNAS 95(24) | DOI pendiente | PR | N2 | El espacio de trabajo global como cuello de botella con difusión selectiva | Modelo neurobiológico, no una arquitectura de agente | n/a |
| SRC-0026 | A LIDA cognitive model tutorial | Franklin et al. | 2016 | Biologically Inspired Cognitive Architectures 16:105–130 | DOI pendiente | PR | N2 | Existe una implementación funcional de arquitectura cognitiva con ciclo y memoria | Sin evidencia de ventaja medible sobre arquitecturas modulares sin cuello de botella | LIDA, Java; licencia a verificar |
| SRC-0027 | Deep learning and the Global Workspace Theory | VanRullen, Kanai | 2021 | Trends in Neurosciences | DOI pendiente | SEC | N2 | Propuesta de usar un workspace latente de capacidad limitada | Propuesta teórica sin validación como agente | n/a |
| SRC-0028 | Generalization through Memorization: Nearest Neighbor Language Models | Khandelwal et al. | 2020 | ICLR 2020 | arXiv pendiente | PR | N2 | La recuperación de vecinos mejora un LM sin reentrenar | Depende de un corpus; coste de índice a gran escala | A verificar |
| SRC-0029 | Improving Language Models by Retrieving from Trillions of Tokens | Borgeaud et al. | 2022 | ICML 2022 | arXiv pendiente | PR | N2 | RETRO iguala modelos mucho mayores con ~25× menos parámetros y 2 B de tokens indexados | Corpus masivo; no es memoria episódica propia | A verificar |
| SRC-0030 | The free-energy principle: a unified brain theory? | Friston | 2010 | Nature Rev. Neurosci. 11 | DOI pendiente | SEC | N2 | Vocabulario de sorpresa y valor de información | La inferencia activa completa es computacionalmente cara en espacios grandes | n/a |

**Precisión sobre SRC-0014 (F3-17).** Las cuatro cifras no son intercambiables y no se presentan como una sola: 95,7 % es la **media tras 60 épocas**; 96,3 % es el **mejor resultado** con el criterio de decisión principal; 97,3 % (media) y 97,5 % (mejor) corresponden a una **lectura top-1 distinta, previa al umbral**, que la Tabla 1 del artículo reporta por separado. Escribir «97,5 % como variante de 96,3 %» borraba esa distinción y hacía parecer que el resultado principal era 97,5 %. La energía y la latencia son **por muestra y por núcleo Loihi**, no del sistema completo ni de este proyecto. La limitación se mantiene: es una prueba de concepto en una tarea de clasificación de imágenes sobre hardware neuromórfico, y no respalda ninguna afirmación de eficiencia de NÉMESIS.

### Fuentes adicionales citadas en la defensa

| ID | Título | Autores | Año | Venue/estado | DOI/arXiv/URL | Tipo | Verif. | Afirmación respaldada | Limitaciones | Código/licencia |
|---|---|---|---:|---|---|---|---|---|---|---|
| SRC-0031 | Sleep prevents catastrophic forgetting in spiking neural networks by forming a joint synaptic weight representation | Tadros et al. | 2022 | PLOS Computational Biology | DOI pendiente | PR | N2 | El replay offline recupera parte del rendimiento perdido | SNN y tareas delimitadas; no agentes sociales | A verificar |
| SRC-0032 | Sleep-like unsupervised replay reduces catastrophic forgetting in artificial neural networks | Golden et al. | 2022 | Nature Communications | DOI pendiente | PR | N2 | Replay no supervisado tipo sueño reduce olvido | Split-MNIST/CIFAR con fronteras de tarea | A verificar |
| SRC-0033 | Mitigating the Diminishing Effect of Elastic Weight Consolidation | Kruengkrai, Yamagishi | 2022 | COLING 2022 | DOI pendiente | PR | N2 | EWC necesita λ de 10⁵–10⁷ en modelos grandes; su efecto se desvanece | Dominio NLP | A verificar |
| SRC-0034 | Simple and Scalable Predictive Uncertainty Estimation using Deep Ensembles | Lakshminarayanan, Pritzel, Blundell | 2017 | NeurIPS 2017 | arXiv:1612.01474 | PR | N2 | Evaluaron ensembles de **5 y 15** miembros: ambos mejoran calibración y NLL frente a una red única, y el de 15 no siempre supera al de 5 | **No evaluaron 3 ni 4 miembros.** No puede citarse como requisito de «mínimo 5» ni como prueba de que 3–4 carezcan de fundamento. Es clasificación/regresión, no un agente con memoria | A verificar |
| SRC-0035 | On Calibration of Modern Neural Networks | Guo et al. | 2017 | ICML 2017 | arXiv pendiente | PR | N2 | Las redes modernas están mal calibradas; ECE es una métrica útil pero dependiente del binning | ECE sesgada con pocos datos por bin | A verificar |

## Vacíos declarados

1. **Patentes:** no se ejecutó la búsqueda. La afirmación «no hemos encontrado una implementación publicada» de `docs/DESIGN_REVIEW.md` se limita a las bases y cadenas de la tabla superior y **no constituye una prueba de novedad**.
2. **DOI:** 33 de 35 entradas quedan en `N2` (metadatos comprobados, DOI pendiente). Solo SRC-0014 y SRC-0015 alcanzan `N3` en esta revisión. Se conserva el identificador arXiv o el venue, que permite localizarlas, pero un revisor debe completar la verificación antes de publicar.

5. **Afirmación corregida sobre ensembles.** La versión anterior de SRC-0034 afirmaba que «los ensembles de ≥5 miembros dan incertidumbre calibrada; 3–4 no está justificado por esta fuente». Es una lectura más fuerte que el artículo: los autores evaluaron 5 y 15, y no probaron 3 ni 4. La entrada se reescribe para describir exactamente lo que se hizo. **Corregido (R-11).**
3. **Licencias de código:** ninguna licencia de repositorio de terceros se verificó en un commit concreto. No se ha adoptado código de terceros.
4. **Réplicas:** no se replicó ninguno de los resultados citados. Son cifras de los autores.
