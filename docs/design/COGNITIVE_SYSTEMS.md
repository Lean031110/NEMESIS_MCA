# Sistemas cognitivos

**NÉMESIS MCA — D3** · Versión 1.0 (corregida) · 2026-11-27
Complementa `docs/design/ARCHITECTURE.md`. Aquí se define **cómo aprende** cada mecanismo, con qué regla y con qué criterio de parada. Valores **[EST]** = estimación inicial a calibrar; **[CALC]** = cálculo exacto.

---

## 1. Qué es neuronal y qué no

| Función | Sustrato | Justificación |
|---|---|---|
| Codificar perceptos | MLP 24→48→32 | atributos continuos y ruidosos |
| Predecir | GRU-32 (1 modelo en MVP) | dinámica temporal con estado |
| Detectar novedad | distancia al vecino más cercano en el índice | con 5.000 perceptos no hace falta una red |
| Enrutar / asignar | enumeración exacta + UCB tabular | interpretable, sin gradientes |
| Recordar | SQL + FTS5 | exactitud, auditoría |
| Razonar | reglas + tabla de creencias | trazabilidad |
| Decidir el gasto | C1 | contabilidad explícita |

**Regla de disciplina:** añadir una red a una función determinista exige una medición que muestre que la versión simple falla. Sin medición, se rechaza en revisión.

---

## 2. Percepción y creencia

### 2.1 De `obs/2` a creencia

S1 no interpreta: valida y proyecta. La interpretación ocurre en M3, donde una regularidad observada se convierte en creencia con procedencia `INF`.

```
creencia = (sujeto, predicado, objeto, valor,
            confianza ∈ [0,1], procedencia,
            fuentes[], t_creado, t_último, apoyos, refutaciones, estado)
```

Procedencias y peso probatorio:

| Código | Significado | Peso `w` |
|---|---|---:|
| `OBS` | percibido directamente | 1,0 |
| `TOLD` | dicho por un agente | `trust` del agente ∈ [0,1] |
| `INF` | inducido por regularidad o por P1 | 0,5 |
| `HYP` | hipótesis de curiosidad o contrafactual | 0,2 |
| `CONTRA` | registro de conflicto, no creencia de mundo | −0,5 |

Confianza como log-odds con decaimiento:

`logit(conf) = logit(conf₀) + Σ_f w_f · 1[fuente f apoya] − Σ_f w_f · 1[fuente f refuta]`
`conf ← σ(logit)`, con `conf₀ = 0,5`.

Decaimiento temporal solo para `TOLD` e `INF`: `w(t) = w · exp(−Δt / τ)`, `τ = 30 días virtuales` **[EST]**. `OBS` no decae; se refuta, no se olvida por tiempo.

**Regla de acción:** ninguna `HYP` puede sostener una acción que cambie el mundo; solo una acción de comprobación. `DISPUTED` no sostiene acciones irreversibles.

### 2.2 Contradicciones

Si dos creencias con el mismo `(sujeto, predicado)` tienen valores incompatibles:

1. Se crea una fila en `contradictions` con ambas fuentes.
2. Ambas confianzas se reducen: `conf ← conf · (1 − κ)`, `κ = 0,2` **[EST]**.
3. Estado `DISPUTED`.
4. C2 recibe una propuesta `VERIFICAR` de prioridad alta.
5. Se resuelve solo con `OBS` directa o con dos `TOLD` independientes concordantes. Si no se resuelve en `n = 5` intentos, permanece `DISPUTED` y el agente verbaliza la duda; no actúa sobre ese predicado.

Nunca se borra una creencia `OBS`: se marca `RETIRED` con su historial.

---

## 3. Memoria

### 3.1 Niveles en el MVP

| Nivel | Retención | Contenido | Salida |
|---|---|---|---|
| Trabajo (M1) | 10–60 s | ≤ 7 entidades + ≤ 3 creencias | decaimiento |
| Episódica (M2) | años (con residencia variable) | episodios append-only | índice + FTS5 |
| Semántica (M3) | años | creencias con procedencia | consulta |
| Habilidades (M4) | años | 8 programas con precondiciones | invocación |
| Social (M5) | — | **no existe como nivel en el MVP**: un escalar Beta por agente dentro de `agents` | consulta |

**Por qué tres y no seis:** los niveles «sensorial» y «social» de la v0.1 no tenían contenido propio en el MVP; el sensorial es un buffer del adaptador y lo social es una tabla de dos columnas. Añadir niveles sin contenido separable solo complica el esquema.

### 3.2 Ciclo de vida del episodio (resuelve AUD-13)

Estados, en orden, sin retorno salvo `ARCHIVED → GIST` por relectura:

