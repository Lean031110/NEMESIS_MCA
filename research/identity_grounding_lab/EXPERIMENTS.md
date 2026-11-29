# Protocolo experimental

## Hipótesis y límites

H1: con observaciones de rasgos visibles, un prototipo pequeño y memoria incremental pueden superar al agente sin memoria en enlaces de identidad repetidos bajo cambios moderados de apariencia.

H2: un peso diagonal aprendido sin etiquetas desde variaciones de vistas puede mejorar la recuperación frente a rasgos crudos, sin elevar de forma material el coste CPU/RAM.

H3: combinar evidencia probabilística con abstención reduce falsas fusiones cuando la escena es ambigua, aunque disminuya la cobertura.

H4: otra vista perceptiva puede resolver algunas asociaciones inciertas si aporta rasgos adicionales; la acción no resolverá gemelos exactamente indistinguibles.

H5: el grounding palabra–referente puede aprenderse en escenas sintéticas a partir de demostraciones de gaze y transferirse a escenas de prueba del mismo vocabulario; ante dos candidatos visualmente idénticos debe abstenerse.

El estudio es piloto sintético. No se calculan pruebas confirmatorias ni valores p decisorios. Cualquier criterio que no se alcance se conserva como resultado negativo y el veredicto global no se fuerza a favorable.

## Partición y generador

La dimensión es una entidad sintética, no una clase semántica suministrada al agente. El generador representa once rasgos continuos con color, patrón de forma, textura, reflectancia y un marcador visual de instancia. Estos nombres describen la parametrización del generador; el agente solo consume el vector numérico sin etiquetas.

`train_metric(seed)` genera 24 entidades de entrenamiento disjuntas de todas las entidades de evaluación. Para cada entidad produce pares de dos perturbaciones suaves. El estimador solo calcula la varianza de diferencia por dimensión y un peso diagonal inversamente proporcional a ella. No usa `truth_id`, clases ni negativos por identidad. Las semillas de evaluación son 11, 23, 37, 41 y 59. Dentro de evaluación el mismo flujo observable se reproduce para todos los agentes. Los conjuntos de IDs de entrenamiento y evaluación se generan en ramas distintas y no se comparten.

Las condiciones de evaluación utilizan otras magnitudes de iluminación/escala, oclusión parcial y rotación parcial. El escenario simple conserva solo cambios suaves. El episodio y posición que se entregan son observables locales cuantificados por el generador, no coordenadas ocultas del motor. Las referencias `local_ref` son tokens aleatorios por observación y no correlacionan con la verdad persistente.

## Escenarios y comparadores

1. `reconocimiento_sencillo`: cuatro entidades vistas cuatro veces con perturbaciones suaves.
2. `cambios_apariencia`: ocho entidades reaparecen con iluminación, escala, rotación y oclusión de evaluación; se ofrece una observación de seguimiento más clara a la variante activa.
3. `indistinguibles`: dos identidades distintas comparten exactamente el mismo prototipo perceptivo. El paquete revela que hay dos candidatos similares, pero no cuál es cuál.
4. `personajes_parecidos`: dos trayectorias tienen vectores visuales casi coincidentes y movimiento observado opuesto; los baselines visuales sin tracking sirven para exponer fusiones.
5. `reaparicion`: ocho entidades se observan en episodio 0, reaparecen en el 1 y después del intervalo en el 7.
6. `aprendizaje_secuencial`: se presentan doce entidades en orden aleatorio, con repeticiones, luego cuatro reaparecen. La retención tardía se calcula por enlaces correctos contra sus apariciones previas. Se cuantiza una copia de memoria a 4 bits/dimensión para comparar tamaño lógico y acierto sobre esas mismas cuatro consultas.

El componente independiente `referencias_linguisticas` aprende una palabra transcrita con gaze observado en una escena y luego consulta entre candidatos visibles. Un último episodio presenta dos candidatos duplicados y debe motivar una pregunta de aclaración; este componente no es el séptimo escenario de identidad.

Los seis escenarios de identidad comparan agente sin memoria, características manuales, prototipos, memoria temporal, embedding diagonal aprendido, memoria probabilística con abstención, identificación activa y oráculo evaluativo. Todos reciben el mismo orden de eventos. El oráculo solo existe en evaluación. El embedding no es una red neuronal profunda, y esa simplificación se reporta expresamente. `referencias_linguisticas` se evalúa únicamente con el grounder lingüístico, una vez por seed, en artefactos separados.

