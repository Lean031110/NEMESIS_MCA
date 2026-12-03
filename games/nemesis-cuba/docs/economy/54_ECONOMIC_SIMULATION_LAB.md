# 54 — Laboratorio de simulación económica, balance y estrés

**Estado:** IMPLEMENTED (rama `feature/economy-simulation-lab`, sin fusionar).
**Fecha:** 2026-12-03.
**Ámbito:** herramienta local de investigación; no es backend, no se despliega.
**Autorización:** NC-067. **Resultados:** documento 55.
**Registro de parámetros:** documento 44. Ningún valor de este documento está aprobado.

## 1. Propósito

El laboratorio existe para responder preguntas antes de que las sufra el jugador:

- ¿La economía produce, consume, ahorra y recauda sin romper la contabilidad?
- ¿Qué choque quiebra primero: la Tesorería, la banca, las empresas o los hogares?
- ¿La inflación se estabiliza o entra en espiral?
- ¿Los circuitos NEM y CUP-R pueden contaminar el CUP o dar ventaja?
- ¿Las remesas, el crédito o las recompensas se pueden duplicar?
- ¿El sistema aguanta 1, 3 y 5 años?

No decide si un parámetro es correcto. Detecta rangos peligrosos y deja evidencia reproducible para que el propietario y el registro 44 decidan.

## 2. Conflicto de fase y resolución

`AGENTS.md` mantiene el gate **RESEARCH AND DESIGN ONLY** para el juego. La orden del propietario de construir este laboratorio es una autorización explícita y acotada, registrada como **NC-067**:

- se permite crear `tools/economy-lab/` y sus documentos 54/55;
- no se modifica `main`, `packages/`, `apps/`, `services/` ni el CI compartido;
- no se despliega, no se fusiona el PR y no se activan funciones del juego;
- todos los valores son `TEST_ONLY` y el estado del registro 44 no cambia (NC-068).

Fuera de esta autorización, el gate sigue vigente.

## 3. Arquitectura

```text
CLI
 ├─ escenarios (catálogo, suite, sensibilidad, benchmark)
 ├─ motor diario (fases, shocks, conciliación, hallazgos)
 │   ├─ hogares ─ consumo, empleo, ahorro, NEM/CUP-R
 │   ├─ empresas ─ producción, precios, quiebras
 │   ├─ mercados ─ escasez, logística, importación
 │   ├─ energía ─ generación, demanda, cobertura
 │   ├─ banca ─ reservas, depósitos, préstamos
 │   ├─ Tesorería ─ impuestos, salarios, compras, transferencias
 │   └─ monetario ─ remesas, CADECA, separación de circuitos
 └─ informes (JSON, CSV, Markdown)
```

Sin dependencias de ejecución. TypeScript sobre Node 24 con *type stripping*; solo `typescript` y `@types/node` como dependencias de desarrollo.

### Fases de un día simulado

1. Reloj y ciclos (`America/Havana`).
2. Remesas y ventanas de recogida.
3. Producción y compras de insumos.
4. Mercados: precios, ventas, inventario y demanda no cubierta.
5. Energía: generación, reparto y apagones.
6. Salarios privados y públicos, impuestos y transferencias.
7. Consumo de hogares, ahorro, NEM/CUP-R.
8. Banca: reservas, liquidez y préstamos.
9. Quiebras y reasignación de empleo.
10. Conciliación, métricas y hallazgos.

## 4. Modelo contable

- **Dinero entero** en unidades menores (centavos). Nunca `float` para saldos.
- **Doble partida** con saldos con signo: cada asiento tiene débito y crédito; una transacción no cuadrada se rechaza.
- **Moneda por cuenta**: el libro rechaza mezclar CUP, NEM y CUP-R en una misma transacción.
- **Cuentas de emisión** (`sys:cup:issued`, `sys:nem:issued`, `sys:cupr:issued`) pueden ser negativas; representan emisión neta.
- **Agentes individuales** en arrays tipados; **contabilidad agregada** por región × nivel (free/premium) conciliada cada día contra los agentes.
- **Préstamos fondeados** con reservas existentes: el crédito no crea CUP.
- **Ahorro** con cuatro asientos: efectivo −, ahorro +, reservas del banco +, pasivo de depósitos −.
- **Caja de Tesorería** derivada del libro, sin contador paralelo.
- **Idempotencia**: remesas, recompensas y transferencias usan claves únicas; repetir no duplica.

## 5. Circuitos

| Circuito | Fuente | Uso | Regla |
|---|---|---|---|
| CUP | salarios, ventas, remesas, Tesorería | consumo, impuestos, ahorro | libre dentro del juego |
| NEM | recompensas y compra premium | artículos cosméticos y ocio premium | no se convierte en CUP; solo NEM→CUP-R |
| CUP-R | conversión de NEM | ocio y cosméticos | nunca CUP-R→CUP; no da ventaja directa ni indirecta |

El laboratorio comprueba que las operaciones NEM/CUP-R no alteran el CUP de los hogares y que el intento de fuga CUP-R→CUP se bloquea sin romper la contabilidad.

## 6. Formación de precios

Precio objetivo = coste unitario × (1 + margen + colusión) × factor de escasez, con suavizado y **guardia anti-espiral** de 300 bp diarios. La cobertura objetivo es de 7 días; la escasez se mueve entre 0,6 y 4. El coste unitario reparte el coste sobre una base mínima de capacidad (20 %) para que una caída de producción no dispare el precio sin límite.

La inflación anualizada se calcula **después del arranque** (primer 30 días en horizontes ≥ 90 días). El arranque se reporta aparte porque es un ajuste de nivel inicial, no una tendencia.

## 7. Escenarios (36)

