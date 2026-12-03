# NÉMESIS CUBA — prototipo jugable

Base local del vertical slice F1/F2. Documentación completa en
[`../docs/implementation/46_PROTOTYPE_BASE_AND_RUNBOOK.md`](../docs/implementation/46_PROTOTYPE_BASE_AND_RUNBOOK.md).

## Ejecutar

```bash
npm install
npm run dev      # http://localhost:5173
npm test         # pruebas del núcleo de simulación
npm run build    # typecheck + build de producción
```

No requiere backend ni variables de entorno. El estado se guarda en `localStorage`
(`nemesis-cuba.save.v1`).

## Qué es y qué no es

Es un prototipo de una sola sesión en el navegador: personaje, distrito 2D,
banco con libro de doble partida, empleo con nómina, viajes entre los 16
territorios, energía y descanso, teléfono de juego y tutorial.

No hay servidor autoritativo, cuentas, multijugador, pagos, NEM, CUP-R,
casino, social ni despliegue. El CUP es dinero ficticio sin valor externo.

## Estructura

- `src/core/` — dominio puro: libro mayor, reloj, geografía, empleo, simulación
  y persistencia. No importa React ni Canvas.
- `src/ui/` — renderizador 2D y teléfono.
- `src/App.tsx` — sesión, HUD y acciones contextuales.

Los parámetros económicos (salarios, precios, tarifas) son valores de prueba y
no representan cifras reales. Ver documento 46 §4.
