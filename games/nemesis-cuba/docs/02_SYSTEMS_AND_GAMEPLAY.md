# 02 — Sistemas, módulos y mecánicas

## 1. Mapa de módulos

| ID | Módulo | Responsabilidad | Prioridad |
|---|---|---|---|
| CORE-01 | Host y contratos | Cargar módulos, permisos, eventos y configuración | Crítica |
| CORE-02 | Identidad | Cuentas, sesiones y seguridad | Crítica |
| CORE-03 | Personajes | Perfil, estado, atributos y progresión | Crítica |
| WORLD-01 | Geografía | País, provincias, municipios, ciudades, barrios y parcelas | Crítica |
| WORLD-02 | Movimiento | Posición, zonas, colisiones, interacción | Alta |
| WORLD-03 | Transporte | Rutas, horarios, billetes, costes y viajes | Crítica |
| TIME-01 | Reloj | Hora, calendario, tareas y eventos durables | Crítica |
| FIN-01 | Libro mayor CUP | Cuentas, asientos, saldos derivados y conciliación | Crítica |
| FIN-02 | Banco | Cuentas personales, depósitos, transferencias y pagos CUP | Crítica |
| FIN-03 | Tesorería | Presupuesto público, impuestos, deuda y gasto | Alta |
| FIN-04 | NEM premium | Recargas, recibos, consumo cosmético y reversos | Alta, bloqueado por gate legal |
| ECON-01 | Mercado | Bienes, precios, oferta, demanda y liquidez | Alta |
| ECON-02 | Inversiones | Instrumentos ficticios, órdenes y rentabilidad/riesgo | Posterior |
| LIFE-01 | Necesidades | Energía, hambre, higiene, descanso y estado general | Alta |
| LIFE-02 | Empleo | Vacantes, requisitos, contratos, turnos y nómina | Crítica |
| LIFE-03 | Formación | Estudios, credenciales y habilidades | Alta |
| LIFE-04 | Estado social | Ánimo, salud, reputación y estatus | Alta |
| HOME-01 | Parcelas y vivienda | Catastro, asignación única, compra, renta y construcción | Alta |
| HOME-02 | Hogar y familia | Permisos, convivencia, relaciones y visitas | Posterior |
| BIZ-01 | Negocios | Registro, compras, inventario, producción, ventas y empleados | Alta |
| CITY-01 | Servicios | Bancos, salud, mercados, escuelas y oficinas | Alta |
| GOV-01 | Estado algorítmico | Sensores, políticas, simulación, aplicación y auditoría | Alta |
| LAW-01 | Reglas y sanciones | Infracciones simuladas, evidencias, notificación y apelación | Alta |
| SOCIAL-01 | Red textual | Reels de texto, publicaciones, seguidores e interacción | Posterior |
| SOCIAL-02 | Recompensas | Recompensas CUP presupuestadas a creadores | Diferida |
| FUN-01 | Ocio | Dominó, juegos de salón, casino/lotería con gates | Diferida |
| STREET-01 | La Calle | Actividades clandestinas ficticias, riesgo y consecuencias | Diferida |
| WEB-01 | Portal y PWA | Noticias, FAQ, blog, estado, caché y cliente instalable | Crítica |
| PHONE-01 | Teléfono virtual | Apps, carpetas, widgets, personalización | Crítica |
| NOTIFY-01 | Notificaciones | Bandeja, vencimiento, acciones y novedades | Alta |
| ADS-01 | Anuncios | Comunicados, anuncios y campañas internas | Posterior |
| OPS-01 | Administración | Operación, soporte, métricas y auditoría | Crítica |

Los módulos se dividen por dominio, no por pantallas. El módulo de banco no calcula nóminas, el de empleo no escribe saldos directamente, el premium no acredita CUP y el social no crea recompensas sin presupuesto.

## 2. Empleo

Tipos a investigar: empleo público, empleo privado, trabajo por cuenta propia, cooperativas y empresas privadas; además de trabajos eventuales y autoempleo. Las categorías deben reflejar la legislación de referencia sin convertir el juego en un asesor jurídico.

Cada puesto define identificador, sector, municipio, empleador y plazas; requisitos de educación, habilidades, certificaciones y experiencia; turno, jornada, descanso y condiciones; salario bruto, periodicidad, deducciones de juego y salario neto; riesgos, reputación y ascensos; contrato, fechas y motivos de terminación; control de asistencia y política frente a ausencias.

Los jugadores empleadores pueden publicar vacantes cuando el negocio cumple requisitos, tiene plazas y puede respaldar la nómina. El anuncio declara puesto, requisitos, experiencia, formación, salario, ubicación, turno, plazas, vigencia y proceso de selección. Las vacantes no pueden ofrecer empleos inexistentes ni extraer datos personales. La ubicación del trabajador se valida según el contrato.

El empleo no crea dinero gratis: el salario debe estar respaldado por presupuesto público, ingresos del empleador o actividad económica simulada. Los salarios de NPC y vacantes reaccionan al sector, región, productividad y presupuesto.

## 3. Necesidades y tiempo personal

Modelo gradual:
- Energía/fatiga.
- Alimentación.
- Higiene.
- Salud/bienestar general.
- Estado de ánimo o estrés (atributo ficticio, no diagnóstico).
- Necesidad de descanso.

No conviertas necesidades en castigos que obliguen a estar conectado continuamente. Debe existir margen de tolerancia, notificaciones configurables y recuperación razonable offline.

