# Resultados: laboratorio de identidad persistente y grounding

**Campaña final, 2026-11-29.** Veredicto del spike: **NO-GO PARA INTEGRAR EN NÉMESIS; GO LIMITADO PARA CONTINUAR LA INVESTIGACIÓN AISLADA CON PERCEPCIÓN RENDERIZADA.** En el generador sintético, memorias pequeñas enlazan correctamente observaciones sencillas y el comparador temporal separa trayectorias parecidas. Ningún enfoque resulta robusto a la vez frente a cambio de apariencia, reaparición y falsas fusiones. La memoria probabilística se abstiene ante gemelos indistinguibles, pero esa seguridad no se generaliza a los otros escenarios difíciles.

El veredicto no es una aprobación ni un resultado confirmatorio. El prompt adjunto no especifica un menú literal de veredictos ni incluye diez preguntas finales específicas del spike; por eso las diez respuestas al final son preguntas operativas formuladas a partir de sus requisitos, no citas atribuidas al prompt. El veredicto operativo aquí es una decisión de alcance: no integrar este prototipo; conservarlo como laboratorio y exigir una validación visual más realista.

## Diseño y alcance de la campaña

La campaña primaria usó las semillas **11, 23, 37, 41 y 59**. Se ejecutaron seis escenarios de identidad, ocho agentes por escenario y seed (**240 filas**); el séptimo escenario, grounding referencial lingüístico, se midió aparte (**5 corridas**). Los ocho métodos fueron sin memoria, características manuales, prototipos, memoria temporal, embedding diagonal aprendido sin etiquetas, memoria probabilística, identificación activa y oráculo evaluativo. El oráculo usa la verdad solo dentro del evaluador y no es un baseline desplegable.

Los resultados son sintéticos y exploratorios. Se muestran medias y desviación estándar muestral (`n=5`) entre seeds; no se hacen pruebas confirmatorias ni inferencia de significancia. La partición del ajuste del embedding usa entidades distintas de las de evaluación. Se repitió la campaña de cinco seeds en el entorno limpio: las métricas deterministas coincidieron exactamente; tiempos y RSS no se consideran deterministas. Además, se corrieron seeds de control `7, 13, 29` en una salida temporal separada, no mezclada con las estadísticas primarias.

La suite final pasó **14/14 pruebas** tanto en el entorno normal como en un entorno virtual limpio. `requirements.txt` no declara paquetes externos; la instalación se probó con `pip --no-index`, y pruebas/corridas se ejecutaron con conexiones de sockets bloqueadas. El manifiesto registra Python, plataforma y hashes de código. La campaña se puede reproducir así:

```bash
cd research/identity_grounding_lab
python3 -m pip install -r requirements.txt
PYTHONPATH=. python3 -m unittest discover -s tests -v
python3 -m identity_lab run --seeds 11 23 37 41 59
```

Las tres enmiendas exploratorias se conservaron en el protocolo. `ADD-01` incorporó continuidad temporal antes de la campaña final. `ADD-02` retiró el percepto agregado de la escena lingüística del puntaje de identidad: ese vector es promedio de candidatos, no la observación de un individuo. `ADD-03` corrigió el subexperimento secuencial para que, sin vista de seguimiento disponible, la política activa registre una hipótesis provisional en vez de descartar esa observación. Los artefactos piloto anteriores a `ADD-02/03` quedan obsoletos y no se interpretan.

En las tablas, cada celda muestra **media ± desviación estándar entre seeds**. `FM` es la tasa de enlaces falsos entre identidades diferentes y `FM n` es su recuento medio por corrida; `FS` es la tasa de separaciones falsas de pares de la misma identidad. La precisión y el recall son métricas pareadas. La precisión selectiva solo mide decisiones de reidentificación aceptadas. `Retención` es el proxy descrito en `EXPERIMENTS.md`; `1.er enlace` es la posición de la primera reidentificación aceptada, no una afirmación de aprendizaje universal. `ECE` es descriptivo y no valida calibración. La tasa de abstención se refiere a observaciones sin asignación.

## Resultados por escenario y agente

Las tasas se expresan en porcentaje. ECE y retención son fracciones de 0 a 1. `FM n` deja visible cuántas fusiones falsas ocurrieron, además de su tasa. El oráculo debe leerse como techo evaluativo solamente.

### `reconocimiento_sencillo`

