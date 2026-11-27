# Sistemas cognitivos

**NÉMESIS MCA — D3** · Versión 1.0 (corregida) · 2026-11-27
Complementa `docs/design/ARCHITECTURE.md`. Aquí se define **cómo aprende** cada mecanismo, con qué regla y con qué criterio de parada. Valores **[EST]** = estimación inicial a calibrar; **[CALC]** = cálculo exacto.

---

## 1. Qué es neuronal y qué no

| Función | Sustrato | Justificación |
|---|---|---|
| Codificar perceptos | MLP 24→48→32 | atributos continuos y ruidosos |
| Predecir | GRU-32 (1 modelo en MVP) | dinámica temporal con estado |
| Detectar novedad | distancia al vecino más cercano en el índice | con 5.000 perceptos no hace falta una red |
| Enrutar / asignar | enumeración exacta + UCB tabular | interpretable, sin gradientes |
| Recordar | SQL + FTS5 | exactitud, auditoría |
| Razonar | reglas + tabla de creencias | trazabilidad |
| Decidir el gasto | C1 | contabilidad explícita |

**Regla de disciplina:** añadir una red a una función determinista exige una medición que muestre que la versión simple falla. Sin medición, se rechaza en revisión.

---

## 2. Percepción y creencia

### 2.1 De `obs/2` a creencia

S1 no interpreta: valida y proyecta. La interpretación ocurre en M3, donde una regularidad observada se convierte en creencia con procedencia `INF`.

```
creencia = (sujeto, predicado, objeto, valor,
            confianza ∈ [0,1], procedencia,
            fuentes[], t_creado, t_último, apoyos, refutaciones, estado)
```

Procedencias y **pseudo-conteos** (no razones de verosimilitud):

| Código | Significado | Pseudo-conteo `κ_f` |
|---|---|---:|
| `OBS` | percibido directamente | 1,0 |
| `TOLD` | dicho por un agente | `trust` estimado del agente ∈ [0,1] |
| `INF` | inducido por regularidad o por P1 | 0,5 |
| `HYP` | hipótesis de curiosidad o contrafactual | 0,2 |
| `CONTRA` | registro de conflicto, no creencia de mundo | 1,0 como refutación |

### 2.1.1 La confianza no es bayesiana en el MVP

La versión anterior escribía `logit(conf) = logit(conf₀) + Σ w_apoyo − Σ w_refutación` y lo llamaba actualización bayesiana. **No lo era:** `w_f` son pesos heurísticos, no razones de verosimilitud, y sumar log-odds exige que cada término sea `log P(dato|H₁)/P(dato|H₀)`. Sin esa justificación, el nombre estaba mal puesto. **Corregido (R-07).**

Regla del MVP, explícita y calibrable:

- Cada creencia mantiene dos contadores de **evidencia independiente**: `a` (apoyo) y `r` (refutación).
- `a = Σ_f κ_f` sobre fuentes que apoyan; `r = Σ_f κ_f` sobre fuentes que refutan.
- `conf = (a + 1)/(a + r + 2)`, es decir, una media Beta con prior `Beta(1,1)` **bajo el supuesto declarado de que las unidades contadas son independientes**. Es un modelo Beta-Bernoulli con pseudo-conteos, no una inferencia bayesiana completa: no hay likelihood modelado y la independencia es un supuesto que puede fallar.
- Los `κ_f` son heurísticos iniciales [EST]; se **calibran empíricamente** por regresión isotónica sobre episodios reservados, y se reporta ECE y Brier. Si la calibración no mejora el ECE frente a `κ` uniformes, se declara que la tipificación no aporta a la confianza.

**Deduplicación (evita contar la misma afirmación N veces).** Una fuente no puede apoyar dos veces el mismo `(s,p,o,valor)`: se cuenta como máximo **una unidad por `(fuente, ventana)`**, con ventana `τ_dedup = 1 h virtual`. Repetir «es una taza» diez veces en la misma ventana no multiplica la evidencia; sí lo hace en ventanas distintas, y ese refuerzo se reporta como «apoyo repetido», no como evidencia nueva.

Decaimiento temporal solo para `TOLD` e `INF`: `κ_f(t) = κ_f · exp(−Δt / τ)`, `τ = 30 días virtuales` **[EST]**. `OBS` no decae; se refuta, no se olvida por tiempo.

**Regla de acción:** ninguna `HYP` puede sostener una acción que cambie el mundo; solo una acción de comprobación. `DISPUTED` no sostiene acciones irreversibles.

### 2.2 Contradicciones

Si dos creencias con el mismo `(sujeto, predicado)` tienen valores incompatibles:

1. Se crea una fila en `contradictions` con ambas fuentes.
2. Se añade **una unidad de refutación** a cada creencia (`r ← r + 1`, `κ_CONTRA = 1,0`) y se recalcula `conf` con la fórmula de §2.1.1. No se usa un factor multiplicativo `(1−κ)`: no tenía justificación y castigaba de forma no monótona (dos creencias con la misma evidencia recibían el mismo castigo aunque una tuviera diez veces más apoyo).
3. Estado `DISPUTED`.
4. C2 recibe una propuesta `VERIFICAR` de prioridad alta.
5. Se resuelve solo con `OBS` directa o con dos `TOLD` independientes concordantes. Si no se resuelve en `n = 5` intentos, permanece `DISPUTED`, la confianza se **capa a 0,5 para decidir** (regla explícita de acción, no una probabilidad) y el agente verbaliza la duda; no actúa sobre ese predicado.

Nunca se borra una creencia `OBS`: se marca `RETIRED` con su historial.

