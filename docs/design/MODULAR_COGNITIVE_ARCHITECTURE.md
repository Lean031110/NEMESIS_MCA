# Arquitectura cognitiva modular de NÉMESIS MCA

**Versión propuesta:** MCA-0.2 (dirección modular incremental)  
**Estado:** especificación de diseño; no implementada ni validada experimentalmente.  
**Relacionado:** Documento 2 (arquitectura integrada), Documento 3 (diseño del cerebro), Documento 6 (plan de desarrollo), dirección del propietario 2026-11-30.

## 1. Principio arquitectónico

NÉMESIS no será una red monolítica ni una colección de redes siempre activas. Será un **sistema cognitivo modular con un núcleo de ejecución, módulos especializados, memoria jerárquica y un planificador metabólico**.

La arquitectura es híbrida: se utilizarán redes neuronales pequeñas donde el aprendizaje de representaciones o secuencias lo justifique; memoria, reglas, validación de acciones, índices y contabilidad podrán ser algoritmos deterministas. No se debe convertir cada función en una red neuronal por estética o analogía biológica.

La activación selectiva es una hipótesis de eficiencia que debe medirse. Tener módulos apagados no garantiza ahorro si los pesos permanecen residentes, la carga desde disco cuesta demasiado o el enrutamiento añade más trabajo que el que evita.

## 2. Diagrama lógico

MUNDO CONECTADO → PERCEPCIÓN → PerceptFrame / Beliefs → MEMORIA y NÚCLEO NEURONAL → APRENDIZAJE → DECISIÓN → FILTRO DE SEGURIDAD → ADAPTADOR DEL MUNDO → MUNDO.

El **Metabolic Scheduler** observa coste, urgencia y presupuesto y decide qué módulos activar o aplazar. No puede saltarse validaciones de seguridad.

**Adaptación y consolidación** se ejecutan por ventanas o en reposo. **Observer** recibe telemetría de solo lectura y nunca forma parte de la cognición.

## 3. Módulos

| Módulo | Responsabilidad | Estado inicial | Activación típica |
|---|---|---|---|
| Percepción | Filtrar y codificar señales disponibles: visión local, audición, propiocepción y eventos | Esencial | Observación/evento nuevo |
| Núcleo neuronal | Mantener representaciones y estado temporal; ejecutar redes pequeñas seleccionadas | Esencial, pequeño | Cuando una tarea requiere representación o predicción aprendida |
| Memoria | Memoria de trabajo, episódica, semántica y procedimental, con procedencia | Esencial | Escritura por evento; lectura por consulta |
| Aprendizaje | Actualizar asociaciones, predictor y habilidades a partir de resultados | Esencial, por lotes/eventos | Error de predicción, experiencia o ventana de entrenamiento |
| Decisión | Proponer acciones/objetivos y elegir entre opciones válidas | Esencial | Evento, objetivo o acción terminada |
| Metabolismo | Presupuestar CPU/RAM/IO/latencia y priorizar operaciones cognitivas | Monitor primero; política después | Antes de trabajo opcional y ante presión de recursos |
| Adaptación | Crear, especializar, fusionar, congelar o podar estructuras | Diferido | Tras evidencia de una carencia persistente |
| Curiosidad (opcional) | Proponer experiencias con valor de aprendizaje | Diferido | Oportunidad exploratoria |
| Consolidación (opcional) | Replay, compresión, extracción de esquemas y resolución de conflictos | Diferido | Reposo o lote programado |
| Introspección (opcional) | Detectar estancamiento, calibración defectuosa, errores repetidos y sobrecostes | Diferido | Ventanas de trazas |

Los identificadores históricos S1, S2, M1–M5, P1, C1–C6 y A1 de los Documentos 2–3 podrán mapearse a estos módulos; no deben eliminarse hasta que un documento de migración indique dónde quedó cada responsabilidad.

### 3.1 Responsabilidad única

