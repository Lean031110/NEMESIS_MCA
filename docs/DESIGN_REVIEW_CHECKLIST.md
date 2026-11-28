# NÉMESIS MCA — Checklist de revisión de diseño

Revisión de las fases 2, 3 y 4, versión 1.3 · 2026-11-28 · Rama `audit/design-corrections-01`
Referencias: `docs/review/TECHNICAL_AUDIT.md` (hallazgos), `docs/review/RESIDUAL_REVIEW.md` (correcciones residuales), `docs/review/FINAL_COHERENCE_REVIEW.md` (fases 3, 4 y reconciliación final), `docs/review/CLOSURE_REPORT.md` (cierre, abierto).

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
| La compactación `RAW → GIST` libera bytes de verdad | DIS | `COGNITIVE_SYSTEMS` §3.2.1: `payload` → `payload_z` comprimido; **no se afirma que el archivo mengüe**: se reportan bytes vivos, `page_count`, `freelist_count` y tamaño de `nemo.db`/`-wal`/`-shm`, con `auto_vacuum = INCREMENTAL` declarado; cuatro hashes comparados con su igual |
| El vaciado físico de SQLite está especificado | DIS | `ARCHITECTURE` §7: `auto_vacuum = INCREMENTAL` antes de crear las tablas y `incremental_vacuum` en mantenimiento; **no medido**: no hay base de datos |
| La identidad perceptiva persiste sin identificadores del mundo | DIS | `COGNITIVE_SYSTEMS` §2.3: `iid` generado por el agente, `match_conf` con umbrales, abstención en la banda incierta, fusiones y separaciones registradas |

## 3. Eficiencia

| Punto | Estado | Evidencia / motivo |
|---|---|---|
| Los presupuestos declaran sus supuestos | A-DEF | `RESOURCE_BUDGET` §2–§5 |
| Se considera ejecución solo en CPU | A-DEF | toda la arquitectura; sin GPU |
| CPU, RAM, latencia y almacenamiento son medibles y distintos | CALC | `RESOURCE_BUDGET` §1 y §4: dos presupuestos separados (`B_cpu` 40 ms, `B_wall` p95 120 ms); aritmética comprobada |
| Las afirmaciones de energía exigen medición directa | A-DEF | §7: no se reporta energía sin medidor |
| Los baselines usan condiciones equivalentes | A-DEF | `EXPERIMENT_PLAN` §3, presupuesto de ajuste de B2 |
| La capacidad se evalúa junto al consumo | A-DEF | `ARCHITECTURE` §5.8: regla conjunta capacidad + CPU amortizada + p95/p99 + RSS; ninguna magnitud se convierte en otra |
| El coste de entrenamiento entra en el total | DIS | `RESOURCE_BUDGET` §3: CPU amortizada por decisión = (ciclos + entrenamiento + consolidación)/decisiones; sin medición aún |
| El ciclo no degenera en un bucle de 20 Hz virtuales | A-DEF | `VIRTUAL_WORLD` §2.1 y `ARCHITECTURE` §6: 8 ciclos/s reales máximo, cola de profundidad 1 con fusión, **siete contadores** y `obs_frames_lost / obs_frames_generated ≤ 1 %` |
| El protocolo de acción no descarta acciones por llegar tarde | DIS | `VIRTUAL_WORLD` §8: `decision_id` + `obs_tick` + `valid_until_tick`, revalidación de precondiciones y motivos `EXPIRED`/`PRECONDITION_FAILED`; **no implementado** |
| El coste de la memoria externa está contabilizado | CALC | `RESOURCE_BUDGET` §5: proyección a 10³/10⁴/10⁵ episodios y separación caliente/frío |
| Qué está acotado y qué crece está definido | A-DEF | `RESOURCE_BUDGET` §5.5; H1 reformulada |
| `MU` está calibrada contra una medición | DIS | definición fijada; valor por operación se mide en E9 |

## 4. Calidad experimental

