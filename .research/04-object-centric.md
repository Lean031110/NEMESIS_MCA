# Representaciones centradas en objetos: Slot Attention, object discovery y composición

**Proyecto:** NÉMESIS Visual Research Lab — Patio  
**Fecha de acceso de las fuentes:** 2026-12-01  
**Alcance:** investigación únicamente; no se implementa código ni se descargan modelos pesados.

## Conclusión operativa

Para Patio conviene tratar la representación centrada en objetos como una hipótesis experimental, no como una propiedad garantizada por usar slots. La primera línea debe ser un encoder pequeño y determinista que produzca un número fijo de slots, con un decoder composicional y un canal explícito de fondo. La evaluación debe separar reconstrucción de descubrimiento de objetos: una imagen puede reconstruirse bien aunque los slots mezclen objetos, separen partes o codifiquen regiones espaciales. En un mundo 2D pixel-art, la ventaja experimental es que se pueden controlar exactamente las composiciones, posiciones, oclusiones y reglas de renderizado sin ground truth durante el entrenamiento, reservando máscaras y factores generativos sólo para evaluación.

## Hechos verificables

1. **Slot Attention convierte características perceptuales en un conjunto permutable de slots mediante atención iterativa competitiva.** Cada slot puede vincularse a cualquier objeto; la normalización de la atención sobre los slots induce competencia y el módulo no asigna un tipo fijo de objeto a cada índice. El trabajo original reporta uso tanto en descubrimiento no supervisado como en predicción supervisada de conjuntos. Esto respalda usar slots como interfaz de representación, pero no demuestra por sí solo que cada slot sea un objeto. [1]

2. **El objetivo de reconstrucción no identifica necesariamente objetos.** El artículo de Learning to Compose señala que maximizar la calidad de reconstrucción puede producir representaciones que no son disentangled a nivel de objeto; el encoder puede capturar posiciones, atributos parciales o agrupaciones convenientes para el decoder. Por eso propone añadir una restricción de composición que mezcle representaciones de imágenes distintas y evalúe la plausibilidad de la imagen compuesta. [5]

3. **MONet muestra una vía generativa alternativa basada en atención recurrente y VAE.** El modelo aprende sin supervisión máscaras de atención y reconstrucciones de regiones, pudiendo separar componentes interpretables como objetos y fondo en escenas 3D sintéticas. La descomposición se obtiene por el sesgo arquitectónico y el objetivo generativo; no equivale a una garantía semántica universal. [2]

4. **IODINE formula el descubrimiento como inferencia variacional iterativa sobre múltiples entidades.** El trabajo reporta segmentación y representación conjuntas sin supervisión, capacidad de inpainting de partes ocluidas y extrapolación a más objetos y combinaciones de características no vistas en sus experimentos. Es evidencia de que el refinamiento iterativo puede ser útil, pero también implica más cómputo y una dinámica más compleja que una línea CPU-first mínima. [3]

5. **El número de slots es un hiperparámetro estructural crítico.** El estudio sistemático de Zimmermann et al. encuentra que elegir un número incorrecto durante el entrenamiento puede producir sobresegmentación o fusión de objetos; cambiar el número sólo en inferencia no corrige necesariamente la representación aprendida. El problema persiste entre métodos y datasets, aunque ciertas funciones objetivo y anotaciones de instancia lo mitigan sólo moderadamente. [6]

6. **La composición debe probarse con combinaciones fuera de la distribución de entrenamiento.** Wiedemer et al. muestran, bajo supuestos estructurales sobre el decoder y consistencia encoder-decoder, condiciones teóricas bajo las cuales un autoencoder puede generalizar composicionalmente; validan esas condiciones en datos sintéticos. El resultado es condicional: no es una garantía automática para Slot Attention ni para escenas reales, y exige diseñar el generador/decoder de forma compatible con los supuestos. [7]

7. **La implementación oficial de Slot Attention está orientada a GPU y a CLEVR.** El repositorio de referencia indica TensorFlow >=2.2, prueba en una GPU de 16 GB y descarga inicial de aproximadamente 17.7 GB para CLEVR; además advierte que su variante simplificada usa estadísticas de datos distintas y que sus resultados no son directamente comparables con los del artículo. Esto hace razonable no reutilizar el pipeline tal cual para Patio CPU-first. [4]

## Limitaciones relevantes para Patio

- **“Slot” no significa “objeto” por definición.** El propio artículo de Slot Attention reconoce que el módulo no sabe qué es un objeto: la segmentación queda impulsada por la tarea downstream y puede organizarse por color, región espacial u otra partición útil. [1]
- **El fondo necesita tratamiento explícito.** Slot Attention no da tratamiento especial al fondo; todos los slots comparten el mismo formato. Para Patio, un slot de fondo o una máscara de fondo separada debe considerarse una ablación obligatoria, no una decisión estética. [1]
- **La cantidad variable de objetos es un riesgo.** Un `K` fijo simplifica el presupuesto de CPU y la determinismo, pero puede forzar fusiones o slots vacíos cuando cambia la densidad de la escena. El estudio sobre `K` indica que este fallo debe medirse y no ocultarse bajo PSNR o una métrica agregada. [6]
- **Reconstrucción y composición pueden divergir.** Un decoder puede reconstruir píxeles usando información distribuida entre slots, de manera que eliminar o intercambiar un slot no corresponda a eliminar o intercambiar un objeto. La evaluación debe incluir intervenciones slot-wise, no sólo error de píxel. [5]
- **Los resultados publicados se apoyan en gran medida en mundos sintéticos controlados.** MONet, IODINE, Slot Attention y la evidencia teórica de composición demuestran capacidades en configuraciones específicas; no autorizan afirmar que el descubrimiento semántico funcione igual en escenas abiertas o en un agente sin ground truth. [1] [2] [3] [7]

