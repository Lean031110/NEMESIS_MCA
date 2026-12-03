# 55 — Resultados de la campaña inicial del laboratorio económico

**Estado:** evidencia experimental. No aprueba parámetros ni sustituye al documento 44.
**Fecha:** 2026-12-03.
**Herramienta:** documento 54, rama `feature/economy-simulation-lab`.
**Semilla principal:** 20261203. Todos los importes están en CUP; los porcentajes de inflación son anualizados salvo donde se indique “arranque”.

## 1. Resumen ejecutivo

1. **La contabilidad aguanta.** 45 pruebas PASS y 36 escenarios de suite sin un solo fallo de conciliación. El libro cuadra por moneda y la conciliación por región × nivel se mantiene.
2. **La restricción que más muerde es la Tesorería.** A 3 y 5 años la caja cae de 5.000.000 a ~4.700 CUP, aparecen quiebras y el Gini sube de 0,23 a 0,38. A 1 año el baseline no tiene hallazgos críticos.
3. **La inflación de largo plazo se estabiliza, pero el arranque es caro.** Baseline: 30,9 % de ajuste inicial y 28,6 % anualizado en una ventana de 120 días; a 1/3/5 años la tendencia posterior es −2,0 %, 4,0 % y 2,5 %.
4. **Los circuitos premium son neutros.** El escenario de fuga CUP-R reproduce exactamente el baseline y solo añade `CUPR_LEAK_BLOCKED`; el multicuenta no altera el CUP.
5. **Los choques combinados rompen varias cosas a la vez.** Crisis combinada: 656,6 % de inflación, 14,9 % de desempleo, 1 quiebra, brecha de Tesorería y escasez de alimentos.
6. **La colusión y el acaparamiento son los escenarios más inflacionarios** (8.469 % y 4.629 % anualizados en 90 días). Son señales de estrés, no predicciones.

## 2. Metodología

- Suite de 36 escenarios × 1 semilla × 90 días, 1.000–5.000 hogares según escenario, con contabilidad verificada en cada ejecución.
- Horizontes completos ejecutados aparte con 300 hogares para que 3 y 5 años fueran viables en tiempo: `long-1y` (365 d), `long-3y` (1.095 d), `long-5y` (1.825 d).
- Baseline detallado con 1.000 hogares y 120 días.
- Sensibilidad fiscal con 4 valores de IVA de prueba (0, 500, 1.000 y 1.600 bp).
- Benchmark de 1.000, 10.000 y 100.000 agentes × 5 días.
- Informes reproducibles en `tools/economy-lab/reports/examples/`.

La inflación anualizada se calcula desde el día 30; el “arranque” mide el primer 10 % del horizonte y se reporta por separado para no confundir un ajuste de nivel con una tendencia.

## 3. Baseline (1.000 hogares, 120 días)

| Indicador | Valor |
|---|---|
| Conciliación | correcta |
| Inflación de arranque | 30,94 % |
| Inflación anualizada posterior | 28,57 % |
| M1 final | 3.991.071,91 CUP |
| Tesorería final | 3.719.112,19 CUP |
| Desempleo medio | 3,66 % |
| Gini medio | 0,109 |
| Quiebras | 0 |
| Liquidez bancaria | 142,32 % |
| Hallazgo | `INFLATION_BREAKER` |

El baseline no tiene impuestos: la Tesorería paga salarios públicos, compras y transferencias sin recaudar. Aun así sobrevive 1 año; a 3 y 5 años la caja se agota.

## 4. Horizontes completos (300 hogares)

| Horizonte | Inflación anualizada | M1 final | Tesorería final | Desempleo medio | Gini medio | Quiebras | Hallazgos |
|---|---|---|---|---|---|---|---|
| 1 año | −1,99 % | 4.652.084,90 | 3.546.878,73 | 9,87 % | 0,228 | 0 | ninguno crítico |
| 3 años | 3,99 % | 7.056.407,67 | 4.766,72 | 8,34 % | 0,334 | 5 | `TREASURY_SHORTFALL`, `FIRM_BANKRUPTCY` |
| 5 años | 2,47 % | 6.750.449,82 | 4.626,95 | 6,62 % | 0,381 | 8 | `TREASURY_SHORTFALL`, `FIRM_BANKRUPTCY` |

Lectura: la economía no explota, pero **sin ingresos fiscales el Estado se vacía y la distribución se deteriora**. Es el hallazgo más accionable de la campaña.

## 5. Escenarios seleccionados (90 días, 1.000 hogares salvo indicación)

| Escenario | Inflación anual | Arranque | Tesorería final | Desempleo | Gini | Quiebras | Hallazgos |
|---|---|---|---|---|---|---|---|
| Baseline | 28,57 % | 30,94 % | 3.719.112,19 | 3,66 % | 0,109 | 0 | inflación |
| Apagones regionales | 54,43 % | 31,35 % | 3.676.482,23 | 4,25 % | 0,120 | 2 | inflación, quiebras |
| Crisis combinada | 656,61 % | 29,88 % | 7.612,50 | 14,93 % | 0,230 | 1 | 6 hallazgos |
| Fuga CUP-R → CUP | 28,57 % | 30,94 % | 3.719.112,19 | 3,66 % | 0,109 | 0 | fuga bloqueada |
| Multicuenta | 29,70 % | 30,94 % | 3.718.015,34 | 3,66 % | 0,108 | 0 | bodega y remesa duplicadas bloqueadas |
| Crédito y morosidad | 205,03 % | 30,94 % | 3.692.881,54 | 3,66 % | 0,107 | 0 | inflación |
| Colusión | 8.469,81 % | 57,95 % | 2.570.595,65 | 8,69 % | 0,107 | 16 | inflación, quiebras |
| Acaparamiento | 4.629,74 % | 62,27 % | 2.614.602,40 | 4,31 % | 0,132 | 16 | inflación, quiebras |
| Monopolio regional | 1.112,12 % | 62,80 % | 2.592.279,92 | 2,86 % | 0,120 | 3 | inflación, quiebras |
| Población grande | 308,94 % | 59,13 % | 98.344,79 | 1,42 % | 0,219 | 3 | inflación, Tesorería |

