# OMEGA-3 — segunda revisión: conflictos, comparador estructural, validación independiente

**NÉMESIS MCA** · 2026-11-30 · Rama de trabajo `fix/omega3-statistical-audit`
**Este documento no cierra la fase de diseño, no valida NÉMESIS y no autoriza implementación.**
Sustituye a la versión del 2026-11-29 en los apartados que aquí se reescriben (A, C, E, F y el
veredicto); las cifras antiguas quedan sólo donde se identifican como históricas.

---

## A. Estado de GitHub

| Rama | SHA | Papel |
|---|---|---|
| `main` | `863cfcd60050ced1114f23b915f0c186bd906a14` | **No se tocó.** |
| `audit/design-corrections-01` | `4f0a9c9b1c01a29adec70678f31a19bf8fc6456d` | Base de la cadena. Recibió la corrección del README (§H.1). `d9be975` era su HEAD al empezar esta revisión. |
| `fix/omega3-statistical-audit` | **`83b1f921dc96ca18a4ae47a64bcc5bb2085c2a2e`** (código probado) + commits de documentación posteriores: `4f0a9c9`, `c7240fe`, `6c3f7f8` y el que contiene este informe | Ronda OMEGA-3. `1a2f8ee` era su HEAD al empezar esta revisión. El HEAD final de la rama es el que muestra GitHub; aquí no se fija porque un documento no puede citar su propio SHA. |
| `research/life-simulation-director-vision` | `d5cfce001bf6c1a97d4add374e42fbe0cae1b473` | PR #6, actualizado con la base (§J). |

- **PR #8** (`fix/omega3-statistical-audit` → `audit/design-corrections-01`, borrador):
  https://github.com/Lean031110/NEMESIS_MCA/pull/8
  Al empezar: `mergeable=false`, `mergeable_state=dirty`. **Ahora: `mergeable=true`,
  `mergeable_state=clean`.** No se fusionó, no se hizo force-push y no se cambió la base a `main`.

### A.1 SHA de código y SHA de documentación

La ejecución que valida el código es la del commit **`83b1f92`**. Todo lo que se añadió después son
**documentos**: `4f0a9c9` (README de la base, en la otra rama), `c7240fe` (merge de esa base), `6c3f7f8`
(este informe) y el commit que lo corrige. Ninguno de ellos toca motor, pruebas, comparador, manifiesto,
resultados ni workflows: el código de la rama después de `83b1f92` es idéntico al de `83b1f92`. Por eso
el SHA probado y el SHA documental se declaran por separado y no se presenta la ejecución de `83b1f92`
como si hubiese probado otro código.

---

## B. FASE 1 — conflictos reales y cómo se resolvieron

**El informe anterior afirmaba «Conflictos: ninguno». Era falso.**

| Rama | HEAD al iniciar |
|---|---|
| `audit/design-corrections-01` | `d9be975a724ffd4ba7fff8eb6966d47670470483` — añadió los dos workflows *después* de `1bdaf07` |
| `fix/omega3-statistical-audit` | `1a2f8eebfd4c8e2ca160f6c5f9f9c085454833f9` — los había añadido por su cuenta tras el mismo ancestro |

Ancestro común: `1bdaf07dc39421f57fa1438f708df7c0c4e9ac7f`. Ambas ramas, por tanto, **añadieron los
mismos dos archivos por separado** → conflicto *add/add*. Lo que GitHub informaba como `dirty` era
exactamente eso.

Merge normal aplicado (`699d983`), sin force-push y sin rebase:

```
Auto-merging .github/workflows/statistical-audit-full.yml
CONFLICT (add/add): Merge conflict in .github/workflows/statistical-audit-full.yml
```

- `statistical-audit-fast.yml`: **sin conflicto**, los dos lados tenían el mismo contenido
  (`52c16ea`), lo que confirma que la rama base no había divergido en ese archivo.
- `statistical-audit-full.yml`: conflicto real (`7db5896` en la base, `a1da0f5` en OMEGA-3).

**Resolución elegida: la versión de OMEGA-3, y está documentada la razón.** No se perdió ninguna
modificación de la base: la comparación entre las dos versiones (arriba, reproducida en el mensaje
del merge `699d983`) contiene **sólo** dos bloques, ambos sustituciones deliberadas:

