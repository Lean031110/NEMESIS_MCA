# Documento 3 — Diseño del cerebro

Complementa al Documento 2. Aquí se especifica **cómo aprende** cada componente, con qué regla, con qué datos y con qué criterio de parada. Todo valor marcado **[EST]** es una estimación inicial a calibrar en la fase 3 del Documento 6.

---

## 1. Sustrato: qué es “neuronal” y qué no

| Función | Sustrato | Justificación |
|---|---|---|
| Codificar perceptos | MLP pequeña (24→64→64) | los atributos son continuos y ruidosos |
| Predecir | GRU-64 × 4 (ensemble) | dinámica temporal con estado |
| Detectar novedad | autoencoder 64→16→64 | umbral de reconstrucción barato |
| Enrutar módulos | MLP 32→m | decisión continua con pocas entradas |
| Recordar | SQL + índices | exactitud, auditoría, coste O(log n) |
| Razonar | reglas + grafo | trazabilidad, sin alucinación |
| Planificar | búsqueda + rollouts | control de profundidad y costo |
| Decidir el gasto | knapsack + bandit tabular | interpretable, sin gradientes |

**Regla de disciplina**: cada vez que se proponga añadir una red a una función de la columna derecha, debe existir una medición que muestre que la versión simple falla. Sin esa medición, la propuesta se rechaza en revisión.

---

## 2. Organización de los módulos

### 2.1 Módulo predictor (P1)

```
entrada:  x_t = [e_t (64) ; a_{t-1} (12) ; h_{t-1} (64)]   → 140 dims
GRU:      h_t = GRU(x_t)                                   → 64
cabezas:  logits_evento (64 clases)
          valor_valencia (1, salida symlog)
          delta_pos (2)
salida:   distribución, valor, posición
```

Pérdida:

$$
\mathcal{L}_P = \text{CE}(e_{t+1}, \hat{p}) + \lambda_1 \|\text{symlog}(v_{t+1}) - \hat{v}\|^2 + \lambda_2 \|\Delta p_{t+1} - \widehat{\Delta p}\|^2
$$

`λ_1 = 0,5`, `λ_2 = 0,1` **[EST]**. Entrenamiento por lotes de 64 transiciones, cada 200 ciclos, **solo con CPU**, ~1–3 s por lote **[EST]**. Se entrena únicamente con transiciones ya almacenadas en M2 (no hay entorno separado).

**Por qué ensemble de 4 y no dropout**: el ensemble da una estimación de incertidumbre epistémica directamente utilizable por la curiosidad y por el replay; el dropout requiere varias pasadas por paso y encarece la planificación.

### 2.2 Codificador de perceptos

Comparte la capa de entidades entre predictor y detector de novedad. Se entrena con la señal del predictor (aprendizaje multitarea), sin auto-supervisión adicional. Esto evita un objetivo auxiliar que la literatura no respalda para este régimen.

### 2.3 Memoria asociativa para similitud

Se usa una matriz de embeddings de 64-d por **tipo** de entidad, no por instancia (48 tipos en v1 **[EST]**). Las instancias se distinguen por su `id` y sus atributos, no por un vector propio. Esto limita el crecimiento de parámetros y evita que la memoria se convierta en una tabla de casos.

Si en la fase 4 se comprueba que la similitud coseno es insuficiente, se evalúa HDC (Documento 1, §3.3) como índice alternativo, con una comparación medida contra el coseno simple. No se adopta por moda.

---

## 3. Aprendizaje: cuatro vías separadas

NÉMESIS no tiene “un” algoritmo de aprendizaje. Tiene cuatro, con datos y ritmos distintos:

| Vía | Qué aprende | Datos | Cuándo | Coste |
|---|---|---|---|---|
| A1 supervisado | predictor, codificador | transiciones de M2 | cada 200 ciclos | medio |
| A2 refuerzo de habilidades | estadísticas de éxito y utilidad | resultados de acciones | cada acción | ~0 |
| A3 simbólico | creencias, esquemas, contradicciones | episodios consolidados | noche virtual | bajo |
| A4 meta | política metabólica, umbrales de crecimiento | trazas de introspección | cada 50 ciclos | ~0 |

