# Documento 2 — Arquitectura NÉMESIS MCA

**Versión de arquitectura: MCA-0.1 “Casa de Arena”**
Estado: diseño de referencia, sin implementación. Todo número marcado **[EST]** es una estimación de ingeniería, no una medición.

---

## 0. Principio rector

NÉMESIS separa **tres cosas que en los sistemas actuales suelen estar mezcladas**:

1. **Conocimiento** → vive en memoria estructurada (episodios, grafo semántico, habilidades), crece sin tocar pesos.
2. **Habilidad perceptiva y predictiva** → vive en unos pocos módulos neuronales pequeños (cientos de miles de parámetros, no miles de millones).
3. **Política de gasto** → vive en un metabolizador que decide, en cada ciclo, qué operaciones cognitivas se ejecutan y cuáles se omiten.

La hipótesis comprobable es que (1)+(3) permiten que la capacidad crezca con el tiempo **sin** que (2) crezca proporcionalmente. Si los experimentos muestran que la capacidad solo crece al crecer (2), la hipótesis se refuta y el proyecto debe decirlo.

**Invariante arquitectónica:** ningún componente puede leer el estado del mundo directamente. Todo entra por el Adaptador Sensorial, que aplica la máscara de percepción del personaje. No hay atajos.

---

## 1. Vista de componentes

```
                         ┌──────────────────────────────────────────┐
                         │            MUNDO VIRTUAL (Godot)         │
                         │  entidades · rutinas · clima · tiempo    │
                         └───────────────┬──────────────────────────┘
                                         │ ObservationPacket (JSON, solo lo percibido)
                                         ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│                            NÚCLEO COGNITIVO (Python)                         │
│                                                                              │
│  ┌────────────┐   ┌──────────────────┐   ┌──────────────────────────────┐   │
│  │ S1 ADAPTA- │──▶│ S2 PIZARRA       │◀─▶│ M1 MEMORIA DE TRABAJO        │   │
│  │ DOR SENSOR │   │ GLOBAL (7 slots) │   │ (7±2, decaimiento)           │   │
│  └────────────┘   └───────┬──────────┘   └──────────────────────────────┘   │
│                           │ broadcast selectivo                              │
│      ┌────────────────────┼─────────────────────┬──────────────────┐        │
│      ▼                    ▼                     ▼                  ▼        │
│ ┌─────────┐        ┌────────────┐        ┌────────────┐     ┌────────────┐  │
│ │ P1 PRE- │        │ M2 EPISÓ-  │        │ M3 SEMÁN-  │     │ M4 PROCE-  │  │
│ │ DICTOR  │        │ DICA       │◀──────▶│ TICA       │     │ DIMENTAL   │  │
│ │ (ensem- │        │ (SQLite)   │        │ (grafo)    │     │ (DSL)      │  │
│ │ ble 4)  │        └────────────┘        └────────────┘     └────────────┘  │
│ └────┬────┘               ▲                    ▲                  ▲         │
│      │                    │                    │                  │         │
│      │              ┌─────┴────────────────────┴──────────────────┴────┐    │
│      │              │            M5 MEMORIA SOCIAL                    │    │
│      │              │  modelo por agente: rasgos, fiabilidad, creencias│   │
│      │              └──────────────────────────────────────────────────┘    │
│      ▼                                                                       │
│ ┌──────────────────────────────────────────────────────────────────────┐    │
│ │ C1 METABOLIZADOR  ·  C2 CURIOSIDAD  ·  C3 PLANIFICADOR  ·  C4 CRECI- │    │
│ │ MIENTO  ·  C5 INTROSPECCIÓN  ·  C6 CONSOLIDADOR (sueño)              │    │
│ └───────────────────────────────┬──────────────────────────────────────┘    │
│                                 ▼                                            │
│                        ┌─────────────────┐                                   │
│                        │ A1 ACTUADOR     │──▶ ActionIntent (JSON)            │
│                        │ + envoltura de  │                                   │
│                        │ seguridad       │                                   │
│                        └─────────────────┘                                   │
└──────────────────────────────────────────────────────────────────────────────┘
```