### 2.3 Reidentificación: cómo sabe el agente que es el mismo (F3-08)

`obs/2` no da identidad estable, y eso es deliberado. Pero sin algún mecanismo de reidentificación, la memoria social y la episódica no pueden funcionar: la fiabilidad de una persona se estima a lo largo de episodios y el recuerdo de un objeto tiene que sobrevivir a que su `ref` cambie. La solución **no** es un identificador que el mundo entregue; es una inferencia del agente, con puntuación y con error declarado.

#### 2.3.1 La clave: `iid` generado por el agente

`iid = (n_contador, sha256(F_{0..2})[:16])`, con `F_{0..2}` = los tres primeros `PerceptFrame` de 24 dimensiones de la instancia, cuantizados a tres decimales y serializados en orden fijo (F4-14). Se crea cuando una observación no se asocia con ninguna instancia conocida y **nunca** se deriva del `ref`, del id del simulador ni de una etiqueta. Vive en `instances`/`agents`; el mundo no la conoce ni puede condicionar nada a ella.

**Qué entra y qué no en el hash.** Entra solo lo perceptible: color, tamaño aparente, posición egocéntrica, distancia, orientación relativa, fracción visible, movimiento aparente, ocupación 3×3, densidad de bordes y altura. **No entra** `ref`, ni `tick`, ni `t_obs`, ni `episode`, ni `episode_key`, ni el id del mundo, ni la etiqueta, ni ninguna posición absoluta. La versión anterior decía «hash de la primera observación» sin enumerar los campos, de modo que el hash podía incluir sin querer un tiempo efímero y hacer que la misma instancia tuviera dos claves.

#### 2.3.2 Puntuación de asociación

`match_conf = 0,45·A + 0,35·C + 0,20·F`, con los tres términos en `[0,1]` (pesos pre-registrados; se reporta su sensibilidad, igual que los de la batería):

| Término | Definición | Fuente observable |
|---|---|---|
| `A` apariencia | `1 − d_normalizada(f, f_i)` sobre el fingerprint `(color, tamaño, ocupación 3×3, densidad de bordes, altura)`, excluyendo la posición egocéntrica | 24 dims de `PerceptFrame` |
| `C` continuidad | `exp(−‖p_obs − p̂‖ / σ_c)` con `p̂` = última posición conocida + velocidad estimada, más prior de lugar (`place_ref`) y de hora | geometría y `t_obs` |
| `F` firma | similitud de estadísticos de movimiento (velocidad media, varianza, tiempo de permanencia) acumulados por instancia | secuencia de observaciones |

Umbrales: `θ_open = 0,45` (por debajo, instancia nueva), `θ_match = 0,75` (por encima, asociación), banda intermedia `ID_UNCERTAIN`. La asignación entre ≤ 7 candidatos se resuelve por emparejamiento greedy sobre `match_conf` con la restricción de que una instancia no puede asociarse a dos observaciones del mismo frame.

`match_conf` **no es una probabilidad calibrada**: es una puntuación con umbrales declarados. No se reporta como «probabilidad de que sea la misma persona».

#### 2.3.3 Personas

| Pregunta | Respuesta del MVP |
|---|---|
| ¿Cómo reconoce al mismo NPC en episodios distintos? | Por `iid`: apariencia + continuidad espaciotemporal + firma de movimiento. El `ref` cambia; el `iid` no. |
| ¿Cómo asocia varias intervenciones lingüísticas a la misma persona? | Cada `TOLD` se atribuye al `iid` de la entidad que el agente tiene enfrente al oírlo. Dentro de un episodio, el `src_ref` auditivo enlaza las frases de una misma fuente; entre episodios, el enlace lo hace el `iid`, no el `src_ref`. |
| ¿Cómo mantiene las estadísticas de confianza? | `agents(iid, trust_a, trust_b)` con Beta `(a+1)/(a+b+2)`. Cada `TOLD` cuenta **una unidad por `(iid, ventana de 1 h virtual)`**, la misma deduplicación de §2.1.1: decir diez veces lo mismo no multiplica la evidencia. |
| ¿Cómo distingue dos personas visualmente parecidas? | Solo con `C` y `F`: dos figuras con apariencia casi idéntica se separan por trayectoria, horario y firma de movimiento. Si los tres términos coinciden, el agente **no** las distingue y lo declara (abajo). |
| ¿Qué hace si la reidentificación es errónea? | Se detecta por contradicción interna: el mismo `iid` no puede estar en dos lugares a la vez ni en dos episodios solapados. Se ejecuta `split`, las estadísticas vuelven al prior y las creencias que dependían de esa identidad se marcan para reverificación. Si el error se descubre tarde, `n_splits` lo registra. |

**Fusión.** Cuando dos `iid` resultan ser la misma persona: se suman los contadores Beta, se añaden **dos pseudo-fallos** como penalización por la incertidumbre acumulada, se reapuntan las creencias afectadas a la instancia superviviente y se registra `n_merges`. Fusionar no es gratis: un `trust` alto construido sobre una fusión equivocada tiene que poder degradarse.

**Tasa de error, y su umbral de aceptación (F4-15).** El evaluador conoce la identidad real (capa 4 de `VIRTUAL_WORLD` §4) y calcula dos tasas separadas, porque fallan en direcciones distintas:

| Tasa | Definición | Umbral de aceptación | Qué pasa si se supera |
|---|---|---|---|
| `false_merge_rate` | asociaciones que unen dos identidades reales / asociaciones | **≤ 0,05** | el `trust` por persona queda contaminado; E8 y la parte social de E5 **no son interpretables** |
| `false_split_rate` | asociaciones que separan una identidad real / asociaciones | **≤ 0,10** | la retención por participante se subdivide; E2 y E8 **no son interpretables** en sus preguntas de participante |

