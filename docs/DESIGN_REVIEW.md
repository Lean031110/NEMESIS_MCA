# Defensa técnica y revisión de diseño

**NÉMESIS MCA — D8** · Versión 1.0 (corregida y actualizada) · 2026-11-27
Responde a las diez preguntas de la defensa original sin retórica promocional. Donde no hay evidencia, se dice.

---

## 1. ¿Qué tiene de diferente la arquitectura propuesta?

No propone un algoritmo de aprendizaje nuevo. Propone **tres decisiones de organización** y una forma de medirlas:

1. **El gasto cognitivo es una decisión de primer orden.** Recordar, predecir, planificar y preguntar son operaciones con coste **medido en CPU**, que compiten por un presupuesto por ciclo, y la política se aprende con atribución diferida. En la literatura, la dispersión se decide por arquitectura (MoE, poda) o por un router entrenado con la tarea; no como política económica del agente con contabilidad física.
2. **La procedencia es un tipo, no un metadato.** `OBS/TOLD/INF/HYP/CONTRA` determina qué puede sostener una acción, cuánto vale verificar y cuánto pesa en la curiosidad.
3. **El crecimiento debe pagar restricciones separadas.** Un módulo se crea solo si una mejora con IC supera umbrales de latencia y RAM y no se reproduce con memoria o replay. Sin convertir megabytes en unidades de error.

La diferencia es de **política y contabilidad**, no de mecanismo neuronal. Si esas tres cosas no producen ventaja medible, NÉMESIS no tiene diferencia relevante. **Esta defensa ya no incluye la conversión MB→error de la v0.1**, que la auditoría consideró indefendible (AUD-07).

---

## 2. ¿Qué componentes ya existen?

Casi todos:

| Componente | Ya existe en |
|---|---|
| Predictor recurrente | DreamerV3 (SRC-0001), World Models (SRC-0002) |
| Memoria episódica + replay | CLS (SRC-0004), replay de sueño (SRC-0031, SRC-0032) |
| Creencias con confianza y procedencia | NELL (SRC-0019) |
| Curiosidad por progreso | Oudeyer et al. (SRC-0020), R-IAC (SRC-0022) |
| Curiosidad por error de predicción | Pathak et al. (SRC-0023) |
| Gating modular | MoE (SRC-0011), Switch (SRC-0012) |
| Crecimiento por módulos | PNN (SRC-0008), PackNet (SRC-0009) |
| Cuello de botella atencional | GWT/LIDA (SRC-0025, SRC-0026) |
| Consolidación offline | SRC-0031, SRC-0032 |

La originalidad, si existe, está en la combinación y en el protocolo experimental.

---

## 3. ¿Dónde está la posible contribución?

Tres candidatas, de más a menos defendible:

1. **Un protocolo que mide capacidad por unidad de recurso físico** a lo largo del desarrollo, con baselines equivalentes y ablaciones. La literatura reporta precisión o retorno; rara vez capacidad por CPU-segundo y por byte de memoria en el mismo agente a lo largo de fases.
2. **La compuerta económica de crecimiento** con prueba estadística, restricciones separadas y techo duro, evaluada en un agente que aprende en línea.
3. **La modulación de la curiosidad por procedencia y conflicto**, que convierte resolver contradicciones en una tarea de exploración con coste y valor.

Ninguna es un resultado. La 1 se prueba en el MVP; la 2 y la 3 están **fuera del MVP** y no pueden presentarse como hallazgos de esta fase. Y la búsqueda de patentes no se ejecutó: **la novedad no está establecida** (§11).

---

## 4. ¿Qué problemas científicos intenta resolver?

- Asignación de cómputo en un agente que aprende sin una tarea única.
- Crecimiento justificado: ¿cuándo una capacidad nueva merece existir?
- Persistencia sin interferencia en un flujo sin fronteras de tarea.
- Conocimiento con trazabilidad: distinguir observado, contado e inferido, y actuar en consecuencia.
- Medición honesta: separar comportamiento aparente de modelo utilizable.

---

## 5. ¿Por qué podría ser más eficiente?

Tres partes y una advertencia:

- **Externalizar conocimiento** evita almacenarlo en pesos (SRC-0028, SRC-0029).
- **No ejecutar lo innecesario** ahorra CPU (SRC-0011), cuando la activación es realmente dispersa.
- **Redes pequeñas** reducen RAM y latencia, pero en este régimen el modelo de 11 k parámetros ocupa 44 KB: el coste lo domina el runtime.

