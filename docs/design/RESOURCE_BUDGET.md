# Presupuesto de recursos y plan de implementación

**NÉMESIS MCA — D6** · Versión 1.0 (corregida) · 2026-11-27
Todo valor **[EST]** es una estimación de ingeniería; **[CALC]** es aritmética exacta con la fórmula mostrada. Ninguna cifra es una medición: no se ha ejecutado código.

---

## 1. Principio

El presupuesto se declara en cuatro magnitudes físicas independientes:

| Magnitud | Unidad | Instrumento |
|---|---|---|
| CPU | segundos de CPU (`process_time`) | `time.process_time_ns` |
| Memoria | RSS pico y bytes de base de datos | `psutil`; `PRAGMA page_count × page_size` |
| Latencia | p50/p95/p99 por ciclo cognitivo | `perf_counter_ns` |
| Almacenamiento | bytes de `nemo.db` + índices | `du`, `PRAGMA` |

`MU` (unidad metabólica) **no es una magnitud**: es una unidad de cuenta interna, definida como 1 ms de CPU en la máquina de referencia. Nunca se usa para afirmar eficiencia.

**Advertencia estructural.** Con 10.499 parámetros en fp32, el modelo ocupa ~42 KB. El coste real lo dominan el intérprete de Python, PyTorch y SQLite. Por tanto, «reducir parámetros» no reduce el consumo de forma apreciable en este régimen, y la tesis de eficiencia debe probarse sobre el coste total, no sobre el conteo de parámetros.

---

## 2. Parámetros neuronales

### 2.1 Fórmulas

Para una GRU de `H` unidades y entrada de `I` dimensiones, con dos sesgos (PyTorch):

`P_GRU = 3·(H·I + H·H + 2H)`

Cabeza lineal `H → K`: `P = H·K + K`.
MLP `a → b → c`: `P = (a·b + b) + (b·c + c)`.

### 2.2 Configuración de referencia

| Componente | Dimensiones | Cálculo | Parámetros |
|---|---|---|---:|
| Encoder | 24 → 64 → 64 | (24·64+64) + (64·64+64) | 5.760 |
| GRU | H=64, I=76 (64 entidad + 12 acción) | 3·(64·76 + 64·64 + 128) | 27.264 |
| Cabeza evento | 64 → 64 clases | 64·64 + 64 | 4.160 |
| Cabeza valencia | 64 → 1 | 64 + 1 | 65 |
| Cabeza Δposición | 64 → 2 | 64·2 + 2 | 130 |
| **Predictor (1 miembro)** | | | **31.619** |
| Ensemble de 4 | ×4 | 4 × 31.619 | 126.476 |
| Compuerta de módulos | 32 → 8 | 32·8 + 8 | 264 |
| **Total de referencia** | | | **132.500** |

La configuración de referencia **no incluye** el autoencoder de novedad: ese componente se rechaza en `COGNITIVE_SYSTEMS` §1 (la novedad se estima por distancia al vecino en el índice) y no puede seguir contabilizándose en ningún total. La cifra anterior, 134.628, sumaba 2.128 parámetros de un módulo descartado. **Corregido (R-02).**

La v0.1 declaraba «45 k × 4 = 180 k» para el predictor y «190–260 k» en total. El cálculo real por miembro es 31.619: la cifra anterior sobrestimaba cada miembro un 42 % y el total un 30–48 %. **Corregido (AUD-08).**

Si se mantuviera `h_{t−1}` en la entrada (I=140), cada miembro añadiría `3·64·64 = 12.288` parámetros [CALC], un 39 % más, sin información nueva. **Corregido (AUD-09).**

### 2.3 Configuración del MVP

