# NÉMESIS Visual Research Lab — Patio: benchmarks CPU, métricas, reproducibilidad y leakage

**Fecha de acceso de las fuentes:** 2026-12-01.

## Alcance

Esta nota diseña un protocolo local, CPU-first y sin servicios pagos para un mundo 2D pixel-art con un agente sin ground truth. No implementa código ni descarga modelos. Distingue resultados publicados de recomendaciones para el laboratorio. Las cifras de artículos ajenos no deben interpretarse como resultados de NÉMESIS.

## Hechos verificables

1. **La generación procedural sirve para separar entrenamiento de generalización.** Procgen presenta 16 entornos de juego generados proceduralmente y propone protocolos explícitos para medir eficiencia de muestras y generalización. El artículo informa que distribuciones de entornos diversas son importantes para entrenar y evaluar agentes de RL. Esto respalda que Patio mantenga generadores, semillas y particiones de escenarios, en vez de usar solamente mapas fijos. [1]

2. **Una semilla explícita no basta si no se controlan todas las fuentes de aleatoriedad.** En su implementación determinista de DQN, Nagarajan, Warnell y Stone separan RNG para no-ops, exploración y muestreo de minibatches, controlan la aleatoriedad del entorno y verifican que los pesos coinciden entre ejecuciones bajo condiciones fijas. También distinguen determinismo de replicabilidad: una ejecución puede ser repetible en la misma máquina y diferir entre máquinas, sistemas operativos o versiones de bibliotecas. [2]

3. **La evaluación determinista repetida puede medir siempre la misma trayectoria.** El mismo estudio muestra que, en un entorno determinista con política greedy, repetir 100 episodios produce trayectorias idénticas. Para obtener diversidad sin añadir exploración que confunda la comparación, usa 100 estados iniciales predeterminados y diferentes. Para Patio, la consecuencia es que conviene fijar un conjunto de episodios con semillas/estados de evaluación y separar esa diversidad del RNG de entrenamiento. [2]

4. **Los resultados de RL pueden variar mucho entre semillas e hiperparámetros.** Islam et al. estudiaron DDPG y TRPO en tareas continuas y observaron variación significativa al cambiar hiperparámetros y semillas; recomiendan reportar métricas completas, hiperparámetros y más de cinco trials cuando sea posible. En Patio, un único seed ganador no debe ser el resultado principal. [3]

5. **La medición de rendimiento debe incluir protocolo, metadatos y controles de estabilidad.** MLPerf describe que comparar sistemas heterogéneos requiere reglas, escenarios y métricas definidas; además, su proceso de revisión encontró errores en resultados enviados y empleó verificadores automáticos y auditoría. La documentación de `pyperf`, herramienta local de Python, ofrece calibración automática, múltiples procesos worker, media y desviación estándar, detección de inestabilidad, percentiles, comparación estadística, metadatos y JSON de resultados. [4] [5]

6. **Gymnasium ofrece mecanismos locales para semillas y comprobación de entornos.** Su API documenta que `reset(seed=...)` inicializa el RNG del entorno y devuelve la semilla efectiva cuando se genera aleatoriamente; `check_env` prueba la conformidad de observaciones, acciones, `reset`, `step` y `render`. También documenta benchmarks de inicialización, renderizado y pasos por segundo. Esto permite un protocolo sin servicios externos, aunque Patio debe registrar además sus propios RNG y versiones. [6]

7. **El leakage puede inflar las métricas y debe tratarse como una amenaza explícita, pero la evidencia consultada es específica de LLM.** Deng et al. estudian contaminación de benchmarks de lenguaje mediante solapamiento con corpus de preentrenamiento y un protocolo de “Testset Slot Guessing”; reportan que algunos modelos comerciales pueden reconstruir opciones de datos de evaluación. El resultado verificable es sobre LLM y no demuestra contaminación en Patio. La transferencia válida para NÉMESIS es el principio: un agente no debe entrenarse con mapas, semillas, trayectorias o registros derivados del conjunto de evaluación. [7]

## Protocolo concreto recomendado para Patio

### 1. Particiones y control de leakage

Mantener tres particiones independientes de escenarios procedurales: **desarrollo**, **validación** y **evaluación sellada**. La evaluación sellada debe derivarse de un rango de semillas reservado desde el inicio y no reutilizarse para seleccionar arquitectura, hiperparámetros, recompensas, reglas de terminación o checkpoints. No publicar trayectorias completas de evaluación antes de cerrar una campaña; publicar después hashes de configuración, semillas y resúmenes.

Registrar un manifiesto local con versión del generador, commit, parámetros, rango de semillas y hash del mapa/episodio. El agente puede observar píxeles y estado permitido por el diseño, pero ningún dato de evaluación debe entrar en entrenamiento, selección de seed, early stopping o ajuste manual. Si se exploran episodios de evaluación durante desarrollo, marcarlos como **dev-eval** y retirarlos del conjunto sellado.

### 2. Reproducibilidad y determinismo

Definir y registrar una semilla raíz por corrida. Derivar de forma determinista seeds separadas para: generador del mundo, dinámica/ruido, política exploratoria, replay o muestreo, y evaluación. Evitar usar el RNG global implícito. Guardar versión de Python, SO, CPU, número de hilos, afinidad si se fija, versiones de dependencias, flags de determinismo, commit y configuración completa.

Ejecutar dos modos: **replay exacto**, que exige misma trayectoria y mismos hashes de observaciones/acciones bajo el mismo entorno; y **replicación estadística**, que compara varias seeds y máquinas o configuraciones declaradas. No afirmar bit-exact reproducibility entre hardware diferente sin haberla verificado. Antes de una campaña, ejecutar un smoke test que compruebe que `reset(seed)`, la secuencia de observaciones y las acciones de una política fija coinciden en dos repeticiones.

