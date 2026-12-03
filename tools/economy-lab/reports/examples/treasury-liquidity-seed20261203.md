# Escenario: Pérdida de liquidez de Tesorería

**ID:** `treasury-liquidity` · **Semilla:** 20261203 · **Horizonte:** 120 días · **Hogares:** 1000

Caja inicial de 200.000 CUP y sin impuestos.

> Todos los valores monetarios son ficticios y los parámetros son TEST_ONLY. Este informe no afirma que la economía real de Cuba funcione así ni que el juego esté balanceado.

## 1. Resultado general

| Indicador | Valor |
|---|---|
| Conciliación contable | CUADRA |
| Tiempo de ejecución | 3.10 s |
| Índice de precios final | 1.650 (base 1,000) |
| Inflación de arranque (primer 10 %) | 40.02 % |
| Inflación anualizada tras arranque | 84.26 % |
| M1 inicial → final | 4.774.646,10 CUP → 3.352.293,81 CUP |
| Crecimiento anualizado de M1 | -65.90 % |
| CUP emitido neto | 25.075.000,00 CUP |
| Fuentes / sumideros | +25.075.000,00 CUP / −0,00 CUP |
| Desempleo medio / máximo | 3.66 % / 4.00 % |
| Ingreso mediano medio | 105,05 CUP |
| Gini medio / final | 0.133 / 0.208 |
| Unidades de comida no cubiertas | 62102 |
| Cobertura mínima de alimentos | 3.29 días |
| Cobertura eléctrica mínima | 100.00 % |
| Empresas activas | 80 de 80 (0 quiebras) |
| Tesorería inicial → final | 200.000,00 CUP → 8.514,17 CUP |
| Cobertura de nómina pública | 0 días |
| Recaudación / nómina pública / compras | 0,00 CUP / 1.209.310,34 CUP / 195.839,49 CUP |
| Remesas pagadas / presupuesto restante | 863.682,00 CUP / 19.136.318,00 CUP |
| Depósitos / liquidez / mora del banco | 2.502.874,02 CUP / 101.99 % / 0.00 % |
| CUP-R convertido / gastado | 32.110,00 CUP-R / 16.055,00 CUP-R |
| Ventaja CUP de hogares premium | n/d |

## 2. Hallazgos

| Severidad | Código | Mensaje | Evidencia |
|---|---|---|---|
| critical | INFLATION_BREAKER | La inflación anualizada supera el límite del BCN. | 8426 bp/año |
| critical | TREASURY_SHORTFALL | La Tesorería no cubre cuatro meses de nómina pública. | 0 días de cobertura |
| warning | WAGE_ARREARS | Hay salarios públicos impagos acumulados. | 40948966 centavos |

## 3. Serie mensual

| Día | Precio alimento | IPC | M1 | Tesorería | Desempleo | Gini | Cobertura |
|---|---|---|---|---|---|---|---|
| 0 | 2,88 CUP | 1.015 | 4.774.646,10 CUP | 191.001,20 CUP | 4.00 % | 0.011 | 5.56 d |
| 30 | 4,25 CUP | 1.422 | 4.076.263,00 CUP | 9.945,41 CUP | 3.90 % | 0.086 | 8.36 d |
| 60 | 4,71 CUP | 1.541 | 3.629.255,97 CUP | 9.582,45 CUP | 3.61 % | 0.143 | 9.30 d |
| 90 | 4,80 CUP | 1.592 | 3.420.192,65 CUP | 9.023,91 CUP | 3.42 % | 0.180 | 10.23 d |

## 4. Qué intentaba romper y qué se observó

- Observar impago de nómina pública y sus efectos.

## 5. Límites del resultado

- El escenario usa agentes sintéticos con reglas fijas; no modela comportamiento humano real.
- La contabilidad es agregada por región y nivel, aunque los saldos individuales se concilian en cada tick.
- Los préstamos se fondean con reservas existentes: no hay creación de dinero por crédito.
- Los impuestos, salarios, precios y tarifas son valores TEST_ONLY; ningún resultado es una decisión de producción.
- Los precios se forman por coste + escasez suavizada; no hay mercado de subastas ni expectativas racionales.

## 6. Reproducción

```bash
cd tools/economy-lab
npm run sim -- --scenario treasury-liquidity --seed 20261203 --days 120
```