| Componente | Dimensiones | Cálculo | Parámetros |
|---|---|---|---:|
| Encoder | 24 → 48 → 32 | (24·48+48) + (48·32+32) | 2.768 |
| GRU | H=32, I=40 (32 entidad + 8 acción) | 3·(32·40 + 32·32 + 64) | 7.104 |
| Cabeza evento | 32 → 16 clases | 32·16 + 16 | 528 |
| Cabeza valencia | 32 → 1 | 32 + 1 | 33 |
| Cabeza Δposición | 32 → 2 | 32·2 + 2 | 66 |
| **Parámetros del predictor (1 miembro)** | GRU + 3 cabezas | 7.104 + (528+33+66) | **7.731** |
| **Parámetros del encoder** | 24 → 48 → 32 | 1.200 + 1.568 | **2.768** |
| **Total neuronal del MVP** | encoder + predictor | 2.768 + 7.731 | **10.499** |

El MVP **no contiene autoencoder de novedad**. `COGNITIVE_SYSTEMS` §1 estima la novedad por distancia al vecino más cercano en el índice y `ARCHITECTURE` §9 lo lista entre las alternativas rechazadas; el cierre de la fase 2 también lo declara eliminado. Por tanto sus 552 parámetros no pueden formar parte del total. La cifra 11.051 usada en la versión anterior de este paquete era aritméticamente correcta para tres módulos e **incoherente con el alcance aprobado**. **Corregido (R-02).**

Desglose exigido en todo informe: **predictor 7.731 · encoder 2.768 · total neuronal 10.499**. Cualquier cifra que no sea una de estas tres, o su suma, es un error.

El techo del MVP se fija en **30.000** parámetros (2,9× el valor calculado, margen para cabezas auxiliares). El techo de 300.000 de la v0.1 **no era vinculante**: el núcleo usa el 3,5 % de esa cifra y presentarla como restricción cumplida era engañoso. Se conserva 300 k solo como límite absoluto de seguridad de la arquitectura de referencia.

### 2.4 Por qué un solo predictor en el MVP (AUD-14)

- Un ensemble de 4 cuesta 4× en entrenamiento e inferencia.
- La fuente sobre calibración de ensembles (SRC-0034) evaluó **ensembles de 5 y 15 miembros**; no probó 3 ni 4. No puede citarse para afirmar que 5 sea un mínimo universal, ni para afirmar que 3–4 no funcionen: simplemente no lo midió. Lo que sí sostiene es que el coste se multiplica por miembro y que la calibración mejora con el ensemble frente a una red única.
- El MVP necesita **una** predicción y una señal de error, no una descomposición fina de incertidumbre.
- La incertidumbre se aproxima con cuantiles empíricos del residuo (q50, q90), que no requieren ensemble.
- El ensemble se prueba como ablación E11. Si no paga su coste, no vuelve.

---

## 3. RAM y CPU

| Componente | RAM [EST] | Nota |
|---|---:|---|
| Intérprete Python 3.12 | 25–40 MB | base |
| PyTorch CPU (import + runtime) | 180–280 MB | dominante |
| Modelo (10.499 params, fp32) | 0,042 MB | irrelevante |
| SQLite + caché | 20–60 MB | crece con `cache_size` |
| Buffers, logs, mundo headless (proceso aparte) | 120–250 MB | Godot |
| **Total del proceso cerebro** | **250–400 MB** | [EST] |
| **Total del sistema** | **400–650 MB** | [EST] |

Techo del MVP: **700 MB RSS** para el proceso cerebro. El mundo headless se mide aparte y también debe caber en 8 GB junto con el sistema operativo.

| Estado | CPU [EST] |
|---|---|
| Reposo (sin disparador, `select` con timeout) | < 1 % de un núcleo |
| Activo a 60× | 12–30 % de un núcleo |
| Entrenamiento (cada 200 ciclos, lote de 64) | pico 100 % durante 1–3 s, en ventana de mantenimiento |

**El coste de entrenamiento se reporta separado del de inferencia, y además se suma (F3-13).** Un sistema que aprende gastando 3 s cada 200 ciclos no es «gratuito». La contabilidad es doble y obligatoria:

