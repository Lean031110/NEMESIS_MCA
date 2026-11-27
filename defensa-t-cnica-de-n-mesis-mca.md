# DEFENSA TÉCNICA DE NÉMESIS MCA

Cierre del diseño. Responde a las diez preguntas de la sección 14 sin retórica promocional. Donde no hay evidencia, se dice.

---

## 1. ¿Qué tiene de diferente la arquitectura propuesta?

No propone un algoritmo de aprendizaje nuevo. Propone **tres decisiones de organización** y una forma de medirlas:

1. **El gasto cognitivo es una decisión de primera clase.** Recordar, predecir, planificar, preguntar y experimentar son operaciones con costo medido que compiten por un presupuesto, y la política de asignación se aprende. En la literatura, la sparsity se decide por arquitectura (MoE, poda) o por un router entrenado con la tarea; no como una política económica explícita del agente.
2. **La procedencia del conocimiento es un tipo, no un metadato decorativo.** `OBS/TOLD/INF/HYP/CONTRA` determina qué puede sostener una acción, cuánto vale verificarlo y cuánto pesa en la curiosidad. NELL tiene confianza y procedencia, pero no las usa para modular exploración en un agente encarnado.
3. **El crecimiento tiene que pagar su costo.** Un módulo se crea solo si una prueba estadística muestra mejora y esa mejora supera el costo declarado en RAM y latencia. Es una condición económica, no un umbral de error.

La diferencia, por tanto, es de **política y de contabilidad**, no de mecanismo neuronal. Si esas tres cosas no producen ventaja medible, NÉMESIS no tiene diferencia relevante.

---

## 2. ¿Qué componentes ya existen en otras investigaciones?

Casi todos. Y conviene decirlo sin rodeos:

| Componente de NÉMESIS | Ya existe en |
|---|---|
| Predictor latente | DreamerV3, World Models |
| Memoria episódica + replay | CLS, SRC, experiencia de replay |
| Grafo semántico con confianza | NELL, bases de conocimiento |
| Curiosidad por progreso | Oudeyer, IAC/R-IAC |
| Curiosidad por error de predicción | Pathak et al. |
| Gating modular disperso | MoE, Switch Transformer |
| Crecimiento por módulos | Progressive Networks, DEN, PackNet |
| Cuello de botella atencional | GWT/LIDA |
| DSL de habilidades | BPL, arquitecturas cognitivas clásicas |
| Consolidación offline | sueño/replay en redes |

La originalidad no está en las piezas. Está, si existe, en **la combinación y en el protocolo experimental**.

---

## 3. ¿Dónde está la posible contribución original?

Tres candidatas, ordenadas de más a menos defendible:

1. **Un protocolo que mide capacidad por unidad de recurso a lo largo del desarrollo**, con líneas base equivalentes y ablaciones por componente. La literatura reporta precisión o retorno; rara vez reporta “capacidad por milisegundo y por megabyte” en el mismo agente a lo largo de fases.
2. **La compuerta económica de crecimiento** con prueba estadística y techo duro, evaluada en un agente que aprende en línea. No hemos encontrado una implementación publicada de ese criterio exacto; eso no prueba novedad.
3. **La modulación de la curiosidad por procedencia y conflicto**, que convierte la resolución de contradicciones en una tarea de exploración con costo y valor.

Ninguna de las tres es un resultado. Son hipótesis con experimento asignado (E4, E6, E8).

---

## 4. ¿Qué problemas científicos intenta resolver?

- **Asignación de cómputo en un agente que aprende:** ¿cuánto procesar y en qué, cuando no hay una tarea única?
- **Crecimiento justificado:** ¿cuándo una capacidad nueva merece existir?
- **Persistencia sin interferencia** en un flujo sin fronteras de tarea.
- **Conocimiento con trazabilidad:** distinguir lo observado de lo contado y de lo inferido, y actuar en consecuencia.
- **Medición honesta de comprensión:** separar comportamiento aparente de modelo utilizable.

