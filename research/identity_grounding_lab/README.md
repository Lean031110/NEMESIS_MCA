# Laboratorio de identidad persistente y grounding

**Estado:** experimento sintético, local y exploratorio. No forma parte del producto NÉMESIS y no modifica módulos canónicos. La evidencia de este laboratorio solo puede establecer que ciertos algoritmos funcionan en el generador declarado; no prueba reconocimiento humano, comprensión general ni funcionamiento en un mundo real.

## Pregunta

¿Puede un agente pequeño enlazar observaciones de la misma entidad y aprender referencias palabra–objeto usando únicamente características visibles, continuidad contextual y evidencia acumulada, mientras se abstiene cuando la observación no identifica de forma única una entidad?

El benchmark incluye **seis escenarios de identidad**: reconocimiento sencillo; cambios de apariencia; objetos visualmente indistinguibles; personajes parecidos con trayectorias distintas; reaparición tras episodios intermedios; y aprendizaje secuencial con prueba de retención antes y después de cuantizar recuerdos. `referencias_linguisticas` es un componente independiente de grounding referencial, no un escenario de identidad.

## Instalación y ejecución

Requiere Python 3.10 o posterior. No requiere paquetes de terceros, GPU, red, cuenta, modelo remoto ni licencia comercial. El `requirements.txt` es intencionalmente vacío: las dependencias de ejecución son solo la biblioteca estándar.

```bash
cd research/identity_grounding_lab
python3 -m pip install -r requirements.txt
PYTHONPATH=. python3 -m unittest discover -s tests -v
python3 -m identity_lab demo
python3 -m identity_lab run --seeds 11 23 37 41 59
```

Una vez disponible Python, los comandos anteriores se ejecutan sin red; no hay descarga de modelos ni lectura de assets externos. La salida por defecto queda en `results/`: corridas, resúmenes y manifiesto de identidad, más `language_runs.csv/json` y `language_summary.json` para el componente lingüístico independiente. Se puede cambiar el destino con `--out /ruta/de/salida`. Las semillas alternativas, por ejemplo `--seeds 7 13 29`, quedan registradas en cada fila y manifiesto.

Los datos de demostración se producen con `python3 -m identity_lab demo`. `data/demo_observations.jsonl` contiene el canal visible. `data/demo_evaluator_labels.jsonl` contiene verdad usada solo por el evaluador. Las líneas se alinean por índice, pero el código que recibe `Observation` nunca recibe el archivo evaluador. Los resultados de la campaña se generan para que la persona revisora pueda reproducirlos; no se presentan como datos empíricos del mundo real.

## Reglas de observabilidad

El paquete `Observation` incluye un vector numérico de once rasgos sintéticos, un contador de episodio local, una referencia opaca de la observación, posición y movimiento percibidos, fracción visible, recuento visible de candidatos parecidos y, cuando aplica, texto transcrito, gesto/gaze y características de los candidatos que efectivamente están en escena. No contiene ID persistente, clase verdadera, verdad de identidad, estado fuera de cámara, posición oculta ni resultado de acciones no ejecutadas.

`LabeledEvent` es una envoltura privada del evaluador que combina la observación con la etiqueta de verdad. La etiqueta solo se consulta después de la salida del agente al calcular métricas. Los seis escenarios de identidad se evalúan con la tarea de enlace. El componente de grounding referencial se mide por separado, porque su vector principal representa el promedio de la escena y no una entidad individual. El oráculo se ejecuta en una rama separada del evaluador y está excluido de `make_agent`; no es una opción implementable del producto.

## Sistemas comparados

- `sin_memoria`: no conserva asignaciones.
- `caracteristicas_manuales`: ponderación fija de rasgos de color; sin aprendizaje de la métrica.
- `prototipos`: centro incremental de características crudas, vecino más cercano y umbral.
- `memoria_temporal`: prototipo visual más continuidad de posición/movimiento observable, aplicada solo entre episodios contiguos.
- `embedding_aprendido`: escalado diagonal aprendido sin etiquetas desde pares de vistas aumentadas de entidades de entrenamiento disjuntas.
- `memoria_probabilistica`: memoria de prototipos con score tipo posterior y abstención explícita en candidatos visualmente indistinguibles. El score no se presupone calibrado; se calcula ECE.
- `identificacion_activa`: la variante probabilística pide otra vista en casos inciertos cuando existe una observación de seguimiento. El coste de la acción sintética se cuenta en la latencia del paso.
- `oraculo_evaluativo`: techo de enlace por identidad verdadera; no recibe métricas de capacidad y no es baseline válido de producto.

El “embedding aprendido” implementado es deliberadamente mínimo, lineal y diagonal; no es una CNN, Slot Attention ni un modelo contrastivo completo. Entrenar una red compacta queda para el siguiente experimento si esta versión justifica ese coste. El comparador temporal se añadió en una enmienda exploratoria tras detectar que la versión inicial almacenaba posición pero ningún agente la usaba; se limita a posición/movimiento efectivamente observados y su resultado no se presenta como hipótesis preregistrada de la campaña original.

## Interpretación

La decisión de identidad combina similitud y continuidad, pero la verdad de la simulación no atraviesa el adaptador. Una colisión entre dos entidades idénticas es inobservable por definición; si no hay evidencia distinguible, abstenerse es el comportamiento correcto, no un error de clasificación. En el protocolo v2, las abstenciones no se cuentan como falsas separaciones: quedan sin resolver, reducen la cobertura de pares y no suman verdaderos positivos al recall. La precisión selectiva se lee junto con cobertura, falsas fusiones y abstención.

El grounder lingüístico aplica dos guardas L2: rechaza candidatos cuya distancia euclídea mínima excede `1.0` y se abstiene si la diferencia entre los dos candidatos más cercanos es menor que `0.025`. La identificación activa informa por separado acciones solicitadas, seguimientos resueltos y seguimientos correctos; emitir una acción no se cuenta automáticamente como éxito.

Detalles del protocolo fijado antes de la campaña en [`EXPERIMENTS.md`](EXPERIMENTS.md); resultados medidos en [`RESULTS.md`](RESULTS.md); revisión científica en [`SOURCES.md`](SOURCES.md); interfaz futura en [`ARCHITECTURE_PROPOSAL.md`](ARCHITECTURE_PROPOSAL.md).