1. la comparación de `results_body_sha256` entre jobs → `compare_runs.py`;
2. el paso `Write reproducible fingerprint` y su artefacto → retirados, porque existían únicamente
   para alimentar esa comparación de hashes.

Todos los demás pasos de la base siguen presentes y en el mismo orden: `checkout`, `setup-python`
3.12.3, registro de entorno, instalación fijada, reconstrucción desde cero, pruebas, `check_documents`
contra el JSON recién generado, `make_manifest`, `verify_manifest`, comparación con lo registrado,
subida de artefactos y job `compare`.

Lo que **no** se recuperó, por indicación expresa y porque está medido: la comparación rígida de
hashes entre procesadores. Falló en la ejecución `46325914015` con **todos** los recuentos idénticos;
era un falso negativo por el último bit de una correlación, no una diferencia matemática.

Ninguna otra rama modificada por esta revisión tenía conflictos con la base (§J).

---

## C. Automatización y ejecuciones

Dos workflows, ambos limitados a `tools/statistical-audit/` (DEC-022), `permissions: contents: read`,
sin secretos, en `ubuntu-24.04` con Python 3.12.3 fijado.

### C.1 Disparadores corregidos (fase 6)

`statistical-audit-full.yml` se dispara ahora también con cambios en `make_manifest.py`,
`compare_runs.py`, `verify_manifest.py`, `results/**`, `reference_checks/**` y **ambos** workflows;
antes no se disparaba con el comparador, el generador de manifiestos ni los resultados registrados,
que son precisamente los archivos que alteran la ejecución o su comparación. `statistical-audit-fast.yml`
cubre además `docs/review/OMEGA3_REPRODUCIBILITY.md`, `docs/review/CLOSURE_REPORT.md` y
`docs/DECISION_LOG.md`: los documentos cuya redacción altera valores estadísticos publicados.
Los permisos siguen siendo `contents: read`; no se añadió ningún workflow ajeno al laboratorio, ni
secretos, ni servicios de pago.

### C.2 Ejecuciones sobre el SHA de código `83b1f92`

Las cuatro se dispararon solas con el push y con el evento `pull_request` de PR #8; no se usó ninguna
ejecución anterior para afirmar nada sobre este código.

| Ejecución | Workflow | Evento | Resultado | Pasos nuevos |
|---|---|---|---|---|
| `46450227585` | fast | push | **éxito** (45 s de job) | suites del comparador y del manifiesto, referencia independiente, manifiesto 9/9 |
| `46450227728` | full | push | **éxito** — `reproduce (a)` 2 min 26 s, `reproduce (b)` 2 min 24 s, `compare` 24 s | ídem en ambos jobs |
| `46450246371` | fast | pull_request | **éxito** (48 s) | ídem |
| `46450246338` | full | pull_request | **éxito** — `reproduce (a)` 2 min 35 s, `reproduce (b)` 3 min 06 s, `compare` 29 s | ídem |

Pasos verificados en verde en cada job de reproducción: `Unit tests, comparator and manifest suites`,
`Independent reference checks`, `Documents against the fresh JSON`, `Manifest of the fresh run`,
`Verify manifest hashes and parameters`, `Compare with the version recorded in Git`. En el job
`compare`: `Compare the two independent runs`.

Artefactos conservados (enlace al run, el artefacto se descarga desde él):

| Artefacto | Run | Tamaño |
|---|---|---|
| `statistical-audit-fast-46450227585` | `46450227585` | 53 212 B |
| `statistical-audit-full-a-46450246338` | `46450246338` | 80 184 B |
| `statistical-audit-full-b-46450246338` | `46450246338` | 80 199 B |

URLs: https://github.com/Lean031110/NEMESIS_MCA/actions/runs/46450227585 ·
https://github.com/Lean031110/NEMESIS_MCA/actions/runs/46450246338