---

## 5. ¿Por qué podría ser más eficiente que una arquitectura convencional?

El argumento tiene tres partes y una advertencia:

- **Externalizar conocimiento** evita almacenarlo en pesos. Evidencia indirecta sólida: RETRO iguala modelos mucho mayores con 25× menos parámetros usando memoria recuperable.
- **No ejecutar lo innecesario** ahorra cómputo. Evidencia: MoE y activación condicional; el ahorro es real cuando el modelo es grande y la activación dispersa.
- **Redes pequeñas para percepción/predicción** reducen RAM y latencia. Es una consecuencia de diseño, no un resultado.

**Advertencia:** en un agente pequeño, la memoria estructurada y la recuperación también cuestan CPU y RAM. Si el índice y el grafo crecen, el ahorro puede desaparecer. **NÉMESIS podría ser más caro que una red pequeña con replay.** Ese es exactamente el resultado que E4/E9 deben detectar, y por eso el proyecto incluye la posibilidad de eliminarse a sí mismo por partes.

---

## 6. ¿Qué resultados necesitaríamos para demostrarlo?

En orden de importancia:

1. **H1:** mejora ≥ 30 % en la batería con crecimiento de parámetros ≤ 20 % y RAM ≤ 1 GB, en 10 semillas, con IC y corrección por comparaciones múltiples.
2. **H2:** capacidad por MU ≥ 15 % superior a “ejecutar todo” y a presupuesto fijo.
3. **H3:** ≥ 25 % más affordances descubiertas que novedad o azar, con costo ≤ 120 %.
4. **H4:** mejor retención y menos muestras que la versión sin procedencia.
5. **H5:** mejor retención con sueño que sin él, sin coste extra en vigilia.
6. **H6:** ≥ 70 % de módulos con Δ significativo y techo respetado.

Si solo se cumple H1 y H2, ya hay una contribución defendible: “el metabolismo aprendido mejora la eficiencia de un agente que aprende”. Si no se cumple ninguna, el resultado negativo también es útil: cierra una línea de diseño.

---

## 7. ¿Cuáles son las cinco mayores dificultades?

1. **Representación sin píxeles.** El percepto estructurado es barato, pero exige ingeniería de features. Si el codificador no captura lo relevante, nada aguas abajo funciona. Es el riesgo técnico número uno y no se resuelve con más módulos.
2. **Estabilidad–plasticidad.** El replay y la modularidad mitigan, no resuelven. En flujos sin fronteras, el olvido puede aparecer tarde y enmascarar mejoras tempranas.
3. **Formación de conceptos y generalización.** Pasar de episodios a esquemas útiles es donde la mayoría de los sistemas produce estereotipos. El criterio MDL ayuda, pero no garantiza conceptos correctos.
4. **Atribución causal del progreso.** Con un agente que cambia su propio comportamiento, aislar qué causó una mejora es estadísticamente difícil. Sin buenas ablaciones, el proyecto se autoengaña.
5. **La frontera comportamiento/comprensión.** Ninguna métrica actual distingue “predice bien” de “entiende”. El proyecto puede producir un agente que funcione y no saber por qué, o creer que entiende cuando solo memorizó rutinas.

---

## 8. ¿Qué deberíamos construir primero?

**El MVP del Documento 7, sin añadir nada.** Dos habitaciones, 14 objetos, 3 personajes, 8 acciones, 300 k parámetros, 25 ejecuciones de 10 h virtuales, seis semanas.

El MVP no construye la visión: construye el **instrumento** que dice si la visión tiene base. Si se empieza por el mundo completo o por el crecimiento modular, se gastarán meses sin saber si el fundamento existe.

Orden: puente → percepción → memoria episódica → predictor → semántica → metabolismo/curiosidad. Cada paso con su test.

---

