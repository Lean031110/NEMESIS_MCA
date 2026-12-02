# Protocolo de datos reales para `CR`, `VD`, `ΔS` y `S(0)`

Este documento define cómo se obtendrían, del sistema real, las cantidades que hoy son **supuestos** de
planificación: `SD_CR`, `SD_VD`, `ΔS`, `S(0)`, `ρ_c` y la distribución de `CR`. Su única función es
poder cerrar `REF-DIST-CR` y sustituir supuestos por estimaciones con su incertidumbre.

**Estado de partida, sin adornos:** no existen esos datos. `tools/statistical-audit/` simula el modelo
de planificación y declara sus parámetros como supuestos; `REF-DIST-CR` está **PENDIENTE** y este
protocolo **no** lo cierra. Ninguna tabla de este documento contiene cifras: contiene definiciones,
procedimientos y criterios. Cualquier número que aparezca en un informe futuro debe venir de una campaña
ejecutada con este protocolo, con su `results.json` y su artefacto.

Documento hermano (medición del dispositivo): [`ANDROID_MEASUREMENT_PROTOCOL.md`](ANDROID_MEASUREMENT_PROTOCOL.md).

---

## 1. Definiciones operativas (congeladas antes de medir)

Tomadas de `HYPOTHESIS_MATRIX` §2.1–§2.3; aquí solo se fija **cómo se obtiene cada una**:

| Símbolo | Definición | Cómo se mide |
|---|---|---|
| `S` | `100·(4T₁ + 5T₂ + 4T₃)/13` (MVP) | el banco T1–T3 se ejecuta completo; la fórmula no cambia entre fases |
| `S(0)` | puntuación antes de cualquier experiencia | **cinco evaluaciones** independientes del banco con el repertorio inicial, sin episodios (§3) |
| `S(100)` | puntuación tras 100 h de experiencia | mismo banco, mismo `world_hash`, misma semilla; una evaluación al final de la fase |
| `CR` | `(S(100) − S(0))/S(0)` por semilla | una razón por semilla; `μ_CR = E[CR]` es la media de razones (D-23) |
| `S_B4(100)` | baseline de memoria plana, mismas horas, mismo `world_hash` y semilla | corrida emparejada por semilla, no una media de baselines |
| `VD` | `S(100) − S_B4(100)` | diferencia dentro de la semilla emparejada |
| `ΔS` | `S(100) − S(0) = CR · S(0)` | identidad algebraica, no una medición independiente; se reporta con su IC |

**Unidad de observación independiente:** una **semilla**. No una tarea, no un episodio, no una hora, no
una repetición del banco. Dos evaluaciones de la misma semilla están correlacionadas y no son dos
observaciones; cinco evaluaciones de `S(0)` en la misma semilla miden el **error de medición**, no la
variabilidad entre semillas. Esta distinción es la que hace que `n = 41` signifique 41 semillas.

## 2. Elegibilidad basal (D-26), registrada antes de leer el resultado

1. `S(0)` se mide y se registra **antes** de la experiencia, con las cinco evaluaciones de §3.
2. La condición es `S(0) ≥ 20`. Los casos que no la cumplen se marcan como **no elegibles** en el
   registro, **antes** de que exista ningún `S(100)`.
3. Los no elegibles quedan fuera de la población confirmatoria y **se cuentan**: el informe publica
   `n_intentadas`, `n_elegibles`, `n_excluidas` y la tasa de exclusión con su IC de Wilson.
4. Está prohibido sustituir un caso excluido, repetirlo hasta que cumpla, o elegir la formulación
   (F-A/F-B/F-C) después de ver resultados. La primaria es F-B y no se cambia.
5. `S(0)` no se re-mide después de la experiencia para «corregir» el denominador: sería redefinir la
   observación con el resultado a la vista.

## 3. Cómo se mide `S(0)` cinco veces