| Magnitud | Fórmula | Dónde se reporta |
|---|---|---|
| CPU de ciclo | solo el ciclo cognitivo (`B_cpu`) | tabla de operaciones, E9 |
| CPU de mantenimiento | entrenamiento por lotes + consolidación | tabla separada, E9 |
| **CPU total de sesión** | `cpu_ciclos + cpu_entrenamiento + cpu_consolidacion` | obligatoria en todo informe de eficiencia |
| **CPU amortizada por decisión** | `cpu_total / n_decisiones` | **métrica de eficiencia de H1 y H2** |

Aritmética: un lote de 1–3 s cada 200 ciclos añade **5–15 ms por ciclo** de media (12–37 % del presupuesto de 40 ms). No se descuenta porque «no sea inferencia»: H2 compara brazos por CPU amortizada por decisión, y un brazo que ejecute menos operaciones pero entrene más no es más eficiente.

**Dónde se ejecuta.** En la ventana de mantenimiento (`ARCHITECTURE` §5.3): entre ciclos, con la cola de observaciones vacía o en frontera de episodio; nunca dentro de `B_wall`. Si no hay hueco, el lote se aplaza (`train_deferred`) y se acumula; no se interrumpe un ciclo. La frecuencia baja antes que la latencia de decisión.

---

## 4. Coste por operación, presupuesto de CPU y presupuesto de latencia

Las dos restricciones del sistema son **independientes** y no se sustituyen entre sí:

| Restricción | Magnitud medida | Instrumento | Límite MVP | Justificación |
|---|---|---|---|---|
| **CPU por ciclo** | CPU acumulada por el ciclo cognitivo | `time.process_time_ns` | media móvil (100 ciclos) ≤ **40 ms**; p95 de CPU ≤ **60 ms** | La suma de las cotas superiores de las 8 operaciones es ≈ 20 ms; 40 ms deja 2× de margen para encoder, planificación y sobrecarga |
| **Latencia de pared por ciclo** | tiempo de pared desde `obs/2` hasta `act/2` | `time.perf_counter_ns` | p95 ≤ **120 ms**; p99 ≤ **250 ms** | Presupuesto de interacción con el mundo; incluye esperas de E/S y no es comparable con la CPU |

Un ciclo puede consumir 20 ms de CPU y tardar 200 ms de pared (contención, WAL, planificador del sistema operativo), o al contrario en un equipo con núcleos compartidos. Reportar una como la otra es un error de medición. El mundo congela la acción en curso durante el ciclo; si se supera el límite de pared se emite la mejor acción disponible y se registra `timeout`.

| Operación | `cpu_ms` esperado [EST] | Estimador previo |
|---|---:|---|
| `PERCEIVE` (S1 + S2) | 0,2–0,8 ms | constante + nº entidades |
| `RECALL` **T1** (índice + re-ranking sobre ≤ 50 candidatos, en ciclo) | 1–10 ms | nº candidatos |
| `RECALL` **T2** (FTS5 top-50 sobre el corpus completo, fuera de ciclo) | 25–60 ms a 50.000 episodios | nº episodios |
| `PREDICT` (GRU forward) | 0,1–0,5 ms | constante |
| `BELIEF_QUERY` | 0,2–2 ms | nº filas |
| `SKILL_MATCH` | 0,1–0,3 ms | nº habilidades |
| `ASK` (plantilla + selección) | 0,1–0,4 ms | constante |
| `EXPERIMENT` (propuesta de curiosidad) | 0,3–1 ms | nº celdas |
| `WRITE_EPISODE` | 1–5 ms | nº eventos + checkpoint |

Estas cotas son las del **régimen del MVP** (≤ 5.000 episodios, 100 h virtuales). La tabla de §5.3 muestra que a 50.000 episodios la ruta indexada puede llegar a 20 ms: el estimador `ĉ` se reajusta con los registros reales y el knapsack deja de financiar otras operaciones cuando el coste sube. Ningún presupuesto se fija con la cifra de un régimen distinto.

**Las dos rutas de `RECALL` no son la misma consulta (F4-17).** La versión anterior daba «1–10 ms» para «índice + FTS5» y a la vez proyectaba 25–60 ms para un FTS5 top-50, sin decir que eran regímenes distintos: la cifra optimista describía una consulta **prefiltrada** (T1) y la otra el corpus completo (T2). Se separan en la tabla y en el texto: **T1 es la única que entra en el ciclo** y lleva el p95 ≤ 20 ms de H1; **T2 se ejecuta fuera de ciclo** (consolidación o segundo plano) y su latencia no se compara con el presupuesto de pared.

