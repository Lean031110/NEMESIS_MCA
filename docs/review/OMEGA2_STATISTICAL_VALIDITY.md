# OMEGA-2 — Validez estadística del procedimiento adaptativo y reproducibilidad independiente

**NÉMESIS MCA** · 2026-11-28 · Rama `audit/design-corrections-01` · PR #2 (borrador)
Estado: **informe de auditoría**. No aprueba nada, no cierra la fase y no afirma nada sobre el rendimiento de NÉMESIS: hasta aquí se valida el **diseño estadístico**, no los resultados del sistema real.

Este informe responde a la instrucción OMEGA-2. Todos sus números se recomputan desde `tools/statistical-audit/` (ver §7) y se contrastan automáticamente con los documentos (§2).

**Revisión 2 (OMEGA2-REV-001 a 009), superada en las cifras por la revisión 3 (§11).** Las afirmaciones metodológicas de esta revisión siguen en pie; las cifras que dependen de la búsqueda de mínimos o de la correlación del modelo de razones han sido sustituidas por las de §11. Tres conclusiones de la primera versión de este informe han cambiado y el cambio se registra en el sitio donde estaba la afirmación, no en una nota al final: (i) la recomendación de «razón de medias» contradecía la definición normativa de H1 y al motor — se retira, y el estimando normativo sigue siendo la **media de razones** (§3.4); (ii) la columna de potencia legítima de la opción D aplicaba α a todas las condiciones y no era la misma regla — corregida y ampliada hasta `10⁻⁸` **medido**, no extrapolado (§4.4); (iii) todo lo que esta ronda propone está clasificado como **PROPUESTA OMEGA-2 — PENDIENTE DE APROBACIÓN D-22**, no como decisión adoptada (§5.0, §8).

**Revisión 3 (ronda correctiva OMEGA-3, 2026-11-29, rama `fix/omega3-statistical-audit`).** El propietario autorizó reparar la instrumentación y adoptó las decisiones D-17, D-18, D-21, D-22, D-23, D-24 y D-25 (§8, `DECISION_LOG` DEC-021). Esta revisión corrige los once defectos OMEGA3-001…011 (§11), regenera las cifras afectadas desde una ejecución nueva y **retira las que no eran reproducibles o no eran momentos poblacionales**. Los valores de esta revisión sustituyen a los de las dos anteriores; donde una cifra antigua cambia, el texto nuevo lleva la nueva y §11 dice por qué.

**Lectura de la palabra «propuesta» en este informe.** Ningún procedimiento normativo ha sido sustituido. El que rige sigue siendo el de `HYPOTHESIS_MATRIX` §2.3–§2.4: dos condiciones, IUT unilateral, rama elegida por `S(0)` y registrada en `branch_decision.json`. Lo que este informe hace es (a) demostrar qué falla en ese procedimiento, (b) comparar alternativas y (c) dejar la sustitución escrita como propuesta. Adoptarla es D-22, y D-22 no es del auditor.

---

## 0. Veredicto en una tabla

| # | Entregable pedido | Estado | Dónde |
|---|---|---|---|
| 1 | Diagnóstico definitivo del selector | **Resuelto**: es rechazo de una **componente**, no de la conjunción; no hay inflación de α, hay **afirmación de una cláusula no probada** | §1 |
| 2 | Reproducción de los resultados anteriores | **Lograda**: 22 valores publicados, 0 discrepancias fuera de Monte Carlo; 2 defectos de documentación corregidos | §2 |
| 3 | Comparación matemática de alternativas A–E | **Completa**, con un resultado de imposibilidad de A–C y un resultado de inviabilidad de D **limitado a los escenarios estudiados** | §4 |
| 4 | Simulación de las alternativas viables | **Hecha** para A, C, D y E; B es estructuralmente A | §4 |
| 5 | Propuesta de diseño corregido | **Adoptada el 2026-11-30 (D-26)**: F-B (reclamación fija relativa + VD) conserva la potencia bajo el modelo declarado; F-A/F-C quedan como secundarias y piden ≈126 semillas. D-22 fijó la lectura conjunta; D-26 fija cuál de las tres es la primaria | §5.0 |
| 6 | Tabla de garantías y limitaciones | Separadas en matemáticas / simulación / supuestos | §6 |
| 7 | Código reproducible y pruebas | **202 pruebas internas** (69 estadísticas, 63 del comparador estructural, 39 del manifiesto, 11 del verificador documental y 20 del recolector de métricas) más **21 pruebas** de la suite de referencia independiente, y un verificador de documentos con cobertura declarada (**31 filas, 68 valores**), en el estado posterior a la revisión OMEGA-3; en la primera redacción de este informe eran 41 pruebas y 16 filas / 40 valores; sin servicios de pago. `tools/` está **ratificado por el propietario** (D-24, §7.2) | §7 |
| 8 | Decisiones que requieren aprobación | **D-17, D-18, D-21, D-22, D-23, D-25 y D-26 adoptadas por el propietario**; D-24 ratifica la instrumentación (§8) | §8 |
| 9 | Registro de lo modificado en GitHub | Un commit nuevo, sin reescribir historia | §9 |

**Conclusión en una frase.** El procedimiento adaptativo no puede conservarse en su forma actual: no porque su error de tipo I esté inflado —no lo está, es incluso conservador— sino porque **decide sobre una afirmación que no ha probado**, y ninguna calibración de α corrige eso. La única familia de soluciones que alcanza el objetivo obligatorio (α ≤ 0,05 para el procedimiento confirmatorio completo) es **fijar la reclamación antes de la campaña y probar todas sus condiciones**; la elección entre las tres reclamaciones fijas posibles cuesta potencia y es del propietario (D-22).

---

## 1. Diagnóstico definitivo del selector (OMEGA2-AUD-001)

### 1.1 Qué se contabilizó como «rechazo»

La cifra de 0,6695 se obtuvo contando `p_comp ≤ 0,05 ∧ p_VD ≤ 0,05`, donde `p_comp` es el valor p de **la componente que la rama seleccionada decide**:

- rama **CR** (todas las `S(0) ≥ 20`) → `μ_CR > 0,30`, variable `CR_i = (S(100)_i − S(0)_i)/S(0)_i`;
- rama **CR′** (alguna `S(0) < 20`) → `μ_ΔS > 15`, variable `ΔS_i = S(100)_i − S(0)_i`.

Es decir: se contabilizó el **rechazo de la nula de la rama aplicada**, no el de una nula que cubra las dos condiciones de la frase que H1 enuncia. El motor distingue ahora los eventos por separado, y ésa es la primera corrección: sin esa separación, «rechazo» significa dos cosas distintas en la misma tabla.

| Evento | Definición operativa |
|---|---|
| `e_comp` | rechaza la componente de la rama seleccionada (`CR` o `ΔS` según `min S(0)`) |
| `e_vd` | rechaza `μ_VD > 10` |
| `e_decision` | `e_comp ∧ e_vd` — **el procedimiento tal como está escrito** |
| `e_abs` | rechaza la condición absoluta **fija** `μ_ΔS > 15` (en cualquier rama) |
| `e_rel` | rechaza la condición relativa **fija** `μ_CR > 0,30` |
| `e_salvaged` | `e_decision ∧ e_abs` — la decisión sobrevive a la lectura anidada |

### 1.2 Recuentos, denominadores e intervalos de Wilson

Modelo declarado (el de `HYPOTHESIS_MATRIX` §2.4.2): `S(0)_i ∼ N(μ0, σ0²)`, cinco mediciones con SD 3 y su media, `CR_i` y `VD_i` normales con `SD_CR = 0,30`, `SD_VD = 20`, `ρ_{CR,VD} = 0,5`, `ΔS_i = CR_i·S(0)_i`; 41 semillas, 20 000 réplicas por celda, semilla maestra 20261128.

| Celda (μ0; σ0) | μ_CR | E[ΔS] | P(rama CR) | **Decisión** (recuento/20.000) [IC 95 %] | De ellas en CR | De ellas en CR′ | **Salvadas** (también `e_abs`) |
|---|---:|---:|---:|---|---:|---:|---:|
| (32; 3) | 0,40 | **12,8** | 0,9944 | **0,6700** (13.400) [0,6635; 0,6765] | **13.400** | **0** | **0,0006** (11) |
| (25; 2) | 0,55 | **13,8** | 0,4592 | **0,4607** (9.214) [0,4538; 0,4676] | 9.172 | 42 | 0,0039 (77) |
| (40; 4) | 0,375 | **15,0** | 0,9999 | **0,4776** (9.552) [0,4707; 0,4845] | 9.552 | 0 | 0,0489 (978) |

Las tres filas reproducen las cifras publicadas (0,6695 / 0,4577 / 0,4739) dentro de Monte Carlo; la diferencia es de 1–2 errores típicos con 20 000 réplicas.

### 1.3 La descomposición responde la pregunta

**13.400 de las 13.400 decisiones de la primera fila vienen de la rama CR, y ninguna de la rama CR′.** En esa configuración `μ_CR = 0,40 > 0,30`, de modo que la nula de la rama CR es **falsa**: esos 13 400 rechazos son rechazos **correctos de la nula equivocada**. La cláusula que falla es la otra: `E[ΔS] = 12,8 ≤ 15`, es decir, la mejora absoluta que H1 enuncia («+15 puntos» en la reserva, o «+30 %» que a `S(0) = 32` equivale a 9,6 puntos) **no se cumple**, y el procedimiento la declara cumplida.

Por tanto:

- **No es un falso rechazo de la hipótesis global completa**, porque esa hipótesis no se probó nunca;
- **es el rechazo de una hipótesis componente**, y el rechazo es verdadero para esa componente;
- **lo que falla es la conclusión**, no el nivel: se informa «H1 sostenida» cuando la afirmación que H1 hace en términos absolutos es falsa;
- sólo **11 de 20 000** campañas (0,0006) sobrevivirían a la lectura anidada, y **0** de las 42 decisiones de la rama CR′ de la segunda fila.

### 1.4 Cuál es el error de tipo I real del procedimiento

En la rejilla de nulidad de §2.4.2 (`μ_CR = 0,30`, `μ_VD = 10`) la **decisión conjunta** se produce en **40 de 20 000** campañas (0,0020 [0,0015; 0,0027]) con `ρ_{S0,CR} = 0` y en 73 de 20 000 (0,0037) con `ρ_{S0,CR} = +0,5`. Es decir: **el procedimiento es conservador respecto de su propia nula** (≈0,2–0,4 %, no 5 %), porque exige además la rama CR, que sólo aparece en el 13 % de las campañas.

