# Comparación experimental: píxeles frente a sensor estructurado y representación intermedia

**Proyecto:** NÉMESIS Visual Research Lab — Patio  
**Fecha de acceso a las fuentes:** 2026-12-01  
**Alcance:** diseño de una comparación experimental para un mundo 2D pixel-art, CPU-first, determinista y con agente sin ground truth. Esta nota separa hechos publicados, limitaciones e hipótesis para NÉMESIS.

## Hechos verificables

1. **Un mismo entorno puede exponer estado de baja dimensión, píxeles o ambos.** DeepMind Control Suite devuelve por defecto observaciones de características de baja dimensión; su wrapper oficial puede sustituirlas por imágenes o conservarlas junto con los píxeles. En su benchmark original se evaluaron por separado características de estado y entradas RGB de 84×84, no una combinación estado+píxeles como condición principal [1] [2]. Esto hace viable un protocolo de control con semillas, dinámica y acciones idénticas, cambiando solo la observación.

2. **La entrada de píxeles no es automáticamente equivalente al estado estructurado.** En el benchmark original, el agente D4PG entrenado con píxeles resolvió muchas tareas, pero falló completamente en algunas; los autores atribuyen parte de esos fallos a vistas de cámara que no capturan simultáneamente objetivos de navegación y detalles del cuerpo del agente [1]. La limitación es relevante para Patio: una representación visual puede perder información por oclusión, escala, resolución o encuadre, incluso si el mundo subyacente es determinista.

3. **La comparación estado frente a píxeles depende del algoritmo y del presupuesto de datos.** CURL reportó que su pipeline puramente visual casi igualó en eficiencia de muestras a SAC con estado en la mayoría de 16 tareas DMControl probadas y que igualó la mediana basada en estado en el régimen de 500k pasos; el mismo trabajo también señala que la ventaja no se mantiene igual en todos los entornos y que el apilado temporal mejora a menudo la discriminación dinámica [2]. Es un resultado de un método concreto, no una ley general ni una medición de CPU.

4. **Una representación intermedia puede aprenderse sin supervisión de objetos explícita.** OP3 aprende representaciones de entidades a partir de observaciones visuales crudas sin supervisión y las usa para predicción y planificación. En tareas de apilado de bloques, el artículo reporta generalización a configuraciones nuevas y a más entidades que las vistas durante el entrenamiento [3]. Esto respalda estudiar una capa intermedia, pero no demuestra que sea barata, determinista ni superior en un mundo pixel-art pequeño.

5. **La representación estructurada puede mejorar generalización, pero su beneficio en RL no debe asumirse.** El estudio de Yoon et al. diseñó un benchmark visual centrado en objetos precisamente porque la utilidad de preentrenar representaciones object-centric para RL no se había evaluado sistemáticamente. Sus objetivos incluyen eficiencia de muestras y generalización fuera de distribución, pero también examinan limitaciones en entornos visualmente complejos y la elección del pooling [4]. Por tanto, una representación intermedia debe medirse con ablaciones y no justificarse solo por calidad de segmentación o intuición.

6. **SOLAR muestra una ruta intermedia distinta: aprender un embedding útil para dinámica y control sin conocer el estado latente ni la función de coste.** En sus experimentos con imágenes, el método aprendió modelos locales para control y comparó contra PPO, VAE y MPC; el trabajo describe mejoras de eficiencia de muestras en varias tareas simuladas, con sesgo de modelado y diferencias de rendimiento asintótico frente a métodos model-free [5]. La evidencia apoya medir utilidad para control, no solo reconstrucción visual.

7. **El sensor estructurado tiene una ventaja experimental importante: hace explícitas las variables observables y reduce la ambigüedad de percepción.** Esta afirmación se sigue del contrato del wrapper oficial y de la separación metodológica de DMControl entre características de estado y píxeles [1] [6]. No implica que el sensor sea siempre más realista: puede filtrar información que un agente visual tendría que descubrir y puede introducir conocimiento privilegiado si entrega coordenadas semánticas perfectas.

## Limitaciones y lectura para Patio