### 1.1 Responsabilidades

| ID | Componente | Responsabilidad única | Implementación |
|---|---|---|---|
| S1 | Adaptador sensorial | Convertir `ObservationPacket` en `PerceptFrame` tipado; aplicar FOV, oclusión, audición; **nunca** inventar datos | Python puro, determinista |
| S2 | Pizarra global | Cuello de botella atencional: seleccionar ≤7 contenidos y difundirlos | Python, heap de saliencia |
| M1 | Memoria de trabajo | Mantener contenidos activos con decaimiento y refresco | Lista de slots + TTL |
| M2 | Memoria episódica | Registrar episodios inmutables con índice temporal/espacial/participantes | SQLite + FTS5 + vectores 64-d |
| M3 | Memoria semántica | Grafo tipado de creencias con confianza, procedencia y contradicciones | SQLite (tablas) + índices |
| M4 | Memoria procedimental | Habilidades como programas en DSL, con pre/postcondiciones y estadísticas | Intérprete DSL |
| M5 | Memoria social | Modelo por personaje: qué sabe, qué le gusta, cuánto es fiable | Tablas + actualización bayesiana simple |
| P1 | Predictor | Predecir el siguiente evento y su valencia; medir sorpresa e incertidumbre | 4 × GRU-64 (PyTorch CPU) + cabeza lineal |
| C1 | Metabolizador | Asignar presupuesto `B_t` entre operaciones; aprender la política | Knapsack + bandit contextual |
| C2 | Curiosidad | Estimar valor de información por región de competencia | Estimadores por celda |
| C3 | Planificador | Generar y evaluar cursos de acción; profundidad adaptativa | Búsqueda en grafo + rollouts en P1 |
| C4 | Crecimiento | Crear/fusionar/podar módulos con criterio estadístico y techo de costo | Prueba bootstrap + registro |
| C5 | Introspección | Detectar estancamiento, conflicto, mala calibración, repetición de errores | Monitores + CUSUM |
| C6 | Consolidador | Replay, extracción de esquemas, compresión, resolución de conflictos, contrafactuales | Procesos batch sobre M2/M3 |
| A1 | Actuador | Traducir decisión a intención de acción válida; bloquear acciones inseguras | Whitelist + precondiciones |

**Qué NO es neuronal y por qué**: memoria, recuperación, planificación simbólica, contabilidad metabólica, crecimiento, introspección y consolidación son algoritmos deterministas o estadísticos simples. Esto es deliberado: son auditables, baratos y depurables. Solo la percepción y la predicción usan gradientes, porque son los únicos problemas donde la aproximación continua aporta.

---

## 2. Contratos de datos

Todos los formatos son JSON Lines sobre TCP loopback (un mensaje por línea), versión de esquema explícita. Sin RPC, sin serialización binaria propietaria. El tamaño típico de un `ObservationPacket` es **[EST]** 1–6 KB a 20 Hz.

### 2.1 `ObservationPacket` (mundo → cerebro)

```json
{
  "schema": "obs/1",
  "t": 17345.5,
  "agent_id": "nmo_01",
  "self": {"pos": [12, 7], "facing": "E", "energy": 0.72, "age_y": 5.1},
  "visible": [
    {"id": "obj_041", "type": "cup", "pos": [14, 7], "attrs": {"color": "red", "state": "empty"}, "conf": 0.95},
    {"id": "npc_003", "type": "person", "pos": [15, 6], "attrs": {"name_hint": null, "posture": "sit"}, "conf": 0.9}
  ],
  "audible": [
    {"src": "npc_003", "text": "la taza roja", "lang": "es", "conf": 0.8}
  ],
  "events": [
    {"type": "object_moved", "obj": "obj_041", "from": [14,7], "to": [15,7]}
  ],
  "occluded": ["obj_099"],
  "clock": {"day": 3, "hour": 8.25, "weather": "sunny"}
}
```

