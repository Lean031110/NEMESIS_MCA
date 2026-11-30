# Arquitectura integrada

**NÉMESIS MCA — D2** · Versión MCA-0.2 «Casa de Arena corregida» · 2026-11-27
Estado: diseño de referencia. Sin implementación. Todo coste marcado **[EST]** es estimación; **[CALC]** es aritmética exacta.

---

## 1. Principio rector

Tres cosas separadas:

1. **Conocimiento** → memoria estructurada (episodios, creencias, habilidades). Crece sin tocar pesos.
2. **Percepción y predicción** → uno o pocos módulos neuronales pequeños.
3. **Política de gasto** → metabolizador que decide qué operaciones se ejecutan.

Hipótesis comprobable: (1) + (3) permiten que la capacidad crezca sin que (2) crezca proporcionalmente. Si la capacidad solo crece al crecer (2), la hipótesis se refuta.

**Invariante de percepción (P-00).** Ningún componente cognitivo lee el estado del mundo. Todo entra por `obs/2`, que solo contiene magnitudes sensoriales. El evaluador tiene un canal separado que el cerebro no puede alcanzar.

**Invariante de medición (P-02).** Toda afirmación de eficiencia se expresa en magnitudes físicas: CPU-s, RSS, bytes de base de datos y latencia p95. `MU` es contabilidad interna calibrada, nunca la métrica reportada.

---

## 2. Componentes

### 2.1 MVP (lo que se construye)

| ID | Componente | Responsabilidad única | Sustrato |
|---|---|---|---|
| S1 | Adaptador sensorial | Validar `obs/2`, proyectar a `PerceptFrame` (24 dims/entidad), aplicar límites | Python determinista |
| S2 | Atención | Seleccionar ≤ 7 entidades y ≤ 3 creencias para el contexto del ciclo | Heap de saliencia |
| M1 | Memoria de trabajo | Mantener el contexto del ciclo con TTL | Lista de slots |
| M2 | Memoria episódica | Registrar episodios append-only; recuperar por lugar/participante/tiempo | SQLite + FTS5 |
| M3 | Memoria semántica | Creencias `(s,p,o,valor)` con confianza, procedencia y estado | SQLite |
| M4 | Habilidades | Tabla de 8 habilidades con precondiciones y estadísticas Beta | SQLite + código |
| P1 | Predictor | Predecir el siguiente `event_key` (16 clases), valencia y Δposición | 1 × GRU-32 (PyTorch CPU) |
| C1 | Metabolizador | Asignar el presupuesto de CPU entre ≤ 12 operaciones | Enumeración exacta + UCB tabular |
| C2 | Curiosidad | Estimar valor de información por celda `(objeto × acción)` | Estimadores por celda |
| A1 | Actuador y seguridad | Validar precondiciones, lista blanca, bloqueo por confianza | Python determinista |
| E1 | Evaluador | Ejecutar T1/T2/T3 y el espía; **proceso separado**, sin socket al cerebro | Python + SQLite de solo lectura |

### 2.2 Referencia (diseñada, no MVP)

| ID | Componente | Cuándo se justifica |
|---|---|---|
| M5 | Memoria social completa | cuando H4/H5 estén sostenidas y haya más de 3 agentes |
| C3 | Planificador con rollouts | cuando el mundo requiera secuencias > 3 pasos |
| C4 | Crecimiento modular | cuando exista señal de residual persistente (E6) |
| C5 | Introspección | cuando haya al menos 3 monitores con señal medida |
| C6 | Consolidación / sueño | cuando el replay en línea no baste (E7) |

**Regla de admisión:** un componente de referencia entra al MVP solo si (a) su ausencia impide responder la pregunta del MVP, y (b) hay una medición que muestre que la versión simple falla. Ninguna de las cinco cumple hoy (a).

---

## 3. Vista de flujo

```
┌──────────────────────── MUNDO (Godot 4.x) ────────────────────────┐
│ estado real · rutinas · clima · futuro · otros agentes            │
│                          │                                        │
│                 PerceptionService (FOV, oclusión, audición)       │
└──────────────────────────┼────────────────────────────────────────┘
                           │ obs/2  (solo magnitudes sensoriales)
                           ▼
┌──────────────────── CEREBRO (Python, 1 proceso) ──────────────────┐
│ S1 ──▶ S2 ──▶ M1 ──▶ [ contexto ]                                 │
│                        │                                          │
│        ┌───────────────┼────────────────┐                         │
│        ▼               ▼                ▼                         │
│       M2              M3               M4                          │
│        └───────────────┼────────────────┘                         │
│                        ▼                                          │
│                  C1 (presupuesto) ──▶ P1 / C2 / M2 / M3 / M4      │
│                        │                                          │
│                        ▼                                          │
│                  A1 (seguridad) ──▶ act/2                         │
└──────────────────────────┬────────────────────────────────────────┘
                           │
┌──────────────────────────▼────────────────────────────────────────┐
│ EVALUADOR (proceso separado): T1/T2/T3, espía, contrafactuales    │
│ Lee nemo.db (solo lectura) y el log; NUNCA escribe en el cerebro  │
└───────────────────────────────────────────────────────────────────┘
```

El render es un tercer consumidor del estado del mundo y no participa en el bucle cognitivo.

---

## 4. Contrato de percepción `obs/2`

### 4.1 Diseño

