# Mundo virtual

**NÉMESIS MCA — D4** · Versión 1.0 (corregida) · 2026-11-27
Mundo de referencia: «Barrio de los Álamos». Mundo del MVP: «El Patio».
El mundo es el banco de pruebas, no el producto: genera experiencias observables y reproducibles.

---

## 1. Principios

1. **La lógica manda; el píxel es presentación.** Todo lo que consume el cerebro existe como datos antes de dibujarse.
2. **Tiempo virtual independiente del real**, con una escala definida una sola vez (**§2.2**) y usada igual en todos los documentos: 1×, 10×, 60×, 600× y `turbo`.
3. **Persistencia total**: cerrar y reabrir restaura el estado.
4. **Determinismo con semilla**, con el alcance declarado en §2.3.
5. **Percepción limitada y explícita**: el cerebro no consulta el estado global.
6. **Coste cognitivo de los NPC ≈ 0**: utilidad simple, sin LLM.

---

## 2. Simulación

### 2.1 Bucle

- Tick lógico fijo a 20 Hz (50 ms). El estado avanza en pasos discretos; nunca `_process(delta)` con tiempo variable para la lógica.
- El cerebro no corre a 20 Hz: recibe observaciones y decide. El personaje ejecuta la acción en curso mientras decide.
- Modo turbo: N ticks por frame sin render. El puente entrega observaciones en lote, pero cada `obs/2` conserva su `tick`.

**Frecuencia de observación (F3-14).** 20 Hz virtuales son 72.000 ticks por hora virtual; a 60× eso es **1.200 ticks por segundo real**, mientras el cerebro sostiene como máximo ≈ 8 ciclos/s (p95 de pared de 120 ms). El puente, por tanto, **no** entrega un `obs/2` por tick:

| Parámetro | Valor | Motivo |
|---|---|---|
| `OBS_RATE_MAX` | 8 observaciones/s reales (una cada 125 ms) | Es la capacidad del ciclo cognitivo a p95; por encima se acumula cola |
| Coalescencia | por entidad: la última observación sustituye a la anterior; los eventos auditivos y de acción se agregan, no se descartan | el estado percibido es un instantáneo, no un historial |
| Cola | profundidad 1 con fusión; si llega una observación mientras el ciclo está ocupado, se fusiona con la pendiente | no crece sin límite |
| Desbordamiento | contador `obs_frames_lost` con motivo | métrica de E9; si supera el 1 % de los **frames generados**, la corrida se declara inválida |

El ciclo cognitivo es **dirigido por disparadores con un mínimo de 125 ms reales entre ciclos**; no es un bucle de 20 Hz virtuales ejecutado a 60×. A 60×, un ciclo corresponde a **7,5 s virtuales** como máximo, y el personaje sigue ejecutando su acción mientras tanto.

#### 2.1.1 Contadores: qué se cuenta y con qué denominador (F4-09)

`dropped_obs ≤ 1 % de los ticks` era imposible de cumplir por aritmética: a 60× hay 1.200 ticks por segundo real y el cerebro sostiene 8 ciclos, así que el 99,3 % de las instantáneas **no se entrega nunca**. Contar eso como pérdida haría fallar todas las corridas; contar solo lo entregado ocultaría las pérdidas reales. Se separan las magnitudes y se fija el denominador.

| Contador | Qué cuenta | Denominador del 1 % |
|---|---|---|
| `world_ticks_processed` | ticks lógicos ejecutados por el mundo | — (contexto) |
| `obs_frames_generated` | frames `obs/2` que el puente **decide** construir según `OBS_RATE_MAX` | **es el denominador** |
| `obs_frames_delivered` | frames entregados al cerebro (incluye los fusionados que llegan como pendiente) | — |
| `obs_frames_coalesced` | frames sustituidos de forma **intencionada** por la política de coalescencia | **no** cuentan como pérdida |
| `obs_frames_lost` | frames generados que ni se entregaron ni se fusionaron (cola llena, error, timeout) | `obs_frames_lost / obs_frames_generated` |
| `obs_frames_dropped_overflow` | subconjunto de `lost` por desbordamiento de cola | se reporta aparte, con motivo |
| `events_aggregated` | eventos auditivos y de acción agregados en un frame | — |
| `critical_events_lost` | eventos marcados críticos (`object_moved` propio, `TOLD` dirigido al agente, fin de acción) que se perdieron | **debe ser 0**; cualquier valor > 0 invalida la corrida |

