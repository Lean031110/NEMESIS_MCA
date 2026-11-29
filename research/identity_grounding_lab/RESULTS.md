# Resultados del laboratorio de identidad persistente y grounding

**Campaña final del protocolo v2 — 29 de noviembre de 2026.** Evaluación sintética local, exploratoria y no confirmatoria. **Veredicto: no integrar en NÉMESIS; mantener el laboratorio aislado y continuar solo con una evaluación basada en percepción desde imágenes renderizadas.** Los resultados demuestran propiedades del generador declarado, no reconocimiento en el mundo real, comprensión general ni una capacidad de producto.

## Diseño y ejecución

Se ejecutaron **240 corridas de identidad** (seis escenarios × ocho sistemas × cinco seeds: `11, 23, 37, 41, 59`) y **cinco corridas** separadas de grounding referencial. La prueba unitaria final pasó **20/20**; `compileall` también terminó correctamente. La suite y la campaña se ejecutaron con sockets bloqueados, sin dependencias externas ni acceso a red. `SCENARIOS` enumera seis escenarios de identidad, seguidos por `referencias_linguisticas`, que es independiente y no puntúa identidad.

Se informan medias ± desviación estándar muestral entre las cinco seeds. No se realizaron pruebas confirmatorias ni se interpretan diferencias como significativas. El embedding es un escalado lineal diagonal aprendido sin etiquetas de entidades de prueba. El oráculo recibe verdad solo dentro del evaluador y es un techo, no un sistema desplegable.

## Identidad: resultados por escenario

Las tasas están expresadas en porcentaje. `P pareada` es precisión de enlaces; `FM` son fusiones falsas; `FS*` es falsa separación solo entre pares de la misma identidad que tienen predicción para ambos extremos. Las abstenciones quedan sin resolver: bajan recall y cobertura, pero no se cuentan como falsas separaciones. La cobertura de pares y abstención se muestran explícitamente para evitar interpretar FS fuera de contexto.
### `reconocimiento_sencillo`

| Sistema | P pareada | Recall | FM | FS* | Cobertura pares | Abstención |
|---|---:|---:|---:|---:|---:|---:|
| `sin_memoria` | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 100.0 ± 0.0 |
| `caracteristicas_manuales` | 100.0 ± 0.0 | 100.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 100.0 ± 0.0 | 0.0 ± 0.0 |
| `prototipos` | 100.0 ± 0.0 | 100.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 100.0 ± 0.0 | 0.0 ± 0.0 |
| `memoria_temporal` | 42.7 ± 12.8 | 85.0 ± 10.5 | 30.8 ± 12.3 | 15.0 ± 10.5 | 100.0 ± 0.0 | 0.0 ± 0.0 |
| `embedding_aprendido` | 100.0 ± 0.0 | 100.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 100.0 ± 0.0 | 0.0 ± 0.0 |
| `memoria_probabilistica` | 49.3 ± 14.6 | 100.0 ± 0.0 | 30.0 ± 18.3 | 0.0 ± 0.0 | 100.0 ± 0.0 | 0.0 ± 0.0 |
| `identificacion_activa` | 49.3 ± 14.6 | 100.0 ± 0.0 | 30.0 ± 18.3 | 0.0 ± 0.0 | 100.0 ± 0.0 | 0.0 ± 0.0 |
| `oraculo_evaluativo` | 100.0 ± 0.0 | 100.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 100.0 ± 0.0 | 0.0 ± 0.0 |

### `cambios_apariencia`

