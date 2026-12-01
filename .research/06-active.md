# NÉMESIS Visual Research Lab — Patio
## Visión activa: cambio de punto de vista, coste de información y oclusiones

**Fecha de acceso de las fuentes:** 2026-12-01.  
**Alcance:** investigación documental para un mundo 2D pixel-art, CPU-first, determinista y con un agente que no recibe ground truth. No se implementó código ni se descargaron modelos pesados.

## Resumen

La visión activa no debe modelarse como “mirar más”, sino como seleccionar acciones de observación que cambien la evidencia disponible para una tarea. La literatura converge en tres requisitos útiles para Patio: (1) representar explícitamente el estado de incertidumbre del agente y la visibilidad parcial; (2) puntuar cada cambio de vista por la información esperada en relación con su coste temporal, espacial o computacional; y (3) tratar las oclusiones como parte del modelo de observación, no como ruido que se elimina después.

Para un entorno 2D determinista, esto permite una formulación pequeña y auditable: el agente mantiene una creencia sobre celdas, entidades y relaciones observables; genera un conjunto discreto de vistas/acciones permitidas; estima para cada una la reducción de incertidumbre y la penaliza por movimiento, latencia y riesgo de perder continuidad perceptiva; ejecuta la mejor acción según un desempate determinista. Esto es una **recomendación de diseño**, no un resultado validado para NÉMESIS.

## Hechos verificables

1. **La percepción activa incluye cambiar la posición del sensor para revelar regiones ocultas y resolver vistas ambiguas.** El survey histórico de Bajcsy et al. enumera explícitamente el cambio de punto de vista como mecanismo para ver partes ocultas por oclusión y para eliminar vistas degeneradas. También señala que el agente debe decidir distancia y ángulo del sensor según la tarea. [1]

2. **La selección de qué percibir está motivada por recursos computacionales limitados.** Bajcsy et al. resumen que la atención selectiva reduce procesamiento y que el conocimiento de tarea puede limitar una complejidad de matching que, en la formulación citada, es NP-completa. La conclusión aplicable a Patio es que una política de observación debe ahorrar cómputo, no solamente maximizar cobertura visual. [1]

3. **La planificación de vistas suele ser intratable en su forma global.** El survey de Zeng et al. indica que encontrar el conjunto globalmente óptimo de vistas para cubrir completamente la superficie de un objeto es NP-completo y que, por ello, los planificadores prácticos buscan secuencias cercanas al óptimo en tiempo aceptable. [2]

4. **Los criterios de selección usados en la práctica combinan información, calidad y coste de movimiento.** Zeng et al. describen el patrón generate-and-test: muestrear vistas candidatas, simular la información nueva y seleccionar según criterios que pueden incluir ganancia informativa, calidad del resultado y coste de movimiento. El mismo survey informa de que los enfoques de síntesis son más baratos computacionalmente, pero pueden perder exactitud y fiabilidad ante oclusión compleja e incertidumbre espacial. [2]

5. **La ganancia informativa puede formularse con incertidumbre probabilística y ray casting que respeta oclusiones.** En la revisión de Zeng et al., una vista proyecta rayos; cada rayo atraviesa voxels desconocidos hasta que un voxel conocido o un límite espacial lo bloquea. La información se cuantifica mediante entropía de Shannon sobre la probabilidad de ocupación, y se describen variantes “occlusion-aware”. En Patio no se necesita copiar voxels 3D: el principio puede trasladarse a celdas 2D y máscaras de visibilidad. [2]

6. **La información por unidad de tiempo es preferible a maximizar información sin coste temporal.** Charrow et al. formulan la planificación como maximizar la información mutua entre el mapa y las mediciones futuras dividida por la duración de los controles. Argumentan que la tasa permite comparar acciones de escalas temporales y espaciales diferentes. También advierten que sumar mediciones como si fueran independientes puede producir planes pobres cuando los campos de vista se solapan significativamente. [3]

7. **La planificación no miope puede tratarse como adquisición activa con costes y restricciones.** Schlotfeldt, Atanasov y Pappas formulan trayectorias de sensing para reducir incertidumbre y muestran, bajo supuestos lineales y gaussianos, una reducción a un problema determinista de planificación; su método A* usa una heurística admisible y consistente para recuperar soluciones óptimas del problema formulado. El resultado no se transfiere automáticamente a Patio: el supuesto gaussiano y el modelo de objetivo en evolución son más fuertes que los necesarios para un mundo 2D discreto. [4]

8. **Cambiar de vista puede mejorar reconocimiento cuando una vista canónica o una parte discriminativa está oculta, pero los resultados dependen del dominio y de la política.** Le, Saxena y Ng describen un sistema que elige acciones para maximizar información mutua y minimizar coste; reportan en su experimento de 35 objetos 23 identificaciones correctas con percepción pasiva frente a 34 con percepción activa. Es un resultado de ese robot, tarea y conjunto de objetos, no una garantía general para Patio. El artículo también muestra un caso en que una vista lateral permite resolver un objeto parcialmente ocluido. [5]

## Limitaciones y lectura crítica

Los resultados anteriores no prueban que una métrica concreta de entropía sea la mejor para un agente sin ground truth. En un mundo pixel-art, una celda puede ser visualmente desconocida por oclusión, por resolución o por ausencia de una característica, y esas causas no son equivalentes. Conviene registrar el motivo de incertidumbre por separado.