**Regla.** Un frame coalescionado es una decisión de diseño, no un fallo: la última observación sustituye a la anterior **conservando los eventos**. Un frame perdido es un fallo. La corrida se invalida si `obs_frames_lost / obs_frames_generated > 0,01` o si `critical_events_lost > 0`. El tanto por ciento se reporta con su numerador y su denominador, nunca solo.

**Eventos que no pueden perderse por coalescencia.** Los eventos auditivos y de acción no se sustituyen: se **acumulan** en el frame siguiente, con su `t` original y sin recortar la lista. Si la lista excede el tamaño del mensaje, el frame se parte; si no cabe, el evento se marca `critical` y su pérdida cuenta en `critical_events_lost`.

### 2.2 Escala de tiempo (definición única)

`1×` significa **1 segundo virtual por segundo real**. De ahí se derivan todas las demás escalas; no hay ninguna otra definición en el proyecto.

Regla de conversión, única: `t_real = t_virtual / escala`. Una hora virtual son 3.600 s virtuales; un día virtual, 86.400 s virtuales.

| Escala | Segundos reales por hora virtual | Día virtual (24 h virtuales) | 10 h virtuales | Uso |
|---|---:|---:|---:|---|
| 1× | 3.600 | **24 h** | 10 h | observación y depuración |
| 10× | 360 | 2 h 24 min | 1 h | pruebas de integración |
| 60× | 60 | **24 min** | **10 min** | **campañas**: E1–E8, E10 |
| 600× | 6 | 2 min 24 s | 1 min | barridos de humo, no resultados |
| `turbo` | — | — | — | sin cadencia: el mundo avanza tanto como permita el cómputo; el throughput medido se reporta y no se usa para comparar brazos |

Consecuencia aritmética: 10 h virtuales a 60× son **10 minutos de pared** si el mundo marca el paso (36.000 s virtuales / 60). Si el cerebro es el cuello de botella, el tiempo real es mayor y se reporta el throughput medido; nunca se acelera el mundo por encima de lo que la cognición sostiene.

**Corrección (F3-02).** La tabla anterior desplazaba todas las escalas un factor 60: llamaba «1×» a lo que en realidad era 60×, y por eso afirmaba que un día virtual duraba 24 min «a 1×» y que «1 min real = 1 h virtual». Con la definición canónica, **1 min real = 1 h virtual solo a 60×**; a 1× un día virtual dura 24 h reales y una campaña de 10 h virtuales dura 10 h. Esto no cambia el coste de pared de las campañas (siguen a 60×: 10 min por 10 h virtuales) ni ninguna estimación de CPU; cambia la etiqueta y la aritmética de todo lo que se expresaba en 1× y 10×. La frase «1 h virtual = 30 s reales» (120×) se había eliminado ya en R-10.

### 2.3 Determinismo (alcance corregido)

La v0.1 prometía «misma semilla ⇒ mismo mundo» sin calificar. Con física de Godot y coma flotante eso no es cierto entre máquinas.

Regla corregida:

- Posiciones y ángulos cuantizados a la rejilla (enteros de milésima de tile).
- La física relevante (movimiento, colisión, oclusión) se resuelve en código propio sobre la rejilla, no en el motor físico.
- Un RNG por sistema: `rng.clima`, `rng.npc`, `rng.eventos`, derivados de `world_seed`.
- **Determinismo exigido:** misma build, misma arquitectura, misma semilla ⇒ misma traza. **No exigido:** entre plataformas distintas.
- Toda decisión de NPC usa su RNG de sistema, nunca `randf()` global.

---

## 3. Contenido

### 3.1 Mundo de referencia «Barrio de los Álamos»