Eso tiene una consecuencia que hay que decir sin adornos: **el problema no es de calibración**. Ajustar α, repartirlo o endurecer umbrales no convierte en válida una decisión sobre una cláusula que no se contrastó. Con α → 0 la tasa de 0,67 baja, pero también baja a cero la potencia de la reclamación legítima (cuantificado en §4.4): el defecto es de **definición de la hipótesis**, no de nivel.

### 1.5 Los tres mecanismos, separados

1. **Selección de la tesis.** La rama no elige un método distinto para la misma cantidad: elige **qué cantidad** se contrasta. `μ_CR > 0,30` y `μ_ΔS > 15` son parámetros distintos de un espacio distinto (adimensional frente a puntos). Una hipótesis cuyo contenido depende del dato no es una hipótesis en el sentido de Neyman–Pearson, y su «nivel» no acota el error de ninguna afirmación fija.
2. **Desplazamiento del estimando.** El selector condiciona sobre `min_i S(0)_i ≥ 20`. Condicionar sobre una variable correlacionada con el resultado cambia la distribución del estimando. Medido (§2.3): la tasa de rechazo **condicional a la rama CR** pasa de **0,0208** (ρ = −0,5) a **0,0918** (ρ = +0,5), y vale **0,0580 [0,0497; 0,0676]** con ρ = 0, es decir **por encima de α**. La tabla de §2.4.2 Result 2 publicaba 0,0059–0,0263 «por debajo de 0,05 en todas las celdas»: **no se reproduce y su conclusión es falsa** (OMEGA2-AUD-002).
3. **Inversión de los márgenes.** `ΔS = CR·S(0)` hace que `CR > 0,30` equivalga a `ΔS > 0,30·S(0)`. Por debajo de `S(0) = 50` el 30 % relativo pide **menos** que 15 puntos (a `S(0) = 40`, 12 puntos); por encima, más. El selector, al buscar el mínimo de `S(0)`, prefiere sistemáticamente el régimen donde **el margen relativo es el flojo**, y lo hace en el 87 % de las campañas planificadas (§3).

### 1.6 Lo que este diagnóstico no autoriza a decir

- No autoriza a decir que el diseño «infla el error de tipo I»: no lo infla (0,002–0,004).
- No autoriza a decir que la rama CR sea inválida: su contraste es válido para su propio parámetro.
- **Sí** autoriza a decir que, mientras H1 se enuncie con dos condiciones y se contraste una sola, la conclusión publicada no está respaldada por el procedimiento. Y que la salida no es calibrar el selector, sino **fijar la reclamación**.

---

## 2. Reproducción de los resultados anteriores (OMEGA2-AUD-005)

### 2.1 Qué se conservó y qué se reimplementó

El programa temporal de la ronda OMEGA no se conservó. Se ha escrito un motor nuevo (`tools/statistical-audit/omega_sim.py`, 700 líneas) que implementa el **modelo declarado** en los documentos, con las fórmulas escritas en cada función. **No es el mismo programa**: es una reimplementación independiente, y lo que se afirma es lo que se puede afirmar —que reproduce los valores publicados dentro del error de Monte Carlo—, no que sea el original.

### 2.2 Resultado de la comprobación

`python check_documents.py` compara línea a línea las filas que declara (hoy **31 filas, 68 valores**; §7.1 las enumera todas; la primera redacción de este informe declaraba 16 filas y 40 valores) con una ejecución nueva y falla si algo se sale de la tolerancia (tres errores típicos de Monte Carlo). La tabla siguiente detalla el bloque de `HYPOTHESIS_MATRIX`; las tablas de §4.5, §11.3 y §11.4 se añadieron en la ronda OMEGA-3:

| Bloque | Valores publicados | Recomputados | Estado |
|---|---|---|---|
| §5.6 Holm, ρ = 0, n = 34 | FWER 0,0495; marginal 0,7284; P(todas) 0,3919; única verdadera 0,6108 | 0,0494; 0,7280; 0,3949; 0,6109 | **ok** |
| §5.6 Holm, ρ = 0,2 | 0,0464; 0,7194; 0,4479 | 0,0505; 0,7198; 0,4502 | **ok** |
| §5.6 Holm, ρ = 0,5 | 0,0430; 0,7101; 0,5302 | 0,0430; 0,7069; 0,5293 | **ok** |
| §5.9 conjunción A, n = 41 | 0,8714; 0,8751; 0,8871; 0,8989; 0,9096 | 0,8760; 0,8779; 0,8842; 0,8951; 0,9090 | **ok** |
| §5.9 conjunción A, n = 34 | 0,7815 (ρ=0); 0,8086 (ρ=0,5) | 0,7892; 0,8085 | **ok** |
| §5.9 conjunción B, n = 41 | 0,7652; 0,7984 | 0,7664; 0,7977 | **ok** |
| §2.4.2 Result 1, fila 40 | P(CR′) 0,8714 | 0,8700 | **ok** |
| §2.4.2 Result 3, fila (32;3) | 0,6695 | 0,6700 | **ok** |
| §2.4.2 Result 3, fila (40;4) | 0,4739 | 0,4776 | **ok** |

Mínimos de n reproducidos: conjunción A 36/34/33/32/30 para ρ = 0/0,3/0,5/0,7/0,9 (publicado 35/34/34/33/30; **±1 semilla**, dentro del ruido declarado); con `δ_VD = 0,35`, 55/54/54/53/53 (publicado 56–52 ±1); lectura bilateral, 44/42/42/37.

### 2.3 Dos defectos de documentación, corregidos

1. **La fila 35 de §2.4.2 Result 1 no corresponde a σ0 = 12.** Con `N(35; 12²)` la probabilidad de la rama de reserva es **0,9906 [0,9892; 0,9918]**, no 0,7339. El valor publicado se reproduce con **σ0 ≈ 7,98** (0,7380 [0,7319; 0,7440]). La tabla mezclaba parámetros; se corrige y se declara. Las filas 30 (σ0 = 10,07), 40 (11,99) y 45 (11,95) sí corresponden a σ0 = 12/10.
2. **La columna «SD entre semillas» (1,87; 1,56; 1,89; 1,27) no es la SD entre semillas.** Con σ0 = 12 la SD del mínimo de 41 `S(0)` es ≈ 4,8, y con esos valores la probabilidad de la rama sería indistinguible de 0. La columna se retira; se publica σ0, que es lo que el modelo usa.

Ninguno de los dos afecta a las conclusiones; ambos afectaban a la trazabilidad.

### 2.4 Lo que no se reproduce

Las cifras de las fases 3 y 4 cuyo generador y semilla no se conservaron siguen marcadas como superadas y **no** deben citarse. La rejilla de tipo I de §2.4.2 Result 2 se sustituye por la de §2.3 de este informe, que es la que sale del modelo declarado.

---

## 3. Equivalencia científica de CR y CR′ (OMEGA2-AUD-003, -006, -007)

### 3.1 Los dos umbrales no son el mismo criterio

`ΔS = CR · S(0)` implica `CR > 0,30 ⟺ ΔS > 0,30·S(0)` y `ΔS > 15 ⟺ CR > 15/S(0)`:

| S(0) | ΔS implícito por CR = 0,30 | CR implícito por ΔS = 15 | Más estricto |
|---:|---:|---:|---|
| 20 | 6,0 | 0,750 | absoluto |
| 30 | 9,0 | 0,500 | absoluto |
| 32 | 9,6 | 0,469 | absoluto |
| 40 | **12,0** | **0,375** | absoluto |
| 45 | 13,5 | 0,333 | absoluto |
| **50** | **15,0** | **0,300** | **coinciden** |
| 60 | 18,0 | 0,250 | relativo |

**Consecuencia incómoda:** en el régimen planificado (`S(0) ≈ 40`) **la reserva es más exigente que la rama por defecto**. El «criterio de reserva» no es una rebaja: es un endurecimiento, y se activa justo cuando `S(0)` es pequeño, que es cuando la razón es inestable. La denominación «reserva» describe la motivación (evitar el denominador pequeño), no el tamaño del listón.

### 3.2 Qué tamaño de efecto representa cada umbral

- `CR > 0,30` es una afirmación **relativa al cero propio**: +30 % de `S(0)`. A `S(0) = 40` son **+12 puntos**; a 60, +18.
- `ΔS > 15` es una afirmación **absoluta**: 15 puntos de una escala 0–100, con independencia de dónde empezara el agente.
- Con los valores de planificación (`μ_CR = 0,45`, `S(0) ∼ N(40; 12²)`), `E[ΔS] = 18` y `SD_ΔS = 13,7`: el efecto estandarizado de la cláusula absoluta es **`δ_ΔS = (18 − 15)/13,7 = 0,22`**, no 0,5. La cláusula absoluta es, con esos supuestos, **la más difícil de las tres**.
- Con `μ_CR = 0,45` y `SD_CR = 0,30`, **el 9 % de las semillas del modelo tienen `CR < 0`** (es decir `S(100) < S(0)`): el modelo normal de una razón admite retroceso, lo que es plausible, pero conviene declararlo como aproximación y no como generador exacto.

### 3.3 El selector introduce sesgo, y es del signo que agrava el problema

Medido con `S(0) ∼ N(40; 12²)`, `μ_CR = 0,45`, 41 semillas, 20 000 réplicas:

| Cantidad | Rama CR | Rama CR′ | Sin condicionar |
|---|---:|---:|---:|
| `E[ΔS]` | **18,61** | 17,90 | 18,00 |
| `E[S(0)]` | 41,30 | 39,79 | 40,00 |
| `E[CR]` | 0,451 | 0,450 | 0,450 |
| `corr(S(0), ΔS)` | — | — | **0,408** |
| P(rama) | 0,131 | 0,869 | — |

El selector **desplaza `ΔS` hacia abajo 0,70 puntos** (0,05 SD) y elige la rama en la que el margen relativo es más flojo. Y `corr(S(0), ΔS) = 0,41` aunque `ρ_{S0,CR} = 0`: **medir `S(0)` antes del tratamiento no hace la selección independiente del resultado**, porque `ΔS` contiene `S(0)` por construcción. Ésa es la refutación numérica de la premisa que sostenía el diseño.

### 3.4 Los dos estimandos de CR (OMEGA2-REV-001)

`μ_CR` admite dos definiciones que **no son la misma cantidad**, y hasta esta ronda el informe recomendaba una mientras el código implementaba la otra. Ésta es la reconciliación.

