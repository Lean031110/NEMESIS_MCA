# NÉMESIS MCA — Dirección del propietario (2026-11-30)

**Estado:** dirección aprobada para orientar el diseño; detalles algorítmicos sujetos a investigación y experimentos.  
**Fase autorizada:** documentación, arquitectura y organización del trabajo. No autoriza todavía implementar el motor cognitivo.

## 1. Visión

Investigar una arquitectura de inteligencia artificial modular, adaptativa y eficiente que pueda aprender capacidades progresivamente mediante experiencia, memoria persistente e interacción con entornos. El objetivo no es construir un LLM gigantesco ni prometer una inteligencia superior de antemano. La pregunta es si una arquitectura alternativa puede ofrecer capacidades útiles comparables o mejores en tareas definidas, con menor coste de cómputo y almacenamiento.

NÉMESIS debe ejecutarse sobre hardware convencional. CPU será la ruta obligatoria; GPU será opcional y solo se utilizará cuando las mediciones demuestren una ventaja real.

## 2. Principios aprobados

1. **Arquitectura modular:** percepción, núcleo neuronal/representacional, memoria, aprendizaje, decisión, metabolismo computacional y adaptación. Podrán añadirse módulos cuando exista una necesidad demostrada.
2. **Activación selectiva:** no todos los módulos deben trabajar en cada ciclo. La activación dependerá de eventos, urgencia, incertidumbre, objetivo y presupuesto disponible.
3. **Validación secuencial:** se diseña, implementa —cuando se autorice—, prueba y cierra un módulo antes de integrar el siguiente. Las interfaces se definen desde el inicio, pero no se construyen varios módulos cognitivos simultáneamente.
4. **Memoria jerárquica:** estado inmediato en registros/cachés gestionados por el hardware y en el estado de ejecución; información activa y frecuente en RAM; recuerdos persistentes, episodios y conocimiento histórico en NVMe, recuperados bajo demanda.
5. **Mundo desacoplado:** NÉMESIS WORLD — El Patio será un entorno de entrenamiento independiente del motor cognitivo. Más adelante podrá crecer y también se podrán conectar otros entornos de aprendizaje.
6. **Artefacto portable:** la IA entrenada se exportará como un único paquete portable con extensión provisional .nca. Un host independiente para Windows o Linux lo cargará. La memoria persistente y los datos de ejecución serán externos al paquete.
7. **Observabilidad:** NÉMESIS Observer permitirá inspeccionar el mundo, actividad neuronal, memoria, decisiones, recursos, evaluación y registro cronológico.
8. **Evidencia antes de afirmaciones:** toda mejora de capacidad o eficiencia debe medirse contra una línea base equivalente. No se infiere conciencia, comprensión ni inteligencia general a partir de comportamientos llamativos.

## 3. Alcance inmediato

La primera versión será deliberadamente pequeña: un agente, un escenario de cuadrícula/pixel art, pocos objetos y acciones, percepción limitada y verificable, persistencia de datos y experimentos cortos y repetibles. Quedan fuera inicialmente la ciudad completa, multitudes, diálogo libre y un LLM como núcleo.

El primer módulo cognitivo será **Percepción**, porque todas las capacidades posteriores dependen de que el agente reciba observaciones correctas y no tenga acceso a información oculta. Antes se construirá únicamente la infraestructura técnica de pruebas y los contratos de intercambio; eso no cuenta como otro módulo cognitivo.

## 4. Visión posterior

Una vez validados los módulos básicos, El Patio podrá ampliarse gradualmente a habitaciones, edificios, calles, una ciudad y NPCs con comportamiento más variado. El mismo contrato de entorno podrá admitir otros laboratorios: biblioteca, lectura, investigación, clasificación de objetos, resolución de problemas y aprendizaje de herramientas.

El mundo es un instrumento de aprendizaje y evaluación, no una dependencia obligatoria de la IA final. El mismo artefacto cognitivo deberá poder cargarse en otros hosts o entornos que implementen sus contratos.

## 5. Tres líneas de trabajo

- **Agente A — Cognición:** arquitectura neuronal, percepción, memoria, aprendizaje, decisiones y adaptación.
- **Agente B — Mundo:** simulador, física, objetos, personajes, sensores, tareas y escenarios.
- **Agente C — Eficiencia y evidencia:** medición, benchmarks, ablaciones, reproducibilidad, CI y evaluación de recursos.

Los tres pueden investigar en paralelo; la integración de módulos cognitivos continúa siendo secuencial. Ningún agente puede redefinir por su cuenta una interfaz congelada.

## 6. No objetivos actuales

- Fabricar hardware o diseñar una ISA propia.
- Construir un lenguaje binario o una máquina virtual propia sin evidencia de que sea necesario.
- Sustituir la RAM por NVMe para cómputo activo.
- Entrenar un LLM grande.
- Crear una ciudad completa antes de validar el microentorno.
- Desplegar servicios pagos o depender de GPU en la nube.
- Permitir que la IA reescriba su propio código ejecutable sin sandbox, aprobación, pruebas y reversión.

## 7. Relación con los documentos anteriores

Los Documentos 1–7 siguen siendo antecedentes científicos y técnicos útiles. Esta dirección complementa y ajusta el plan de trabajo:
- Se conserva el enfoque híbrido de redes pequeñas + memoria estructurada + algoritmos deterministas.
- Se conserva el mundo Godot separado del cerebro y el protocolo de observación/acción.
- Se conserva la evaluación por líneas base, ablaciones, semillas y métricas.
- Se reemplaza el calendario que agrupaba módulos por una ruta de aceptación módulo por módulo.
- La elección de Python para el prototipo de investigación no determina el formato final distribuible ni el lenguaje del host.
- La idea de un director de simulación y una población grande de agentes se mantiene como visión futura, después del agente individual y el microentorno.

## 8. Criterio de éxito inmediato

La dirección estará suficientemente especificada cuando existan contratos entre módulos, protocolo mundo-cerebro, formato del artefacto portable, modelo de memoria jerárquica, orden de validación, definición del Observer, tareas de los tres agentes y un plan de CI gratuito con limitaciones explícitas. La aprobación del propietario seguirá siendo necesaria antes de comenzar implementación.