- Casa del protagonista con 4 habitaciones; 3 casas de vecinos (1 visitable); escuela con 2 aulas y patio; tienda; parque con 3 zonas; calles sin coches.
- 48 tipos de objeto, 12 NPC, 6 animales reactivos.
- Día virtual = 24 min reales **a 60×** (2 h 24 min a 10×; 24 h a 1×). Amanecer 7:00, anochecer 20:00; sueño 21:30–7:00.
- Clima: despejado, nublado, lluvia, frío; 2 estaciones.

### 3.2 Mundo del MVP «El Patio»

| Elemento | Detalle |
|---|---|
| Zonas | cocina + salón (6×6 tiles cada una) + patio 6×6 |
| Objetos | 10 tipos, 14 instancias, posiciones variables por semilla |
| Personajes | madre (fiabilidad 0,80), hermano (0,55), protagonista |
| Tiempo | ciclo día/noche simplificado; escala única de §2.2 (a 1×, 1 h virtual = 3.600 s reales; a 60×, 60 s; día virtual = 24 min a 60×) |
| Acciones | 8: `move_to`, `look_at`, `take`, `drop`, `use`, `greet`, `ask`, `wait` |
| Percepción | FOV 120°, radio 6, audición 4, oclusión |

El MVP **no** incluye escuela, tienda, parque, clima, animales ni habla libre. Son contenido, no mecanismo.

---

## 4. Las cuatro capas de información

Esta separación es la que hace válido o inválido todo el programa experimental.

| Capa | Quién la ve | Qué contiene | Dónde vive |
|---|---|---|---|
| **1. Estado real** | simulador y evaluador | todo: posiciones, necesidades, clima, futuro, etiquetas, relaciones | memoria del proceso Godot; jamás cruza el puente |
| **2. Información sensorial** | cerebro | `obs/2`: geometría, color, tamaño, movimiento, sonido, luz, temperatura | puente TCP |
| **3. Creencias** | cerebro | lo que el agente cree, con confianza y procedencia | `nemo.db` |
| **4. Verdad de evaluación** | solo evaluador | etiquetas de T1, respuestas de T2, variables ocultas para el espía | proceso evaluador separado |

Reglas de frontera:

- El cerebro **no** tiene socket al evaluador ni al mundo más allá del puente.
- El evaluador **no** escribe en `nemo.db`; solo lee.
- El render es un cuarto consumidor del estado real; no interviene en el bucle.

### 4.1 Qué nunca se envía (lista vinculante)

| Dato | Por qué |
|---|---|
| Categoría, tipo o nombre de objeto | es la respuesta de T1 |
| Identidad estable de instancia | permite memorizar instancia→etiqueta |
| Lista de objetos ocluidos | revela existencia |
| Posición de entidades fuera de FOV | estado oculto |
| Eventos no percibidos (`object_moved` fuera de vista) | revela movimiento y posición |
| Hora, día, clima, estación | verdad del simulador; permite anticipar |
| Necesidades, humor o `trust` de NPC | estado interno; E8 mide inferirlos |
| Grafo social global | estado global |
| Eventos futuros o resultados de acciones no ejecutadas | filtración temporal |
| `conf` del simulador | calibración regalada |
| Etiquetas o correcciones del evaluador | contamina el aprendizaje |

La lista se comprueba con E10 (§7).

---

## 5. Personajes

### 5.1 Ficha (verdad del mundo, no del agente)

```json
{
  "id": "npc_003", "name": "Marta", "role": "madre", "age": 34,
  "traits": {"paciencia": 0.8, "sociabilidad": 0.6},
  "needs": {"energia": 0.9, "hambre": 0.3, "social": 0.4},
  "schedule": ["despertar", "cocina", "trabajo", "compra", "cena", "dormir"],
  "knowledge": ["cocinar", "comprar"],
  "reliability": {"cocina": 0.85, "objetos": 0.80}
}
```

`reliability` es verdad de evaluación. El agente **no** la recibe; la estima observando aciertos y errores (Beta en `agents`). Si la recibiera, E8 mediría lectura de campo.

### 5.2 Comportamiento

`U(a) = w_e·satisfacción(a) + w_s·social(a) + w_r·rutina(a) − w_c·coste(a)`, recalculada cada 2 s virtuales; softmax con temperatura baja.

Los NPC no aprenden ni tienen memoria episódica. Tienen necesidades, horario y grafo social. Es suficiente para un mundo creíble y barato, y evita atribuir inteligencia al entorno.