**Advertencia (corregida respecto a la v0.1):** la memoria estructurada y la recuperación también cuestan CPU, RAM y disco. Si el índice crece, el ahorro puede desaparecer. **NÉMESIS podría ser más caro que una red pequeña con replay.** Ese es el resultado que E4 y E9 deben detectar, y por eso el proyecto incluye la posibilidad de eliminarse por partes. La v0.1 afirmaba la eficiencia como consecuencia de diseño; aquí es una hipótesis con métrica.

---

## 6. ¿Qué resultados harían falta para demostrarlo?

Con la matriz canónica (`HYPOTHESIS_MATRIX.md`):

1. **H1:** +30 % relativo en la batería, con parámetros ≤ +20 %, RSS ≤ 1 GB y CPU por decisión no creciente, en n = 34, con IC y corrección.
2. **H2:** ≥ 10 % más capacidad que «ejecutar todo» y que presupuesto fijo a p95 igualado, o ≥ 15 % menos CPU con capacidad igual.
3. **H3:** ≥ 25 % más affordances por hora que novedad/azar, con coste ≤ 120 %, y sin perseguir el estímulo ruidoso.
4. **H4:** +10 puntos de retención y ≥ 70 % de contradicciones resueltas frente a memoria plana.
5. **H5:** +10 % de retención sin aumentar la CPU de vigilia.
6. **H6:** ≥ 70 % de módulos con IC > 0 y mejora no reproducible con memoria/replay.

Si solo se cumple H1 y H2, hay una contribución defendible: «la asignación adaptativa con coste medido mejora la eficiencia de un agente que aprende». Si no se cumple ninguna, el resultado negativo también es útil.

---

## 7. ¿Cuáles son las cinco mayores dificultades?

1. **Representación sin píxeles.** El percepto estructurado es barato pero exige ingeniería de características. Si el codificador no captura lo relevante, nada aguas abajo funciona.
2. **Estabilidad–plasticidad.** Replay y modularidad mitigan, no resuelven. En flujos sin fronteras el olvido aparece tarde.
3. **Formación de conceptos.** Pasar de episodios a esquemas útiles produce estereotipos con frecuencia. El criterio MDL ayuda, no garantiza.
4. **Atribución causal.** Con un agente que cambia su comportamiento, aislar qué causó una mejora es difícil; sin ablaciones el proyecto se autoengaña.
5. **Frontera comportamiento/comprensión.** Ninguna métrica actual distingue «predice bien» de «tiene un modelo utilizable».

**Riesgo número uno añadido por la auditoría:** que el propio contrato de percepción regale la respuesta. Por eso E10 es bloqueante y consta de tres pruebas, no de un AUC.

---

## 8. ¿Qué deberíamos construir primero?

El MVP del §`MVP_AND_ROADMAP`, sin añadir nada: 3 zonas, 14 objetos, 3 personajes, 8 acciones, 11.051 parámetros, 25 corridas de 10 h, **240 h de trabajo (12 semanas a 20 h/semana)**.

Orden: medidor y manifiesto → mundo mínimo → contrato `obs/2` y T-identidad → memoria episódica → predictor → semántica → metabolismo/curiosidad → campaña.

El MVP no construye la visión: construye el instrumento que dice si la visión tiene base. La v0.1 decía 6 semanas; con 20 h/semana eso era falso (AUD-11).

---

## 9. ¿Qué conviene descartar?

| Descartar del MVP | Motivo |
|---|---|
| Ensemble neuronal | 4× coste; 3–4 no está justificado por la literatura de calibración |
| Embeddings | 48 tipos y FTS5 disponible |
| Autoencoder de novedad | distancia al vecino basta con 5.000 perceptos |
| Pizarra global | límite de atención sin componente |
| Seis niveles de memoria | tres tienen contenido propio |
| Planificador con rollouts | el mundo no lo requiere |
| Crecimiento modular | sin señal antes de 100 h |
| Introspección | sin monitores con señal |
| Sueño | replay en línea en el MVP |
| DSL completo | no se mide composicionalidad |
| EWC | sin olvido observado |
| SNN, LLM, MAML, inferencia activa completa, HDC como sustrato | coste o falta de evidencia |
| Métricas de «naturalidad» | no falsables |