Son **métricas de evaluación**, no señales en línea: el agente no las recibe. Se reportan en E5 y E8 junto a la retención, y si alguna supera su umbral el resultado de esas tareas se declara **no interpretable** en lugar de reportarse con un asterisco. Los umbrales son decisiones de diseño, no constantes medidas: se congelan antes de la campaña.

**Limitación declarada.** El MVP no tiene rasgos biométricos ni voz: dos personajes con la misma geometría, el mismo color y la misma rutina son indistinguibles para el agente, y eso se reporta como tal en lugar de fingir que se resuelve. Tampoco hay memoria de «quién dijo qué» más allá de la ventana de deduplicación.

**Pruebas de identidad que la campaña debe incluir (F4-15).** Sin ellas, `id_error_rate` se mide solo en el caso fácil:

| Prueba | Construcción | Qué mide |
|---|---|---|
| I-1 NPC parecidos | dos NPC con la misma geometría y color, distinta trayectoria y distinto horario | separación por `C` y `F`, no por apariencia |
| I-2 objetos duplicados | dos copias del mismo tipo en la misma habitación, a 1 tile | ambigüedad declarada; el agente debe abstenerse, no acertar por azar |
| I-3 reaparición entre episodios | un objeto sale de FOV durante ≥ 30 s virtuales y reaparece en otro lugar | recuperación por `fingerprint` + lugar + tiempo, sin `ref` |
| I-4 cambio de apariencia | el mismo objeto con la luz cambiada (amanecer vs. noche) | robustez de `A` a la iluminación |
| I-5 fusión inducida | dos `iid` distintos que resultan ser el mismo NPC tras un cambio de escena | `false_merge_rate` y recuperación con `n_merges` |

**Cuándo la identidad invalida un experimento.** Si `false_merge_rate > 0,05` o `false_split_rate > 0,10`, las conclusiones que dependan de la identidad (fiabilidad por persona en E8, retención por participante en E2/E5) se declaran no interpretables; el resto de E5 —`S` global, CPU, RSS, almacenamiento— sigue siendo válido, porque no usa `iid` para puntuar.

#### 2.3.4 Objetos

| Pregunta | Respuesta del MVP |
|---|---|
| ¿Cómo recuerda una instancia que desaparece y vuelve? | `instances(status='MISSING', last_seen_t, last_seen_place_ref, last_seen_pose, fingerprint)`. Al reaparecer, se aplica la misma puerta `match_conf`; si supera `θ_match`, se recupera la instancia y su historia. |
| ¿Cómo diferencia dos objetos visualmente idénticos? | Por posición y contexto: si dos copias están en lugares distintos, la continuidad las separa. Si están en el mismo lugar y son indistinguibles, la asociación es ambigua por construcción. |
| ¿Cómo representa la incertidumbre de la reidentificación? | `match_conf` en la instancia; en las creencias derivadas, procedencia `INF` con `κ = 0,2` mientras la instancia esté `ID_UNCERTAIN`, nunca `OBS`. |
| ¿Cómo recupera recuerdos cuando los `ref` han cambiado? | La recuperación no usa `ref`: usa `(fingerprint, place_ref, ventana temporal, participantes)`. Los episodios guardan el `fingerprint` junto a la observación, de modo que un `ref` caducado no rompe ninguna consulta. |

**Ambigüedad no resuelta.** Con dos candidatos indistinguibles el agente mantiene un conjunto, no una instancia: las creencias sobre «cuál de los dos» se registran como `HYP` y no sostienen acciones irreversibles. Puede reducir la ambigüedad con `look_at` (más detalle) o `take` (propiedad), que son acciones observables y no etiquetas. Si aun así no la resuelve, la batería no le exige distinguir: T2 pregunta por el objeto-clase («¿dónde estaba la taza cuando…?»), no por la copia número dos.

---

## 3. Memoria

### 3.1 Niveles en el MVP

| Nivel | Retención | Contenido | Salida |
|---|---|---|---|
| Trabajo (M1) | 10–60 s | ≤ 7 entidades + ≤ 3 creencias | decaimiento |
| Episódica (M2) | años (con residencia variable) | episodios append-only | índice + FTS5 |
| Semántica (M3) | años | creencias con procedencia | consulta |
| Habilidades (M4) | años | 8 programas con precondiciones | invocación |
| Social (M5) | — | **no existe como nivel en el MVP**: un escalar Beta por agente dentro de `agents` | consulta |

**Por qué tres y no seis:** los niveles «sensorial» y «social» de la v0.1 no tenían contenido propio en el MVP; el sensorial es un buffer del adaptador y lo social es una tabla de dos columnas. Añadir niveles sin contenido separable solo complica el esquema.

### 3.2 Ciclo de vida del episodio (resuelve AUD-13)

Estados, en orden, sin retorno salvo `ARCHIVED → GIST` por relectura:

| Estado | Qué se guarda | Qué se pierde | Disparador |
|---|---|---|---|
| `RAW` | cabecera + eventos completos | nada | creación |
| `GIST` | eventos con payload comprimido (`payload_z`) + resumen | bytes, no contenido | consolidación |
| `SCHEMA_REF` | referencia al esquema que lo explica + gist | nada más | esquema con soporte ≥ 5 |
| `ARCHIVED` | payload movido a fichero frío | acceso rápido | saliencia < θ y sin acceso en `T` |
| `PURGED` | hash + agregados por tipo de evento | payload y filas de evento | política de retención |

