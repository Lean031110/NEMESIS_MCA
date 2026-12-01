# NÉMESIS MCA — F0.2: Scenario Diversity & Baseline Error Analysis

## Alcance y reproducibilidad

F0.2 estudia por qué Baseline 0.2 pierde entidades en escenas variadas. No implementa tracking, CNN, MobileNet, Transformers, memoria, aprendizaje ni integración con Perception. Todo permanece local, offline-first y CPU-first.

La campaña de validación ejecutada usa `patio-scenario/0.2`, seeds `101,211,307,401,503,601`, 30 episodios, 10 frames de warm-up y 100 frames medidos por episodio. Las seeds y reglas son conocidas; por tanto, este corpus **no es una evaluación sellada**. El benchmark completo y la comparación están en `labs/patio-vision/results/f02/`.

## Generador y diversidad real

`SceneState.create()` ahora consume `composition` y controla separadamente `variant`, composición, tamaño, posición, color, ubicación inicial del agente, oclusores y dificultad. Las composiciones implementadas son:

| Composición | Intención geométrica | Episodios | Precision media | Recall medio | IoU medio |
|---|---|---:|---:|---:|---:|
| dispersed | Objetos separados entre habitación y patio | 5 | 0.700 | 0.800 | 0.626 |
| grouped | Objetos próximos sin solapamiento accidental | 5 | 0.400 | 0.400 | 0.000 |
| congested | Muchos objetos en espacio reducido | 5 | 0.657 | 0.657 | 0.367 |
| overlap | Solapamiento intencional explícito | 5 | 0.800 | 0.800 | 0.000 |
| occluders | Cajas y plantas bloqueando objetivos | 5 | 0.288 | 0.288 | 0.288 |
| mixed | Mezcla de tamaños, formas y zonas | 5 | 0.582 | 0.518 | 0.554 |

La campaña contiene **24 hashes geométricos únicos** en 30 episodios. Las seis composiciones producen seis hashes distintos en una prueba controlada con la misma seed. La repetición de hashes en la campaña ampliada es esperable: algunas combinaciones cambian color, agente u otros parámetros no incluidos en la geometría, y el generador conserva posiciones seguras ante bordes y paredes.

Las invariantes se comprobaron en una matriz de 6 composiciones × 5 seeds × 4 variantes de posición × 3 tamaños × 3 dificultades. No hubo objetos fuera del mundo, objetos sobre paredes ni colisiones accidentales. La composición `overlap` conserva colisiones intencionales y las demás las rechazan. Un cambio exclusivo de color conserva `layout_hash` y un cambio de posición produce un hash diferente en el caso controlado.

## Baseline 0 y mapa privado de errores

Baseline 0.2 sigue congelado como comparador: segmenta bytes PPM RGB recuperados por el sensor, usa componentes conectados sobre píxeles no pertenecientes al fondo y no recibe rutas, truth, IDs internos ni coordenadas del mundo.

El evaluator genera en `private/summary.json` un diagnóstico por entidad visible con categoría verdadera, visibilidad, área visible, bounding box de referencia, predicción asociada, IoU, falso negativo, fragmentación, fusión, recorte, transparencia, área insuficiente y posible confusión con fondo. Esa información no se incluye en `sensor/observations.jsonl` ni se entrega al baseline.

En los 30 episodios y frames medidos se registraron estas causas etiquetadas:

| Causa | Conteo de etiquetas |
|---|---:|
| Falso negativo | 852 |
| Oclusión parcial | 902 |
| Área visible pequeña | 699 |
| Transparencia | 23 |

Las etiquetas no son mutuamente excluyentes. El conteo confirma que la baja cobertura no debe atribuirse sólo a color: la oclusión parcial y la superficie visible pequeña dominan el diagnóstico observado. La agrupación y la oclusión son las condiciones con peores promedios; `occluders` es la más difícil en esta campaña.