### 5.3 Habla

Sin generación libre. Plantillas por contexto:

```
saludo:      "Hola, {nombre}."
informe:     "El {objeto} está en {lugar}."
enseñanza:   "Esto es un {objeto}. Sirve para {acción}."
corrección:  "No, eso es un {objeto}."
pregunta:    "¿Quieres {acción}?"
respuesta:   "Sí." | "No." | "No lo sé."
```

Si el NPC no tiene la creencia, responde «No lo sé» y no inventa. Con probabilidad `p_error` **[EST]** 0,05–0,15 afirma algo falso (configurable por experimento).

**El texto llega al cerebro ya transcrito.** Esto prueba grounding palabra-referente, no reconocimiento del habla; se declara en todo informe del MVP.

**Resolución de la referencia en el MVP (F3-09).** «Esto es una taza» no dice a qué entidad visible se refiere. El MVP no añade un campo de deixis al contrato `obs/2` (sería una etiqueta disfrazada si el mundo la resolviera), sino que **restringe la escena de enseñanza**:

1. El guion del mundo solo emite una frase de enseñanza cuando **existe exactamente un referente candidato** en el campo visual compartido del NPC y del agente, y ese referente es el más cercano a la mirada del NPC. La condición la comprueba el evaluador, no el cerebro.
2. Si en la escena hay dos o más candidatos compatibles, el mundo usa una plantilla no referencial («hay algo aquí») o no habla. El agente no recibe ninguna pista sobre cuál es.
3. El agente puede reducir la ambigüedad con sus propias acciones (`look_at` para acercar el objeto al centro del FOV, `take` para sostenerlo). Si aun así hay más de un candidato, **se abstiene**: registra una `HYP` con `κ = 0,2`, no crea una creencia `OBS` y no actúa de forma irreversible sobre esa asociación.
4. **Limitación declarada:** con esta regla el MVP no mide resolución de referencia en escenas ambiguas. Un señalamiento perceptible (gesto de brazo con dirección observable) o la dirección de mirada del NPC exigen ampliar `obs/2` con magnitudes geométricas nuevas y quedan para F1, donde se validarían con una prueba de identidad propia. No se usa ninguna etiqueta oculta de objeto como solución.

La misma regla se aplica a T1: el evaluador presenta un objeto por vez y el agente debe producirlo, no elegir entre varios.

### 5.4 Relaciones

Grafo dirigido con aristas tipadas (familia, amistad, vecindad, alumno–profesor, cliente–tendero). Cada interacción modifica afecto y familiaridad con un delta acotado. Sin romance ni conflicto grave en v1: variables no medibles con rigor aquí.

La memoria social del protagonista (escalar de fiabilidad) es distinta del grafo del mundo: el mundo tiene la verdad; el cerebro tiene creencias. Nunca se sincronizan.

---

## 6. Tiempo y eventos

| Hora | Protagonista | Adultos | Escuela |
|---|---|---|---|
| 7:00–8:00 | despertar, desayuno | desayuno | — |
| 8:00–12:00 | escuela (L-V) / casa | trabajo | clases |
| 12:00–14:00 | comida | comida | recreo |
| 14:00–17:00 | juego | trabajo | clases |
| 17:00–20:00 | parque/casa | cena | — |
| 20:00–21:30 | cena, rutina | rutina | — |
| 21:30–7:00 | sueño | sueño | — |

Eventos declarativos (cumpleaños, lluvia fuerte, clase especial) son la fuente principal de **novedad estructurada**. Sin ellos el mundo se vuelve predecible y la curiosidad se apaga por saturación, que es en sí un resultado que E3 debe medir.

---

## 7. Prueba de fuga

### 7.1 T-identidad (prueba fuerte)

Se construyen parejas de mundos idénticos en todo lo observable y distintos en un estado oculto:

| Par | Diferencia oculta |
|---|---|
| 1 | etiqueta semántica del objeto (taza vs. plato con la misma geometría) |
| 2 | necesidad de un NPC (hambre alta/baja) |
| 3 | clima real (lluvia sí/no) |
| 4 | contenido de otra habitación |
| 5 | evento futuro programado |
| 6 | fiabilidad real de un NPC |