```json
{
  "schema": "obs/2",
  "episode": "e7c1",
  "tick": 173450,
  "t_obs": 12.35,
  "self": {
    "pos": [0.0, 0.0],
    "facing": [0.0, 1.0],
    "held_ref": "b31a",
    "energy": 0.72,
    "posture": "stand"
  },
  "visual": [
    {
      "ref": "b31a",
      "rel": [2.0, 0.0],
      "dist": 2.0,
      "bearing": 0.0,
      "size": [0.4, 0.3],
      "color": [0.82, 0.12, 0.10],
      "occ": [[0,1,0],[1,1,1],[0,1,0]],
      "motion": [0.0, 0.0],
      "visible": 0.86,
      "edge_density": 0.31,
      "height": 0.12
    }
  ],
  "auditory": [
    {"src_ref": "d0f2", "text": "esto es una taza", "clarity": 0.80}
  ],
  "ambient": {"light": 0.91, "temp_c": 21.0, "noise_db": 32.0}
}
```

### 4.2 Reglas duras

1. **Sin semántica.** No hay `type`, `name`, `kind`, `affordance`, `label` ni equivalente. El agente debe aprender que dos objetos se comportan igual, no leerlo.
2. **Sin identidad de mundo.** `ref` es un token opaco por episodio, **no** el id del simulador, y se calcula con **un solo** procedimiento en todo el proyecto (F4-14):

   ```
   key_episodio = HKDF(world_seed, info = "obs-ref" || episode_key)
   ref          = trunc_64( HMAC-SHA256(key_episodio, uint32(indice_de_instancia)) )
   ```

   Entran solo `world_seed`, `episode_key` y el índice de enumeración de la instancia. No entran la etiqueta, el estado oculto, la posición, `tick`, `t_obs` ni el id del mundo: dos mundos con la misma `episode_key` y la misma enumeración producen los mismos tokens aunque difieran en todo lo demás, que es lo que exige la prueba de identidad (§4.4). La versión anterior usaba `HMAC(secret_episodio, world_id)`, que dependía de un secreto del mundo y no era reproducible entre pares; convivía además con la variante `HMAC(episode_key, instancia)` de `VIRTUAL_WORLD` §7.1, y dos definiciones del mismo token hacen que la prueba de identidad no signifique nada. Un objeto que sale de FOV y vuelve recibe un `ref` nuevo; `ref` solo vale **dentro del episodio**, y la identidad entre episodios la construye el agente (§4.5).
3. **Sin lista de ocluidos.** La ausencia de un objeto no se comunica. Si el agente recuerda que estaba ahí, es su creencia, no un dato del mundo.
4. **Sin eventos no percibidos.** Un `object_moved` solo se emite si el movimiento ocurrió dentro del cono y sin oclusión, o si se oyó. No hay `from`/`to` de lo que no se ve.
5. **Sin reloj ni clima verdaderos.** `light`, `temp_c` y `noise_db` son magnitudes sensoriales; `t_obs` es **tiempo transcurrido desde el inicio del episodio**, en segundos virtuales, del reloj monótono del puente. No es la hora del mundo, no tiene origen en el día virtual y no se reinicia al reconectar. No se anuncia lluvia ni un evento futuro. El contrato completo está en §4.2.1.
6. **Sin `conf` del simulador.** La confianza es del agente y se mide con ECE.
7. **Texto pre-transcrito.** `auditory.text` llega ya transcrito por el mundo. El MVP prueba **grounding palabra-referente**, no reconocimiento del habla. Se declara en el informe.
8. **`held_ref`** solo aparece si el agente sostiene algo (propiocepción). `energy` es propiocepción; no es el estado interno de nadie más.
9. **`tick`** es **metadato de transporte**, no una magnitud perceptible: el adaptador `S1` lo elimina antes de construir el `PerceptFrame` de 24 dimensiones, de modo que no entra en características, memoria semántica, modelo predictor ni en la puntuación de identidad. Se conserva solo en el sobre del mensaje para validar la secuencia, emparejar la traza y rellenar `obs_tick` de `act/2` (§6). Un agente que lo leyera podría inferir el tiempo transcurrido con precisión de tick; por eso no lo lee.

### 4.2.1 Reloj, metadatos y qué puede inferir el agente (F4-10)

El contrato anterior decía «no se proporciona un reloj verdadero» y a la vez enviaba `tick` y `t_obs` en cada frame, sin decir cuál de los dos era perceptible. Se cierra así:

| Campo | Naturaleza | ¿Llega a la percepción? | ¿Qué permite inferir? |
|---|---|---|---|
| `tick` | contador monótono del mundo, 20 Hz virtuales | **no**: se consume en `S1` y no se copia al `PerceptFrame` | nada; no es accesible al agente |
| `t_obs` | segundos virtuales desde el inicio del episodio | **sí**, como magnitud sensorial declarada | el tiempo transcurrido **dentro del episodio**; no la hora del día, ni el día, ni la estación |
| `episode` | identificador de episodio | **no** | nada |
| `ambient` | luz, temperatura, ruido | sí, magnitudes sensoriales | el agente puede inferir la **fase** del ciclo día/noche desde `light`, que es información sensorial legítima y no un reloj |

**Consecuencias, declaradas.**

1. **El tiempo transcurrido es una señal permitida.** `t_obs` es parte del contrato sensorial y puede usarse (por ejemplo, en la continuidad de §4.5). No se elimina porque un agente biológico también percibe el paso del tiempo.
2. **Las rutinas y los horarios no se regalan.** `t_obs` empieza en 0 en cada episodio y no está alineado con el reloj del mundo; dos episodios distintos con la misma escena pueden tener `t_obs` muy distintos. Para inferir un horario, el agente tendría que acumular `t_obs` entre episodios y correlacionarlo con la luz; eso es inferencia, no lectura.
3. **Prueba de fuga temporal (nueva, E10-T).** Se añaden pares con **desplazamiento temporal**: mismos observables y misma escena, con el episodio empezando en instantes distintos del día virtual (±3 h) y `t_obs` desplazado en consecuencia. El stream debe ser idéntico salvo en `t_obs` y en `light`; si algún otro campo cambia con el instante de inicio, hay fuga por reloj. Un espía entrenado para predecir la hora del mundo desde `t_obs` y `light` debe quedar en el azar (AUC ≤ 0,55, límite superior).
4. **`t_obs` no reinicia la memoria.** Al reanudar, el agente recibe el salto declarado (`VIRTUAL_WORLD` §10) y `t_obs` continúa desde el inicio del episodio, no desde la reconexión.

