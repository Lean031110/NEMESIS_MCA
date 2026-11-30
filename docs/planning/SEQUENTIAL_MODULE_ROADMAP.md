# Hoja de ruta de NÉMESIS MCA — integración módulo por módulo

**Estado:** propuesta alineada con la dirección del propietario del 2026-11-30.  
**Regla:** no se declara un módulo terminado por compilar o por una demo visual; se cierra al pasar sus pruebas, presupuesto y revisión de interfaz.

## 1. Por qué empezar por Percepción

Percepción es el primer módulo cognitivo porque todas las áreas posteriores dependen de entradas correctas y limitadas. Si hay fuga de información del mundo o si los datos sensoriales cambian sin control, los experimentos de memoria, aprendizaje y decisión no son válidos.

Antes de Percepción habrá una **F0 de infraestructura**: protocolos, fixtures, simulador de pruebas, trazas y medición. F0 no es un módulo cognitivo y no se considera que NÉMESIS ya tenga percepción.

## 2. Puerta de cierre común

Todo módulo sigue el mismo ciclo:
1. Investigar técnicas y alternativas; registrar fuentes y limitaciones.
2. Escribir un contrato de entradas/salidas y un modelo de estado.
3. Definir hipótesis, métricas, línea base y umbrales antes de ver resultados.
4. Implementar solo ese módulo en su rama asignada (cuando la fase esté autorizada).
5. Ejecutar pruebas unitarias, de contrato, de propiedad, regresión y rendimiento.
6. Comparar con una alternativa simple y realizar al menos una ablación pertinente.
7. Guardar manifiesto: commit, configuración, semillas, hashes, resultados y presupuesto.
8. Revisión independiente por los otros frentes y aprobación del responsable del proyecto.
9. Congelar versión e interfaz; después puede integrarse el siguiente módulo.

Si falla, se corrige o se reduce su alcance. No se avanza fingiendo que está cerrado. Se registra también un resultado negativo.

## 3. F0 — Infraestructura de pruebas (no es módulo cognitivo)

Entregables:
- protocolo versionado Mundo ↔ Host ↔ módulo;
- bus/event queue mínimo;
- fixtures sintéticos y un mundo headless minúsculo;
- registro JSONL y replay determinista;
- medidor CPU, RSS, latencia, IO y almacenamiento;
- pruebas de aislamiento y fuga;
- contrato de artefacto y almacén persistente.

**Gate F0:** dos ejecuciones con la misma semilla y configuración producen la misma traza lógica; las pruebas de schema pasan; el agente de prueba no puede leer estado oculto; los medidores generan un informe verificable.

## 4. Secuencia de módulos

| Orden | Módulo | Contenido inicial y alcance | Dependencias | Resultado que permite avanzar |
|---:|---|---|---|---|
| 1 | Percepción | Adaptador sensorial, campo visual limitado, oclusión, audición/eventos básicos, propiocepción y codificación de objetos | F0 + mundo de prueba | PerceptFrame correcto, sin fuga, determinista y con latencia dentro del presupuesto |
| 2 | Núcleo neuronal/representacional | Codificador pequeño y estado recurrente mínimo; no crecer por volumen sin necesidad | Percepción | Representaciones consistentes, predicción o discriminación supera baseline definido sin inestabilidad |
| 3 | Memoria | Primero trabajo + episódica; luego semántica/procedimental solo con pruebas de necesidad; procedencia y recuperación indexada | Percepción + núcleo | Persistencia tras reinicio, recuperación correcta, integridad y presupuesto RAM/NVMe |
| 4 | Aprendizaje | Actualización de asociaciones y predictor con experiencias; replay y control de olvido | Núcleo + memoria | Mejora en tareas nuevas y retención frente a baseline, sin contaminación de evaluación |
| 5 | Decisión y acción | Selección entre acciones válidas, objetivos cortos, predicción de consecuencias y filtro de seguridad | Percepción + memoria + aprendizaje | Éxito en tareas nuevas, sin acciones no válidas ni uso de información oculta |
| 6 | Metabolismo adaptativo | Primero usar mediciones; después política que prioriza operaciones bajo presupuesto | Línea base de módulos 1–5 | Mejor relación capacidad/coste que ejecutar todo y que presupuesto fijo; si no, simplificar/eliminar política aprendida |
| 7 | Curiosidad | Proponer experiencias por progreso de aprendizaje/valor de información, no por novedad bruta sin control | Aprendizaje + decisión + metabolismo | Más capacidad/affordances por presupuesto que azar y novedad bruta |
| 8 | Consolidación | Replay priorizado, compresión de episodios, extracción de esquemas y reposo computacional | Memoria + aprendizaje | Mejor retención o recuperación a coste medido; si no aporta, mantener solo replay simple |
| 9 | Adaptación/crecimiento | Crear, congelar, fusionar o podar conexiones/módulos con sandbox, prueba estadística y rollback | Todos los módulos anteriores | Cada cambio aporta mejora reproducible que paga RAM, latencia y almacenamiento adicionales |
| 10 | Capacidades adicionales | Memoria social, lenguaje, planificación más larga, lectura, herramientas u otras | Gate propio por capacidad | Solo se añade lo que tenga tarea, baseline, coste y evidencia |

**Importante:** la tabla es el orden de integración y validación. Los agentes pueden investigar en paralelo y el agente del mundo puede preparar escenarios mientras el módulo cognitivo actual se valida; no se implementan dos módulos cognitivos a la vez.

## 5. Qué significa “percepción” en el primer MVP

El mundo renderiza píxeles para la persona. El primer módulo recibirá una representación sensorial local, limitada y reproducible: tiles visibles, entidades dentro del campo visual, atributos observables, oclusión, señales auditivas y estado propio.

No se le entrega el estado global del simulador. Un sensor del mundo calcula qué podría percibir el personaje; Percepción convierte ese paquete en estructuras internas. Se puede comparar luego con entrada de pequeños recortes rasterizados, pero la visión cruda de píxeles no es requisito para probar los primeros mecanismos. Esta decisión reduce complejidad inicial sin renunciar a añadir visión de imagen como experimento posterior.

## 6. Reglas de integración

- El contrato de un módulo cerrado se versiona; cualquier cambio incompatible requiere una nueva versión y repetir pruebas dependientes.
- El siguiente módulo se integra detrás del contrato del anterior, no mediante importaciones internas ad hoc.
- Cada PR se limita a una unidad de trabajo claramente identificada.
- Los cambios experimentales deben poder desactivarse por configuración para realizar ablaciones.
- Ningún cambio de algoritmo se acepta sin actualización de tests y benchmark.
- Las pruebas de fuga de información y persistencia se ejecutan en cada integración.
- No se aumenta el mundo para esconder un módulo deficiente.

## 7. Primer hito práctico

El primer hito no es que el personaje “parezca inteligente”. Es que Percepción convierta las observaciones disponibles en una estructura interna fiable, con oclusión y campo visual correctos, sin acceder a entidades fuera de alcance, y que el resultado pueda reproducirse. Después de ese cierre comenzará el núcleo neuronal.

## 8. Relación con el Documento 6 anterior

El Documento 6 propuso fases F1–F7 que agrupaban Percepción con Memoria, Predictor con Pizarra y varias funciones más. Esa secuencia sirvió para estimar el MVP, pero **no cumple la nueva regla de integración individual**. Esta hoja de ruta lo reemplaza para la planificación de aceptación e integración. Los experimentos E1–E10, líneas base y criterios del Documento 5 siguen siendo candidatos; deben reasignarse a los gates de módulo y no ejecutarse todos antes de validar sus dependencias.
