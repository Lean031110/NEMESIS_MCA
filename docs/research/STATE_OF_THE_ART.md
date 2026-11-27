# Estado del arte y análisis de prior art

**NÉMESIS MCA — D1** · Versión 1.0 (corregida) · 2026-11-27
Registro de fuentes: `docs/research/SOURCE_REGISTER.md`. Método: `docs/RESEARCH_PROTOCOL.md`.

---

## 1. Pregunta de este documento

¿Qué se ha demostrado, qué se ha propuesto sin demostrar y qué sigue abierto, en las piezas que NÉMESIS necesita? No es un resumen del campo ni una defensa del proyecto. Cada afirmación lleva etiqueta y fuente.

Etiquetas: **[DEMOSTRADO]** resultado empírico con métricas · **[PARCIAL]** régimen estrecho · **[PROPUESTA]** sin validación decisiva · **[ABIERTO]** sin solución general.

Tres advertencias que siguen vigentes:

1. Nada de lo citado demuestra que NÉMESIS funcione. La integración es la hipótesis.
2. Las cifras son de los autores; no hay réplicas propias.
3. **La búsqueda de patentes no se ejecutó** (§7). La novedad no está establecida.

---

## 2. Método y límites

Revisión de diseño, no sistemática: sin PRISMA, sin doble codificador, sin criterios de exclusión auditables por terceros. Sirve para justificar decisiones; no sirve para afirmar exhaustividad. Bases, cadenas y fechas en `SOURCE_REGISTER.md`.

**Cambio respecto a la v0.1:** las 30 referencias se conservan, pero cada una queda ligada a una afirmación concreta y a una limitación. Se añaden cinco fuentes que la v0.1 usaba sin registrar (ensemble calibration, ECE, EWC en modelos grandes, dos trabajos de sueño).

---

## 3. Estado por mecanismo

### 3.1 Predicción en espacio latente

**[DEMOSTRADO, con condiciones]** Un modelo recurrente del mundo en espacio latente permite entrenar políticas dentro del modelo y transferirlas (SRC-0001, SRC-0002). DreamerV3 muestra una sola configuración para >150 tareas; el precio es de días-GPU y un dominio con acciones abstraídas.

**[PARCIAL]** Predecir en representación en lugar de píxeles (SRC-0003) está justificado como principio; la arquitectura cognitiva completa de LeCun sigue siendo **[PROPUESTA]**.

**Consecuencia para NÉMESIS:** el predictor debe predecir eventos estructurados, no píxeles, y su coste debe medirse en CPU. No se adopta RSSM: un GRU sobre un vector de características es suficiente para el MVP y es auditable.

**Riesgo documentado que sí se hereda:** un modelo del mundo se explota. En *Take Cover*, la puntuación virtual fue 2.086 ± 140 frente a 193 ± 58 real (SRC-0002). Cualquier uso de «sueño» necesita validación contra el mundo.

### 3.2 Aprendizaje continuo y olvido

**[DEMOSTRADO como modelo explicativo]** La separación sistema rápido/episódico y lento/semántico unida por replay (SRC-0004, SRC-0005) es la justificación más sólida de la arquitectura de memoria.

**[PARCIAL]** EWC, SI, MAS, PNN y PackNet reducen olvido en secuencias con fronteras de tarea (SRC-0006, SRC-0008, SRC-0009). EWC requiere Fisher diagonal y su efecto se desvanece al crecer el modelo: λ de 10⁵–10⁷ en modelos grandes (SRC-0033). PNN crece linealmente en parámetros y cuadráticamente en conexiones. Kemker et al. concluyen que el olvido catastrófico no está resuelto (SRC-0010).

**[DEMOSTRADO en clasificación]** El replay offline tipo sueño recupera parte del rendimiento (SRC-0031, SRC-0032), casi siempre en split-MNIST/CIFAR con fronteras.

**Consecuencia:** replay obligatorio; EWC opcional y solo como ablación; ninguna afirmación de que el olvido esté resuelto.

### 3.3 Computación condicional y modularidad

**[DEMOSTRADO a escala]** MoE y Switch desacoplan parámetros de cómputo (SRC-0011, SRC-0012). Dos límites importan en CPU: todos los parámetros residen en RAM y el beneficio marginal cae por encima de ~256 expertos.