**El entrenamiento no aparece en esta tabla a propósito**: no es una operación del ciclo y no compite por `B_cpu`. Se contabiliza aparte (§3) y se suma en la CPU amortizada por decisión.

Calibración: al inicio de cada campaña se ejecuta un microbenchmark fijo (1.000 iteraciones de una GRU-32 y 1.000 consultas FTS5 sobre una base sintética). `1 MU = 1 ms` de ese benchmark. Si la máquina de referencia cambia o el benchmark deriva > 20 % respecto a la calibración anterior, la campaña se invalida y se repite.

Registro obligatorio por operación: `cpu_ns`, `wall_ns`, `rss_before/after`, `cost_est`, `utility`, `reward`. La tabla `budget_log` es la fuente de toda afirmación de eficiencia.

---

## 5. Memoria persistente: proyección

### 5.1 Tamaño por episodio

| Parte | Bytes [EST] |
|---|---:|
| Cabecera (`episodes`) | 250–400 |
| Eventos (media 6 × 120 B) | 600–900 |
| Gist / texto indexado | 150–300 |
| Overhead de página SQLite | ~10 % |
| **Total por episodio** | **~1,2–1,9 kB** |

Se adopta **2 kB/episodio** como supuesto de trabajo, con índice FTS5 que añade ~40–50 % del texto indexado.

Ese coste es **lineal por construcción**: cada episodio conservado añade bytes. Ningún mecanismo lo elimina mientras la política de retención conserve el detalle. La consecuencia se acepta explícitamente y se traslada a H1 (§5.5).

### 5.2 Proyección

| Episodios | Datos | Índices | `nemo.db` [EST] |
|---:|---:|---:|---:|
| 500 (10 h) | 1,0 MB | 0,4 MB | **1,4 MB** |
| 5.000 (100 h) | 10 MB | 4 MB | **14 MB** |
| 25.000 (500 h) | 50 MB | 20 MB | **70 MB** |
| 50.000 (1.000 h) | 100 MB | 40 MB | **140 MB** |

El techo del MVP es 40 MB tras 10 h, es decir, 28× la proyección. Es holgado a propósito: si se supera, hay un error (duplicación de eventos o índice mal definido), no crecimiento normal.

**Qué mide esta tabla y qué no (F4-12).** La columna `nemo.db` son **bytes de página** (`page_count × page_size`), que es una cota del contenido y **no** el tamaño del archivo. En SQLite con `auto_vacuum = NONE`, borrar o comprimir filas deja páginas en la lista libre y el archivo no mengua: puede quedarse en su tamaño máximo histórico mientras el contenido baja. Por eso se reportan siempre, por separado: bytes vivos del contenido, `page_count`, `freelist_count`, tamaño de `nemo.db`, de `nemo.db-wal` y de `nemo.db-shm`, y el tamaño del archivo frío. Un informe que solo cite `page_count` no demuestra que se liberara espacio en disco. La política adoptada es `auto_vacuum = INCREMENTAL` configurado **antes** de crear las tablas, con `PRAGMA incremental_vacuum` en la ventana de mantenimiento (`COGNITIVE_SYSTEMS` §3.2.1); si el propietario prefiere no adoptarla, el espacio queda reutilizable y no devuelto, y así se declara.

En régimen estacionario (E5, 50 h) el límite es **≤ 120 MB en caliente** (`nemo.db` tras compactación) y **≤ 1 GB de archivo frío** en 100 h. Si se supera, la política de retención se aplica antes de continuar: se archiva y después se purga, en ese orden, nunca al revés.