La tabla completa de 36 escenarios está en `reports/examples/comparison.md`; el JSON agregado, en `suite-summary.json`. No se copian aquí las 36 filas para evitar una tabla que se desactualice sin trazabilidad.

### Lo que confirman los escenarios premium

- `cupr-leak` produce **exactamente** el mismo resumen que el baseline más el hallazgo `CUPR_LEAK_BLOCKED` (4 intentos). El ataque se rechaza sin registrar `INVARIANT_FAILURE`.
- `multi-account` no crea CUP nuevo; los cobros duplicados de bodega y remesa se bloquean. La pequeña diferencia de M1 frente al baseline proviene del flujo aleatorio del escenario, no de una fuga.
- `reward-farming` no genera CUP nuevo.

## 6. Sensibilidad fiscal (IVA de prueba, 120 días)

| IVA (bp) | Inflación anual | Arranque | M1 final | Tesorería final | Desempleo | Gini |
|---|---|---|---|---|---|---|
| 0 | 44,29 % | 54,63 % | 4.337.935,95 | 3.812.453,48 | 1,76 % | 0,190 |
| 500 | 46,48 % | 55,37 % | 3.576.808,34 | 5.013.981,25 | 1,77 % | 0,197 |
| 1.000 | 46,49 % | 56,94 % | 3.412.653,18 | 5.745.683,67 | 1,77 % | 0,203 |
| 1.600 | 50,16 % | 58,68 % | 3.200.517,91 | 6.869.936,27 | 1,78 % | 0,214 |

El IVA reduce M1 y mejora la caja, pero **sube precios y Gini**. No hay un valor “correcto”: es una decisión del propietario con evidencia, no una conclusión del laboratorio.

## 7. Rendimiento

| Agentes | Días | Tiempo | µs/agente-día | Entradas de libro | Conciliación |
|---|---|---|---|---|---|
| 1.000 | 5 | 0,32 s | 63,20 | 2.486 | sí |
| 10.000 | 5 | 0,47 s | 9,32 | 2.531 | sí |
| 100.000 | 5 | 2,26 s | 4,52 | 2.469 | sí |

El coste por agente-día baja al crecer la población porque los costes fijos del tick se amortizan. Es una medición de un proceso Node de un solo hilo.

## 8. Hallazgos priorizados

| Prioridad | Hallazgo | Evidencia | Qué decidir |
|---|---|---|---|
| P1 | La Tesorería no se sostiene a 3–5 años sin ingresos | `long-3y`, `long-5y`: caja ~4.700 CUP, 5–8 quiebras | Impuestos, recorte de gasto o transferencias; calibrar con el registro 44 |
| P1 | El arranque de precios cuesta ~31 % | baseline y todos los escenarios | Ajustar precio inicial al coste unitario o aceptar el ajuste como transitorio |
| P2 | La colusión y el acaparamiento desbordan el límite diario de precios | 8.469 % y 4.629 % en 90 días | Topes de margen, competencia o intervención; revisar guardia de 300 bp |
| P2 | Los apagones combinan inflación y quiebras | 54,43 %, 2 quiebras | Capacidad, solar o prioridad de suministro |
| P2 | El Gini sube de 0,23 a 0,38 en 5 años | `long-1y` vs `long-5y` | Política redistributiva o salarios públicos |
| P3 | La banca resiste el baseline pero no el pánico | liquidez 142 %; 4 quiebras en `bank-run` | Reservas, seguro de depósitos o límites de retirada |
| P3 | La cobertura crítica de pruebas es 90 %, no 95 % | informe de cobertura | Aceptar la brecha o ampliar pruebas del motor/libro |

## 9. Lo que NO demuestra esta campaña

- No valida los valores como realistas ni aprobados; son `TEST_ONLY`.
- No prueba jugabilidad, retención, legalidad, licencias ni economía real.
- No mide concurrencia de servidor ni latencia de red.
- No incluye checkpoint serializado; la reproducibilidad es por semilla y configuración.
- La colusión extrema y el acaparamiento son escenarios de rotura, no pronósticos.

## 10. Reproducción

```bash
cd tools/economy-lab
npm install
npx tsc -p tsconfig.json
node --test tests/all.test.ts
node src/cli/main.ts run --scenario baseline --seed 20261203 --days 120 --households 1000 --out reports/examples
node src/cli/main.ts suite --scenarios all --seeds 20261203 --days 90 --out reports/examples
node src/cli/main.ts sensitivity --param market.salesTaxBp --values 0,500,1000,1600 --scenario fiscal-balanced --days 120 --out reports/examples
node src/cli/main.ts benchmark --agents 1000,10000,100000 --days 5 --out reports/examples
```

Cualquier cambio de configuración invalida la línea base dorada y exige regenerar los informes y revisar este documento.
