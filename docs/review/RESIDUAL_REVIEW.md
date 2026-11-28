# Informe de revisión residual — PR #2

**NÉMESIS MCA** · Respuesta a la revisión del propietario sobre `audit/design-corrections-01`
Fecha: 2026-11-27 · Rama: `audit/design-corrections-01` · PR: [#2](https://github.com/Lean031110/NEMESIS_MCA/pull/2) (borrador)

Naturaleza: **auditoría interna de consistencia** hecha por el mismo agente que redactó el diseño. No es una revisión independiente. No se ha escrito código, ni prototipos, ni workflows, ni infraestructura. No se ha ejecutado ningún experimento.

> **Aviso de vigencia (fase 4).** Este informe es el registro de la fase 2 y se conserva como historial. Cuatro de sus correcciones quedaron superadas y **no deben citarse como estado actual**: (i) los criterios de H1 se llamaban `C1`/`C2` sobre `S(50)` y ahora son **CR** y **VD** sobre `S(100)` (`HYPOTHESIS_MATRIX` §2.1–§2.3); (ii) la potencia de H1 no es 0,808 sino la de su conjunción, y las cifras vigentes son las de (v), no las de este párrafo; (iii) la simulación de Holm con `z` se sustituyó por **t pareada**, con **≈ 53** semillas para 0,80 de familia (§5.6); (iv) `ref` no es `HMAC(secret_episodio, world_id)` sino el procedimiento único de `ARCHITECTURE` §4.2; (v) la potencia de la conjunción se calcula con el **IUT unilateral** adoptado (0,789–0,856 a n = 34 y 0,873–0,912 a n = 41), de modo que el 0,695–0,754 que se cita abajo corresponde a la Alternativa B (IC bilateral) y **no** es el procedimiento vigente. El estado vigente está en `FINAL_COHERENCE_REVIEW.md` §6–§10.

---

## 1. Qué se revisó

Los trece puntos de la revisión del propietario, uno por uno, contra los documentos canónicos. En cada caso se buscó la contradicción **en todos los archivos donde aparecía**, no solo en el que se citaba, porque el defecto de la fase anterior fue corregir un documento y dejar otro con la cifra vieja.

Método:

1. Localizar cada afirmación y todas sus repeticiones (`grep` sobre cifras, umbrales, escalas y estados).
2. Comprobar la aritmética con la fórmula explícita (parámetros, potencia, semanas, tamaños).
3. Comprobar que la corrección no crea una contradicción nueva en otro documento.
4. Declarar lo que no se pudo verificar en lugar de maquillarlo.

---

## 2. Tabla de correcciones

| # | Problema | Archivo afectado | Corrección | Evidencia | Estado | ¿Decisión del propietario? |
|---|---|---|---|---|---|---|
| R-01 | Dos distribuciones de los 46 hallazgos: 13/17/14/2 frente a 13/16/14/3 | `TECHNICAL_AUDIT.md` §2, `CLOSURE_REPORT.md` §1, README, cuerpo del PR | Se cuenta por identificador: críticos AUD-01–13 (13), altos AUD-14–30 (17), medios AUD-31–44 (14), bajos AUD-45–46 (2) = 46. La distribución correcta es **13/17/14/2**. Se corrigieron los tres textos que decían 16/14/3. Ninguna severidad se movió | Tabla de reconciliación por rango de ID en `TECHNICAL_AUDIT` §2 | Corregido | No |
| R-01b | La auditoría se presentaba como «independiente» siendo del mismo agente | `TECHNICAL_AUDIT` cabecera y §1, README, `CLOSURE_REPORT`, `DESIGN_REVIEW` §11 | Se declara **auditoría interna de consistencia**, no independiente, no revisión por pares; se conserva como limitación en §6 | Texto explícito en la cabecera del informe de auditoría | Corregido | No |
| R-02 | El total neuronal del MVP (11.051) incluía un autoencoder de novedad que el diseño había eliminado | `RESOURCE_BUDGET.md` §2.2–2.3, `ARCHITECTURE.md` §11, `COGNITIVE_SYSTEMS.md` §5, `MVP_AND_ROADMAP.md` §1, §2.1, §6, `HYPOTHESIS_MATRIX.md` §2, `TECHNICAL_AUDIT` §4.4, `CLOSURE_REPORT` §2, §7, `DESIGN_REVIEW` §8, `README.md` | Autoencoder fuera de **todos** los totales. MVP = encoder **2.768** + predictor **7.731** = **10.499**. Referencia = 126.476 + 5.760 + 264 = **132.500**. Se verifican las dimensiones de cada módulo (encoder 1.200+1.568; GRU-32 con I=40 7.104; cabezas 528+33+66=627). Desglose obligatorio en todo informe | `RESOURCE_BUDGET` §2.2 y §2.3 con la fórmula de cada fila | Corregido | No (aritmética) |
| R-03 | n = 34 presentado como 80 % de potencia «con Holm» sobre seis hipótesis | `HYPOTHESIS_MATRIX` §5, `EXPERIMENT_PLAN` §1 y §6, `TECHNICAL_AUDIT` §4.7, `CLOSURE_REPORT` §7 y §11, `DESIGN_REVIEW` §6 | Dos comparaciones **primarias** (H1; H2 solo si H1 se rechaza) en secuencia fija a α = 0,05 → potencia 0,83 con n = 34. Familia **secundaria** H3–H6 con Holm → potencia 0,66 a n = 34; para 0,80 hacen falta 45 (4 comparaciones) o 49 (6). Endpoints primario y secundarios separados. n = 34 se conserva **solo** como hipótesis de planificación de las primarias | Tablas de potencia en `HYPOTHESIS_MATRIX` §5.2 | Corregido | **Sí** (§11.4 y §11.5: aceptar la secuencia fija y el tamaño de la campaña) |
| R-03b | La tabla de potencia subestimaba los efectos pequeños (0,10 con n = 5 y d_z = 0,5) | `HYPOTHESIS_MATRIX` §5.2, `TECHNICAL_AUDIT` §4.7 | Recalculado: 0,20 con n = 5; 0,35 con n = 10; 0,42 con n = 34 y d_z = 0,3. La conclusión no cambia (el piloto no decide), la cifra sí | Fórmula `Φ(√n·d_z − z_{1−α/2})` | Corregido | No |
| R-03c | Piloto de cinco semillas sin efecto mínimo detectable declarado | `HYPOTHESIS_MATRIX` §5.4 | MDES = **d_z ≈ 1,25** con potencia 0,80; 0,88 con potencia 0,50; semiancho del IC 95 % ≈ 1,24 d_z | Cálculo con t de Student y aproximación normal | Corregido | No |
| R-03d | Semillas sin pareo declarado y fallos técnicos sin regla | `HYPOTHESIS_MATRIX` §5.5, `EXPERIMENT_PLAN` §6 | Misma semilla en todos los brazos (mundo, layout, RNG de NPC, orden de tareas e ítems). Análisis principal: **t pareada** predefinida; Wilcoxon y bootstrap como sensibilidad predefinida, no elegidas por un test de normalidad. Exclusión solo por 4 causas técnicas independientes del resultado; reemplazos en orden pre-generado; recuento y sensibilidad reportados | `HYPOTHESIS_MATRIX` §5.5 | Corregido | No |
| R-03e | Riesgo de inflar n contando ventanas o episodios como semillas | `HYPOTHESIS_MATRIX` §5.1, `EXPERIMENT_PLAN` §6 | La unidad es la semilla; la agregación por corrida es una regla pre-registrada (media de los tres últimos bloques); prohibido contar ventanas o repeticiones como réplicas | Frase vinculante en §5.1 y §6 | Corregido | No |
| R-04 | H1 definida sobre 100 h mientras E5 dura 50 h | `HYPOTHESIS_MATRIX` §2, `COGNITIVE_SYSTEMS` §7, `EXPERIMENT_PLAN` E5, `TECHNICAL_AUDIT` §4, `DESIGN_REVIEW` §6 | Horizonte explícito: **50 h en E5**, **100 h en la campaña confirmatoria (F5)**. Misma cifra en todos los documentos; E5 declara la extensión | Fila H1 de la matriz y E5 | Corregido | No |
| R-04b | H1 afirmaba que el «coste total» no crece, mientras la BD crece linealmente | `HYPOTHESIS_MATRIX` §2, `RESOURCE_BUDGET` §5.5, `ARCHITECTURE` §1, `COGNITIVE_SYSTEMS` §3.2.1, `CLOSURE_REPORT` §5 | H1 se reformula: **coste activo por decisión acotado** (parámetros, CPU, latencia p95, RSS) y **almacenamiento lineal con límite declarado**. Se separan recursos acotados y crecientes; se definen mecanismos (GIST, SCHEMA_REF, ARCHIVED, PURGED), pérdida aceptable, conocimiento que debe sobrevivir y métricas de conservación (batería antes/después de compactar). Límites: RSS ≤ 700 MB, CPU ≤ 40 ms, p95 ≤ 120 ms, caliente ≤ 120 MB a 50 h, frío ≤ 1 GB a 100 h | `RESOURCE_BUDGET` §5.5 | Corregido | **Sí** (§11.3 y §11.8) |
| R-05 | CPU por ciclo y latencia de pared tratadas como la misma restricción («120 ms») | `ARCHITECTURE` §5.3, §6, §8, §11, `RESOURCE_BUDGET` §1, §4, §8, §10, `EXPERIMENT_PLAN` E9 y §5, `MVP_AND_ROADMAP` §3.2, §4, §6 | Dos presupuestos independientes: `B_cpu` (media ≤ 40 ms, p95 ≤ 60 ms, `process_time_ns`) y `B_wall` (p95 ≤ 120 ms, p99 ≤ 250 ms, `perf_counter_ns`). Instrumentos, límites y criterios de invalidación separados en todas las tablas | `ARCHITECTURE` §5.3 | Corregido | No |
| R-05b | Doble penalización del coste: `− λ·c_i` en la utilidad y restricción en el knapsack | `ARCHITECTURE` §5.5 | Se elimina el término de coste de la utilidad. El coste es **restricción**, no penalización; los empates se rompen por menor coste (lexicográfico). `λ` desaparece junto con su escala indefinida | `ARCHITECTURE` §5.5 | Corregido | **Sí** (cambia la forma de la política; §11.1) |
| R-05c | Operaciones esenciales, dependencias, costes no aditivos, RAM y recompensas sin tratar | `ARCHITECTURE` §5.4–5.6 | Knapsack sobre subconjuntos cerrados bajo prerequisitos; coste del conjunto como cota superior con guarda de 1,4; degradación con orden fijo y `budget_deficit` si el suelo no cabe; RAM como factibilidad; recompensa `ΔL/L_ref / ĉ` (sin λ); operaciones no replayables declaradas sin señal y cubiertas por exploración forzada | `ARCHITECTURE` §5.4–5.6 | Corregido | No |
| R-05d | El oráculo retrospectivo se usaba como si probara causalidad | `ARCHITECTURE` §5.6, `EXPERIMENT_PLAN` E4, `HYPOTHESIS_MATRIX` H2 | Se define como **cota superior con información perfecta sobre el mismo flujo**; se declara que no hay contrafactual ejecutado y que la afirmación causal descansa en la comparación aleatorizada A/B/C | Texto explícito en §5.6 y E4 | Corregido | No |
| R-05e | Tabla con cabecera `cpu_ns` pero valores en milisegundos | `RESOURCE_BUDGET` §4 | Cabecera `cpu_ms` y valores en ms, coherentes con el instrumento y con el presupuesto | `RESOURCE_BUDGET` §4 | Corregido | No |
| R-06 | Tres criterios distintos de éxito para H2 (10 % / 15 % / 25 %; puntos vs. relativo) | `HYPOTHESIS_MATRIX` H2, `EXPERIMENT_PLAN` E4, `ARCHITECTURE` §5.8, `MVP_AND_ROADMAP` A6, `DESIGN_REVIEW` §6 | **Regla única:** ≥ **10 puntos** de batería (escala 0–100) sobre A y B con p95 de pared igualado a 120 ms, **o** ≥ **25 %** menos CPU por decisión con capacidad no inferior en más de **5 puntos**. Cinco puntos = un ítem de 20: se justifica por la granularidad de la batería. Se usan puntos para capacidad y porcentaje solo para CPU | Los cinco archivos citan la misma frase | Corregido | **Sí** (§11.4) |
| R-07 | Actualización de confianza llamada bayesiana sin razones de verosimilitud; misma evidencia contada varias veces | `COGNITIVE_SYSTEMS` §2.1 | Se retira el nombre «bayesiano». `conf = (a+1)/(a+r+2)` con pseudo-conteos por procedencia, **supuesto de independencia declarado**; deduplicación a una unidad por `(fuente, ventana de 1 h virtual)`; calibración empírica por isotónica con ECE y Brier | `COGNITIVE_SYSTEMS` §2.1.1 | Corregido | **Sí** (aceptar una confianza heurística calibrada en lugar de «bayesiana») |
| R-07b | Penalización `conf ← conf·(1−κ)` sin justificación | `COGNITIVE_SYSTEMS` §2.2 | Sustituida por una unidad de refutación en el modelo Beta (`r ← r+1`); la confianza se capa a 0,5 para decidir mientras `DISPUTED`, como regla de acción explícita | `COGNITIVE_SYSTEMS` §2.2 | Corregido | No |
| R-07c | H4 no podía atribuir valor a la procedencia: solo se comparaba contra memoria plana | `EXPERIMENT_PLAN` E8 y E2, `HYPOTHESIS_MATRIX` H4, `COGNITIVE_SYSTEMS` §2.1, `DESIGN_REVIEW` §6 | Cuatro brazos con el mismo esquema y recuperación: M-flat, M-struct-**noprov**, M-struct-**prov**, M-struct-**scram** (procedencia permutada). Contraste primario prov vs. noprov; el valor de estructurar se reporta aparte. H4 reformulada como «la procedencia añade valor sobre estructurar» | `EXPERIMENT_PLAN` E8 | Corregido | **Sí** (§11.7) |
| R-08 | Curiosidad: `c₀` sin definir, `rel(z)` sin normalizar, error por celda sin reserva, riesgo de premiar la última observación fácil, separación epistémico/aleatorio inexistente con un solo predictor | `COGNITIVE_SYSTEMS` §4.1–4.2, §5 | `c₀` = coste de preparar una comprobación (0,2 ms [EST], calibrado en E9); `rel(z)` normalizado a [0,1] con pesos declarados; `e_z` sobre **reserva temporal** de episodios no usados en la actualización vigente; media de ventana con contracción; exigencia de dos ventanas consecutivas; `n_z < 3` sin `LP`. **Se retira la descomposición epistémico/aleatorio del MVP**: solo cuantiles del residuo, sin nombre epistémico; la descomposición pasa a F1 con E11 | `COGNITIVE_SYSTEMS` §4.1.1 y §4.2 | Corregido | **Sí** (§11.7: aceptar la reducción de la afirmación) |
| R-08b | Estímulo impredecible | `COGNITIVE_SYSTEMS` §4.3, `EXPERIMENT_PLAN` E3b | Se conserva E3b; el control no depende de un ensemble sino de la pendiente del error y del techo de intentos | E3b | Sin cambios (ya correcto) | No |
| R-09 | Ciclo de vida físico de la memoria indefinido: dónde está el payload, cómo se mueve, qué queda en `events` | `COGNITIVE_SYSTEMS` §3.2.1, `ARCHITECTURE` §7 | Esquema con **una sola sede** del payload por estado; transición a `ARCHIVED` en orden estricto (fichero → fsync → sha256 → manifiesto → `payload = NULL` → fila de ciclo de vida); `PURGED` borra fichero y conserva hash con `hash_verifiable = 0`; `belief_sources` con `source_lost`; `reason` en conjunto cerrado que distingue olvido deliberado de `LOSS_UNEXPECTED`; E2/E5 repiten la batería tras compactar | `COGNITIVE_SYSTEMS` §3.2.1, tabla de estados | Corregido | **Sí** (§11.8: política de retención) |
| R-10 | Escala de tiempo contradictoria (1 h virtual = 30 s reales frente a E9 a 60×) | `VIRTUAL_WORLD` §1, §2.2, §3.2, §11, `MVP_AND_ROADMAP` §2.1, §5, `EXPERIMENT_PLAN` E9 | Definición única: **1× = 1 s virtual por s real**; `turbo` sin cadencia y con throughput medido, no usado para comparar brazos. 10 h a 60× = 10 min nominales. **La conversión de esta fila estaba desplazada un factor 60** («60 s a 1×» es en realidad 60×); corregida en §6 y en `VIRTUAL_WORLD` §2.2 | Tabla de `VIRTUAL_WORLD` §2.2 | Corregido en fase 3 | No |
| R-10b | Calendario: etapas suman 13 semanas, total declara 12; solapamiento presupuesto sin justificar | `MVP_AND_ROADMAP` §3, `RESIDUAL_REVIEW` §2, `CLOSURE_REPORT` §9 | Semanas = horas/20 (0,8+2,0+1,0+1,4+1,4+1,4+1,6+1,6+0,8 = **12,0**). Se retira el solapamiento P5/P6: una persona, trabajo **secuencial**. El compromiso se expresa en horas; los hitos caen a mitad de semana | Tabla de etapas | Corregido | **Sí** (§11.2: 20 o 40 h/semana) |
| R-11 | SRC-0014 y SRC-0015 con autores «a verificar»; SRC-0034 sobreafirmaba un mínimo de cinco miembros | `SOURCE_REGISTER.md` (leyenda, SRC-0014, SRC-0015, SRC-0034, vacíos), `RESOURCE_BUDGET` §2.4, `ARCHITECTURE` §9, `DESIGN_REVIEW` §9, §11 | SRC-0014 = Renner, Sheldon, Zlotnik, Tao, Sornborger, Nat. Commun. 15:9691 (2024), DOI **10.1038/s41467-024-53827-9**, 96,3 % MNIST y 0,59 mJ/muestra. SRC-0015 = Ostrau, Klarhorst, Thies, Rückert, Front. Neurosci. 16:873935 (2022), DOI **10.3389/fnins.2022.873935**, «al menos cuatro órdenes de magnitud». SRC-0034 se reescribe: evaluaron 5 y 15 miembros, **no 3 ni 4**; no se cita como requisito. Escala N1–N5: 33/35 en N2, 2 en N3, 0 en N4/N5 | Filas del registro y leyenda | Corregido | **Sí** (§11.9: autorizar la verificación de los 33 DOI restantes y las patentes) |
| R-12 | La checklist marcaba «APROBADO» lo que solo estaba descrito | `DESIGN_REVIEW_CHECKLIST.md` (completa) | Siete estados: A-DEF, DIS, CALC, FUENTE, EXP, PROPIETARIO, NO VERIF. Recuento contado sobre las filas: 28 / 11 / 4 / 1 / **0** / 3 / 1 = 48. Se revisan los seis puntos señalados: muestra (CALC), coste de memoria (CALC), calendario (CALC), fuentes (FUENTE parcial), medición del metabolismo (DIS), contrato de percepción (DIS) | `DESIGN_REVIEW_CHECKLIST.md` §Resumen | Corregido | No |
| R-13 | Entrega: documentos, README, checklist y cuerpo del PR debían actualizarse; historial conservado | `docs/**`, `README.md`, cuerpo del PR #2 | Todos los documentos canónicos actualizados en la misma rama; historial de commits intacto; PR sigue en **borrador**; este informe añadido | `git log` de la rama; PR #2 | Corregido | **Sí** (revisión explícita del propietario) |

---

## 3. Archivos tocados en esta revisión residual

| Archivo | Cambios |
|---|---|
| `docs/DESIGN_REVIEW_CHECKLIST.md` | Reescrita con siete estados |
| `docs/design/RESOURCE_BUDGET.md` | Parámetros, dos presupuestos, tabla `cpu_ms`, §5.5, resumen |
| `docs/design/ARCHITECTURE.md` | §5.3–5.6, §6, §8, §11 |
| `docs/design/COGNITIVE_SYSTEMS.md` | §2.1, §2.2, §3.2.1, §4.1–4.2, §5, §7 |
| `docs/design/VIRTUAL_WORLD.md` | §1, §2.2 (nueva), §2.3, §3.2, §11 |
| `docs/experiments/HYPOTHESIS_MATRIX.md` | H1, H2, H4, §5 completa, §7 |
| `docs/experiments/EXPERIMENT_PLAN.md` | §1, §6, E2, E4, E5, E8 |
| `docs/planning/MVP_AND_ROADMAP.md` | §1, §2.1, §3, §4, §5, §6, §8 |
| `docs/review/TECHNICAL_AUDIT.md` | Cabecera, §1, §2, §4.4, §4.7, §6, §7 |
| `docs/review/CLOSURE_REPORT.md` | Reescrito |
| `docs/review/RESIDUAL_REVIEW.md` | Nuevo (este documento) |
| `docs/research/SOURCE_REGISTER.md` | Leyenda, SRC-0014, SRC-0015, SRC-0034, vacíos |
| `docs/DESIGN_REVIEW.md` | §6, §8, §9, §11, §13 |
| `README.md` | Estado de la fase, cifras, carácter interno de la auditoría |

---

## 4. Verificación realizada

| Comprobación | Resultado |
|---|---|
| Aritmética de parámetros del MVP | encoder 1.200 + 1.568 = 2.768; GRU 3·(32·40 + 32·32 + 64) = 7.104; cabezas 528 + 33 + 66 = 627; predictor 7.731; **total 10.499** |
| Aritmética de la referencia | 4 × 31.619 = 126.476; + 5.760 + 264 = **132.500** |
| Potencia (normal, bilateral) — **cifra de la fase 2, corregida en §6** | n = 34: 0,83 a α = 0,05; 0,66 a α/4; 0,61 a α/6 para d_z = 0,5 (t no central: 0,808 / 0,610 / 0,549) |
| Semanas del calendario | 0,8 + 2,0 + 1,0 + 1,4 + 1,4 + 1,4 + 1,6 + 1,6 + 0,8 = 12,0; horas = 240 |
| Escala de tiempo | 1 h virtual a 60× = 1 s real; 10 h = 600 s = 10 min |
| Coherencia de cifras entre documentos | `grep` de 10.499, 7.731, 2.768, 132.500 y 11.051 en todo `docs/` y README |
| Enlaces relativos de los archivos nuevos | comprobados |
| Ausencia de código o workflows añadidos | `git diff --stat` solo toca `docs/` y `README.md` |

---

## 5. Lo que no se corrigió, y por qué

| Pendiente | Motivo | Dónde se declara |
|---|---|---|
| 33 DOI sin verificar | Requiere resolver cada identificador uno a uno; no se hizo en esta fase | `SOURCE_REGISTER` vacíos |
| Licencias de terceros | Ninguna se comprobó en un commit; no se adoptó código ajeno | `RESOURCE_BUDGET` §6, checklist |
| Búsqueda de patentes | No autorizada y no ejecutada; la novedad sigue sin establecerse | `STATE_OF_THE_ART` §7 |
| Ninguna medición | Fase de diseño; todo coste es [EST] o [CALC] | cabeceras de los documentos |
| n = 34 para las secundarias | **No se corrige inflando la muestra**: la familia se declara exploratoria; con Holm simulado la potencia marginal es 0,76 (m = 4) y 0,73 (m = 6), y para rechazar toda la familia harían falta 50 o 56 semillas | `HYPOTHESIS_MATRIX` §5.3 y §5.6 |
| Descomposición de incertidumbre | Fuera del MVP por falta de mecanismo defendible con un solo predictor | `COGNITIVE_SYSTEMS` §4.2 |

---

## 6. Correcciones de la fase 3 sobre este informe

La revisión de coherencia posterior (fase 3) encontró tres afirmaciones de **este mismo informe** que no se sostenían. Se corrigen aquí para que no queden como fuente de error:

| Fila de este informe | Lo que decía | Lo correcto (fase 3) |
|---|---|---|
| R-03 / R-03b | potencia 0,83 con n = 34 y 0,20 con n = 5 (aproximación normal) | t no central: **0,808** y **0,141**; el tamaño para 0,80 con `d_z = 0,5` es 34, no 32 |
| R-03c | efecto mínimo detectable del piloto `d_z ≈ 1,25` | **`d_z ≈ 1,68`** con t no central; 1,25 era la cifra normal |
| R-06 | regla de H2 en una frase, sin comparar CPU y latencia a la vez | regla conjunta G1 ∧ G2 ∧ (S1 ∨ S2) en `ARCHITECTURE` §5.8; la rama de capacidad exige ahora CPU no superior |
| R-10 | «1 h virtual = 60 s reales a 1×, 6 s a 10×, 1 s a 60×» | **desplazado un factor 60**: a 1× son 3.600 s; 60 s corresponden a 60×. El coste de pared de las campañas no cambia |
| R-11 (SRC-0014) | 96,3 % MNIST y 0,59 mJ/muestra como cifras únicas | cuatro cifras separadas (95,7 media / 96,3 mejor / 97,3 media y 97,5 mejor en top-1 previo al umbral) y ≈0,6 mJ por muestra |
| R-11 | potencia de la familia secundaria ≈ 0,61 a n = 34 | Holm simulado: 0,76 (m = 4) y 0,73 (m = 6) marginales; 0,61 era el primer paso α/4 |

El resto de R-01 a R-13 sigue vigente. El detalle de la fase 3 está en `docs/review/FINAL_COHERENCE_REVIEW.md`.

---

## 7. Estado final

- **Rama:** `audit/design-corrections-01`. `main` no se tocó.
- **PR:** #2, **en borrador**. No se solicita revisión de implementación ni aprobación.
- **Veredicto:** no se emite. La fase **no está cerrada**; queda a la espera de la revisión explícita del propietario y de las decisiones del `CLOSURE_REPORT` §11.
- **Código:** ninguno. Sin prototipos, scripts, workflows ni infraestructura.