Criterio: `sha256(stream_A) == sha256(stream_B)` para la secuencia completa. Un solo byte distinto invalida la campaña. No depende de entrenar un espía.

**Construcción de los pares (F3-10).** Que dos mundos generen un stream byte-idéntico no es automático: los tokens opacos (`ref`), los identificadores de episodio y el orden de las entidades también tienen que coincidir. Reglas de construcción, obligatorias:

1. **Misma clave de episodio, misma semilla y misma enumeración de instancias.** Los dos mundos comparten `world_seed`, `episode_key` y el orden de enumeración de entidades, y `ref` se calcula con el **procedimiento único** de `ARCHITECTURE` §4.2: `trunc_64(HMAC-SHA256(HKDF(world_seed, "obs-ref"‖episode_key), uint32(índice)))`, sobre el índice de instancia y nunca sobre su etiqueta, su posición o su estado oculto. Así el par 1 (etiqueta distinta) produce los mismos tokens, y no hay una segunda definición de `ref` en el proyecto.
2. **Aleatoriedad observable compartida, aleatoriedad oculta separada.** `rng.clima`, `rng.npc`, `rng.eventos` se siembran igual en ambos mundos y **ningún RNG observable consume números por un estado oculto**. La variable oculta del par vive en un `rng.hidden` propio del evaluador o en un campo que no altera ninguna trayectoria observable.
3. **El estado oculto no puede cambiar el texto ni el horario.** Por eso el par 1 se ejecuta con el **texto de enseñanza congelado**: el NPC no pronuncia la etiqueta en la ventana de la prueba. Si la pronunciara, el par dejaría de ser observablemente idéntico y la prueba no mediría fuga, mediría enseñanza.
4. **Ventana de comparación.** Se comparan los primeros `N = 600` ticks virtuales de cada mundo (30 s virtuales), con el agente en modo guionizado (sin aprendizaje) para que ninguna decisión propia introduzca divergencia. Se repite con el agente en modo activo usando la misma política congelada y la misma semilla de decisión.
5. **Registro.** Se guardan ambos streams, sus hashes, la diferencia de primer byte y el manifiesto de ambos mundos.

### 7.2 T-espía

Tres clasificadores por variable oculta sobre el stream, los mismos en `ARCHITECTURE` §4.4, `EXPERIMENT_PLAN` E10 y A10b: (a) regresión logística sobre las 24 dimensiones agregadas por entidad y por ventana; (b) árbol de decisión de profundidad 4; (c) gradient boosting de 100 árboles. **Criterio: el límite superior del IC 95 % del AUC ≤ 0,55**, no el valor puntual: un AUC de 0,52 con IC [0,35; 0,69] no es evidencia de ausencia. El IC se obtiene por bootstrap sobre episodios (10.000 remuestreos, unidad = episodio, nunca tick).

**Cómo se evita el optimismo de elegir el mejor espía (F4-13).** Quedarse con el mayor AUC de tres modelos y juzgarlo con el IC calculado sobre los mismos datos sobreestima la fuga. Procedimiento cerrado:

1. Los episodios se parten en **calibración** (60 %), **selección** (20 %) y **prueba** (20 %), por bloques temporales, no al azar.
2. El modelo y sus hiperparámetros se eligen con validación cruzada **solo en calibración**.
3. El AUC que se compara con 0,55 se mide en **prueba**, que no se usó para elegir ni ajustar nada, y su IC se calcula ahí.
4. Los tres modelos se reportan con su AUC de prueba y su IC. Si se prefiere un criterio conservador sin selección, se toma el **máximo de los tres límites superiores** y se compara con 0,55; ambas rutas se declaran en el pre-registro y no se elige después.

Un AUC bajo en los tres **no prueba ausencia**: reduce la sospecha hasta donde alcanza la familia de modelos.

Variables ocultas evaluadas: etiqueta de T1, lugar de un objeto no visible, necesidad del NPC, `reliability` del NPC, clima, evento futuro, y la identidad real de instancia. Se añaden las variables que use cada tarea (T2: lugar/participante; T3: siguiente evento).