Invariantes:

- **El contenido de la fila de `episodes` nunca se reescribe.** Solo cambian columnas de residencia y punteros (`state`, `archive_ref`, `gist`, `schema_id`), y cada cambio deja su fila en `episode_lifecycle`. `content_hash` y `created_at` son inmutables. La formulación anterior («la fila nunca se reescribe») era incompatible con tener `state` en la tabla; esta separa contenido de residencia sin ambigüedad.
- `content_hash` se calcula al crear y se conserva en todos los estados: se puede auditar qué se perdió.
- `PURGED` no borra la creencia `OBS` que el episodio sostenía; borra el detalle.
- Cada transición registra `at`, `reason`, `content_hash_before`, `content_hash_after` y, cuando hay fichero, `archive_sha256`. Nunca se comparan hashes de representaciones distintas (§3.2.1).

Así, «inmutable» se refiere al contenido original y «olvido» a la residencia. No hay contradicción.

### 3.2.1 Esquema físico: dónde está el payload

La versión anterior no decía dónde vive el contenido ni cómo se mueve, de modo que «append-only» y «purga» podían implementarse de forma incompatible. **Corregido (R-09).** El payload tiene **una sola sede a la vez**; nunca hay copia en `events` y en el archivo frío simultáneamente.

```
episodes(id, t0, t1, place_ref, participants, valence, salience,
         gist, schema_id, content_hash, state, archive_ref, archive_sha256,
         purge_hash, bytes_hot, bytes_cold, hash_verifiable, event_counts,
         created_at)
events(id, episode_id, t, kind, payload, payload_z, payload_sha256, surprise,
       detail_level)
episode_lifecycle(episode_id, from_state, to_state, at, reason,
                  content_hash_before, content_hash_after, archive_sha256,
                  bytes_moved, actor)
belief_sources(belief_id, kind, ref, source_lost)
archive_manifest(archive_ref, path, bytes, sha256, created_at, verified_at)
```

| Estado | Dónde está el payload | `events` | Archivo frío | Bytes calientes liberados | Recuperable | `hash_verifiable` |
|---|---|---|---|---|---|---|
| `RAW` | `events.payload` (TEXT) | texto original | no | 0 | sí | 1: `content_hash` recomputable |
| `GIST` | `events.payload_z` (BLOB zstd) | original comprimido + `payload_sha256` | no | 60–75 % del payload [EST], medido | sí | 1: descomprimir y recomputar |
| `SCHEMA_REF` | `events.payload_z` | igual que `GIST` | no | 0 adicional | sí | 1 |
| `ARCHIVED` | `<archive_ref>.jsonl.zst` | metadatos + `payload_sha256`; `payload` y `payload_z` = `NULL` | sí, con `archive_sha256` | **todos** los del payload, en el paso (d) | sí, restaurando | 1: `restore_hash = content_hash` |
| `PURGED` | **ninguno** | **filas borradas**; solo agregados en `episodes.event_counts` | borrado, tras registrar `purge_hash` | filas de evento (≈ 1,2–1,6 kB) + resto del payload | **no** | 0 |

**Los tres hashes, y qué se compara con qué (F3-11).**

| Hash | Se calcula sobre | Cuándo | Se compara con |
|---|---|---|---|
| `content_hash` | serialización canónica del episodio lógico (JSONL, claves ordenadas, UTF-8, LF) | al crear (`RAW`) | consigo mismo, recomputado tras descomprimir o restaurar |
| `payload_sha256` | texto original de **cada** evento | al crear | con el payload restaurado de ese evento |
| `archive_sha256` | **bytes del fichero comprimido** (contenedor zstd) | al archivar | con el fichero leído del disco |
| `restore_hash` | serialización canónica del episodio **restaurado** | al leer de frío | **solo** con `content_hash` |

Comparar `archive_sha256` con `content_hash` está prohibido: son representaciones distintas del mismo contenido y nunca coinciden. La versión anterior escribía `hash_after = sha256` del fichero junto a `hash_before = content_hash`, lo que sugería una comparación imposible.

**Transiciones (cada una en una transacción, con fila en `episode_lifecycle`):**