### 3.1 A2: aprendizaje de habilidades sin gradientes

Cada habilidad mantiene `(n, éxitos, suma_utilidad, suma_coste)`. La utilidad estimada usa un prior Beta para evitar el problema de las habilidades con pocos usos:

$$
\hat{p} = \frac{\text{éxitos} + \alpha_0}{\text{usos} + \alpha_0 + \beta_0}, \qquad
U(s) = \hat{p} \cdot V_{\text{resultado}} - c_{\text{medio}}
$$

con `α_0 = β_0 = 1`. Una habilidad con `U(s) < 0` durante 10 usos se marca `DEPRECADA` y se excluye de la generación de opciones, pero no se borra (puede reactivarse si el contexto cambia).

### 3.2 A3: formación de esquemas

Ver Documento 2 §6.3. La decisión clave es el criterio MDL: un esquema se crea solo si **comprime** los datos, no si son simplemente frecuentes. Frecuencia sin compresión produce estereotipos inútiles.

### 3.3 A4: meta-aprendizaje sin segundo orden

No se usa MAML ni diferenciación de la trayectoria de aprendizaje. Se usa lo que la evidencia permite defender: **bandits y umbrales adaptativos**. Cada umbral (`θ_e` de error, `τ` de MDL, `k_min` de soporte) se ajusta por escalada conservadora: si en una ventana de 200 ciclos la métrica de interés no mejora, el umbral se relaja un 10 %; si empeora, se endurece un 10 %. Con memoria del mejor valor visto. Es un optimizador de búsqueda directa, barato y auditable.

### 3.4 Protección contra el olvido

Tres capas, en este orden:

1. **Replay priorizado** (obligatorio): 30 % de cada lote de entrenamiento son transiciones antiguas muestreadas por prioridad.
2. **Anclaje EWC selectivo** (opcional, medido): solo sobre los parámetros del codificador, no del predictor, con `λ` calibrado. Límite conocido: EWC se degrada al crecer el modelo; por eso no es la única capa.
3. **Congelación de módulos**: un módulo que supera el umbral de contribución se congela y solo se afina su compuerta. El conocimiento nuevo va a módulos nuevos (si pasan el criterio del §6) o a memoria simbólica.

---

## 4. Memoria: diseño operativo

### 4.1 Esquema SQLite (resumen)

```sql
episodes(id TEXT PK, t0 REAL, t1 REAL, place TEXT, valence REAL,
         salience REAL, level TEXT, gist TEXT, embedding BLOB)
events(id INTEGER PK, ep_id TEXT, t REAL, kind TEXT, payload JSON, surprise REAL)
beliefs(id TEXT PK, s TEXT, p TEXT, o TEXT, value TEXT, conf REAL,
        prov TEXT, t_created REAL, t_last REAL, supports INT, refutes INT,
        status TEXT)  -- ACTIVE | DISPUTED | RETIRED
belief_sources(belief_id TEXT, kind TEXT, ref TEXT, weight REAL)
contradictions(id TEXT PK, b1 TEXT, b2 TEXT, t REAL, resolved INT)
skills(id TEXT PK, name TEXT, dsl JSON, stats JSON, origin TEXT, frozen INT)
agents(id TEXT PK, name TEXT, trust REAL, traits JSON, beliefs_about JSON)
modules(id TEXT PK, kind TEXT, params INT, created REAL, delta REAL, active INT)
budget_log(t REAL, op TEXT, cost_est REAL, cost_real REAL, utility REAL)
introspection(id TEXT PK, t REAL, kind TEXT, evidence JSON, action TEXT)
```

Índices: `events(t)`, `episodes(place, t0)`, `beliefs(s,p)`, FTS5 sobre `episodes.gist` y `beliefs.value`.

### 4.2 Política de escritura

- Un episodio se abre al entrar en un lugar o al iniciar una interacción; se cierra a los 120 s virtuales sin eventos relevantes o al cambiar de lugar.
- Se escribe **siempre** un evento si: cambió el estado de un objeto, hubo habla dirigida al agente, se cumplió o falló una expectativa, o cambió una relación social.
- Eventos triviales (movimiento propio sin consecuencia) se agregan: “caminó de A a B” es un evento, no 40.