| | **Estimando 1 — media de razones** | **Estimando 2 — razón de medias** |
|---|---|---|
| Definición | `μ_CR = E[(S_i(100) − S_i(0))/S_i(0)]` | `R = (E[S(100)] − E[S(0)])/E[S(0)]` |
| Qué afirma | el crecimiento relativo **medio de una semilla típica** | el crecimiento relativo del **agregado** |
| Cantidad que se prueba | `CR_i` por semilla; t pareada unilateral sobre `CR_i − 0,30` | contraste lineal `E[ΔS − 0,30·S(0)] > 0`; t pareada sobre la diferencia |
| Bien definido si | `S(0) > 0` en **todas** las semillas | `E[S(0)] ≠ 0` |
| Sensible a | la cola izquierda de `1/S(0)` | la media de `S(0)` |
| Qué documento lo usa | **`HYPOTHESIS_MATRIX` §2.3 y §2.4**: «la media poblacional del crecimiento relativo por semilla». Es la definición **normativa** y no se cambia aquí | ningún documento lo definía; `EXPERIMENT_PLAN` §6 lo nombraba por error y se corrige |
| Motor | `formulation_cell(model="normal_ratio", estimand="mean_ratios")` | `formulation_cell(..., estimand="ratio_of_means")` |

**Qué calcula realmente el motor.** La ruta que produjo el 0,887 —`formulation_cell` con sus valores por omisión— genera `CR_i ∼ N(μ_CR, SD_CR²)` y aplica la t unilateral a las **razones individuales**. Implementa el **estimando 1**, que es el normativo; **no** implementa la razón de medias. La recomendación de la ronda anterior («razón de medias con IC de Fieller») no estaba respaldada por el código ni por la definición de H1: **se retira como recomendación**. OMEGA2-AUD-007 queda como *declaración del estimando*, que era su objeto, no como cambio de estimando.

**Consecuencias de elegir cada uno.**

- *Media de razones.* Es lo que H1 dice y lo que el motor simula bajo el **modelo normativo** `normal_ratio`, donde `CR` es normal y sus momentos existen (D-25). Bajo un modelo de razones de normales esa media **no existe**, y eso se demuestra por aritmética, no por simulación (OMEGA3-004): con `S(0) ∼ N(mu0, sd0²)` la densidad en cero es `φ(0) = exp(−mu0²/2sd0²)/(sd0·√(2π)) > 0` —con los valores de planificación, **1,2852·10⁻⁴**—, de modo que `E[1/|S(0)|] = ∞` y con ella `E[CR]` y `Var[CR]`. La cola se comporta como `t·P(|CR| > t) → 0,0048`, la firma de una media inexistente. El suelo `S(0) ≥ 20` de D-18 es una **regla operativa de selección**, no una truncación de la distribución, y por tanto **no** crea esos momentos: lo que hace es impedir que la campaña entre en el régimen donde la razón explota. Ninguna versión de este informe puede presentar medias, varianzas ni asimetrías muestrales de ese modelo como momentos poblacionales.
- *Razón de medias.* Es más estable y no depende de `1/S(0)`, pero afirma otra cosa: un crecimiento del agregado, que puede ser positivo con la mayoría de las semillas planas. Además exige un método de intervalo propio —Fieller, delta o bootstrap— y su IC **no está acotado** cuando el denominador no se distingue de cero (con `E[S(0)] ≈ 40` y `SD 12/√41 ≈ 1,9` el intervalo está acotado en el régimen planificado; deja de estarlo si `S(0)` puede rondar 0, que es justo la situación que D-18 excluye). **Fieller no está implementado**: se documenta la condición de no acotación y no se publica ningún intervalo de ese tipo.

**La elección no cambia el veredicto sobre F-B, y eso se midió.** Sobre las **mismas** réplicas (misma semilla por celda), a n = 41 y con `μ_CR = 0,45`:

| Modelo generador | Estimando | Rechazo de la condición relativa | `corr(CR, VD)` generada | `corr(dS, VD)` generada |
|---|---|---:|---:|---:|
| `normal_ratio` (**normativo**, D-25) | media de razones | **0,8868** [0,8823; 0,8911] | **0,5001** | 0,4399 |
| `normal_ratio` (**normativo**, D-25) | razón de medias | **0,8710** [0,8662; 0,8755] | 0,5001 | 0,4399 |
| `ratio_of_normals` (diagnóstico) | media de razones | 0,8782 [0,8736; 0,8827] — **no es potencia válida** | 0,0294 | **0,4993** |
| `ratio_of_normals` (diagnóstico) | razón de medias | 0,8682 [0,8634; 0,8728] — **no es potencia válida** | 0,0294 | 0,4993 |

Las dos últimas filas describen una cantidad cuya media no existe; sus tasas de rechazo se publican como **comportamiento del estadístico**, no como potencia de un contraste sobre `E[CR]`. Las columnas de correlación son la corrección de OMEGA3-002: el modelo de razones declara `corr(dS, VD) = 0,5` y genera 0,4993, mientras `corr(CR, VD)` —una magnitud distinta cuando `CR = dS/S(0)`— sale 0,0294, no 1,0000 como en el generador defectuoso. Las potencias de esta tabla vienen de la celda `tag = 61`; las de §4.5 de `tag = 43`, y difieren en 3 milésimas por ruido de Monte Carlo.

En la frontera de cada nula (donde `μ_CR = 0,30` y `μ_ΔS = 12` a la vez), las dos pruebas dan **0,0512 [0,0483; 0,0544]** y **0,0493 [0,0464; 0,0524]**: compatibles con α, no demostrativas de α.

La diferencia de potencia entre estimandos es **1,6 puntos** bajo el modelo normativo: el veredicto de F-B —que hay potencia suficiente si los parámetros son los de planificación— **no depende de esta elección**. Lo que sí depende es la **interpretación** de la frase publicada. El propietario la ha resuelto: **D-23 adopta la media de razones** `E[CR]` como estimando normativo y la razón de medias `E[dS]/E[S(0)]` como estimando secundario de comparación.

**Qué no se hace.** No se comparan estimandos de **distribuciones distintas** como si la diferencia fuera atribuible sólo al estimando: la comparación pareada válida es la de las dos primeras filas de la tabla (mismo modelo, mismas réplicas); las dos últimas pertenecen a un modelo diagnóstico con otra distribución y su diferencia no se interpreta como efecto del estimando. **Fieller no está implementado** y no se publica ningún intervalo de razón de medias.

### 3.5 Potencia real de la rama de reserva

Con `E[ΔS] = 12,8` y `SD_ΔS = 9,7`, el contraste `μ_ΔS > 15` rechaza **0,0006** de las campañas (11/20 000): no es que controle el error, es que **no puede demostrar su propia afirmación** a n = 41. Con `μ_CR = 0,45` (`E[ΔS] = 18`) la potencia de esa componente es **0,389**. La horquilla 0,17–0,56 que publicaba §2.4.2 queda confirmada en su extremo bajo: **la reserva no tiene potencia utilizable para su umbral en el régimen planificado** (OMEGA2-AUD-006).

### 3.6 ¿Existe una definición unificada de H1?

Sí, y son exactamente tres (una por cada subconjunto fijo de las condiciones del propietario; los umbrales no cambian):

| | Reclamación fija | Contraste | ¿Contenido depende de la rama? |
|---|---|---|---|
| **F-A** | `μ_ΔS > 15` **y** `μ_VD > 10` | IUT de dos pruebas unilaterales | no |
| **F-B** | `μ_CR > 0,30` **y** `μ_VD > 10` | IUT de dos pruebas unilaterales | no |
| **F-C** | `μ_CR > 0,30` **y** `μ_ΔS > 15` **y** `μ_VD > 10` | IUT de tres pruebas unilaterales | no |

Las tres tienen la misma propiedad: **la nula es una unión de conjuntos fijos del espacio de parámetros**, de modo que exigir que todas las componentes rechacen acota el error en α sin repartirlo (propiedad definitoria del IUT). Ninguna necesita selector, ninguna necesita `S(0) < 20`, y `ΔS` está definida incluso si `S(0) = 0` (donde `CR` no lo está).

Lo que se pierde al fijarlas es la **adaptación**, y eso cuesta potencia; lo que se gana es que la frase publicada y el contraste coinciden. El precio está en §5.

---

## 4. Alternativas al selector (comparación y simulación)

Notación común: `n` = semillas confirmatorias; `S(0)_i` medido cinco veces (media); `CR_i`, `ΔS_i`, `VD_i` por semilla; α = 0,05.

### 4.1 A — Piloto independiente para elegir la rama

- **Formulación.** Se dibujan `n_p` semillas de piloto, se mide `S(0)` en ellas **y sólo en ellas**, y la rama se fija con `min_{piloto} S(0) < 20`. Las `n` semillas confirmatorias se analizan con el contraste de esa rama.
- **Nula / alternativa.** La de la rama elegida (`H0_CR` o `H0_CR′`), más `μ_VD ≤ 10` / `> 10`.
- **Garantía de tipo I.** Correcta para la nula de la rama **si** la rama es independiente de los datos confirmatorios (lo es por construcción: piloto disjunto). No cubre la reclamación de dos condiciones.
- **Potencia.** 0,776 (5 semillas de piloto) y 0,685 (10) en la celda (32;3), frente a 0,670 del selector actual.
- **Semillas.** `n + n_p`.
- **Coste.** `n_p` campañas de hora cero (batería sin entrenamiento): baratas.
- **Supuestos.** Que el piloto y la campaña sean intercambiables; que `p = P(S(0) < 20)` sea la misma.
- **Ventajas.** Elimina la correlación entre selección y resultado; es la forma estándar de separar selección de confirmación.
- **Inconvenientes / riesgos.** **La regla es un mínimo sobre `n`, y un piloto pequeño no puede representarlo**: P(discrepancia de rama) = **0,706** con 5 semillas y **0,578** con 10, porque `P(min_{5} ≥ 20) = 0,78` mientras `P(min_{41} ≥ 20) = 0,13`. El piloto dice «CR» y la campaña cae en CR′ la mayoría de las veces. Además **no corrige el defecto de fondo**: en la celda con la cláusula absoluta falsa, A sigue declarando H1 en **0,398** (5 semillas) y **0,307** (10) de las campañas.
- **Qué lo arreglaría.** Elegir la rama con una regla sobre la **proporción** (`P(S(0) < 20) > 2 %`), no sobre el mínimo; un piloto de 5–10 semillas puede estimar una proporción, no un mínimo de 41.

### 4.2 B — Medición basal independiente