Cada módulo debe declarar entradas aceptadas y versión de esquema, salidas y eventos, estado propio y persistencia, recursos máximos, dependencias permitidas, límites de conocimiento, errores y recuperación, y pruebas unitarias, de contrato, de propiedades y rendimiento.

Un módulo no accede directamente a estructuras internas de otro. Se comunica mediante mensajes tipados del bus cognitivo o interfaces versionadas.

## 4. Núcleo de ejecución y comunicación

El **Cognitive Kernel** no contiene toda la inteligencia. Es el coordinador mínimo que:
1. valida mensajes;
2. mantiene el ciclo y la cola de eventos;
3. activa módulos solicitados o permitidos;
4. impone límites de tiempo y memoria;
5. correlaciona trazas;
6. entrega propuestas al filtro de seguridad;
7. guarda snapshots consistentes.

Contrato conceptual de evento: schema versionado, event_id, agent_id, tick, kind, source, priority, payload y provenance con tipo de fuente y confianza.

Contrato conceptual de módulo:
- manifest: id, versión, capacidades, schemas, dependencias y coste estimado;
- activate(input, budget): ejecución acotada;
- emit(events): resultados verificables;
- snapshot() y restore(): estado persistente;
- health(): latencia, errores, consumo y estado.

El Kernel no debe asumir que un módulo responde instantáneamente. Debe soportar respuesta diferida, cancelación cooperativa y timeout.

## 5. Activación selectiva y multi-ritmo

No se ejecutará un ciclo completo a frecuencia fija. Los disparadores pueden ser una nueva observación relevante, fin o rechazo de una acción, cambio de objetivo, alerta de incertidumbre o contradicción, umbral homeostático y ventana de aprendizaje/consolidación.

Cada módulo declara si es:
- **Reactivo:** necesita responder con baja latencia.
- **Por evento:** se activa solo al recibir un evento.
- **Por consulta:** se activa cuando otro módulo solicita una operación.
- **Batch/reposo:** procesa lotes fuera del camino crítico.

La frecuencia se ajusta con evidencia. El render del mundo no determina la frecuencia cognitiva.

## 6. Memoria jerárquica y almacenamiento

| Nivel | Lugar preferido | Contenido | Regla |
|---|---|---|---|
| Estado de ejecución inmediato | Registros/cachés CPU administrados por hardware + variables activas | Valores usados en la instrucción actual | No se programa manualmente como un disco; el CPU/OS administra cachés |
| Activo y caliente | RAM | Estado neuronal, contexto, memoria de trabajo, índices calientes y pesos de módulos activos | Mantener acotado y medir RSS |
| Persistente consultable | NVMe | Episodios, creencias, habilidades, índices, checkpoints y pesos dormidos | Leer por índice y recuperar solo lo relevante |
| Archivo frío | HDD / almacenamiento secundario | Trazas históricas, backups y snapshots antiguos | No ponerlo en el camino crítico |

**Regla crítica:** NVMe no reemplaza a RAM para el estado que se usa continuamente. La carga aleatoria y frecuente desde disco suele destruir la latencia. Se usará NVMe para persistencia y módulos/recuerdos dormidos; lo activo se mantiene en RAM y se pagina de forma controlada por bloques, no por miles de lecturas pequeñas.

El gestor de memoria deberá trabajar con índices y límites por consulta; cachear recuerdos frecuentes; preleer o asignar por lotes cuando convenga; realizar escrituras atómicas; detectar corrupción; guardar procedencia, confianza y fecha; preservar originales ante compresión irreversible; registrar latencia de recuperación y bytes leídos.

No se cuantiza ni comprime una representación solo porque sea más pequeña: debe conservar desempeño en las tareas acordadas.

## 7. Metabolismo computacional

Separar dos funciones:
1. **Monitor de recursos** desde el primer experimento: mide CPU, RSS/RAM, latencia p50/p95, bytes leídos/escritos, tamaño de memoria, uso GPU y energía cuando exista instrumentación.
2. **Política metabólica aprendida** después de tener líneas base: puede deferir, simplificar, cachear o saltar trabajo opcional.

