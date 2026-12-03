# Escenario: Crédito y morosidad

**ID:** `credit-default` · **Semilla:** 20261203 · **Horizonte:** 120 días · **Hogares:** 1000

Préstamos experimentales a empresas con tasa alta y choque de ingresos.

> Todos los valores monetarios son ficticios y los parámetros son TEST_ONLY. Este informe no afirma que la economía real de Cuba funcione así ni que el juego esté balanceado.

## 1. Resultado general

| Indicador | Valor |
|---|---|
| Conciliación contable | CUADRA |
| Tiempo de ejecución | 2.75 s |
| Índice de precios final | 1.745 (base 1,000) |
| Inflación de arranque (primer 10 %) | 30.94 % |
| Inflación anualizada tras arranque | 205.03 % |
| M1 inicial → final | 4.933.185,30 CUP → 3.641.839,45 CUP |
| Crecimiento anualizado de M1 | -60.27 % |
| CUP emitido neto | 31.675.000,00 CUP |
| Fuentes / sumideros | +31.675.000,00 CUP / −0,00 CUP |
| Desempleo medio / máximo | 3.66 % / 4.00 % |
| Ingreso mediano medio | 105,57 CUP |
| Gini medio / final | 0.107 / 0.168 |
| Unidades de comida no cubiertas | 33420 |
| Cobertura mínima de alimentos | 3.29 días |
| Cobertura eléctrica mínima | 100.00 % |
| Empresas activas | 80 de 80 (0 quiebras) |
| Tesorería inicial → final | 5.000.000,00 CUP → 3.692.881,54 CUP |
| Cobertura de nómina pública | 273 días |
| Recaudación / nómina pública / compras | 0,00 CUP / 1.618.800,00 CUP / 1.199.778,46 CUP |
| Remesas pagadas / presupuesto restante | 863.682,00 CUP / 19.136.318,00 CUP |
| Depósitos / liquidez / mora del banco | 3.377.872,21 CUP / 137.00 % / 0.00 % |
| CUP-R convertido / gastado | 32.110,00 CUP-R / 16.055,00 CUP-R |
| Ventaja CUP de hogares premium | n/d |

## 2. Hallazgos

| Severidad | Código | Mensaje | Evidencia |
|---|---|---|---|
| critical | INFLATION_BREAKER | La inflación anualizada supera el límite del BCN. | 20503 bp/año |

## 3. Serie mensual

| Día | Precio alimento | IPC | M1 | Tesorería | Desempleo | Gini | Cobertura |
|---|---|---|---|---|---|---|---|
| 0 | 2,88 CUP | 1.015 | 4.933.185,30 CUP | 4.991.001,20 CUP | 4.00 % | 0.011 | 5.56 d |
| 30 | 3,82 CUP | 1.329 | 4.308.204,48 CUP | 4.692.588,21 CUP | 3.90 % | 0.076 | 7.03 d |
| 60 | 3,85 CUP | 1.347 | 4.053.925,84 CUP | 4.365.887,93 CUP | 3.61 % | 0.113 | 9.89 d |
| 90 | 5,56 CUP | 1.702 | 3.803.982,86 CUP | 4.023.925,34 CUP | 3.42 % | 0.138 | 15.42 d |

## 4. Qué intentaba romper y qué se observó

- Medir cartera en riesgo y liquidez, sin creación monetaria.

## 5. Límites del resultado

- El escenario usa agentes sintéticos con reglas fijas; no modela comportamiento humano real.
- La contabilidad es agregada por región y nivel, aunque los saldos individuales se concilian en cada tick.
- Los préstamos se fondean con reservas existentes: no hay creación de dinero por crédito.
- Los impuestos, salarios, precios y tarifas son valores TEST_ONLY; ningún resultado es una decisión de producción.
- Los precios se forman por coste + escasez suavizada; no hay mercado de subastas ni expectativas racionales.

## 6. Reproducción

```bash
cd tools/economy-lab
npm run sim -- --scenario credit-default --seed 20261203 --days 120
```

