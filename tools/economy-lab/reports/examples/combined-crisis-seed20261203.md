# Escenario: Crisis combinada

**ID:** `combined-crisis` · **Semilla:** 20261203 · **Horizonte:** 120 días · **Hogares:** 1000

Desempleo, apagones, transporte, insumos y pérdida de Tesorería en el mismo trimestre.

> Todos los valores monetarios son ficticios y los parámetros son TEST_ONLY. Este informe no afirma que la economía real de Cuba funcione así ni que el juego esté balanceado.

## 1. Resultado general

| Indicador | Valor |
|---|---|
| Conciliación contable | CUADRA |
| Tiempo de ejecución | 3.49 s |
| Índice de precios final | 2.160 (base 1,000) |
| Inflación de arranque (primer 10 %) | 29.88 % |
| Inflación anualizada tras arranque | 656.61 % |
| M1 inicial → final | 1.976.046,10 CUP → 3.685.977,00 CUP |
| Crecimiento anualizado de M1 | 566.11 % |
| CUP emitido neto | 23.375.000,00 CUP |
| Fuentes / sumideros | +23.375.000,00 CUP / −0,00 CUP |
| Desempleo medio / máximo | 14.93 % / 26.10 % |
| Ingreso mediano medio | 88,20 CUP |
| Gini medio / final | 0.230 / 0.433 |
| Unidades de comida no cubiertas | 97493 |
| Cobertura mínima de alimentos | 0.00 días |
| Cobertura eléctrica mínima | 84.51 % |
| Empresas activas | 79 de 80 (1 quiebras) |
| Tesorería inicial → final | 1.000.000,00 CUP → 7.612,50 CUP |
| Cobertura de nómina pública | 0 días |
| Recaudación / nómina pública / compras | 0,00 CUP / 1.394.724,00 CUP / 808.372,50 CUP |
| Remesas pagadas / presupuesto restante | 863.682,00 CUP / 19.136.318,00 CUP |
| Depósitos / liquidez / mora del banco | 170.092,50 CUP / 289.83 % / 0.00 % |
| CUP-R convertido / gastado | 32.110,00 CUP-R / 16.055,00 CUP-R |
| Ventaja CUP de hogares premium | n/d |

## 2. Hallazgos

| Severidad | Código | Mensaje | Evidencia |
|---|---|---|---|
| critical | INFLATION_BREAKER | La inflación anualizada supera el límite del BCN. | 65661 bp/año |
| critical | TREASURY_SHORTFALL | La Tesorería no cubre cuatro meses de nómina pública. | 0 días de cobertura |
| warning | HIGH_UNEMPLOYMENT | El desempleo supera el 25 % de la fuerza laboral. | 2573 bp |
| critical | FOOD_SCARCITY | La cobertura de alimentos cae por debajo de un día en alguna región. | 0.00 días |
| warning | FIRM_BANKRUPTCY | Se produjeron quiebras de empresas. | 1 empresas |
| warning | WAGE_ARREARS | Hay salarios públicos impagos acumulados. | 22407600 centavos |

## 3. Serie mensual

| Día | Precio alimento | IPC | M1 | Tesorería | Desempleo | Gini | Cobertura |
|---|---|---|---|---|---|---|---|
| 0 | 2,88 CUP | 1.015 | 1.976.046,10 CUP | 989.601,20 CUP | 4.00 % | 0.011 | 5.56 d |
| 30 | 3,79 CUP | 1.319 | 1.483.961,70 CUP | 647.566,59 CUP | 3.90 % | 0.131 | 7.03 d |
| 60 | 4,19 CUP | 1.474 | 2.336.304,89 CUP | 257.232,75 CUP | 26.10 % | 0.204 | 0.00 d |
| 90 | 5,70 CUP | 1.850 | 3.452.498,98 CUP | 7.465,90 CUP | 25.96 % | 0.353 | 0.00 d |

## 4. Qué intentaba romper y qué se observó

- Identificar si el sistema se recupera o entra en espiral.

## 5. Límites del resultado

- El escenario usa agentes sintéticos con reglas fijas; no modela comportamiento humano real.
- La contabilidad es agregada por región y nivel, aunque los saldos individuales se concilian en cada tick.
- Los préstamos se fondean con reservas existentes: no hay creación de dinero por crédito.
- Los impuestos, salarios, precios y tarifas son valores TEST_ONLY; ningún resultado es una decisión de producción.
- Los precios se forman por coste + escasez suavizada; no hay mercado de subastas ni expectativas racionales.

## 6. Reproducción

```bash
cd tools/economy-lab
npm run sim -- --scenario combined-crisis --seed 20261203 --days 120
```