- **Formulación.** `S(0)` de las 41 semillas se mide en una sesión basal **separada** (sin experiencia, otro día, mismo `world_hash`), y la rama se fija con esas 41 mediciones; la campaña confirmatoria usa las mismas semillas pero su propio `S(0)` sólo para `ΔS`.
- **Nula / alternativa, garantía.** Iguales a A. La rama es independiente del resultado porque la medición basal precede a toda experiencia y no comparte estado.
- **Potencia.** La del contraste de la rama, sin pérdida por tamaño.
- **Semillas.** 41 (las mismas); coste = 41 baterías basales extra.
- **Supuestos.** Que `S(0)` no derive entre la sesión basal y la campaña; que la medición basal sea la misma magnitud (misma fórmula `S`, §2.2 de la matriz).
- **Ventajas.** Sin pérdida de potencia y sin piloto pequeño; la regla se evalúa sobre 41 valores, como el diseño pretende.
- **Inconvenientes / riesgos.** La discrepancia de rama no desaparece: dos muestras independientes de 41 dan ramas distintas con probabilidad ≈ `2p(1−p) ≈ 0,23` con `p = 0,13` (aritmética, no simulación). Y sigue sin cubrir la reclamación de dos condiciones. Añade una fuente de error (deriva basal) que hay que auditar.

### 4.3 C — División de datos entre selección y confirmación

- **Formulación.** De las 41 semillas, `k` seleccionan la rama y `41 − k` confirman.
- **Garantía.** Correcta para la nula de la rama; ninguna para la reclamación conjunta.
- **Potencia medida** (modelo de §5, `μ_CR = 0,45`): F-B 0,835 (`k = 5`), 0,769 (`k = 10`), 0,690 (`k = 15`); F-A/F-C 0,342 / 0,298 / 0,253.
- **Coste.** Ninguno en semillas; sí en potencia: 5 semillas de selección cuestan 0,05 de potencia en la reclamación relativa.
- **Ventajas.** Es el reparto honesto si se insiste en adaptar: selección y confirmación no comparten datos.
- **Riesgos.** El mismo problema del mínimo con `k` pequeño (discrepancia alta) **y** menos potencia. Es el peor de los dos mundos si la regla sigue siendo `min S(0)`.

### 4.4 D — Selector calibrado por simulación (comparación corregida, OMEGA2-REV-004)

- **Formulación.** Mantener la regla y bajar el nivel de la componente, `α_c < 0,05`, hasta que la tasa de decisión con la cláusula absoluta falsa sea ≤ 0,05 en las configuraciones nulas.
- **Nula.** «La cláusula seleccionada no supera su margen o `μ_VD ≤ 10`», con la reclamación leída como conjunción.
- **Garantía.** **Ninguna en los escenarios estudiados**: ninguna elección de `α_c` separa la cláusula falsa de la verdadera, porque la calibración usa el mismo contraste para las dos. No es una imposibilidad demostrada para todo el espacio de parámetros —depende de `μ_ΔS`, que no se conoce—, y así se declara.
- **Prueba.** Tómese `μ0 = 20`, `σ0 = 2` (rama CR casi segura) y `μ_CR = 0,75`: entonces `E[ΔS] = 15`, la cláusula absoluta es falsa (su nula es verdadera en el margen) y `δ_CR = 1,5`. La probabilidad de decisión es **0,9789**, de las cuales **0,9414** afirman la cláusula absoluta falsa. Una versión anterior de este informe publicaba aquí una segunda columna (0,8887, 0,6605, …, 0,0036) que no correspondía a la misma regla y que se **retira**: no era comparable con la de la izquierda y mezclaba la potencia de F-B con la de D. La curva corregida, medida con una sola regla en las dos columnas, es la siguiente.

La curva se ha medido hasta `α_c = 10⁻⁸`, sin extrapolar:

| `α_c` | Decisión con la cláusula absoluta **falsa** | Potencia de la **misma regla** con ambas cláusulas **verdaderas** |
|---:|---:|---:|
| 0,05 | 0,9414 | **0,4102** [0,4034; 0,4170] |
| 0,01 | 0,9366 | 0,2011 [0,1956; 0,2067] |
| 10⁻³ | 0,8800 | 0,0760 [0,0724; 0,0797] |
| 10⁻⁴ | 0,7299 | 0,0287 [0,0265; 0,0311] |
| 10⁻⁵ | 0,4874 | 0,0088 [0,0076; 0,0101] |
| 10⁻⁶ | 0,2567 | 0,0026 [0,0020; 0,0034] |
| 10⁻⁷ | 0,1013 | 0,0008 [0,0005; 0,0012] |
| **10⁻⁸** | **0,0257** [0,0243; 0,0272] | **0,0001** [0,00003; 0,0003] |

  El 0,41 de la segunda columna merece explicación, porque es más bajo de lo que sugeriría la potencia de cada componente (0,887 relativa, 0,389 absoluta): es la **mezcla** de las dos ramas, 13 % en CR y 87 % en CR′, y por eso la regla de D no es «la mejor de las dos» sino la que el selector impone. Con `α_c = 10⁻⁸` la regla **sí** acota la cláusula falsa (0,0257 ≤ 0,05) y la potencia legítima es **0,0001**: la calibración compra el nivel destruyendo la potencia. El alcance de la conclusión es el declarado: **en estas dos configuraciones**, D sólo cumple el objetivo a un coste de potencia que lo hace inútil, y esto es una medición, no una demostración de imposibilidad general.
- **Por qué falla, en una línea.** El nivel necesario depende de `μ_ΔS`, que no se conoce; una calibración uniforme sobre un parámetro desconocido tiene que cubrir el peor caso, y el peor caso es la configuración en la que la rama elegida es cierta y la otra cláusula no.
- **Ventaja.** Ninguna que no se obtenga fijando la reclamación.
- **Riesgo.** Presentar un `α_c` calibrado como garantía sin declarar que la potencia legítima se ha perdido.

### 4.5 E — Formulación sin selector (reclamación fija)

- **Formulación.** F-A, F-B o F-C de §3.6; se elige **una** antes de la campaña y no depende de ningún dato.
- **Nula / alternativa.** Unión / intersección de conjuntos fijos, como en §2.3 de la matriz.
- **Garantía de tipo I.** **Matemática, y condicional**: `P(rechazar todas) ≤ α` bajo la unión nula, para cualquier dependencia entre las componentes (propiedad del IUT), **siempre que cada p marginal sea válido para su propia nula** — condiciones en §6: i.i.d. entre semillas, media finita y normalidad aproximada a n = 41. La simulación de los cinco puntos de frontera da 0,0006–0,0523; el 0,0523 tiene IC [0,0493; 0,0555], es **compatible con α y no lo demuestra**. Una simulación favorable no es una prueba de validez: ilustra la implementación y detecta errores (OMEGA2-REV-003, -008).
- **Potencia medida** (`μ_CR = 0,45`, `E[ΔS] = 18`, `μ_VD = 20`, `ρ = 0,5`). Todas las cifras de la tabla son del **estimando 1** (media de razones), con `SD_CR = 0,30`, `SD_VD = 20`, error de medición **excluido**; §4.7 da la banda de sensibilidad y el párrafo siguiente dice lo que **no** significan:

| n | F-A (`ΔS` y VD) | **F-B (`CR` y VD)** | F-C (las tres) |
|---:|---:|---:|---:|
| 34 | 0,3214 | 0,8086 | 0,3214 |
| **41** | **0,3800** | **0,8865** | **0,3800** |
| 48 | 0,4366 | 0,9331 | 0,4366 |
| 56 | 0,4939 | 0,9642 | 0,4939 |
| 80 | 0,6191 | 0,9943 | 0,6191 |
| 120 | 0,7802 | 0,9998 | 0,7802 |
| 200 | 0,9337 | 1,0000 | 0,9337 |

- **Semillas para 0,80** (estimación puntual / cota inferior de Wilson), búsqueda **entera** (`step = 1`) y con la correlación **propagada** a la celda (OMEGA3-001): **F-A 125/129**, **F-B 33/34**, **F-C 125/129** con `ρ_{CR,VD} = 0,5`. Con `ρ_{CR,VD} = 0`: **F-B 35/36**. El mínimo publicado antes (34/34 con ρ = 0) era el resultado de dos defectos encadenados —búsqueda sólo en pares y correlación no propagada—, no un hallazgo. La conclusión que importa se mantiene: **34 no alcanza 0,80 con ρ = 0**, y con la cota de Wilson tampoco 35.
- **Error de medición de `S(0)` (OMEGA2-REV-005, corregido en OMEGA3-006).** El error declarado —cinco mediciones con SD 3, media de las cinco— añade `3²/5 = 1,8` a `Var(S(0))`, un **1,3 %** de la varianza entre semillas (`12² = 144`), y entra sólo en `ΔS`. Las dos ramas comparten ahora **exactamente** la misma muestra base, porque el ruido tiene su propia corriente aleatoria: la cláusula relativa y la de VD son **idénticas bit a bit** (mismo recuento entero), y sólo se mueve la absoluta. Medido a n = 41: F-A de **0,3844 a 0,3851**, F-B **0,8867 en las dos**; a n = 126, F-A de 0,7984 a 0,7963; en la frontera absoluta, de 0,0433 a 0,0434 y el recuento de la relativa, 9397, igual en las dos. **El error de medición no es lo que limita la cláusula absoluta**: lo que la limita es el tamaño de efecto (`δ_ΔS = 0,22`) y el coste de las ≈125 semillas. Todos los escenarios de esta sección se publican **sin** ese error salvo donde se dice.
- **Qué NO significa el 0,887.** No es una propiedad del sistema real ni una promesa de potencia: es la potencia **bajo el modelo declarado**, con `SD_CR`, `SD_VD`, `μ_CR`, `μ_VD` y `ρ_{CR,VD}` fijados a los valores de planificación, que **no están medidos**. La banda medida está en §4.7: va de **0,38 a 0,93** dentro de valores razonables de esos parámetros. Presentar 0,887 como garantía sería el error que esta ronda corrige (OMEGA2-REV-006).
- **Coste.** F-B: el mismo que el diseño actual (41 × 100 h). F-A/F-C: ≈ 126 campañas de 100 h, tres veces el plan.
- **Supuestos.** `SD_CR`, `SD_VD`, `ρ_{CR,VD}` y la distribución de `S(0)`: los cuatro siguen siendo supuestos de planificación y los estima el piloto.
- **Ventajas.** Es la única familia que cumple el objetivo obligatorio; elimina el selector, la rama, la regla del mínimo y la indefinición de `CR` cuando `S(0) = 0`.
- **Inconvenientes / riesgos.** F-A y F-C son casi la misma cosa (la cláusula absoluta domina) y **cuestan 126 semillas**: si el propietario quiere la afirmación absoluta como confirmatoria, el plan se triplica. F-B exige declarar que la afirmación es **relativa** y que el +15 pasa a descriptivo.