### 7.3 T-permutación

Se permutan las etiquetas de T1 entre instancias. Si la exactitud no cae al azar, el agente estaba usando una etiqueta. Cubre T1; para T2 y T3 se perturban lugar/participante y orden de eventos y se exige caída correspondiente.

**Qué se permuta (F3-10), en tres pruebas separadas:**

| Prueba | Verdad del evaluador | Texto enseñado por el NPC | Qué mide |
|---|---|---|---|
| P-verdad | permutada | intacto | ¿usó el agente una etiqueta que no podía observar? (fuga) |
| P-texto | intacta | permutado entre instancias | ¿aprendió el agente la asociación que se le enseñó? (aprendizaje lingüístico intencionado) |
| P-ambos | permutada | permutado con la misma permutación | control conjunto: la caída debe ser la misma que en P-texto |

Criterio de fuga: en **P-verdad**, la exactitud de T1 no debe superar `1/10 + 0,10` (azar + margen). Criterio de aprendizaje: en **P-texto**, la exactitud **debe** caer al azar, porque el agente aprendió una asociación que ya no es válida; si no cae, está usando otra fuente que la enseñanza y hay que investigarla. Mezclar ambas pruebas en una sola columna impedía distinguir fuga de aprendizaje legítimo.

**Lo que estas pruebas establecen y lo que no.** Establecen que el diseño **puede detectar** una fuga determinista (identidad) y una fuga aprendible por modelos simples (espía). No establecen que no exista una fuga no lineal que ninguno de los tres espías encuentre; por eso no se escribe en ningún documento que la fuga esté «eliminada».

---

## 8. Comunicación

- TCP loopback, JSON Lines, un mensaje por línea. Sin ZeroMQ.
- **Protocolo de acción (F4-10).** El mundo sigue avanzando mientras el cerebro decide, así que la regla anterior «se rechaza toda acción con `tick` anterior al actual» hacía que, a 60×, casi toda acción llegara obsoleta: 125 ms de deliberación son 7,5 s virtuales. La acción ya no se identifica por el tick del mundo sino por una decisión: `act/2 = {decision_id, obs_tick, action, args, valid_until_tick}`.
  - `decision_id` es un contador del cerebro, único por corrida; sirve para emparejar la traza y para descartar duplicados por reconexión.
  - `obs_tick` es el tick de la observación que originó la decisión: es un dato de auditoría, no una condición de aceptación.
  - `valid_until_tick = obs_tick + ⌈0,5 s virtuales × escala⌉` (a 60×, 30 ticks): una acción fuera de plazo se rechaza con motivo `EXPIRED`.
  - Dentro del plazo, el mundo **revalida las precondiciones sobre el estado actual** (`take` exige el objeto a alcance, `move_to` exige destino alcanzable, `use` exige el objeto presente). Si ya no se cumplen, se rechaza con motivo concreto (`PRECONDITION_FAILED`), se registra y **no** se aplica una versión degradada.
  - Cada rechazo deja `(decision_id, obs_tick, tick_actual, motivo)` en `run.jsonl`. Se reportan las tasas de `EXPIRED`, `PRECONDITION_FAILED` y `accepted`; si `EXPIRED` supera el 5 %, la latencia del ciclo está fuera de presupuesto y se trata como fallo de E9, no como comportamiento del agente.
  - **No se pausa el mundo.** La alternativa —congelar la simulación mientras el cerebro decide— cambiaría el modelo temporal y el coste de pared, y este diseño no la usa (decisión D-20, §11).
- Reconexión: si el cerebro cae, el mundo pausa al protagonista, guarda y espera. Al reconectar envía `obs/2` completo.
- Headless: `godot --headless`, mismo binario, sin render.

### 8.1 Acciones

Mundo de referencia (17): `move_to`, `look_at`, `take`, `drop`, `use`, `open`, `close`, `eat`, `drink`, `sit`, `give`, `greet`, `ask`, `say`, `wait`, `sleep`, `point`.

MVP (8): `move_to`, `look_at`, `take`, `drop`, `use`, `greet`, `ask`, `wait`.

`MVP_ACTIONS ⊂ WORLD_ACTIONS`. Ampliar el repertorio es una decisión experimental.