Reglas duras: `visible` solo contiene lo que pasa el cono de visión (120°) y el raycast de oclusión; `audible` solo lo que está dentro del radio de audición (5 tiles) con atenuación; `occluded` es explícito para que el cerebro sepa **que no sabe**, no que no existe.

### 2.2 `PerceptFrame` (interno)

Proyección normalizada del paquete: entidades con vector de atributos de 24 dimensiones (tipo one-hot 12, estado 4, color 3, distancia 2, ángulo 2, confianza 1) y un `event_key` categórico. Los embeddings de 64-d se aprenden **solo** para tipos de objeto, no para instancias.

### 2.3 `Belief` (memoria semántica)

```
Belief = (sujeto, predicado, objeto, valor,
          confianza ∈ [0,1],
          procedencia ∈ {OBS, TOLD, INF, HYP, CONTRA},
          fuentes[], t_creado, t_último, n_apoyos, n_refutaciones)
```

- `OBS`: percibido directamente (peso máximo).
- `TOLD`: dicho por un agente (hereda la fiabilidad de ese agente en M5).
- `INF`: deducido por regla o por el predictor (confianza ≤ 0,8 por defecto).
- `HYP`: hipótesis generada por curiosidad o sueño, nunca actúa sin verificación.
- `CONTRA`: registro de contradicción entre dos creencias; no borra, marca.

**Ninguna `HYP` puede sostener una acción que cambie el mundo**; solo puede sostener una acción de comprobación.

### 2.4 `Engram` (episodio)

```
Engram = (id, t_inicio, t_fin, lugar, participantes[],
          eventos[] (referencias a M3 y a eventos crudos),
          valencia ∈ [-1,1], saliencia ∈ [0,1],
          nivel_compresión ∈ {RAW, GIST, SCHEMA},
          contrafactuales[])
```

Coste **[EST]**: 400–900 bytes por episodio en `GIST`. 10.000 episodios ≈ 5–9 MB, con índices ≈ 15 MB.

### 2.5 `Skill` (procedimental)

```
skill:
  id, nombre, version
  params: [p1..pn]
  pre:  predicados que deben cumplirse
  body: SECUENCIA | SI | REPETIR(n) | OBJETIVO(pred) | LLAMAR(skill)
  post: predicados esperados
  stats: {usos, éxito, costo_medio_MU, última_uso}
  origen: {PROGRAMADO, IMITADO, DESCUBIERTO, COMPUESTO}
```

El DSL es intencionadamente mínimo (5 constructores). Si una habilidad no se puede expresar, se marca como candidata a módulo neuronal, no se amplía el lenguaje sin evidencia.

### 2.6 `ActionIntent` (cerebro → mundo)

```json
{"schema":"act/1","t":17345.7,"agent":"nmo_01",
 "action":"take","target":"obj_041","params":{"hand":"R"},
 "expected":{"pre":["near(obj_041,1)"],"post":["holding(obj_041)"]},
 "confidence":0.71,"budget_spent_MU":18}
```

El mundo valida y puede rechazar. Un rechazo no es un error del motor: es una señal de aprendizaje (`post` no se cumplió → actualizar estadísticas de la habilidad y la creencia).

---

## 3. Ciclo cognitivo

No hay bucle a frecuencia fija. Hay **disparadores**: (a) evento del mundo, (b) fin de acción, (c) reloj interno cada 2 s virtuales, (d) déficit homeostático. Si no hay disparador, el cerebro duerme y consume ~0.