El objetivo es separar **variabilidad entre semillas** de **error de medición del banco**.

- Cinco ejecuciones del banco completo (T1, T2, T3) con el repertorio inicial, sin experiencia acumulada,
  sin adaptación entre ellas, en el mismo dispositivo/build y mismo `world_hash`.
- Cada ejecución usa una **semilla de evaluación distinta**, derivada de la semilla de la observación
  (`SeedSequence(seed, spawn_key=(0, k))`, `k = 0..4`), declarada en el registro.
- `S(0)` de la observación es la **media** de las cinco; su error de medición es la **desviación
  estándar entre las cinco dividida por √5** (error de la media), y ambas se publican.
- Si el error de medición de `S(0)` supera el 10 % de `S(0)`, el banco no es suficientemente estable para
  la campaña: se detiene la campaña y se documenta, en lugar de promediar más veces para taparlo.
- Las cinco evaluaciones se guardan crudas (`s0_runs.json`), no solo su media.

## 4. Cómo se mide cada cantidad

**`CR`.** Una razón por semilla: `(S(100) − S(0))/S(0)`. `S(100)` se mide una vez, al final de la fase de
100 h, con el mismo banco y el mismo criterio de «evaluación terminada». El estimando primario es
`μ_CR = E[CR]` (media de razones, D-23); la razón de medias `E[ΔS]/E[S(0)]` se reporta **aparte**, con
Fieller o bootstrap y con la advertencia de intervalo no acotado cuando el denominador no se distingue de
cero. Nunca se presentan como el mismo número.

**`VD`.** `S(100) − S_B4(100)` dentro de la semilla: la corrida B4 usa el mismo `world_hash`, la misma
semilla y las mismas 100 h. `VD` no se calcula contra una media de baselines ni contra una ejecución de
otra semilla, porque entonces la diferencia mezcla memoria con azar.

**`ΔS`.** `S(100) − S(0)`, y su identidad `ΔS = CR · S(0)` se verifica en el registro (tolerancia de
redondeo), no se recalcula por otra vía.

**`ρ_c`.** Correlación entre `CR` y `VD` **entre semillas**, con su IC por bootstrap (BCa, 10 000
remuestreos, semilla declarada). No se calcula sobre pares (tarea, repetición) ni sobre las cinco
evaluaciones de `S(0)`.

**Desviaciones estándar.** `SD_CR` y `SD_VD` son las desviaciones **entre semillas**, con su IC por
bootstrap. `SD_ΔS` se deriva de `SD_CR`, `SD_VD` y `ρ_c` con la identidad de la varianza de una
diferencia, y se comprueba contra la desviación empírica de `ΔS`: si no coinciden dentro del IC, hay un
error en alguna de las tres y se investiga antes de publicar.

## 5. Precisión exigida antes de fijar el tamaño del piloto

El tamaño del piloto se decide **por precisión**, no por significación, y **antes** de ver ningún
resultado de la campaña confirmatoria:

- IC del 95 % para `SD_CR` con semiancho ≤ 20 % del valor estimado.
- IC del 95 % para `SD_VD` con semiancho ≤ 20 %.
- IC del 95 % para `ρ_c` con semiancho ≤ 0,20.
- IC del 95 % para la tasa de exclusión por `S(0) < 20` con semiancho ≤ 0,10.

Procedimiento, escrito antes de empezar: (a) se estima la dispersión con un piloto inicial de 10
semillas; (b) se calculan los `n` que cumplen los cuatro criterios con la fórmula de un IC de una
desviación estándar y de una proporción; (c) se toma el máximo; (d) **ese** `n` se declara y se registra
como tamaño del piloto. Si el piloto revela una dispersión mucho mayor que el supuesto de planificación,
se aumenta `n` **por la regla de precisión** y se dice; no se cambia el umbral de la hipótesis.