### 4.3 Vector de 24 características (`PerceptFrame`)

| Índices | Campo | Dims |
|---|---|---:|
| 1–3 | color medio RGB | 3 |
| 4–5 | tamaño aparente (w, h) | 2 |
| 6–7 | posición relativa egocéntrica (dx, dy) | 2 |
| 8 | distancia | 1 |
| 9 | orientación relativa | 1 |
| 10 | fracción visible | 1 |
| 11–12 | vector de movimiento aparente | 2 |
| 13–21 | mapa de ocupación 3×3 | 9 |
| 22 | densidad de bordes | 1 |
| 23 | altura sobre el soporte | 1 |
| 24 | desplazamiento propio desde el último frame | 1 |

Ninguna de las 24 es una categoría. La categoría, si emerge, emerge en M3 como creencia inducida, con procedencia `INF`.

### 4.4 Pruebas de fuga (E10, bloqueantes)

| Prueba | Procedimiento | Criterio |
|---|---|---|
| T-identidad | Pares de mundos que difieren solo en estado oculto, con `episode_key`, enumeración y RNG observables compartidos (`VIRTUAL_WORLD` §7.1) | `sha256(stream_A) == sha256(stream_B)` para todo par |
| T-espía | Tres modelos (logística, árbol de profundidad 4, boosting de 100 árboles) sobre el stream para cada variable oculta; modelo e hiperparámetros elegidos en calibración, AUC juzgado en episodios de prueba no usados para elegir (`VIRTUAL_WORLD` §7.2) | **límite superior del IC 95 % del AUC ≤ 0,55** en el conjunto de prueba, no el valor puntual; se reportan los tres y no se elige el mejor después de ver el resultado |
| T-permutación | Tres pruebas separadas: verdad del evaluador, texto enseñado, ambas (`VIRTUAL_WORLD` §7.3) | P-verdad: exactitud ≤ 1/10 + 0,10; P-texto: la exactitud **debe** caer al azar |

T-identidad es la prueba fuerte: no depende de la capacidad del espía. Un solo par distinto invalida la campaña. Ninguna de las tres pruebas autoriza a escribir que la fuga está «eliminada»: autorizan a afirmar que el diseño **puede detectarla**, con la familia de modelos declarada.

### 4.5 Reidentificación perceptiva (F3-08)

Quitar la identidad estable evita la fuga, pero deja un problema abierto: si un objeto que sale del campo visual vuelve con otro `ref`, ¿cómo sabe el agente que es el mismo? Sin una respuesta, ni la memoria episódica ni las estadísticas de fiabilidad de un NPC pueden funcionar. El diseño completo, con umbrales y reglas de error, está en `docs/design/COGNITIVE_SYSTEMS.md` §2.3. Contrato mínimo:

1. **La clave la genera el agente.** `iid = (n_contador, sha256(F_{0..2})[:16])`, donde `F_{0..2}` son los **tres primeros `PerceptFrame` de 24 dimensiones** de la instancia, cuantizados a tres decimales y serializados en orden fijo. Entran solo magnitudes perceptibles: color, tamaño aparente, posición egocéntrica, distancia, orientación, fracción visible, movimiento, ocupación 3×3, densidad de bordes y altura. **No entran** `ref`, `tick`, `t_obs`, `episode`, `episode_key`, el id del mundo ni la etiqueta; así el mismo objeto en dos corridas produce hashes comparables pero nunca una clave estable de mundo. El mundo no conoce `iid` y no puede condicionar nada a ella.
2. **La asociación es una hipótesis con puntuación.** `match_conf ∈ [0,1]` se calcula con un modelo declarado (apariencia + continuidad espaciotemporal + firma de comportamiento), no con una probabilidad calibrada. Por debajo de `θ_open = 0,45` se abre una instancia nueva; por encima de `θ_match = 0,75` se asocia; en la banda intermedia la instancia queda `ID_UNCERTAIN`. **0,45 y 0,75 son estimaciones de diseño, no umbrales calibrados**: no se presentan como validados hasta que E5/E8 midan `id_error_rate` con ellos, y su sensibilidad se reporta (0,35/0,65 y 0,55/0,85) sin cambiar el principal después de ver los datos.
3. **Consecuencia epistémica de la duda.** Una creencia derivada de una asociación `ID_UNCERTAIN` se registra con procedencia `INF` y `κ = 0,2`, nunca como `OBS`, y no sostiene acciones irreversibles hasta que otra observación la confirme.
4. **Sin fusión silenciosa.** Dos instancias que resultan ser la misma persona se fusionan con registro explícito (`n_merges`, recálculo de los contadores Beta con penalización); una fusión equivocada se deshace con `n_splits` y las estadísticas vuelven al prior, no se reparten a ciegas.
5. **Los `ref` no se guardan como clave.** Pueden quedar en el payload de un evento como atributo de la observación, pero ninguna consulta, índice ni creencia los usa como identidad entre episodios.

---

### 4.6 Canal del evaluador `probe/1`