```
PROCEDIMIENTO ciclo_cognitivo(trigger, B_disponible):
  1. pf ← S1.adaptar(obs_pendiente)                 # costo ~0.3 MU
  2. saliencia ← S2.puntuar(pf, M1, C2)
  3. S2.seleccionar_top_k(saliencia, k=7)
  4. S2.broadcast()                                  # actualiza M1
  5. si trigger == EVENTO_NUEVO:
        M2.registrar_parcial(pf, abierto)
  6. contexto ← M1.snapshot()
  7. ops ← C1.proponer(contexto)                     # conjunto factible
  8. plan ← C1.asignar(ops, B_disponible)            # knapsack + bandit
  9. para op en plan (en orden de utilidad/costo):
        ejecutar(op)                                 # RECALL/PREDICT/PLAN/ASK/...
        B_disponible -= costo_medido(op)
        si B_disponible < umbral_min: romper
 10. opción ← C3.elegir(contexto, resultados)
 11. si opción.requiere_verificación y no verificada:
        opción ← ACCION_DE_COMPROBACIÓN(opción.creencia)
 12. A1.validar(opción)  →  emitir ActionIntent
 13. C5.observar_traza(traza_del_ciclo)
 14. si B_disponible > 0 y hay deuda: C5/C6.anotar_deuda()
```

**Control de activación (regla de oro):** una operación solo se ejecuta si su utilidad esperada supera su costo *en unidades comparables*. El metabolizador no es un adorno: si asigna mal, el rendimiento debe caer en los experimentos E4 y E9 (Documento 5). Si no cae, el componente es innecesario y debe eliminarse.

---

## 4. Metabolismo computacional (C1)

### 4.1 Formulación

En cada ciclo hay un conjunto de operaciones candidatas `O = {o_1..o_n}` (típicamente `n ≤ 12`). Cada una tiene costo estimado `c_i` (en MU, unidades metabólicas calibradas) y utilidad esperada `u_i`.

$$
\max_{x \in \{0,1\}^n} \sum_i x_i u_i \quad \text{s.a.} \quad \sum_i x_i c_i \le B_t
$$

Se resuelve por knapsack codicioso con ratio `u_i / c_i` (n ≤ 12, coste despreciable) y se aplica un margen de seguridad del 20 % para no agotar el presupuesto por error de estimación.

Utilidad:

$$
u_i = w_1 \cdot V_{\text{tarea}}(o_i) + w_2 \cdot LP(o_i) + w_3 \cdot \text{VoI}(o_i) - w_4 \cdot \text{riesgo}(o_i)
$$

donde `V_tarea` es la contribución estimada al objetivo activo, `LP` el progreso de aprendizaje esperado en la región afectada, `VoI` el valor de información, y `riesgo` la probabilidad de empeorar el estado (acciones exploratorias).

### 4.2 Presupuesto

`B_t` no es tiempo real: es un **presupuesto lógico** que se repone con descanso virtual y con ciclos baratos.

$$
B_{t+1} = \min\left(B_{\max},\; B_t - \sum_i x_i c_i + r \cdot \Delta t_{\text{virtual}} \cdot \mathbb{1}[\text{sin disparador}]\right)
$$

- `B_max` **[EST]** 400 MU por ciclo activo.
- `r` **[EST]** 0,5 MU por segundo virtual en reposo.
- Si `B_t = 0`, el agente solo puede ejecutar la operación de costo mínimo (típicamente `ACT` reflejo o `WAIT`).

### 4.3 Aprendizaje de la política

Cada operación se trata como un brazo de un bandit contextual (contexto = tipo de disparador + objetivo + nivel de incertidumbre). Recompensa:

$$
R_i = \frac{\Delta \text{error}_i + \lambda \Delta V_{\text{tarea},i}}{c_i^{\text{real}}}
$$

Se usa UCB1 con decaimiento por no estacionariedad: `score = R̄_i + c√(ln N / n_i) · γ^{Δt}`. Esto **no** requiere gradientes ni GPU; es una tabla de, como máximo, 12 × 20 × 6 celdas.

### 4.4 Medición obligatoria

Toda operación registra `costo_estimado` y `costo_medido` (tiempo de CPU real del bloque). La calibración `c_medido / c_estimado` se actualiza con EMA. Si el error de calibración supera el 40 %, el metabolizador entra en modo conservador (usa el percentil 90 de costo medido).

---

## 5. Neuroras y módulos dormidos

NÉMESIS no simula neuronas individuales. Usa **unidades funcionales pequeñas**:

