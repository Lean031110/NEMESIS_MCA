# Índice y organización documental — NÉMESIS CUBA

Esta documentación conserva los documentos numerados históricos en la raíz para no romper enlaces y los organiza por dominios mediante carpetas. Antes de modificar una regla, localiza su fuente canónica aquí.

## Árbol lógico

- product/: visión, alcance, arquitectura de producto y monetización.
- gameplay/: personaje, misiones, eventos, relaciones y progreso.
- world/: mapa, ciudades, viviendas, energía y transporte.
- economy/: monedas, bancos, préstamos, comercio y monetización.
- social/: perfiles, amistades, grupos, feed, chat y fiestas.
- audio/: música, efectos, radio y licencias.
- ux/: pantallas, errores, conectividad, accesibilidad y tutorial.
- architecture/: servidor, motor, IA, NPC, dominio y contratos.
- operations/: despliegue, staging, operación y revisión diaria.
- status/: estado, checklist, decisiones de release y registro diario.
- research/: registro de fuentes y notas de investigación.

Los documentos numerados 01–35 permanecen en el nivel raíz para compatibilidad con enlaces históricos. Las carpetas por dominio agrupan las nuevas especificaciones 36–43 y sus índices; los documentos históricos no se duplican. La tabla indica la fuente canónica que el agente debe consultar y mantener.

## Fuentes canónicas por dominio

| Dominio | Documento principal |
|---|---|
| Visión y página pública | 01 y 28 |
| Sistemas y módulos | 02 y 13 |
| Arquitectura y stack | 03, 26, 27 y 32 |
| Economía, NEM, CUP-R y mercados | 25 y 31 |
| Banco, ahorro y préstamos | 04 y 37 |
| Mapa y ciudades | 05 y 28 |
| Cuentas, privacidad y confianza | 06, 19, 33 y 36 |
| Tiempo y scheduler | 07 |
| Despliegues modulares | 08 |
| Roadmap y aceptación | 09 y 42 |
| Investigación legal | 10 y research/SOURCES.md |
| QA y anti-exploit | 11, 19, 32 y 42 |
| Modelo de datos | 12 |
| Vivienda y energía | 30 |
| Misiones, eventos y elecciones | 29 |
| Transporte | 16 |
| Red social | 17 y 36 |
| Teléfono y notificaciones | 18 |
| Administración | 19 y 33 |
| Contenido/arte | 21 y 24 |
| Perfiles, amistades y comunidad | 36 |
| Banco, ahorro y préstamos | 37 |
| Radio y derechos musicales | 38 |
| Loading, conexión y errores | 39 |
| GitHub y previews | 40 |
| Monetización sin pay-to-win | 41 |
| Preparación de implementación | 42 |
| Parámetros y gates de configuración | 44 |
| Contratos e integración modular | 45 |
| Gobernanza/revisión diaria | 43 |
| Monetización y ingresos | 33 y 41 |
| Manuales | 34 |
| Auditoría global | 35 y 42 |
| Parámetros de economía/tiempo/servidor | 44 |
| Contratos de módulos y APIs | 45 |
| Estado diario | status/CURRENT_STATUS.md y status/DAILY_REVIEW_LOG.md |

## Precedencia

1. DECISION_LOG.md para decisiones aprobadas y su historial.
2. Documento canónico más reciente indicado en la tabla.
3. Documentos anteriores quedan como contexto; si contienen reglas contradictorias se corrigen o se etiquetan como supersedidos.
4. Backlog y propuestas no son decisiones aprobadas.
5. Fuentes externas se registran con fecha; no usar recuerdos de búsqueda como prueba vigente.

## Regla de estado

Especificado ≠ implementado ≠ verificado ≠ aprobado para producción. Utilizar status/42 y actualizar DAILY_REVIEW_LOG con evidencia.
