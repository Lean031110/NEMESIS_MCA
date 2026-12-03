# Escenario: Apagones regionales

**ID:** `blackouts` · **Semilla:** 20261203 · **Horizonte:** 120 días · **Hogares:** 1000

Generación al 55 % durante seis meses.

> Todos los valores monetarios son ficticios y los parámetros son TEST_ONLY. Este informe no afirma que la economía real de Cuba funcione así ni que el juego esté balanceado.

## 1. Resultado general

| Indicador | Valor |
|---|---|
| Conciliación contable | CUADRA |
| Tiempo de ejecución | 3.34 s |
| Índice de precios final | 1.483 (base 1,000) |
| Inflación de arranque (primer 10 %) | 31.35 % |
| Inflación anualizada tras arranque | 54.43 % |
| M1 inicial → final | 4.774.646,10 CUP → 4.082.490,74 CUP |
| Crecimiento anualizado de M1 | -37.90 % |
| CUP emitido neto | 31.675.000,00 CUP |
| Fuentes / sumideros | +31.675.000,00 CUP / −0,00 CUP |
| Desempleo medio / máximo | 4.25 % / 5.94 % |
| Ingreso mediano medio | 105,43 CUP |
| Gini medio / final | 0.120 / 0.202 |
| Unidades de comida no cubiertas | 66169 |
| Cobertura mínima de alimentos | 3.29 días |
| Cobertura eléctrica mínima | 84.51 % |
| Empresas activas | 78 de 80 (2 quiebras) |
| Tesorería inicial → final | 5.000.000,00 CUP → 3.676.482,23 CUP |
| Cobertura de nómina pública | 272 días |
| Recaudación / nómina pública / compras | 0,00 CUP / 1.618.800,00 CUP / 1.199.791,91 CUP |
| Remesas pagadas / presupuesto restante | 863.682,00 CUP / 19.136.318,00 CUP |
| Depósitos / liquidez / mora del banco | 2.904.709,03 CUP / 143.03 % / 0.00 % |
| CUP-R convertido / gastado | 32.110,00 CUP-R / 16.055,00 CUP-R |
| Ventaja CUP de hogares premium | n/d |

## 2. Hallazgos

| Severidad | Código | Mensaje | Evidencia |
|---|---|---|---|
| critical | INFLATION_BREAKER | La inflación anualizada supera el límite del BCN. | 5443 bp/año |
| warning | FIRM_BANKRUPTCY | Se produjeron quiebras de empresas. | 2 empresas |

## 3. Serie mensual

| Día | Precio alimento | IPC | M1 | Tesorería | Desempleo | Gini | Cobertura |
|---|---|---|---|---|---|---|---|
| 0 | 2,88 CUP | 1.015 | 4.774.646,10 CUP | 4.991.001,20 CUP | 4.00 % | 0.011 | 5.56 d |
| 30 | 3,82 CUP | 1.334 | 4.188.836,14 CUP | 4.692.588,21 CUP | 3.90 % | 0.077 | 6.52 d |
| 60 | 4,00 CUP | 1.376 | 3.993.663,76 CUP | 4.361.083,47 CUP | 3.61 % | 0.119 | 6.38 d |
| 90 | 4,11 CUP | 1.447 | 3.996.667,33 CUP | 4.008.952,76 CUP | 5.13 % | 0.167 | 6.38 d |

## 4. Qué intentaba romper y qué se observó

- Medir caída de producción sin destruir inventario.

## 5. Límites del resultado

- El escenario usa agentes sintéticos con reglas fijas; no modela comportamiento humano real.
- La contabilidad es agregada por región y nivel, aunque los saldos individuales se concilian en cada tick.
- Los préstamos se fondean con reservas existentes: no hay creación de dinero por crédito.
- Los impuestos, salarios, precios y tarifas son valores TEST_ONLY; ningún resultado es una decisión de producción.
- Los precios se forman por coste + escasez suavizada; no hay mercado de subastas ni expectativas racionales.

## 6. Reproducción

```bash
cd tools/economy-lab
npm run sim -- --scenario blackouts --seed 20261203 --days 120
```