### 3. Benchmarks CPU

Separar el coste del mundo, el coste de inferencia y el coste extremo a extremo:

- **World-only:** pasos del simulador con política de acciones pregrabada; reportar pasos/s y tiempo total.
- **Policy-only:** inferencia sobre observaciones pregrabadas; reportar latencia por decisión y throughput.
- **End-to-end:** observación → inferencia → acción → transición; reportar pasos/s y latencia.
- **Reset/render por separado:** medir inicialización, `reset` y renderizado; el render no debe contaminar el benchmark de lógica si no forma parte de la tarea.

Calentar antes de medir y usar un harness local reproducible. `pyperf` es una opción adecuada para microbenchmarks Python porque calibra duración, usa workers, conserva metadatos y permite revisar dispersión; para episodios completos, conservar también el JSON crudo y un resumen humano. Reportar mediana, p5/p95 de latencia, media, desviación estándar, pasos/s, memoria máxima si está disponible, duración de episodio y número de episodios. No reducir el resultado a un único promedio.

Fijar o registrar frecuencia/turbo, afinidad, número de hilos, carga de fondo y governor cuando el sistema lo permita. Repetir en una ventana estable y declarar si el entorno es una VM o un equipo compartido. Comparar CPU solamente bajo configuraciones equivalentes; los FLOPs o el número de parámetros no sustituyen una medición de tiempo observada.

### 4. Métricas para un agente sin ground truth

Usar un vector de métricas, no una exactitud única:

- retorno acumulado y retorno por paso;
- tasa de terminación, supervivencia y progreso hacia objetivos definidos por el entorno;
- eficiencia de interacción: pasos, reinicios y tiempo hasta completar una tarea;
- cobertura de estados/tiles/eventos visitados, con una definición fija;
- diversidad de trayectorias y sensibilidad a semillas;
- latencia p50/p95/p99, pasos/s y memoria;
- estabilidad entre seeds: media, desviación estándar, intervalos de confianza y peor cuantil;
- métricas de comportamiento y seguridad del mundo, como colisiones, acciones inválidas o ciclos, si están definidas por las reglas de Patio.

Estas métricas no constituyen ground truth externo. Son observables operacionales definidos por el entorno. Cada una debe tener una definición versionada y un test de cálculo. Para evitar optimizar una métrica accidental, declarar de antemano cuál es primaria y cuáles son diagnósticas.

### 5. Diseño mínimo de una corrida

Para cada configuración, usar al menos 10 seeds de entrenamiento cuando el coste lo permita; si el CPU obliga a reducirlo, informar la limitación y no presentar el resultado como concluyente. Usar un conjunto fijo de episodios de evaluación por seed, común a todas las configuraciones comparadas. Comparar agentes con el mismo presupuesto de pasos/episodios y la misma política de evaluación. Reportar cada seed, no solamente el mejor resultado; incluir mediana y dispersión. Reservar el conjunto sellado para una comprobación final y no iterativa.

## Limitaciones e hipótesis

La literatura de reproducibilidad citada se centra sobre todo en RL profundo y, en parte, en GPU; no prueba automáticamente que un mundo pixel-art pequeño tenga las mismas fuentes de variación. La recomendación de 10 seeds es una política prudente del laboratorio, no una cifra universal demostrada por las fuentes. La transferencia del concepto de leakage desde LLM a Patio es una hipótesis metodológica: el mecanismo concreto cambia, pero la contaminación por reutilización de datos de evaluación sigue siendo una amenaza plausible. Finalmente, “sin ground truth” impide una métrica única de corrección; el vector propuesto mide comportamiento y coste según definiciones del entorno, no verdad semántica.

## Recomendación ejecutable

Adoptar como estándar de Patio un **artefacto de corrida local** compuesto por: manifiesto JSON versionado; configuración y commit; semillas derivadas por subsistema; hashes de generador, mapa y trayectoria; resultados crudos por episodio; resumen estadístico; metadatos CPU/SO/dependencias; y un informe que separe world-only, policy-only y end-to-end. Bloquear la selección de modelos en desarrollo a la partición dev, usar validación para una sola decisión predefinida y ejecutar la evaluación sellada una vez por versión candidata. Integrar `check_env`/smoke tests y un benchmark `pyperf` local en CI si el tiempo lo permite. Esta combinación da trazabilidad y controles de leakage sin servicios pagos ni modelos pesados, y hace explícita la diferencia entre repetición exacta, replicación estadística, calidad conductual y coste CPU.

## Referencias

[1]: https://proceedings.mlr.press/v119/cobbe20a.html "Leveraging Procedural Generation to Benchmark Reinforcement Learning — Cobbe et al., 2020"

[2]: https://arxiv.org/html/1809.05676v5 "Deterministic Implementations for Reproducibility in Deep Reinforcement Learning — Nagarajan, Warnell & Stone, 2018/2019"

[3]: https://arxiv.org/abs/1708.04133 "Reproducibility of Benchmarked Deep Reinforcement Learning Tasks for Continuous Control — Islam et al., 2017"

[4]: https://arxiv.org/abs/1911.02549 "MLPerf Inference Benchmark — Reddi et al., 2019/2020"

[5]: https://pyperf.readthedocs.io/en/latest/ "Python pyperf module documentation — Victor Stinner / Python community"

[6]: https://gymnasium.farama.org/api/utils/ "Gymnasium utility functions: seeding, environment checking and performance benchmarks — Farama Foundation documentation"

[7]: https://aclanthology.org/2024.naacl-long.482/ "Investigating Data Contamination in Modern Benchmarks for Large Language Models — Deng et al., 2024"