### 4.3 Política de lectura

Dos consultas dominantes, ambas indexadas:

1. **“¿Qué pasó aquí/ con quién?”** → `episodes` por lugar y participantes, ventana temporal.
2. **“¿Qué sé de X?”** → `beliefs` por sujeto, ordenado por confianza.

El resto de consultas se implementa sobre estas dos. Si una consulta nueva no se puede expresar así, se discute antes de añadir un índice.

---

## 5. Curiosidad: del cálculo a la acción

C2 no “quiere explorar”; calcula. Cada 5 ciclos, actualiza el mapa de competencia y emite hasta 3 **propuestas de experiencia**:

```
propuesta = (celda_z, acción_sugerida, costo_estimado, VoI_estimado,
             creencia_objetivo, tipo ∈ {VERIFICAR, EXPLORAR, PREGUNTAR})
```

Filtros antes de proponer:

- **Irreversible** → descartar si la acción no tiene deshacer.
- **Socialmente costosa** → penalizar si el agente objetivo tiene `trust < 0,3`.
- **Ya agotada** → descartar si `LP(z) < 0` en la ventana.
- **Sin acceso** → descartar si la celda requiere un lugar inalcanzable.

La propuesta entra en la cola del metabolizador como una operación `EXPERIMENT` con su costo. **La curiosidad compite por presupuesto con comer, hablar y jugar.** Si el metabolizador nunca la financia, eso es un resultado experimental (E3), no un bug a esconder.

### 5.1 Preguntas

El agente puede emitir `ASK` con una plantilla y un hueco: `¿qué es <objeto>?`, `¿dónde está <persona>?`, `¿por qué <evento>?`. Se elige la pregunta con mayor reducción esperada de entropía sobre una creencia `DISPUTED` o de confianza baja, y se dirige al agente con mayor `trust` y competencia estimada en ese dominio. No hay generación libre de lenguaje en v1.

---

## 6. Crecimiento modular: procedimiento completo

```
PROCEDIMIENTO evaluar_crecimiento(z):
  si modulos_activos >= M_max:
      candidato_poda ← argmin_{m activos} Δ_marginal(m, replay)
      si Δ_marginal(candidato_poda) < θ_poda:
          desactivar(candidato_poda)
      sino:
          registrar("techo alcanzado, sin poda justificada"); retornar
  residual ← ventana_errores(z, N=200)
  si media(residual) < θ_e: retornar
  si no_persistente(residual): retornar          # prueba de tendencia
  proto ← entrenar_prototipo(datos=replay(z))
  Δ ← mejora_validación(proto) - mejora_validación(base)
  ic ← bootstrap_IC(Δ, 1000, 95%)
  si ic.inferior <= 0: retornar
  costo ← costo_inferencia(proto) + costo_RAM(proto) * tasa_declarada
  si Δ <= costo: registrar("no paga su costo"); retornar
  activar(proto); congelar(parametros_compartidos)
  registrar_module(id, Δ, costo)
```

`θ_e` inicial **[EST]** = 0,35 de error normalizado; `θ_poda` **[EST]** = 0,02. `tasa_declarada` es una constante del proyecto que convierte MB en unidades de error; se fija **antes** de los experimentos y no se cambia después (si se cambia, se reporta).

**Por qué prueba estadística y no un umbral simple**: con ruido, un umbral siempre encuentra “mejoras”. El IC bootstrap exige que la mejora sea distinguible de cero con los datos disponibles; si no lo es, no se crea el módulo. Esto hace el crecimiento más lento y más defendible.

---

## 7. Predicción y sueño

### 7.1 Qué hace el sueño (C6)

Se ejecuta cuando el agente duerme en el mundo (noche virtual) o cuando el metabolizador acumula deuda y no hay eventos. **No renderiza nada**; opera sobre `episodes` y `events`.

| Fase | Operación | Coste [EST] |
|---|---|---|
| S1 | Replay priorizado → actualizar predictor | 60 % del presupuesto de sueño |
| S2 | Minar patrones → candidatos a esquema | 15 % |
| S3 | Resolver contradicciones por evidencia | 10 % |
| S4 | Rollouts contrafactuales en P1 | 10 % |
| S5 | Poda/merge de habilidades y módulos | 5 % |