| Sistema | P pareada | Recall | FM | FS* | Cobertura pares | Abstención |
|---|---:|---:|---:|---:|---:|---:|
| `sin_memoria` | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 100.0 ± 0.0 |
| `caracteristicas_manuales` | 80.1 ± 12.2 | 42.5 ± 6.5 | 1.2 ± 0.8 | 57.5 ± 6.5 | 100.0 ± 0.0 | 0.0 ± 0.0 |
| `prototipos` | 44.2 ± 10.6 | 52.0 ± 9.7 | 7.9 ± 3.1 | 48.0 ± 9.7 | 100.0 ± 0.0 | 0.0 ± 0.0 |
| `memoria_temporal` | 43.0 ± 23.1 | 68.8 ± 25.1 | 12.3 ± 7.1 | 31.2 ± 25.1 | 100.0 ± 0.0 | 0.0 ± 0.0 |
| `embedding_aprendido` | 42.5 ± 14.7 | 69.0 ± 14.3 | 13.1 ± 8.9 | 31.0 ± 14.3 | 100.0 ± 0.0 | 0.0 ± 0.0 |
| `memoria_probabilistica` | 30.9 ± 12.4 | 79.5 ± 14.4 | 26.1 ± 20.4 | 20.5 ± 14.4 | 100.0 ± 0.0 | 0.0 ± 0.0 |
| `identificacion_activa` | 24.6 ± 11.3 | 85.0 ± 10.5 | 38.7 ± 25.3 | 15.0 ± 10.5 | 100.0 ± 0.0 | 0.0 ± 0.0 |
| `oraculo_evaluativo` | 100.0 ± 0.0 | 100.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 100.0 ± 0.0 | 0.0 ± 0.0 |

### `indistinguibles`

| Sistema | P pareada | Recall | FM | FS* | Cobertura pares | Abstención |
|---|---:|---:|---:|---:|---:|---:|
| `sin_memoria` | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 100.0 ± 0.0 |
| `caracteristicas_manuales` | 44.0 ± 7.5 | 39.3 ± 14.0 | 40.0 ± 6.4 | 60.7 ± 14.0 | 100.0 ± 0.0 | 0.0 ± 0.0 |
| `prototipos` | 47.2 ± 6.5 | 54.0 ± 11.2 | 50.0 ± 7.9 | 46.0 ± 11.2 | 100.0 ± 0.0 | 0.0 ± 0.0 |
| `memoria_temporal` | 45.5 ± 0.0 | 100.0 ± 0.0 | 100.0 ± 0.0 | 0.0 ± 0.0 | 100.0 ± 0.0 | 0.0 ± 0.0 |
| `embedding_aprendido` | 46.4 ± 4.4 | 82.7 ± 25.5 | 80.0 ± 27.4 | 17.3 ± 25.5 | 100.0 ± 0.0 | 0.0 ± 0.0 |
| `memoria_probabilistica` | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 100.0 ± 0.0 |
| `identificacion_activa` | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 100.0 ± 0.0 |
| `oraculo_evaluativo` | 100.0 ± 0.0 | 100.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 100.0 ± 0.0 | 0.0 ± 0.0 |

### `personajes_parecidos`

| Sistema | P pareada | Recall | FM | FS* | Cobertura pares | Abstención |
|---|---:|---:|---:|---:|---:|---:|
| `sin_memoria` | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 100.0 ± 0.0 |
| `caracteristicas_manuales` | 45.8 ± 1.4 | 41.6 ± 17.5 | 44.0 ± 17.2 | 58.4 ± 17.5 | 100.0 ± 0.0 | 0.0 ± 0.0 |
| `prototipos` | 45.6 ± 1.1 | 51.8 ± 9.2 | 55.2 ± 7.2 | 48.2 ± 9.2 | 100.0 ± 0.0 | 0.0 ± 0.0 |
| `memoria_temporal` | 75.3 ± 17.5 | 76.2 ± 17.0 | 22.8 ± 16.6 | 23.8 ± 17.0 | 100.0 ± 0.0 | 0.0 ± 0.0 |
| `embedding_aprendido` | 47.0 ± 1.1 | 82.4 ± 25.2 | 83.2 ± 23.7 | 17.6 ± 25.2 | 100.0 ± 0.0 | 0.0 ± 0.0 |
| `memoria_probabilistica` | 47.4 ± 0.0 | 100.0 ± 0.0 | 100.0 ± 0.0 | 0.0 ± 0.0 | 100.0 ± 0.0 | 0.0 ± 0.0 |
| `identificacion_activa` | 47.4 ± 0.0 | 100.0 ± 0.0 | 100.0 ± 0.0 | 0.0 ± 0.0 | 100.0 ± 0.0 | 0.0 ± 0.0 |
| `oraculo_evaluativo` | 100.0 ± 0.0 | 100.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 100.0 ± 0.0 | 0.0 ± 0.0 |