| Estado | Qué se guarda | Qué se pierde | Disparador |
|---|---|---|---|
| `RAW` | cabecera + eventos completos | nada | creación |
| `GIST` | resumen + referencias a eventos | detalle literal de eventos triviales | consolidación |
| `SCHEMA_REF` | referencia al esquema que lo explica | resumen propio | esquema con soporte ≥ 5 |
| `ARCHIVED` | payload movido a fichero frío | acceso rápido | saliencia < θ y sin acceso en `T` |
| `PURGED` | hash + agregados | payload | política de retención |

Invariantes:

- La fila de `episodes` **nunca se reescribe**; el estado vive en `episode_lifecycle`.
- `content_hash` se calcula al crear y se conserva en todos los estados: se puede auditar qué se perdió.
- `PURGED` no borra la creencia `OBS` que el episodio sostenía; borra el detalle.
- Cada transición registra `at`, `reason` y `hash_before/hash_after`.

Así, «inmutable» se refiere al contenido original y «olvido» a la residencia. No hay contradicción.

### 3.3 Recuperación

Sin embeddings en el MVP:

`R(m|q) = 1,0·sim_norm(q,m) + 0,3·exp(−Δt/τ) + 0,5·importancia(m) − 0,1·penalización_residencia(m)`

- `sim_norm`: BM25 de FTS5 normalizado por rango a [0,1] sobre los candidatos (no comparable entre consultas).
- `importancia = saliencia · log(1 + apoyos − refutaciones)`.
- `penalización_residencia`: 0 en `GIST`, 0,5 en `ARCHIVED`.

Dos etapas: (1) filtro por índice SQL (`place_ref`, `t0`, participantes); (2) re-ranking sobre ≤ 50 candidatos. Nunca se recorre la tabla completa.

Consultas dominantes:

1. «¿Qué pasó aquí / con quién?» → `episodes` por lugar y participantes, ventana temporal.
2. «¿Qué sé de X?» → `beliefs` por sujeto, ordenadas por confianza.

Una consulta nueva que no se exprese así exige discusión antes de añadir índice.

Coste proyectado [EST]: consulta indexada p50 1 ms, p95 10 ms a 50.000 episodios; se mide en E9. Proyección completa en `RESOURCE_BUDGET.md` §5.

### 3.4 Consolidación

Se ejecuta al dormir (noche virtual) o cuando la deuda supera `D_max` episodios. Opera sobre eventos estructurados; **no renderiza**.

| Fase | Operación | Presupuesto |
|---|---|---|
| S1 | Replay priorizado → actualizar P1 | 60 % |
| S2 | Minar co-ocurrencias → candidatos a esquema | 15 % |
| S3 | Resolver contradicciones con evidencia acumulada | 10 % |
| S4 | Contrafactuales en P1 (solo referencia) | 10 % |
| S5 | Poda de habilidades deprecadas | 5 % |

Replay priorizado: `p(m) ∝ sorpresa^a · recencia^b · necesidad^c`, con `a=1, b=1, c=1,5` **[EST]**, ablación en E11.

Esquema por MDL: se promueve un patrón si

`ΔL = L(D | M) − L(D | M + concepto) > τ`, `τ = 0,05·L(D|M)` **[EST]**

y el patrón tiene soporte ≥ 5 y confianza ≥ 0,7. Frecuencia sin compresión no crea concepto.

**Detección de explotación del modelo:** antes de aceptar una conclusión de sueño, la predicción usada debe tener error reciente en el percentil < 90 sobre validación. Si no, se marca `HYP-DÉBIL` y no influye en la política (lección de SRC-0002).

---

## 4. Curiosidad (C2)

### 4.1 Definiciones (resuelve AUD-16)

Celdas `z = (tipo_inducido, acción, lugar)`. `tipo_inducido` es un clúster de perceptos, no una etiqueta del mundo.

- `e_z(t)`: **pérdida media** (entropía cruzada en nats) del predictor en la celda `z` durante la ventana `t`. Es error, no acierto.
- `LP(z) = (1/w)·Σ_{j=1..w} e_z(t−j) − e_z(t)`, con `w = 10` visitas **[EST]**. `LP > 0` ⇒ el error bajó ⇒ hubo aprendizaje.
- `LP_rel = LP / max(e_z(t), ε)`, para que celdas con error grande no dominen.
- Contracción por muestra: `LP̂ = (n_z / (n_z + κ))·LP_rel`, `κ = 5`, para no perseguir mejoras de una sola visita.
- `VoI(z) = rel(z) · max(0, LP̂) / (c_exp(z) + c₀) + η·1[z nunca visitada]`, `η = 0,1` **[EST]**.

`rel(z)`: proximidad al objetivo activo + importancia social + conflicto de creencias abierto.
`c_exp`: coste estimado de la acción de comprobación, incluido desplazamiento.