Los commits de documentación posteriores dispararon también ambos workflows, con filtros de rutas y sin
cambiar código: sobre `6c3f7f8`, `46452883057` (fast, push), `46452896716` (fast, PR) y `46452897175`
(full, PR), todos en verde; sobre `2cf172f`, `46454010094` (fast, push), `46454023536` (fast, PR) y
`46454023562` (full, PR), todos en verde. El commit que contiene este informe no se cita a sí mismo;
sus ejecuciones figuran en la página de Actions de la rama.

**Limitación declarada de esta revisión:** la descarga de logs y artefactos exige autenticación, que
este entorno no tiene. Por eso **no** se reproducen aquí el tiempo de motor medido con
`/usr/bin/time -v`, el RSS máximo ni el modelo de CPU de estas cuatro ejecuciones: están dentro de los
artefactos y el propietario puede leerlos en el run. No se traslada a esta tabla ninguna medición de
ejecuciones anteriores.

### C.3 Mediciones de las ejecuciones anteriores (histórico, sin mezclar)

Datos del propietario, **separados por ejecución** y por job. La versión anterior de este informe los
mezclaba: atribuía a la ejecución exitosa el tiempo, el RSS y el procesador de la ejecución fallida.

**Ejecución `46326750734` — la que terminó en verde (SHA `9dce60b`):**

| Job | Tiempo de motor | RSS máximo | CPU del runner |
|---|---:|---:|---|
| `reproduce (a)` | 119,53 s | 425 728 KiB | AMD EPYC 9V74 |
| `reproduce (b)` | 97 s | 418 700 KiB | AMD EPYC 7763 |

**Ejecución `46325914015` — la que falló por comparación estricta de hashes (SHA `4ad4e94`):**

| Job | Tiempo de motor | RSS máximo | CPU del runner |
|---|---:|---:|---|
| `reproduce (a)` | 151 s | 398 228 KiB | Intel Xeon Platinum 8573C |
| `reproduce (b)` | 104 s | 398 124 KiB | AMD EPYC 7763 |

**Energía: no medida.** GitHub Actions no expone instrumentación energética; no se estima.

### C.4 Reproducción local (esta revisión)

En este entorno, `python omega_sim.py --sections all` regeneró el registro con
`script_sha256 = 6277941873…` y `results_body_sha256 = da4675aef6…`, **idénticos** a los de
`results/omega2_results.json`; `compare_runs.py` contra el archivo registrado devolvió
**3 052 enteros idénticos, 7 590 flotantes, 0 cadenas/booleanos/nulos distintos, peor diferencia
0,0** y veredicto `EQUIVALENT`. Que aquí el último bit coincida es una propiedad de esta máquina, no
una prueba de que el criterio sea innecesario: en dos runners distintos de la ejecución anterior sí
difería, con todos los recuentos iguales.

---

## D. FASE 2 — el comparador, ahora estructural

`tools/statistical-audit/compare_runs.py` ya no busca «números que existan en ambos»: recorre los dos
documentos en paralelo.

**Qué detecta (fase 2.1).** Tipo del valor (entero, flotante, booleano, texto, nulo, lista, diccionario);
conjunto exacto de claves de cada objeto —campo ausente, campo adicional, ruta renombrada—; longitud de
cada lista; cadenas, booleanos y nulos exactos; diferencias anidadas en listas y diccionarios; bloques
vacíos donde la referencia tiene contenido; documentos vacíos; `_meta` ausente; JSON mal formado.
Un documento incompleto **nunca** puede salir `EQUIVALENT`: si no se puede leer, el código de salida es
`2`; si se lee pero no se puede comparar, es `1`.

**Valores no finitos (fase 2.2).** `NaN`, `+Infinity`, `-Infinity` e `Infinity` se rechazan en **los dos**
documentos, tanto al analizar el texto (`parse_constant`) como al comparar (`math.isfinite`). Un `NaN`
contra otro `NaN` también falla: no supera ninguna condición de tolerancia, así que no puede darse por
correcto.

**Tolerancia (fase 2.3).** La regla, escrita con precisión:

```
|referencia − candidato| / max(1, |referencia|, |candidato|) <= tolerancia
```

