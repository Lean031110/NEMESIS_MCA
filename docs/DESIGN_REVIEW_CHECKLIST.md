# NÉMESIS MCA — Checklist de revisión de diseño

Revisión de la fase 2, versión 1.1 · 2026-11-27 · Rama `audit/design-corrections-01`
Referencias: `docs/review/TECHNICAL_AUDIT.md` (hallazgos), `docs/review/RESIDUAL_REVIEW.md` (correcciones residuales), `docs/review/CLOSURE_REPORT.md` (cierre, abierto).

## Leyenda

La versión 1.0 usaba «APROBADO» para significar «está descrito en un documento». Eso confundía tres cosas distintas: que algo esté escrito, que esté calculado y que esté comprobado. Se sustituye por siete estados, y **ninguno se lee como «funciona»**:

| Marca | Significado | Qué NO significa |
|---|---|---|
| **A-DEF** | Aprobado **por definición**: es una decisión de diseño documentada y coherente con el resto. | No significa que se haya medido ni ejecutado. |
| **DIS** | **Diseñado, no ejecutado**: el mecanismo, el esquema o la prueba están especificados; no hay implementación ni corrida. | No significa que funcione. |
| **CALC** | **Verificado por cálculo**: la aritmética se comprobó y la fórmula se muestra. | No significa que la magnitud física sea la estimada. |
| **FUENTE** | **Verificado por fuente externa**: metadatos y, cuando se indica, DOI comprobados. | No significa que el resultado se replique aquí. |
| **EXP** | **Verificado por experimento** ejecutado en este proyecto. | — (**ningún punto tiene este estado**) |
| **PROPIETARIO** | **Pendiente de aprobación del propietario**. | No es un defecto; es una decisión que no tomamos. |
| **NO VERIF** | **No verificado** y declarado: no se pudo comprobar en esta fase y no se usa como si lo estuviera. | No significa que sea falso; significa que no se sabe. |

---

## 1. Integridad científica

| Punto | Estado | Evidencia / motivo |
|---|---|---|
| Las afirmaciones tienen fuentes trazables | FUENTE (parcial) | `SOURCE_REGISTER.md`: 35 entradas, todas en N2; **solo 2 en N3**; 33 con DOI pendiente |
| Preprints y revisados por pares se distinguen | A-DEF | columna `Tipo` (PR/PP/TR/IMPL/PAT/SEC) |
| El prior art se busca en terminología adyacente | PROPIETARIO | búsqueda no sistemática; patentes no ejecutadas |
| Las afirmaciones de novedad son prudentes y acotadas | A-DEF | `DESIGN_REVIEW` §3 y §11: «no encontramos», nunca «no existe» |
| Las hipótesis son falsables | A-DEF | `HYPOTHESIS_MATRIX.md`, columna de falsación en las seis |
| Se reconocen resultados negativos y limitaciones | A-DEF | `TECHNICAL_AUDIT` §6, `DESIGN_REVIEW` §11 |
| Cada cifra declara si es estimación o cálculo | A-DEF | marcas [EST] / [CALC] |
| Ningún experimento se presenta como ejecutado | A-DEF | cabeceras de D2–D7 y de este paquete |

## 2. Arquitectura

| Punto | Estado | Evidencia / motivo |
|---|---|---|
| Los componentes tienen responsabilidad única | A-DEF | `ARCHITECTURE` §2 |
| Interfaces y esquemas especificados | A-DEF | `obs/2`, `act/2`, `probe/1`, tablas SQLite |
| Mecanismos neuronales y no neuronales separados | A-DEF | `COGNITIVE_SYSTEMS` §1 |
| Ningún componente existe solo por sofisticación | A-DEF | seis componentes eliminados del MVP |
| El render está separado de la cognición | DIS | `VIRTUAL_WORLD` §4 y §9; sin implementación |
| Las fronteras perceptivas impiden fuga de estado oculto | DIS | contrato rediseñado y tres pruebas definidas; **E10 no ejecutado** |
| La memoria registra procedencia e incertidumbre | DIS | procedencia: `COGNITIVE_SYSTEMS` §2. **La incertidumbre no se descompone en el MVP** (§4.2); solo hay cuantiles de residuo |
| El crecimiento está acotado y es reversible | DIS | `COGNITIVE_SYSTEMS` §7; fuera del MVP |
| Existe un ciclo de vida físico de la memoria coherente | DIS | `COGNITIVE_SYSTEMS` §3.2.1: una sola sede del payload, transiciones ordenadas, hash y pérdida accidental distinguibles |

## 3. Eficiencia