**[PARCIAL]** SNN y neuromórfico: existen hardware y resultados de eficiencia (SRC-0013, SRC-0014, SRC-0015), pero una SNN simulada en CPU suele costar más que una MLP/GRU pequeña; la ventaja aparece con hardware event-driven o entradas dispersas reales.

**Consecuencia:** modularidad de pocos módulos pequeños, no de expertos masivos; el ahorro viene de **no ejecutar**, y eso se mide, no se supone.

### 3.4 Memoria externa

**[DEMOSTRADO]** Externalizar conocimiento a un índice recuperable reduce parámetros necesarios en modelos de lenguaje (SRC-0028, SRC-0029): RETRO iguala modelos mucho mayores con ~25× menos parámetros.

**Límite que la v0.1 no contabilizaba:** el índice cuesta RAM, disco, escritura y latencia de recuperación. En un agente pequeño, ese coste puede superar el ahorro. Es una pregunta empírica, no un supuesto.

### 3.5 Conceptos y estructura

**[DEMOSTRADO en juguete]** Un DSL explícito compra eficiencia de muestra (SRC-0018), al precio de diseñar el lenguaje.

**[DEMOSTRADO a escala de KB]** NELL mantiene >120 M creencias con confianza y procedencia (SRC-0019). Y su limitación publicada es exactamente el hueco que NÉMESIS alega: sin autorreflexión ni asignación de esfuerzo, el sistema seguía trabajando en categorías saturadas. Eso es **motivación**, no validación.

### 3.6 Curiosidad

**[DEMOSTRADO en robots]** La recompensa por progreso de aprendizaje autoorganiza currículos (SRC-0020, SRC-0022).

**[DEMOSTRADO y problemático]** El error de predicción como curiosidad funciona en algunos entornos y falla con dinámica estocástica (SRC-0023); un estudio a gran escala no lo encuentra sistemáticamente superior (SRC-0024). El «televisor ruidoso» es un fallo real, no una hipótesis.

**Consecuencia:** curiosidad por progreso, con control explícito de estímulos impredecibles. No se afirma que un ensemble lo resuelva.

### 3.7 Arquitecturas cognitivas y atención

**[PARCIAL]** Existen implementaciones funcionales con cuello de botella y difusión (SRC-0025, SRC-0026). **[ABIERTO]** No hay evidencia publicada de que el cuello de botella global produzca ventaja medible sobre arquitecturas modulares sin él en tareas de agente.

**Consecuencia:** en el MVP no hay pizarra global como componente; hay un límite de atención (número de entidades y creencias en contexto), que es lo que el cuello de botella aportaría y se puede medir sin construir el mecanismo.

### 3.8 Inferencia activa

**[PARCIAL]** Principio con validación en sistemas pequeños (SRC-0030); el paso caro es la búsqueda de políticas. Se toma el vocabulario (sorpresa, valor de información), no el formalismo.

---

## 4. Síntesis

### 4.1 Resuelto con condiciones

| Capacidad | Evidencia | Condición |
|---|---|---|
| Predecir en espacio latente | SRC-0001, SRC-0002 | muchos datos, GPU |
| Externalizar conocimiento a un índice | SRC-0028, SRC-0029 | corpus o memoria indexable; coste de recuperación |
| Currículo por progreso | SRC-0020 | espacios sensoriomotores simples |
| Reducir olvido con replay | SRC-0004, SRC-0031, SRC-0032 | tareas delimitadas |
| Ejecutar una fracción del modelo | SRC-0011 | parámetros en RAM |
| Aprender de pocos ejemplos con estructura | SRC-0018 | DSL diseñado |

### 4.2 Abierto

1. **[ABIERTO] Crecimiento con criterio económico** en un agente que aprende en línea. PNN y DEN crecen; nadie mide el retorno por recurso en el mismo agente a lo largo del desarrollo.
2. **[ABIERTO] Metabolismo como política aprendida** con coste medido y presupuesto explícito. La dispersión existe, pero se decide por arquitectura o por router entrenado con la tarea.
3. **[ABIERTO] Procedencia tipada que module aprendizaje y curiosidad** en un agente encarnado. NELL tiene confianza y procedencia; no las usa para decidir qué explorar.
4. **[ABIERTO] Consolidación selectiva sobre eventos estructurados**, sin renderizar, con detección de explotación del modelo.
5. **[ABIERTO] Olvido en flujos sin fronteras** de tarea.
6. **[ABIERTO] Distinguir «predice bien» de «tiene un modelo utilizable».**