| Punto | Estado | Evidencia / motivo |
|---|---|---|
| Hay baselines y ablaciones | A-DEF | B1–B5, E8 (4 brazos), E11, E12 |
| Las tareas miden transferencia y retención, no solo memorización | A-DEF | T1 con variantes, E5, E7 |
| Se planifican repeticiones y semillas | A-DEF | 5 piloto / **41** confirmatorio primario (potencia conjunta 0,871–0,910 con el IUT adoptado) / secundarias **exploratorias** a 41; **≈ 53** si se confirman (§5.6, §5.9) |
| Métricas y criterios definidos de antemano | A-DEF | `EXPERIMENT_PLAN` §5–§8, pre-registro |
| Las condiciones de fallo son explícitas | A-DEF | columna de falsación y criterios A1–A11 |
| Los resultados son reproducibles | DIS | manifiesto y `reproduce.sh` definidos; sin código |
| **El tamaño de muestra está justificado** | CALC | `HYPOTHESIS_MATRIX` §5.2 y **§5.9**: la conjunción de H1 da **0,781–0,858** a n = 34 y **0,871–0,910** a n = 41 (IUT unilateral, ρ_c 0–0,9), con intervalos de Wilson por celda; mínimo 30–35; 0,808 bilateral describe una prueba única (0,888 unilateral); piloto n = 5 → potencia 0,141 y MDES **`d_z ≈ 1,68`** |
| La interpretación estadística de H1 es única | CALC | `HYPOTHESIS_MATRIX` §2.3: alternativas A (IUT unilateral, α = 0,05 por componente) y B (IC bilateral, α efectivo 0,025) evaluadas con potencia y tamaño; **A adoptada**; B documentada con su coste (0,765–0,840 a n = 41) |
| La rama CR′ está formalizada y tiene potencia propia | CALC | `HYPOTHESIS_MATRIX` §2.4–§2.4.2: ramas CR y CR′ con nula, margen y regla de rechazo propios; selección de campaña solo por `S(0)`, antes de `S(100)`; potencia **no** heredada de CR (0,17–0,56 a n = 41 con los supuestos declarados); error de tipo I de la rama ≤ 0,05 en la rejilla simulada; la unión de las dos nulas **no** está controlada → **parcial / no verificado**, decisión D-22; `SD_ΔS` y `P(S(0)<20)` sin medir |
| La familia secundaria no se presenta como confirmatoria | CALC | `HYPOTHESIS_MATRIX` §5.6: Holm **con t pareada** (20.000 réplicas); a n = 34, 0,69–0,73 marginales y 0,39–0,62 de rechazar toda la familia; FWER 0,033–0,0495 con intervalos de Wilson que alcanzan 0,05 en ρ = 0 y FWER parcial 0,032–0,044; **≈ 53** para 0,80 solo con ρ ≥ 0,2 → **exploratoria** |
| H1 se prueba contra sus umbrales y no contra cero | CALC | `HYPOTHESIS_MATRIX` §2.3: `H0₁: μ_CR ≤ 0,30 ∨ μ_VD ≤ 10`, IUT con cotas **unilaterales** del 95 %; α = 0,05 por componente sin repartir |
| H2 tiene un único comparador primario normativo | PROPIETARIO | `HYPOTHESIS_MATRIX` §5.10 y §2: **B decide**; A se reporta como comprobación secundaria y no decide; D es oráculo retrospectivo. Pendiente de ratificación (§11.19) |
| La puntuación `S` tiene una sola fórmula | CALC | `HYPOTHESIS_MATRIX` §2.2: `S = 100·(4T₁+5T₂+4T₃)/13`, idéntica en `S(0)`, `S(50)`, `S(100)` y baselines |
| Fuga semántica y enseñanza lingüística están separadas | DIS | `VIRTUAL_WORLD` §7.3: P-verdad, P-texto y P-ambos; **tres espías** y AUC por **límite superior del IC en episodios de prueba**; no se afirma que la fuga esté eliminada |
| Las condiciones del MVP corresponden a brazos concretos | A-DEF | `EXPERIMENT_PLAN` §3.3: M1 = C = M-struct-prov; M2 = M-flat; M3 = B; M4 = C; A = B3; D offline |
| Exploratorio y confirmatorio están separados | A-DEF | `EXPERIMENT_PLAN` §1 y §6 |
| La contaminación por etiquetas está controlada | DIS | canal `probe/1`, T-permutación; no ejecutado |
| Los fallos técnicos tienen regla predefinida | A-DEF | `HYPOTHESIS_MATRIX` §5.5 |

## 5. Practicidad