### Siesta aprobada por el propietario

- Una siesta dura 30 segundos reales.
- Al completarse recupera una cantidad parcial de energía; no equivale a una noche completa.
- Es individual: no modifica, pausa ni acelera el reloj mundial, turnos, viajes ni cierres económicos.
- La cantidad recuperada, enfriamiento, usos y condiciones de interrupción se definirán mediante pruebas.
- Si el jugador se desconecta durante la siesta, el servidor resolverá el estado idempotentemente.

La definición ampliada de salud, alimentación, ánimo, reputación y estatus está en 14_CHARACTER_LIFE_HOME_FAMILY.md.

## 4. Vivienda, familia y visitas

Cada parcela tiene identificador, región, geometría, zonificación y disponibilidad. Un inmueble pertenece a una parcela y puede tener propietario, arrendatario, ocupantes, estado y obligaciones. La asignación es transaccional y exclusiva.

Operaciones: alquiler, compra, venta, depósito, mantenimiento, mejora, reforma, decoración y permisos. Se añaden tipos residenciales, decoración por habitaciones, hogar compartido, vínculos familiares voluntarios y visitas vecinales. Las relaciones, la entrada a viviendas y los aportes familiares requieren consentimiento y permisos explícitos.

Los detalles y protecciones se encuentran en 14_CHARACTER_LIFE_HOME_FAMILY.md. La simulación de menores queda pendiente de política de edad y salvaguardas.

## 5. Negocios y producción

Cada negocio tiene forma jurídica ficticia compatible con las formas económicas representadas, actividad de juego, propietario, empleados, inventario, proveedores, local, gastos, ingresos y obligaciones.

Ciclo: preparar caja y presupuesto; obtener materias primas; organizar turnos; producir/prestar servicio; exponer oferta; atender demanda; registrar ventas, costes, nóminas y tributos; cerrar periodo y actualizar indicadores.

La venta, entrega y cobro pueden exigir presencia en ciudad/provincia/local. Gestión remota solo si la acción y el contrato la permiten. La mercancía debe tener stock y procedencia. El cierre no fabrica beneficio fijo por poseer un negocio.

## 6. Banco, monedas, inversiones y rankings

CUP es la moneda principal ficticia del mundo, no dinero cubano real. NEM es premium, recargable mediante compra real, pero separada del ledger CUP y limitada a contenido cosmético/no productivo/no transferible. CUP-R es un saldo restringido que solo nace de la conversión unidireccional NEM→CUP-R en CADECA (NC-026/NC-055, documento 25); no hay conversión a CUP libre, retiro ni ventaja económica comprada. Las recargas permanecen bloqueadas hasta revisión legal y de proveedor.

Némesis Bank y Tesorería conservan responsabilidades separadas. Inversiones, acciones, bonos y divisas son instrumentos ficticios cerrados, sin conexión con mercados ni dinero real.

Rankings separados: patrimonio neto estimado, saldo bancario, ingreso legal por periodo, negocio, contribución fiscal, logros y participación. No mezclar facturación, saldo y patrimonio en una sola lista ni publicar datos privados.

Ver 15_CURRENCY_CUP_NEM_GAMBLING.md y 04_ECONOMY_AND_STATE_AI.md.

## 7. Servicios de ciudades y movilidad

La capa urbana incluye banco/agencia, policlínico/hospital según tamaño, farmacia/abastecimiento, seguridad simulada, mercados, escuelas, oficinas, transporte, parques y ocio.

El jugador camina tocando el mapa y puede entrar en lugares, tocar edificios y visitar vecinos con permiso. Viajes interurbanos: a pie en distancias cortas, guagua económica y lenta, carro propio más rápido con combustible/mantenimiento, y transporte particular más costoso. La duración depende de distancia, medio, esperas y condiciones; se calibra para no imponer esperas excesivas sin acelerar el reloj global.

Los bienes pueden costar menos donde se producen y más en otra provincia por demanda, transporte, escasez y almacenamiento. La diferencia debe surgir de costes y stock reales del juego. Ver 16_MOVEMENT_TRANSPORT_LOGISTICS.md.

## 8. Vida social, ocio y La Calle

Némesis Social usa publicaciones y reels textuales con plantillas; seguidores, likes, comentarios, compartir y feed recomendado; la monetización de creadores, si se aprueba, entrega CUP de un presupuesto de comunidad por audiencia auténtica y calidad, nunca por seguidores brutos ni por NEM.

Dominó multijugador casual; casino y lotería con apuestas quedan condicionados y apagados hasta revisión legal, de edad y plataforma. La Calle es ficción con mercancías inventadas, riesgos y consecuencias; no enseña delitos reales. Ver docs 17 y 20.

## 9. Teléfono, PWA, notificaciones y administración

El teléfono tiene apps principales fuera de carpetas, categorías dentro de carpetas, organización personalizada y diseño predeterminado restaurable. Widgets superiores muestran hora de Cuba, misiones, notificaciones, conexión y necesidades; otros widgets se activan solo cuando existan datos fiables.

La PWA cachea interfaz y contenido temporal, permite borradores offline y revalida cualquier acción en servidor. Las notificaciones ordinarias vencen a las 24 horas y pueden contener acciones que se revalidan. Los anuncios pueden mostrarse a pantalla completa con frecuencia limitada y etiqueta; las actualizaciones publican explicación e historial.

El panel de administración separa métricas de economía, actividad, seguridad, infraestructura y decisiones del Estado. Ver docs 18 y 19.
