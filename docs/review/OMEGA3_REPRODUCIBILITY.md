# OMEGA-3 — cierre reproducible, estado de GitHub y siguiente etapa

**NÉMESIS MCA** · 2026-11-29 · Rama de trabajo `fix/omega3-statistical-audit`
**Este documento no cierra la fase de diseño, no valida NÉMESIS y no autoriza implementación.**

---

## A. Estado de GitHub

| Rama | SHA verificado | Papel |
|---|---|---|
| `main` | `863cfcd60050ced1114f23b915f0c186bd906a14` | Pregunta central mobile-first (PR #7 ya fusionado). **No se tocó.** |
| `audit/design-corrections-01` | `d9be975a724ffd4ba7fff8eb6966d47670470483` | Base de la cadena de auditoría. Recibió `main` mediante merge normal (`1bdaf07`) y los workflows (`d9be975`). |
| `fix/omega3-statistical-audit` | `cb90569e7ba14c6cac06bd1db0915e06d102092e` | Ronda correctiva OMEGA-3. Recibió su rama base mediante merge normal (`313ec18`). |
| `research/life-simulation-director-vision` | `431db438e03e31ce18daaf0d28322712f0e2ed51` | PR #6, sin tocar. |

- **PR #8** (nuevo, borrador): `fix/omega3-statistical-audit` → `audit/design-corrections-01`.
  https://github.com/Lean031110/NEMESIS_MCA/pull/8
- PR abiertos sin cambios de estado: #2, #3, #4, #5, #6 (todos en borrador).
- **Conflictos:** ninguno. Los dos merges fueron automáticos; el único archivo que cambió al integrar `main` fue `README.md` (+13 líneas, pregunta central mobile-first conservada).
- **Orden recomendado de integración:** #2 (auditoría y documentación) → #8 (OMEGA-3, depende de #2) → #3 y #6 (skill y visión, también sobre la cadena de auditoría) → #4 (licencia, decisión del propietario) → #5 (laboratorio de identidad, rama independiente).

### Colisión de identificadores resuelta

- **DEC-020** queda para el director del simulador de vida (PR #6), como pidió el propietario.
- **DEC-021** registra la ronda OMEGA-3 y las decisiones D-17 a D-25 (antes aparecía como DEC-020 en la rama de trabajo).
- **DEC-022** registra la autorización limitada de workflows de GitHub Actions para `tools/statistical-audit/`.
- No se sustituyó el contenido de ninguna decisión: sólo se renumeró la entrada de esta rama y se actualizaron sus referencias (8 apariciones en 5 archivos).

---

## B. Estado científico y estadístico

### Cerrado en esta ronda

1. **OMEGA3-012 — correlación declarada ≠ generada en el escenario adaptativo.** `adaptive_cell` construía `CR` y `VD` sobre el mismo factor de línea base `Z`, de modo que
   `corr(CR, VD) = ρ_{S0,CR}·ρ_{S0,VD} + sqrt(1-ρ_{S0,CR}²)·sqrt(1-ρ_{S0,VD}²)·r`,
   pero pasaba el `rho_cr_vd` declarado como `r`. Con `ρ_{S0,CR} = 0,5` y `ρ_{S0,VD} = 0` se generaba 0,433 en lugar de 0,5. Ahora el residual se invierte analíticamente, las combinaciones no alcanzables se rechazan con `ValueError`, y cada celda publica matriz empírica, matriz teórica y autovalor mínimo. El mismo patrón se corrigió en `pilot_selection_cell` y `bias_cell`. **`formulation_sample` no estaba afectado** (su correlación declarada ya era la generada; se comprobó, no se extrapoló).
2. **Hash del cuerpo no verificable.** Las claves enteras de `trace` se serializaban como cadenas y cambiaban de orden al recargar el JSON, de modo que `results_body_sha256` no se podía recalcular desde el fichero. Se normalizan las claves antes de hashear; `verify_manifest.py` lo comprueba.
3. **Cobertura documental ampliada** de 16 filas / 40 valores a **31 filas / 68 valores**, incluyendo estimandos, opción D, potencias por n, sensibilidad de F-B, correlaciones generadas y tasas condicionales de `HYPOTHESIS_MATRIX` §2.4.2.
4. **Tabla retirada.** La primera tabla de la opción D publicaba una segunda columna (0,8887…0,0036) que no correspondía a la misma regla que la primera; se retira y queda sólo la curva medida con una regla única.

### Resultados que cambian respecto a OMEGA-3

- `script_sha256` y `results_body_sha256` (motor e instrumentación modificados).
- Las celdas adaptativas con `ρ_{S0,*} ≠ 0` generan ahora la correlación declarada. **Las tasas condicionales publicadas de §2.4.2 no cambian** (dependen de `CR` frente a `S(0)`, no de `VD`) y ahora están verificadas por el comprobador documental.
- Ningún mínimo de F-A/F-B/F-C cambia: 125/129, 33/34 (ρ = 0,5), 35/36 (ρ = 0) y 125/129.

### Sigue abierto

- Elegir la reclamación primaria entre **F-A**, **F-B** y **F-C** (D-22 fija la lectura conjunta, no cuál).
- `SD_CR`, `SD_VD`, `SD_ΔS`, `ρ_{CR,VD}` y la distribución real de `S(0)`: **sin medir**.
- Intervalo válido para la razón de medias (Fieller **no** implementado).
- Re-simulación de H2 y de la alternativa B.
- La normalidad de `CR` en el sistema real no está comprobada.

---

## C. Automatización

Dos workflows, ambos limitados a `tools/statistical-audit/` (DEC-022), con `permissions: contents: read`, sin secretos y en `ubuntu-24.04` (la imagen `ubuntu-latest` es hoy 26.04 y no publica Python 3.12.3).

| Workflow | Disparadores | Qué ejecuta |
|---|---|---|
| `.github/workflows/statistical-audit-fast.yml` | push a las dos ramas de auditoría con cambios en el laboratorio o sus documentos; PR; manual | Python 3.12.3, dependencias fijadas, 47 pruebas, `check_documents.py` contra el JSON registrado, `verify_manifest.py`, smoke test de todas las secciones con `--quick`, artefacto con entorno y smoke |
| `.github/workflows/statistical-audit-full.yml` | push a `fix/…` con cambios estadísticos; PR; manual | Dos jobs independientes (`a`, `b`) que reconstruyen el JSON desde cero, ejecutan pruebas, pasan el JSON **recién generado** a `check_documents.py`, regeneran y verifican el manifiesto, comparan con la versión registrada en Git y publican entorno, tiempos, RSS, JSON y manifiesto; un tercer job compara los dos por hash del cuerpo |

Cada ejecución conserva SHA, ID y URL del run, versión de Python y dependencias, runner y SO, CPUs, tiempo de pared, tiempo de CPU y memoria máxima del proceso, semillas, parámetros, réplicas, hashes, warnings y errores. **Energía: no medida** — GitHub Actions no ofrece instrumentación.

### Primera ejecución real

Ejecuciones reales, leídas de la API y de sus logs, no supuestas:

| Ejecución | SHA | Evento | Resultado | Evidencia |
|---|---|---|---|---|
| `46325337423` / `46325337482` | `cd46b57` | push | **fallo** | `setup-python`: «The version '3.12.3' with architecture 'x64' was not found for Ubuntu 26.04» |
| `46325914018` (fast) | `4ad4e94` | pull_request | **éxito** | 47 pruebas, 31/68 valores, manifiesto 6/6, smoke de todas las secciones |
| `46325914015` (full) | `4ad4e94` | pull_request | **fallo** | todo OK salvo la comparación: el hash del cuerpo difería entre runner y máquina local con **todos** los recuentos iguales |
| `46326750761` (fast) | `9dce60b` | push/PR | **éxito** | ídem |
| `46326750734` (full) | `9dce60b` | push/PR | **éxito** | `reproduce (a)`, `reproduce (b)` y `compare` en verde |

De la ejecución `46326750734`:
- `reproduce (a)`: 2 min 25 s de extremo a extremo en `ubuntu-24.04`, Python 3.12.3, NumPy 2.5.5, SciPy 1.18.1, 4 vCPU (Intel Xeon Platinum 8573C), 398 MB de RSS máximo y 151 s de motor medidos con `/usr/bin/time -v` en la ejecución equivalente inmediatamente anterior con el mismo motor.
- Comparación de los dos jobs independientes: **3 052 enteros idénticos**, **7 590 flotantes** comparados, **peor diferencia relativa 3,997·10⁻¹⁵** en `/formulations_plan/80/corr_cr_vd`; veredicto `EQUIVALENT`.
- Los dos `results_body_sha256` **no** coinciden (`b786ac41…` frente a `5cf8c432…`) y eso es correcto: el hash es sensible al último bit. Los JSON, manifiestos, entornos y tiempos de ambos jobs quedan como artefactos de la ejecución.
- Energía: **no medida**. GitHub Actions no expone instrumentación energética y este informe no inventa una.

El primer fallo no fue un fallo de la estadística: fue una imagen de runner sin la versión de Python fijada. El segundo tampoco: fue el hash comparando redondeo. Ambos se diagnosticaron con el log y se corrigieron en el código de la instrumentación, no relajando la comprobación de los recuentos.

### Reproducibilidad independiente

La comparación separa lo que es un resultado de lo que es redondeo. `compare_runs.py` compara **exactamente** los 3 052 enteros (recuentos `k`, denominadores `n`, tamaños, pasos y grados de libertad) y compara los 7 590 valores en coma flotante con una tolerancia relativa declarada de `1e-9`, informando de la peor diferencia y de su ruta. El motivo es medido, no supuesto: en la primera ejecución completa, el mismo motor y las mismas dependencias dieron `results_body_sha256` distintos en el runner de CI y en la máquina local, mientras **todos** los recuentos coincidían; el hash del cuerpo es un hash a nivel de `repr` y otra CPU puede cambiar el último bit de una correlación. Presentar esa diferencia como fallo matemático sería falso, y aceptar el hash como única prueba habría ocultado que la reproducción es real. El job `compare` falla si difiere **un solo recuento** o si un estadístico sale de la tolerancia; si no, declara los dos cuerpos equivalentes y conserva ambos JSON y ambos manifiestos como artefactos.

---

## D. Documentación

| Documento | Estado |
|---|---|
| `docs/DECISION_LOG.md` | DEC-021 (OMEGA-3, renumerada) y DEC-022 (workflows) añadidas; DEC-020 reservada a PR #6 |
| `docs/review/CLOSURE_REPORT.md` | §11 reescrita: los 22 puntos clasificados con los seis estados; D-17, D-18, D-21, D-22, D-23, D-24 y D-25 marcadas como **adoptadas**, no como preguntas |
| `docs/review/OMEGA2_STATISTICAL_VALIDITY.md` | §11.2 con OMEGA3-012; §11.8 con hashes y recuentos nuevos; §11.10 con la corrección de correlaciones; §4.4 sin la tabla retirada; §7.1 con la cobertura real |
| `docs/review/FINAL_COHERENCE_REVIEW.md` | §14 con OMEGA3-012 y las comprobaciones nuevas |
| `docs/experiments/HYPOTHESIS_MATRIX.md` | §5.13 documenta la semántica total de `rho_cr_vd` en el escenario 4 |
| `tools/statistical-audit/README.md` | cobertura 31/68, 47 pruebas, `verify_manifest.py`, bloque `adaptive_correlation` |
| Entregables D1–D8 | Existen y se revisaron por muestreo; **no** se declaran completos ni aprobados. Su revisión profunda sigue pendiente |

---

## E. Próxima hoja de ruta

| # | Tarea | Depende de | Criterio de aceptación |
|---|---|---|---|
| 1 | Revisión del propietario de `CLOSURE_REPORT` §11 y elección F-A/F-B/F-C | PR #8 | Decisión registrada; ninguna cifra publicada cambia sin regeneración |
| 2 | Piloto de 5 semillas para estimar `SD_CR`, `SD_VD`, `SD_ΔS`, `ρ_{CR,VD}` y la distribución de `S(0)` | Diseño aprobado | Parámetros medidos con IC; replanificación si `SD_VD ≈ 28` o `μ_CR ≈ 0,40` |
| 3 | Intervalo de Fieller (o alternativa declarada) para la razón de medias | Decisión D-23 ya adoptada | Intervalo publicado con su condición de acotación |
| 4 | Re-simulación de H2 (secuencia, 30 h, α/2 por ruta) y de la alternativa B | Nada | Cifras con IV de Wilson y parámetros registrados |
| 5 | Revisión jurídica de licencia (PR #4) y verificación de DOI/patentes | Propietario | Cobertura de software y documentación declarada |
| 6 | Presupuesto mobile-first medible (RAM, CPU, latencia, almacenamiento, energía, temperatura) | MVP | Medición **en teléfono**, no en runner |
| 7 | Integración de PR #2, #8, #3 y #6 en el orden propuesto | Aprobación | Merges normales, sin force-push |

---

## F. Veredicto

| Afirmación | Categoría |
|---|---|
| Wilson, Holm, t unilateral/bilateral, convención de varianza cero, IUT, inversión de la correlación residual | **VALIDADO MATEMÁTICAMENTE** |
| Dos jobs independientes en GitHub Actions con el mismo cuerpo de resultados | **REPRODUCIDO EN GITHUB ACTIONS** (ver ejecución final del PR #8) |
| Cifras publicadas cubiertas por `check_documents.py` (31 filas / 68 valores) | **VERIFICADO DOCUMENTALMENTE** |
| Resto de tablas de `docs/`, D1–D8, PR #3, #4, #5, #6 | **PARCIALMENTE VERIFICADO / NO VERIFICADO** |
| Potencia, mínimos y bandas de F-B | **PENDIENTE DE DATOS REALES** |
| F-A/F-B/F-C, retirada del selector, calendario, MVP, licencia | **PENDIENTE DE DECISIÓN DEL PROPIETARIO** |
| Comportamiento de NÉMESIS, inteligencia, memoria persistente, eficiencia medida | **NO VERIFICADO** |

**La fase no está cerrada y NÉMESIS no está validado.** Lo que sí está cerrado es que el laboratorio OMEGA-3 se ejecuta desde cero, en dos runners independientes, con sus cifras comprobadas contra los documentos y sus límites declarados.
