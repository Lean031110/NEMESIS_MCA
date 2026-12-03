# Estado actual de NÉMESIS CUBA

Fecha de corte: 2026-12-02; actualizar en cada revisión diaria.

## GitHub

- Repositorio: Lean031110/NEMESIS_MCA (público).
- Rama de trabajo: game/nemesis-cuba-foundation-2026-12-02.
- PR: #12, abierto y Draft, base main.
- HEAD verificado al corte de esta revisión: f17548b2da06546e8a37ee3c00c1907081b94498. Consultar el PR #12 para el HEAD vivo.
- Estado de main: sin cambios por esta tarea.
- No existe juego ejecutable ni cliente web desplegable.
- No hay workflows de despliegue para NÉMESIS CUBA ni builds ejecutables.
- Antes de código debe decidirse licencia/repo independiente debido a la licencia del repo padre.

## Fase

F0 — diseño e investigación. Los documentos describen el producto, no software en producción.

## Hechos verificados

- 15 provincias + municipio especial en el mapa conceptual; inventario municipal/geográfico definitivo aún pendiente.
- 2D oblicuo 3/4 y estilo Costumbrismo Pixel Caribeño aprobados como dirección; benchmark de motor/rendimiento pendiente.
- Godot 4 candidato preferido, Phaser 4 rival web, Defold tercera alternativa.
- CUP/NEM/CUP-R documentados; pagos reales apagados.
- Cloudflare Pages ofrece integración GitHub y preview deployments; recomendación documentada, pero no conectado: no hay app construible ni repositorio independiente.
- Transfermóvil no se considera integrado; solicitudes manuales solo tras verificar viabilidad.
- Radio comercial, chat, banca avanzada y monetización real están especificados parcialmente en docs 36–43; no implementados. Se ha endurecido CUP-R contra pay-to-win indirecto.

## Gates críticos

1. Licencia y repositorio independiente.
2. Parámetros económicos y simulador de estabilidad.
3. Benchmark motor/dispositivo y vertical slice.
4. Catálogo geográfico con fuentes/licencias.
5. Seguridad, privacidad, edad, moderación y revisión legal.
6. Hosting, coste mensual y concurrencia.
7. Proveedor/territorios y flujos para compras/donaciones.
8. Licencias musicales si se activa radio con repertorio externo.


## Social, banca y UX ampliados

- Perfiles, amigos, grupos, salas de texto, fiestas, regalos, dominó y ranking provincial: especificados (doc 36), sin código.
- Ahorro y préstamos: diseño escalonado (doc 37), sin motor de crédito ni simulación de solvencia.
- Radio: futura, pendiente licencias y catálogo (doc 38).
- Loading, error y reconexión: especificación (doc 39), sin implementación.
- Monetización y CUP-R anti-P2W: especificado (doc 41), importes y viabilidad legal pendientes.


## Contratos y parámetros

- Doc 44: registro de valores LOCKED/PROVISIONAL/PENDING/DISABLED/APPROVED; importes/límites sin simulación quedan pendientes.
- Doc 45: contrato obligatorio de módulos, comandos, queries, eventos, seguridad, ledger, scheduler, offline, pruebas y rollback.
- Social, banca avanzada, radio y UX de resiliencia están SPECIFIED; no hay implementación ni pruebas E2E reportadas.
- Automatización diaria “Auditar NÉMESIS CUBA” creada; primer ciclo previsto para 2026-12-03 aproximadamente a las 19:00, horario flexible en America/Havana.


## Parámetros y contratos

Docs 44–45 están incorporados al índice. Los valores PENDING/DISABLED siguen bloqueando las funciones dependientes; ningún agente debe inventarlos. Cada módulo debe seguir el contrato estándar antes de pasar a implementación.


## Verificación final de coherencia

- Documento 02 armonizado con la conversión NEM→CUP-R restringida y separación Némesis Bank/BCN/Tesorería.
- Índice de docs depurado; queda una sola fuente canónica para banca (docs 04/37).
- Docs 36–45 presentes en el árbol por dominios; no hay implementación de estos sistemas.
- Cloudflare Pages investigado, no conectado; no existe cliente web construible ni backend de staging.
- La revisión diaria está activa, primera ejecución prevista 2026-12-03 a las 19:00 America/Havana.
- main verificado sin cambios; PR #12 sigue Draft.
