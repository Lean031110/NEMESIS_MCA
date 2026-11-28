# Defensa técnica y revisión de diseño

**NÉMESIS MCA — D8** · Versión 1.1 (fases 2–4 y reconciliación estadística) · 2026-11-28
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
- **Redes pequeñas** reducen RAM y latencia, pero en este régimen el modelo de 10.499 parámetros ocupa 42 KB: el coste lo domina el runtime.

**Advertencia (corregida respecto a la v0.1):** la memoria estructurada y la recuperación también cuestan CPU, RAM y disco. Si el índice crece, el ahorro puede desaparecer. **NÉMESIS podría ser más caro que una red pequeña con replay.** Ese es el resultado que E4 y E9 deben detectar, y por eso el proyecto incluye la posibilidad de eliminarse por partes. La v0.1 afirmaba la eficiencia como consecuencia de diseño; aquí es una hipótesis con métrica.

---

## 6. ¿Qué resultados harían falta para demostrarlo?

Con la matriz canónica (`HYPOTHESIS_MATRIX.md`):

1. **H1 (primaria):** dos condiciones conjuntas sobre `S(100)` —**CR** `(S(100) − S(0))/S(0) ≥ 0,30` y **VD** `S(100) − S_B4(100) ≥ +10 puntos`— probadas por intersección-unión con **cotas unilaterales del 95 %** que excluyan ambos márgenes (IUT, α = 0,05 por componente sin repartir), con parámetros constantes (10.499), RSS ≤ 700 MB, CPU **amortizada** por decisión sin pendiente > +10 % por 10 h y p95 ≤ 120 ms; batería conservada tras cada compactación (≤ 5 puntos). `S(50)` es trayectoria, no endpoint. La potencia de la conjunción es **0,781–0,858** a n = 34 y **0,871–0,910** a n = 41 (mínimo 30–35), con intervalos de Wilson por celda; los 0,808 describen una comparación única y no se usan para dimensionar P1. La rama CR′ tiene su propia nula y su propia potencia, **distinta de la de CR**: con `ΔS = CR·S(0)` su efecto estandarizado no es el mismo, y con los supuestos de planificación queda en 0,17–0,56 a n = 41 (`HYPOTHESIS_MATRIX` §2.4.2).
2. **H2 (primaria, probada solo si H1 se rechaza):** regla conjunta — puertas de latencia (p95 ≤ 120 ms, p99 ≤ 250 ms, p95 no peor que B en +10 ms) y de memoria (RSS ≤ 700 MB y ≤ RSS_B + 10 %) cerradas, y **o** ≥ 10 puntos de batería **con CPU no superior en más de 5 %**, **o** ≥ 25 % menos CPU con capacidad no inferior en más de 5 puntos. Igualar latencia no basta: H2 es una afirmación de eficiencia.
3. **H3:** ≥ 25 % más affordances por hora que novedad/azar, con coste ≤ 120 %, y sin perseguir el estímulo ruidoso. **Exploratoria a n = 41.**
4. **H4:** +10 puntos de retención y ≥ 70 % de contradicciones resueltas frente a **memoria estructurada sin procedencia**, no frente a memoria plana; retención medida en los cuatro brazos. **Exploratoria a n = 41.**
5. **H5:** +10 % de retención sin aumentar la CPU de vigilia. **Exploratoria a n = 41.**
6. **H6:** ≥ 70 % de módulos con IC > 0 y mejora no reproducible con memoria/replay. **Exploratoria y fuera del MVP.**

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

El MVP del §`MVP_AND_ROADMAP`, sin añadir nada: 3 zonas, 14 objetos, 3 personajes, 8 acciones, 10.499 parámetros neuronales (predictor 7.731 + encoder 2.768), 25 corridas de 10 h, **240 h de trabajo (12 semanas a 20 h/semana, una sola persona, en serie)**. A 60×, 10 h virtuales son 10 min de pared nominales; un día virtual dura 24 min a 60× y 24 h a 1×.

Orden: medidor y manifiesto → mundo mínimo → contrato `obs/2` y T-identidad → memoria episódica → predictor → semántica → metabolismo/curiosidad → campaña.

El MVP no construye la visión: construye el instrumento que dice si la visión tiene base. La v0.1 decía 6 semanas; con 20 h/semana eso era falso (AUD-11).

---

## 9. ¿Qué conviene descartar?