| Módulo | Tipo | Parámetros [EST] | Se activa cuando |
|---|---|---|---|
| Encoder de entidades | MLP 24→64→64 | 6 k | llega un percepto nuevo |
| Predictor de evento | GRU-64 + cabeza | 45 k × 4 | hay que anticipar o planificar |
| Detector de novedad | Autoencoder 64→16→64 | 3 k | percepto sin vecino cercano |
| Compuerta de módulos | MLP 32→m | 1 k | hay más de un módulo candidato |

Total v0.1 **[EST]**: 190–260 k parámetros. v1 con 8 módulos especializados **[EST]**: 1,5–4 M. Ningún componente se ejecuta en cada tick: el predictor solo corre si el metabolizador lo paga, y el detector de novedad solo si hay percepto no reconocido.

**Por qué no SNN:** en CPU, una SNN simulada con pasos temporales cuesta más que una GRU del mismo tamaño; su ventaja requiere hardware event-driven o entradas densas en spikes (Documento 1, §3.3). Se reevalúa solo si aparece hardware o si el perfil de entrada es naturalmente disperso.

---

## 6. Memoria y conocimiento

### 6.1 Niveles

| Nivel | Retención | Contenido | Mecanismo de salida |
|---|---|---|---|
| Sensorial (M0) | 3 s | frames crudos, ring buffer 64 | descarte |
| Trabajo (M1) | 10–60 s | ≤7 contenidos con TTL | decaimiento, desplazamiento |
| Episódica (M2) | años | episodios inmutables | recuperación por índice |
| Semántica (M3) | años | creencias con confianza | consulta + propagación |
| Procedimental (M4) | años | habilidades | invocación |
| Social (M5) | años | modelos de otros | consulta por agente |

### 6.2 Recuperación

Puntuación híbrida (sin modelo de lenguaje):

$$
R(m \mid q) = \alpha \cdot \text{sim}(q,m) + \beta \cdot e^{-\Delta t/\tau} + \gamma \cdot \text{importancia}(m) + \delta \cdot \text{relevancia\_objetivo}(m) - \epsilon \cdot \text{costo}(m)
$$

`sim` combina solapamiento de tokens normalizado (FTS5/BM25) con coseno de embeddings de 64-d; `importancia` = saliencia × (n_apoyos − n_refutaciones); `costo` penaliza episodios `RAW` frente a `GIST`. Valores iniciales **[EST]**: α=1,0, β=0,3, γ=0,5, δ=0,7, ε=0,1; se ajustan solo en validación.

Recuperación en dos etapas: (1) filtro por índice (SQL, milisegundos); (2) re-ranking con la fórmula sobre ≤50 candidatos. Nunca se recorre la base completa.

### 6.3 Consolidación episodio → esquema

Cada noche virtual (o cada N episodios), C6 ejecuta:

1. **Replay priorizado**: `p(m) ∝ (sorpresa)^a · (recencia)^b · (necesidad)^c`, con a=1, b=1, c=1,5 **[EST]**.
2. **Extracción de patrones**: minado de co-ocurrencias `(sujeto, predicado, objeto)` con soporte ≥ k_min **[EST]** 5 y confianza ≥ 0,7.
3. **Compresión por MDL**: se promueve un patrón a concepto/esquema si la ganancia de descripción supera un umbral:

$$
\Delta L = L(D \mid \text{modelo viejo}) - L(D \mid \text{modelo viejo} + \text{concepto}) > \tau
$$

4. **Reescritura**: el episodio pasa de `RAW` a `GIST`; los eventos que sostienen un esquema se referencian, no se duplican.
5. **Olvido selectivo**: episodios con saliencia < θ y sin accesos en `T` días se degradan a `GIST` y luego se eliminan, conservando sus agregados. **Nunca** se borra una creencia `OBS` sin dejar su agregado.

### 6.4 Contradicciones

Si dos creencias con el mismo `(sujeto, predicado)` tienen valores incompatibles:

- se crea una `CONTRA` con ambas fuentes;
- la confianza de cada una se reduce por un factor `(1 - κ)` **[EST]** κ=0,2;
- C2 recibe una señal de alta prioridad: **resolver la contradicción es una tarea de curiosidad** (coste estimado bajo, valor alto);
- si la contradicción persiste tras `n` intentos, se conserva como `DISPUTED` y el agente **no actúa** sobre ese predicado, pero puede verbalizar la duda.

---

## 7. Predicción, sorpresa e incertidumbre

P1 es un ensemble de 4 predictores idénticos en arquitectura, distintos en inicialización y en subconjunto de datos (bootstrap). Predicen:

- distribución sobre el siguiente `event_key` (clasificación, ~64 clases);
- valencia esperada del siguiente estado (regresión, `symlog` para estabilidad);
- posición relativa de la entidad atendida (regresión).

$$
\text{sorpresa}_t = -\log \bar{p}(e_t \mid h_{t-1}), \qquad
\text{incertidumbre}_t = \frac{1}{K}\sum_k \left( \hat{y}_k - \bar{y} \right)^2
$$

`sorpresa` mide lo inesperado; `incertidumbre` (discrepancia entre miembros) mide **lo que el modelo no sabe**. La curiosidad usa la segunda; el replay usa la primera. Esta distinción evita el problema del “televisor ruidoso” (Documento 1, §3.5): el ruido produce sorpresa alta pero incertidumbre irreducible, y C2 la descarta.

---

## 8. Curiosidad (C2)

El mapa de competencia divide el espacio de situaciones en celdas (tipo de objeto × acción × contexto de lugar). Por celda `z`:

$$
LP(z) = \frac{1}{w}\sum_{j=1}^{w} \bar{e}_z(t-j) - \bar{e}_z(t), \qquad
\text{VoI}(z) = \frac{LP(z) \cdot \text{relevancia}(z)}{c_{\text{experimento}}(z)}
$$

- `relevancia` = proximidad al objetivo activo + importancia social + conflicto de creencias.
- `c_experimento` = costo estimado de la acción de comprobación (incluye desplazamiento).
- Se añade un **piso de novedad** (`bonus = η · 1[z nunca visitada]`) y un **techo de saturación**: si `LP(z) < 0` durante `m` ciclos, la celda se marca `AGOTADA` y no se vuelve a muestrear durante `T` días virtuales.

Selección: muestreo proporcional a `VoI` entre las 10 celdas mejores, para no ser puramente codicioso.

---

## 9. Planificación y decisión (C3)

Generación de opciones en tres niveles, de barato a caro:

1. **Reflejo** (coste ~0): habilidad con precondiciones satisfechas y utilidad > umbral.
2. **Recuperación** (coste bajo): episodio similar → acción que funcionó; se reutiliza con adaptación de parámetros.
3. **Simulación** (coste alto): rollouts de profundidad `d` en P1, con poda por valor.

El metabolizador decide la profundidad: `d = clamp(⌊B_t / c_rollout⌋, 0, 6)`. Planificación completa solo si la incertidumbre es alta y la decisión es costosa o irreversible.

Selección final por utilidad esperada con aversión al riesgo:

$$
a^* = \arg\max_a \left[ \hat{U}(a) - \rho \cdot \widehat{\text{Var}}(U(a)) \right]
$$

Envoltura de seguridad (A1), no negociable: lista blanca de acciones, precondiciones verificadas, prohibición de acciones sobre personas sin `TOLD` o `OBS` que lo justifique, y bloqueo si `confianza < 0,4` para acciones irreversibles.

---

## 10. Crecimiento modular (C4)

Un módulo nuevo se crea solo si se cumplen **las cuatro** condiciones:

1. **Residual persistente**: el error en una región `z` se mantiene por encima de `θ_e` durante `N` episodios (no un pico).
2. **Beneficio medido**: un prototipo entrenado con datos de replay mejora la métrica de validación en `Δ` con IC bootstrap al 95 % que excluye 0.
3. **Paga su costo**: `Δ > c_módulo`, donde `c_módulo` se expresa en la misma unidad (error por MU de inferencia + MB de RAM convertidos con una tasa declarada).
4. **Hay espacio**: `módulos_activos < M_max` **[EST]** 12 en v1; la RAM total proyectada no supera el techo del perfil mínimo.