La métrica `coverage` fue redefinida como la fracción de entidades del mundo que poseen una caja raster visible en el frame: `visible_truth_entities / total_world_entities`. Ya no representa el cociente de regiones predichas por truth, que no era una cobertura estadística interpretable.

## Variante candidata

Se implementó una única variante independiente: `Baseline0Candidate`, que separa componentes conectados por color exacto en lugar de unir todos los píxeles que no son fondo. La hipótesis es que puede reducir fusiones entre colores distintos; no intenta resolver oclusión, escala o falta de superficie.

Ambos algoritmos consumen los mismos bytes y la misma observación. En una comparación exploratoria de 30 escenas de un frame, las medianas fueron:

| Algoritmo | Precision mediana | Recall mediano | IoU mediano |
|---|---:|---:|---:|
| Baseline0.2 | 1.000 | 1.000 | 0.000 |
| Baseline0Candidate | 1.000 | 1.000 | 0.000 |

Este resultado no constituye una mejora convincente: la variante no mejora precision, recall ni IoU. Se conserva como comparador experimental y no reemplaza Baseline 0. La comparación de un frame por escena es evidencia preliminar; el benchmark F0.2 completo reporta el baseline original y la variante no debe presentarse como superior.

## Resultados agregados y coste

Para el baseline original en la campaña F0.2 completa:

- precision mediana: `0.6515748031`;
- recall mediano: `0.9015748031`;
- IoU medio mediano: `0.0`;
- p95 de render mediano: `0.0026245509 s`;
- p95 de percepción mediano: `0.0032551497 s`;
- render-FPS mediano: `391.3999`;
- pipeline-FPS mediano: `175.0628`;
- CPU render mediana: `0.2555132 s`;
- CPU percepción mediana: `0.3177250 s`;
- evaluator mediano: `0.0181192 s`;
- RSS mediana: `23,003,136 bytes` en esta ejecución Linux.

La variante por color es una segunda pasada de componentes conectados y permanece CPU-only. No se observó una ganancia métricamente convincente que justifique sustituir el baseline.

## Defectos puntuales corregidos

1. El fondo respeta la semántica acordada: sólo se rasterizan celdas dentro del alcance/FOV; las celdas no visibles permanecen en `void`, las paredes se rasterizan como pared y la línea de visión bloquea objetos detrás de paredes u objetos opacos. Se conserva una prueba pixel-level para pared y caja opaca.
2. La máscara de la llave corrigió la condición de dientes, que antes era una disyunción solapada (`u < .72 or u > .52`) y conservaba casi todo el intervalo horizontal. Ahora los dientes ocupan dos bandas explícitas.
3. `coverage` tiene una definición estadística explícita en cada frame.
4. RSS es opcional: `resource` se importa con fallback; en plataformas sin ese módulo el resultado es `null` y el runner no falla.
5. Se añadieron pruebas de diversidad, hashes, colisiones intencionales/accidentales, candidato y aislamiento del diagnóstico.

## Qué aprendimos y qué no resolvemos

Baseline 0 hace bien la recuperación validada de bytes, la segmentación explicable de regiones grandes y la medición reproducible bajo un contrato sensorial estricto. No puede separar de forma fiable entidades tocándose, reconstruir entidades parcialmente ocultas, identificar clases semánticas ni recuperar objetos cuya superficie visible es demasiado pequeña. El candidato por color sólo ataca fusiones entre colores distintos y no resuelve las causas dominantes medidas.

Siguen abiertas la segmentación subcelda fina, la clasificación semántica, la atribución de fragmentación/fusión en escenas más complejas, una partición de validación independiente de las reglas conocidas y una evaluación candidata de mayor duración. Estas tareas no autorizan todavía tracking ni módulos neuronales.

## Artefactos

- `labs/patio-vision/results/f02/benchmark.json`: configuración, hashes, resultados por episodio y agregados.
- `labs/patio-vision/results/f02/candidate-comparison.json`: comparación con las mismas observaciones.
- `labs/patio-vision/results/f02/README.json`: manifiesto de campaña y advertencia de no-sellado.