| Agente | Precisión % | Recall % | Fusiones falsas % | Fusiones falsas n | Separaciones falsas % | Abstención % | Precisión selectiva % | Retención | 1.er enlace (obs.) | Acciones | ECE |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| sin_memoria | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 100.0 ± 0.0 | 100.0 ± 0.0 | 0.0 ± 0.0 | 0.000 ± 0.000 | 16.0 ± 0.0 | 0.0 ± 0.0 | 0.000 ± 0.000 |
| caracteristicas_manuales | 100.0 ± 0.0 | 100.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 100.0 ± 0.0 | 1.000 ± 0.000 | 5.0 ± 0.0 | 0.0 ± 0.0 | 0.155 ± 0.013 |
| prototipos | 100.0 ± 0.0 | 100.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 100.0 ± 0.0 | 1.000 ± 0.000 | 5.0 ± 0.0 | 0.0 ± 0.0 | 0.104 ± 0.008 |
| memoria_temporal | 42.7 ± 12.8 | 85.0 ± 10.5 | 30.8 ± 12.3 | 29.6 ± 11.8 | 15.0 ± 10.5 | 0.0 ± 0.0 | 24.6 ± 22.7 | 0.850 ± 0.105 | 2.8 ± 0.8 | 0.0 ± 0.0 | 0.361 ± 0.085 |
| embedding_aprendido | 100.0 ± 0.0 | 100.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 100.0 ± 0.0 | 1.000 ± 0.000 | 5.0 ± 0.0 | 0.0 ± 0.0 | 0.074 ± 0.005 |
| memoria_probabilistica | 49.3 ± 14.6 | 100.0 ± 0.0 | 30.0 ± 18.3 | 28.8 ± 17.5 | 0.0 ± 0.0 | 0.0 ± 0.0 | 36.3 ± 13.5 | 1.000 ± 0.000 | 3.0 ± 0.7 | 0.0 ± 0.0 | 0.243 ± 0.121 |
| identificacion_activa | 49.3 ± 14.6 | 100.0 ± 0.0 | 30.0 ± 18.3 | 28.8 ± 17.5 | 0.0 ± 0.0 | 0.0 ± 0.0 | 36.3 ± 13.5 | 1.000 ± 0.000 | 3.0 ± 0.7 | 0.0 ± 0.0 | 0.243 ± 0.121 |
| oraculo_evaluativo | 100.0 ± 0.0 | 100.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 100.0 ± 0.0 | 1.000 ± 0.000 | 1.0 ± 0.0 | 0.0 ± 0.0 | 0.000 ± 0.000 |

### `cambios_apariencia`

| Agente | Precisión % | Recall % | Fusiones falsas % | Fusiones falsas n | Separaciones falsas % | Abstención % | Precisión selectiva % | Retención | 1.er enlace (obs.) | Acciones | ECE |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| sin_memoria | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 100.0 ± 0.0 | 100.0 ± 0.0 | 0.0 ± 0.0 | 0.000 ± 0.000 | 40.0 ± 0.0 | 0.0 ± 0.0 | 0.000 ± 0.000 |
| caracteristicas_manuales | 80.1 ± 12.2 | 42.5 ± 6.5 | 1.2 ± 0.8 | 8.6 ± 5.6 | 57.5 ± 6.5 | 0.0 ± 0.0 | 77.0 ± 14.7 | 0.425 ± 0.065 | 8.6 ± 3.2 | 0.0 ± 0.0 | 0.250 ± 0.097 |
| prototipos | 44.2 ± 10.6 | 52.0 ± 9.7 | 7.9 ± 3.1 | 55.2 ± 21.4 | 48.0 ± 9.7 | 0.0 ± 0.0 | 31.9 ± 11.4 | 0.520 ± 0.097 | 5.0 ± 2.5 | 0.0 ± 0.0 | 0.294 ± 0.086 |
| memoria_temporal | 40.2 ± 19.1 | 68.5 ± 24.8 | 12.9 ± 6.2 | 90.4 ± 43.1 | 31.5 ± 24.8 | 0.0 ± 0.0 | 24.9 ± 20.1 | 0.685 ± 0.248 | 3.6 ± 2.1 | 0.0 ± 0.0 | 0.344 ± 0.094 |
| embedding_aprendido | 42.5 ± 14.7 | 69.0 ± 14.3 | 13.1 ± 8.9 | 91.4 ± 62.6 | 31.0 ± 14.3 | 0.0 ± 0.0 | 28.4 ± 20.8 | 0.690 ± 0.143 | 4.6 ± 3.1 | 0.0 ± 0.0 | 0.358 ± 0.095 |
| memoria_probabilistica | 30.9 ± 12.4 | 79.5 ± 14.4 | 26.1 ± 20.4 | 182.6 ± 142.6 | 20.5 ± 14.4 | 0.0 ± 0.0 | 9.9 ± 11.1 | 0.795 ± 0.144 | 3.6 ± 2.1 | 0.0 ± 0.0 | 0.258 ± 0.165 |
| identificacion_activa | 24.6 ± 11.3 | 85.0 ± 10.5 | 38.7 ± 25.3 | 270.6 ± 177.0 | 15.0 ± 10.5 | 0.0 ± 0.0 | 10.1 ± 8.7 | 0.850 ± 0.105 | 2.6 ± 0.9 | 5.4 ± 2.1 | 0.302 ± 0.112 |
| oraculo_evaluativo | 100.0 ± 0.0 | 100.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 100.0 ± 0.0 | 1.000 ± 0.000 | 1.0 ± 0.0 | 0.0 ± 0.0 | 0.000 ± 0.000 |