## Recomendación concreta para el laboratorio

Construir un **protocolo Patio-OCL mínimo** antes de añadir complejidad:

1. Generar escenas 2D pixel-art deterministas con composición controlada: fondo, sprites con identidad y atributos, posiciones, oclusión y número de objetos variables. Mantener dos particiones: combinaciones vistas para entrenamiento y recombinaciones no vistas para evaluación. No usar las etiquetas generativas para entrenar; conservarlas sólo para diagnóstico.
2. Implementar como primera hipótesis un encoder convolucional pequeño + Slot Attention con `K` fijo y semilla controlada, más un decoder por slot que produzca máscara alfa y apariencia. Comparar obligatoriamente contra un baseline distribuido sin slots y contra una variante con slot de fondo explícito.
3. Evaluar cuatro ejes separados: (a) reconstrucción de píxeles; (b) calidad de separación usando máscaras ocultas sólo en evaluación; (c) estabilidad entre semillas y permutaciones de slots; (d) composición mediante insertar, quitar e intercambiar slots y medir fidelidad de la escena resultante. Reportar sobresegmentación, subsegmentación, slots vacíos y dependencia de `K`.
4. Mantener el presupuesto CPU-first: pocas iteraciones de atención, resolución pequeña, batch fijo y operaciones deterministas. IODINE/MONet deben funcionar como baselines de investigación posteriores, no como dependencia inicial. No descargar checkpoints pesados ni asumir que el repositorio oficial, probado en GPU, cumple el objetivo de Patio.
5. Adoptar una regla de decisión: no promover una representación a la memoria del agente salvo que supere al baseline en recombinaciones no vistas y que las intervenciones slot-wise sean coherentes. Si sólo mejora reconstrucción pero no composición, clasificarla como compresión visual, no como representación de objetos.

### Hipótesis de trabajo, no hechos establecidos

- En pixel-art con sprites discretos y oclusión limitada, un decoder alfa por slot podría hacer más observable la composición que un decoder monolítico, pero esto debe probarse.
- Una cantidad pequeña de slots extra respecto al máximo esperado de objetos, junto con un slot de fondo, podría ser más robusta que hacer coincidir exactamente `K` con el conteo real; el estudio sobre `K` no valida esta regla para Patio.
- La determinismo y el presupuesto CPU pueden favorecer una variante de menos rondas de refinamiento aunque reduzca la calidad de descubrimiento; la frontera calidad/coste debe medirse, no asumirse.

## Fuentes

[1]: https://arxiv.org/html/2006.15055v2 "Object-Centric Learning with Slot Attention" (Locatello et al., 2020; consultado 2026-12-01). Mecanismo de slots permutables, competencia iterativa, usos en object discovery y limitaciones sobre fondo, traslación, tipo de clustering y comunicación.

[2]: https://arxiv.org/abs/1901.11390 "MONet: Unsupervised Scene Decomposition and Representation" (Burgess et al., 2019; consultado 2026-12-01). Atención recurrente + VAE para descomponer escenas en máscaras, objetos y fondo sin supervisión.

[3]: https://arxiv.org/abs/1903.00450 "Multi-Object Representation Learning with Iterative Variational Inference" (Greff et al., 2019; versión revisada 2020; consultado 2026-12-01). IODINE, inferencia variacional iterativa, inpainting y extrapolación en escenas sintéticas.

[4]: https://raw.githubusercontent.com/google-research/google-research/master/slot_attention/README.md "Slot Attention reference implementation" (Google Research; consultado 2026-12-01). Requisitos de TensorFlow/GPU, tamaño de CLEVR y advertencias de comparabilidad.

[5]: https://arxiv.org/abs/2405.00646 "Learning to Compose: Improving Object Centric Learning by Injecting Compositionality" (Jung et al., ICLR 2024; consultado 2026-12-01). Insuficiencia del autoencoding por sí solo y objetivo explícito de mezcla/composición.

[6]: https://arxiv.org/html/2305.18890 "Sensitivity of Slot-Based Object-Centric Models to their Number of Slots" (Zimmermann et al., 2023; consultado 2026-12-01). Sobresegmentación, subsegmentación y sensibilidad al número de slots durante entrenamiento.

[7]: https://arxiv.org/abs/2310.05327 "Provable Compositional Generalization for Object-Centric Learning" (Wiedemer et al., 2023; versión 2024; consultado 2026-12-01). Condiciones teóricas para generalización composicional y validación en datos sintéticos.