### Enmienda ADD-01: seguimiento temporal

La revisión del código detectó que `MemoryItem` guardaba posición y episodio, pero los agentes comparados originalmente solo usaban apariencia. Se añade `memoria_temporal`, que suma a la distancia visual una penalización de continuidad de la posición predicha con el movimiento observado, únicamente si el episodio difiere como máximo en uno. No usa verdad, trayectorias fuera de cámara ni posiciones futuras. Esta enmienda se escribió antes de la campaña final de cinco seeds, pero después de una ejecución piloto del resto de agentes; por eso sus resultados se consideran exploratorios y no confirmatorios. Umbrales fijados para este comparador: en `personajes_parecidos`, recall ≥0,80 y falsas fusiones ≤0,10; en `cambios_apariencia` y `reaparicion`, no caer más de 0,10 de recall contra `prototipos` y mantener falsas fusiones ≤0,10. No se alteran los criterios preexistentes.

### Enmienda ADD-02: separar el percepto de escena del percepto de entidad

Una inspección posterior encontró que el campo `features` del escenario lingüístico es el promedio de todos los candidatos visibles, no la descripción de una única entidad. Por tanto, usarlo para puntuar enlaces de identidad no era una comparación válida y producía falsas fusiones estructurales. El benchmark visual ahora excluye ese escenario; sus demostraciones de gaze y consultas siguen midiéndose en `language_runs.csv/json`. Esta corrección se aplica antes de la campaña final reportada. Las cifras anteriores para la combinación identidad–escena se consideran obsoletas y no se interpretan.

### Enmienda ADD-03: hipótesis provisionales en la prueba secuencial activa

El subexperimento de retención no disponía de una vista de seguimiento, pero antes dejaba sin tratar la acción `inspect` de `identificacion_activa`; así no guardaba recuerdos y las métricas de compresión para esa variante carecían de sentido. Ahora, cuando no existe una vista adicional ejecutable, registra una hipótesis provisional separada, de acuerdo con la ruta de evaluación principal. No la cuenta como enlace correcto. La corrección y los resultados actualizados preceden a la campaña final de este informe.

## Umbrales definidos antes de correr los resultados

Estos límites son filtros de relevancia para este piloto, no estándares universales ni resultados ya obtenidos.

- Éxito de identidad en `reconocimiento_sencillo`: precision selectiva ≥ 0,90, recall ≥ 0,80, falsas fusiones ≤ 0,05 y tasa de abstención ≤ 0,20 en promedio de seeds.
- Robustez provisional en `cambios_apariencia` y `reaparicion`: recall ≥ 0,60 y falsas fusiones ≤ 0,10. Un buen accuracy global no sustituye al control de fusiones.
- Seguridad de ambigüedad en `indistinguibles`: el sistema probabilístico no debe emitir ninguna asignación identificatoria para una observación con dos candidatos perceptivamente equivalentes; se exige abstención en todas las decisiones ambiguas. Reportar cobertura aparte.
- Grounding: ≥ 0,80 de exactitud condicional en consultas resolubles y abstención en el caso duplicado indistinguible. El grounder rechaza si la distancia euclídea L2 al candidato más cercano excede 1,0 y pide aclaración si el margen L2 entre los dos candidatos más cercanos es menor que 0,025. Reportar cobertura y cantidad total de consultas.
- Ventaja del embedding: aumento de recall ≥ 0,05 frente a prototipos en al menos dos escenarios difíciles, sin subida de falsa fusión > 0,02; de lo contrario no se justifica su módulo.
- Identificación activa: debe mejorar al menos 0,05 el recall difícil frente a memoria probabilística pasiva y producir una cantidad de acciones informativas no nula; si no, eliminar la política activa de la propuesta.
- Calibración: ECE se informa, no se decide por umbral con solo cinco seeds. Una confianza parecida a probabilidad no se llamará calibrada si no muestra asociación con acierto en evaluación separada.
- Recursos: reportar latencia media/p95 aproximada a partir de observaciones, CPU medido con `process_time_ns`, RAM RSS de proceso completo y tamaño lógico de la memoria. El RSS máximo se compara cautelosamente con el límite de diseño ≤700 MiB, pero no se atribuye a un agente por corrida porque el intérprete/proceso es compartido.
- Aprendizaje y retención: reportar el índice de primera asignación que enlaza con una entidad previa y la exactitud en las cuatro reapariciones tardías. Cinco seeds hacen de ello una estimación exploratoria.
- Compresión: objetivo de reducir ≥50 % el payload lógico almacenado con caída de retención ≤0,05; si se mide caída superior, la compresión se considera dañina para este set.