0. **Antes de crear las tablas:** `PRAGMA auto_vacuum = INCREMENTAL` (F4-12). Es la única forma de que el espacio liberado se pueda devolver al sistema de archivos; cambiarlo después exige `VACUUM` completo. Si el propietario decide no cambiar el valor por defecto, se declara que el espacio queda **reutilizable y no devuelto**, y los techos se expresan sobre `page_count × page_size`.
1. `RAW → GIST`: se escribe `gist`, se comprime cada `payload` a `payload_z` (zstd nivel 3), se conserva `payload_sha256` y se marca `detail_level='gist'`. **Aquí sí se liberan bytes lógicos**: el `UPDATE` sustituye el TEXT por el BLOB. El ahorro se mide con cuatro cifras y no con una: bytes vivos del contenido, `page_count`, `freelist_count` y tamaño del archivo; después se ejecuta `PRAGMA incremental_vacuum` en la ventana de mantenimiento. Antes la transición creaba un resumen y dejaba el payload intacto: no reducía nada y se llamaba compactación sin serlo. Y decir «libera bytes» mirando solo `page_count` tampoco era prueba de que el archivo menguara: con `auto_vacuum = NONE` las páginas liberadas se reutilizan y el archivo no baja.
2. `GIST → SCHEMA_REF`: se rellena `schema_id`; no se toca `events` ni se liberan bytes.
3. `SCHEMA_REF → ARCHIVED`: (a) serializar el episodio completo y escribir el fichero frío; (b) `fsync` y `archive_sha256`; (c) insertar en `archive_manifest` y en `episodes.archive_sha256`; (d) **solo entonces** `UPDATE events SET payload_z = NULL WHERE episode_id = ?`; (e) fila de ciclo de vida con `content_hash_before`, `content_hash_after` (igual, porque el contenido no cambia) y `archive_sha256`. El orden importa: si el proceso cae antes de (d), el payload está duplicado y se detecta; si cayera después de (d) sin (c), el payload se habría perdido y la auditoría lo marcaría como pérdida inesperada. Nunca se hace (d) antes de (c).
4. `ARCHIVED → GIST` (relectura): se restaura `payload_z` desde el fichero, se calcula `restore_hash` y **se compara con `content_hash`**; solo si coincide se elimina la entrada de `archive_manifest`. Vuelve a haber una sola sede.
5. `ARCHIVED → PURGED`: se verifica el fichero (`archive_sha256`), se registra `purge_hash = content_hash`, se borra el fichero y su fila de manifiesto, y **se borran las filas de `events`**, dejando en `episodes.event_counts` el número de eventos por `kind`. La versión anterior solo ponía `payload = NULL` y conservaba seis filas por episodio con `id`, `episode_id`, `t`, `kind`, `payload_sha256` y `surprise`: unos 0,9 kB de una huella de 2 kB, de modo que «purgar» liberaba menos de la mitad y la estimación del archivo frío no contaba esas filas.

**Qué queda tras purgar, contado.** Por episodio purgado sobreviven: cabecera 250–400 B + `event_counts` ≈ 120 B + `content_hash`/`purge_hash` 64 B ≈ **0,4–0,6 kB** (se adopta 0,5 kB [EST]), frente a los ~2 kB originales. La purga libera ≈ 75 %, no el 100 %. A 50 h (2.500 episodios) el residuo máximo sería 1,25 MB si se purgara todo.

**¿Son compatibles 120 MB calientes a 50 h y 1 GB fríos a 100 h?**

| Magnitud | Proyección [EST] | Límite declarado | Factor |
|---|---:|---:|---:|
| `nemo.db` a 50 h (2.500 episodios × 2 kB + índices) | ≈ 7 MB | 120 MB | 17× |
| `nemo.db` a 100 h (5.000 episodios × 2 kB + índices) | ≈ 14 MB | — (el techo de 120 MB es a 50 h) | — |
| Archivo frío a 100 h (5.000 × ≈1,2 kB comprimido) | ≈ 6 MB | 1 GB | 170× |

Sí son compatibles, pero **solo como techos de seguridad**, no como proyecciones: con estos tamaños por episodio no hay ninguna transición que se acerque a ellos, y presentarlos como «el almacenamiento esperado» era un error de dos órdenes de magnitud. Para que sean operativos se añade un **disparador**: si el tamaño caliente supera **2× la proyección** (14 MB a 50 h, comprobado cada checkpoint), se fuerza `GIST → SCHEMA_REF → ARCHIVED` sobre los episodios de menor saliencia y se registra el incidente si no baja. Superar el techo de 120 MB es siempre un defecto (duplicación de eventos, índice mal definido, payload en dos sedes), no crecimiento normal.

**Procedencia después de la purga.** `belief_sources` guarda `ref` como `episode:<id>` o `archive:<ref>`. Si la fuente fue purgada, se marca `source_lost = 1`, la creencia conserva su `conf` pero queda **congelada** para acciones irreversibles hasta que otra `OBS` la sostenga. La creencia nunca queda sin referencia: si no hay fuente, se marca como `INF` sin soporte y su confianza se reduce a la prior.

**Olvido deliberado vs. pérdida accidental.** `episode_lifecycle.reason` pertenece a un conjunto cerrado: `policy_retention`, `schema_promotion`, `archive`, `purge`, `corruption_recovery`. Un fichero ausente con estado `ARCHIVED` es `LOSS_UNEXPECTED` y se registra como incidente; un fichero ausente con estado `PURGED` es olvido deliberado. `PRAGMA integrity_check` y la verificación de manifiesto al inicio distinguen ambos casos. E5 reporta cuántos episodios perdieron payload por política y cuántos por incidente; solo los primeros cuentan como olvido del sistema.

**Qué detalle es aceptable perder.** Se pierde: el texto literal de eventos triviales, las posiciones exactas de instancias ya no relevantes y la hora exacta de episodios de baja saliencia. No se pierde: la creencia, sus fuentes, los agregados (frecuencia, lugar, participantes), las estadísticas de habilidad ni el hash. Los experimentos de retención (E2, E5) miden la batería **antes y después de una compactación**, de modo que una caída de capacidad atribuible al olvido se detecta en la misma ejecución.

### 3.3 Recuperación

Sin embeddings en el MVP:

`R(m|q) = 1,0·sim_norm(q,m) + 0,3·exp(−Δt/τ) + 0,5·importancia(m) − 0,1·penalización_residencia(m)`

- `sim_norm`: BM25 de FTS5 normalizado por rango a [0,1] sobre los candidatos (no comparable entre consultas).
- `importancia = saliencia · log(1 + apoyos − refutaciones)`.
- `penalización_residencia`: 0 en `GIST`, 0,5 en `ARCHIVED`.

Dos etapas: (1) filtro por índice SQL (`place_ref`, `t0`, participantes); (2) re-ranking sobre ≤ 50 candidatos. Nunca se recorre la tabla completa.

