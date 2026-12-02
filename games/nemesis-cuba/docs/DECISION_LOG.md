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
| NC-016 | 2026-12-02 | CUP es la moneda principal ficticia; NEM premium con usos inicialmente no productivos | **Supersedida por NC-026** | Se conserva el historial; el nuevo modelo de tres saldos se define en NC-026 y documento 25 |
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

| NC-026 | 2026-12-02 | Rediseñar economía en CUP libre, NEM premium y CUP-R restringido; permitir conversión unidireccional NEM→CUP-R en CADECA virtual | Requisito de diseño aprobado; pagos apagados | CUP-R no se transfiere ni retira y solo compra categorías permitidas; no hay CUP→NEM ni CUP-R→CUP |
| NC-027 | 2026-12-02 | Tasa NEM→CUP-R variable, con modo automático o manual auditado | Diseño aprobado; fórmula pendiente de simulación | Índice de cesta y poder adquisitivo, promedio móvil, límites, spread, doble aprobación manual y sin retroactividad |
| NC-028 | 2026-12-02 | Estilo Costumbrismo Pixel Caribeño y cámara top-down oblicua 3/4 para prototipo | Dirección aprobada para benchmark | Tile lógico 16×16, personajes 16×32 aproximados, pixel-perfect; arte original sin copiar juegos de referencia |
| NC-029 | 2026-12-02 | Phaser 4 + TypeScript como candidato principal web; Godot 4 como comparador | Provisional | Benchmark obligatorio en Android real antes de fijar motor |
| NC-030 | 2026-12-02 | NPC nacionales simulados por niveles y motor de IA estatal determinista/event-driven | Principio aprobado | NPC cercanos detallados, ciudad por eventos y población nacional agregada; políticas versionadas y auditables |
| NC-031 | 2026-12-02 | Clima por provincia con fuente oficial, simulación o override manual | Requisito de diseño aprobado | INSMET como fuente primaria a validar; TTL, fallback y no presentar datos obsoletos como actuales |
| NC-032 | 2026-12-02 | Progresión empresarial ficticia: TCP comienza con hasta 3 negocios; ampliar exige hitos y cambio de categoría MiPyME | Requisito de diseño aprobado | Regla lúdica, no afirmación legal; títulos/responsable cualificado para actividades técnicas |
| NC-033 | 2026-12-02 | Clasificados tipo Revolico, mercado P2P con escrow, compra estatal finita y alquiler de activos | Requisito de diseño aprobado | Listing único, stock reservado, contratos y ledger; evitar estafa y doble venta |
| NC-034 | 2026-12-02 | Edad inicial 18–25, relaciones consentidas, familia NPC y sucesión de personaje | Diseño aprobado; parámetros pendientes | Un año por dos días es hipótesis de prototipo; la cuenta persiste tras muerte del personaje |
| NC-035 | 2026-12-02 | Ruleta gratuita, recompensas diarias, referidos por hitos, encuestas/eventos y reportes de emergencia | Requisito de diseño aprobado | Premios CUP presupuestados, sin compra de giros premium, controles anti-farming y revisión de reportes |
| NC-036 | 2026-12-02 | Robos ficticios entre jugadores limitados a CUP libre en posesión, con máximo 30% por incidente y cooldown | Diseño conceptual aprobado; balance pendiente | No afecta banco/NEM/CUP-R; protección de novatos, zonas seguras, evidencia, denuncia, apelación y anti-acoso |

## Decisiones aún pendientes del propietario o de evidencia

1. Confirmar la fórmula de tasa, límites y categorías CUP-R permitidas tras simulación económica.
2. Decidir si casas/coches premium pueden tener diferencias funcionales pequeñas; recomendación: no dar ventajas económicas o competitivas.
3. Proveedor, territorios, método de pago, edad, topes y política de devolución para NEM; revisar restricciones y no usar datos falsos.
4. Edad mínima y política de menores; romance solo entre personajes adultos.
5. Motor definitivo tras benchmark Phaser 4 vs Godot 4 en móviles objetivo.
6. Ritmo de envejecimiento y sucesión; dos días por año es hipótesis de prueba.
7. Catálogo CUP-R, presupuesto de recompensas, límites de ruleta y referidos.
8. Fórmula de robo, cooldown, probabilidad de detección, zonas seguras y sanciones.
9. Disponibilidad, licencia y método de ingestión de datos INSMET.
10. Provincias/ciudades y densidad de interiores del primer vertical slice.
11. Presupuesto mensual y concurrencia objetivo.
12. Licencia del nuevo repositorio y política de contribuciones.

NC-016 a NC-025 siguen como historial/requisitos previos. NC-026 a NC-036 autorizan especificación y prototipos de validación, no pagos, despliegue ni activación de funciones bloqueadas.