## Métricas (protocolo v2)

`recognition_precision` es precisión pareada: TP de enlaces de misma identidad dividido entre todos los pares positivos predichos. `recall` es TP entre todos los pares que sí son la misma entidad; una abstención no aporta TP. `false_merge_rate` cuenta enlaces predichos entre entidades distintas, normalizados por todos los pares negativos. `false_split_rate` cuenta pares de una misma identidad separados **solo entre los pares de la misma identidad cuyas dos observaciones sí tienen predicción**; una abstención no se clasifica como separación. `pair_coverage` es la fracción de todos los pares con ambas observaciones asignadas. `abstention_rate` es la fracción de observaciones sin asignación; una abstención no se cuenta como acierto ni como nueva identidad. Por tanto, la tasa de falsas separaciones se interpreta junto con cobertura y recall.

`selective_recognition_precision` es la proporción de decisiones de reidentificación (enlace a una clave ya existente) que coincide con la verdad evaluativa. `ece` usa diez bins sobre esas mismas decisiones aceptadas, comparando la confianza emitida con su precisión observada; es inestable y se presenta descriptivamente. En `language_runs.csv/json`, `conditional_accuracy` es exactitud entre consultas lingüísticas resueltas; `coverage` es la fracción de consultas sin gaze que se resolvió, y `n_ambiguous_abstentions` cuenta las consultas no resueltas (incluidas las guardas de distancia/margen). Estos resultados pertenecen al grounder referencial separado, no a los baselines de identidad.

`active_actions`, `active_followup_resolved` y `active_followup_correct` separan solicitudes de otra vista, seguimientos que terminaron asignados a una clave y seguimientos cuya clave concuerda con toda la evidencia evaluativa previa de esa clave. Contar una acción por sí sola no significa que haya resuelto correctamente la identidad. `learning_exposures` es el índice de la primera reidentificación aceptada; es `null` cuando no hubo ninguna y no mide aprendizaje universal.

`retention_proxy` es exactitud de enlace en las cuatro reapariciones del final del stream secuencial; solo cuenta una clave cuando todos sus recuerdos anteriores corresponden a esa identidad, de modo que una fusión no da crédito de retención. En otros escenarios queda como recall y se interpreta solo como proxy. `memory_bytes_per_entity` es payload lógico serializado estimado (campos numéricos fijados), no RSS Python real. `latency_ms_mean/p95` es tiempo de pared medido alrededor de la operación y devuelve cero si no se registraron decisiones. `cpu_ms_per_observation` es CPU de proceso durante la decisión. `peak_rss_bytes_process` es máximo RSS acumulado del proceso entero, no coste atribuible por agente. `embedding_training_cpu_ms` excluye generación del mundo y evaluación. El resumen agrega toda métrica numérica presente en cualquier fila, incluso si las primeras filas tienen `null` en columnas opcionales.

## Reproducibilidad, validez y fallos

No hay split aleatorio de imágenes que mezcle vistas de la misma entidad para entrenar el embedding y probarlo: las entidades de su ajuste son disjuntas. Los agentes aprenden la entidad incrementalmente solo dentro de los streams declarados. La configuración y la semilla se serializan en las filas CSV/JSON. El generador es determinista dentro de Python usando `random.Random` local.

Los umbrales de similitud y la regla de margen lingüístico son hiperparámetros fijos declarados en código; no se optimizan mirando las métricas de prueba. El informe debe listar si se observan hiperparámetros que fallen. Como riesgo central, el vector de once números se genera directamente, en vez de obtenerse de imágenes renderizadas; por tanto, esto no mide segmentación, percepción visual desde píxeles, robustez a dominio visual real ni errores de detección.

Las medidas de CPU/RSS son dependientes de plataforma. RSS indica pico del proceso y los costes por entidad son un modelo lógico de campos, no bytes obtenidos de SQLite/serialización binaria. Si pruebas o hipótesis fallan, no se ajustarán criterios después de ver resultados sin conservar aquí el cambio y volver a ejecutar toda la batería.
