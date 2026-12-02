# Registro de decisiones — NÉMESIS CUBA

Las decisiones provisionales no se convierten en definitivas hasta que exista evidencia y aprobación cuando corresponda.

| ID | Fecha | Decisión / requisito | Estado | Motivo / siguiente paso |
|---|---|---|---|---|
| NC-001 | 2026-12-02 | Mantener NÉMESIS CUBA en un directorio y rama separados dentro de NEMESIS_MCA durante la fase de documentación | Aprobada para documentación | No mezclarlo con el código ni las hipótesis de NÉMESIS MCA |
| NC-002 | 2026-12-02 | Antes de implementar el videojuego, resolver la licencia y crear/migrar a un repositorio independiente | Obligatoria / pendiente de ejecución | El repo padre usa PolyForm Strict para software |
| NC-003 | 2026-12-02 | Mundo nacional compartido con 15 provincias y municipio especial | Provisional | Verificar lista completa de municipios y datos primarios |
| NC-004 | 2026-12-02 | Plataforma inicial navegador, mobile-first | Provisional | Comparar stack, coste y rendimiento móvil |
| NC-005 | 2026-12-02 | Motor propio de reglas/economía; reutilizar bibliotecas maduras de infraestructura | Aprobada como principio | Reduce riesgo sin renunciar a sistemas originales |
| NC-006 | 2026-12-02 | Estado inteligente inicial determinista y no basado en LLM | Aprobada como principio | Auditoría y reproducción de decisiones |
| NC-007 | 2026-12-02 | Separar Banco Central Némesis y Tesorería estatal | Aprobada como principio | Claridad contable y fiscal |
| NC-008 | 2026-12-02 | Hora de juego 1:1 y presentación con America/Havana | Provisional, propietaria solicitada | Resolver descanso comprimido sin acelerar reloj global |
| NC-009 | 2026-12-02 | Módulos con contratos versionados, flags, migraciones expand/contract y rolling deploy | Aprobada como objetivo | No prometer cero downtime con una sola instancia |
| NC-010 | 2026-12-02 | Primera fase no incorpora chat por provincia | Aprobada por alcance | Diseñar contratos y añadir después de seguridad/moderación |
| NC-011 | 2026-12-02 | Los instrumentos de inversión iniciales son ficticios y no se conectan a dinero real | Aprobada como salvaguarda | No confundir inversión simulada con servicios financieros |
| NC-012 | 2026-12-02 | El username es el identificador público; nombre completo/teléfono se mantienen privados | Aprobada | Datos personales solo con finalidad y acceso restringido |
| NC-013 | 2026-12-02 | La presentación del mundo será 2D; la proyección/cámara concreta se decidirá mediante prototipo y benchmark | Aprobada | No desarrollar renderizado 3D |
| NC-014 | 2026-12-02 | La siesta dura 30 segundos reales, recupera energía parcialmente y no adelanta el reloj mundial | Aprobada | Definir magnitud, enfriamiento y límites mediante balanceo |
| NC-015 | 2026-12-02 | Username y correo son obligatorios; nombre completo y teléfono son privados y solo se recopilan si existe necesidad justificada | Aprobada | Minimización, finalidad y acceso restringido |
| NC-016 | 2026-12-02 | CUP es la moneda principal ficticia del mundo; NEM es premium y se prevé recargarla mediante compra real, con ledger separado y usos no productivos | Requisito de diseño aprobado; pagos bloqueados | NEM no se convierte en CUP, no se transfiere ni se apuesta. Falta validar proveedor, territorios, edad, términos y distribución |
| NC-017 | 2026-12-02 | El personaje tendrá salud, energía, alimentación, ánimo, reputación y estatus social diferenciados | Requisito de diseño aprobado | Definir escalas y balance sin castigar desconexión ni convertir estatus en compra |
| NC-018 | 2026-12-02 | Movimiento por mapa táctil, visitas y transporte interurbano con guagua, carro propio y particular | Requisito de diseño aprobado | Validar presencia en servidor, tiempos por distancia, combustible, mantenimiento y coste |
| NC-019 | 2026-12-02 | Comercio entre provincias con precios regionales influenciados por origen, demanda y logística | Requisito de diseño aprobado | Evitar arbitraje fácil con costes, stock, carga, tiempo y trazabilidad |
| NC-020 | 2026-12-02 | Red social textual con reels, publicaciones, interacción, promoción y recompensas a creadores | Requisito de diseño aprobado; monetización pendiente | Recompensas CUP presupuestadas por audiencia auténtica; no pagar por seguidores brutos ni alcance comprado con NEM |
| NC-021 | 2026-12-02 | La Calle, casino, lotería y dominó forman parte del diseño de ocio/bajo mundo | Requisito conceptual aprobado; casino/lotería bloqueados | Priorizar dominó casual; juegos de azar requieren gate legal/edad/plataforma; jamás usar NEM ni premios reales |
| NC-022 | 2026-12-02 | PWA instalable con caché local temporal, bandeja de notificaciones de 24 horas y sincronización segura | Requisito de diseño aprobado | El servidor conserva autoridad; acciones económicas y apuestas no funcionan offline |
| NC-023 | 2026-12-02 | Teléfono con carpetas reordenables, modo predefinido/personalizado y widgets configurables | Requisito de diseño aprobado | Apps esenciales accesibles; widgets solo muestran fuentes de datos implementadas |
| NC-024 | 2026-12-02 | Panel de administración con estadísticas, auditoría y herramientas de decisión; anuncios y avisos de actualización explicados | Requisito de diseño aprobado | RBAC, doble control en acciones de alto riesgo y anuncios con límites de frecuencia |
| NC-025 | 2026-12-02 | Avatar personalizable, distintos tipos de vivienda, decoración interior y hogares/familias voluntarios | Requisito de diseño aprobado | Propiedad única, permisos, privacidad; menores/parentalidad quedan bloqueados hasta política de salvaguarda |

## Decisiones aún pendientes del propietario o de evidencia

1. Proyección/cámara concreta dentro de 2D: cenital u oblicua/isométrica.
2. Edad mínima, política de menores y clasificación por edades.
3. Nombre institucional final del banco.
4. Si habrá más de un personaje por cuenta.
5. Proveedor, territorios, método de pago, topes y política de devolución para recargas NEM; revisar restricciones específicas de proveedores como Stripe y normativa aplicable. No usar datos de ubicación/entidad falsos para sortearlas.
6. Confirmar que la tienda NEM se mantendrá solo cosmética/no productiva.
7. Si casino/lotería se mantienen como apuestas CUP ficticias, se convierten en juegos sin apuesta o se excluyen tras revisión legal.
8. Presupuesto y fórmula de recompensas CUP para creadores.
9. Parámetros de viaje, combustible, mantenimiento y fatiga.
10. Frecuencia máxima, segmentación y formatos de anuncios de pantalla completa.
11. Tipos, precios y disponibilidad de viviendas y vehículos.
12. Duración y condiciones de restricciones para cuentas nuevas.
13. Presupuesto mensual máximo y objetivo de concurrencia.
14. Licencia del nuevo repositorio y política de contribuciones.
15. Fidelidad geográfica: mapa navegable completo vs distritos detallados progresivamente.
16. Parámetros de siesta: recuperación exacta, enfriamiento y límites.

Las decisiones NC-016 a NC-025 autorizan especificar y planificar; no autorizan implementación, cobros, despliegue o lanzamiento de funciones bloqueadas.