### `reaparicion`

| Sistema | P pareada | Recall | FM | FS* | Cobertura pares | Abstención |
|---|---:|---:|---:|---:|---:|---:|
| `sin_memoria` | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 100.0 ± 0.0 |
| `caracteristicas_manuales` | 95.6 ± 9.9 | 41.7 ± 14.1 | 0.2 ± 0.4 | 58.3 ± 14.1 | 100.0 ± 0.0 | 0.0 ± 0.0 |
| `prototipos` | 49.1 ± 16.3 | 53.3 ± 13.0 | 5.7 ± 3.0 | 46.7 ± 13.0 | 100.0 ± 0.0 | 0.0 ± 0.0 |
| `memoria_temporal` | 27.5 ± 20.8 | 58.3 ± 20.6 | 23.5 ± 19.1 | 41.7 ± 20.6 | 100.0 ± 0.0 | 0.0 ± 0.0 |
| `embedding_aprendido` | 38.7 ± 7.4 | 65.0 ± 18.1 | 10.6 ± 5.9 | 35.0 ± 18.1 | 100.0 ± 0.0 | 0.0 ± 0.0 |
| `memoria_probabilistica` | 25.3 ± 6.6 | 83.3 ± 13.2 | 27.1 ± 17.1 | 16.7 ± 13.2 | 100.0 ± 0.0 | 0.0 ± 0.0 |
| `identificacion_activa` | 24.1 ± 6.5 | 78.3 ± 7.5 | 26.3 ± 13.5 | 21.7 ± 7.5 | 100.0 ± 0.0 | 0.0 ± 0.0 |
| `oraculo_evaluativo` | 100.0 ± 0.0 | 100.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 100.0 ± 0.0 | 0.0 ± 0.0 |

### `aprendizaje_secuencial`

| Sistema | P pareada | Recall | FM | FS* | Cobertura pares | Abstención |
|---|---:|---:|---:|---:|---:|---:|
| `sin_memoria` | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 100.0 ± 0.0 |
| `caracteristicas_manuales` | 70.2 ± 13.3 | 48.3 ± 8.3 | 1.4 ± 0.7 | 51.7 ± 8.3 | 100.0 ± 0.0 | 0.0 ± 0.0 |
| `prototipos` | 34.5 ± 7.9 | 58.8 ± 9.6 | 7.5 ± 1.7 | 41.2 ± 9.6 | 100.0 ± 0.0 | 0.0 ± 0.0 |
| `memoria_temporal` | 14.8 ± 3.9 | 80.4 ± 6.8 | 31.8 ± 7.8 | 19.6 ± 6.8 | 100.0 ± 0.0 | 0.0 ± 0.0 |
| `embedding_aprendido` | 20.1 ± 3.2 | 77.1 ± 18.2 | 20.1 ± 3.7 | 22.9 ± 18.2 | 100.0 ± 0.0 | 0.0 ± 0.0 |
| `memoria_probabilistica` | 14.7 ± 3.4 | 91.2 ± 5.8 | 36.6 ± 9.8 | 8.8 ± 5.8 | 100.0 ± 0.0 | 0.0 ± 0.0 |
| `identificacion_activa` | 14.7 ± 3.4 | 91.2 ± 5.8 | 36.6 ± 9.8 | 8.8 ± 5.8 | 100.0 ± 0.0 | 0.0 ± 0.0 |
| `oraculo_evaluativo` | 100.0 ± 0.0 | 100.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 100.0 ± 0.0 | 0.0 ± 0.0 |

## Interpretación de identidad y criterios

