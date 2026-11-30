# Archivo — Entrega preliminar v0.1 (fase 1)

**Estado: OBSOLETO. No usar como especificación. Sustituido por los documentos canónicos de `docs/`.**

## Qué contiene esta carpeta

Esta carpeta conserva la trazabilidad de la entrega preliminar de la fase 1. **No contiene copias literales de los ocho documentos**: la fase 1 se ejecutó como artefactos de documento fuera del repositorio y nunca se confirmaron como archivos (ver hallazgo `AUD-12` en `docs/review/TECHNICAL_AUDIT.md`). La auditoría encontró esa ausencia, la registró y produjo la versión canónica.

Cualquier lector debe asumir que el contenido de la fase 1 está **superseded** por los documentos de `docs/` y que las cifras, hipótesis y contratos de la v0.1 **no son válidos** salvo que reaparezcan, corregidos y citados, en la versión vigente.

## Inventario de la entrega preliminar

| Ref. | Título | Versión | Fecha | Formato original | Ubicación canónica vigente |
|---|---|---|---|---|---|
| P1 | Investigación científica y estado del arte | 0.1 | 2026-11-27 | artefacto Doc `01a21d51-4352-7fdc-b62d-27430c329c09` | `docs/research/STATE_OF_THE_ART.md` |
| P2 | Arquitectura integrada (MCA-0.1 «Casa de Arena») | 0.1 | 2026-11-27 | artefacto Doc `01a21d55-9cda-76d5-9207-fb3fc3cf89b7` | `docs/design/ARCHITECTURE.md` |
| P3 | Diseño del cerebro | 0.1 | 2026-11-27 | artefacto Doc `01a21d59-5484-7da8-89b4-8fb49657723f` | `docs/design/COGNITIVE_SYSTEMS.md` |
| P4 | Diseño del mundo virtual («Barrio de los Álamos») | 0.1 | 2026-11-27 | artefacto Doc `01a21d5c-9b57-761d-ad71-897eaf4efc7f` | `docs/design/VIRTUAL_WORLD.md` |
| P5 | Plan experimental | 0.1 | 2026-11-27 | artefacto Doc `01a21d5f-a880-7587-b3a5-9c1d78e5c174` | `docs/experiments/EXPERIMENT_PLAN.md` + `docs/experiments/HYPOTHESIS_MATRIX.md` |
| P6 | Plan de desarrollo | 0.1 | 2026-11-27 | artefacto Doc `01a21d62-2bdd-7235-9bf2-4935b401135f` | `docs/design/RESOURCE_BUDGET.md` + `docs/planning/MVP_AND_ROADMAP.md` |
| P7 | Especificación del MVP («El Patio») | 0.1 | 2026-11-27 | artefacto Doc `01a21d63-5681-7fa1-9fbc-f818d4acd609` | `docs/planning/MVP_AND_ROADMAP.md` |
| P8 | Defensa técnica | 0.1 | 2026-11-27 | artefacto Doc `01a21d65-cdde-740d-bccb-0fbe3ff0b8e4` | `docs/DESIGN_REVIEW.md` |

Los identificadores de artefacto se conservan porque son el único enlace verificable a la entrega original. No se reproducen aquí sus textos: hacerlo crearía dos versiones aparentemente vigentes, que es precisamente el defecto `AUD-12`.

## Qué cambió respecto a la v0.1

Resumen; el detalle está en `docs/review/TECHNICAL_AUDIT.md`.

- **Hipótesis:** una sola numeración canónica H1–H6; la H2 del `PROJECT_CHARTER` (procesamiento event-driven) baja a propiedad de diseño, no a hipótesis independiente.
- **Percepción:** `ObservationPacket` v2 sin categorías, sin identidades estables, sin lista de ocluidos, sin reloj ni clima verdaderos, sin eventos no percibidos. Pruebas contrafactuales de identidad, no solo AUC.
- **Metabolismo:** coste medido en tiempo de CPU y latencia, `MU` calibrada contra una medición declarada, knapsack exacto por enumeración (n ≤ 12), recompensa con atribución contrafactual offline, suelo de servicio y cota de inanición.
- **Predictor:** 1×GRU-32 en el MVP (7.731 parámetros) en lugar de 3×GRU-32; 4×GRU-64 solo como configuración de referencia (31.619 por miembro, 126.476 el ensemble). Sin `h_{t-1}` duplicada en la entrada.
- **Memoria:** tres niveles en el MVP; sin embeddings; ciclo de vida explícito y costes proyectados.
- **Crecimiento modular:** fuera del MVP; criterio por restricciones y frontera de Pareto, sin convertir MB en unidades de error.
- **Calendario:** MVP de 240 h (12 semanas a 20 h/semana), no 6 semanas; campaña completa de 38–42 semanas-persona.
- **Estadística:** MVP exploratorio con 5 semillas y sin valores p decisorios; campaña confirmatoria con n = 30–34 y pre-registro.
