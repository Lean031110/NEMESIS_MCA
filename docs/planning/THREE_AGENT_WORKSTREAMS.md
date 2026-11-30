# NÉMESIS MCA — organización de tres agentes de trabajo

**Estado:** modelo de colaboración propuesto para investigación y, tras aprobación, implementación.  
**Responsable final:** propietario del proyecto. Los agentes proponen y ejecutan tareas delimitadas; no cambian decisiones fundamentales ni integran trabajo sin revisión.

## 1. Regla de paralelismo

Se permite que tres agentes trabajen en paralelo en líneas distintas. Sin embargo, **solo un módulo cognitivo puede estar en implementación/integración activa a la vez**. El agente del mundo puede preparar escenarios y el agente de eficiencia puede desarrollar medición mientras el módulo cognitivo actual se valida, pero ningún agente puede saltar la puerta de cierre común ni conectar módulos sin contrato aprobado.

## 2. Agente A — Arquitectura cognitiva e inteligencia

**Misión:** investigar y desarrollar, uno por uno, los mecanismos cognitivos.

Áreas:
- modelos de percepción y representaciones;
- núcleo neuronal pequeño y recurrente;
- memoria de trabajo, episódica, semántica y procedimental;
- aprendizaje asociativo, predictor y retención;
- decisiones, objetivos y acciones;
- curiosidad, consolidación, introspección y adaptación cuando sus dependencias estén aprobadas.

Responsabilidades:
1. Investigar alternativas y prior-art antes de proponer una técnica.
2. Definir el contrato del módulo actual, datos de entrada/salida y estado.
3. Implementar solo el módulo asignado cuando exista autorización de implementación.
4. Escribir pruebas unitarias, de propiedad y de contrato.
5. Entregar benchmark local preliminar y limitaciones.
6. Congelar la interfaz solo tras revisión.

No puede:
- modificar la lógica interna de World;
- cambiar el protocolo ya congelado unilateralmente;
- cambiar los criterios de evaluación después de ver resultados;
- añadir un LLM grande o una dependencia paga;
- reescribir el host o el sistema de seguridad por conveniencia.

## 3. Agente B — NÉMESIS WORLD / El Patio

**Misión:** construir y mejorar el laboratorio de aprendizaje, no la inteligencia.

Áreas:
- simulación 2D pixel art;
- física, cuadrícula, objetos y affordances;
- entidades/NPCs deterministas y escenarios;
- sensores de visión local, audición, oclusión y propiocepción;
- acciones, precondiciones, resultados y reloj virtual;
- persistencia del mundo, semilla y replay;
- adaptadores posteriores para biblioteca, lectura, investigación u otros entornos.

Responsabilidades:
1. Mantener la verdad del mundo dentro del simulador.
2. Publicar solo observaciones permitidas al agente.
3. Probar oclusión y fuga de información.
4. Mantener determinismo con semillas y logs.
5. Ofrecer un modo headless para experimentos.
6. Preparar tareas de dificultad gradual sin cambiar resultados para favorecer al agente.

No puede:
- entregar al cerebro el estado global, variables ocultas o resultados futuros;
- implementar lógica cognitiva dentro del personaje del mundo;
- usar un LLM para controlar cada NPC en el MVP;
- cambiar las reglas de una tarea una vez congelado el benchmark sin versionar el escenario.

## 4. Agente C — Eficiencia, laboratorios y evidencia

**Misión:** demostrar con datos si cada mecanismo mejora capacidad por coste.

Áreas:
- arnés experimental, seeds y replay;
- pruebas automatizadas y validación de schemas;
- medición CPU, RAM/RSS, latencia, NVMe/IO, GPU/VRAM y energía si existe medidor;
- líneas base, ablaciones y análisis estadístico;
- GitHub Actions para CI;
- uso prudente de Hugging Face para datasets, artefactos y pruebas remotas elegibles;
- informes comparativos y regresión de rendimiento.

Responsabilidades:
1. Definir métricas y protocolos antes de ejecutar experimentos.
2. Comparar capacidades bajo hardware y datos equivalentes.
3. Reportar medianas, dispersión, semillas y fallos, no solo el mejor resultado.
4. Distinguir el coste de renderer, world, host y brain.
5. Detectar contaminación de test, fuga de información y cambios de protocolo.
6. Mantener benchmark reproducible.

No puede:
- modificar algoritmos del módulo bajo prueba para mejorar sus resultados;
- borrar resultados negativos;
- comparar versiones con escenarios o presupuestos distintos sin declararlo;
- tratar la disponibilidad gratuita de un servicio como una garantía permanente.

