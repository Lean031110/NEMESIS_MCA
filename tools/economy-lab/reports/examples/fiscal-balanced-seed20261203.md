# Escenario: Fiscalidad de prueba equilibrada

**ID:** `fiscal-balanced` · **Semilla:** 20261203 · **Horizonte:** 120 días · **Hogares:** 1000

Impuesto de ventas 8 %, nómina 10 % y beneficio 15 % (todos TEST_ONLY).

> Todos los valores monetarios son ficticios y los parámetros son TEST_ONLY. Este informe no afirma que la economía real de Cuba funcione así ni que el juego esté balanceado.

## 1. Resultado general

| Indicador | Valor |
|---|---|
| Conciliación contable | CUADRA |
| Tiempo de ejecución | 3.28 s |
| Índice de precios final | 1.436 (base 1,000) |
| Inflación de arranque (primer 10 %) | 30.94 % |
| Inflación anualizada tras arranque | 37.30 % |
| M1 inicial → final | 4.762.190,21 CUP → 2.726.333,31 CUP |
| Crecimiento anualizado de M1 | -81.67 % |
| CUP emitido neto | 31.675.000,00 CUP |
| Fuentes / sumideros | +31.675.000,00 CUP / −0,00 CUP |
| Desempleo medio / máximo | 3.66 % / 4.00 % |
| Ingreso mediano medio | 105,03 CUP |
| Gini medio / final | 0.121 / 0.189 |
| Unidades de comida no cubiertas | 58407 |
| Cobertura mínima de alimentos | 3.29 días |
| Cobertura eléctrica mínima | 100.00 % |
| Empresas activas | 80 de 80 (0 quiebras) |
| Tesorería inicial → final | 5.000.000,00 CUP → 5.159.042,03 CUP |
| Cobertura de nómina pública | 382 días |
| Recaudación / nómina pública / compras | 1.475.646,43 CUP / 1.618.800,00 CUP / 1.199.798,40 CUP |
| Remesas pagadas / presupuesto restante | 863.682,00 CUP / 19.136.318,00 CUP |
| Depósitos / liquidez / mora del banco | 2.778.306,66 CUP / 144.99 % / 0.00 % |
| CUP-R convertido / gastado | 32.110,00 CUP-R / 16.055,00 CUP-R |
| Ventaja CUP de hogares premium | n/d |

## 2. Hallazgos

| Severidad | Código | Mensaje | Evidencia |
|---|---|---|---|
| critical | INFLATION_BREAKER | La inflación anualizada supera el límite del BCN. | 3730 bp/año |

## 3. Serie mensual

| Día | Precio alimento | IPC | M1 | Tesorería | Desempleo | Gini | Cobertura |
|---|---|---|---|---|---|---|---|
| 0 | 2,88 CUP | 1.015 | 4.762.190,21 CUP | 5.003.457,09 CUP | 4.00 % | 0.011 | 5.56 d |
| 30 | 3,82 CUP | 1.329 | 3.789.363,96 CUP | 5.098.401,59 CUP | 3.90 % | 0.087 | 7.03 d |
| 60 | 3,99 CUP | 1.377 | 3.204.486,18 CUP | 5.161.519,17 CUP | 3.61 % | 0.126 | 7.46 d |
| 90 | 4,05 CUP | 1.413 | 2.894.259,78 CUP | 5.167.959,54 CUP | 3.42 % | 0.163 | 7.84 d |

## 4. Qué intentaba romper y qué se observó

- Comparar recaudación y sostenibilidad con la base sin impuestos.

## 5. Límites del resultado

- El escenario usa agentes sintéticos con reglas fijas; no modela comportamiento humano real.
- La contabilidad es agregada por región y nivel, aunque los saldos individuales se concilian en cada tick.
- Los préstamos se fondean con reservas existentes: no hay creación de dinero por crédito.
- Los impuestos, salarios, precios y tarifas son valores TEST_ONLY; ningún resultado es una decisión de producción.
- Los precios se forman por coste + escasez suavizada; no hay mercado de subastas ni expectativas racionales.

## 6. Reproducción

```bash
cd tools/economy-lab
npm run sim -- --scenario fiscal-balanced --seed 20261203 --days 120
```

