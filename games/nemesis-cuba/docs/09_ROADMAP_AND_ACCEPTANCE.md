# 09 — Plan de trabajo y gates de aceptación

El desarrollo se realizará por fases pequeñas. No se construye todo al mismo tiempo. Cada fase deja una versión ejecutable, pruebas, documentación y criterio de salida.

| Fase | Entrega | Condición para avanzar |
|---|---|---|
| F0 | Investigación, GDD, leyes, mapas, arquitectura, costes y riesgos | Propietario aprueba diseño, licencias y alcance |
| F1 | Repositorio independiente, CI, entorno, seguridad, portal y cuentas | Alta/login, pruebas y backups verificables |
| F2 | País, provincias, municipios, mapa y viajes | 15 provincias + municipio especial conectados |
| F3 | Reloj, eventos, scheduler y offline progress | Reinicios y ticks sin duplicados |
| F4 | Libro mayor, Némesis Bank y Tesorería | Doble partida y conciliación exacta |
| F5 | Personaje, necesidades, empleo y formación | Contratos, turnos y nóminas reproducibles |
| F6 | Parcelas, viviendas e instituciones | Propiedad única y servicios funcionales |
| F7 | Negocios, inventarios, ventas y mercado | Ciclo de producción/venta rentable solo con demanda |
| F8 | Núcleo de Gestión Estatal | Política explicable, limitada, simulada y reversible |
| F9 | Inversiones, rankings y mercado avanzado | Órdenes auditables y pruebas de manipulación |
| F10 | Beta nacional, carga y operación gradual | SLO, recuperación y despliegue sin caída global probados |
| F11 | Chat provincial y expansión social | Moderación, reportes, privacidad y escalado aprobados |

## F0 — Lista de entregables obligatorios

- GDD validado.
- Matriz de requisitos.
- Investigación de tecnología con pruebas/benchmarks o hipótesis explícitas.
- Diagrama de arquitectura.
- Modelo de datos.
- Reglas contables y económicas.
- Especificación del Núcleo de Gestión Estatal.
- Especificación geográfica y fuentes/licencias.
- Estudio legal versionado.
- Threat model y privacidad.
- Modelo de hosting y coste en tres escenarios.
- Roadmap, riesgos, plan de pruebas y decisión de licencia.
- Revisión adversarial por alguien/agente que no escribió la propuesta.

## F1 — Base de plataforma

Incluye:
- CI y comprobaciones automáticas.
- Ambiente local reproducible.
- API y base de datos con migraciones.
- Sitio público con noticias FAQ y estado.
- Registro, login con username/correo y perfil.
- Telemetría agregada y panel de administración seguro.
- Observabilidad y backups restaurables.

## F2 — Mapa nacional

Gate mínimo:
- Todos los territorios aparecen y se pueden elegir.
- La ciudad inicial se carga y el personaje aparece.
- Hay al menos un nodo/servicio funcional por provincia/territorio.
- Existe viaje conectado entre cualquier origen y destino previstos.
- Las rutas usan datos atribuibles/licenciados.

## F4 — Economía

Gate mínimo:
- 100% de transacciones de prueba balancean por moneda.
- Reintentos no duplican transferencias.
- Conciliación cuadra.
- Emisión monetaria tiene contrapartida y límite.
- No hay mutación directa del saldo.
- El cierre de periodo se puede repetir sin duplicar cargos.

## F8 — Estado algorítmico

Gate mínimo:
- Cada decisión produce explicación y registro reproducible.
- Las políticas se prueban primero en sandbox.
- Cambios respetan límites y cooldowns.
- La política puede detenerse y revertirse.
- Ninguna multa se aplica sin evento, evidencia y proceso de reclamación.
- Se demuestra estabilidad ante escenarios adversos antes de activarla.

## F10 — Continuidad

Gate mínimo:
- Rolling deploy con dos instancias.
- Una instancia puede caer sin perder el mundo.
- WebSocket reconecta y recupera estado.
- Migración expand/contract se prueba.
- Restauración desde backup demostrada.
- Simulacro de caída de base de datos/cola completado.
- SLO de disponibilidad y presupuesto aprobados.

## Regla de salida

Una fase está terminada solo cuando sus criterios se ejecutaron y los resultados quedaron en un informe. “Código escrito”, “compila” o “parece funcionar” no son criterios suficientes.


## Roadmap armonizado con la ampliación NC-039 a NC-054

La secuencia detallada más reciente está en el documento 35. Para evitar que una lista antigua del roadmap contradiga las nuevas especificaciones, el orden de construcción recomendado queda así:

1. F0: coherencia de diseño, licencia, investigación legal, modelo económico y criterios de aceptación.
2. F1: benchmark del motor y escena 2D; identidad, PWA base, backend autoritativo, telemetría y Dashboard operativo mínimo.
3. F2: distrito compartido, fachadas, unidades de vivienda, interiores privados, movimiento y NPC cercanos.
4. F3: ledger CUP, banco, empleo, necesidades, cama/siesta/sofá y consumo básico.
5. F4: inventario, proveedores, Revolico, Mercado Estatal, escrow, impuestos inmobiliarios y primera cadena de suministro.
6. F5: transporte con viajes de hasta tres minutos, terminales, anuncios de ruta y minijuego opcional.
7. F6: vivienda inicial estatal, bodega semanal, correos/remesas y energía doméstica con circuito de apagón, factura y respaldo solar/batería.
8. F7: eventos, misiones, noticias, encuestas, manuales y moderación.
9. F8: elecciones de barrio/ciudad, servicios avanzados, educación, salud y redes sociales por fases.
10. F9: tienda NEM con solicitud manual y donaciones solo tras superar gate legal/proveedor/territorio/contabilidad.
11. F10: expansión de provincias/municipios, fábricas, flotas, turismo e internacionalización.

Esta secuencia no obliga a construir todos los módulos en una sola entrega. Cada etapa conserva gates independientes y solo se activa cuando sus contratos y pruebas estén listos.