`n = 41` sigue siendo la **referencia de diseño** de la campaña confirmatoria (D-26): el piloto no la
sustituye, la informa. Sus potencias son del modelo de planificación y no se presentan como potencia
real.

## 6. Si `CR` no es normal

El modelo `normal_ratio` (D-25) es el modelo **de planificación**; no es una afirmación sobre el sistema
real. La decisión se toma con diagnósticos, no con un p-valor aislado ni con una impresión visual:

1. **Diagnósticos gráficos**: QQ normal y QQ de la t con colas ajustadas, histograma con densidad
   superpuesta, y gráfico de `CR` frente a `S(0)` (la razón tiene cola de `1/S(0)`).
2. **Pruebas**: Shapiro-Wilk (n ≤ 5000) y Anderson-Darling, con la corrección de Lilliefors cuando los
   parámetros se estiman de la muestra. Se reportan las dos, con su p-valor y su tamaño de efecto.
3. **Colas**: proporción de observaciones más allá de 2 y 3 desviaciones, y comparación con la
   esperanza normal; la cola de una razón puede ser el fenómeno, no un valor atípico.
4. **Sensibilidad**: se repite el análisis primario con (a) t de Student, (b) bootstrap BCa de la media
   de razones, (c) estimador robusto (media recortada al 10 %, con IC bootstrap) y (d) log-transformación
   si `CR` es positivo. Si las conclusiones difieren entre métodos, se publica la discrepancia y **no** se
   elige el método que rechaza.
5. **Decisión declarada por adelantado**: el método primario es la t sobre `CR_i − 0,30`; los demás son
   sensibilidad. Si la normalidad es insostenible, la conclusión primaria se reporta como «no
   concluyente bajo el método declarado» junto con la sensibilidad, no como un rechazo robusto
   improvisado después de ver los datos.

## 7. Registro y exclusiones

Cada campaña produce un directorio versionado con:

```
measurements/real/<campana>/
  protocol.json     # versión de este protocolo, decisiones D-26/D-23/D-25 citadas, fecha
  seeds.json        # semillas declaradas, antes de ejecutar
  s0_runs.json      # las cinco evaluaciones de S(0) por semilla, crudas
  runs.json         # S(100), S_B4(100), world_hash, horas, dispositivo
  exclusions.json   # semillas no elegibles o rechazadas, con la razón y el momento
  analysis.json     # estimandos, IC, diagnósticos, sensibilidad
  SUMMARY.md        # generado desde analysis.json
```

Reglas del registro: la semilla se registra antes de ejecutar; una exclusión se registra con su razón y
su momento (antes o después de leer `S(100)`); una corrida fallida se conserva; el `analysis.json` se
genera con código versionado, no a mano.

## 8. Criterios de aceptación para cerrar `REF-DIST-CR`

`REF-DIST-CR` solo pasa a superado cuando **todo** lo siguiente es cierto y verificable:

1. Existe una campaña con `n` decidido por §5, registrada antes de ver `S(100)`.
2. `CR` se estimó por semilla y su distribución se evaluó con §6, publicando diagnósticos y pruebas.
3. Se reportan `SD_CR`, `SD_VD`, `ρ_c` y la tasa de exclusión **con sus IC**, derivados de los datos.
4. El análisis es reproducible por un tercero desde los artefactos, con la misma conclusión.
5. El informe distingue explícitamente entre «supuesto de planificación» y «estimación medida».

Mientras falte cualquiera de los cinco, `REF-DIST-CR` sigue **PENDIENTE** y los cuatro parámetros siguen
siendo supuestos. Un workflow verde no cambia ese estado.

## 9. Lo que este protocolo no hace

No ejecuta la campaña, no genera cifras y no convierte el modelo de planificación en una medición. No
autoriza a publicar potencia real, tamaño de efecto real ni normalidad de `CR`. Y no sustituye a la
decisión del propietario sobre si la campaña se ejecuta: fija cómo se haría para que el resultado, si
existe, sea interpretable.