**Qué son esos dos límites (F3-11).** Son **techos de seguridad**, no proyecciones. Con 2 kB por episodio, 50 h son ≈ 7 MB calientes y 100 h ≈ 6 MB fríos: los techos están 17× y 170× por encima. Presentarlos en la misma tabla que la proyección mezclaba dos cosas distintas. Para que sean operativos se añade un **disparador** de compactación a **2× la proyección** (14 MB a 50 h), comprobado en cada checkpoint: si se cruza, se fuerza `GIST → SCHEMA_REF → ARCHIVED` sobre los episodios de menor saliencia. La aritmética completa, incluido lo que queda tras purgar (≈ 0,5 kB por episodio, no cero), está en `COGNITIVE_SYSTEMS` §3.2.1.

### 5.3 Coste de operaciones sobre la base

| Operación | 500 ep. | 5.000 ep. | 50.000 ep. |
|---|---:|---:|---:|
| Inserción de episodio (WAL) | 0,1–0,5 ms | 0,1–0,6 ms | 0,2–1 ms |
| Consulta indexada p50 | < 1 ms | 1–2 ms | 2–5 ms |
| Consulta indexada p95 | 2 ms | 5 ms | 10–20 ms |
| FTS5 top-50 sobre el corpus completo | 3–10 ms | 10–25 ms | 25–60 ms |
| Checkpoint WAL | 5–20 ms | 10–40 ms | 20–80 ms |
| Consolidación de una noche (scan + agregados) | 0,1 s | 1 s | 10 s |

Todos son **[EST]**; E9 los mide. La afirmación «nunca se recorre la base completa» es una intención de diseño, no un hecho medido.

**La discrepancia de los 20 ms (F3-12).** H1 exige consultas con **p95 ≤ 20 ms a 50.000 episodios**, y esta tabla proyecta 25–60 ms para un FTS5 top-50 en ese tamaño. No son la misma consulta, y la documentación anterior las trataba como si lo fueran. Se separan dos niveles:

| Nivel | Qué consulta | Presupuesto | Dónde se ejecuta |
|---|---|---|---|
| **T1, en ciclo** | filtro por índice SQL (`place_ref`, `t0`, participantes) y re-ranking sobre **≤ 50 candidatos** | **p95 ≤ 20 ms a 50.000 episodios** (la cifra de H1) | dentro de `B_cpu` |
| **T2, fuera de ciclo** | búsqueda léxica FTS5 top-50 sobre el corpus completo, sin prefiltro | sin presupuesto de ciclo: se ejecuta en consolidación o en segundo plano | fuera de `B_cpu` y de `B_wall` |

Reglas que se derivan:

1. `RECALL` en el ciclo es siempre T1. El p95 de 20 ms se mide sobre T1, no sobre T2.
2. Si una consulta léxica necesita respuesta en ciclo, se prefiltra primero por índice y el FTS5 solo ve ≤ 50 filas; su coste se mide y se suma al ciclo. **No se afirma** que el FTS5 top-50 sobre 50.000 episodios quepa en 20 ms: se excluye del ciclo.
3. Si T1 supera el p95 de 20 ms en E9, se reduce `k` o se añade índice; no se cambia el umbral.
4. Las cifras de 50.000 episodios son un requisito hacia adelante (≈ 1.000 h virtuales), tres órdenes por encima del horizonte de E5. El knapsack usa el `ĉ` medido, de modo que en el régimen real del MVP (≤ 5.000 episodios, p95 5 ms) el coste es menor.

### 5.4 El coste de externalizar

Externalizar conocimiento a SQLite **no es gratis**. El cálculo de eficiencia del proyecto debe incluir:

`coste_total = params·4 B + bytes_BD + CPU_s_de_recuperación + CPU_s_de_consolidación`

Un sistema con 10.499 parámetros y 100 MB de base de datos es, en RAM y disco, un sistema de 100 MB. Presentar solo el conteo de parámetros como prueba de eficiencia sería falso.

### 5.5 Qué debe permanecer acotado y qué puede crecer

Esta tabla es la definición operativa de «coste acotado» en H1 y sustituye cualquier formulación que mezcle almacenamiento con coste activo.