### 4.6 Comparación de conjunto

| | A piloto | B basal | C división | D calibrado | E fija (F-B) | E fija (F-A/F-C) |
|---|---|---|---|---|---|---|
| ¿Cumple α ≤ 0,05 para la **reclamación completa**? | **no** | **no** | **no** | **no** en los escenarios estudiados | **sí** | **sí** |
| α de su propia nula | sí | sí | sí | sí, por construcción | sí (IUT) | sí (IUT) |
| Potencia a n = 41 | 0,69–0,78 | ≈ 0,89 | 0,84 (k=5) | ≈ 0,89 pero α inservible | **0,8865** | 0,3800 |
| Semillas para 0,80 | 41 + n_p | 41 | 41 (−k) | — | **33–34** | **125–129** |
| Coste extra | piloto | 41 basales | potencia | ninguno | **ninguno** | **×3** |
| Depende de un supuesto no medido | `p` del mínimo | deriva basal | `p` del mínimo | `μ_ΔS` | `SD_CR` | `SD_ΔS` |
| Riesgo que permanece | discrepancia 0,58–0,71 | discrepancia ≈0,23 | discrepancia + potencia | potencia nula | reclamación relativa | coste |

### 4.7 Sensibilidad de F-B (OMEGA2-REV-006)

F-B es la única formulación que conserva el plan de 41 semillas, así que su robustez importa más que su valor puntual. Barrido de un factor cada vez alrededor del punto de planificación (`μ_CR = 0,45`, `μ_VD = 20`, `SD_CR = 0,30`, `SD_VD = 20`, `ρ_{CR,VD} = 0,5`, n = 41, 8.000 réplicas por celda):

| Factor | Valor | Potencia F-B | IC 95 % |
|---|---:|---:|---|
| `ρ_{CR,VD}` | 0 | 0,8748 | [0,8673; 0,8818] |
| | 0,2 | 0,8789 | [0,8715; 0,8858] |
| | 0,5 | 0,8852 | [0,8781; 0,8921] |
| | 0,7 | 0,8968 | [0,8899; 0,9032] |
| `SD_CR` | 0,20 | 0,9389 | [0,9334; 0,9439] |
| | 0,25 | 0,9235 | [0,9175; 0,9291] |
| | 0,30 | 0,8821 | [0,8749; 0,8890] |
| | 0,35 | 0,8195 | [0,8109; 0,8278] |
| `SD_VD` | 12 | 0,9335 | [0,9278; 0,9388] |
| | 20 | 0,8800 | [0,8727; 0,8869] |
| | 28 | **0,6984** | [0,6882; 0,7083] |
| `μ_CR` | 0,375 | 0,4647 | [0,4538; 0,4757] |
| | 0,40 | 0,6611 | [0,6507; 0,6714] |
| | 0,45 | 0,8794 | [0,8721; 0,8863] |
| | 0,50 | 0,9295 | [0,9237; 0,9349] |
| `μ_VD` | 15 | 0,4630 | [0,4521; 0,4739] |
| | 20 | 0,8811 | [0,8738; 0,8880] |
| | 25 | 0,9360 | [0,9304; 0,9412] |
| Conjunto pesimista | `SD_CR = 0,35`, `ρ = 0` | 0,7943 | [0,7853; 0,8030] |
| | `SD_VD = 28`, `μ_CR = 0,40`, `μ_VD = 18`, `ρ = 0` | **0,3815** | [0,3709; 0,3922] |

**Lectura.** F-B es robusta a la correlación (0,87–0,90 en todo el rango 0–0,7) y **frágil a `SD_VD` y a `μ_CR`**: con `SD_VD = 28` cae a 0,70 y con `μ_CR = 0,40` a 0,66; el conjunto pesimista la deja en **0,38**, es decir, en el mismo orden que F-A. Ninguno de los cuatro parámetros está medido, de modo que **0,887 es el mejor de los escenarios plausibles, no el esperado**. Si el piloto devuelve `SD_VD ≈ 28` o `μ_CR ≈ 0,40`, el plan de 41 semillas deja de alcanzar 0,80 y habría que replanificar antes de la campaña.

**Ninguna se adopta aquí.** La comparación está para que la decisión sea del propietario (§8).

---

## 5. Propuesta de diseño corregido

### 5.0 PROPUESTA OMEGA-2 — ADOPTADA EL 2026-11-30 (D-26)

**Esta sección se escribió como propuesta del auditor el 2026-11-29; el propietario la adoptó al día siguiente (D-26, `DECISION_LOG` DEC-024).** Lo vigente ya **no** es el procedimiento de §2.3–§2.4 con su rama y su selector: la reclamación primaria es **F-B** (`E[CR] > 0,30 AND E[VD] > 10`), `S(0) ≥ 20` es **elegibilidad basal** fijada antes de la campaña, y el selector no decide la hipótesis. La lectura conjunta (D-22) y el estimando (D-23) ya estaban decididos y se conservan. Lo que sigue se lee, por tanto, como el **precio medido** de la alternativa que se adoptó —y como registro de por qué no se adoptaron las demás—, no como una opción todavía abierta. Lo que D-26 **no** cerró: la distribución real de `CR` (`REF-DIST-CR`), los cuatro parámetros del sistema y el IC de Fieller.

### 5.1 Lo que hay que cambiar y lo que no

**Se conserva sin cambios:** `S(0) < 20` como suelo (D-18), la reserva `+15`, el 30 %, n = 41 como decisión de alcance (D-17), el endpoint `S(100)`, el IUT unilateral, la jerarquía B/A/D de H2, las 41 semillas, el carácter exploratorio de H3–H6, `n ≈ 53` condicionado.

**Se propuso cambiar —y D-26 lo adoptó:** (i) la **reclamación** se fija antes de la campaña; (ii) el **selector desaparece** del procedimiento inferencial; (iii) `S(0) < 20` pasa de conmutador de hipótesis a **criterio de elegibilidad basal**: los casos se registran, se identifican antes del análisis confirmatorio, quedan fuera de la población confirmatoria elegible y se publica la tasa de exclusiones; (iv) la rama de reserva **deja de ser una rama**: `CR′` se reporta como resultado secundario dentro de F-C. Matiz de D-26 sobre (iii): la condición es `S(0) ≥ 20` como **elegibilidad**, no una bandera descriptiva que deje el caso dentro.

### 5.2 Las dos opciones coherentes

| | **Opción 1 — F-B (recomendada)** | **Opción 2 — F-C** |
|---|---|---|
| Reclamación | `μ_CR > 0,30` **y** `μ_VD > 10` | además `μ_ΔS > 15` |
| Contraste | IUT de dos pruebas unilaterales, α = 0,05 cada una, sin repartir | IUT de tres, ídem |
| n para 0,80 | **33–34** (41 da 0,8865) | **125–129** |
| Qué se pierde | la afirmación **absoluta** deja de ser confirmatoria: se reporta como secundaria pre-registrada con su IC | potencia y un tercio del calendario |
| Qué se gana | α exacto para la frase que se publica, con el plan actual | α exacto para las dos frases |
| Riesgo | si `S(0)` puede ser 0 en la población, el estimando `μ_CR` no está definido: hay que declarar el estrato `S(0) > 0` | el coste puede exceder el presupuesto del proyecto |

**Por qué se recomienda la Opción 1 y no la 2 sin consultar.** No es una preferencia estadística: F-C es más fuerte y también es válida. Es que F-C **triplica el coste** (126 frente a 41 campañas de 100 h) y ese cambio de alcance es exactamente D-17, que el propietario no ha resuelto. Recomendar F-B sin decir su precio sería el mismo error que se está corrigiendo.

### 5.3 Cómo se reporta entonces la mejora absoluta

`ΔS` se sigue midiendo, se reporta con su IC y su prueba, y **no decide**. Es el mismo tratamiento que la matriz ya da a `S(50)`: resultado declarado, con intervalo, sin capacidad de sustituir al endpoint. Si el propietario quiere que decida, la opción es F-C y su precio está en §5.2.

### 5.4 Reglas de lenguaje que se vuelven obligatorias

- «H1 sostenida» sólo puede escribirse si **todas** las condiciones de la reclamación fija rechazaron.
- Un rechazo de una sola condición se escribe «condición X supera su margen; la reclamación completa no se sostiene».
- `CR` y `ΔS` no se presentan como equivalentes: se publica la tabla de §3.1 con cada resultado.
- `S(0) < 20` se informa como **frecuencia y estrato**, no como rama.

---

## 6. Garantías, comprobaciones y supuestos

La distinción que el propietario pidió, aplicada a cada pieza:

| Pieza | Garantía **matemática** | Comprobación por **simulación** | **Supuesto** pendiente de medición |
|---|---|---|---|
| Holm (H3–H6) | `FWER ≤ α` bajo dependencia arbitraria si cada p marginal es válido (Holm 1979; Lehmann–Romano §9.1) | 0,0430–0,0494 y 0,0328 con las cuatro nulas; 0,032–0,044 en nulidad parcial | normalidad aproximada de las diferencias; Shapiro–Wilk descriptivo |
| p marginales | válidos si la prueba está fijada de antemano, la nula es propia **y la cantidad muestreada cumple las condiciones de la t**: i.i.d. entre semillas, media finita, y normalidad **aproximada** a n = 41 | tasa nula 0,05 ✓ con datos normales (`test_null_pvalues_are_uniform`) y 0,0512 / 0,0493 en las dos fronteras de §3.4 | bajo el modelo **normativo** `normal_ratio` la media existe (D-25); bajo `ratio_of_normals` **no existe**, y la razón es analítica: la densidad de `S(0)` en 0 es `1,2852·10⁻⁴ > 0` (§3.4). Ese modelo es **diagnóstico**, no una fuente de potencia. El IC de Fieller no está implementado; la normalidad de `CR` a n = 41 **no está comprobada** |
| Secuencia P1 → P2 | `FWER ≤ α` por gatekeeping: P2 sólo si P1 rechaza | no simulada en esta ronda (estructura, no números) | que P2 se lea a 30 h y P1 a 100 h sin contaminación |
| Mismas 41 semillas | la dependencia no afecta a la validez, sólo a la potencia | Holm con factor por semilla ✓ | que el apareamiento se mantenga (`world_hash` por semilla) |
| Checkpoint 30 h (H2) | ninguna: es un endpoint anidado | no simulada | que 30 h basten para que C1 aprenda (E4) |
| Medición 100 h (H1) | ninguna | no simulada | que la compactación a 100 h sea representativa |
| Multiplicidad primaria | IUT: `P(rechazar todas) ≤ P(rechazar una) ≤ α`, **condicionado a que cada p marginal sea válido** (fila anterior) | frontera de las tres reclamaciones: 0,0006–0,0523. **El 0,0523 no es «≤ 0,05»**: su IC es [0,0493; 0,0555], compatible con 0,05 y con 0,055; la simulación no demuestra el control, lo ilustra (OMEGA2-REV-008) | independencia entre las dos rutas de H2 (α/2) no verificado empíricamente |
| IC de Monte Carlo | Wilson es una aproximación binomial exacta en el límite | cada celda con su recuento y su intervalo | nada: es aritmética |
| Potencia familiar | ninguna (es un cálculo) | 0,39–0,61 de rechazar toda la familia a n = 34 | `d_z = 0,5` en las cuatro, `ρ` entre 0,2 y 0,5 |
| Sensibilidad a ρ | ninguna | barrida ρ ∈ {0; 0,2; 0,5; 0,8} y ρ_{S0,CR} ∈ {−0,5…+0,5} | el valor real de cada correlación |

