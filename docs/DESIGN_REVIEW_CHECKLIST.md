# NÉMESIS MCA — Checklist de revisión de diseño

Revisión de la fase 2 · 2026-11-27 · Rama `audit/design-corrections-01`
Referencia: `docs/review/TECHNICAL_AUDIT.md` (hallazgos), `docs/review/CLOSURE_REPORT.md` (cierre).

## Leyenda

| Marca | Significado |
|---|---|
| **APROBADO** | Cumple y hay evidencia documental en este repositorio. |
| **PENDIENTE** | Decisión del propietario o trabajo de la fase siguiente. |
| **NO VERIFICADO** | No se pudo comprobar en esta fase; se declara y no se usa como si estuviera resuelto. |

---

## 1. Integridad científica

| Punto | Estado | Evidencia / motivo |
|---|---|---|
| Las afirmaciones están respaldadas por fuentes trazables | APROBADO | `SOURCE_REGISTER.md`, 35 entradas con afirmación asociada |
| Preprints y revisados por pares se distinguen | APROBADO | columna `Tipo` (PR/PP/TR/IMPL/PAT/SEC) |
| El prior art se busca en terminología adyacente | PENDIENTE | búsqueda no sistemática; patentes no ejecutadas |
| Las afirmaciones de novedad son prudentes y acotadas | APROBADO | `DESIGN_REVIEW` §3 y §11: «no encontramos», nunca «no existe» |
| Las hipótesis son falsables | APROBADO | `HYPOTHESIS_MATRIX.md`, columna de falsación en las seis |
| Se reconocen resultados negativos y limitaciones | APROBADO | `TECHNICAL_AUDIT` §5, `DESIGN_REVIEW` §11 |
| Cada cifra declara si es estimación o cálculo | APROBADO | marcas [EST] / [CALC] en todos los documentos |
| No se presenta ningún experimento como ejecutado | APROBADO | declarado en las cabeceras de D2–D7 |

## 2. Arquitectura

| Punto | Estado | Evidencia / motivo |
|---|---|---|
| Los componentes tienen responsabilidad única | APROBADO | `ARCHITECTURE` §2 |
| Interfaces y esquemas especificados | APROBADO | `obs/2`, `act/2`, `probe/1`, tablas SQLite |
| Mecanismos neuronales y no neuronales separados | APROBADO | `COGNITIVE_SYSTEMS` §1 |
| Ningún componente existe solo por sofisticación | APROBADO | seis componentes eliminados del MVP (AUD §5) |
| El render está separado de la cognición | APROBADO | `VIRTUAL_WORLD` §4 y §9 |
| Las fronteras perceptivas impiden fuga de estado oculto | **NO VERIFICADO** | contrato rediseñado y pruebas definidas; **no ejecutadas** (E10) |
| La memoria registra procedencia e incertidumbre | APROBADO (diseño) | `COGNITIVE_SYSTEMS` §2 |
| El crecimiento está acotado y es reversible | APROBADO (diseño) | `COGNITIVE_SYSTEMS` §7; fuera del MVP |
| Existe un ciclo de vida de memoria consistente | APROBADO | `COGNITIVE_SYSTEMS` §3.2 (resuelve AUD-13) |

## 3. Eficiencia

| Punto | Estado | Evidencia / motivo |
|---|---|---|
| Los presupuestos declaran sus supuestos | APROBADO | `RESOURCE_BUDGET` §2–§5 |
| Se considera ejecución solo en CPU | APROBADO | toda la arquitectura; sin GPU |
| CPU, RAM, latencia y almacenamiento son medibles | APROBADO (definición) | `RESOURCE_BUDGET` §8; instrumentos y criterios |
| Las afirmaciones de energía exigen medición directa | APROBADO | §7: no se reporta energía sin medidor |
| Los baselines usan condiciones equivalentes | APROBADO (diseño) | `EXPERIMENT_PLAN` §3, presupuesto de ajuste de B2 |
| La capacidad se evalúa junto al consumo | APROBADO | H1–H6 con ambas magnitudes; A6 corregido |
| El coste de la memoria externa está contabilizado | APROBADO (diseño) | `RESOURCE_BUDGET` §5.4 |
| `MU` está calibrada contra una medición | PENDIENTE | definición fijada; valor por operación se mide en E9 |

## 4. Calidad experimental

| Punto | Estado | Evidencia / motivo |
|---|---|---|
| Hay baselines y ablaciones | APROBADO | B1–B5, E11, E12 |
| Las tareas miden transferencia y retención, no solo memorización | APROBADO | T1 con variantes, E5, E7 |
| Se planifican repeticiones y semillas | APROBADO | 5 piloto / 34 confirmatorio |
| Métricas y criterios definidos de antemano | APROBADO | `EXPERIMENT_PLAN` §5–§8, pre-registro |
| Las condiciones de fallo son explícitas | APROBADO | columna de falsación y criterios A1–A11 |
| Los resultados son reproducibles | PENDIENTE | manifiesto y `reproduce.sh` definidos; sin código |
| El tamaño de muestra está justificado | APROBADO | análisis de potencia [CALC] en la matriz §5 |
| Exploratorio y confirmatorio están separados | APROBADO | `EXPERIMENT_PLAN` §1 |
| La contaminación por etiquetas está controlada | APROBADO (diseño) | canal `probe/1`, T-permutación; no ejecutado |

## 5. Practicidad

| Punto | Estado | Evidencia / motivo |
|---|---|---|
| El MVP cabe en un ordenador modesto | APROBADO (estimación) | 250–400 MB, p95 ≤ 120 ms [EST] |
| Dependencias y licencias auditadas | **NO VERIFICADO** | tabla de licencias declarada; no comprobada en commit |
| Funciona sin conexión tras la instalación | APROBADO | sin APIs ni servicios |
| Ningún servicio de pago es obligatorio | APROBADO | coste 0 € |
| Los hitos son verificables | APROBADO | `MVP_AND_ROADMAP` §3 |
| El calendario es realista | APROBADO | 240 h / 12 semanas a 20 h/semana |

## 6. Aprobación

| Punto | Estado | Evidencia / motivo |
|---|---|---|
| Están todos los entregables exigidos | APROBADO | ver `README.md` §Documentos |
| Las preguntas abiertas están listadas | APROBADO | `CLOSURE_REPORT` §6 |
| El propietario ha revisado y aprobado la implementación | **PENDIENTE** | no solicitada todavía |
| El paquete está en una rama y un PR | PENDIENTE | rama `audit/design-corrections-01`; PR en borrador |

---

## Resumen

| Estado | Nº |
|---|---:|
| APROBADO | 32 |
| APROBADO (diseño, sin ejecución) | 5 |
| PENDIENTE | 5 |
| NO VERIFICADO | 2 |
| **Total** | **44** |

**Lectura:** el diseño está aprobado como documento; lo que no está verificado es su comportamiento (fuga, licencias) y lo que está pendiente es la decisión del propietario y la medición. Ningún punto «NO VERIFICADO» se usa como si estuviera resuelto en `DESIGN_REVIEW`.