| Recurso | ¿Acotado? | Límite MVP | Mecanismo que lo mantiene | Métrica que lo demuestra |
|---|---|---|---|---|
| Parámetros neuronales | **Sí, fijo** | 10.499 | nada crece: no hay módulos en el MVP | `sum(p.numel())` constante entre fases |
| RSS del cerebro | **Sí** | ≤ 700 MB, pendiente ≤ 2 MB por 10 h | índice en caché acotado; payload archivado fuera de RAM | muestreo cada 100 ms |
| CPU por decisión | **Sí** | media ≤ 40 ms; p95 ≤ 60 ms; pendiente ≤ +10 % por 10 h (CPU **amortizada**, con entrenamiento) | knapsack acotado, `k ≤ 50` candidatos, sin recorrido completo | `budget_log`, regresión de CPU vs. horas |
| Latencia p95 de pared | **Sí** | ≤ 120 ms | ciclo con plazo y descarte de trabajo no esencial | `perf_counter_ns` por ciclo |
| Índices (FTS5, SQL) | **Sí en coste de consulta**, no en bytes | p95 de consulta ≤ 20 ms a 50.000 episodios | filtro por índice antes del re-ranking; `k ≤ 50` | percentiles por consulta |
| Bytes de `nemo.db` en caliente | **No**: crece linealmente hasta la compactación | ≤ 120 MB a 50 h | `GIST → SCHEMA_REF → ARCHIVED` + `incremental_vacuum` | **seis cifras** por checkpoint: bytes vivos, `page_count × page_size`, `freelist_count`, tamaño de `nemo.db`, de `nemo.db-wal` y de `nemo.db-shm` |
| Espacio físico devuelto al sistema | **Solo si** `auto_vacuum = INCREMENTAL` | — | `PRAGMA incremental_vacuum` en mantenimiento | diferencia de tamaño de `nemo.db` antes/después, no `page_count` |
| Bytes de archivo frío | **No**: crece con los episodios conservados | ≤ 1 GB a 100 h; después, purga | retención por saliencia y edad | `du` del directorio de archivo |

**Lo que H1 afirma y lo que no.** H1 afirma que el **coste activo por decisión** (CPU, latencia, RSS, parámetros) no crece con la experiencia, y que el **almacenamiento** crece de forma lineal y acotada por una política declarada. H1 **no** afirma que el almacenamiento permanezca constante: sería falso mientras se conserven episodios. La formulación anterior («el coste total no crece proporcionalmente») se retira porque mezclaba ambas cosas. **Corregido (R-04).**

**Cómo se estiman las pendientes (F3-07).** Las dos columnas «pendiente» no se leen a ojo en un gráfico:

| Pendiente | Estimador | Datos | Límite que la invalida |
|---|---|---|---|
| CPU amortizada por decisión | regresión lineal de `cpu_total/n_decisiones` por bloque de 200 ciclos sobre las horas virtuales; pendiente con IC 95 % (bootstrap por bloques, no por ciclo) | 5 puntos (0, 10, 20, 35, 50 h) | IC 95 % del cambio por 10 h ≥ +10 % |
| Bytes calientes | regresión de `page_count × page_size` **y del tamaño real de `nemo.db`** tras checkpoint sobre las horas | mismos 5 puntos | pendiente positiva sin compactación asociada, o disparador de 2× superado |
| Bytes fríos | `du` del directorio de archivo | mismos 5 puntos | > 1 GB a 100 h |
| RSS | pico por fase | 5 puntos | pendiente > 2 MB por 10 h o pico > 700 MB |

La unidad de la regresión es el **bloque pre-registrado**, nunca el ciclo: agregar ciclos como réplicas inflaría la muestra igual que contar ventanas como semillas.

---

## 6. Licencias y dependencias

| Capa | Elección | Versión | Licencia | Estado de verificación |
|---|---|---|---|---|
| Simulación | Godot Engine | 4.4+ | MIT | declarada en el sitio oficial; no verificada en commit |
| Núcleo | Python | 3.12+ | PSF | estándar |
| Tensores | PyTorch CPU | 2.x | BSD-3-Clause | declarada en el repositorio; no verificada en commit |
| Álgebra | NumPy | 2.x | BSD-3-Clause | declarada |
| Persistencia | SQLite | 3.45+ | dominio público | declarada |
| Pruebas | pytest | 8.x | MIT | declarada |
| Transporte | `socket` + `json` | stdlib | PSF | — |