La mayoría de la literatura de view planning trata sensores geométricos, mapas 3D o robots físicos. Patio puede aprovechar su mundo discreto y determinista para usar enumeración de acciones y ray casting 2D, pero esa simplificación debe medirse. No debe afirmarse que el coste computacional será bajo hasta instrumentar CPU, latencia y memoria.

La ganancia informativa no es necesariamente la utilidad de la acción. Una vista puede reducir entropía sobre una entidad irrelevante, ser demasiado lenta, romper una tarea en curso o causar que el agente pierda una pista temporal. Por tanto, información, continuidad de la tarea, coste de desplazamiento, coste de procesamiento y riesgo deben aparecer como términos separados y sometidos a ablación.

Los resultados de [5] son un estudio de sistema y no un benchmark universal. El propio planteamiento depende de conocer o estimar el coste de las acciones y de un modelo de cómo las vistas afectan al reconocimiento. En Patio, el modelo debe aprenderse o especificarse con observaciones accesibles, nunca con el estado completo del simulador.

## Recomendación concreta para el laboratorio

Implementar como experimento de laboratorio —no como código en esta fase— un **planificador de vista activa discreto y determinista** con este contrato conceptual:

- **Estado perceptual:** imagen/ventana observable actual, pose conocida por propiocepción, historial corto de observaciones y un mapa de creencias 2D con estados `desconocido`, `visible-libre`, `visible-ocupado`, `ocluido` y `fuera-de-alcance`. El agente no recibe posiciones o etiquetas del simulador.
- **Acciones candidatas:** mantener vista, desplazar una celda en cuatro direcciones, girar si la cámara lo permite, acercarse/alejarse dentro de límites y ejecutar una acción de interacción que cambie la oclusión. Solo se admiten acciones legalmente ejecutables desde el estado perceptual.
- **Modelo de visibilidad:** ray casting 2D determinista desde la cámara hacia celdas de la escena; el primer obstáculo corta cada rayo. Las celdas detrás del obstáculo se marcan como `ocluido`, no como libres ni como vacías.
- **Puntuación experimental:** `utilidad = ganancia_de_información / (1 + coste_tiempo + coste_movimiento + coste_CPU) - penalización_de_riesgo`. Para un primer MVP, calcular ganancia como reducción de entropía de las celdas y variables de tarea afectadas por la acción. Mantener una variante de conteo de celdas desconocidas para comparar una métrica barata contra una métrica probabilística.
- **Dependencia temporal:** descontar o penalizar mediciones solapadas; no sumar automáticamente información de observaciones que comparten rayos o celdas. Comparar una aproximación aditiva barata contra una versión que deduplica celdas/rayos.
- **Determinismo:** ordenar acciones por identificador fijo, usar aritmética y tie-breaks reproducibles, registrar semilla, observación, candidatos, puntuaciones, acción elegida y coste medido. Reproducir la misma trayectoria con la misma semilla y configuración.
- **Evaluación mínima:** escenarios factoriales con oclusión baja/alta, objetivo estático/móvil, coste de movimiento bajo/alto y presupuesto CPU bajo/alto. Comparar política pasiva, política aleatoria, greedy por celdas desconocidas, greedy por reducción de entropía y greedy por utilidad informativa-coste. Medir éxito de tarea, pasos hasta resolver, celdas correctamente identificadas, decisiones erróneas por oclusión, CPU, RAM, latencia y número de cambios de vista.

### Hipótesis falsables propuestas

- **H-ACT-1:** una política que divide ganancia informativa por coste resuelve tareas de identificación con menos pasos o CPU que maximizar ganancia sin coste, manteniendo el mismo umbral de éxito.
- **H-ACT-2:** representar explícitamente `ocluido` reduce falsas inferencias de ausencia frente a tratar lo no visible como libre/vacío.
- **H-ACT-3:** deduplicar evidencia solapada mejora la tasa de información útil por paso en escenas con oclusión y vistas repetidas.

Estas hipótesis deben considerarse no demostradas hasta contar con repeticiones, baselines y métricas pre-registradas. La recomendación más conservadora para el CPU-first es comenzar con enumeración de pocas acciones y ray casting 2D, y añadir planificación no miope solo si la línea base greedy falla bajo oclusión o coste alto.

## Fuentes

[1]: https://pmc.ncbi.nlm.nih.gov/articles/PMC6954017/ "Revisiting active perception — Bajcsy, Hamzaçebi, Campos, and others, 2017"

[2]: https://www.sciopen.com/local/article_pdf/10.1007/s41095-020-0179-3.pdf "View planning in robot active vision: A survey of systems, algorithms, and applications — Zeng et al., 2020"

[3]: https://www.roboticsproceedings.org/rss11/p03.pdf "Information-Theoretic Planning with Trajectory Optimization for Dense 3D Mapping — Charrow et al., 2015"

[4]: https://natanaso.github.io/ref/Schlotfeldt_InfoBounds_IROS19.pdf "Maximum Information Bounds for Planning Active Sensing Trajectories — Schlotfeldt, Atanasov, and Pappas, 2019"

[5]: http://ai.stanford.edu/~quocle/activevision.pdf "Active Perception: Interactive Manipulation for Improving Object Detection — Le, Saxena, and Ng, 2011"

[6]: https://doi.org/10.1177/0278364911410755 "Active vision in robotic systems: A survey of recent developments — Chen, Li, and Kwok, 2011"