La política nunca puede saltarse validación de observaciones, límites de memoria/tiempo, filtro de acciones, consistencia de persistencia ni pruebas o mecanismos de rollback.

La recompensa no debe premiar “no hacer nada”. Se medirá **capacidad por coste**, no ahorro aislado. Se compararán ejecutar todo, presupuesto fijo, política adaptativa y un oráculo de coste si se puede construir.

## 8. Adaptación y crecimiento

La adaptación no tendrá permiso para reescribir el ejecutable ni el host. Solo podrá proponer cambios en estructuras declaradas: pesos/umbrales, conexiones o rutas, memoria y habilidades, módulos especialistas permitidos y parámetros individuales del agente.

Cada cambio debe registrar el estado anterior, generar una variante en sandbox, medirla en validación no usada para mutarla, compararla con la versión activa, aceptar solo si mejora el criterio predefinido y conserva rollback y hashes.

El crecimiento se detiene si no hay una carencia persistente, evidencia estadística o presupuesto disponible. La hipótesis de módulos adicionales se puede refutar; no es una obligación.

## 9. Formato distribuible: un paquete de IA

El objetivo de distribución es un **archivo portable único** con extensión provisional **.nca** (NÉMESIS Cognitive Artifact). Será un contenedor versionado que incluirá manifest y versión del formato, topología/configuración de módulos, parámetros/pesos aprendidos, conocimientos iniciales explícitos, versión de schemas/ABI, hashes e integridad, metadatos de entrenamiento y compatibilidad.

El archivo .nca **no será por sí solo un ejecutable universal**. Se cargará mediante NÉMESIS Host, un programa pequeño compilado por separado para Windows y Linux. Un host nativo suele requerir binarios específicos por sistema operativo; el paquete portable puede seguir siendo el mismo en ambos.

La memoria de vida/experiencia se guardará en un almacén externo persistente (por ejemplo, .nmem o una base SQLite con formato versionado). Separarla permite que la memoria crezca, se respalde y se migre sin reempaquetar el modelo cada vez.

El mundo tampoco estará dentro de .nca. Un adaptador/host conectará cualquier mundo que implemente el contrato de observación, acción y eventos.

La selección final de lenguaje/runtime se hará con un prototipo medible. Rust es un candidato para host/runtime por compilación nativa y control de recursos. Python puede seguir siendo una herramienta de investigación/referencia si acelera los experimentos; no queda elegido como formato de distribución. No se construirá un lenguaje binario/ISA propio en esta etapa: primero debe demostrarse una necesidad que las alternativas existentes no resuelvan.

## 10. Principios de seguridad y confianza

- El mundo mantiene la verdad física; el agente solo recibe observaciones autorizadas.
- Hipótesis internas no verificadas no pueden justificar acciones irreversibles.
- Los módulos no acceden a memoria privada de otro agente sin permiso explícito.
- La adaptación y el aprendizaje se ejecutan con límites, versionado y rollback.
- Observer es de solo lectura salvo controles de depuración explícitamente autorizados.
- Los registros deben permitir reconstruir por qué se tomó una acción.

## 11. Alternativas y decisiones pendientes

| Alternativa | Evaluación actual | Decisión |
|---|---|---|
| Un único modelo grande | contradice el objetivo de investigar capacidad/coste en sistemas compactos | No será el núcleo |
| Red modular siempre activa | no aprovecha activación selectiva | Comparar solo como baseline |
| SNN como núcleo | simular SNN en CPU no garantiza menor coste | No es opción inicial |
| MoE grande | pesos residentes y memoria pueden borrar el ahorro en CPU | No es opción inicial |
| Python + PyTorch para todo | rápido para investigación, pero no cumple por sí solo el artefacto portable autónomo | Solo prototipo/candidato |
| Rust nativo + paquete portable | candidato equilibrado para distribución y control de memoria | Evaluar con prototipo |
| ISA/VM propia | coste alto sin beneficio medido | Aplazar |

Los mecanismos concretos se eligen por benchmarks y ablaciones, no por semejanza biológica.