| Descartar del MVP | Motivo |
|---|---|
| Ensemble neuronal | 4× coste; la fuente de calibración evaluó 5 y 15 miembros, no 3–4 |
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
3. **33 de 35 fuentes están en N2** (metadatos comprobados, DOI pendiente). Solo SRC-0014 y SRC-0015 están en N3. Ninguna tiene licencia de código verificada en un commit (N4) ni resultado replicado (N5).
4. **La auditoría es interna.** La firma el mismo agente que escribió el diseño y se declara como revisión interna de consistencia, no como auditoría independiente. No sustituye una revisión por pares ni la revisión del propietario.
5. **El MVP es exploratorio.** 5 semillas no permiten decisiones por valor p; con t no central el efecto mínimo detectable es **`d_z ≈ 1,68`** y la potencia para `d_z = 0,5` es 0,141.
6. **La memoria externa es costosa.** Externalizar conocimiento no es gratuito y el cálculo de eficiencia ahora lo incluye, pero no lo mide.
7. **El mundo es un banco de pruebas, no una sociedad.** No se afirma desarrollo infantil, conciencia ni emociones.
8. **La incertidumbre no se descompone en el MVP.** Solo hay cuantiles del residuo; la separación epistémico/aleatorio pasa a F1.
9. **El almacenamiento crece.** H1 acota el coste activo por decisión; los bytes de memoria crecen linealmente con los episodios retenidos.
10. **n = 34 no basta ni para H1 ni para la familia secundaria.** Con el IUT unilateral adoptado, la conjunción de H1 da 0,781–0,858 a n = 34 y **0,871–0,910 a n = 41** (mínimo 30–35); con la alternativa del IC bilateral daría 0,654–0,757 y 0,765–0,840. Holm **con t pareada** da 0,69–0,73 marginales y 0,39–0,62 de rechazar toda la familia (m = 4), y para 0,80 de familia harían falta **≈ 53** semillas bajo los supuestos declarados. Con n = 41 las secundarias quedan exploratorias, y la rama CR′ tiene potencia propia, no heredada.
11. **El MVP no resuelve referencias ambiguas ni distingue personas idénticas.** La reidentificación se apoya en apariencia, continuidad y firma de movimiento, con abstención cuando la puntuación cae en la banda incierta; dos personajes idénticos en el mismo lugar y con la misma rutina son indistinguibles para el agente y así se reporta.
12. **Ninguna medida de eficiencia incluye aún el entrenamiento.** El diseño exige contabilizarlo en la CPU amortizada por decisión; medirlo es trabajo de E9.

---

## 12. Recomendación concreta

1. **No construir el mundo completo.** Construir el MVP de 240 h con los criterios congelados.
2. **Ejecutar E10 (tres pruebas), E9 (perfil) y E4 (metabolismo) antes de escribir una línea de crecimiento modular.**
3. **Aceptar tres resultados y actuar:**
   - A1–A7 pasan → campaña de **41 semillas** y F1–F2.
   - A1–A4 pasan, A5–A7 no → reducir a «predictor + episodios + replay» y reformular el metabolismo como hipótesis secundaria.
   - A1–A4 fallan → detener la arquitectura y arreglar percepción/representación; no añadir módulos.
4. **Congelar la arquitectura entre experimentos.** Cada cambio exige motivo y nueva versión.
5. **Publicar también lo que falle.**

En una frase: **NÉMESIS merece investigarse como pregunta sobre asignación de recursos y estructura de memoria, no como promesa de una mente nueva.** El MVP dirá si esa pregunta tiene suelo firme. Si no lo tiene, sabremos exactamente qué no funciona y por qué.

---

## 13. Veredicto de la fase

**AUDITORÍA FINAL DE COHERENCIA ENTREGADA — FASE NO CERRADA**

Las contradicciones detectadas en la revisión del propietario (recuento de hallazgos, recuento neuronal, diseño estadístico, horizonte de H1, metabolismo, criterio de H2, confianza y procedencia, curiosidad, ciclo de vida físico, tiempo y calendario, bibliografía, checklist) están corregidas en la rama `audit/design-corrections-01`; el detalle está en `docs/review/RESIDUAL_REVIEW.md`. La auditoría final de coherencia añadió dieciocho correcciones más —criterio conjunto de H2, escala temporal derivada de 1×, potencia con t no central y Holm simulado, definición operativa de H1, reidentificación, refuerzo de E10, compactación que libera bytes, presupuestos de entrenamiento y de tasa de eventos, correspondencia MVP-brazos, suma única del calendario y SRC-0014—, la fase 4 otras dieciséis (validez estadística, protocolo temporal y persistencia) y la ronda de reconciliación diez más (procedimiento único de H1, rama CR′, desviaciones separadas, incertidumbre Monte Carlo, comparador único de H2, tamaños reconciliados, recuentos e inventario del PR) en `docs/review/FINAL_COHERENCE_REVIEW.md` §2, §6 y §9.

No se emite veredicto de aprobación. **Este documento no cierra la revisión ni autoriza a programar.** La fase queda abierta a la revisión explícita del propietario, y las decisiones del `docs/review/CLOSURE_REPORT.md` §11 siguen sin tomarse. Lo que sigue sin resolverse son las limitaciones del §11, en particular que la novedad no está establecida, que ninguna cifra ha sido medida, que la referencia ambigua no se resuelve en el MVP y que 33 de 35 fuentes no tienen DOI verificado.