**No se ha adoptado código de terceros.** No se ha verificado ninguna licencia en un commit concreto. Antes de incorporar cualquier dependencia se registra en `THIRD-PARTY.md` con nombre, versión, licencia y URL, y se comprueba el fichero `LICENSE` del commit usado.

Dependencias rechazadas: LLM local, ZeroMQ, motores 3D, Redis/PostgreSQL, servicios de tracking, frameworks de agentes. Motivo: coste, licencia o abstracción que oculta el bucle que se quiere medir.

Licencia propuesta para el código propio: **Apache-2.0** (compatible con MIT, BSD y dominio público; incluye concesión de patentes). Los assets serán propios o CC0.

---

## 7. Energía

No se reporta energía salvo que exista un medidor fiable (por ejemplo, `perf` con RAPL en Linux o un vatímetro). Ni los FLOPs, ni la ocupación de CPU, ni la dispersión permiten inferir energía (regla del `RESEARCH_PROTOCOL` §6). En el MVP no hay medición de energía; se declara como limitación.

---

## 8. Plan de medición (E9)

| Qué | Cómo | Cuándo | Criterio de invalidación |
|---|---|---|---|
| CPU por operación | `process_time_ns` alrededor del bloque | cada ciclo | calibración deriva > 20 % |
| RSS | muestreo cada 100 ms | toda la ejecución | pico > 700 MB |
| Latencia | `perf_counter_ns` por ciclo | toda la ejecución | p95 > 120 ms |
| BD | `page_count × page_size` | cada checkpoint | > 40 MB en 10 h |
| CPU por ciclo | `process_time_ns`, media móvil de 100 ciclos | cada ciclo | media > 40 ms o p95 de CPU > 60 ms |
| Throughput | ticks/hora real | por ejecución | < 50 % del esperado |
| Calibración `MU` | microbenchmark | inicio de campaña | ratio real/estimado fuera de ±20 % |

Salida obligatoria de E9: tabla de coste por operación, percentiles de latencia, RSS pico, tamaño de base y ratio de calibración. Sin esta tabla no se puede afirmar nada sobre eficiencia.

---

## 9. Riesgos de recursos

| Riesgo | Señal | Mitigación |
|---|---|---|
| PyTorch domina la RAM | RSS > 500 MB sin datos | medir; considerar NumPy para inferencia si el modelo es pequeño |
| SQLite crece por duplicación | > 40 MB en 10 h | auditar escritura de eventos |
| FTS5 degrada la latencia | p95 > 120 ms | limitar candidatos, índice más selectivo |
| Entrenamiento bloquea el ciclo | p95 alto cada 200 ciclos | entrenar en lote fuera del ciclo o aceptar pausa declarada |
| Calibración inestable | ratio > 1,4 | modo conservador; repetir campaña |
| 8 GB insuficiente con render | swap | headless obligatorio en experimentos |

---

## 10. Resumen ejecutivo

| Recurso | MVP | Referencia |
|---|---|---|
| Parámetros | 10.499 [CALC] (predictor 7.731 + encoder 2.768) | 132.500 [CALC] |
| RAM del cerebro | 250–400 MB [EST] | 300–450 MB [EST] |
| CPU por ciclo | media ≤ 40 ms | media ≤ 60 ms |
| Latencia p95 de pared | ≤ 120 ms | ≤ 150 ms |
| BD tras 10 h | ≤ 40 MB (proyección 1,4 MB) | ≤ 60 MB |
| CPU a 60× | 12–30 % de un núcleo [EST] | 20–40 % |
| Coste monetario | 0 € | 0 € |
| GPU | ninguna | ninguna |

Ninguna de estas cifras ha sido medida. La fase de implementación debe sustituirlas por mediciones antes de cualquier afirmación pública de eficiencia.