Es una tolerancia **escalada**, no simplemente relativa: el denominador tiene suelo 1, de modo que para
magnitudes inferiores a uno se comporta como **absoluta** y para las mayores como relativa; es simétrica.
Se mantiene `1e-9` como valor inicial **después** de comprobar que es adecuado: la mayor diferencia
escalada medida entre dos runners con este motor es **3,997·10⁻¹⁵** en `/formulations_plan/80/corr_cr_vd`
(ejecución `46326750734`), es decir, el margen es de ~250 000× el redondeo observado y sigue muy por
debajo de media unidad en el cuarto decimal, que es la precisión con la que se publica cualquier cifra.
En cada ejecución se imprime la peor diferencia y su ruta, de modo que **queda registrada** qué
comparación produjo el mayor error.

**Lo discreto nunca se compara con tolerancia:** `k`, `n`, tamaños de muestra, grados de libertad,
`step`, réplicas y recuentos de decisión se comparan exactamente; un entero no pasa por estar cerca.

**Pruebas propias (fase 2.4).** `tests/test_compare_runs.py`, **38 pruebas**, sin ejecutar la
simulación: JSON idénticos; entero distinto; flotante dentro y fuera de tolerancia; campo numérico
adicional; campo ausente; ruta renombrada; cambio de cadena; nulo frente a valor; cambio de tipo
numérico; `NaN` e infinitos (en el candidato, en la referencia y contra sí mismos); JSON incompleto y
mal formado; estructuras anidadas; tolerancia no finita; códigos de salida de la línea de órdenes.

---

## E. FASE 3 — validación de referencia realmente independiente

Los dos jobs de GitHub Actions demuestran **reproducibilidad**: el mismo código en dos máquinas. No son
una implementación independiente.

`tools/statistical-audit/reference_checks/` implementa **19 comprobaciones** que **no importan
`omega_sim`** (lo verifica una prueba en subproceso y un escaneo de las fuentes, ambos en CI) y llegan a
cada resultado por una ruta distinta:

| Comprobación | Ruta independiente | Estado |
|---|---|---|
| Wilson | raíces de la desigualdad del score como cuadrática en la cobertura | implementación independiente, casos publicados 0,2366 / 0,7634 |
| Wilson (k = 0) | identidad `z²/(n+z²)` | analítico |
| Holm | bucle de rangos, casos frontera y propiedad de prefijo sobre 144 configuraciones | analítico |
| t | cuadratura de la densidad escrita desde `math.lgamma` contra tablas publicadas (error máx. 3,8·10⁻⁵) y reconstrucción de `t` desde la muestra | implementación independiente |
| Varianza cero | la convención es el límite del contraste (sd → 0) y `2·sf(0) = 1` | analítico |
| IUT | `p = max(p_i)` frente a la lectura directa, 512 configuraciones | analítico |
| Correlación adaptativa | bisección sobre la correlación calculada como coseno entre vectores de carga (error 1,7·10⁻¹⁴) y comparación con la inversión algebraica (2,8·10⁻¹⁴) | implementación independiente |
| Factibilidad | rango alcanzable `[corr(r=−1), corr(r=+1)]`; objetivos fuera se rechazan | implementación independiente |
| Semidefinición positiva | determinante por cofactores, identidad `1+2abc−a²−b²−c²`, autovalores; caso imposible detectado | analítico |
| Búsqueda de mínimos | fuerza bruta sobre **todos** los enteros con binomial exacta (`math.comb`): primer n = 23 para tres cláusulas, 18 para una | implementación independiente |
| Momentos de la razón | cuadratura de `∫ f(s)/|s|` en un entorno decreciente de cero: cada década añade `f(0)·ln 10` (desviación 0,000) ⇒ `E[CR]` no existe | analítico |

**Pendientes, no inventadas (2):**

- `REF-ENGINE-MIN`: que los mínimos registrados sean los primeros que acepta la simulación del motor
  exigiría reejecutar el generador auditado; el manifiesto sólo certifica parámetros y traza.
- `REF-DIST-CR`: la normalidad de `CR` en el sistema real no está medida.

**Conformidad con el artefacto registrado** (`conformance.py`, 4 comprobaciones, sin importar el motor):

- 1 470 celdas con `k`, `n`, `p`; **todas** las de denominador positivo reconstruidas
  (peor desviación del intervalo de Wilson: **3,748·10⁻¹³**);