### 4.2 Epistémico vs aleatorio (resuelve AUD-15)

| Tipo | Cómo se estima | Uso |
|---|---|---|
| Epistémico | discrepancia entre predicciones bajo perturbaciones del modelo o entre mitades de datos; **debe decrecer** al aumentar `n_z` | candidato a exploración |
| Aleatorio | varianza entre repeticiones idénticas de `(contexto, acción)`; **no decrece** con `n_z` | se excluye de la curiosidad |
| Irreducible no detectado | error estable con `n_z` creciente y varianza baja | se marca `SATURADA`, no se persigue |

Prueba de pendiente: se ajusta `e_z(n) = a + b·n^(−c)`; si `c` no es significativamente > 0 con `n_z ≥ 20`, la celda se clasifica aleatoria y se excluye durante `T = 30` días virtuales.

### 4.3 Control del estímulo impredecible

El «televisor ruidoso» no se resuelve con un ensemble. Se controla con tres reglas:

1. Solo se persigue `LP > 0` con contracción; el ruido produce `LP ≈ 0` en media.
2. Si la varianza entre repeticiones idénticas no baja, la celda es aleatoria (arriba).
3. Techo de intentos: `n_z ≤ 50` por celda; al llegar, se marca `SATURADA`.

Se prueba en E3 con un estímulo de ruido puro. Si C2 lo persigue, H3b se rechaza.

### 4.4 Selección

Muestreo proporcional a `VoI` entre las 10 mejores celdas, para no ser puramente codicioso. Filtros previos: descartar acciones irreversibles, socialmente costosas (`trust < 0,3`) e inalcanzables.

La propuesta entra como operación `EXPERIMENT` en la cola de C1. **La curiosidad compite por presupuesto con comer y hablar.** Si nunca se financia, es un resultado (E3), no un bug.

### 4.5 Preguntas

`ASK` con plantilla y hueco (`¿qué es <objeto>?`, `¿dónde está <persona>?`, `¿por qué <evento>?`). Se elige la pregunta con mayor reducción esperada de entropía sobre una creencia `DISPUTED` o de baja confianza, dirigida al agente con mayor `trust` estimado. Sin generación libre.

---

## 5. Predictor (P1)

Entrada `[e_t(32); a_{t−1}(8)]` = 40 dims; GRU-32; salidas: 16 clases de evento, valencia (symlog) y Δposición (2).

Pérdida: `L = CE + 0,5·MSE(symlog(v)) + 0,1·MSE(Δp)`.

Entrenamiento: lote de 64 transiciones cada 200 ciclos, Adam `lr = 1e-3`, recorte de gradiente 1,0, 30 % replay priorizado, 1 época por lote. Coste [EST] 1–3 s por lote en CPU; se mide y se reporta separado del coste de inferencia.

Incertidumbre: cuantiles empíricos del residuo absoluto por clase, `q50` y `q90`, actualizados por ventana. **No se afirma** que sean epistémicos; esa separación se estima en §4.2.

Sin `h_{t−1}` en la entrada: el estado circula por la conexión recurrente. Esto elimina 64 dimensiones duplicadas y 12.288 parámetros por miembro [CALC] (`3·64·64`), un 39 % del predictor.

---

## 6. Habilidades (M4)

Tabla, no DSL, en el MVP:

```
skill = (id, nombre, pre[], post[], params[], stats{usos, éxitos, suma_utilidad}, origen, frozen)
```

Estimación Beta: `p̂ = (éxitos + 1)/(usos + 2)`, `U(s) = p̂·V_resultado − c_medio`.
Una habilidad con `U < 0` durante 10 usos se marca `DEPRECADA` y sale de la generación de opciones; no se borra.

**Lo que el MVP no evalúa:** composicionalidad, anidamiento ni aprendizaje de programas. Eso requiere el DSL y queda fuera.

---

## 7. Crecimiento modular (C4) — fuera del MVP

Criterio pre-registrado, sin conversión de unidades:

| Condición | Umbral | Cómo se mide |
|---|---|---|
| Mejora mínima | `Δ ≥ 5` puntos en la tarea objetivo | evaluación independiente, n ≥ 30 ventanas |
| Significancia | IC bootstrap 95 % con límite inferior > 0 | 10.000 remuestreos |
| Coste de inferencia | ≤ 10 % del presupuesto de ciclo | p95 antes/después |
| Coste de memoria | ≤ 64 MB de RSS | medición |
| Techo | `módulos < 12` | contador |
| No reemplazable | la mejora no se reproduce con memoria/replay/entrenamiento extra | brazo de control obligatorio |

Reversión: tras dos ventanas, si la contribución marginal < 0, se desactiva y se registra. La decisión se expresa como región admisible en el plano (Δcapacidad, Δcoste), no como una resta de magnitudes heterogéneas.