### 4.3 Descartado para la v0.1, y por qué

| Descartado | Motivo | ¿Se reevalúa? |
|---|---|---|
| SNN como núcleo | coste de simulación en CPU, entrenamiento inestable, sin hardware | si hay hardware o entradas dispersas reales |
| LLM como núcleo | coste y dependencia; no hace falta lenguaje abierto | no para esta hipótesis |
| MAML / segundo orden | coste; sin evidencia en este régimen | no |
| Inferencia activa completa | búsqueda de políticas demasiado cara | no en el MVP |
| HDC como sustrato | capacidad limitada; posible índice | solo con medición comparada |
| Embeddings en el MVP | 48 tipos y FTS5 disponible | si la recuperación léxica falla (E12) |
| Ensemble de 4 en el MVP | 3–4× coste; la fuente de calibración usa ≥5 | como ablación (E11) |

---

## 5. Análisis de originalidad (acotado)

No se afirma novedad mundial. Una revisión no sistemática y una búsqueda de patentes no ejecutada no permiten primacía.

**a) Ya disponible para reutilizar:** memoria episódica indexada, replay priorizado, EWC, gating top-k, curiosidad por error de predicción, modelos latentes, DSL de habilidades, cuello de botella atencional.

**b) Parcialmente resuelto:** curiosidad por progreso (robots, no agentes sociales persistentes); modularidad con poda (clasificación); procedencia en KB (texto); sueño/replay (tareas delimitadas).

**c) Abierto:** crecimiento con criterio económico medido; metabolismo aprendido evaluado contra presupuesto fijo; consolidación sin render; resolución de contradicciones con procedencia tipada.

**d) Combinaciones que no encontramos publicadas en las bases consultadas (2026-11-27):**

1. Un asignador que trata operaciones cognitivas como acciones con coste **medido en el mismo bucle** que la política de comportamiento.
2. Curiosidad modulada por procedencia y conflicto de creencias.
3. Compuerta de crecimiento con prueba estadística, restricciones separadas de latencia/RAM y techo duro, evaluada en un agente que aprende en línea.
4. Consolidación sobre eventos estructurados con detector de explotación del modelo.

Son **hipótesis de investigación**, no contribuciones. La formulación permitida es «no encontramos», nunca «no existe».

**Cambio respecto a la v0.1:** la compuerta de crecimiento ya no convierte MB en error (§`TECHNICAL_AUDIT` AUD-07); la afirmación 3 se reformula en consecuencia. El sueño y el crecimiento salen del MVP, de modo que las candidatas 3 y 4 no pueden presentarse como resultados de esta fase.

---

## 6. Consecuencias para el diseño

1. **Memoria antes que pesos**, con su coste contabilizado (nuevo respecto a la v0.1).
2. **Replay obligatorio**, no opcional.
3. **Modularidad pequeña y con techo**, fuera del MVP.
4. **Curiosidad por progreso**, no por sorpresa bruta.
5. **Sin SNN ni LLM en el núcleo.**
6. **Un solo predictor pequeño en el MVP**; el ensemble se justifica solo con ablación.

Lo que no puede decidirse por falta de evidencia: tamaño del predictor, si los embeddings aportan, número de módulos, si la procedencia tipada reduce muestras. Son variables experimentales, no constantes de diseño.

---

## 7. Búsqueda de patentes: no ejecutada

Plan obligatorio antes de cualquier afirmación de novedad:

| Campo | Valor previsto |
|---|---|
| Bases | Google Patents, Espacenet, WIPO PATENTSCOPE |
| CPC | G06N3/04, G06N3/08, G06N5/02, G06N5/022, A63F13/67, G06F9/50 |
| Cadenas | `compute budget cognitive architecture`; `resource allocation agent learning`; `adaptive computation agent`; `episodic memory provenance agent` |
| Registro | número, fecha, reivindicación independiente, si cubre asignación de recursos en agente |
| Estado | **PENDIENTE** |

Mientras no se ejecute, toda la sección 5 se lee como «hipótesis de trabajo», y así se refleja en `docs/DESIGN_REVIEW.md`.