Los resultados publicados no son una medición directa de NÉMESIS: usan tareas, cámaras, arquitecturas, hardware y presupuestos de entrenamiento diferentes. DMControl no es un mundo 2D pixel-art, y los trabajos de representación intermedia suelen usar redes y entrenamiento que no satisfacen por sí solos el requisito CPU-first. Además, “sin ground truth” debe distinguirse de “sin recompensa”: OP3 y métodos relacionados pueden aprender sin etiquetas de objetos, pero el agente sigue recibiendo señales de interacción, recompensa o dinámica según el experimento.

La principal confusión a evitar es llamar “estado estructurado” a una lectura que ya contiene la respuesta semántica. Si Patio entrega directamente `objetivo_x`, `objetivo_y`, `enemigo_tipo` y `peligro`, esa condición es un oráculo útil como techo de control, no una percepción comparable a RGB. Una condición más justa es documentar qué campos son físicamente observables, cuál es su precisión y qué información se oculta deliberadamente.

## Protocolo recomendado para NÉMESIS Visual Research Lab — Patio

Construir un banco de tareas pequeño y determinista con la misma semilla, dinámica, mapa, horizonte, recompensas y espacio de acciones para tres observadores:

- **Píxeles:** render RGB de baja resolución, por ejemplo 32×32 o 48×48, con una política de preprocesado fija y un presupuesto CPU medido.
- **Sensor estructurado:** vector compacto de entidades y relaciones observables, con campos documentados (posición relativa, velocidad discretizada, tipo, visibilidad y distancia). No incluir variables internas no observables; mantener una variante “oráculo” separada solo como techo.
- **Representación intermedia:** un encoder pequeño y congelado o actualizado con objetivos auto-supervisados deterministas, que produzca slots/entidades o un embedding temporal. No usar etiquetas de objetos ni máscaras de ground truth. Guardar también una variante de características intermedias calculadas por reglas, para separar el coste de percepción aprendida del coste del agente.

Mantener constante el agente posterior a la observación cuando sea posible. Reportar, por condición y semilla, retorno final, pasos hasta un umbral, tasa de éxito, varianza entre episodios, memoria, tiempo de CPU por paso y estabilidad frente a cambios de paleta, sprites, oclusión y posición de cámara. Añadir una prueba de intervención: cambiar solo el render (paleta/textura) sin cambiar la dinámica; el sensor estructurado debería permanecer estable y la entrada RGB podría degradarse. Añadir otra prueba de información: ocultar temporalmente el objetivo o un enemigo para medir si la representación intermedia mantiene estado útil o alucina.

La hipótesis de trabajo para Patio es: **el sensor estructurado será el techo de eficiencia y el píxel la condición de máxima generalidad; una representación intermedia ligera puede ofrecer el mejor compromiso entre invariancia visual y coste, pero solo si su extracción es suficientemente determinista, barata y no introduce información privilegiada.** La recomendación concreta es empezar con un experimento factorial de tres observadores × dos niveles de variación visual × al menos cinco semillas, y no elegir arquitectura por retorno único. El criterio de promoción al MVP debe exigir paridad de determinismo, presupuesto CPU explícito, degradación acotada ante cambios visuales y una mejora reproducible frente a píxeles puros en al menos una métrica de eficiencia sin perder la trazabilidad del contenido observado.

## Referencias

[1]: https://arxiv.org/abs/1801.00690 "DeepMind Control Suite (2018)"

[2]: https://arxiv.org/abs/2004.04136 "CURL: Contrastive Unsupervised Representations for Reinforcement Learning (2020)"

[3]: https://proceedings.mlr.press/v100/veerapaneni20a.html "Entity Abstraction in Visual Model-Based Reinforcement Learning (2020)"

[4]: https://proceedings.mlr.press/v202/yoon23c.html "An Investigation into Pre-Training Object-Centric Representations for Reinforcement Learning (2023)"

[5]: https://proceedings.mlr.press/v97/zhang19m/zhang19m.pdf "SOLAR: Deep Structured Representations for Model-Based Reinforcement Learning (2019)"

[6]: https://github.com/google-deepmind/dm_control/blob/main/dm_control/suite/wrappers/pixels.py "dm_control pixel observation wrapper, official repository (consultado 2026-12-01)"