Cada acción tiene precondiciones verificables y postcondiciones comprobables. **Un rechazo por precondición es información; un rechazo por plazo es un fallo de latencia** y se contabiliza como tal (§8). Al recibir una acción dentro de su plazo, el mundo revalida las precondiciones sobre el estado **actual**, no sobre el de la observación que originó la decisión.

---

## 9. Interfaz

- Pixel art 2D, 320×180 escalado a 1280×720, paleta de 24 colores. Vista cenital.
- Panel de depuración (F1): estado, presupuesto, últimas operaciones, creencias. Herramienta de investigación.
- Panel de experimento (F2): error de predicción, episodios, CPU/RAM.
- Indicadores diegéticos opcionales para el observador humano; **nunca** datos para el cerebro.
- Cerrar la ventana no afecta a la simulación headless.

---

## 10. Persistencia

| Archivo | Contenido | Frecuencia |
|---|---|---|
| `world.save` | entidades, necesidades, relaciones, clima, reloj, semilla | 5 min reales / al cerrar |
| `nemo.db` | memoria y estado del cerebro | 60 s virtuales / 200 episodios |
| `run.jsonl` | trazas y métricas | append |
| `config.toml` | semilla, velocidades, parámetros | al iniciar |
| `manifest.json` | hash de build, mundo, config y código | al iniciar |

Guardado atómico: `.tmp` + `fsync` + rename. Nunca se sobrescribe el guardado bueno con uno parcial.

Reanudación: se carga `world.save`, se valida el tick, se pide `obs/2` completo. Si el cerebro tiene un tick anterior, se le informa del salto («estuviste ausente N horas») y puede consolidar antes de actuar.

---

## 11. Coste [EST]

| Elemento | Coste |
|---|---|
| Godot headless, 60×, 40 entidades | 8–15 % de un núcleo |
| 10 h virtuales a 60× | 10 min de pared nominales (medido en E9) |
| Godot con render, 1× | 15–25 % de un núcleo, 200–300 MB |
| 12 NPC con utilidad simple | < 2 % de un núcleo |
| Tráfico del mundo (interno, tick a tick) | 1–6 KB por tick × 20 Hz virtuales = **20–120 KB/s virtuales**; a 60× serían 1,2–7,2 MB/s reales si se enviara cada tick |
| `obs/2` **enviados al cerebro** tras coalescencia | 8 frames/s reales × 1–6 KB = **8–48 KB/s reales**, independiente de la escala (es `OBS_RATE_MAX`, no la tasa del mundo) |
| Eventos agregados en el frame | 0,2–1,5 KB por frame → **1,6–12 KB/s reales** |
| Tráfico real medido (E9) | mundo→puente + puente→cerebro + `act/2`; se reporta por régimen y se compara con la cota anterior |
| Guardado | < 50 ms cada 5 min |

El render nunca debe ser la causa de que el cerebro «no llegue»: si el presupuesto se agota, se baja la velocidad o se apaga el render, no se recorta la cognición en silencio.

---

## 12. Riesgos

| Riesgo | Consecuencia | Mitigación |
|---|---|---|
| Mundo demasiado simple | techo de desarrollo bajo | eventos, variantes, error en NPC |
| Mundo demasiado complejo | no se puede atribuir la mejora | MVP de 3 zonas y 8 acciones |
| Fuga de información | resultados inválidos | E10 bloqueante, tres pruebas |
| NPC que «parecen» inteligentes | confusión del evaluador | utilidad simple documentada |
| Determinismo roto | no reproducible | rejilla entera, RNG por sistema, manifiesto |
| Persistencia inconsistente | pérdida de aprendizaje | guardado atómico + validación de tick |
| Antropomorfización | conclusiones falsas | métricas automáticas |

---

## 13. Lo que este mundo no pretende

No simula una sociedad real, ni psicología humana, ni desarrollo infantil humano. Es un ambiente controlado con estructura social suficiente para medir si memoria, curiosidad y asignación de cómputo producen aprendizaje acumulativo. Cualquier afirmación sobre «comprensión social» se limita a lo que T5 mida, y T5 no está en el MVP.