Consultas dominantes:

1. «¿Qué pasó aquí / con quién?» → `episodes` por lugar y participantes, ventana temporal.
2. «¿Qué sé de X?» → `beliefs` por sujeto, ordenadas por confianza.

Una consulta nueva que no se exprese así exige discusión antes de añadir índice.

Coste proyectado [EST]: consulta indexada p50 1 ms, p95 10 ms a 50.000 episodios; se mide en E9. Proyección completa en `RESOURCE_BUDGET.md` §5.

### 3.4 Consolidación

Se ejecuta al dormir (noche virtual) o cuando la deuda supera `D_max` episodios. Opera sobre eventos estructurados; **no renderiza**.

| Fase | Operación | Presupuesto |
|---|---|---|
| S1 | Replay priorizado → actualizar P1 | 60 % |
| S2 | Minar co-ocurrencias → candidatos a esquema | 15 % |
| S3 | Resolver contradicciones con evidencia acumulada | 10 % |
| S4 | Contrafactuales en P1 (solo referencia) | 10 % |
| S5 | Poda de habilidades deprecadas | 5 % |

Replay priorizado: `p(m) ∝ sorpresa^a · recencia^b · necesidad^c`, con `a=1, b=1, c=1,5` **[EST]**, ablación en E11.

Esquema por MDL: se promueve un patrón si

`ΔL = L(D | M) − L(D | M + concepto) > τ`, `τ = 0,05·L(D|M)` **[EST]**

y el patrón tiene soporte ≥ 5 y confianza ≥ 0,7. Frecuencia sin compresión no crea concepto.

**Detección de explotación del modelo:** antes de aceptar una conclusión de sueño, la predicción usada debe tener error reciente en el percentil < 90 sobre validación. Si no, se marca `HYP-DÉBIL` y no influye en la política (lección de SRC-0002).

---

## 4. Curiosidad (C2)

### 4.1 Definiciones (resuelve AUD-16)

Celdas `z = (tipo_inducido, acción, lugar)`. `tipo_inducido` es un clúster de perceptos, no una etiqueta del mundo.

- `e_z(t)`: **pérdida media** (entropía cruzada en nats) del predictor en la celda `z` durante la ventana `t`. Es error, no acierto. Se calcula **solo con episodios reservados que no entrenaron al predictor** (§4.1.1).
- `LP(z) = (1/w)·Σ_{j=1..w} e_z(t−j) − e_z(t)`, con `w = 10` visitas **[EST]**. `LP > 0` ⇒ el error bajó ⇒ hubo aprendizaje. Solo se acepta si el signo se repite en **dos ventanas consecutivas**; una mejora aislada no genera propuesta.
- `LP_rel = LP / max(e_z(t), ε)`, para que celdas con error grande no dominen.
- Contracción por muestra: `LP̂ = (n_z / (n_z + κ))·LP_rel`, `κ = 5`, para no perseguir mejoras de una sola visita.
- `VoI(z) = rel(z) · max(0, LP̂) / (c_exp(z) + c₀) + η·1[z nunca visitada]`, `η = 0,1` **[EST]**.

**Definiciones que faltaban (R-08):**

| Símbolo | Definición operativa |
|---|---|
| `c₀` | Coste fijo de **preparar** una comprobación antes de moverse: selección de la acción, validación de precondiciones y escritura de la propuesta. Se calibra como la mediana del coste de un `wait` instrumentado; valor inicial **0,2 ms** [EST], medido en E9. No es un parámetro libre. |
| `c_exp(z)` | Coste estimado de la acción de comprobación, incluido desplazamiento, del mismo estimador `ĉ` de C1. |
| `rel(z)` | `0,5·prox_objetivo + 0,3·importancia_social + 0,2·conflicto_abierto`, **cada término normalizado a [0,1]** y `rel ∈ [0,1]`. `prox_objetivo = 1 − d/d_max`; `importancia_social = 1` si el sujeto es un NPC con `trust` incierto, `0` si no; `conflicto_abierto = 1` si la celda toca una creencia `DISPUTED`. Los tres pesos se pre-registran y se reporta su sensibilidad. |
| `n_z` | Número de visitas **independientes** a la celda (una por episodio; visitas dentro del mismo episodio no cuentan). |

### 4.1.1 Error por celda sin contaminación del entrenamiento

Tres reglas, sin las cuales la curiosidad se premia a sí misma:

1. **Separación de datos.** El predictor se entrena con episodios `id ≤ t_train`. `e_z(t)` se calcula sobre una **reserva temporal**: episodios con `id > t_train` que no se usaron en la actualización vigente. El error de entrenamiento nunca alimenta `LP`.
2. **Ventana, no última observación.** `e_z` es la media de la ventana de `w = 10` visitas reservadas, con contracción `ê_z = (n_z·e_z + κ·e_global)/(n_z + κ)`, `κ = 5`. Una celda cuya última visita fue fácil no baja su `e_z`.
3. **Pocas muestras.** Con `n_z < 3` no hay `LP` (no hay tendencia) y solo se aplica el bono de exploración `η`. Con `3 ≤ n_z ≤ 10` la contracción domina y `VoI` es pequeño por construcción. Se declara en el informe cuántas celdas están en cada régimen.

### 4.2 Incertidumbre en el MVP: qué se afirma y qué no (resuelve AUD-15 y R-08)

El MVP tiene **un** predictor y cuantiles empíricos del residuo. No hay ensemble, ni perturbaciones de modelo, ni divisiones de datos que permitan separar epistémico de aleatorio con garantías. La versión anterior describía esa separación como si existiera. **Corregido:**