### `indistinguibles`

| Agente | Precisión % | Recall % | Fusiones falsas % | Fusiones falsas n | Separaciones falsas % | Abstención % | Precisión selectiva % | Retención | 1.er enlace (obs.) | Acciones | ECE |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| sin_memoria | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 100.0 ± 0.0 | 100.0 ± 0.0 | 0.0 ± 0.0 | 0.000 ± 0.000 | 12.0 ± 0.0 | 0.0 ± 0.0 | 0.000 ± 0.000 |
| caracteristicas_manuales | 44.0 ± 7.5 | 39.3 ± 14.0 | 40.0 ± 6.4 | 14.4 ± 2.3 | 60.7 ± 14.0 | 0.0 ± 0.0 | 9.2 ± 10.3 | 0.393 ± 0.140 | 3.0 ± 1.0 | 0.0 ± 0.0 | 0.551 ± 0.092 |
| prototipos | 47.2 ± 6.5 | 54.0 ± 11.2 | 50.0 ± 7.9 | 18.0 ± 2.8 | 46.0 ± 11.2 | 0.0 ± 0.0 | 10.0 ± 12.2 | 0.540 ± 0.112 | 2.6 ± 0.5 | 0.0 ± 0.0 | 0.653 ± 0.112 |
| memoria_temporal | 45.5 ± 0.0 | 100.0 ± 0.0 | 100.0 ± 0.0 | 36.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 1.000 ± 0.000 | 2.0 ± 0.0 | 0.0 ± 0.0 | 0.713 ± 0.015 |
| embedding_aprendido | 46.4 ± 4.4 | 82.7 ± 25.5 | 80.0 ± 27.4 | 28.8 ± 9.9 | 17.3 ± 25.5 | 0.0 ± 0.0 | 6.0 ± 13.4 | 0.827 ± 0.255 | 2.4 ± 0.5 | 0.0 ± 0.0 | 0.616 ± 0.141 |
| memoria_probabilistica | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 100.0 ± 0.0 | 100.0 ± 0.0 | 0.0 ± 0.0 | 0.000 ± 0.000 | 12.0 ± 0.0 | 0.0 ± 0.0 | 0.000 ± 0.000 |
| identificacion_activa | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 100.0 ± 0.0 | 100.0 ± 0.0 | 0.0 ± 0.0 | 0.000 ± 0.000 | 12.0 ± 0.0 | 0.0 ± 0.0 | 0.000 ± 0.000 |
| oraculo_evaluativo | 100.0 ± 0.0 | 100.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 100.0 ± 0.0 | 1.000 ± 0.000 | 1.0 ± 0.0 | 0.0 ± 0.0 | 0.000 ± 0.000 |

### `personajes_parecidos`