## 5. Matriz de propiedad de cambios

| Área | Agente A | Agente B | Agente C |
|---|---|---|---|
| Contrato cognitivo | Responsable | Consulta | Revisa |
| Código de módulos cognitivos | Responsable | No modifica | Instrumenta/revisa |
| Simulación y renderer | No modifica | Responsable | Revisa medición |
| Sensores y límites perceptivos del mundo | Especifica consumo | Responsable | Audita fugas |
| Memoria y aprendizaje | Responsable | Emite eventos del mundo | Mide |
| Benchmarks y métricas | Aporta necesidades | Produce escenarios versionados | Responsable |
| CI y reproducibilidad | Añade tests del módulo | Añade tests del mundo | Responsable |
| Cambios de arquitectura | Propone | Propone entorno | Evalúa evidencia |
| Aprobación final | — | — | — | Propietario |

## 6. Estructura de carpetas objetivo

La estructura es una dirección de organización, no una autorización para crearla ahora como código:

- docs/design y docs/planning: contratos y arquitectura.
- brain/ o core/: módulos cognitivos y Kernel.
- world/: proyecto Godot, reglas, entidades, sensores y assets.
- host/: ejecutor multiplataforma, carga de NCA, sandbox y adaptadores.
- observer/: telemetría y panel de inspección.
- experiments/: tareas, escenarios, ablations, seeds y manifiestos.
- benchmarks/: medición y comparativas.
- artifacts/: solo manifiestos y referencias; checkpoints grandes fuera de Git.

No incluir memorias personales entrenadas, checkpoints voluminosos, datasets grandes ni binarios generados en commits normales. Usar Git LFS o almacenamiento de artefactos solo después de comprobar sus límites y condiciones.

## 7. Flujo obligatorio de cada tarea

1. El propietario o coordinador publica una tarea con objetivo, carpeta, dependencias y criterio de aceptación.
2. El agente registra un plan corto y confirma qué no tocará.
3. Trabaja en rama propia con prefijo de área.
4. Presenta PR pequeño y autocontenido.
5. Agente C valida pruebas, métricas y reproducibilidad; el agente de otra área revisa la frontera afectada.
6. El coordinador verifica que no se hayan cambiado contratos ni criterios.
7. El propietario aprueba decisiones y cambios que alteren la dirección.
8. Solo entonces se integra y se habilita la siguiente etapa.

### Convención de ramas

- cognitive/<module>-<task>
- world/<scenario>-<task>
- efficiency/<benchmark>-<task>
- docs/<topic>-<task>

No se usa force-push. No se trabaja directamente en main. PRs pequeños, con commit SHA, pruebas y limitaciones.

## 8. Plantillas de misión para los agentes

### Misión A — Cognición

“Lee AGENTS.md y los documentos de arquitectura. Trabaja únicamente en el módulo cognitivo que indique la tarea. Antes de implementar, compara métodos publicados y alternativas simples. No modifiques World, Observer ni el benchmark congelado. Entrega contrato, hipótesis, implementación aislada si está autorizada, pruebas, coste y resultados. No avances al módulo siguiente hasta que este pase su gate.”

### Misión B — Mundo

“Trabaja únicamente en NÉMESIS WORLD y sus adaptadores. Construye escenarios deterministas y sensorialmente limitados para la tarea activa. No programes inteligencia dentro de los NPC ni expongas estado oculto. Entrega seeds, reglas, ObservationPackets, ActionResults, pruebas de oclusión y modo headless. No amplíes el mundo más allá de la tarea aprobada.”

### Misión C — Eficiencia y evidencia

“Trabaja en pruebas, instrumentación, CI y análisis. No modifiques el algoritmo bajo evaluación. Mide CPU, RSS, latencia, IO y capacidad bajo condiciones equivalentes. Ejecuta baselines y ablaciones, conserva todos los resultados y reporta incertidumbre. No uses compute pago y no supongas que el cómputo gratuito es ilimitado.”

## 9. Integración y desacuerdos

Si dos agentes proponen soluciones incompatibles:
- no mezclar ambas automáticamente;
- escribir una comparación de mecanismos, supuestos, costes y riesgos;
- diseñar una prueba discriminante cuando sea posible;
- elegir la alternativa simple que supere los criterios;
- registrar la decisión en DECISION_LOG.

Los agentes no pueden “ganar” por volumen de código o por parecer más biológicos. La decisión final se basa en evidencia, sencillez, reproducibilidad y capacidad/coste.