- 28 matrices de correlación teóricas: determinante ≥ 0 y autovalor mínimo **idéntico** al registrado;
- identidad del modelo de razones `tail = 2·f_S0(0)·E|dS|` y `E[CR]`, `Var[CR]` marcados como inexistentes;
- 31 bloques, 10 648 números, todos finitos, ninguno ausente.

**Hallazgo abierto (no ocultado):** dos celdas —`robustness_sd0/1.0/e_comp_in_crp` y
`robustness_sd0/2.0/e_comp_in_crp`— tienen **denominador cero** (`n = 0`) y se publican como `p = 0`
con intervalo `[0, 1]`. El intervalo dice correctamente «ninguna información»; el valor puntual `0` no
es defendible para una tasa sin ensayos. Se registra como defecto a corregir la próxima vez que se
regenere el motor, y `verify_manifest.py` y `conformance.py` lo muestran como `FINDING` en lugar de
aceptarlo en silencio.

### E.1 Veredicto: cinco categorías, sin colapsarlas

| Categoría | Qué la sostiene aquí |
|---|---|
| **REPRODUCIDO ENTRE RUNNERS** | dos jobs independientes sobre `83b1f92` (`46450246338`, `46450227728`) con `compare_runs.py`: cada recuento exacto, cada flotante dentro de 1e-9 escalado |
| **VERIFICADO POR PRUEBAS INTERNAS** | 111 pruebas en `tests/` (47 estadísticas, 38 del comparador, 26 del manifiesto) y 13 en `reference_checks/` |
| **CONTRASTADO ANALÍTICAMENTE** | 9 comprobaciones de referencia (Wilson k=0, Holm, varianza cero, IUT, PSD, divergencia de la razón…) |
| **CONTRASTADO MEDIANTE IMPLEMENTACIÓN INDEPENDIENTE** | 8 comprobaciones (Wilson, t ×2, correlación ×3, búsqueda de mínimos ×2) |
| **PENDIENTE DE VALIDACIÓN EXTERNA** | 2 comprobaciones (`REF-ENGINE-MIN`, `REF-DIST-CR`), los cuatro parámetros del sistema (`SD_CR`, `SD_VD`, `ΔS`, `S(0)`), la elección F-A/F-B/F-C, el intervalo de Fieller, la re-simulación de H2 y de la alternativa B, y todo el comportamiento de NÉMESIS |

Ninguna afirmación de este documento usa «validado matemáticamente» para describir dos ejecuciones
equivalentes.

---

## F. FASE 4 — `verify_manifest.py` reforzado

Antes construía `bad_blocks` sólo para los bloques **presentes**, de modo que un bloque esperado que
hubiese desaparecido no podía fallar. Ahora son **9 comprobaciones** independientes:

1. hash del motor (motor = manifiesto = `_meta`);
2. hash del archivo de resultados;
3. hash del cuerpo;
4. **inventario exacto de bloques**: los 15 esperados, ausentes y adicionales por separado, y los
   bloques presentes que el manifiesto no cubre se informan como no hasheados (16 hoy) en vez de
   contarse como cubiertos;
5. hashes de bloque;
6. **inventario exacto de celdas**: el conjunto de rutas del manifiesto debe igualar el del JSON —
   una celda que desaparece y una celda que aparece fallan ambas— con `k`, `n`, `p` e intervalo exactos;
7. **validez de celda**: `k`, `n` enteros con `0 ≤ k ≤ n`; `p` finito en `[0,1]`; intervalo de dos
   cotas finitas que contiene la estimación; `n = 0` se informa como `FINDING`;
8. **búsquedas de mínimo**: conjunto de búsquedas igual al del JSON, parámetros requeridos
   (`alpha`, `estimand`, `measure_sd`, `step`, `target`, `reps`), `step = 1`, traza consecutiva desde
   `n_lo`, el punto y el tamaño de Wilson dentro de la traza, la traza que los alcanza y no rebasa
   `n_hi`, y `wilson_lower ≥ point`;
9. **finitud**: ningún flotante `NaN` ni infinito en todo el documento.