| Agente | Precisión % | Recall % | Fusiones falsas % | Fusiones falsas n | Separaciones falsas % | Abstención % | Precisión selectiva % | Retención | 1.er enlace (obs.) | Acciones | ECE |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| sin_memoria | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 100.0 ± 0.0 | 100.0 ± 0.0 | 0.0 ± 0.0 | 0.000 ± 0.000 | 20.0 ± 0.0 | 0.0 ± 0.0 | 0.000 ± 0.000 |
| caracteristicas_manuales | 45.8 ± 1.4 | 41.6 ± 17.5 | 44.0 ± 17.2 | 44.0 ± 17.2 | 58.4 ± 17.5 | 0.0 ± 0.0 | 8.2 ± 5.2 | 0.416 ± 0.175 | 3.0 ± 1.2 | 0.0 ± 0.0 | 0.564 ± 0.047 |
| prototipos | 45.6 ± 1.1 | 51.8 ± 9.2 | 55.2 ± 7.2 | 55.2 ± 7.2 | 48.2 ± 9.2 | 0.0 ± 0.0 | 4.4 ± 6.1 | 0.518 ± 0.092 | 2.2 ± 0.4 | 0.0 ± 0.0 | 0.671 ± 0.059 |
| memoria_temporal | 100.0 ± 0.0 | 100.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 100.0 ± 0.0 | 1.000 ± 0.000 | 3.0 ± 0.0 | 0.0 ± 0.0 | 0.242 ± 0.024 |
| embedding_aprendido | 47.0 ± 1.1 | 82.4 ± 25.2 | 83.2 ± 23.7 | 83.2 ± 23.7 | 17.6 ± 25.2 | 0.0 ± 0.0 | 2.2 ± 5.0 | 0.824 ± 0.252 | 2.2 ± 0.4 | 0.0 ± 0.0 | 0.669 ± 0.079 |
| memoria_probabilistica | 47.4 ± 0.0 | 100.0 ± 0.0 | 100.0 ± 0.0 | 100.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 1.000 ± 0.000 | 2.0 ± 0.0 | 0.0 ± 0.0 | 0.708 ± 0.002 |
| identificacion_activa | 47.4 ± 0.0 | 100.0 ± 0.0 | 100.0 ± 0.0 | 100.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 1.000 ± 0.000 | 2.0 ± 0.0 | 0.0 ± 0.0 | 0.708 ± 0.002 |
| oraculo_evaluativo | 100.0 ± 0.0 | 100.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 100.0 ± 0.0 | 1.000 ± 0.000 | 1.0 ± 0.0 | 0.0 ± 0.0 | 0.000 ± 0.000 |

### `reaparicion`

| Agente | Precisión % | Recall % | Fusiones falsas % | Fusiones falsas n | Separaciones falsas % | Abstención % | Precisión selectiva % | Retención | 1.er enlace (obs.) | Acciones | ECE |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| sin_memoria | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 100.0 ± 0.0 | 100.0 ± 0.0 | 0.0 ± 0.0 | 0.000 ± 0.000 | 24.0 ± 0.0 | 0.0 ± 0.0 | 0.000 ± 0.000 |
| caracteristicas_manuales | 95.6 ± 9.9 | 41.7 ± 14.1 | 0.2 ± 0.4 | 0.4 ± 0.9 | 58.3 ± 14.1 | 0.0 ± 0.0 | 95.6 ± 9.9 | 0.417 ± 0.141 | 10.0 ± 1.0 | 0.0 ± 0.0 | 0.410 ± 0.053 |
| prototipos | 49.1 ± 16.3 | 53.3 ± 13.0 | 5.7 ± 3.0 | 14.4 ± 7.5 | 46.7 ± 13.0 | 0.0 ± 0.0 | 36.5 ± 18.5 | 0.533 ± 0.130 | 4.8 ± 3.1 | 0.0 ± 0.0 | 0.269 ± 0.116 |
| memoria_temporal | 23.8 ± 18.3 | 55.8 ± 14.9 | 27.0 ± 19.4 | 68.0 ± 48.8 | 44.2 ± 14.9 | 0.0 ± 0.0 | 20.8 ± 22.2 | 0.558 ± 0.149 | 3.0 ± 1.4 | 0.0 ± 0.0 | 0.365 ± 0.080 |
| embedding_aprendido | 38.7 ± 7.4 | 65.0 ± 18.1 | 10.6 ± 5.9 | 26.8 ± 14.8 | 35.0 ± 18.1 | 0.0 ± 0.0 | 19.4 ± 16.2 | 0.650 ± 0.181 | 3.0 ± 1.0 | 0.0 ± 0.0 | 0.432 ± 0.104 |
| memoria_probabilistica | 25.3 ± 6.6 | 83.3 ± 13.2 | 27.1 ± 17.1 | 68.4 ± 43.2 | 16.7 ± 13.2 | 0.0 ± 0.0 | 10.3 ± 9.6 | 0.833 ± 0.132 | 2.6 ± 0.9 | 0.0 ± 0.0 | 0.248 ± 0.153 |
| identificacion_activa | 24.1 ± 6.5 | 78.3 ± 7.5 | 26.3 ± 13.5 | 66.4 ± 34.1 | 21.7 ± 7.5 | 0.0 ± 0.0 | 7.3 ± 13.7 | 0.783 ± 0.075 | 2.6 ± 0.5 | 4.6 ± 0.9 | 0.325 ± 0.069 |
| oraculo_evaluativo | 100.0 ± 0.0 | 100.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 100.0 ± 0.0 | 1.000 ± 0.000 | 1.0 ± 0.0 | 0.0 ± 0.0 | 0.000 ± 0.000 |