**Por qué está fuera del MVP:** no hay señal antes de ~100 h virtuales y el MVP dura 10. Incluirlo sería medir ruido.

---

## 8. Consolidación, sueño e introspección: qué se difiere

### 8.1 Sueño (C6)

En el MVP: solo replay en línea. El sueño se prueba en E7 sobre una base ya validada. Presupuesto cuando exista: CPU-s por hora virtual (no fracción del tiempo real), con techo declarado.

### 8.2 Introspección (C5)

En el MVP: no se implementa. Los monitores de la v0.1 (estancamiento, repetición, calibración, conflicto, carencia, deriva, sobrecoste) se especifican aquí para que la implementación futura no los reinvente, pero sin señal medible en 10 h no se justifica el componente.

Cuando exista, su repertorio será cerrado: reducir profundidad, aumentar exploración, pedir ayuda, congelar habilidad, subir umbral de confianza, forzar consolidación. Nada más.

### 8.3 ECE

`ECE = Σ_b (|S_b|/n)·|acc(S_b) − conf(S_b)|`, 10 bins. Se reporta con y sin binning alternativo (15 bins) porque ECE depende del binning (SRC-0035).

---

## 9. Arranque a los cinco años

### 9.1 Qué es y qué no

No es un cerebro vacío (no aprendería en el horizonte) ni un adulto disfrazado. Es un repertorio sensoriomotor y social reducido, con vocabulario deliberadamente menor que el humano y sin planificación larga. **No se afirma equivalencia con desarrollo humano.**

### 9.2 Dotación inicial

| Dominio | Contenido | Cantidad | Origen |
|---|---|---:|---|
| Léxico | palabras de objeto, acción, persona, lugar | 150 | tabla curada |
| Tipos inducidos | clases perceptuales del mundo | 10 (MVP) / 48 (referencia) | tabla curada |
| Personas | familia y vecinos | 3 (MVP) / 8 | mundo |
| Habilidades | caminar, mirar, coger, soltar, usar, saludar, preguntar, esperar | 8 (MVP) | tabla |
| Esquema de casa | habitaciones y objetos típicos | 1 | tabla curada |
| Preferencias | dimensiones con valor inicial | 5 | parámetro |
| Creencias de mundo | ninguna | 0 | — |
| Episodios | vacía | 0 | — |

**Justificación:** 150 palabras es una fracción pequeña del vocabulario de un niño de cinco años; el mundo del MVP tiene 10 tipos, no miles; el objetivo es medir adquisición, no lucir vocabulario.

### 9.3 Contrato de honestidad

| Programado (no aprendido) | Aprendido (medible) |
|---|---|
| Cono de visión, audición, locomoción | qué objetos hay y dónde |
| Lista de habilidades motoras | cuándo usarlas y con qué parámetros |
| Homeostasis (energía, hambre, sueño) | preferencias por objetos y personas |
| Envoltura de seguridad | asociaciones palabra-referente |
| Plantillas de pregunta | a quién preguntar y sobre qué |
| Mecanismo de confianza | qué fuentes son fiables |
| Existencia del metabolismo (no su política) | política de gasto |

Cualquier capacidad de la columna derecha debe rastrearse a experiencias. Si no, se reporta como programada.

### 9.4 Orden esperado (cualitativo, no edad)

1. Grounding (0–5 h virtuales) → 2. Rutinas (5–20 h) → 3. Personas (10–30 h) → 4. Preferencias (20–40 h) → 5. Preguntas (30–60 h) → 6. Planificación corta (50–100 h).

Si el orden se invierte o se estanca, se reporta. No se ajusta el mundo para forzar la curva.

---

## 10. Qué se instrumenta

Sí: sorpresa, error por celda, LP, coste por operación, aciertos de predicción, ECE, recuperaciones exitosas, conflictos abiertos, parámetros, CPU, RSS, bytes de base de datos.

No como métrica de éxito: coherencia narrativa, apariencia de comprensión, longitud de respuestas, juicio humano sin rúbrica.

---

## 11. Riesgos internos

| Riesgo | Señal temprana | Mitigación |
|---|---|---|
| El predictor es el cuello de botella | error plano con más datos | features, tamaño, aceptar menor precisión |
| La memoria se llena de ruido | recuperaciones irrelevantes | saliencia, compresión, olvido selectivo |
| El metabolizador aprende a no gastar | CPU baja y capacidad plana | suelo de servicio + métrica de capacidad |
| Crecimiento por ruido | módulos con Δ ≈ 0 | IC + reversión + brazo de control |
| Sobreajuste al mundo | generalización nula | variantes en E5/E12 |
| Antropomorfización | informes «parece que» | métricas automáticas |
