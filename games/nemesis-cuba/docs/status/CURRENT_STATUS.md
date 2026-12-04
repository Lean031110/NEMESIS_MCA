# Estado actual de NÉMESIS CUBA

Fecha de corte: **2026-12-03**.

## GitHub

- Repositorio: `Lean031110/NEMESIS_MCA`.
- Rama de trabajo: `game/nemesis-cuba-foundation-2026-12-02`.
- PR: #12 (Draft, base `main`) continúa abierto.
- Laboratorio económico en rama `feature/economy-simulation-lab`, PR propio sin fusionar.
- `main` no se ha modificado.
- No hay despliegue, ni backend, ni workflows de NÉMESIS CUBA.

## Fase

- **F0 (diseño e investigación):** documentación completa y auditada; gates de licencia, datos geográficos, parámetros económicos y benchmark siguen abiertos.
- **F1/F2 (base de plataforma y vertical slice):** iniciadas por autorización del propietario (NC-062) con un **prototipo local jugable**.

## Lo que ya funciona (prototipo local, documento 46)

Ruta: `games/nemesis-cuba/app/`.

- Creación de personaje con nombre visible y uno de los 16 territorios como origen.
- Distrito 2D determinista con calles, plaza, parque y ocho tipos de edificio.
- Movimiento con teclado o toque, colisión y consumo de energía.
- Némesis Bank con libro de doble partida, saldo derivado, historial e indicador de conciliación.
- Empleo en el Órgano de Trabajo, contrato y turnos con nómina pagada por la Tesorería.
- Viajes a los 16 territorios con tarifa, duración y llegada persistentes.
- Cama (3 usos diarios), siesta de 30 s, comida y ánimo.
- Teléfono con Inicio, Perfil, Banco, Trabajo, Viajar, Ayuda y Ajustes; el resto aparece como «Próximamente».
- Reloj 1:1 con presentación `America/Havana` y guardado local.

## Evidencia

- `npx tsc -b`: sin errores.
- `npx vitest run`: 11 pruebas PASS (libro mayor y simulación).
- `npm run build`: build de producción correcto.
- No se ha probado en un teléfono físico ni con lector de pantalla; no hay medición de rendimiento.

## Laboratorio económico experimental (rama `feature/economy-simulation-lab`)

- Ruta: `tools/economy-lab/`. Documentos 54 (diseño) y 55 (resultados); autorización NC-067 y NC-068.
- Estado: **VERIFIED como herramienta experimental** (motor 1.1.0), en rama, **sin fusionar y sin desplegar**. No es backend ni activa funciones del juego.
- Evidencia: `npx tsc -p tsconfig.json` limpio; **66 pruebas PASS**; 36 escenarios de suite con 0 fallos de conciliación; campaña regenerada con `configHash`/`resultHash`; cobertura de líneas 93,33 % (ramas 74,20 %; motor 91,02 %, libro 90,75 %).
- Auditoría 1.1.0: libro atómico e inmutable; NEM→CUP-R exacto con tope; banca con mora, impago y castigo (antes sin impagos y con atrasos exponenciales); eventos por día exacto; alimentos sin doble conteo; remesas por ciclo con RNG propio; fuerza laboral sin desempleo negativo.
- Hallazgos: deflación estructural en ventanas cortas (mediana −75,24 % anualizada a 90 días; −28,97 % a 1 año); la Tesorería se agota a 3–5 años sin ingresos; 1,73 M de unidades de comida no cubiertas en el baseline anual; Gini sube de 0,60 a 0,68–0,69; los circuitos premium se mantienen neutros.
- Límites: valores TEST_ONLY, sin checkpoint serializado, benchmark de un solo hilo, cobertura crítica por debajo del 95 %, escenarios con choques posteriores al día 90 no los ejercitan en la suite corta.
- Informes: `tools/economy-lab/reports/examples/`. Ningún parámetro del registro 44 cambia de estado.

## Lo que no existe todavía

Servidor autoritativo, autenticación, multijugador, WebSocket, PostgreSQL, panel administrativo, NEM, CUP-R, pagos, casino, lotería con apuestas, social, radio, negocios, catastro, energía doméstica, Revolico, Mercado Estatal, PWA instalable y despliegue.

## Hechos verificados

- 15 provincias + municipio especial en el mapa conceptual y en el prototipo (mapa esquemático, no geográfico).
- 2D oblicuo 3/4 y estilo Costumbrismo Pixel Caribeño aprobados como dirección; benchmark de motor pendiente.
- Godot 4 candidato preferido, Phaser 4 rival web, Defold tercera alternativa; el prototipo usa Canvas sin cerrar la decisión (NC-063).
- CUP/NEM/CUP-R documentados; solo CUP existe en el prototipo y los pagos reales están apagados.
- Logotipo original generado por código en `brand/logos/` (ver `brand/BRAND.md`).
- Transfermóvil no se considera integrado.

## Gates críticos abiertos

1. Licencia y repositorio independiente para el código del juego (NC-002).
2. Parámetros económicos y simulador de estabilidad (F0-021).
3. Benchmark Godot/Phaser/Defold en Android y navegador (F0-022).
4. Inventario municipal, barrios y establecimientos con fuente y licencia (F0-024).
5. Seguridad, privacidad, edad, moderación y revisión legal (F0-018, F0-025).
6. Hosting, coste mensual y concurrencia objetivo (F0-023).
7. Proveedor/territorios y flujos para compras y donaciones.
8. Licencias musicales si se activa radio con repertorio externo.
9. Accesibilidad y rendimiento en dispositivos modestos.

## Documentos de referencia inmediata

- `docs/README.md` — índice y precedencia.
- `docs/status/44_PARAMETER_REGISTRY_AND_CONFIG_GATES.md` — valores PENDING/DISABLED y gates de configuración.
- `docs/architecture/45_MODULE_CONTRACT_TEMPLATE_AND_INTEGRATION_RULES.md` — contrato estándar de módulos.
- `docs/implementation/46_PROTOTYPE_BASE_AND_RUNBOOK.md` — qué hay, cómo correrlo y qué no hay.
- `docs/status/CONSISTENCY_REPORT_2026-12-03.md` — auditoría y correcciones.
- `docs/status/42_IMPLEMENTATION_READINESS_CHECKLIST.md` — evidencia por tarea.