- **Reconocimiento sencillo:** `caracteristicas_manuales`, `prototipos` y `embedding_aprendido` cumplieron el criterio piloto (precisión selectiva ≥0,90; recall ≥0,80; FM ≤0,05; abstención ≤0,20). La memoria probabilística y la variante activa tuvieron recall completo, pero FM media de 0,30; por eso no cumplen el criterio conjunto.
- **Cambios de apariencia y reaparición:** ningún sistema alcanzó simultáneamente recall ≥0,60 y FM ≤0,10 en ambos escenarios. El embedding llegó a recall 0,690 en apariencia y 0,650 en reaparición, pero su FM fue 0,131 y 0,106, respectivamente.
- **Observaciones indistinguibles:** la memoria probabilística y la activa se abstuvieron en el 100 % de las observaciones y obtuvieron cobertura cero. Esto satisface la regla de seguridad ante equivalencia explícita, no la de reconocimiento. Los demás métodos asignaron entidades y produjeron fusiones falsas. En este escenario no existe información visual para resolver la identidad.
- **Personajes parecidos:** la continuidad temporal no separó de forma fiable las trayectorias en la campaña: para `memoria_temporal`, recall medio 0,762 y FM 0,228. Las variantes probabilística y activa llegaron a recall 1,0, pero también FM 1,0: fusionaron las identidades. No hay éxito seguro bajo ambos criterios.
- **Enmienda ADD-01:** no cumplió su umbral en personajes parecidos (recall <0,80; FM >0,10) ni la condición conjunta de no degradar los escenarios difíciles con FM ≤0,10. La continuidad añadida sigue siendo exploratoria y no se confirma como mejora.
- **Embedding:** incrementó recall frente a prototipos en escenarios difíciles, pero el incremento de FM superó el margen permitido en todos los contrastes relevantes. La evidencia no justifica integrar el módulo aprendido.
- **Identificación activa:** frente a la memoria probabilística, el recall subió 0,055 en cambios de apariencia, pero bajó 0,050 en reaparición. Aunque solicitó seguimientos, **ninguno de los seguimientos registrados como resueltos fue correcto** según la comprobación del evaluador en esta campaña. La emisión de una acción no es evidencia de información útil.

`learning_exposures` es `null` cuando no se aceptó ningún enlace; cuando existe, indica solo el índice de la primera reidentificación aceptada, no un umbral universal de aprendizaje. `retention_proxy` usa las cuatro consultas tardías de la prueba secuencial y no implica persistencia tras reinicio.

## Grounding referencial separado

Se observaron 4 demostraciones de gaze y 5 consultas por seed. En total se resolvieron 20 de 25 consultas: 19 respuestas fueron correctas y hubo 5 abstenciones ante candidatos duplicados. Exactitud condicional: **95.0 ± 11.2 %**; cobertura: **80.0 ± 0.0 %**. El criterio del piloto se cumple para este vocabulario sintético estrecho. El grounder rechaza candidatos si la distancia L2 mínima excede `1.0` y pide aclaración cuando el margen L2 es inferior a `0.025`. No se evalúan ASR, lenguaje composicional, pragmática ni transferencia a vocabulario nuevo.

## Recursos y compresión lógica

Los costes siguientes promedian las 30 combinaciones de escenario–seed por agente. La latencia p95 es el promedio de los p95 por corrida; los tiempos son microbenchmarks dependientes del entorno. El payload de memoria es una estimación lógica de campos, no heap real ni almacenamiento SQLite.

| Sistema | Latencia p95 (ms) | CPU/observación (ms) | Bytes lógicos/entidad |
|---|---:|---:|---:|
| `sin_memoria` | 0.0019 | 0.0012 | 0.0 |
| `caracteristicas_manuales` | 0.0345 | 0.0247 | 232.0 |
| `prototipos` | 0.0245 | 0.0197 | 232.0 |
| `memoria_temporal` | 0.0206 | 0.0169 | 232.0 |
| `embedding_aprendido` | 0.0212 | 0.0171 | 232.0 |
| `memoria_probabilistica` | 0.0170 | 0.0145 | 193.3 |
| `identificacion_activa` | 0.0185 | 0.0150 | 193.3 |
| `oraculo_evaluativo` | 0.0000 | 0.0000 | 0.0 |

Pico RSS observado del proceso compartido: **21.34 MiB**; no es atribuible a un agente. La cuantización almacena centros en códigos empaquetados de 4 bits por dimensión con rangos por dimensión. La siguiente tabla resume el stream secuencial (media ± SD entre seeds); reducción y retención son del proxy lógico, no mediciones de persistencia física.

