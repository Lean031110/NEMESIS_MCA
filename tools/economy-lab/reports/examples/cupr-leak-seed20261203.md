# Escenario: Intento de fuga CUP-R → CUP

**ID:** `cupr-leak` · **Semilla:** 20261203 · **Horizonte:** 120 días · **Hogares:** 1000

Se intenta convertir CUP-R en CUP y comprar con él bienes esenciales.

> Todos los valores monetarios son ficticios y los parámetros son TEST_ONLY. Este informe no afirma que la economía real de Cuba funcione así ni que el juego esté balanceado.

## 1. Resultado general

| Indicador | Valor |
|---|---|
| Conciliación contable | CUADRA |
| Tiempo de ejecución | 3.37 s |
| Índice de precios final | 1.413 (base 1,000) |
| Inflación de arranque (primer 10 %) | 30.94 % |
| Inflación anualizada tras arranque | 28.57 % |
| M1 inicial → final | 4.774.646,10 CUP → 3.991.071,91 CUP |
| Crecimiento anualizado de M1 | -42.03 % |
| CUP emitido neto | 31.675.000,00 CUP |
| Fuentes / sumideros | +31.675.000,00 CUP / −0,00 CUP |
| Desempleo medio / máximo | 3.66 % / 4.00 % |
| Ingreso mediano medio | 105,53 CUP |
| Gini medio / final | 0.109 / 0.171 |
| Unidades de comida no cubiertas | 48403 |
| Cobertura mínima de alimentos | 3.29 días |
| Cobertura eléctrica mínima | 100.00 % |
| Empresas activas | 80 de 80 (0 quiebras) |
| Tesorería inicial → final | 5.000.000,00 CUP → 3.719.112,19 CUP |
| Cobertura de nómina pública | 275 días |
| Recaudación / nómina pública / compras | 0,00 CUP / 1.618.800,00 CUP / 1.199.752,81 CUP |
| Remesas pagadas / presupuesto restante | 863.682,00 CUP / 19.136.318,00 CUP |
| Depósitos / liquidez / mora del banco | 2.953.497,90 CUP / 142.32 % / 0.00 % |
| CUP-R convertido / gastado | 32.110,00 CUP-R / 16.055,00 CUP-R |
| Ventaja CUP de hogares premium | n/d |

## 2. Hallazgos

| Severidad | Código | Mensaje | Evidencia |
|---|---|---|---|
| critical | INFLATION_BREAKER | La inflación anualizada supera el límite del BCN. | 2857 bp/año |
| info | CUPR_LEAK_BLOCKED | Se bloquearon intentos de convertir CUP-R en CUP. | 8 intentos |

## 3. Serie mensual

| Día | Precio alimento | IPC | M1 | Tesorería | Desempleo | Gini | Cobertura |
|---|---|---|---|---|---|---|---|
| 0 | 2,88 CUP | 1.015 | 4.774.646,10 CUP | 4.991.001,20 CUP | 4.00 % | 0.011 | 5.56 d |
| 30 | 3,82 CUP | 1.329 | 4.188.809,49 CUP | 4.692.588,21 CUP | 3.90 % | 0.077 | 7.03 d |
| 60 | 3,97 CUP | 1.372 | 3.968.608,66 CUP | 4.365.867,63 CUP | 3.61 % | 0.114 | 7.46 d |
| 90 | 4,01 CUP | 1.383 | 3.932.621,72 CUP | 4.029.600,03 CUP | 3.42 % | 0.143 | 7.76 d |

## 4. Qué intentaba romper y qué se observó

- El libro y la política deben rechazar la operación.

## 5. Límites del resultado

- El escenario usa agentes sintéticos con reglas fijas; no modela comportamiento humano real.
- La contabilidad es agregada por región y nivel, aunque los saldos individuales se concilian en cada tick.
- Los préstamos se fondean con reservas existentes: no hay creación de dinero por crédito.
- Los impuestos, salarios, precios y tarifas son valores TEST_ONLY; ningún resultado es una decisión de producción.
- Los precios se forman por coste + escasez suavizada; no hay mercado de subastas ni expectativas racionales.

## 6. Reproducción

```bash
cd tools/economy-lab
npm run sim -- --scenario cupr-leak --seed 20261203 --days 120
```

