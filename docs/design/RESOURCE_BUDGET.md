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

**Advertencia estructural.** En un modelo de 11 k parámetros, el modelo ocupa ~44 KB. El coste real lo dominan el intérprete de Python, PyTorch y SQLite. Por tanto, «reducir parámetros» no reduce el consumo de forma apreciable en este régimen, y la tesis de eficiencia debe probarse sobre el coste total, no sobre el conteo de parámetros.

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
| Autoencoder de novedad | 64 → 16 → 64 | (64·16+16) + (16·64+64) | 2.128 |
| Compuerta de módulos | 32 → 8 | 32·8 + 8 | 264 |
| **Total de referencia** | | | **134.628** |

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
| **Predictor (1 miembro)** | | | **7.731** |
| Autoencoder de novedad | 32 → 8 → 32 | (32·8+8) + (8·32+32) | 552 |
| **Total del MVP** | | | **11.051** |

El techo del MVP se fija en **30.000** parámetros (2,7× el valor calculado, margen para cabezas auxiliares). El techo de 300.000 de la v0.1 **no era vinculante**: el núcleo usa el 3,7 % de esa cifra y presentarla como restricción cumplida era engañoso. Se conserva 300 k solo como límite absoluto de seguridad de la arquitectura de referencia.

### 2.4 Por qué un solo predictor en el MVP (AUD-14)

- Un ensemble de 4 cuesta 4× en entrenamiento e inferencia.
- La fuente sobre calibración de ensembles usa ≥ 5 miembros (SRC-0034); 3 o 4 no están justificados por esa literatura.
- El MVP necesita **una** predicción y una señal de error, no una descomposición fina de incertidumbre.
- La incertidumbre se aproxima con cuantiles empíricos del residuo (q50, q90), que no requieren ensemble.
- El ensemble se prueba como ablación E11. Si no paga su coste, no vuelve.

---

## 3. RAM y CPU

| Componente | RAM [EST] | Nota |
|---|---:|---|
| Intérprete Python 3.12 | 25–40 MB | base |
| PyTorch CPU (import + runtime) | 180–280 MB | dominante |
| Modelo (11 k params, fp32) | 0,05 MB | irrelevante |
| SQLite + caché | 20–60 MB | crece con `cache_size` |
| Buffers, logs, mundo headless (proceso aparte) | 120–250 MB | Godot |
| **Total del proceso cerebro** | **250–400 MB** | [EST] |
| **Total del sistema** | **400–650 MB** | [EST] |

Techo del MVP: **700 MB RSS** para el proceso cerebro. El mundo headless se mide aparte y también debe caber en 8 GB junto con el sistema operativo.

| Estado | CPU [EST] |
|---|---|
| Reposo (sin disparador, `select` con timeout) | < 1 % de un núcleo |
| Activo a 60× | 12–30 % de un núcleo |
| Entrenamiento (cada 200 ciclos, lote de 64) | pico 100 % durante 1–3 s |

**El coste de entrenamiento se reporta separado del de inferencia.** Un sistema que aprende gastando 3 s cada 200 ciclos no es «gratuito»; el total por hora virtual debe incluir ese tiempo.

---

## 4. Coste por operación y calibración de `MU`

| Operación | `cpu_ns` esperado [EST] | Estimador previo |
|---|---:|---|
| `PERCEIVE` (S1 + S2) | 0,2–0,8 ms | constante + nº entidades |
| `RECALL` (índice + FTS5) | 1–10 ms | nº candidatos |
| `PREDICT` (GRU forward) | 0,1–0,5 ms | constante |
| `BELIEF_QUERY` | 0,2–2 ms | nº filas |
| `SKILL_MATCH` | 0,1–0,3 ms | nº habilidades |
| `ASK` (plantilla + selección) | 0,1–0,4 ms | constante |
| `EXPERIMENT` (propuesta de curiosidad) | 0,3–1 ms | nº celdas |
| `WRITE_EPISODE` | 1–5 ms | nº eventos + checkpoint |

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

### 5.2 Proyección

| Episodios | Datos | Índices | `nemo.db` [EST] |
|---:|---:|---:|---:|
| 500 (10 h) | 1,0 MB | 0,4 MB | **1,4 MB** |
| 5.000 (100 h) | 10 MB | 4 MB | **14 MB** |
| 25.000 (500 h) | 50 MB | 20 MB | **70 MB** |
| 50.000 (1.000 h) | 100 MB | 40 MB | **140 MB** |

El techo del MVP es 40 MB tras 10 h, es decir, 28× la proyección. Es holgado a propósito: si se supera, hay un error (duplicación de eventos o índice mal definido), no crecimiento normal.

### 5.3 Coste de operaciones sobre la base

| Operación | 500 ep. | 5.000 ep. | 50.000 ep. |
|---|---:|---:|---:|
| Inserción de episodio (WAL) | 0,1–0,5 ms | 0,1–0,6 ms | 0,2–1 ms |
| Consulta indexada p50 | < 1 ms | 1–2 ms | 2–5 ms |
| Consulta indexada p95 | 2 ms | 5 ms | 10–20 ms |
| FTS5 top-50 | 3–10 ms | 10–25 ms | 25–60 ms |
| Checkpoint WAL | 5–20 ms | 10–40 ms | 20–80 ms |
| Consolidación de una noche (scan + agregados) | 0,1 s | 1 s | 10 s |

Todos son **[EST]**; E9 los mide. La afirmación «nunca se recorre la base completa» es una intención de diseño, no un hecho medido.

### 5.4 El coste de externalizar

Externalizar conocimiento a SQLite **no es gratis**. El cálculo de eficiencia del proyecto debe incluir:

`coste_total = params·4 B + bytes_BD + CPU_s_de_recuperación + CPU_s_de_consolidación`

Un sistema con 11 k parámetros y 100 MB de base de datos es, en RAM y disco, un sistema de 100 MB. Presentar solo el conteo de parámetros como prueba de eficiencia sería falso. Por eso H1 exige que el coste total no crezca proporcionalmente, no solo el modelo.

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
| Parámetros | 11.051 [CALC] | 134.628 [CALC] |
| RAM del cerebro | 250–400 MB [EST] | 300–450 MB [EST] |
| p95 por ciclo | ≤ 120 ms | ≤ 150 ms |
| BD tras 10 h | ≤ 40 MB (proyección 1,4 MB) | ≤ 60 MB |
| CPU a 60× | 12–30 % de un núcleo [EST] | 20–40 % |
| Coste monetario | 0 € | 0 € |
| GPU | ninguna | ninguna |

Ninguna de estas cifras ha sido medida. La fase de implementación debe sustituirlas por mediciones antes de cualquier afirmación pública de eficiencia.