| Categoría | Escenarios |
|---|---|
| Población (6) | baseline, población pequeña/mediana/grande, crecimiento rápido, abandono masivo |
| Trabajo (3) | desempleo generalizado, quiebra del mayor empleador, quiebras múltiples |
| Suministro (3) | coste de materias primas, interrupción del transporte, desabastecimiento de alimentos |
| Energía (1) | apagones regionales |
| Mercado (5) | acaparamiento, monopolio regional, especulación, colusión, divergencia regional |
| Fiscal (3) | evasión, recompensas excesivas, pérdida de liquidez de Tesorería |
| Banca (2) | pánico bancario, crédito y morosidad |
| Monetario (4) | dependencia de remesas, emisión excesiva, menos fuentes, más sumideros |
| Premium (3) | multicuenta, repetición de recompensas, fuga CUP-R |
| Combinado (3) | crisis combinada, recuperación, fiscalidad equilibrada |
| Horizonte (3) | 1, 3 y 5 años |

Cada escenario define días, población, choques y expectativa. La suite permite `--scenarios all`, semillas múltiples y horizontes forzados.

## 8. Métricas

- **Monetarias:** M1, emisión, precios por sector, IPC, inflación de arranque y anualizada, velocidad.
- **Hogares:** empleo, ingresos, consumo cubierto, ahorro, Gini, pobreza relativa.
- **Empresas:** producción, ventas, inventario, coste unitario, quiebras, mora.
- **Instituciones:** caja y brecha de Tesorería, reservas y liquidez bancaria, emisión del BCN.
- **Regionales:** divergencia de precios, empleo y cobertura.
- **Premium:** NEM/CUP-R gastado, intentos bloqueados, neutralidad sobre CUP.
- **Hallazgos:** `INFLATION_BREAKER`, `TREASURY_SHORTFALL`, `BANK_LIQUIDITY`, `FOOD_SCARCITY`, `HIGH_UNEMPLOYMENT`, `FIRM_BANKRUPTCY`, `WAGE_ARREARS`, `CUPR_LEAK_BLOCKED`, `INVARIANT_FAILURE`, entre otros.

## 9. Invariantes y pruebas

| Invariante | Prueba |
|---|---|
| Débitos = créditos por transacción y por moneda | unit + property + integración |
| Ninguna transacción mezcla monedas | unit + fuzz |
| No se permite sobregiro en carteras normales | unit |
| No se inventa inventario | unit + escenarios |
| Una entrega de bodega por hogar y semana | unit + integración |
| Remesa sin duplicación ni reinicio al reconectar | unit + integración |
| Intereses de ahorro desactivados | unit + configuración |
| CUP-R no se convierte en CUP | unit + escenario |
| NEM/CUP-R no alteran el CUP de hogares | integración |
| Conciliación de efectivo, ahorro y agregados | integración + fuzz |
| Misma configuración y semilla ⇒ misma serie | determinismo + regresión |
| El crédito no crea CUP | escenario |

Tipos de prueba: unitarias, de propiedad (500 casos), fuzz (6 configuraciones extremas), integración (45 días y escenarios), determinismo, regresión dorada y rendimiento.

## 10. Rendimiento y cobertura

| Medida | Resultado |
|---|---|
| 1 000 agentes × 5 días | 0,32 s |
| 10 000 agentes × 5 días | 0,47 s |
| 100 000 agentes × 5 días | 2,26 s, 2 469 entradas de libro, conciliación correcta |
| Cobertura de líneas | 93,52 % global |
| Motor | 90,41 % |
| Libro | 90,15 % |

La cobertura es un indicador, no un sustituto de las invariantes. El objetivo de 95 % en módulos críticos **no se alcanzó en el motor ni en el libro**; la brecha está documentada como límite y no se maquilla con pruebas triviales.

## 11. Límites

- Sin checkpoint/restauración serializada. La repetición se apoya en semilla + configuración + orden determinista.
- Sin LLM, sin `Math.random`, sin tiempo real.
- La anualización en ventanas cortas de estrés es sensible; se reporta junto al arranque.
- El benchmark es de un proceso Node de un solo hilo; no mide concurrencia de servidor.
- Los resultados no validan jugabilidad, legalidad ni economía real.
- El escenario de colusión muestra inflación anualizada extrema porque el choque dura 90 días y los precios suben cerca del límite diario; es una señal de estrés, no una predicción.

## 12. Criterios de aceptación

| Criterio | Estado |
|---|---|
| Rama independiente y PR sin fusionar | cumple |
| 3 circuitos separados y CUP-R sin ventaja | cumple y probado |
| Dinero entero y doble partida | cumple |
| Determinismo reproducible | cumple (regresión dorada) |
| ≥ 30 escenarios de estrés | cumple (36) |
| Semillas múltiples y horizontes 1/3/5 años | cumple (suite y ejecuciones completas) |
| Métricas monetarias, hogares, empresas, instituciones, regionales y premium | cumple |
| Exportación JSON/CSV/Markdown | cumple |
| Benchmarks 1k/10k/100k | cumple |
| Invariantes con unit/property/integración/determinismo/regresión/rendimiento | cumple |
| Cobertura ≥ 85 % general | cumple (93,52 %) |
| Cobertura ≥ 95 % en módulos críticos | **parcial** (motor 90,41 %, libro 90,15 %) |
| Ningún parámetro marcado APPROVED | cumple |

## 13. Reproducción

```bash
cd tools/economy-lab
npm install
npx tsc -p tsconfig.json
node --test tests/all.test.ts
node src/cli/main.ts suite --scenarios all --seeds 20261203 --days 90 --out reports/examples
```

Los informes de la campaña están en `tools/economy-lab/reports/examples/`. Los resultados se interpretan en el documento 55.
