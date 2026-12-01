# NÉMESIS WORLD — El Patio y NÉMESIS Observer

**Estado:** especificación incremental; mundo y Observer independientes del núcleo cognitivo.

## 1. Principio de separación

NÉMESIS WORLD simula la realidad del experimento. NÉMESIS Core recibe observaciones filtradas y envía propuestas de acción. El simulador valida las acciones y produce consecuencias. El renderer dibuja el mundo para el usuario, pero no es una fuente de datos privilegiada para el cerebro.

MUNDO (simulación, físicas y reglas) → ObservationPacket/EventStream → NÉMESIS HOST → NÉMESIS CORE → ActionProposal → validador del mundo → MUNDO.

NÉMESIS OBSERVER recibe telemetría de solo lectura desde Host y World.

El mundo puede detenerse, acelerarse, ejecutarse sin render o sustituirse por otro entorno sin cambiar la arquitectura cognitiva.

## 2. Etapas del mundo

### Patio-Lab 0 — microentorno inicial

Objetivo: validar percepción y los primeros ciclos de experiencia con el coste mínimo.
- Vista cenital 2D pixel art, cuadrícula pequeña.
- Una habitación sencilla y un patio adyacente; el layout puede ser menor en las primeras pruebas unitarias.
- 3–5 tipos de objetos con propiedades observables y affordances simples.
- Un agente controlado por NÉMESIS.
- Cero o un NPC guionizado con mensajes estructurados, si la tarea lo requiere.
- Acciones: mirar, moverse, acercarse, coger, soltar, usar y esperar.
- Ciclo temporal discreto, semilla fija y replay.
- Sin ciudad, economía, horarios complejos, diálogo libre, clima avanzado ni multitudes.

### Patio-MVP 1 — integración cognitiva básica

Solo después de cerrar Percepción, núcleo, memoria, aprendizaje y decisión:
- Puede crecer hacia las dos habitaciones + patio, objetos y personajes ya descritos en Documento 7.
- Se recuperan pruebas de denominación, memoria episódica y predicción.
- Se conserva el control de fugas y determinismo.

### Barrio / Ciudad — expansión futura

Solo después de resultados satisfactorios del MVP:
- edificios, calles, NPCs, horarios, objetos diversos, animales, relaciones y eventos;
- más agentes y dinámicas sociales;
- coste por región y simulación multinivel.

### Otros entornos de aprendizaje

El mismo contrato debe admitir laboratorios independientes: biblioteca, lectura guiada, investigación, clasificación, uso de herramientas y resolución de problemas. No se exige que esos escenarios formen parte de El Patio. El conocimiento aprendido puede exportarse mediante el artefacto y la memoria versionada, si los experimentos muestran transferencia útil.

## 3. Percepción del entorno

El mundo es pixel art para la experiencia humana. Al comienzo, el agente recibe observaciones locales con formato estructurado, no el estado global ni la imagen completa del renderer:
- entidades visibles dentro del cono/radio;
- atributos observables;
- posición relativa aproximada;
- oclusión explícita;
- sonidos/eventos dentro del rango;
- propiocepción y estado propio;
- incertidumbre/confianza y procedencia.

La visión directa desde píxeles se reserva como una variante experimental. Se comparará contra el canal estructurado: precisión, muestras de aprendizaje, RAM, CPU/GPU, latencia y robustez a cambios visuales. Si el canal estructurado permite medir la hipótesis con menos recursos, seguirá siendo el sensor inicial; no se debe introducir visión rasterizada solo por parecer más biológica.

El mundo nunca debe revelar posiciones ocultas, variables privadas de NPC, estados futuros ni resultados de acciones todavía no ejecutadas.

## 4. Protocolo mundo ↔ host

Se conserva como base el contrato previo de ObservationPacket/ActionIntent, con versión explícita y validación de schema. Debe incluir id de agente y mundo, tick/tiempo simulado y semilla, observaciones locales y eventos, versión del contrato, idempotency key para acciones, resultado de acción (aceptada, rechazada o pendiente), motivo de rechazo y postcondiciones, límites y tamaño máximo de mensajes.

Transporte inicial: JSON Lines por TCP loopback o transporte local equivalente. Se elegirá el mecanismo después de medir; el protocolo no debe depender de Godot. La misma API podrá adaptarse a otro simulador o juego.

El mundo tiene autoridad sobre física, reglas y estado real. El cerebro solo accede a observaciones recibidas y a su memoria privada.

## 5. Determinismo y rendimiento

- Semillas separadas por subsistema (mundo, NPC, eventos).
- Mismo estado inicial + misma secuencia de acciones ⇒ misma traza lógica.
- Render opcional y desactivable.
- Modo headless para lotes.
- Tiempo virtual separado del tiempo real.
- Guardado atómico del mundo y del estado cognitivo.
- Simulación y cognición con frecuencias independientes.
- El benchmark debe medir por separado el coste del renderer, simulador, host y cerebro.

El objetivo no es que el personaje corra a 60 FPS; es que las pruebas cognitivas avancen más rápido que tiempo real sin alterar resultados.

## 6. NÉMESIS Observer

Observer es una aplicación externa de inspección, preferiblemente local y desacoplada. Se conecta a streams de telemetría y APIs de consulta de solo lectura. No ejecuta inferencia ni cambia recuerdos. Los controles de pausa/reanudación, si se incorporan, pertenecen al host/simulador y deben quedar auditados.

### Paneles

| Vista | Qué muestra | Datos principales |
|---|---|---|
| Mundo virtual | Mapa pixel art, agente, NPCs, objetos y eventos visibles | Estado renderizado y tick |
| Actividad neuronal | Módulos activos/dormidos, señales, activaciones, conexiones y coste por módulo | Activaciones, rutas, latencia |
| Memoria | Memoria de trabajo, episodios, conceptos, procedencia, recuperaciones y compresión | IDs, fechas, confianza, tamaño |
| Decisiones | Opciones candidatas, objetivo, puntuación, acción elegida y resultado | Razones, incertidumbre, pre/postcondiciones |
| Recursos | CPU, RAM/RSS, GPU/VRAM, IO NVMe, latencias y tamaño de artefactos | Serie temporal y presupuesto |
| Evaluación | Resultados por tarea, baseline, ablation, seed y versión | Métricas e intervalos |
| Registro de actividad | Cronología de percepción, memoria, aprendizaje, decisión, acción y error | event_id, tick, módulo y correlación |

Observer no debe inventar “pensamientos”. Muestra señales internas instrumentadas: estado, activaciones, probabilidades, recuerdos consultados, decisiones candidatas y métricas. Cualquier explicación narrativa debe etiquetarse como explicación de ingeniería, no como experiencia subjetiva.

### Consumo y privacidad

- Frecuencia de telemetría configurable y limitada.
- Modo sin Observer para benchmarks oficiales.
- No capturar cada activación si el coste de logging altera el experimento.
- Observer se puede cerrar sin detener el mundo ni el cerebro.
- Los datos personales o secretos no deben incluirse en trazas públicas.
- Las acciones de depuración deben quedar diferenciadas de las acciones autónomas del agente.

## 7. Reutilización

El Patio podrá convertirse en un juego o servir de banco de pruebas ampliado. La IA no dependerá de sus assets, mapa ni motor. Cada mundo debe implementar el mismo contrato de sensor/acción o proporcionar un adaptador versionado.