| Punto | Estado | Evidencia / motivo |
|---|---|---|
| Los presupuestos declaran sus supuestos | A-DEF | `RESOURCE_BUDGET` §2–§5 |
| Se considera ejecución solo en CPU | A-DEF | toda la arquitectura; sin GPU |
| CPU, RAM, latencia y almacenamiento son medibles y distintos | CALC | `RESOURCE_BUDGET` §1 y §4: dos presupuestos separados (`B_cpu` 40 ms, `B_wall` p95 120 ms); aritmética comprobada |
| Las afirmaciones de energía exigen medición directa | A-DEF | §7: no se reporta energía sin medidor |
| Los baselines usan condiciones equivalentes | A-DEF | `EXPERIMENT_PLAN` §3, presupuesto de ajuste de B2 |
| La capacidad se evalúa junto al consumo | A-DEF | H1–H6 con ambas magnitudes; A6 con regla única |
| El coste de la memoria externa está contabilizado | CALC | `RESOURCE_BUDGET` §5: proyección a 10³/10⁴/10⁵ episodios y separación caliente/frío |
| Qué está acotado y qué crece está definido | A-DEF | `RESOURCE_BUDGET` §5.5; H1 reformulada |
| `MU` está calibrada contra una medición | DIS | definición fijada; valor por operación se mide en E9 |

## 4. Calidad experimental

| Punto | Estado | Evidencia / motivo |
|---|---|---|
| Hay baselines y ablaciones | A-DEF | B1–B5, E8 (4 brazos), E11, E12 |
| Las tareas miden transferencia y retención, no solo memorización | A-DEF | T1 con variantes, E5, E7 |
| Se planifican repeticiones y semillas | A-DEF | 5 piloto / 34 confirmatorio primario / 45–49 secundario |
| Métricas y criterios definidos de antemano | A-DEF | `EXPERIMENT_PLAN` §5–§8, pre-registro |
| Las condiciones de fallo son explícitas | A-DEF | columna de falsación y criterios A1–A11 |
| Los resultados son reproducibles | DIS | manifiesto y `reproduce.sh` definidos; sin código |
| **El tamaño de muestra está justificado** | CALC | `HYPOTHESIS_MATRIX` §5: n = 34 da 0,83 para las primarias a α = 0,05; **0,61 si se corrige una familia de seis**; 45–49 para 0,80 corregido. MDES del piloto `d_z ≈ 1,25` |
| Exploratorio y confirmatorio están separados | A-DEF | `EXPERIMENT_PLAN` §1 y §6 |
| La contaminación por etiquetas está controlada | DIS | canal `probe/1`, T-permutación; no ejecutado |
| Los fallos técnicos tienen regla predefinida | A-DEF | `HYPOTHESIS_MATRIX` §5.5 |

## 5. Practicidad

| Punto | Estado | Evidencia / motivo |
|---|---|---|
| El MVP cabe en un ordenador modesto | DIS | 250–400 MB y p95 ≤ 120 ms son **[EST]**, no mediciones |
| **El calendario es coherente** | CALC | `MVP_AND_ROADMAP` §3: semanas = horas/20, suma 12,0; trabajo de una persona en serie |
| Dependencias y licencias auditadas | NO VERIF | tabla declarada; **ninguna licencia comprobada en un commit** |
| Funciona sin conexión tras la instalación | A-DEF | sin APIs ni servicios |
| Ningún servicio de pago es obligatorio | A-DEF | coste 0 € |
| Los hitos son verificables | A-DEF | `MVP_AND_ROADMAP` §3 y §3.2 |

## 6. Cierre

| Punto | Estado | Evidencia / motivo |
|---|---|---|
| Están todos los entregables exigidos | A-DEF | `README.md` §Documentos |
| Las preguntas abiertas están listadas | A-DEF | `CLOSURE_REPORT` §6 y §11 |
| **La validez del contrato de percepción está demostrada** | DIS | tres pruebas definidas, **ninguna ejecutada** |
| **La medición del metabolismo está hecha** | DIS | instrumentos y límites definidos; E9 no ejecutado |
| El propietario ha revisado y aprobado el diseño | PROPIETARIO | revisión en curso; esta entrega responde a su primera revisión |
| El paquete está en una rama y un PR en borrador | PROPIETARIO | rama `audit/design-corrections-01`; PR #2 en borrador |

---

## Resumen

| Estado | Nº |
|---|---:|
| A-DEF (aprobado por definición) | 28 |
| DIS (diseñado, no ejecutado) | 11 |
| CALC (verificado por cálculo) | 4 |
| FUENTE (verificado por fuente externa) | 1 (parcial: 2/35 en N3) |
| EXP (verificado por experimento) | **0** |
| PROPIETARIO (pendiente de aprobación) | 3 |
| NO VERIF (no verificado, declarado) | 1 |
| **Total** | **48** |

El recuento se obtuvo contando las filas de las seis tablas, no estimándolo: la versión anterior de esta misma tabla decía 44 ítems con 26/9/4/1/0/3/1, cifras que no cuadraban con sus propias filas (hay 48). **Corregido.**

**Lectura:** 28 puntos son decisiones de diseño coherentes; 11 están diseñados y no ejecutados; 4 son aritmética comprobada; 1 tiene respaldo externo parcial; **ninguno está verificado por experimento**. La versión 1.0 marcaba 32 como «APROBADO» y decía «el diseño está aprobado como documento»: eso era exactamente la confusión que esta tabla elimina.