| Punto | Estado | Evidencia / motivo |
|---|---|---|
| El MVP cabe en un ordenador modesto | DIS | 250–400 MB y p95 ≤ 120 ms son **[EST]**, no mediciones |
| **El calendario es coherente** | CALC | `MVP_AND_ROADMAP` §3: semanas = horas/20, suma 12,0; trabajo de una persona en serie; §8: total **48** = 12 + 36, F5 no se cuenta dos veces |
| La escala temporal se deriva de una sola definición | CALC | `VIRTUAL_WORLD` §2.2: 1× = 1 s virtual/s real; día virtual 24 h a 1×, 24 min a 60×; 10 h virtuales = 10 min a 60× |
| Dependencias y licencias auditadas | NO VERIF | tabla declarada; **ninguna licencia comprobada en un commit** |
| Funciona sin conexión tras la instalación | A-DEF | sin APIs ni servicios |
| Ningún servicio de pago es obligatorio | A-DEF | coste 0 € |
| Los hitos son verificables | A-DEF | `MVP_AND_ROADMAP` §3 y §3.2 |

## 6. Cierre

| Punto | Estado | Evidencia / motivo |
|---|---|---|
| Están todos los entregables exigidos | A-DEF | `README.md` §Canonical documents; los originales de `main` están en la raíz, byte a byte y marcados como superados |
| Las preguntas abiertas están listadas | A-DEF | `CLOSURE_REPORT` §6 y §11 |
| **La validez del contrato de percepción está demostrada** | DIS | tres pruebas definidas, **ninguna ejecutada** |
| **La medición del metabolismo está hecha** | DIS | instrumentos y límites definidos; E9 no ejecutado |
| El propietario ha revisado y aprobado el diseño | PROPIETARIO | revisión en curso; esta entrega responde a su cuarta revisión |
| El propietario ha aprobado la regla conjunta de H2 y el mecanismo de reidentificación | PROPIETARIO | `CLOSURE_REPORT` §11.11 y §11.12: son decisiones de diseño, no defectos |
| El paquete está en una rama y un PR en borrador | PROPIETARIO | rama `audit/design-corrections-01`; PR #2 en borrador |

---

## Resumen

| Estado | Nº |
|---|---:|
| A-DEF (aprobado por definición) | 30 |
| DIS (diseñado, no ejecutado) | 17 |
| CALC (verificado por cálculo) | 10 |
| FUENTE (verificado por fuente externa) | 1 (parcial: 2/35 en N3) |
| EXP (verificado por experimento) | **0** |
| PROPIETARIO (pendiente de aprobación) | 5 |
| NO VERIF (no verificado, declarado) | 1 |
| **Total** | **64** |

Recuento obtenido parseando las seis tablas, no contado a mano. La fase 4 añade cuatro filas (dos DIS, dos CALC) y la ronda de reconciliación tres (dos CALC, una PROPIETARIO); ninguna pasa a EXP: sigue sin haber nada medido.

El recuento se obtuvo contando las filas de las seis tablas, no estimándolo: las versiones anteriores de esta misma tabla decían 44 y después 48 ítems con cifras que no cuadraban con sus propias filas. **Corregido.**

**Lectura:** 30 puntos son decisiones de diseño coherentes (**A-DEF**); 17 están diseñados y no ejecutados (**DIS**); 10 son aritmética comprobada (**CALC**); 1 tiene respaldo externo parcial (**FUENTE**); 5 son decisiones del propietario (**PROPIETARIO**); 1 se declara no verificado (**NO VERIF**); **ninguno está verificado por experimento (EXP = 0)**. Esos siete números suman los 64 registros de la tabla.

**Lo que el total no es.** 64 es el número de **registros de esta checklist**, no el de hallazgos de la auditoría (46) ni el de problemas pendientes: los estados DIS, CALC, FUENTE, PROPIETARIO y NO VERIF describen el tipo de evidencia, y varios registros cubren el mismo defecto. Tampoco es el número de preguntas abiertas: las decisiones pendientes son las 21 de `CLOSURE_REPORT` §11, de las que aquí solo se marcan las que afectan a un punto de la checklist.

**Historial de los recuentos.** La versión 1.0 marcaba 32 como «APROBADO» y decía «el diseño está aprobado como documento»: eso era exactamente la confusión que esta tabla elimina. La fase 3 añadió 9 ítems (48 → 57), la fase 4 cuatro (57 → 61) y la ronda de reconciliación tres (61 → 64). Las cifras 44, 48 y 57 que aparecieron en versiones anteriores de este mismo párrafo no cuadraban con sus filas y se retiran como antecedente.