### `aprendizaje_secuencial`

| Agente | Precisión % | Recall % | Fusiones falsas % | Fusiones falsas n | Separaciones falsas % | Abstención % | Precisión selectiva % | Retención | 1.er enlace (obs.) | Acciones | ECE |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| sin_memoria | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 100.0 ± 0.0 | 100.0 ± 0.0 | 0.0 ± 0.0 | 0.000 ± 0.000 | 40.0 ± 0.0 | 0.0 ± 0.0 | 0.000 ± 0.000 |
| caracteristicas_manuales | 70.2 ± 13.3 | 48.3 ± 8.3 | 1.4 ± 0.7 | 10.2 ± 5.0 | 51.7 ± 8.3 | 0.0 ± 0.0 | 73.7 ± 8.6 | 0.700 ± 0.209 | 2.4 ± 0.5 | 0.0 ± 0.0 | 0.238 ± 0.064 |
| prototipos | 34.5 ± 7.9 | 58.8 ± 9.6 | 7.5 ± 1.7 | 55.0 ± 12.4 | 41.2 ± 9.6 | 0.0 ± 0.0 | 37.7 ± 7.2 | 0.350 ± 0.224 | 2.2 ± 0.4 | 0.0 ± 0.0 | 0.247 ± 0.058 |
| memoria_temporal | 14.8 ± 3.9 | 80.4 ± 6.8 | 31.8 ± 7.8 | 232.8 ± 57.4 | 19.6 ± 6.8 | 0.0 ± 0.0 | 15.8 ± 1.3 | 0.000 ± 0.000 | 2.0 ± 0.0 | 0.0 ± 0.0 | 0.389 ± 0.022 |
| embedding_aprendido | 20.1 ± 3.2 | 77.1 ± 18.2 | 20.1 ± 3.7 | 147.2 ± 27.4 | 22.9 ± 18.2 | 0.0 ± 0.0 | 29.3 ± 6.5 | 0.150 ± 0.224 | 2.0 ± 0.0 | 0.0 ± 0.0 | 0.292 ± 0.037 |
| memoria_probabilistica | 14.7 ± 3.4 | 91.2 ± 5.8 | 36.6 ± 9.8 | 267.8 ± 71.4 | 8.8 ± 5.8 | 0.0 ± 0.0 | 18.7 ± 5.6 | 0.050 ± 0.112 | 2.0 ± 0.0 | 0.0 ± 0.0 | 0.276 ± 0.068 |
| identificacion_activa | 14.7 ± 3.4 | 91.2 ± 5.8 | 36.6 ± 9.8 | 267.8 ± 71.4 | 8.8 ± 5.8 | 0.0 ± 0.0 | 18.7 ± 5.6 | 0.050 ± 0.112 | 2.0 ± 0.0 | 0.0 ± 0.0 | 0.276 ± 0.068 |
| oraculo_evaluativo | 100.0 ± 0.0 | 100.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 100.0 ± 0.0 | 1.000 ± 0.000 | 1.0 ± 0.0 | 0.0 ± 0.0 | 0.000 ± 0.000 |

## Grounding referencial independiente