| Sistema | Bytes antes → después | Reducción payload | Retención antes → después | Cambio retención |
|---|---:|---:|---:|---:|
| `caracteristicas_manuales` | 4362 ± 302 → 1342 ± 81 | 69.2 ± 0.3 % | 0.700 → 0.700 | +0.000 ± 0.000 |
| `prototipos` | 2366 ± 194 → 808 ± 52 | 65.8 ± 0.6 % | 0.350 → 0.350 | +0.000 ± 0.000 |
| `memoria_temporal` | 742 ± 104 → 374 ± 28 | 49.3 ± 2.8 % | 0.000 → 0.000 | +0.000 ± 0.000 |
| `embedding_aprendido` | 1531 ± 265 → 585 ± 71 | 61.5 ± 2.2 % | 0.150 → 0.200 | +0.050 ± 0.112 |
| `memoria_probabilistica` | 789 ± 208 → 387 ± 55 | 49.3 ± 8.2 % | 0.050 → 0.100 | +0.050 ± 0.112 |
| `identificacion_activa` | 789 ± 208 → 387 ± 55 | 49.3 ± 8.2 % | 0.050 → 0.100 | +0.050 ± 0.112 |

El objetivo de reducción lógica ≥50 % se alcanzó para `caracteristicas_manuales`, `prototipos` y `embedding_aprendido`, pero no en promedio para `memoria_temporal`, `memoria_probabilistica` e `identificacion_activa` (≈49,3 %). No se observó caída media de retención tras cuantizar; con solo cuatro consultas tardías por seed, los cambios pequeños no son evidencia de mejora. El resultado no demuestra reducción real de SQLite, RSS ni coste de serialización.

## Limitaciones y decisión

El generador entrega directamente once rasgos numéricos sintéticos: no hay imágenes, extracción visual, detección ni errores de sensor. Cinco semillas son insuficientes para afirmaciones generales. La memoria solo persiste dentro del stream en ejecución. El coste es de proceso compartido y el almacenamiento es un proxy lógico. Los umbrales y escenas son estrechos, y el escenario temporal no confirmó la hipótesis de seguimiento bajo el protocolo v2.

**Decisión:** conservar la implementación como spike aislado y no integrar en NÉMESIS. La siguiente prueba debería usar sprites renderizados, splits por identidad/diseño/condición, un extractor explícito, errores perceptivos controlados, curva cobertura–falsa fusión y persistencia física real. Esta conclusión no afirma que el proyecto NÉMESIS haya resuelto identidad visual ni grounding general.

## Artefactos reproducibles y hashes

- Seeds oficiales: `11, 23, 37, 41, 59`; `runs.csv/json`: 240 filas; `summary.json`: 48 grupos escenario–agente.
- Grounding: cinco filas en `language_runs.csv/json`, con resumen separado.
- Protocolo del manifiesto: v2; sistema operativo: `Linux-6.18.38+-aarch64-with-glibc2.39`; Python: `3.12.3`.
- SHA-256 build (core + CLI): `5cb0ac45b17aa8f2da95dbf74d033fbac034e8ac98eb5b65de021a794f0e60f3`.
- SHA-256 `runs.csv`: `2c7f0cc125459188c11618711f919c056d1872027fae1b36e91cac21ec06563e`.
- SHA-256 `runs.json`: `6eb13a071e875a4bc0b13532c3ce8df52df294b6d8ce02dcb6760460f0ceafdf`.
- SHA-256 `summary.json`: `68f582f4712edb14712d466e491a0915c852486be73026d494fc953252a55f69`.
- SHA-256 `manifest.json`: `f1ada92b4412699b48088458f536b6ea97c841fa8106ba14826ccfd8a461cd52`.
- El manifiesto declara las semillas, seis escenarios de identidad más el componente separado, los ocho sistemas, umbrales L2, dependencias vacías, hashes de fuente/build y modo compatible con ejecución offline.

Véanse [`EXPERIMENTS.md`](EXPERIMENTS.md) para protocolo/métricas, [`README.md`](README.md) para instrucciones y [`SOURCES.md`](SOURCES.md) para la revisión bibliográfica.
