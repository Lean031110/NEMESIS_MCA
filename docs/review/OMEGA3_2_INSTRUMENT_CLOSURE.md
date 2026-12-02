# OMEGA-3.2 — Cierre técnico de la instrumentación Android

**Estado del documento.** Registro de la ronda adversarial que cierra la instrumentación de
`tools/device_measure/`, en la rama `fix/omega3-statistical-audit` (PR #8, en borrador). No declara
NÉMESIS validado, no declara OMEGA-3 cerrado y no sustituye a una medición real: **no existe dispositivo
ni implementación experimental autorizada**.

Punta de partida de la ronda: `fe05a3363fb3e3fcdf76212145e355bf3e472ed0`.

**Revisión 2 (erratum, 2026-12-02).** Esta versión corrige dos afirmaciones de la primera entrega de la
ronda: (i) la simulación de la unión de H2 no representaba la regla —evaluaba S1 y S2 sobre muestras
**distintas** y las combinaba con `a or b`—, y (ii) la incertidumbre del reloj se presentaba como cota
cuando es un **presupuesto empírico**. Añade además la validación de valores no finitos en la energía, el
prorrateo explícito y tres fallos de limpieza confirmados en esta revisión. Lo retirado se enumera en §2.7.

**Revisión 3 (2026-12-02).** Añade el **punto cruzado del nulo** de H2 —capacidad +10 con CPU −25 %, donde
cada ruta es nula por una componente distinta— y con él retira la cifra de nivel de la revisión 2, que
describía las dos fronteras simples y no la regla. Protege además `remote.poll()` dentro de la limpieza de
captura. Detalle en §2.8; lo retirado, en §2.7.

---

## 1. Qué se investigó y qué se encontró

La ronda anterior demostró que el instrumento **calcula lo que dice calcular** sobre datos sintéticos.
Esta ronda pregunta algo distinto: ¿publica una medición incompleta como completa, y se comporta bien
cuando las cosas van mal? Se revisaron seis riesgos residuales; cinco eran defectos reales y uno era una
prueba sin contenido.

| # | Riesgo | Veredicto | Gravedad |
|---|---|---|---|
| 1 | Integridad de la ventana dentro de la traza | **defecto confirmado**: se aceptaba un solapamiento parcial y, con límites ilegibles, la ventana se daba por buena | alto (medición truncada publicada como completa) |
| 2 | Cobertura de los contadores de energía | **defecto confirmado**: se sumaban los intervalos solapados sin comprobar que cubren la ventana; un raíl ausente o inválido contribuía en silencio al total | crítico (cota inferior publicada como total) |
| 3 | Precisión de los límites de la carga | **defecto confirmado**: el inicio se tomaba de un `/proc/uptime` leído un ida y vuelta de `adb` **después** de lanzar la carga, y no se declaraba ninguna incertidumbre | alto (ventana más corta que la carga) |
| 4 | Identidad de procesos en Perfetto | **defecto confirmado**: la atribución era solo por `pid`, que el núcleo reutiliza | alto (operaciones de otra instancia en el denominador) |
| 5 | Limpieza ante excepciones | **defecto confirmado**: un fallo en la muestra posterior, en los pares de reloj o en el ajuste saltaba el cierre del grabador y dejaba un `perfetto` vivo | alto (recurso huérfano y medida sin traza) |
| 6 | Contrato de entradas de H2 | **defecto confirmado**: se validaba una copia `float()` y se calculaba sobre las series originales; un `dict` o un `set` pasaba como secuencia; `at_least(...) or True` no afirmaba nada | medio-alto (validación que no valida) |

## 2. Correcciones y pruebas que las fijan

Cada corrección tiene una prueba que comprueba el **resultado final** o la **condición de fallo**, no solo
que una función no lance.

### 2.1 Ventana contenida en la traza

`analyze.validate_window()` exige `trace_start <= workload_start < workload_end <= trace_end`. Con una
ventana vacía o invertida, o unos `trace_bounds` ilegibles, devuelve `None` con el motivo; `query_trace()`
descarta entonces la ventana y declara no disponible la energía, las latencias y la energía por operación.
No se afirma que una ventana esté validada porque la carga aparezca en algún punto de la traza.

Pruebas (`WindowContainment`, y en integración `test_a_window_that_starts_before_the_trace_is_refused`,
`test_a_trace_outside_the_window_is_refused`, `test_unreadable_trace_bounds_do_not_validate_the_window`):
ventana dentro, que empieza antes, que termina después, completamente fuera, vacía, invertida, límites
ilegibles y límites que coinciden exactamente con los extremos.

### 2.2 Cobertura de los contadores ODPM

Se documentó primero la semántica real: `android_power_rails_counters` se construye con
`counter_leading_intervals!`, cada fila va de una muestra a la siguiente y el último valor se prolonga
hasta el final de la traza. La transformación **no representa un hueco de muestreo como un tramo
descubierto** —lo rellena con el último valor— y no documenta ningún tratamiento de duplicados,
duraciones nulas o negativas, solapamientos ni retrocesos.

`energy_from_rail_counters()` declara, por raíl, si la serie es válida y cuánto de la ventana cubre
(`covered_ns`, `uncovered_ns`, `coverage`). La energía total se publica **solo** si todos los raíles son
válidos y cubren la ventana completa; en cualquier otro caso `available` es `false`, no se escribe
`total_uj`, y lo que se publica es una cota inferior con su cobertura. Ningún hueco se rellena con cero y
`scope` mantiene la diferencia entre energía de los subsistemas instrumentados y energía atribuible al
proceso.

Dentro de la ventana, la energía de un intervalo que solo se solapa en parte **no está en la traza**: el
contador integra entre dos muestras, y el instrumento asigna a la fracción temporal su parte proporcional
(`(end_uj - start_uj) · (hi - lo) / dur`). El registro separa `energy_observed_uj` (intervalos contenidos
por completo en la ventana) de `energy_prorated_uj` (prorrateo lineal), y declara la hipótesis:
**potencia media uniforme dentro del intervalo**. Es una estimación, no una lectura exacta del consumo de
esa fracción de tiempo; si la potencia varía dentro del intervalo, la parte prorrateada es una
aproximación. Además, timestamps, duraciones y contadores no finitos (`NaN`, `±inf)` invalidan el raíl:
`NaN` compara falso con todo y antes se colaba por todas las comprobaciones de rango hasta publicarse como
energía. Una ventana no finita o invertida no publica nada.

Pruebas (`RailCoverage` y `test_rail_counters_that_miss_part_of_the_window_publish_no_total`): hueco
temporal, timestamps duplicados, intervalos solapados, duración cero o negativa, valor ausente en un raíl,
coberturas distintas entre raíles, contador que retrocede, valores `NaN`/`±inf` en contadores, timestamps y
duraciones, ventana no finita, separación entre energía observada y prorrateada, y el caso completo que sí
publica total.

### 2.3 Límites reales de la carga

Se compararon cuatro alternativas (protocolo §3.2): marcas `atrace`/`trace_marker` de la carga, eventos
instrumentados del arnés, sincronización con el reloj de Perfetto y envolvente del instrumento. La única
disponible sin una implementación experimental es la cuarta, mapeada con la tercera.

La corrección concreta es que los extremos ya **no** son las lecturas de `/proc/uptime` (que llegan un
ida y vuelta de `adb` más tarde y recortaban el principio de la carga) sino los instantes de host del
proceso `adb` mapeados por el ajuste. `measurement_window` declara `source`, `uncertainty_budget_ms` (residuo
máximo observado + mitad de la latencia máxima de un par + 10 ms de cuantización de `/proc/uptime`),
`uncertainty_kind: "empirical_budget"`, sus hipótesis (`uncertainty_assumptions`), qué incluye y,
explícitamente, que **no es el tiempo de ejecución de la aplicación**. Un ajuste hecho solo con pares
previos a la carga ya no se considera fiable: extrapola sobre la carga sin haberlo comprobado.

Ese número **no es una cota superior demostrada**. El residuo se mide en los pares; el error entre ellos y
más allá del último par es una hipótesis (deriva relativa constante, residuo representativo, un cuanto por
lectura), no una garantía. Por eso se publica como presupuesto empírico: demostrar una cota exigiría
caracterizar el error de sincronización en todo el intervalo, y este laboratorio no lo tiene. El ajuste solo
se usa entre el primer y el último par; no se extrapola fuera de ellos.

Pruebas (`EnvelopeWindow`, `test_a_failing_clock_pair_invalidates_the_window_but_stops_the_recorder`):
la ventana declara su origen, su presupuesto y sus hipótesis; el inicio mapeado no es posterior a la
lectura del dispositivo; sin par posterior no hay ventana.

### 2.4 Identidad de procesos

`SLICES_SQL` trae ahora `pid`, `upid` y `start_ts`/`end_ts` del proceso. `filter_operation_events()`
resuelve la identidad antes de agrupar: un `pid` con dos `upid` dentro de la ventana es un pid reutilizado
y sus slices se excluyen; una instancia que empieza después de abrirse la ventana o termina antes de
cerrarse se declara como reinicio o desaparición y la identidad queda `reliable: false`. Solo si la traza
no trae ninguna instancia se cae a `pid_only`, y se dice que la reutilización no se puede detectar. Con
identidad no fiable, `energy_per_operation.value_uj` no se publica (el denominador dejaría de contar una
sola instancia); la energía total del subsistema sí se publica.

Pruebas (`ProcessIdentity`, 7 escenarios, y `test_a_reused_pid_withholds_the_per_operation_energy`):
proceso normal, que desaparece, reinicio, pid nuevo, pid reutilizado, evento de otro proceso en la misma
ventana, evento sin identidad determinable y el efecto sobre el denominador.

### 2.5 Limpieza garantizada

`capture()` ya no ejecuta la limpieza en un único `finally` secuencial. Cada paso (terminar el proceso
local, muestra posterior, pares de reloj, ajuste, `/proc/uptime` final, cierre del grabador, comprobación
del proceso remoto) se intenta por separado; los fallos se acumulan con su etiqueta en
`run.json.teardown_errors` y en `rejected`, la captura **no devuelve éxito**, y la excepción original se
relanza encadenada (`raise ... from`). Un `pidof` que no responde ya no se interpreta como «el paquete no
corre»: se registra como fallo de limpieza. Si la carga nunca arrancó, no se envía `am force-stop` a un
proceso que esta captura no inició.

Esta revisión encontró tres huecos más en esa misma ruta, todos confirmados y corregidos: (i) la lectura
del reloj de host al cerrar la ventana se hacía **fuera** del mecanismo de pasos, así que un `clock()` que
fallase abortaba la limpieza antes de parar el grabador; (ii) `fit_clock()` se llamaba sin protección
dentro de la limpieza, con el mismo efecto; (iii) un fallo al derivar la ventana (`measurement_window`)
dejaba la captura sin `run.json`. Ahora cada uno es un paso independiente, y la ventana se publica como
`source: "unavailable"` si no se puede derivar. Además, la espera de salida del proceso y la de
estabilización del archivo compartían un **único** plazo: un grabador que tardaba casi todo el presupuesto
en salir dejaba sin tiempo la comprobación del archivo, y una traza buena se informaba como «did not stop
growing». Ahora son dos presupuestos independientes (`timeout_s` y `settle_timeout_s`).

Pruebas (`GuaranteedCleanup`, 11 casos; `RecorderShutdown`, 3): fallo de `dumpsys`, de `/proc/stat`, de la
captura térmica, de `/proc/uptime`, de los pares de reloj, de la extracción, de la comprobación remota,
del arranque de la carga con la limpieza también fallando (se registran ambos errores y el original queda
como `__cause__`), del reloj de host durante la limpieza, del ajuste de relojes y de la derivación de la
ventana; y el presupuesto de estabilización del archivo independiente del de salida del proceso.

### 2.6 Contrato de entradas de H2

`normalise_arm()` devuelve la representación sobre la que se calcula: tuplas inmutables de `float` ya
convertidos, con longitudes emparejadas, valores finitos y denominadores positivos. `gates_pass()`,
`routes()` y `decide()` calculan **sobre ese resultado** y nunca sobre las listas del llamante. Se rechazan
`str`, `bytes`, `dict`, `set`, generadores, `bool` y cualquier valor no finito; los niveles de
significación se validan como probabilidad estrictamente entre 0 y 1.

Las semillas dejan de ser opcionales en silencio: `provenance="campaign"` **exige** `seed_c`/`seed_b`
únicas, completas y en el mismo orden; `provenance="synthetic"` puede omitirlas, porque no tiene campaña
externa; un conjunto sin procedencia se acepta para calcular pero **nunca** se informa como campaña
validada (`validation.campaign_validated` es `false`).

La prueba tautológica `at_least(...) or True` se sustituyó por la comprobación real de que las dos colas
no son intercambiables. La comprobación de la unión se separa ahora en **demostración** y **simulación**:

- *Demostración.* S1 y S2 son pruebas de intersección-unión (IUT): cada ruta rechaza solo si sus dos
  contrastes unilaterales a `alpha/2` rechazan, así que `P(S_k) <= alpha/2` en todo punto de su nulo;
  `rechazar` implica `S1 o S2` y las compuertas solo eliminan rechazos. Por tanto
  `P(rechazar) <= alpha` en todo el nulo, **sin necesidad de independencia**.
- *Simulación.* `boundary_campaign()` dibuja **una** campaña por réplica y evalúa **las dos** rutas sobre
  ella, con los contrastes t reales; `union_at_margin()` lo hace en **tres** puntos del nulo (frontera de
  S1, frontera de S2 y punto cruzado) e informa recuentos, réplicas, error estándar e intervalo de Wilson.
  Es evidencia local en tres puntos, no del supremo: la garantía en todo el nulo es el teorema.

Pruebas nuevas en `reference_checks/test_h2_h1.py`: entrada que solo se puede convertir una vez (el defecto
original), serie de texto, `dict`/`set`, generador, booleano, semillas no enteras, campaña sin semillas,
campaña validada, conjunto sin procedencia, brazo sintético, procedencia desconocida, niveles inválidos y
el Monte Carlo de frontera. La regla científica, sus márgenes y DEC-024 **no** cambian.

### 2.7 Lo que esta revisión retira o reformula (erratum)

| Afirmación de la primera entrega | Estado | Sustituto |
|---|---|---|
| «`type_one_at_margin()` valida empíricamente la unión completa de H2» | **retirada**: dibujaba una muestra para S1 y otra distinta para S2 y las unía con `a or b`, que no es la regla | teorema de Bonferroni sobre dos IUT + `boundary_campaign()` con una campaña compartida por réplica |
| «la unión con `alpha` por ruta vale `1 − (1 − alpha)²`» | **reformulada**: es aritmética bajo independencia, no una cota ni el nivel de la regla | se publica como referencia (`independent_union_is_not_a_bound: true`); la cota es `bonferroni_bound` |
| «`uncertainty_ms` es el peor caso del mapeo» | **retirada**: el residuo se mide en los pares y el error entre ellos no está acotado | `uncertainty_budget_ms` con `uncertainty_kind: "empirical_budget"`, hipótesis explícitas y `not_claimed` |
| «la energía de la fracción de intervalo es una lectura» | **reformulada**: es prorrateo con potencia media uniforme | `energy_observed_uj` separada de `energy_prorated_uj` y bloque `prorating` con la hipótesis |
| «la limpieza garantizada cubre todos los caminos» | **incompleta**: `clock()`, `fit_clock()` y `measurement_window()` quedaban fuera del mecanismo de pasos | los tres son pasos registrados; la ventana se publica como `unavailable` si falla |
| «el nivel observado de la unión es del orden de `alpha_route²/4`» | **retirada (revisión 3)**: era una propiedad de sondear solo las dos fronteras de ruta, donde la otra ruta rechaza con probabilidad ≈ 0, no del nivel de la regla | tercer punto del nulo (cruzado), donde la unión observada sube a 0,048; la garantía sigue siendo el teorema |
| «la limpieza ya no puede saltarse el cierre del grabador» | **incompleta (revisión 3)**: `remote.poll()` se llamaba fuera de `steps.run()` | el estado del proceso es un paso; si falla, se intenta terminar, se registra y el grabador se cierra igual |

Ningún cambio de esta revisión toca la regla científica de H2, sus márgenes ni DEC-024. No se ha inventado
ninguna observación: los únicos datos que aparecen en las simulaciones son escenarios declarados.

### 2.8 Revisión 3: el punto cruzado del nulo y el estado del proceso

**Qué configuración del nulo controla el error de tipo I.** El nulo de la regla no es el de una ruta:

```
H0 = ¬(G1 ∧ G2) ∪ (¬S1 ∧ ¬S2)
¬S1 = {μ_cap < +10} ∪ {μ_cpu > +5 %}
¬S2 = {μ_cpu > −25 %} ∪ {μ_cap < −5}
```

Las componentes de frontera son los cuatro márgenes (+10 puntos, +5 %, −25 %, −5 puntos). La cota
`P(rechazar) ≤ 2·α_ruta = α` es **puntual**: se cumple en todo el nulo y no necesita identificar cuál
frontera es «la peor». Lo que la revisión 2 hacía mal era la **sonda**, no la cota: al visitar solo las dos
configuraciones en que una ruta tiene sus dos componentes en el margen, la otra ruta queda nula lejos de
sus márgenes y rechaza con probabilidad ≈ 0, así que la unión observada salía de orden `α_ruta²/4`. Eso
describía los puntos elegidos, no el nivel de la regla, y por eso la afirmación se retira.

**El punto cruzado.** Con `capacity_gain = +10` y `cpu_relative = −0,25` cada ruta es nula por una
componente **distinta**: S1 por capacidad (+10 es su margen) con su condición de CPU en la alternativa
(−25 % ≤ +5 %), y S2 por CPU (−25 % es su margen) con su condición de capacidad en la alternativa
(+10 ≥ −5). Ambas rutas pueden alcanzar su nivel marginal `α/2` sobre la **misma** campaña, que es
exactamente la configuración en la que `S1 ∪ S2` se acerca a `2·α/2`.

Medición (n = 41, 2 000 réplicas, semilla 13, **una** campaña por réplica, ambas rutas sobre ella, γ
declarada entre capacidad y CPU de −0,3):

| Punto del nulo | S1 | S2 | S1 ∪ S2 | Compuertas | IC 95 % (Wilson) de la unión |
|---|---|---|---|---|---|
| frontera S1 (+10, +5 %) | 1/2000 = 0,0005 | 0 | 1/2000 = 0,0005 | 2000/2000 | [0,00009; 0,00283] |
| frontera S2 (−5, −25 %) | 0 | 1/2000 = 0,0005 | 1/2000 = 0,0005 | 2000/2000 | [0,00009; 0,00283] |
| **cruzado (+10, −25 %)** | 57/2000 = 0,0285 [0,0221; 0,0368] | 45/2000 = 0,0225 [0,0169; 0,0300] | **96/2000 = 0,0480** | 2000/2000 | [0,0395; 0,0583] |

Lectura, en el orden en que debe leerse:

1. En el punto cruzado cada ruta mantiene su nivel marginal: 0,0285 y 0,0225 frente a `α/2 = 0,025`.
2. La unión sube a 0,048 —unas 96 veces la de las fronteras simples— y queda a 0,42 errores estándar de
   la cota 0,05.
3. El límite superior del intervalo (0,0583) **está por encima** de `α`: la simulación no demuestra que
   el nivel sea menor que 0,05. Lo demuestra el teorema, y solo bajo la validez marginal de cada
   componente.
4. Sigue sin ser el supremo: tres puntos no son un máximo sobre la superficie del nulo. La cota en todo
   el nulo es el argumento de Bonferroni, no el recuento.

**Condicionalidad y supuestos de la t.** La cota de Bonferroni acota el error de **combinar** dos pruebas;
no acota el error de la aproximación t dentro de cada una. Los supuestos se publican en
`t_test_assumptions` (diferencias emparejadas por semilla, independencia entre semillas, normalidad
aproximada de la media con n = 41, varianza estimada) y `t_test_is_not_a_universal_guarantee` declara que
una distribución sesgada, de colas pesadas o dependiente puede invalidar el nivel nominal. No hay datos
reales para comprobarlo: `REF-H2-POWER` y `REF-DIST-CR` siguen bloqueadas.

**Estado del proceso durante la limpieza.** `remote.poll()` se llamaba directamente en `_teardown()`, fuera
de `steps.run()`. Una excepción ahí —un transporte cerrado— escapaba de la limpieza y saltaba el cierre del
grabador: el mismo patrón que ya se había corregido para el reloj, el ajuste y la ventana. Ahora es un paso
registrado; si el estado queda desconocido, se intenta terminar el proceso local (que esta captura inició)
y se registra, el grabador se detiene igual, la comprobación remota se hace igual, la captura **no devuelve
éxito** y la excepción original se conserva como causa. Las pruebas `PollThatRaises` fijan los dos casos:
sin error previo y con error previo en la carga.

## 3. Verificación ejecutada en esta ronda

| Suite | Comando | Resultado |
|---|---|---|
| Instrumentación Android | `python -m unittest discover -s tools/device_measure -t tools/device_measure -p "test_*.py"` | **148 pruebas, OK** (146 en la revisión 2) |
| Referencia | `python -m unittest discover -s reference_checks -t . -p "test_*.py"` | **91 pruebas, OK** (88 en la revisión 2) |
| Internas | `python -m unittest discover -s tests` | **207 pruebas, OK** |
| Comprobaciones | `python reference_checks/checks.py` | 24: **22 superadas, 0 fallidas, 2 pendientes** |
| Conformidad | `python reference_checks/conformance.py` | **4 OK, 0 fallidas** |
| Documentos | `python check_documents.py --json results/omega2_results.json` | **0 discrepancias** |
| Manifiesto | `python verify_manifest.py ...` | **0 fallos** |

Las cifras de esta tabla son las de la revisión 3, medidas sobre el árbol final de código. Las ejecuciones de
CI sobre la punta se registran, con su SHA y su URL, en el comentario de evidencia del PR #8: no se
reutiliza ninguna ejecución de un SHA anterior.

En la frontera de S1 (n = 41, 2 000 réplicas) la ruta S1 rechazó 1 vez y «S1 o S2» 1 vez; en la de S2, S2
rechazó 1 vez y la unión 1 vez; las compuertas pasaron el 100 % de las réplicas en los tres puntos, de modo
que la sonda llega realmente a las rutas y no es vacua. En el punto cruzado, la unión observada es 96/2000 =
0,048, con S1 en 0,0285 y S2 en 0,0225 (ambas dentro de `α/2`): el nivel de la regla se acerca a la cota y
no al orden de `alpha_route²/4` que sugerían las dos fronteras simples. Esa cifra describe tres puntos, no
el supremo; la garantía sobre todo el nulo es el argumento de Bonferroni, condicionado a la validez marginal
de cada contraste.

## 4. Revisión de esta ronda

**Es una autorrevisión, no una revisión independiente.** No hay disponible un segundo revisor ni un
segundo agente en esta sesión, y decirlo es parte del resultado: las pruebas y este documento los escribió
quien implementó el código. La inspección adversarial se hizo contra las fuentes primarias, no solo contra
el registro de trabajo:

- **Semántica de relojes.** `/proc/uptime` es la vista del dispositivo desde el arranque (base de
  `CLOCK_BOOTTIME`), con cuantización de 10 ms; el reloj del host es otro. Los extremos se mapean con el
  ajuste y la incertidumbre se publica. Las lecturas crudas se conservan en el registro
  (`start_boot_read_ns`/`end_boot_read_ns`) para poder auditar el mapeo.
- **SQL de Perfetto.** `trace_bounds` documenta `start_ts`/`end_ts`; `process.upid` es único en la traza,
  `pid` no, y `start_ts`/`end_ts` suelen ser nulos si no se instrumenta la creación de procesos — por eso
  el filtro declara `pid_only` en vez de suponer. `slice.ts` está en el dominio temporal de la traza, que
  en Android es `CLOCK_BOOTTIME` por defecto, no un desplazamiento desde `trace_bounds.start_ts`.
- **Intervalos ODPM.** Revisados en el SQL del stdlib y en el macro: relleno hacia delante, último valor
  hasta el final de la traza, sin tratamiento documentado de duplicados ni retrocesos. La política de
  cobertura se deriva de eso y no de una intuición sobre el hardware.
- **Identidad de procesos.** La atribución exige instancia única; los casos de reutilización y reinicio se
  declaran en lugar de promediarse.
- **Limpieza de ADB.** El cierre del grabador, la comprobación del estado del proceso local y la
  comprobación remota son pasos independientes; un fallo de transporte no se convierte en «terminado» ni
  puede saltarse los demás pasos.
- **Validez de las inferencias H2.** La regla, los márgenes y el reparto de α no cambian. Lo que cambia es
  que se calcula sobre lo validado, que una campaña exige semillas, y que la comprobación de la unión
  distingue el teorema (Bonferroni sobre dos IUT, condicionado a la validez marginal) de la simulación local
  en tres puntos del nulo.
- **El nulo de la unión es una unión de nulos.** La sonda de la revisión 2 confundía «nivel de la regla» con
  «nivel en un punto donde solo una ruta puede rechazar». El punto cruzado (§2.8) muestra la diferencia: la
  unión pasa de 0,0005 a 0,048 sin que cambie ni un margen ni una prueba.
- **Corrección de la revisión anterior.** La sonda de unión de la primera entrega evaluaba las rutas sobre
  muestras distintas; se retiró y se sustituyó por una simulación conjunta con una campaña por réplica
  (§2.7). Este documento no conserva la afirmación retirada.

**Hallazgo de esta inspección que no cubre ninguna prueba.** La transformación de intervalos de Perfetto
rellena los huecos de muestreo con el último valor: que un raíl «cubra» la ventana es una condición
**necesaria**, no una prueba de que el hardware muestrease esa ventana. Por eso el `metrics.json` publica
la cobertura y el método, y este documento lo repite: la cifra de energía de un raíl puede descansar en un
relleno y no en una muestra. Se declara como limitación abierta, no como defecto corregible en este
laboratorio.

## 5. Congelación del alcance y transición

A partir de este cierre:

1. **El alcance del laboratorio queda congelado.** No se abre otra ronda OMEGA por mejoras cosméticas, por
   cambios de estilo del `metrics.json` ni por funcionalidad nueva de medición.
2. **NÉMESIS no está validado.** El instrumento está corregido y probado contra `adb` y trazas simuladas;
   no se ha medido ningún teléfono.
3. **`REF-DIST-CR` y `REF-H2-POWER` siguen BLOCKED** mientras no existan datos reales de campaña.
4. **`P(H2 | H1)` sigue PENDING**: no se supone un condicional sin evidencia.
5. **`LICENSE` no se decide aquí**: es una decisión del propietario.
6. **El PR #8 permanece abierto, en borrador y sin fusionar** hasta la revisión y la decisión del
   propietario. No se cambia la rama base ni se toca `main`.

El siguiente esfuerzo principal vuelve al desarrollo secuencial de NÉMESIS, respetando las puertas de
arquitectura, infraestructura y percepción.

## 6. Lo que esta ronda no hace

No mide ningún teléfono. No convierte una traza simulada en evidencia de rendimiento. No demuestra que el
hardware ODPM muestree de forma continua. No sustituye la revisión independiente que el propietario pueda
encargar: este documento declara explícitamente que su revisión es una **autorrevisión**.