Hubo 4 demostraciones observadas de gaze y 5 consultas por seed. En las cinco seeds se resolvieron 20 de 25 consultas; 19 fueron correctas y las cinco consultas con dos candidatos idénticos se abstuvieron. La exactitud condicional fue **95.0 ± 11.2 %**, con cobertura **80.0 %**. Por tanto, el criterio piloto de exactitud condicional ≥80 % y abstención ante duplicados se cumplió en este set. Esto solo prueba asociación incremental entre palabras sintéticas, gaze y vectores numéricos; no prueba ASR, lenguaje composicional, pragmática ni transferencia a vocabulario nuevo. Los resultados están en `language_runs.csv/json`, no se copian a los agentes de identidad.

## Coste, memoria y compresión

La tabla de coste promedia las 30 combinaciones escenario-seed por agente; la desviación es entre esas corridas y, por ello, descriptiva y no una comparación confirmatoria. La latencia p95 listada es el promedio de los p95 por corrida, no un cuantil conjunto de todas las observaciones. La memoria por entidad es un **payload lógico estimado**, no bytes medidos en SQLite ni consumo de heap. No se usa SQLite en este spike.

| Agente | Latencia p95 (ms) | CPU por observación (ms) | Bytes lógicos por entidad (estimación) |
|---|---:|---:|---:|
| sin_memoria | 0.0021 ± 0.0013 | 0.0013 ± 0.0001 | 0.0 ± 0.0 |
| caracteristicas_manuales | 0.0336 ± 0.0163 | 0.0238 ± 0.0095 | 200.0 ± 0.0 |
| prototipos | 0.0246 ± 0.0087 | 0.0190 ± 0.0058 | 200.0 ± 0.0 |
| memoria_temporal | 0.0222 ± 0.0066 | 0.0181 ± 0.0051 | 200.0 ± 0.0 |
| embedding_aprendido | 0.0216 ± 0.0079 | 0.0165 ± 0.0047 | 200.0 ± 0.0 |
| memoria_probabilistica | 0.0173 ± 0.0064 | 0.0143 ± 0.0056 | 166.7 ± 75.8 |
| identificacion_activa | 0.0186 ± 0.0080 | 0.0148 ± 0.0058 | 166.7 ± 75.8 |

El pico RSS del **proceso completo** promedió **18.76 MiB** (rango 18.40–19.03 MiB). Es una medición del intérprete/proceso compartido y no se atribuye a un agente. El entrenamiento del escalado diagonal se cronometró aparte; no incluye generación ni evaluación. Son microbenchmarks en Linux aarch64, sensibles al entorno, y no demuestran coste de producción.

La cuantización de centros a 4 bits por dimensión se midió como payload lógico. En el flujo secuencial:

| Agente | Bytes antes → después | Reducción lógica | Retención antes → después | Cambio de retención |
|---|---:|---:|---:|---:|
| caracteristicas_manuales | 3760 → 740 | 80.3 ± 0.3 % | 0.700 → 0.700 | +0.000 ± 0.000 |
| prototipos | 2040 → 482 | 76.3 ± 0.7 % | 0.350 → 0.350 | +0.000 ± 0.000 |
| memoria_temporal | 640 → 272 | 57.1 ± 3.3 % | 0.000 → 0.000 | +0.000 ± 0.000 |
| embedding_aprendido | 1320 → 374 | 71.3 ± 2.5 % | 0.150 → 0.200 | +0.050 ± 0.112 |
| memoria_probabilistica | 680 → 278 | 57.1 ± 9.6 % | 0.050 → 0.100 | +0.050 ± 0.112 |
| identificacion_activa | 680 → 278 | 57.1 ± 9.6 % | 0.050 → 0.100 | +0.050 ± 0.112 |

La reducción lógica supera el umbral piloto del 50 % en todos los agentes que guardaron memoria. No se observa pérdida de retención en estas cinco corridas; algunos cambios de +0,05 en una prueba de cuatro consultas no deben interpretarse como mejora por cuantización. El resultado no verifica reducción real de SQLite, RSS ni costes de serialización. `memoria_temporal` no retuvo correctamente ninguna de las cuatro reapariciones secuenciales, antes ni después; la compresión no arregla su fallo de retención.

## Criterios fijados antes de observar la campaña

