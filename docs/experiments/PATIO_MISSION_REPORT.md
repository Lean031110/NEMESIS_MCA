# Informe técnico — Misión NÉMESIS Visual Research Lab — Patio

**Fecha:** 2026-12-01  
**Rama:** `research/patio-vision-lab`  
**PR:** [#10](https://github.com/Lean031110/NEMESIS_MCA/pull/10), apilado sobre [PR #9](https://github.com/Lean031110/NEMESIS_MCA/pull/9)

## Estado de repositorio y alcance

`main` conserva el commit legal `52137de99856070a1bff44a5a3d99c097c9d4d32`. PR #4 fue el único PR fusionado en esta misión. PR #5, #6, #9 y #10 no se fusionan; PR #6 permanece intacto. La rama de trabajo es `research/patio-vision-lab` y no se hizo force-push.

La autorización F0 está registrada en `AGENTS.md`, `README.md` y DEC-010. Permite sólo infraestructura aislada de Patio Vision Lab, baselines clásicos, tests, benchmarks e instrumentación. No autoriza núcleo cognitivo, memoria, aprendizaje, decisiones, metabolismo, CNN, MobileViT, Slot Attention ni integración con otros módulos.

## Arquitectura entregada

`labs/patio-vision/` contiene un laboratorio CPU-first, offline-first y sin dependencias externas obligatorias. `world.py` conserva el estado verdadero y valida acciones; `renderer.py` produce PPM P6 RGB desde una cámara local con radio, FOV y orientación; `sensor.py` entrega el contrato `patio-vision/0.2` con bytes reales, procedencia e integridad, sin datos privilegiados; `evaluator.py` mantiene el ground truth fuera del canal; `runner.py` mide y evalúa por frame; `baseline.py` implementa segmentación clásica, componentes conectados, descriptores geométricos, movimiento básico y abstención.

El mundo incluye habitación/patio conectados, paredes, oclusores, objetos móviles e inmóviles, opacos y transparentes, y las familias pelota, caja, vaso, llave y planta. Las categorías no se codifican como una etiqueta sensorial y los colores pueden compartirse entre categorías.

## Evidencia ejecutada

La batería ampliada de 12 pruebas pasa en el entorno actual. El benchmark final usa seeds `7, 11, 19` y 5 frames por seed. Precisión y recall medianos fueron 1.0; IoU mediano 0.5; mediana de p95 de render ~0.002020 s; mediana de p95 de percepción ~0.003366 s; RSS mediana 19,087,360 bytes. CPU de render y percepción, latencias y coste del evaluator se reportan por separado.

La evaluación ya no compara la primera predicción con el estado final. Cada predicción se compara con el estado de su frame, antes de aplicar la acción siguiente. Esta corrección evita métricas incoherentes en secuencias con movimiento, aunque el tracking todavía no está implementado.

## Hallazgos negativos y límites

Baseline 0 no identifica clases semánticas y puede fusionar regiones del mismo color cuando están conectadas. No se han demostrado todavía fragmentación, ID switches ni generalización a layouts sellados. La escena es sintética y la corrida inicial es pequeña. Las métricas no deben presentarse como rendimiento de percepción general.

El contrato es reutilizable para futuros adaptadores porque separa observación, mundo y evaluación. La ausencia de evidencia se mantiene distinta de evidencia de ausencia. Las fuentes científicas y sus limitaciones permanecen en `docs/research/SOURCE_REGISTER.md`; las URLs fueron verificadas el 2026-12-01, sin convertir resultados externos en resultados de NÉMESIS.

## Cierre de fase

Patio-Lab 0 está listo como infraestructura experimental F0 cuando el checkpoint de código y el checkpoint documental se hayan confirmado en PR #10. El siguiente gate, fuera de esta fase, requiere nuevas semillas y escenarios sellados, tracking temporal y una autorización explícita antes de cualquier modelo neuronal o integración cognitiva.