| Afirmación | Estado en el MVP |
|---|---|
| `q90` del residuo absoluto por clase de evento es un **intervalo predictivo** | sí; se reporta como intervalo, sin nombre epistémico |
| `q90` **no** es incertidumbre epistémica | cierto: mezcla error reducible e irreducible; llamarlo epistémico sería un error de interpretación |
| El error **decrece** con `n_z` en celdas aprendibles | se prueba con pendiente: `e_z(n) = a + b·n^(−c)`; si `c` no es > 0 con `n_z ≥ 20`, la celda se marca `SATURADA`/aleatoria y se excluye `T = 30` días virtuales |
| Descomposición epistémico/aleatorio | **no se hace en el MVP.** Se difiere a F1, donde la ablación E11 (1 vs. 4 miembros, y repeticiones idénticas) permite estimar la parte que decrece con datos y la que no |

Consecuencia declarada: la curiosidad del MVP se apoya en **progreso de aprendizaje medido sobre datos reservados**, no en una descomposición de incertidumbre. Es una afirmación más débil y defendible; la separación de incertidumbres se retira como mecanismo del MVP y queda como pregunta de F1.

### 4.3 Control del estímulo impredecible

El «televisor ruidoso» no se resuelve con un ensemble. Se controla con tres reglas:

1. Solo se persigue `LP > 0` con contracción; el ruido produce `LP ≈ 0` en media.
2. Si la varianza entre repeticiones idénticas no baja, la celda es aleatoria (arriba).
3. Techo de intentos: `n_z ≤ 50` por celda; al llegar, se marca `SATURADA`.

Se prueba en E3 con un estímulo de ruido puro. Si C2 lo persigue, H3b se rechaza.

### 4.4 Selección

Muestreo proporcional a `VoI` entre las 10 mejores celdas, para no ser puramente codicioso. Filtros previos: descartar acciones irreversibles, socialmente costosas (`trust < 0,3`) e inalcanzables.

La propuesta entra como operación `EXPERIMENT` en la cola de C1. **La curiosidad compite por presupuesto con comer y hablar.** Si nunca se financia, es un resultado (E3), no un bug.

### 4.5 Preguntas

`ASK` con plantilla y hueco (`¿qué es <objeto>?`, `¿dónde está <persona>?`, `¿por qué <evento>?`). Se elige la pregunta con mayor reducción esperada de entropía sobre una creencia `DISPUTED` o de baja confianza, dirigida al agente con mayor `trust` estimado. Sin generación libre.

---

## 5. Predictor (P1)

Entrada `[e_t(32); a_{t−1}(8)]` = 40 dims; GRU-32; salidas: 16 clases de evento, valencia (symlog) y Δposición (2).

Pérdida: `L = CE + 0,5·MSE(symlog(v)) + 0,1·MSE(Δp)`.

Entrenamiento: lote de 64 transiciones cada 200 ciclos, Adam `lr = 1e-3`, recorte de gradiente 1,0, 30 % replay priorizado, 1 época por lote. Coste [EST] 1–3 s por lote en CPU.

**Cuándo y cómo se contabiliza (F3-13).** El lote se ejecuta en la ventana de mantenimiento de `ARCHITECTURE` §5.3: entre ciclos, con la cola vacía o en frontera de episodio, nunca dentro de `B_cpu` ni de `B_wall`. Eso no lo hace gratis: 1–3 s por lote sobre 200 ciclos son **5–15 ms por ciclo amortizados** (12–37 % del presupuesto medio de 40 ms). La métrica de eficiencia es el coste **amortizado** por decisión, que incluye entrenamiento y consolidación; la CPU de ciclo se reporta aparte y nunca se usa sola para afirmar eficiencia. Si la ventana no cabe en el tiempo real disponible, la frecuencia de entrenamiento baja y se registra `train_deferred`; no se recorta la cognición para entrenar.

Incertidumbre: cuantiles empíricos del residuo absoluto por clase de evento, `q50` y `q90`, actualizados por ventana **sobre la reserva temporal de §4.1.1**. **No se afirma** que sean epistémicos; el MVP no descompone la incertidumbre (§4.2).

Recuento de este módulo: entrada 40, GRU-32 = 7.104; cabezas 528 + 33 + 66 = 627; **predictor = 7.731**. Con el encoder (2.768) el total neuronal del MVP es **10.499**. No hay autoencoder de novedad en el MVP.

Sin `h_{t−1}` en la entrada: el estado circula por la conexión recurrente. Esto elimina 64 dimensiones duplicadas y 12.288 parámetros por miembro [CALC] (`3·64·64`), un 39 % del predictor.

---

## 6. Habilidades (M4)

Tabla, no DSL, en el MVP:

```
skill = (id, nombre, pre[], post[], params[], stats{usos, éxitos, suma_utilidad}, origen, frozen)
```

Estimación Beta: `p̂ = (éxitos + 1)/(usos + 2)`, `U(s) = p̂·V_resultado − c_medio`.
Una habilidad con `U < 0` durante 10 usos se marca `DEPRECADA` y sale de la generación de opciones; no se borra.

**Lo que el MVP no evalúa:** composicionalidad, anidamiento ni aprendizaje de programas. Eso requiere el DSL y queda fuera.

---

## 7. Crecimiento modular (C4) — fuera del MVP

Criterio pre-registrado, sin conversión de unidades:

| Condición | Umbral | Cómo se mide |
|---|---|---|
| Mejora mínima | `Δ ≥ 5` puntos en la tarea objetivo | evaluación independiente, n ≥ 30 ventanas |
| Significancia | IC bootstrap 95 % con límite inferior > 0 | 10.000 remuestreos |
| Coste de inferencia | ≤ 10 % del presupuesto de ciclo | p95 antes/después |
| Coste de memoria | ≤ 64 MB de RSS | medición |
| Techo | `módulos < 12` | contador |
| No reemplazable | la mejora no se reproduce con memoria/replay/entrenamiento extra | brazo de control obligatorio |

Reversión: tras dos ventanas, si la contribución marginal < 0, se desactiva y se registra. La decisión se expresa como región admisible en el plano (Δcapacidad, Δcoste), no como una resta de magnitudes heterogéneas.

**Por qué está fuera del MVP:** no hay señal antes de ~100 h virtuales; el MVP dura 10 h y E5 llega a 50 h. Incluirlo antes sería medir ruido. El horizonte de H1 es 50 h en E5 y 100 h en la campaña confirmatoria (F5); ver `HYPOTHESIS_MATRIX` §2.

---

## 8. Consolidación, sueño e introspección: qué se difiere

### 8.1 Sueño (C6)

En el MVP: solo replay en línea. El sueño se prueba en E7 sobre una base ya validada. Presupuesto cuando exista: CPU-s por hora virtual (no fracción del tiempo real), con techo declarado.

### 8.2 Introspección (C5)

En el MVP: no se implementa. Los monitores de la v0.1 (estancamiento, repetición, calibración, conflicto, carencia, deriva, sobrecoste) se especifican aquí para que la implementación futura no los reinvente, pero sin señal medible en 10 h no se justifica el componente.

Cuando exista, su repertorio será cerrado: reducir profundidad, aumentar exploración, pedir ayuda, congelar habilidad, subir umbral de confianza, forzar consolidación. Nada más.

### 8.3 ECE

`ECE = Σ_b (|S_b|/n)·|acc(S_b) − conf(S_b)|`, 10 bins. Se reporta con y sin binning alternativo (15 bins) porque ECE depende del binning (SRC-0035).

---

## 9. Arranque a los cinco años

### 9.1 Qué es y qué no

No es un cerebro vacío (no aprendería en el horizonte) ni un adulto disfrazado. Es un repertorio sensoriomotor y social reducido, con vocabulario deliberadamente menor que el humano y sin planificación larga. **No se afirma equivalencia con desarrollo humano.**

### 9.2 Dotación inicial

| Dominio | Contenido | Cantidad | Origen |
|---|---|---:|---|
| Léxico | palabras de objeto, acción, persona, lugar | 150 | tabla curada |
| Tipos inducidos | clases perceptuales del mundo | 10 (MVP) / 48 (referencia) | tabla curada |
| Personas | familia y vecinos | 3 (MVP) / 8 | mundo |
| Habilidades | caminar, mirar, coger, soltar, usar, saludar, preguntar, esperar | 8 (MVP) | tabla |
| Esquema de casa | habitaciones y objetos típicos | 1 | tabla curada |
| Preferencias | dimensiones con valor inicial | 5 | parámetro |
| Creencias de mundo | ninguna | 0 | — |
| Episodios | vacía | 0 | — |

**Justificación:** 150 palabras es una fracción pequeña del vocabulario de un niño de cinco años; el mundo del MVP tiene 10 tipos, no miles; el objetivo es medir adquisición, no lucir vocabulario.

### 9.3 Contrato de honestidad

| Programado (no aprendido) | Aprendido (medible) |
|---|---|
| Cono de visión, audición, locomoción | qué objetos hay y dónde |
| Lista de habilidades motoras | cuándo usarlas y con qué parámetros |
| Homeostasis (energía, hambre, sueño) | preferencias por objetos y personas |
| Envoltura de seguridad | asociaciones palabra-referente |
| Plantillas de pregunta | a quién preguntar y sobre qué |
| Mecanismo de confianza | qué fuentes son fiables |
| Existencia del metabolismo (no su política) | política de gasto |

Cualquier capacidad de la columna derecha debe rastrearse a experiencias. Si no, se reporta como programada.

### 9.4 Orden esperado (cualitativo, no edad)

1. Grounding (0–5 h virtuales) → 2. Rutinas (5–20 h) → 3. Personas (10–30 h) → 4. Preferencias (20–40 h) → 5. Preguntas (30–60 h) → 6. Planificación corta (50–100 h).

Si el orden se invierte o se estanca, se reporta. No se ajusta el mundo para forzar la curva.

---

## 10. Qué se instrumenta

Sí: sorpresa, error por celda, LP, coste por operación, aciertos de predicción, ECE, recuperaciones exitosas, conflictos abiertos, parámetros, CPU, RSS, bytes de base de datos.

No como métrica de éxito: coherencia narrativa, apariencia de comprensión, longitud de respuestas, juicio humano sin rúbrica.

---

## 11. Riesgos internos

| Riesgo | Señal temprana | Mitigación |
|---|---|---|
| El predictor es el cuello de botella | error plano con más datos | features, tamaño, aceptar menor precisión |
| La memoria se llena de ruido | recuperaciones irrelevantes | saliencia, compresión, olvido selectivo |
| El metabolizador aprende a no gastar | CPU baja y capacidad plana | suelo de servicio + métrica de capacidad |
| Crecimiento por ruido | módulos con Δ ≈ 0 | IC + reversión + brazo de control |
| Sobreajuste al mundo | generalización nula | variantes en E5/E12 |
| Antropomorfización | informes «parece que» | métricas automáticas |