Descartar no es renunciar para siempre: es no pagar hoy por algo que no responde la pregunta de hoy.

---

## 10. Probabilidad técnica y factores de riesgo

Estimaciones subjetivas, no promesas. **Actualizadas tras la auditoría:** el alcance es menor y el contrato es más limpio, pero el calendario es el doble y la métrica es más exigente.

| Resultado | Probabilidad [EST] | Razonamiento |
|---|---|---|
| MVP construido y ejecutando 25 corridas | 85 % | alcance pequeño, ingeniería conocida; sube por la reducción |
| A1–A4 (aprendizaje básico) | 65 % | tareas sencillas, predictor pequeño |
| A5–A7 (memoria, metabolismo, curiosidad aportan) | 35–45 % | es la parte no demostrada |
| H1 sostenida en campaña de 34 semillas | 25–35 % | requiere que todo se alinee |
| H2 (metabolismo supera presupuesto fijo) | 40 % | un buen presupuesto fijo es difícil de batir |
| H3 (LP supera novedad/azar) | 60 % | evidencia en robots; dominio más simple |
| Prototipo funcional en el sentido del MVP | 65–75 % | disciplina de alcance |
| Comportamiento indistinguible de comprensión humana | ≈ 0 % | no es el objetivo ni hay mecanismo |

**Factores de riesgo, en orden:** (1) representación; (2) coste real de la memoria; (3) olvido tardío; (4) autoengaño en la medición; (5) deriva de alcance; (6) **fuga en el contrato de percepción**, ahora el primero en la lista de bloqueantes.

---

## 11. Limitaciones que permanecen

Se declaran para que nadie las confunda con resultados:

1. **Ninguna cifra está medida.** Todo coste es [EST] salvo los cálculos de parámetros, potencia y tamaños, marcados [CALC]. No se ha ejecutado ningún experimento.
2. **La novedad no está establecida.** La búsqueda de patentes no se ejecutó y la bibliográfica no es sistemática. Las cuatro «combinaciones no encontradas» son hipótesis de trabajo.
3. **29 de 35 fuentes tienen DOI pendiente.** Título, autores, año y venue están comprobados; el identificador estable no, en todos los casos.
4. **La auditoría es interna.** La firma el mismo agente que escribió el diseño. No sustituye una revisión por pares ni una revisión externa del propietario.
5. **El MVP es exploratorio.** 5 semillas no permiten decisiones por valor p; solo detectan efectos grandes y fallos.
6. **La memoria externa es costosa.** Externalizar conocimiento no es gratuito y el cálculo de eficiencia ahora lo incluye, pero no lo mide.
7. **El mundo es un banco de pruebas, no una sociedad.** No se afirma desarrollo infantil, conciencia ni emociones.

---

## 12. Recomendación concreta

1. **No construir el mundo completo.** Construir el MVP de 240 h con los criterios congelados.
2. **Ejecutar E10 (tres pruebas), E9 (perfil) y E4 (metabolismo) antes de escribir una línea de crecimiento modular.**
3. **Aceptar tres resultados y actuar:**
   - A1–A7 pasan → campaña de 34 semillas y F1–F2.
   - A1–A4 pasan, A5–A7 no → reducir a «predictor + episodios + replay» y reformular el metabolismo como hipótesis secundaria.
   - A1–A4 fallan → detener la arquitectura y arreglar percepción/representación; no añadir módulos.
4. **Congelar la arquitectura entre experimentos.** Cada cambio exige motivo y nueva versión.
5. **Publicar también lo que falle.**

En una frase: **NÉMESIS merece investigarse como pregunta sobre asignación de recursos y estructura de memoria, no como promesa de una mente nueva.** El MVP dirá si esa pregunta tiene suelo firme. Si no lo tiene, sabremos exactamente qué no funciona y por qué.

---

## 13. Veredicto de la fase

**APROBADO CON OBSERVACIONES**

Motivos: el diseño es internamente coherente, la hipótesis central es falsable, el contrato de percepción tiene pruebas bloqueantes y el MVP cabe en 240 h. Las observaciones son las siete limitaciones del §11 y, en particular, que la novedad no está establecida y que ninguna cifra ha sido medida.

**Este veredicto no autoriza a programar.** La implementación requiere la aprobación explícita del propietario y, antes, las decisiones del §`docs/review/CLOSURE_REPORT.md`.
