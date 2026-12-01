# Informe técnico — Misión NÉMESIS Visual Research Lab — Patio

**Fecha:** 2026-12-01  
**Rama:** `research/patio-vision-lab`  
**PR:** [#10](https://github.com/Lean031110/NEMESIS_MCA/pull/10), apilado sobre [PR #9](https://github.com/Lean031110/NEMESIS_MCA/pull/9)

## Estado del repositorio

La auditoría remota encontró `main` en `863cfcd60050ced1114f23b915f0c186bd906a14` antes de la integración legal. PR #4 estaba abierto con la rama `chore/polyform-strict-license`; PR #6 y PR #9 siguen abiertos y no fueron fusionados. El estado histórico de PR #9 sigue siendo `867a80f0846943e5657913d8910558954883b70a`.

PR #4 se actualizó con `main` mediante merge normal, se corrigió `LICENSE` contra el texto oficial de PolyForm Strict 1.0.0 y se fusionó exclusivamente ese PR. El `main` remoto posterior es `52137de99856070a1bff44a5a3d99c097c9d4d32`. `LICENSE`, `DOCUMENTATION-RIGHTS.md` y las referencias del README están presentes. PR #4 está `MERGED`; PR #6 y PR #9 continúan `OPEN`; PR #10 continúa `OPEN`.

## Ramas y commits de esta misión

La rama `research/patio-vision-lab` se creó sobre la rama de PR #9 sin modificar `main`. El primer checkpoint de investigación es `21f54b26cae6f2e36e2e0715f1d4ea4e0c4f452b`. El checkpoint funcional es `113bd068684bafede2f3e0a94bd4e1b8596a8384`. No se hizo force-push.

## Investigación realizada

Se compararon diez líneas: visión clásica, CNN compactas, Transformers ligeros, object-centric learning, visión temporal, percepción activa, autosupervisión, principios de visión biológica, píxeles frente a observaciones estructuradas y reproducibilidad/leakage. La síntesis recomienda comenzar por un baseline clásico auditable y usar MobileNetV3-Small, MobileViT, Slot Attention y VICReg como líneas posteriores condicionadas a carencias concretas.

Las cifras de papers externos no se trataron como resultados de Patio. La investigación deja abiertas las preguntas de resolución, cuantización, generalización a pixel-art, identidad durante oclusión, utilidad de slots y coste real en CPU local. Las fuentes y afirmaciones trazables están en `docs/vision/VISUAL_PERCEPTION_RESEARCH.md`, `.research/` y `docs/research/SOURCE_REGISTER.md`.

## Arquitectura entregada

`labs/patio-vision/` contiene un laboratorio sin dependencias externas obligatorias. `world.py` conserva el estado verdadero y valida acciones; `renderer.py` produce un PPM separado; `sensor.py` entrega una observación RGB local sin IDs ni etiquetas; `evaluator.py` mantiene el acceso exclusivo al ground truth; `runner.py` crea manifiestos, eventos, observaciones y resumen; y `tests/test_lab.py` verifica determinismo, ausencia de IDs y replay byte-a-byte.

El mundo inicial es una habitación y patio conectados, con un agente, paredes, oclusores y cinco familias de objetos: pelota, caja, vaso, llave y planta. La implementación es una base de infraestructura y no incluye núcleo cognitivo, memoria, aprendizaje general, ciudad, NPCs ni producto final.

## Ejecución y evidencia real

Desde la raíz:

```bash
python3 -m unittest discover -s labs/patio-vision/tests -v
python3 labs/patio-vision/run_experiment.py --seed 7 --frames 3 --out /tmp/patio-run
```

Las tres pruebas automatizadas pasaron. Dos ejecuciones separadas con la misma semilla produjeron los mismos bytes de imágenes, observaciones y eventos. El resumen de la corrida de tres frames registró tres eventos, tres observaciones y dos objetos visibles según el evaluador separado. Esta última cifra sólo confirma trazabilidad del evaluador; el baseline aún no realiza detección semántica.

Por tanto, el resultado es evidencia de integración técnica local, separación básica de información y reproducibilidad de replay. No es evidencia de que NÉMESIS vea, reconozca, comprenda o haya validado una arquitectura perceptiva.

## Limitaciones y siguiente gate

Faltan detección de regiones con métricas de IoU, oclusión geométrica completa, tracking temporal, batería multi-semilla, medición CPU/RAM p50/p95, particiones selladas operativas y comparación de las tres condiciones de observación. También falta revisar la licencia y procedencia de cualquier dependencia futura antes de incorporar modelos o frameworks.

El siguiente paso legítimo es ampliar el baseline determinista y cerrar sus pruebas de fuga y oclusión. Sólo después debe evaluarse una CNN compacta bajo el mismo replay y presupuesto. La integración con el módulo cognitivo de Percepción requiere una aprobación posterior y no se incluye en esta rama.