| Criterio del protocolo | Resultado |
|---|---|
| Caso sencillo: precisión selectiva ≥0,90, recall ≥0,80, FM ≤0,05 y abstención ≤0,20 | **Cumplido** por rasgos manuales, prototipos y embedding. No es evidencia de robustez: el escenario es deliberadamente fácil. |
| Cambio de apariencia y reaparición: recall ≥0,60 y FM ≤0,10 | **No cumplido conjuntamente** por ningún método en ambos escenarios. El embedding en reaparición llega a recall 0,65, pero FM media 0,106; los métodos con más recall en reaparición muestran FM aún mayor. |
| Gemelos indistinguibles: memoria probabilística se abstiene en todas las observaciones ambiguas | **Cumplido** por `memoria_probabilistica` e `identificacion_activa`: abstención 100 %, cero fusiones falsas. Es seguridad por abstención, no reconocimiento; el recall es cero. `memoria_temporal` fusionó las identidades en todas las parejas. |
| Grounding: exactitud condicional ≥0,80 y abstención ante duplicados | **Cumplido**: 0,95 ± 0,112 de exactitud condicional, cobertura 0,80 y cinco de cinco duplicados ambiguos abstendidos. |
| Embedding: ganar ≥0,05 de recall en ≥2 escenarios difíciles sin aumentar FM >0,02 | **No cumplido**: el recall sube en varios escenarios, pero FM aumenta más de 0,02 en todos los contrastes difíciles relevantes. En apariencia, la diferencia pareada fue +0,170 de recall y +0,052 de FM; en reaparición, +0,117 y +0,049. |
| Identificación activa: ganar ≥0,05 de recall y emitir acciones informativas | **Parcial**: en cambio de apariencia sube +0,055 frente a la memoria probabilística y emite 5,4 acciones por corrida; en reaparición el recall baja 0,050. En cambio de apariencia, además, FM sube +0,126. No se justifica como política segura general. |
| ADD-01 temporal: trayectorias parecidas y límites en cambios/reaparición | **Parcial**: en `personajes_parecidos` obtuvo recall 1,00 y FM 0,00. En `cambios_apariencia` no pierde recall contra prototipos, pero FM 0,129 excede 0,10. En `reaparicion` recall 0,558 y FM 0,270; falla. |
| Compresión: reducir ≥50 % con caída de retención ≤0,05 | **Cumplido solo sobre el proxy lógico del set**: reducción 57,1–80,3 % para agentes con memoria y sin caída observada. No se midió almacenamiento físico. |
| Calibración: informar ECE sin decisión con cinco seeds | **Descriptivo solamente**: ECE varía ampliamente. ECE=0 en métodos que no aceptan ningún enlace no equivale a buena calibración. |

## Lectura de los fallos

Las métricas muestran el intercambio central del spike: aceptar más enlaces eleva el recall, pero en escenas ambiguas puede unir identidades distintas. El embedding diagonal recupera más pares que los prototipos en los escenarios difíciles, aunque aumenta las fusiones falsas. La memoria probabilística expresa incertidumbre de manera útil cuando los gemelos son explícitamente detectables, pero su regla no evita fusiones en trayectorias parecidas o apariencias cambiantes. El comparador temporal es el único que resuelve limpiamente las trayectorias cruzadas sintéticas; su horizonte de un episodio no basta para reapariciones tardías.

Los cinco seeds son insuficientes para afirmar generalidad estadística. El generador entrega directamente once rasgos numéricos; no representa imágenes, segmentación, detección, cambios de cámara ni errores de sensores. Los ajustes de umbral son heurísticos. La memoria es de sesión, no una prueba de persistencia tras reiniciar el proceso. En consecuencia, “aprende” aquí solo significa que actualiza prototipos/asociaciones durante el flujo observado.

## Diez preguntas operativas de cierre