El evaluador no comparte proceso ni socket con el cerebro. Lee `nemo.db` en solo lectura y emite estímulos de prueba a través de un fichero de guion que el mundo consume. Las etiquetas de T1 y las respuestas de T2 viven solo en el proceso evaluador. El cerebro nunca recibe una etiqueta, ni como recompensa, ni como corrección.

---

## 5. Metabolismo computacional (C1)

### 5.1 Qué se mide

Cada operación ejecutada registra:

| Campo | Instrumento | Uso |
|---|---|---|
| `cpu_ns` | `time.process_time_ns()` alrededor del bloque | métrica primaria de coste |
| `wall_ns` | `time.perf_counter_ns()` | latencia percibida |
| `rss_before/after` | `psutil.Process().memory_info().rss` | control de techo, no objetivo |
| `db_bytes_delta` | `PRAGMA page_count × page_size` | coste de escritura |
| `n_candidates` | contador del planificador | estimador |

`MU` ≡ 1 ms de CPU en la máquina de referencia (4 núcleos, 8 GB, sin GPU), calibrada al inicio de cada campaña con un microbenchmark fijo. Si la calibración deriva > 20 %, la campaña se invalida y se repite.

### 5.2 Estimación previa

`ĉ_i = β₀ + β₁·n_candidatos + β₂·len(contexto) + β₃·tipo_operación`, ajustada con los últimos 200 registros por mínimos cuadrados. Se usa el **percentil 80** del intervalo de predicción, no la media, para no agotar el presupuesto por subestimación.

Error de estimación tolerado: si `cpu_real / ĉ > 1,4` en más del 10 % de las operaciones de una ventana, C1 entra en modo conservador (usa el percentil 95 durante 100 ciclos) y lo registra.

### 5.3 Dos presupuestos independientes

La versión anterior usaba «120 ms» como presupuesto de CPU y como objetivo de latencia al mismo tiempo. **No son la misma magnitud** y no se pueden presentar como equivalentes. Se separan:

| Presupuesto | Magnitud | Instrumento | Límite | Enforce |
|---|---|---|---|---|
| `B_cpu` | CPU acumulada por el ciclo cognitivo | `time.process_time_ns` | media móvil (100 ciclos) ≤ **40 ms**; p95 de CPU ≤ **60 ms** | el planificador deja de financiar operaciones al llegar a `B_cpu` |
| `B_wall` | tiempo de pared `obs/2 → act/2` | `time.perf_counter_ns` | p95 ≤ **120 ms**; p99 ≤ **250 ms** | plazo del ciclo: se emite la mejor acción disponible y se registra `timeout` |
| `B_mant` | CPU de mantenimiento: entrenamiento del predictor y consolidación | `time.process_time_ns` por ventana | sin techo por ciclo; **se contabiliza en el total** | la ventana se aplaza si no hay hueco; nunca se recorta el ciclo |

`B_cpu = 40 ms` es 2× la suma de las cotas superiores de las ocho operaciones (≈ 20 ms), con margen para encoder, planificación y sobrecarga. `B_wall` es mayor porque incluye espera de E/S, checkpoints WAL y contención del sistema; ninguno de los dos se deriva del otro.

Ningún presupuesto se repone con tiempo virtual: `B_cpu` se repone con el ciclo siguiente. Un ciclo barato no «ahorra» para el siguiente, para evitar ráfagas.

**Dónde se entrena (F3-13).** El lote de 64 transiciones cada 200 ciclos no cabe en `B_cpu` ni en `B_wall` de un ciclo: cuesta 1–3 s. Por tanto se ejecuta en una **ventana de mantenimiento**, con tres reglas:

1. **Cuándo.** Solo entre ciclos, cuando la cola de observaciones está vacía o en una frontera de episodio. Si no hay hueco, la ventana se aplaza y el lote se acumula; nunca se interrumpe un ciclo abierto.
2. **Cómo se contabiliza.** `cpu_total = cpu_ciclos + cpu_entrenamiento + cpu_consolidación`; la métrica de eficiencia es el **coste amortizado por decisión** `cpu_total / n_decisiones`, que se reporta junto a la CPU de ciclo, nunca en su lugar. Excluir el aprendizaje del consumo total sería contabilizar solo la inferencia.
3. **Efecto esperado.** 1–3 s por lote sobre 200 ciclos son 5–15 ms por ciclo amortizados: entre el 12 % y el 37 % del presupuesto medio de 40 ms. Se declara como coste real, no como «gratuito», y E9 debe medirlo.

Presupuesto de sueño/consolidación: separado, en CPU-s por hora virtual, nunca como fracción del tiempo real (§`COGNITIVE_SYSTEMS` 8.1).

### 5.4 Asignación exacta

`n ≤ 12` operaciones candidatas ⇒ 4.096 subconjuntos. Enumeración con poda:

```
PROCEDIMIENTO asignar(ops, B_cpu, R_max):
  esenciales ← {o ∈ ops : o.es_esencial}
  si costo(esenciales) > B_cpu:            # no cabe ni el suelo
      devolver degradar_esenciales(esenciales, B_cpu)   # orden fijo, registra deficit
  resto ← ops \ esenciales
  A ← {S : S ⊆ resto  y  S es cerrado bajo prerequisitos}   # conjuntos admisibles
  mejor ← ∅ ; mejor_valor ← -∞ ; mejor_costo ← +∞          # inicializados antes de comparar
  para cada S ∈ A:                        # recorre los admisibles, |A| ≤ 2^|resto| ≤ 4.096
      c ← costo(esenciales ∪ S)
      si c > B_cpu: continuar
      si rss_proyectado(esenciales ∪ S) > R_max: continuar
      v ← Σ_{i ∈ esenciales ∪ S} u_i
      si v > mejor_valor  o  (v = mejor_valor  y  c < mejor_costo):
          mejor ← S ; mejor_valor ← v ; mejor_costo ← c
  devolver esenciales ∪ mejor
```