### 7.2 Contrafactuales

Para un episodio con valencia negativa o expectativa fallida, se generan `k=5` variantes de la acción y se simulan 3 pasos en P1. Se guarda como `HYP` si el resultado simulado mejora el valor esperado en más de `δ` **[EST]** 0,2. **Nunca** se ejecuta una `HYP` directamente: se convierte en una propuesta de curiosidad de tipo `VERIFICAR`.

### 7.3 Detección de explotación del modelo

Antes de aceptar una conclusión de sueño, se comprueba que la predicción usada tiene incertidumbre baja (discrepancia entre miembros < umbral). Si la incertidumbre es alta, la conclusión se marca `HYP-DÉBIL` y no influye en la política. Esto responde directamente al fallo documentado en World Models (Documento 1, §3.1).

### 7.4 Coste y control

El sueño tiene un presupuesto propio, separado del de vigilia, y **no puede** consumir más del 20 % del tiempo real de una sesión. Si el usuario acelera el tiempo virtual, el sueño se ejecuta en el mismo proceso pero con menos iteraciones, no con más CPU.

---

## 8. Introspección computacional (C5)

C5 no “piensa sobre sí mismo” en sentido fenomenológico. Ejecuta monitores sobre trazas.

### 8.1 Monitores

| Monitor | Señal | Detección | Acción permitida |
|---|---|---|---|
| Estancamiento | error por celda | CUSUM sobre media móvil | cambiar estrategia de una lista fija |
| Repetición de error | misma acción + mismo estado + mismo fallo | conteo en ventana | prohibir acción 10 ciclos |
| Mala calibración | confianza vs acierto | ECE por bin | recalibrar (Platt/isotónica simple) |
| Conflicto | creencias incompatibles | `CONTRA` abiertas | priorizar verificación |
| Carencia | consultas fallidas repetidas | tasa de recuperación vacía | proponer `ASK` o exploración |
| Deriva | distribución de perceptos | distancia entre medias | reentrenar codificador |
| Sobrecosto | costo real / estimado | ratio > 1,4 | modo conservador |

ECE (Expected Calibration Error):

$$
\text{ECE} = \sum_{b=1}^{B} \frac{|S_b|}{n} \left| \text{acc}(S_b) - \text{conf}(S_b) \right|
$$

### 8.2 Repertorio cerrado de estrategias

C5 puede **elegir** entre: (1) reducir profundidad de planificación, (2) aumentar exploración, (3) pedir ayuda, (4) congelar una habilidad, (5) subir el umbral de confianza para actuar, (6) forzar consolidación. Nada más. No puede reescribir código, ni cambiar objetivos, ni desactivar monitores, ni modificar la envoltura de seguridad. El repertorio es una lista blanca en código, no una convención.

### 8.3 Registro

Cada intervención genera una fila en `introspection` con evidencia (ventana, valores, umbral) y acción. Esto permite auditar si la introspección ayuda o solo añade ruido: en E7 se compara con y sin C5.

---

## 9. Arranque a los cinco años

### 9.1 Qué NO es

No es un cerebro vacío (no aprendería nada en un horizonte razonable) ni un adulto disfrazado (no tendría curva de desarrollo). Es un **niño de cinco años reducido**: repertorio sensoriomotor y social de esa edad, vocabulario deliberadamente menor que el humano, y ninguna capacidad de planificación larga.

### 9.2 Dotación inicial (documentada y reproducible)

| Dominio | Contenido inicial | Cantidad [EST] | Origen |
|---|---|---|---|
| Léxico | palabras de objeto, acción, persona, lugar | 150 | tabla curada |
| Conceptos | tipos de entidad del mundo | 48 | tabla curada |
| Personas | familia directa y vecinos | 8 | generado por el mundo |
| Habilidades | caminar, coger, soltar, mirar, señalar, saludar, comer, beber, sentarse, abrir, cerrar, dar | 12 | DSL programado |
| Esquema de casa | habitaciones, objetos típicos, rutinas | 1 | tabla curada |
| Preferencias | 5 dimensiones con valores iniciales | 5 | parámetro |
| Creencias | ninguna creencia de mundo | 0 | — |
| Memoria episódica | vacía | 0 | — |