## 9. ¿Qué partes conviene descartar por ser innecesarias?

| Descartar | Motivo |
|---|---|
| SNN como núcleo | coste en CPU, entrenamiento inestable, sin hardware |
| LLM como núcleo | coste, dependencia, no necesario para la hipótesis |
| Meta-learning de segundo orden (MAML) | caro, sin evidencia para este régimen |
| Inferencia activa completa | búsqueda de políticas demasiado costosa |
| HDC/VSA como sustrato | capacidad limitada; solo como índice, si se mide |
| Planificación profunda (>6 pasos) | el mundo y los objetivos no la requieren aún |
| Mundo 3D, voces, animación | no aportan a la pregunta |
| “Conciencia” o emociones simuladas | no medibles aquí; riesgo de antropomorfización |
| Romance/conflicto social grave | variables no medibles con rigor en esta fase |
| Métricas de “naturalidad” | no falsables |

Descartar no es renunciar para siempre: es no pagar hoy por algo que no responde la pregunta de hoy.

---

## 10. Probabilidad técnica y factores de riesgo

Estimaciones subjetivas, con razones. No son promesas.

| Resultado | Probabilidad [EST] | Razonamiento |
|---|---|---|
| MVP construido y ejecutando 25 corridas | 80 % | ingeniería conocida, alcance pequeño |
| MVP cumple A1–A4 (aprendizaje básico) | 65 % | tareas sencillas, predictor pequeño, datos limpios |
| MVP cumple A5–A7 (memoria/metabolismo/curiosidad aportan) | 35–45 % | es la parte no demostrada por la literatura |
| H1 sostenida en la campaña completa | 25–35 % | requiere que todo lo anterior se alinee |
| H2 (metabolismo supera presupuesto fijo) | 40 % | el bandit puede no superar un buen presupuesto fijo |
| H3 (LP supera novedad/azar) | 60 % | hay evidencia en robots, el dominio es más simple |
| Prototipo “funcional” en el sentido del MVP | 60–70 % | depende de disciplina de alcance, no de suerte |
| Comportamiento indistinguible de comprensión humana | ≈ 0 % | no es el objetivo y no hay mecanismo para ello |

**Factores de riesgo principales, en orden:** (1) representación/features; (2) coste real de la memoria; (3) olvido tardío; (4) autoengaño en la medición; (5) deriva de alcance.

Ninguno de estos riesgos se elimina con más arquitectura. Se gestionan con puertas de decisión y con la disposición a publicar resultados negativos.

---

## Recomendación técnica concreta

1. **No construir el mundo completo.** Construir el MVP “El Patio” en 6 semanas, con los 11 criterios de aceptación congelados.
2. **Medir antes de ampliar.** Ejecutar E10 (fuga), E9 (eficiencia), E4 (metabolismo) y E3 (curiosidad) antes de escribir una línea de crecimiento modular.
3. **Aceptar tres resultados posibles y actuar en consecuencia:**
   - Si A1–A7 pasan: continuar a F5/F6 y a la campaña de 10 semillas.
   - Si A1–A4 pasan pero A5–A7 no: reducir NÉMESIS a “predictor + memoria episódica + replay” y reformular la tesis del metabolismo como hipótesis secundaria.
   - Si A1–A4 fallan: detener la arquitectura y arreglar percepción/representación; no añadir módulos.
4. **Congelar la arquitectura entre experimentos.** Cada cambio exige motivo y nueva versión del documento.
5. **Publicar también lo que falle.** El valor del proyecto es la evidencia, no la narrativa.

En una frase: **NÉMESIS merece investigarse como pregunta sobre asignación de recursos y estructura de memoria, no como promesa de una mente nueva.** El MVP dirá en seis semanas si esa pregunta tiene suelo firme. Si no lo tiene, sabremos exactamente qué no funciona y por qué, que es más de lo que suele producirse en esta clase de proyectos.