**Qué se corrigió (F4-16).** El pseudocódigo anterior escribía `para cada S ⊆ admisibles`, que enumera los subconjuntos **del conjunto de conjuntos** —no los conjuntos admisibles—, y comparaba con `mejor_costo` antes de darle valor, de modo que la primera solución del empate lexicográfico se comparaba contra basura (o fallaba, según el lenguaje). Ahora el bucle recorre `S ∈ A`, donde `A` es el conjunto de subconjuntos cerrados bajo prerequisitos, y `mejor_valor`/`mejor_costo` se inicializan antes del bucle.

**Sobre las 4.096 combinaciones.** `|resto| ≤ 12`, de modo que `|A| ≤ 2^12 = 4.096` conjuntos admisibles; la poda por prerequisitos reduce ese número. Cada evaluación cuesta `O(|ops|)`, así que la cota superior de trabajo es `4.096 × 12 ≈ 4,9 × 10⁴` sumas y comparaciones elementales, no 4.096 operaciones completas de planificación. La estimación < 0,5 ms por ciclo con n = 12 es una proyección [EST] y se mide en E9; si no se cumple, el presupuesto de §5.3 es el que se recalibra, no el algoritmo el que se declara barato. No se usa greedy: con n ≤ 12 la solución exacta es más simple de auditar y no requiere justificar un ratio `u/c`.

**Dependencias.** Una operación solo puede financiarse si sus prerequisitos también lo están (`PREDICT` requiere el contexto de `S2`; `BELIEF_QUERY` requiere `RECALL` si la creencia no está en memoria de trabajo; `EXPERIMENT` requiere `ASK` o una acción física). El knapsack enumera solo subconjuntos cerrados bajo prerequisitos, de modo que nunca se paga una operación huérfana.

**Costes no aditivos.** `costo(conjunto)` no es exactamente `Σ c_i`: dos recuperaciones comparten el mismo cursor SQLite y una predicción puede reutilizar el encoder del ciclo. El planificador usa la suma como **cota superior** y aplica la guarda de §5.2 (si `real/ĉ > 1,4` en más del 10 % de las operaciones, modo conservador). El error de la hipótesis de aditividad se reporta en E9; si supera el 20 %, el presupuesto se recalcula con la tabla de pares medida.

**Si el suelo esencial no cabe.** Se degrada en un orden fijo declarado (`PERCEIVE` → `WRITE_EPISODE` → `PREDICT` → resto), se registra `budget_deficit` con el déficit en ms y se emite la acción segura. Es un fallo de calibración del presupuesto, no una decisión económica: se reporta y se recorta alcance.

### 5.5 Utilidad

`u_i = rel_i · [w₁·V_tarea + w₂·VoI + w₃·LP]`, con `w = (0,5; 0,3; 0,2)`. Los pesos se fijan antes de la campaña y se reporta su análisis de sensibilidad.

**El coste no aparece en la utilidad.** La versión anterior usaba `u_i = … − λ·c_i`, es decir, penalizaba el coste en la función objetivo *y* lo imponía como restricción en el knapsack. Era una doble penalización: el mismo milisegundo se restaba del valor y además impedía seleccionar el conjunto. Y `λ` no tenía escala definida, de modo que cualquier resultado dependía de un número elegido a mano.

Regla corregida: **el coste es una restricción, no una penalización.** El knapsack maximiza valor sujeto a `costo ≤ B_cpu` y `RSS ≤ R_max`; los empates se rompen por menor coste (lexicográfico, no suma ponderada). Así no hay `λ` que calibrar y la frontera coste–valor se explora con las curvas de E4, no dentro de la utilidad.

**No se convierte RAM en utilidad.** La RAM es restricción de factibilidad.

### 5.6 Recompensa del bandit y atribución

El problema: una operación como `RECALL` no produce recompensa inmediata; su valor aparece cuando mejora una predicción o una decisión posterior.

Solución: **atribución contrafactual offline**.

1. En el ciclo `t`, para cada operación ejecutada `o_i`, se registra su salida `y_i` (vecinos recuperados, distribución predicha, etc.).
2. Cuando llega el resultado a horizonte `H = 5` eventos, se recalcula la pérdida `L` del predictor/decisor **con** y **sin** `y_i`, sobre el mismo flujo registrado.
3. `ΔL_i = L_sin − L_con`. Si `ΔL_i > 0`, la operación ayudó.
4. `R_i = (ΔL_i / L_ref) / max(ĉ_i, ε)`, es decir, **reducción de pérdida por milisegundo de CPU**. Es una razón medida, no una resta con peso arbitrario; su unidad es «pérdida relativa por ms» y se reporta como tal. Si `ΔL_i ≤ 0`, la recompensa es negativa y la operación pierde prioridad.
5. Las recompensas se encolan y se aplican con descuento `γ^d` cuando maduran.

**Operaciones sin recompensa observable.** Las operaciones con efecto en el mundo (`ASK`, `EXPERIMENT`, `WRITE_EPISODE`) no se pueden re-ejecutar sobre un flujo grabado sin alterar el mundo. Para ellas no hay `ΔL_i` y el bandit usa la media de su contexto con intervalo, más la exploración forzada de §5.7. Se declara como sesgo: el valor de esas operaciones se estima con menos información que el de las operaciones internas.