`tests/test_verify_manifest.py` (**26 pruebas**) manipula copias del registro real: bloque ausente,
bloque inventado, bloque alterado, celda ausente, celda adicional, `cell_count` cambiado, denominador
cambiado, `k > n`, intervalo que excluye la estimación, `n = 0` con convención correcta e inventada,
traza con salto, punto fuera de la traza, tamaño de Wilson menor que el punto, búsqueda ausente,
manifiesto incompleto y manifiesto desactualizado. El manifiesto es **evidencia de procedencia e
integridad**; no es una prueba de validez estadística, y el docstring lo dice.

---

## G. Cobertura documental y referencias

- `check_documents.py`: **31 filas / 68 valores**, 0 discrepancias.
- `docs/DECISION_LOG.md`: DEC-021 actualizada con las cifras de hoy (y las de entonces marcadas como
  tales); **DEC-022 ya no remite a «`CLOSURE_REPORT` §14»**, que no existe: remite a este documento §C,
  donde están las ejecuciones con su SHA, su identificador y su URL, y a `OMEGA2` §12.
- `README.md` (raíz): pasa de «remains pending ratification» a «ratificado por el propietario
  (2026-11-29, D-24)», **conservando** que se añadió sin autorización expresa y dónde se registró.
  Se corrigió en la rama de auditoría (destino de PR #2), no en `main`.
- `tools/statistical-audit/README.md`: cifras actuales, sección nueva con la regla de tolerancia y qué
  prueba y qué no prueba la comparación, tabla de archivos con las suites nuevas.
- `docs/review/OMEGA2_STATISTICAL_VALIDITY.md`, `CLOSURE_REPORT`, `FINAL_COHERENCE_REVIEW`,
  `EXPERIMENT_PLAN`, `HYPOTHESIS_MATRIX`: cifras actualizadas; las de 9/22, 16/40, 27 y 41 quedan
  **sólo** donde se identifican como históricas de OMEGA-2.

---

## H. Estado de las demás ramas y PR (fase 8)

| PR | Rama | Base | Estado | Acción |
|---|---|---|---|---|
| #2 | `audit/design-corrections-01` | `main` | abierto, borrador, `mergeable=true` | README corregido (`4f0a9c9`) |
| #3 | `feature/nemesis-omega-research-skill` | `audit/…` | abierto, borrador | comprobado: fusiona sin conflicto con la base nueva (`git merge-tree` = 0). Sin cambios |
| #4 | `chore/polyform-strict-license` | `main` | abierto, borrador, `clean` | **pendiente de revisión específica de licencia**; no se tocó. Su base es `main`, que no se movió, así que no hay conflicto que resolver aquí |
| #5 | `research/identity-grounding-lab-087d187` | `research/identity-grounding-spike` | abierto, borrador, `clean` | se conserva separado; no se tocó |
| #6 | `research/life-simulation-director-vision` | `audit/…` | abierto, borrador | **actualizado** a `d5cfce0` con la base; conflicto de `README.md` resuelto conservando la misión del director de simulación **y** la pregunta fundamental mobile-first |
| #8 | `fix/omega3-statistical-audit` | `audit/…` | abierto, borrador, **`clean`** | desbloqueado |

No se cerró, fusionó ni marcó como listo ningún PR; no se cambió la visibilidad ni la configuración.

### H.1 Por qué el check `full` de PR #2 aparece en rojo (causa exacta, no estadística)

En `audit/design-corrections-01` los workflows se añadieron en `d9be975` «para que los checks del PR
puedan ejecutarse», pero esa rama **no contiene** `make_manifest.py`, `verify_manifest.py` ni
`compare_runs.py`: los tres existen sólo en `fix/omega3-statistical-audit`. El job falla en el paso
`Manifest of the fresh run` con un error de archivo inexistente, no con una diferencia de resultados
(ejecución `46451439274`, PR #2, pasos superados hasta `Documents against the fresh JSON`). Se
comprobó localmente sobre un archivo de esa rama: el directorio tiene `README.md`, `check_documents.py`,
`omega_sim.py`, `requirements.txt`, `results/` y `tests/`, y no tiene `make_manifest.py`.

Consecuencia para el orden de integración: **PR #8 primero** (aporta el laboratorio completo a la base),
después PR #2 hacia `main`. No es un fallo del laboratorio ni de la estadística, y no se «arregla»
duplicando código fuera de su PR: se resuelve integrando #8 en la base, que es decisión del propietario.

---

## I. Límites científicos y decisiones que siguen abiertas (fase 9)

Sin cambios y **sin recomendar** ejecutar todavía un piloto sobre datos ficticios:

- **F-A, F-B o F-C** como reclamación primaria: sigue siendo decisión del propietario. No se declara
  F-B elegida por el hecho de que conserve `n = 41`.
- **Selector adaptativo**: conservarlo o retirarlo del procedimiento inferencial, decisión del propietario.
- **Parámetros reales** de `CR`, `VD`, `ΔS` y `S(0)`: sin medir. La distribución de `CR` tampoco.
- **Intervalo de Fieller** para la razón de medias secundaria: no implementado.
- **Re-simulación de H2 y de la alternativa B**: pendiente.
- **Meta mobile-first**: sin cuantificar por completo. Los runners de GitHub **no** miden rendimiento
  Android, batería ni temperatura del teléfono, y sus cifras de CPU y memoria son del runner.

---

## J. Próxima hoja de ruta priorizada

| # | Tarea | Depende de | Criterio de aceptación |
|---|---|---|---|
| 1 | Decidir F-A/F-B/F-C y el selector; registrar la decisión | Propietario | Decisión en `DECISION_LOG`; ninguna cifra cambia sin regeneración |
| 2 | Corregir las dos celdas de denominador cero y regenerar resultados, manifiesto y hashes | Nada | `verify_manifest.py` sin `FINDING`; documentos revalidados |
| 3 | Escribir la segunda implementación **completa** del motor (persona distinta o revisión independiente) | Nada | `compare_runs.py` entre las dos implementaciones |
| 4 | Criterios de medición real del objetivo mobile-first (RAM, CPU, latencia, energía, temperatura) **antes** de implementar producto | MVP | Protocolo escrito con instrumentos e intervalos |
| 5 | Piloto de 5 semillas para `SD_CR`, `SD_VD`, `SD_ΔS`, `ρ_{CR,VD}` y distribución de `S(0)` | Diseño aprobado | Parámetros medidos con IC; replanificación si procede |
| 6 | Intervalo de Fieller (o alternativa declarada) | D-23 | Intervalo publicado con su condición de acotación |
| 7 | Integración en el orden **#8 → #2 → #6 → #3 → #4 → #5** | Aprobación | Merges normales, sin force-push |

No se implementa el producto NÉMESIS en ninguna de estas tareas.

---

## K. Veredicto

| Afirmación | Categoría |
|---|---|
| Dos jobs independientes sobre `83b1f92` con recuentos exactos y flotantes dentro de 1e-9 escalado | **REPRODUCIDO ENTRE RUNNERS** |
| Comparador estructural, manifiesto reforzado, 111 pruebas internas | **VERIFICADO POR PRUEBAS INTERNAS** |
| Wilson, Holm, t, varianza cero, IUT, factibilidad de la correlación, semidefinición positiva, divergencia de `E[CR]` | **CONTRASTADO ANALÍTICAMENTE** |
| Wilson, t, inversión de la correlación, búsqueda de mínimos (ruta independiente) | **CONTRASTADO MEDIANTE IMPLEMENTACIÓN INDEPENDIENTE** |
| Mínimos del motor, normalidad de `CR`, parámetros reales, Fieller, H2, mobile-first medido | **PENDIENTE DE VALIDACIÓN EXTERNA** |
| Cifras publicadas cubiertas por `check_documents.py` (31/68) | **VERIFICADO DOCUMENTALMENTE** |
| Comportamiento de NÉMESIS, inteligencia, memoria, eficiencia medida | **NO VERIFICADO** |

**OMEGA-3 no está cerrado:** falta la implementación independiente completa, la corrección del defecto
de denominador cero y las decisiones del propietario. **NÉMESIS no está validado:** este laboratorio
valida cálculos de planificación, no el comportamiento de una inteligencia artificial.