**Advertencia sobre la lectura de esta tabla.** La columna «matemática» es la única que vale sin datos. La columna «simulación» comprueba implementaciones en configuraciones declaradas; no sustituye a la primera ni se extiende a configuraciones no simuladas. La tercera columna es la lista de lo que **no** se sabe todavía.

---

## 7. Código reproducible y pruebas

Todo está en `tools/statistical-audit/`, aislado de la aplicación y sin dependencias de pago:

| Archivo | Contenido |
|---|---|
| `omega_sim.py` | motor: modelos, estimadores, Wilson, registro de celdas, CLI |
| `check_documents.py` | contraste documento ↔ recómputo, con tolerancias y salida distinta de cero ante discrepancia |
| `tests/test_statistics.py` | **47 pruebas**: Wilson (valores publicados), Holm (caso a mano), distribución t bajo la nula, nivel del IUT con criterio bilateral en tres fronteras, convención de varianza cero en las tres funciones t, propagación de correlaciones en los dos modelos, mínimos F-B con búsqueda entera, mecanismo del selector, mapa de umbrales, determinismo, los dos estimandos, momentos del modelo de razones y error de medición pareado. Se suman `tests/test_compare_runs.py` (**59 pruebas** del comparador, sin ejecutar la simulación) y `tests/test_verify_manifest.py` (**38 pruebas** sobre manifiestos manipulados), y `reference_checks/` (**21 pruebas**, 20 comprobaciones de referencia de las que 2 quedan pendientes) |
| `requirements.txt` | `numpy==2.5.5`, `scipy==1.18.1` |
| `results/omega2_results.json` | el registro de la ejecución que citan los documentos |
| `README.md` | instalación, ejecución, semilla, qué reproduce qué |

Comandos exactos (verificados en esta ronda):

```
python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
python omega_sim.py --sections all      # ~1 min 40 s, escribe results/omega2_results.json
python check_documents.py               # 31 filas / 68 valores, 0 discrepancias
python make_manifest.py                 # escribe results/omega2_manifest.json
python -m unittest discover -s tests    # 207 pruebas, OK
python -m unittest discover -s reference_checks -t . -p "test_*.py"   # 25 pruebas, OK
python reference_checks/checks.py       # 24 comprobaciones, 2 pendientes
python reference_checks/conformance.py  # 4 comprobaciones sobre el JSON registrado
```

Un tercero puede ahora: instalar dependencias gratuitas, ejecutar desde cero, obtener las mismas tablas dentro del error de Monte Carlo, verificar semillas y configuración por celda, recalcular los intervalos de Wilson, comprobar las hipótesis estadísticas con las pruebas y detectar discrepancias con `check_documents.py`.

### 7.1 Qué comprueba el verificador, y qué no

`check_documents.py` cubre **31 filas y 68 valores publicados**, y sólo ésos:

| Documento | Sección | Fila | Valores |
|---|---|---|---:|
| `HYPOTHESIS_MATRIX` | 5.6 | Holm ρ = 0 | 4 |
| | 5.6 | Holm ρ = 0,2 | 3 |
| | 5.6 | Holm ρ = 0,5 | 3 |
| | 5.9 | conjunción A, n = 41 | 5 |
| | 5.9 | conjunción A, n = 34 | 2 |
| | 5.9 | conjunción B, n = 41 | 2 |
| | 2.4.2 | P(rama CR′), fila 40 | 1 |
| | 2.4.2 | Result 3, fila (32;3) | 1 |
| | 2.4.2 | Result 3, fila (40;4) | 1 |
| `OMEGA2` | 4.5 | potencia de las tres reclamaciones a n = 41 | 3 |
| `OMEGA2` | 11.3 | mínimos F-A, F-B (ρ = 0,5 y ρ = 0) y F-C | 7 |
| `OMEGA2` | 11.4 | error de medición a n = 41, dos filas | 4 |

**Fuera del verificador:** el resto de §4.5, §4.6, §4.7, §4.4 y §5.9 completas, las bandas de sensibilidad, la comparación de D, las cifras de estimandos de §3.4, la tabla de correlaciones de §11.5, las potencias de F-A/F-C por n y todo lo publicado en los demás documentos. Una cifra de esas puede desviarse sin que el script lo detecte, y por eso el script **no se presenta como validación integral de las tablas**. Lo que sí garantiza es que cada valor publicado está emparejado con un número **distinto** de su línea: un mismo número no puede satisfacer dos comprobaciones por accidente.

### 7.2 Ampliación de alcance, ratificada por el propietario (D-24)

La instrucción de la ronda OMEGA-2 pedía conservar el código de cálculo con pruebas automatizadas **y**, en el mismo documento, prohibía añadir scripts; `AGENTS.md` prohibía además «simulation code» en esa fase. Se añadieron **siete archivos** nuevos en `tools/statistical-audit/` interpretando la primera parte de la instrucción, **sin autorización expresa**, y se registraron como ampliación de alcance pendiente.

**Estado actual: ratificada.** El propietario ha adoptado **D-24**, que autoriza la permanencia de `tools/statistical-audit/` —motor, pruebas, verificadores, resultados reproducibles y manifiestos— como **herramienta de investigación y verificación independiente del producto**. Condiciones que la decisión impone y que este informe respeta: no es un componente de NÉMESIS MCA, no entra en el runtime, en la arquitectura cognitiva ni en los mecanismos de aprendizaje, y mantiene sus propias dependencias, pruebas y documentación. `AGENTS.md` no se modifica: la autorización del propietario es la excepción específica y expresa para la instrumentación de auditoría ya existente. La ronda OMEGA-3 no amplía el alcance: modifica archivos existentes y añade un manifiesto de resultados dentro de `tools/statistical-audit/results/`.

---

## 8. Decisiones: adoptadas por el propietario (2026-11-29)

La ronda correctiva OMEGA-3 no propone: **registra decisiones adoptadas**. El detalle completo —decisión, justificación, alcance, limitaciones y documentos afectados— está en `docs/DECISION_LOG.md` DEC-021; aquí queda el resumen operativo.

| ID | Decisión adoptada | Efecto en este informe |
|---|---|---|
| **D-17** | **41 observaciones** como tamaño de campaña de referencia, con margen sobre el mínimo de F-B en ambas correlaciones (35/36 con ρ = 0 y 33/34 con ρ = 0,5) | Ninguna cifra de 41 cambia; 34, 35 y 36 quedan como **mínimos de una formulación**, no como tamaños de campaña. No se publica coste económico: no hay datos de coste verificables |
| **D-18** | Suelo de 20 y reserva de 15 **sólo** como reglas operativas de selección y seguridad | Prohibido leer el suelo como truncación de la distribución; el modelo truncado `S(0) ≥ 20` queda como **escenario alternativo de investigación**, no como el procedimiento vigente |
| **D-21** | **IUT unilateral** sobre cláusulas fijadas de antemano, cada una con su dirección y margen | Sin cambios en el procedimiento; los intervalos bilaterales se reportan como información descriptiva y no sustituyen la regla de decisión |
| **D-22** | Lectura **conjunta y conservadora**: la reclamación sólo se sostiene si **todas** las cláusulas se satisfacen | El informe debe separar reclamación global / cláusulas respaldadas / no respaldadas / inconclusas. F-A, F-B y F-C siguen siendo las tres reclamaciones fijas posibles; la **elección entre ellas no está en esta decisión** y no se toma aquí |
| **D-23** | **`E[CR]` (media de razones)** como estimando normativo; `E[dS]/E[S(0)]` como secundario | §3.4 se reescribe: la media de razones es la que decide, la razón de medias se compara pareada en el mismo modelo y no se comparan estimandos de distribuciones distintas |
| **D-24** | **Ratificación** de `tools/statistical-audit/` como herramienta aislada de investigación | §7.2 pasa de «pendiente de ratificación» a «ratificada»; no es parte del producto |
| **D-25** | **`normal_ratio`** como modelo normativo; `ratio_of_normals` diagnóstico; truncado alternativo; procedimiento adaptativo escenario operativo independiente | §11.7 separa los cuatro escenarios; ninguna tabla de potencia mezcla sus cifras |
| **D-26** | **F-B es la reclamación primaria** (`E[CR] > 0,30 AND E[VD] > 10`, IUT unilateral, α = 0,05 por componente); `S(0) ≥ 20` es **elegibilidad basal**, no rama; F-A y F-C son **secundarias**; n = 41 sigue como referencia de diseño; `REF-DIST-CR` sigue pendiente | §8 deja de cerrar con una elección abierta: **F-B queda adoptada** y este informe pasa a ser la justificación de esa elección (§3.4 para el estimando, §4.5 para la potencia de las tres formulaciones, §4.7 para la sensibilidad). El selector y su rama CR′ salen del procedimiento inferencial: `branch_decision.json` es un registro de elegibilidad. Las cifras de F-A y F-C se publican como **secundarias** y con su propio nivel IUT |