**El oráculo retrospectivo no es una prueba causal.** `D` elige, para cada ciclo y con la pérdida ya observada, el mejor subconjunto de operaciones; es una **cota superior** del valor alcanzable con información perfecta sobre ese mismo flujo. No demuestra que una operación causara la mejora, porque no hay contrafactual ejecutado: la pérdida «sin `y_i`» se recalcula sobre un flujo que ya fue influido por `y_i`. La afirmación causal del proyecto descansa en la comparación aleatorizada entre brazos A/B/C, no en `D`. Si `D` no supera a `B`, el problema no ofrece señal explotable y H2 se declara **no testable en este mundo**.

### 5.7 Evitar los dos fallos clásicos

| Fallo | Mecanismo |
|---|---|
| Aprender a no hacer nada | Suelo de servicio: esenciales siempre financiadas. Además, la métrica de decisión es capacidad a latencia igualada; ahorrar sin capacidad no puntúa. |
| Gastar todo en lo inútil | Presupuesto por ciclo no acumulativo + coste como restricción + comparación con oráculo retrospectivo declarado como cota superior. |
| Inanición de una operación | Cota `K = 20`: si una operación con valor estimado positivo lleva 20 ciclos sin financiarse, se ejecuta una vez. |
| Recompensas retrasadas | Cola con horizonte `H` y descuento; las operaciones sin resultado maduro no se actualizan. |
| Estimaciones malas | Percentil 80; modo conservador si el ratio real/estimado > 1,4. |

### 5.8 Comparación obligatoria (E4)

| Brazo | Descripción |
|---|---|
| A | Ejecutar todas las operaciones |
| B | Presupuesto fijo con prioridad estática (regla escrita a mano) |
| C | Asignación adaptativa (C1) |
| D | Oráculo retrospectivo: mejor subconjunto con retrospectiva, cota superior |

**Cuatro magnitudes, ninguna convertida en otra (F3-01).** La versión anterior comparaba capacidad «a p95 igualado» sin exigir que la CPU no empeorara: un brazo podía gastar más CPU por decisión y ser declarado exitoso. La igualación de latencia se consigue con un **plazo común** (§5.3), no con una conversión de unidades, y no autoriza a consumir más CPU.

| Magnitud | Instrumento | Estadístico | Unidad |
|---|---|---|---|
| Capacidad | batería T1–T3 | puntuación al final del horizonte | puntos (0–100) |
| CPU por decisión | `process_time_ns` | media y p95; **amortizado** = (CPU ciclos + entrenamiento + consolidación) / nº de decisiones | ms/decisión |
| Latencia de pared | `perf_counter_ns` | p95 y p99 | ms |
| RSS | `psutil` | pico | MB |

**Comparador (F4-06).** El contraste que decide es **C frente a B** (presupuesto fijo): es la política que H2 afirma superar. **A** se reporta como comprobación secundaria pre-registrada, con su IC, y no decide; **D** no se compara. La exigencia anterior de «cumplir frente a A y frente a B» convertía una hipótesis de eficiencia en dos pruebas con el mismo α y no decía cuál manda.

**Puertas** (deben cumplirse las dos, y se juzgan por las cotas de su IC del 95 % —el nivel que corresponde al 2,5 % por ruta—, no por las medias):

- **G1 latencia.** `p95_C ≤ 120 ms` y `p99_C ≤ 250 ms`, y además `p95_C ≤ p95_B + 10 ms` (margen de no inferioridad pre-registrado).
- **G2 memoria.** `RSS_C ≤ 700 MB` y `RSS_C ≤ RSS_B + 10 %`.

**Superioridad** (una de las dos, con G1 y G2 ya cumplidas):

- **S1 capacidad.** `capacidad_C ≥ capacidad_B + 10 puntos` **y** `CPU_C ≤ CPU_B + 5 %`.
- **S2 CPU.** `CPU_C ≤ 0,75 · CPU_B` **y** `capacidad_C ≥ capacidad_B − 5 puntos`.

Éxito de C = G1 ∧ G2 ∧ (S1 ∨ S2) frente a **B**, con las cuatro magnitudes reportadas en la misma tabla y con A en tabla aparte. Frente a D no se exige ganar: D es una cota superior con información perfecta sobre el mismo flujo, no una prueba causal. Si D no supera a B, el problema no tiene señal explotable y H2 se declara no testable en este mundo.

**Multiplicidad (F4-07).** S1 y S2 son dos rutas de éxito: con las dos al mismo α, el error de la unión se duplica. Se reparte α/2 = 0,025 por ruta, que es el nivel de un IC bilateral del 95 % usado unilateralmente; dentro de cada ruta la conjunción es un IUT y no se reparte más. La tabla completa de contrastes, márgenes y cotas está en `HYPOTHESIS_MATRIX` §5.10.

**Granularidad del margen (F4-02, corregida).** Se retira «cinco puntos son un ítem de 20»: con `S = 100·(4T1+5T2+4T3)/13`, un ítem de T2 mueve 1,28 puntos y uno de T3, 0,62, así que 5 puntos valen entre 4 y 8 ítems según la tarea, y 10 puntos entre 8 y 16. Los márgenes del 5 %, 10 %, 10 ms y 700 MB se fijan antes de la campaña y no se renegocian tras ver los datos.

---

## 6. Ciclo cognitivo

Disparadores: evento percibido, fin de acción, deuda de consolidación, hambre/sueño. Sin disparador, el proceso duerme (`select` con timeout, CPU ≈ 0).