1. **¿Puede un agente pequeño enlazar observaciones repetidas sin IDs persistentes?** Sí, en el caso sencillo sintético: prototipos, rasgos manuales y embedding alcanzan 100 % de recall sin fusiones ni separaciones falsas. No se extiende a condiciones difíciles.
2. **¿La memoria mejora sobre no recordar?** En tareas repetidas simples, sí. En cambios de apariencia/reaparición, el beneficio en recall varía y puede traer falsas fusiones; no basta con medir solo éxito global.
3. **¿Un embedding compacto aprendido supera a rasgos manuales y prototipos?** Aumenta recall en varios escenarios, pero su coste en falsas fusiones incumple el criterio. No se recomienda integrarlo con esta regla.
4. **¿La continuidad temporal ayuda?** Sí para las dos trayectorias parecidas del generador: 100 % de recall y 0 % de fusiones falsas. No para gemelos idénticos ni la reaparición tras seis episodios.
5. **¿Puede distinguir gemelos observacionalmente idénticos?** No. El agente probabilístico y el activo se abstienen correctamente. Ningún algoritmo puede adjudicar identidad si las observaciones no contienen diferencia informativa.
6. **¿La memoria probabilística controla la incertidumbre?** Parcialmente: reconoce una condición ambigua explícita y se abstiene. Fuera de ella, fusiona en proporciones altas; ECE no demuestra calibración.
7. **¿La identificación activa resuelve casos dudosos?** Aporta vistas adicionales en algunos eventos, pero solo mejora modestamente un escenario difícil y empeora falsas fusiones; en reaparición no mejora el recall medio. Se conserva como experimento, no como recomendación de producto.
8. **¿Se aprendieron referencias lingüísticas?** El grounder asoció cuatro palabras con gaze observable y acertó 19 de 20 consultas resueltas; tuvo 80 % de cobertura y se abstuvo en los cinco duplicados. Es un resultado estrecho del vocabulario y generador usados.
9. **¿La retención y la compresión justifican memoria persistente?** No todavía. La retención tardía es baja para varios métodos (0,00 temporal; 0,05 probabilística/activa; 0,15 embedding; 0,35 prototipos; 0,70 rasgos manuales). La compresión es una estimación de payload, no una prueba en SQLite ni de recuperación tras reinicio.
10. **¿Debe integrarse ya en NÉMESIS?** No. La prioridad es validar el contrato con sprites renderizados, split por identidad y condiciones, errores perceptivos controlados, curva cobertura–falsa fusión y memoria persistente real.

## Recomendación de integración futura

Mantener la propuesta como interfaz experimental, no como módulo oficial. La siguiente puerta debería ser un conjunto pequeño de sprites generados localmente, con partición por identidad, diseño y condición; observaciones pixeladas que pasen por un extractor medible; y un canal evaluador aislado que no serialice etiquetas al agente. Medir primero baselines de prototipo, continuidad y abstención. Solo si una red pequeña aporta recall sin rebasar el presupuesto de falsas fusiones, añadirla como opción. Antes de integrar, validar la curva cobertura–falsa fusión, calibración en entidades retenidas, memoria física y reidentificación después de reiniciar.

La interfaz conceptual y las puertas propuestas están en [`ARCHITECTURE_PROPOSAL.md`](ARCHITECTURE_PROPOSAL.md). La revisión de métodos y bibliografía está en [`SOURCES.md`](SOURCES.md). El protocolo congelado, métricas y enmiendas están en [`EXPERIMENTS.md`](EXPERIMENTS.md).

## Artefactos y huellas

`runs.csv/json` contienen 240 corridas de identidad; `summary.json` contiene las 48 combinaciones escenario–agente. `language_runs.csv/json` y `language_summary.json` guardan el grounder separado. `manifest.json` identifica seeds, plataforma, dependencias y hashes del generador/build. Los hashes de código del manifiesto se verificaron contra los archivos finales.

- Seeds oficiales: `11, 23, 37, 41, 59`.
- Seeds de control offline: `7, 13, 29`, guardadas fuera del laboratorio y no mezcladas con las tablas.
- Pruebas: `14/14` en el entorno habitual y `14/14` en el entorno virtual limpio/offline.
- Hash SHA-256 del build (código+CLI): `08133b00fac1e9f4c48ba6c9bd7466b1e57ffa267da7a6df94351a8e80529276`.
- Hash SHA-256 de `runs.csv`: `852274b2e0ee7ac31cc28b6ca58e66d96aaf9dc90f894bfd3f459a2f591a04da`.
- Hash SHA-256 de `runs.json`: `7245a03bd3e8cfcd6727d3deea6c7d7ada2087b9561cbcbb6aff35d5b64924ee`.
- Plataforma: `Linux-6.18.38+-aarch64-with-glibc2.39`; Python `3.12.3`.

## Referencias

- Protocolo, definiciones y límites: [`EXPERIMENTS.md`](EXPERIMENTS.md).
- Fuentes externas y síntesis del estado de la técnica: [`SOURCES.md`](SOURCES.md).
- Interfaz de integración propuesta, aún no implementada: [`ARCHITECTURE_PROPOSAL.md`](ARCHITECTURE_PROPOSAL.md).