**Justificación de las cifras**: 150 palabras es una fracción pequeña del vocabulario típico de un niño de cinco años (miles de palabras). Se elige por dos razones declaradas: (a) el mundo tiene 48 tipos de entidad, no miles; (b) el objetivo es medir *adquisición*, no lucir vocabulario. **No se afirma equivalencia con el desarrollo humano.**

### 9.3 Qué está programado y qué se aprende

| Programado (no aprendido) | Aprendido (medible) |
|---|---|
| Cono de visión, audición, locomoción | qué objetos hay y dónde |
| Lista de habilidades motoras | cuándo usar cada habilidad y con qué parámetros |
| Afecto homeostático (energía, hambre, sueño) | preferencias por objetos/personas |
| Envoltura de seguridad | asociaciones palabra-objeto |
| Plantillas de pregunta | a quién preguntar y sobre qué |
| Mecanismo de confianza | qué fuentes son fiables |
| Metabolismo (existencia, no política) | política de gasto |

Esta tabla es el contrato de honestidad del proyecto: cualquier capacidad que aparezca en la columna derecha debe poder rastrearse a experiencias; si no, se reporta como programada.

### 9.4 Curva de desarrollo esperada

Se define *a priori* un orden cualitativo, no una edad:

1. **Grounding** (0–5 h virtuales): asocia palabras oídas a objetos vistos.
2. **Rutinas** (5–20 h): anticipa eventos domésticos (comida, salida).
3. **Personas** (10–30 h): distingue agentes, aprende quién sabe qué.
4. **Preferencias** (20–40 h): elecciones estables y explicables por episodios.
5. **Preguntas** (30–60 h): pide información cuando la incertidumbre bloquea un objetivo.
6. **Planificación corta** (50–100 h): secuencias de 2–3 pasos con precondiciones.

Si el orden observado se invierte o se estanca, es un hallazgo que se reporta (E1/E6). **No se ajustará el mundo para forzar la curva.**

---

## 10. Qué se mide dentro del cerebro (y qué no)

Se instrumenta: sorpresa, incertidumbre, LP por celda, costo por operación, aciertos de predicción, calibración, recuperaciones exitosas, conflictos abiertos, módulos y su Δ, intervenciones de C5.

No se instrumenta como métrica de éxito: “coherencia narrativa”, “apariencia de comprensión”, longitud de respuestas. Son señales de riesgo de antropomorfización, no de capacidad.

---

## 11. Riesgos internos del diseño

| Riesgo | Señal temprana | Mitigación |
|---|---|---|
| El predictor se vuelve el cuello de botella | error plano pese a más datos | limitar tamaño, mejorar features, aceptar menor precisión |
| La memoria se llena de ruido | recuperaciones irrelevantes | saliencia, compresión, olvido selectivo |
| El metabolizador aprende a no gastar | B_t sin usar, rendimiento plano | recompensa incluye ΔV de tarea, no solo ahorro |
| C5 se convierte en excusa | muchas intervenciones sin mejora | E7 con ablación; límite de intervenciones por hora |
| Crecimiento por ruido estadístico | módulos con Δ marginal ~0 | IC bootstrap + poda |
| Sobreajuste al mundo | generalización nula a variantes | E5 con variantes del mundo (Documento 5) |

---

## 12. Decisiones pendientes (explícitas)

No pueden tomarse todavía, por falta de evidencia y deben resolverse con los experimentos:

1. Dimensión óptima del embedding (64 vs 128) — depende del vocabulario efectivo.
2. Número de módulos máximo (`M_max`) — depende del costo real medido por módulo.
3. Si EWC aporta sobre replay solo — E4 lo decide.
4. Si el sueño mejora retención en este dominio — E7 lo decide.
5. Si la procedencia tipada reduce muestras necesarias — E8 lo decide.
6. Si el metabolizador aprendido supera a un presupuesto fijo — E4 lo decide.

Cada una tiene un experimento asociado; ninguna se fija por preferencia estética.