Si no se cumple (4), se aplica **poda por contribución**: se elimina el módulo con menor `Δ` marginal medido por leave-one-out sobre replay, y solo entonces se crea el nuevo.

Crecimiento esperado **[EST]**: 0 módulos en la fase 1, 2–4 en la fase 3, 6–10 en la fase 6. Un crecimiento mayor sin mejora medible es una señal de fallo del criterio, no de éxito del sistema.

---

## 11. Persistencia y recuperación ante errores

### 11.1 Estado persistente

`nemo.db` (SQLite, WAL) con tablas: `episodes`, `events`, `beliefs`, `belief_sources`, `contradictions`, `skills`, `skill_stats`, `agents`, `modules`, `budget_log`, `introspection`, `schema_version`.

- Checkpoint cada 60 s virtuales o cada 200 episodios, lo que ocurra primero: `PRAGMA wal_checkpoint(TRUNCATE)`.
- Escritura transaccional por ciclo; nunca se pierde la coherencia entre un episodio y sus eventos.
- El estado del mundo lo guarda Godot por separado; el cerebro guarda **su** estado y una referencia al tick del mundo. Al reabrir, se reanuda desde el último tick consistente y se pide un `ObservationPacket` completo.

### 11.2 Modos de fallo y respuesta

| Fallo | Detección | Respuesta |
|---|---|---|
| Mundo no responde | timeout de 500 ms | congelar ciclo, reintentar 3×, luego modo offline (solo consolidación) |
| Acción rechazada | `ActionIntent` devuelto con error | registrar, degradar confianza de la habilidad, no repetir 2× |
| Predicción divergente | sorpresa > percentil 99 durante 10 ciclos | aumentar incertidumbre, forzar `OBSERVE`, suspender planificación profunda |
| Base corrupta | `PRAGMA integrity_check` al inicio | restaurar último backup (cada 24 h virtuales, copia del archivo) |
| Bucle de acción | misma acción 5× con mismo estado | C5 marca `STUCK`, fuerza exploración o `ASK` |
| Presupuesto agotado | `B_t < mínimo` | solo reflejos; programar consolidación |
| Módulo con NaN | comprobación por lote | desactivar módulo, restaurar checkpoint de pesos, registrar incidente |

**Regla de seguridad**: el sistema **no** modifica su propio código, no altera la envoltura de seguridad, no cambia sus objetivos de nivel superior ni borra registros de introspección. La introspección produce **recomendaciones** dentro de un repertorio fijo de estrategias (Documento 3, §8).

---

## 12. Estimaciones de recursos (no mediciones)

| Recurso | v0.1 (MVP) [EST] | v1 [EST] |
|---|---|---|
| RAM Godot headless 2D | 120–250 MB | 200–350 MB |
| RAM Python + PyTorch CPU | 250–400 MB | 350–600 MB |
| RAM total en ejecución | 400–650 MB | 600 MB–1 GB |
| Parámetros | 190–260 k | 1,5–4 M |
| CPU en reposo | <1 % de un núcleo | <1 % |
| CPU activo (60× virtual) | 12–30 % de un núcleo | 20–45 % |
| Memoria persistente tras 100 h virtuales | 30–80 MB | 150–400 MB |
| Latencia por ciclo cognitivo | 5–40 ms | 10–80 ms |

Estas cifras **deben sustituirse por mediciones** en la fase 1 del Documento 6. Cualquier afirmación de eficiencia sin medición es inválida para el proyecto.

---

## 13. Trazabilidad

Cada ciclo emite un registro `trace_id` con: disparador, operaciones propuestas, costos estimados/medidos, operaciones ejecutadas, creencias consultadas, decisión, resultado. Esto permite responder “¿por qué hizo eso?” sin interpretar pesos, y es requisito del plan experimental (reproducibilidad y auditoría de sesgos).