**Lo que sigue sin ser una decisión y no se declara decidido:** con D-26 adoptada, la elección de la reclamación primaria **ya no está abierta** y el selector **ya no conmuta la hipótesis**. Lo que sigue abierto es todo lo que depende de parámetros no medidos: `SD_CR`, `SD_VD`, `SD_ΔS`, `ρ_c` y la distribución de `S(0)`, la normalidad de `CR` en el sistema real (`REF-DIST-CR`) y el IC de Fieller. La verificación independiente de la traza completa de los mínimos (`REF-ENGINE-MIN`) **dejó de estar en esta lista** el 2026-11-30: la segunda implementación re-simula los 1 105 tamaños declarados y el cruce no resuelto se publica como intervalo (Hito 3, `OMEGA3_REPRODUCIBILITY` §E). Ninguna cifra de este informe es evidencia experimental de NÉMESIS.

---

## 9. Registro de cambios en GitHub

- Rama: **`audit/design-corrections-01`** (la del PR #2). `main` no se toca; no hay merge, ni force-push, ni reescritura de historia; el PR sigue en **borrador**.
- **Primera entrega OMEGA-2:** commit `dbe9cd5` sobre `f9872fe` — informe, §2.4.2/§2.4.3/§5.12 de la matriz, `DEC-018`, registro en `FINAL_COHERENCE_REVIEW` §12, notas en `CLOSURE_REPORT`, `EXPERIMENT_PLAN` y `README`, y los siete archivos de `tools/statistical-audit/` (§7.2).
- **Segunda pasada (esta):** un commit nuevo sobre `dbe9cd5`, sin reescribir el anterior. Corrige el estimando (§3.4), la comparación de D (§4.4), incorpora el error de medición y la sensibilidad (§4.5, §4.7), reclasifica la propuesta (§5.0, §8), corrige el verificador y las pruebas (§7.1) y reconcilia `EXPERIMENT_PLAN` §1 y §6, `DECISION_LOG` y `README`. El historial conserva la primera entrega con sus defectos: **no se reescribe**.
- El mensaje del commit `dbe9cd5` dice «replace it with a fixed-claim test», lo que describía la propuesta como si estuviera adoptada. No se reescribe el historial; la corrección de lenguaje está en §5.0 y §8, y el cuerpo del PR lo declara.
- **Tercera entrega (ronda correctiva OMEGA-3):** rama **`fix/omega3-statistical-audit`** desde `85a28ca`, PR en borrador contra `audit/design-corrections-01`. No toca `main`, no fusiona y no cambia el estado de los PR existentes. Contiene la corrección de los once hallazgos OMEGA3, el JSON regenerado con su manifiesto, las 47 pruebas estadísticas de entonces (hoy 151 internas más 21 de referencia), el verificador ampliado primero a 16 filas y después a 31, y las correcciones documentales de §3.4, §4.5–§4.7, §6–§8, §10 y este §11.

---

## 10. Lo que no se ha verificado, y no se afirma

1. **NÉMESIS no ha sido validado.** Ninguna cifra de este informe es evidencia sobre el sistema real: son propiedades del diseño estadístico.
2. **Las cuatro cantidades que gobiernan la potencia siguen sin medirse**: `SD_CR`, `SD_VD`, `SD_ΔS`, `ρ_{CR,VD}`, más `ρ_{S0,CR}`, `ρ_{S0,VD}` y la distribución de `S(0)`. Todo lo que depende de ellas es planificación, no resultado.
3. **La normalidad de `CR` a n = 41 no está comprobada.** `CR` es una razón; con `S(0) ≈ 40` y `SD_CR = 0,30` el modelo **normativo** es razonable y sus momentos existen, pero en el estrato `S(0) < 20` no lo es. Bajo `ratio_of_normals` la media **no existe** —`φ_{S(0)}(0) = 1,2852·10⁻⁴ > 0` (§3.4)— y por eso ese modelo no se usa para potencia. El IC de Fieller **no está implementado**.
3.b. **El error de medición se midió y no explica la falta de potencia**: contribuye un 1,3 % a la varianza de `ΔS` y mueve la potencia de F-A menos de 0,002. La causa es el tamaño de efecto (`δ_ΔS = 0,22`) y el coste de 126 semillas.
3.c. **La banda de F-B (0,38–0,93) es una banda de supuestos, no de incertidumbre muestral**: los cuatro parámetros que la mueven no están medidos y el piloto de 5 semillas no puede estimarlos con precisión suficiente para decidir con 41.
4. **H2 no se ha simulado en esta ronda** (secuencia, 30 h, α/2 por ruta). Su estructura se mantiene; sus números no se han re-verificado.
5. **La alternativa B no se ha simulado**: su discrepancia (≈0,23) es aritmética, no Monte Carlo.
6. **La calibración de D se ha explorado hasta `α_c = 10⁻⁶`**; la extrapolación a `10⁻⁸` está declarada como extrapolación.
7. **No se ha probado nada en un navegador** (no aplica: no hay interfaz). Las comprobaciones ejecutadas son las de §7.

---

## 11. Ronda correctiva OMEGA-3 (2026-11-29, rama `fix/omega3-statistical-audit`)

### 11.1 Autorización y alcance

El propietario autorizó reparar **exclusivamente** la instrumentación de auditoría existente (`omega_sim.py`, `tests/`, `check_documents.py`, `results/`) y los documentos que reprodujeran cifras invalidadas, como excepción específica a la restricción de fase de `AGENTS.md`. No se tocó `main` ni se hizo force-push, y no se desarrolló producto, prototipo ni infraestructura de producto. La fase posterior del encargo autorizó de forma expresa y limitada workflows de GitHub Actions para este laboratorio (DEC-022): afectan sólo a `tools/statistical-audit/` y no convierten la herramienta en parte de NÉMESIS. Las decisiones D-17, D-18, D-21, D-22, D-23, D-24 y D-25 se registran como **adoptadas** en `DECISION_LOG` DEC-021 y en §8.

### 11.2 Los once hallazgos y su estado

| ID | Defecto | Corrección aplicada | Estado |
|---|---|---|---|
| **OMEGA3-001** | `min_n_formulation` no propagaba la correlación (llamaba a `formulation_cell` sin `rho_cr_vd`), recorría sólo pares (`range(..., 2)`) y devolvía trazas sin parámetros | Firma con `rho_cr_vd`/`rho_ds_vd`, modelo, estimando, error de medición, `step=1` por omisión, `params` con todos los parámetros de la búsqueda y procedencia (`model`, `rho`, `measure_sd`) en cada celda | **CORREGIDO** |
| **OMEGA3-002** | En `ratio_of_normals`, `dS` y `VD` compartían `W1`/`W2`: `corr(dS, VD) = 1,0000` | Construcción con un componente propio: `dS` es el driver unitario y `VD = mu_vd + sd_vd·(rho·W1 + sqrt(1−rho²)·W2)`, de modo que la correlación generada es la declarada | **CORREGIDO** |
| **OMEGA3-003** | El parámetro se llamaba `rho_cr_vd` en un modelo donde no representa esa magnitud | `rho_ds_vd` explícito; el modelo de razones **rechaza** `rho_cr_vd` y el normativo **rechaza** `rho_ds_vd`, con `ValueError` y prueba de regresión | **CORREGIDO** |
| **OMEGA3-004** | Se publicaban media, varianza y asimetría **muestrales** de `ratio_of_normals` como si fueran momentos poblacionales | Justificación **analítica** (`ratio_moments_diagnostic`): `φ_{S(0)}(0) = 1,2852·10⁻⁴ > 0` ⇒ `E[CR]` y `Var[CR]` no existen; salidas renombradas `sample_*`; `moments` etiqueta el modelo; el modelo pasa a diagnóstico (D-25) | **CORREGIDO** |
| **OMEGA3-005** | La prueba de «asimetría positiva» afirmaba una propiedad de un modelo cuyo tercer momento no existe | Prueba retirada y sustituida por la correlación declarada y el etiquetado de momentos | **CORREGIDO** |
| **OMEGA3-006** | El error de medición no estaba pareado: con el mismo `tag`, el ruido consumía números del flujo y desplazaba la muestra base | Dos corrientes independientes y explícitas (`base`, `meas`); prueba de identidad sobre los arrays (`CR`, `VD` idénticos; sólo cambian `S0` y `dS`) | **CORREGIDO** |
| **OMEGA3-007** | `infer_sd0` sembraba con el valor candidato, de modo que la bisección comparaba candidatos en muestras distintas | Números aleatorios comunes fijos (una extracción, el candidato entra sólo como escala); prueba de determinismo y nombre/documentación ajustados: es una **inversión**, no una recuperación independiente | **CORREGIDO** |
| **OMEGA3-008** | Los tests de IUT usaban una cota unilateral (`tasa ≤ α + tol`), que acepta una implementación que siempre devuelve 0 | Criterio bilateral: el intervalo de Wilson de la tasa observada debe **contener 0,05**, en tres configuraciones con una cláusula en su frontera y las otras con potencia ≈ 1 | **CORREGIDO** |
| **OMEGA3-009** | Convención de varianza cero implícita y distinta entre funciones | Convención explícita y común documentada en el código y `_meta`, con pruebas para los tres casos en las tres funciones | **CORREGIDO** |
| **OMEGA3-010** | El verificador cubría 9 filas y no incluía ninguna cifra de F-B ni de los mínimos | 16 filas / 40 valores en esa ronda, ampliadas a 31 filas / 68 valores, con las nuevas tablas de §4.5, §11.3 y §11.4; cobertura y exclusiones declaradas en la salida del propio verificador | **CORREGIDO** |
| **OMEGA3-011** | Los cuatro escenarios (normativo, diagnóstico, truncado, adaptativo) se mezclaban en tablas de potencia | §11.7 los separa; ninguna tabla combina sus cifras y el modelo normativo no se sustituye por un alternativo | **CORREGIDO** |
| **OMEGA3-012** | En `adaptive_cell` el parámetro documentado como `corr(CR, VD)` se usaba como correlación **residual** sobre el factor compartido `W1`; con `rho_s0_*` distintos de cero la correlación total generada era `rho_s0_cr·rho_s0_vd + sqrt(1-rho_s0_cr²)·sqrt(1-rho_s0_vd²)·rho_residual`, no la declarada | Inversión analítica de la correlación residual, rechazo con `ValueError` de las combinaciones no alcanzables, matriz teórica con autovalor mínimo reportado, matrices empírica y teórica en cada celda, y pruebas de regresión con correlaciones nulas, positivas y negativas | **CORREGIDO** |

### 11.3 Mínimos corregidos (búsqueda entera, correlación propagada)

| Formulación | `ρ_{CR,VD}` | n (puntual) | n (Wilson) | Potencia en n = 41 |
|---|---:|---:|---:|---:|
| F-A (`ΔS` y VD) | 0,5 | 125 | 129 | 0,3800 |
| F-B (`CR` y VD) | 0,5 | 33 | 34 | 0,8865 |
| F-B (`CR` y VD) | 0,0 | 35 | 36 | — |
| F-C (las tres) | 0,5 | 125 | 129 | 0,3800 |

Cada fila sale de una búsqueda propia (`step = 1`, 20 000 réplicas por n), con su correlación declarada en el registro de parámetros. **41 supera los cuatro mínimos**, que es la base de D-17; 34, 35 y 36 no son tamaños de campaña.

### 11.4 Error de medición: comparación pareada exacta

Cinco mediciones con SD 3, media de las cinco, `μ_CR = 0,45`, `S(0) ∼ N(40; 12²)`, `μ_VD = 20`, `ρ_{CR,VD} = 0,5`, 20 000 réplicas, **misma muestra base** en las dos filas:

| Condición | Potencia F-A | Potencia F-B | Rechazos de la cláusula relativa |
|---|---:|---:|---:|
| n = 41, sin error | 0,3844 | 0,8867 | 18719 |
| n = 41, con error | 0,3851 | 0,8867 | 18719 |

La cláusula relativa y la de VD son **idénticas** (mismo recuento entero) porque el error entra sólo en `S(0)` y por tanto en `ΔS`. La diferencia de F-A, 0,0007, es ruido de Monte Carlo; el error declarado no explica la falta de potencia de la cláusula absoluta.

### 11.5 Correlaciones: lo declarado y lo generado

| Modelo | Parámetro declarado | Generado | Magnitud distinta | Generada |
|---|---|---:|---|---:|
| `normal_ratio` | `rho_cr_vd = 0,5` | 0,5001 | `corr(dS, VD)` | 0,4399 |
| `ratio_of_normals` | `rho_ds_vd = 0,5` | 0,4993 | `corr(CR, VD)` | 0,0294 |

`corr(CR, VD)` **no** se sigue de `corr(dS, VD)` cuando `CR = dS/S(0)`; el generador anterior daba 1,0000 en la segunda fila por reutilizar la misma combinación. Las tolerancias de las pruebas son diez errores típicos de Monte Carlo.

### 11.6 Momentos: la justificación es aritmética

| Cantidad | Valor |
|---|---:|
| `φ_{S(0)}(0)` con `N(40; 12²)` | 1,2852·10⁻⁴ |
| `P(S(0) ≤ 0)` (analítico) | 0,0429 % |
| `E|dS|` | 18,7034 |
| `lim t·P(|CR| > t)` | 0,0048 |
| `E[CR]`, `Var[CR]` | **no existen** |

La densidad positiva en cero implica `E[1/|S(0)|] = ∞`; una cola con `t·P(|CR| > t)` tendiendo a una constante positiva es la firma de una media inexistente. No se prueba la no convergencia de una media muestral en un número finito de réplicas: se demuestra la divergencia.

### 11.7 Los cuatro escenarios, separados (D-25)

| # | Escenario | Estatus | Qué se publica | Qué no se publica |
|---|---|---|---|---|
| 1 | `normal_ratio` | **Modelo normativo** | Potencia, nivel, estimandos y dimensionamiento principales | Nada que dependa de `S(0) ≈ 0` |
| 2 | `ratio_of_normals` | **Diagnóstico** | Colas, inestabilidad, sensibilidad y correlaciones generadas | Medias, varianzas o asimetrías como momentos poblacionales; tasas de rechazo como potencia válida de una media inexistente |
| 3 | `S(0) ≥ 20` truncado | **Alternativa exploratoria** | Consecuencias de restringir realmente el soporte | Presentarlo como el procedimiento vigente o como equivalente al suelo operativo |
| 4 | Procedimiento adaptativo | **Escenario operativo independiente** | Ramas, reglas de selección y estimando propios | Confundirlo con la truncación del escenario 3 |

El suelo de D-18 es una **condición de selección**: no acota por sí mismo el soporte del denominador, porque las semillas no se descartan, se analizan en otra rama. El modelo truncado sigue disponible como investigación y **no** representa el procedimiento vigente.

### 11.8 Evidencias de la reproducción

| Elemento | Valor |
|---|---|
| Comando | `python omega_sim.py --sections all` |
| Duración | 3 min 40 s (una CPU; la ronda de verificación usa 20 000 réplicas igual) |
| Réplicas | 20 000 por celda principal y por n en las búsquedas de mínimo; 8 000 en las bandas |
| Intérprete / bibliotecas | CPython 3.12.3; NumPy 2.5.5; SciPy 1.18.1 |
| Corrientes | `base = rng(4, tag, model, n, rho, mu_cr, mu0, mu_vd, sd_cr)`; `meas = rng(4, 'meas', tag, n, mu0)` |
| Semilla maestra | 20261128 (PCG64 vía `SeedSequence`) |
| `script_sha256` | `7f1fb68a992cb70c733c429687ce6371d6a4257fe9a50d4ac19fc6a28fe5dbf0` |
| `results_body_sha256` | `98cdec2c03d02166645ff016280858c58e3cee4e162cff576e875a2b4f3e8ace` |
| Manifiesto | `tools/statistical-audit/results/omega2_manifest.json` (hashes, versiones, recuentos por celda, semillas, comandos), validado con `verify_manifest.py` |
| Pruebas | `python -m unittest discover -s tests` — **207 pruebas** internas; `reference_checks/` — **71 pruebas** y 24 comprobaciones de referencia (22 superadas, 2 pendientes: `REF-H2-POWER` y `REF-DIST-CR`) |
| Verificador | `python check_documents.py` — **31 filas / 68 valores**, 0 discrepancias |

**Qué es y qué no es esta reproducción.** Los resultados los genera y los comprueba la **misma** implementación: es una reproducción **interna** y reproducible por terceros, no una validación independiente. Dos jobs de GitHub Actions con el mismo código tampoco son una segunda implementación. Desde la revisión OMEGA-3 existe `tools/statistical-audit/reference_checks/`, que recalcula por rutas distintas (cuadrática del score, cuadratura de la densidad t, bisección sobre vectores de carga, determinante por cofactores, enumeración entera con binomial exacta) **comprobaciones seleccionadas** —Wilson, Holm, t, varianza cero, IUT, correlación adaptativa, semidefinición positiva, búsqueda de mínimos y momentos del modelo de razones— sin importar el motor auditado. No sustituye a una reimplementación completa del motor escrita por otra persona, que sigue siendo necesaria para declarar el laboratorio validado.

### 11.9 Lo que sigue sin resolverse

1. **Ningún parámetro del sistema real está medido**: `SD_CR`, `SD_VD`, `ρ_{CR,VD}`, la distribución de `S(0)` y el tamaño de efecto absoluto. Todo lo de §11.3 es planificación condicional.
2. **La elección entre F-A, F-B y F-C está cerrada por D-26**: la primaria es F-B, y F-A/F-C son secundarias de sensibilidad. Lo que sigue abierto no es la reclamación sino sus parámetros: sin `SD_CR`, `SD_VD`, `ρ_c` y la distribución de `S(0)` medidas, la potencia de F-B es una banda (0,38–0,93) y no un valor esperado.
3. **El coste económico no está calculado ni aprobado**: no hay datos de coste verificables; D-17 adopta el tamaño estadístico, no un presupuesto.
4. **La rama adaptativa ya no es el procedimiento vigente (D-26)**, pero tampoco está validada como escenario: no se ha re-modelado con un estimando propio cuantificado más allá de los eventos publicados en §1, y su tratamiento como escenario 4 es una clasificación, no una validación.
5. **El IC de Fieller no está implementado**, de modo que la razón de medias no tiene intervalo publicado.
6. **H2 y las alternativas B no se han re-simulado** en esta ronda.
7. **La fase no se cierra y NÉMESIS no se declara validado.** Nada de este informe es evidencia experimental del comportamiento del sistema.

### 11.10 OMEGA3-012: correlación declarada frente a correlación generada en el escenario adaptativo

La revisión independiente de esta ronda encontró un defecto que los once hallazgos anteriores no cubrían y que afecta sólo al **escenario operativo adaptativo**, no al modelo normativo (`formulation_sample`, que construye `CR` y `VD` con componentes independientes). En `adaptive_cell` —y en el mismo patrón de `pilot_selection_cell` y `bias_cell`— `CR` y `VD` comparten el factor de línea base `Z`:

```
CR = mu_cr + sd_cr·(a1·Z + b1·W1),              a1 = rho_s0_cr, b1 = sqrt(1-a1²)
VD = mu_vd + sd_vd·(a2·Z + b2·(r·W1 + sqrt(1-r²)·W2)),  a2 = rho_s0_vd
```

de modo que

```
corr(CR, VD) = a1·a2 + b1·b2·r.
```

El código pasaba el argumento `rho_cr_vd` directamente como `r`. Con `a1 = a2 = 0` coincide; con márgenes no nulos no. Ejemplos medidos antes de la corrección: `rho_s0_cr = 0,5`, `rho_s0_vd = 0` y `rho_cr_vd = 0,5` generaban 0,433; `rho_s0_cr = -0,5` generaba −0,433. La tabla de tipo I de `HYPOTHESIS_MATRIX` §2.4.2 se publicó con esas configuraciones.

**Corrección aplicada.** `rho_cr_vd` se interpreta ahora, como la documentación decía, como la correlación **total**; el residual se obtiene por inversión:

```
r = (rho_cr_vd - a1·a2) / (b1·b2)
```

y se rechaza con `ValueError` cuando `|r| > 1` o cuando un marginal está determinado por `Z` (`b1·b2 = 0`) y el objetivo no es exactamente `a1·a2`. La construcción es una aplicación lineal de normales independientes, así que la matriz teórica es semidefinida positiva siempre que el residual sea válido; el autovalor mínimo se reporta en cada celda (`corr_matrix_min_eigenvalue`) en lugar de suponerlo. Cada celda devuelve además `corr_matrix_generated`, `corr_matrix_theoretical`, `rho_cr_vd_target`, `rho_cr_vd_residual_used` y las tres correlaciones empíricas.

**Alcance del cambio en las cifras.** Las celdas con `rho_s0_* = 0` —incluidas las que alimentan las filas publicadas de `HYPOTHESIS_MATRIX` §2.4.2 y el mínimo de F-B— no cambian. Cambian la rejilla de tipo I con correlaciones de línea base no nulas y la celda de sesgo con `rho_s0_cr = -0,5`; sus valores se regeneraron y se sustituyen en el documento. `formulation_sample` no se toca: su correlación declarada ya era la generada y sus pruebas lo cubren.