**Cadencia y cola (F3-14).** El ciclo se ejecuta como máximo una vez cada `125 ms` reales (≈ 8 ciclos/s, la capacidad del presupuesto de pared) y solo si hay un disparador. Las observaciones que llegan mientras el ciclo está ocupado se **fusionan** con la pendiente (por entidad, la última sustituye a la anterior; los eventos auditivos y de acción se agregan). La cola tiene profundidad 1 con fusión; las pérdidas se cuentan en `obs_frames_lost` y el porcentaje se calcula sobre `obs_frames_generated`, nunca sobre los ticks del mundo (`VIRTUAL_WORLD` §2.1.1). Las coalescencias intencionadas se cuentan aparte y no son pérdidas. A 60×, un ciclo cubre como mucho 7,5 s virtuales; el mundo sigue a 20 Hz y el personaje ejecuta la acción en curso. Esto impide que el ciclo cognitivo se convierta en un bucle de 20 Hz virtuales ejecutado a 60× (1.200 ciclos por segundo real).

```
PROCEDIMIENTO ciclo(trigger, obs):
  1. pf ← S1.validar_y_proyectar(obs)          # rechaza obs/2 mal formado
  2. ctx ← S2.seleccionar(pf, M1, k_ent=7, k_cre=3)
  3. ops ← C1.proponer(ctx)                    # ≤ 12, con ĉ_i
  4. plan ← C1.asignar(ops, B_cpu=40 ms, R_max=700 MB)
  5. para op ∈ plan (orden: esenciales, luego u/ĉ):
        y ← ejecutar(op)                       # RECALL/PREDICT/ASK/EXPERIMENT
        registrar(op, cpu_ns, wall_ns, rss)
        si cpu_acum > B: romper
  6. si trigger == evento_nuevo: M2.abrir_o_extender(pf)
  7. acción ← politica.decidir(ctx, resultados)  # reflejo → recuperación
  8. A1.validar(acción)                          # lista blanca, precondiciones
  9. emitir act/2 ; registrar traza
 10. C1.encolar_recompensas(plan, t)
```

Reglas:

- **Latencia máxima:** si el ciclo supera `B_wall` (p95 ≤ 120 ms; p99 ≤ 250 ms), se emite la mejor acción disponible y se registra `timeout`. No se bloquea el mundo. `B_cpu` se comprueba por separado con `process_time_ns`; un ciclo puede agotar `B_cpu` sin agotar `B_wall` y viceversa.
- **Acción obsoleta (F4-10):** `act/2` viaja con `decision_id`, `obs_tick` y `valid_until_tick` (`VIRTUAL_WORLD` §8). Pasado el plazo, el mundo responde `EXPIRED`; dentro del plazo revalida precondiciones sobre el estado actual y puede responder `PRECONDITION_FAILED`. Cualquiera de los dos se registra con su motivo y se reporta su tasa; ninguno se aplica degradado. El rechazo **no** se usa como señal de aprendizaje de la habilidad por defecto: un `EXPIRED` es un fallo de latencia del ciclo (E9), no una acción mal elegida.
- **Sin acción segura:** si A1 no valida nada, se emite `wait` y se registra; no se improvisa.

---

## 7. Persistencia

`nemo.db` (SQLite, WAL):

```
episodes(id, t0, t1, place_ref, participants, valence, salience,
         gist, schema_id, content_hash, state, archive_ref, archive_sha256,
         purge_hash, bytes_hot, bytes_cold, hash_verifiable, event_counts,
         created_at)
events(id, episode_id, t, kind, payload, payload_z, payload_sha256, surprise,
       detail_level)                      -- payload XOR payload_z; ambos NULL si ARCHIVED/PURGED
episode_lifecycle(episode_id, from_state, to_state, at, reason,
                  content_hash_before, content_hash_after, archive_sha256,
                  bytes_moved, actor)
archive_manifest(archive_ref, path, bytes, sha256, created_at, verified_at)
beliefs(id, s, p, o, value, a, r, conf, prov, t_created, t_last, status)
                                         -- ACTIVE|DISPUTED|RETIRED
belief_sources(belief_id, kind, ref, source_lost)
contradictions(id, b1, b2, t, resolved)
skills(id, name, pre, post, stats, origin, frozen)
agents(iid, first_seen, trust_a, trust_b, match_conf, n_merges, n_splits, status)
                                         -- iid = identidad interna del agente (§4.5)
instances(iid, kind_inducido, fingerprint, last_seen_t, last_seen_place_ref,
          last_seen_pose, match_conf, status, merged_into)   -- MISSING|ID_UNCERTAIN|ACTIVE
budget_log(t, op, cpu_ns, wall_ns, rss, cost_est, utility, reward, deficit)
trace(id, tick, trigger, plan, spent, decision, outcome)
schema_version(v)
```

Este esquema es el único válido; la semántica de cada estado, el orden obligatorio de las transiciones y qué hash se compara con cuál están en `docs/design/COGNITIVE_SYSTEMS.md` §3.2.1. `episodes.state` guarda la residencia actual y `episode_lifecycle` guarda el historial: el contenido de la fila no se reescribe por cambiar de estado. `agents` se indexa por `iid` generado por el agente, nunca por el id del mundo ni por un `ref`.

- Escritura transaccional por ciclo; `PRAGMA wal_checkpoint(TRUNCATE)` cada 200 episodios o 60 s virtuales.
- El mundo guarda su estado por separado; el cerebro guarda su tick de referencia.
- `PRAGMA integrity_check` al inicio; backup diario.
**Append-only, definido una sola vez (F4-12).** Decir que `episodes` «es append-only y nunca se reescribe una fila» era falso en cuanto la propia tabla tiene `state`, `archive_ref` y `gist`, que cambian. La definición vigente, idéntica en `COGNITIVE_SYSTEMS` §3.2:

1. **El contenido lógico y su hash son inmutables.** `content_hash`, `created_at` y los datos del episodio original no cambian nunca.
2. **Los metadatos de residencia sí cambian.** `state`, `archive_ref`, `archive_sha256`, `purge_hash`, `bytes_hot`, `bytes_cold`, `hash_verifiable`, `gist` y `schema_id` son residencia, no contenido.
3. **El historial de transiciones es append-only.** Cada cambio deja una fila en `episode_lifecycle` con fecha, motivo, hashes y bytes movidos; esa tabla nunca se actualiza ni se borra.
4. Ninguna otra escritura toca `episodes`: no hay `UPDATE` fuera de las transiciones de §3.2.1 de `COGNITIVE_SYSTEMS` ni `DELETE` salvo el de los eventos en `PURGED`.

**Física de SQLite (F4-12).** Que un `UPDATE` deje libre una página **no** reduce el archivo: con `auto_vacuum = NONE` (el valor por defecto) las páginas liberadas quedan en la lista libre y solo se reutilizan. La afirmación anterior de que la compactación «libera bytes» medidas con `page_count` no era suficiente para probar que `nemo.db` se hace más pequeño.

- **Política elegida:** `PRAGMA auto_vacuum = INCREMENTAL` **antes de crear las tablas** (es la única forma: cambiarlo después exige `VACUUM` completo), y `PRAGMA incremental_vacuum(N)` tras cada transición de residencia, en la ventana de mantenimiento.
- **Regla de lectura:** un archivo que no baja tras `incremental_vacuum` no es un fallo de la política; significa que no había páginas libres al final del archivo. Se reporta, no se fuerza un `VACUUM` completo en mitad de una corrida.
- **Qué se mide, por separado** (en cada checkpoint): bytes vivos del contenido, `page_count × page_size`, `freelist_count`, tamaño de `nemo.db`, de `nemo.db-wal` y de `nemo.db-shm`, y el tamaño del archivo frío cuando exista. `page_count` sin `freelist_count` no dice cuánto se puede recuperar, y ninguna de las dos dice cuánto ocupa el archivo.
- **Si el propietario prefiere no cambiar `auto_vacuum`** (`CLOSURE_REPORT` §11.18), el diseño sigue siendo válido con el espacio **reutilizable, no devuelto**, y en ese caso los techos se expresan sobre `page_count × page_size` y se declara que el archivo no se reduce.

---

## 8. Modos de fallo

| Fallo | Detección | Respuesta |
|---|---|---|
| Mundo no responde | timeout 500 ms | reintentar 3×; modo offline (solo consolidación) |
| `obs/2` inválido | validación de esquema | descartar, registrar, no inventar |
| Acción rechazada | respuesta del mundo | degradar confianza de la habilidad; no repetir 2× |
| Ciclo > `B_wall` (p95 120 ms) | `perf_counter_ns` | emitir mejor acción, marcar `timeout`, subir `ĉ` |
| CPU del ciclo > `B_cpu` (40 ms) | `process_time_ns` | dejar de financiar operaciones, registrar `cpu_exhausted` |
| Presupuesto agotado | `B_t < mínimo` | solo reflejos |
| Base corrupta | `integrity_check` | restaurar backup |
| Deriva de calibración | ratio > 1,4 | modo conservador, registrar |
| Bucle de acción | 5× misma acción y estado | forzar `wait` o `ASK`; registrar |

**Seguridad:** el sistema no modifica su código, no altera la lista blanca, no cambia objetivos ni borra trazas.

---

## 9. Alternativas consideradas y rechazadas

| Alternativa | Por qué se rechaza |
|---|---|
| Pizarra global con difusión (GWT/LIDA) | sin evidencia de ventaja medible; el límite de atención se conserva como `k` |
| Ensemble en el MVP | 4× coste; la fuente de calibración evaluó 5 y 15 miembros, no 3–4; se prueba en E11 |
| Embeddings 64-d | 48 tipos y FTS5 disponible; coste sin beneficio demostrado |
| Autoencoder de novedad | con 5.000 perceptos, la distancia al vecino más cercano es suficiente |
| Knapsack greedy | la solución exacta con n ≤ 12 es más simple y más barata de auditar |
| Convertir MB en error | no existe tasa defendible; se usan restricciones separadas |
| Presupuesto acumulativo | incentiva ráfagas y hace el coste dependiente de la historia |
| Sueño como fracción del tiempo real | incompatible con aceleraciones de 60×–600× |
| Métricas de «naturalidad» | no falsables |

---

## 10. Trazabilidad

Cada ciclo emite `trace` con: disparador, operaciones propuestas, `ĉ` y coste real, plan elegido, creencias consultadas, decisión, resultado y recompensa encolada. La pregunta «¿por qué hizo eso?» se responde leyendo la traza, no interpretando pesos.

---

## 11. Presupuesto de recursos del MVP

Detalle y cálculo en `docs/design/RESOURCE_BUDGET.md`. Resumen:

| Recurso | Límite MVP | Nota |
|---|---|---|
| Parámetros neuronales | 10.499 [CALC]: predictor 7.731 + encoder 2.768 | techo declarado 30 k, no 300 k |
| RAM pico (RSS) | ≤ 700 MB | dominada por el runtime, no por el modelo |
| CPU media | ≤ 35 % de un núcleo | a 60× |
| CPU por ciclo | media ≤ 40 ms; p95 ≤ 60 ms | presupuesto `B_cpu` |
| Latencia p95 de pared | ≤ 120 ms (p99 ≤ 250 ms) | presupuesto `B_wall` |
| `nemo.db` tras 10 h | ≤ 40 MB | proyección, se mide en E9 |
