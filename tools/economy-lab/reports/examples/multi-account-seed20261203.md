# Escenario: Manipulación con multicuenta

**ID:** `multi-account` · **Semilla:** 20261203 · **Horizonte:** 120 días · **Hogares:** 1000

Hogares duplicados intentan cobrar dos remesas y dos bodegas por ciclo.

> Todos los valores monetarios son ficticios y los parámetros son TEST_ONLY. Este informe no afirma que la economía real de Cuba funcione así ni que el juego esté balanceado.

## 1. Resultado general

| Indicador | Valor |
|---|---|
| Conciliación contable | CUADRA |
| Tiempo de ejecución | 2.61 s |
| Índice de precios final | 1.416 (base 1,000) |
| Inflación de arranque (primer 10 %) | 30.94 % |
| Inflación anualizada tras arranque | 29.70 % |
| M1 inicial → final | 4.773.890,10 CUP → 3.975.066,70 CUP |
| Crecimiento anualizado de M1 | -42.71 % |
| CUP emitido neto | 31.675.000,00 CUP |
| Fuentes / sumideros | +31.675.000,00 CUP / −0,00 CUP |
| Desempleo medio / máximo | 3.66 % / 4.00 % |
| Ingreso mediano medio | 104,93 CUP |
| Gini medio / final | 0.108 / 0.167 |
| Unidades de comida no cubiertas | 50756 |
| Cobertura mínima de alimentos | 3.29 días |
| Cobertura eléctrica mínima | 100.00 % |
| Empresas activas | 80 de 80 (0 quiebras) |
| Tesorería inicial → final | 5.000.000,00 CUP → 3.718.015,34 CUP |
| Cobertura de nómina pública | 275 días |
| Recaudación / nómina pública / compras | 0,00 CUP / 1.618.800,00 CUP / 1.199.826,66 CUP |
| Remesas pagadas / presupuesto restante | 782.331,00 CUP / 19.217.669,00 CUP |
| Depósitos / liquidez / mora del banco | 2.889.248,96 CUP / 143.26 % / 0.00 % |
| CUP-R convertido / gastado | 32.110,00 CUP-R / 16.055,00 CUP-R |
| Ventaja CUP de hogares premium | n/d |

## 2. Hallazgos

| Severidad | Código | Mensaje | Evidencia |
|---|---|---|---|
| critical | INFLATION_BREAKER | La inflación anualizada supera el límite del BCN. | 2970 bp/año |
| warning | BODEGA_DUPLICATE | Se bloquearon entregas duplicadas de bodega. | 823 intentos |
| info | REMITTANCE_DUPLICATE | Se bloquearon cobros duplicados de remesa. | 10639 intentos |

## 3. Serie mensual

| Día | Precio alimento | IPC | M1 | Tesorería | Desempleo | Gini | Cobertura |
|---|---|---|---|---|---|---|---|
| 0 | 2,88 CUP | 1.015 | 4.773.890,10 CUP | 4.991.001,20 CUP | 4.00 % | 0.011 | 5.56 d |
| 30 | 3,82 CUP | 1.329 | 4.177.718,61 CUP | 4.692.550,21 CUP | 3.90 % | 0.076 | 7.04 d |
| 60 | 3,98 CUP | 1.374 | 3.955.027,16 CUP | 4.365.688,23 CUP | 3.61 % | 0.113 | 7.46 d |
| 90 | 4,02 CUP | 1.386 | 3.917.424,30 CUP | 4.029.339,58 CUP | 3.42 % | 0.141 | 7.73 d |

## 4. Qué intentaba romper y qué se observó

- Verificar que la idempotencia bloquea los cobros duplicados.

## 5. Límites del resultado

- El escenario usa agentes sintéticos con reglas fijas; no modela comportamiento humano real.
- La contabilidad es agregada por región y nivel, aunque los saldos individuales se concilian en cada tick.
- Los préstamos se fondean con reservas existentes: no hay creación de dinero por crédito.
- Los impuestos, salarios, precios y tarifas son valores TEST_ONLY; ningún resultado es una decisión de producción.
- Los precios se forman por coste + escasez suavizada; no hay mercado de subastas ni expectativas racionales.

## 6. Reproducción

```bash
cd tools/economy-lab
npm run sim -- --scenario multi-account --seed 20261203 --days 120
```

