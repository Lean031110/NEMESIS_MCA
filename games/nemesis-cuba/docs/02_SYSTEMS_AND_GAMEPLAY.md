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
| FIN-01 | Libro mayor | Cuentas, asientos, saldos derivados y conciliación | Crítica |
| FIN-02 | Banco | Cuentas personales, depósitos, transferencias y pagos | Crítica |
| FIN-03 | Tesorería | Presupuesto público, impuestos, deuda y gasto | Alta |
| ECON-01 | Mercado | Bienes, precios, oferta, demanda y liquidez | Alta |
| ECON-02 | Inversiones | Instrumentos ficticios, órdenes y rentabilidad/riesgo | Posterior |
| LIFE-01 | Necesidades | Energía, hambre, higiene, descanso y estado general | Alta |
| LIFE-02 | Empleo | Vacantes, requisitos, contratos, turnos y nómina | Crítica |
| LIFE-03 | Formación | Estudios, credenciales y habilidades | Alta |
| HOME-01 | Parcelas y vivienda | Catastro, asignación única, compra, renta y construcción | Alta |
| BIZ-01 | Negocios | Registro, compras, inventario, producción, ventas y empleados | Alta |
| CITY-01 | Servicios | Bancos, salud, mercados, escuelas y oficinas | Alta |
| GOV-01 | Estado algorítmico | Sensores, políticas, simulación, aplicación y auditoría | Alta |
| LAW-01 | Reglas y sanciones | Infracciones simuladas, evidencias, notificación y apelación | Alta |
| WEB-01 | Portal público | Noticias, FAQ, blog, estado, anuncios y acceso | Crítica |
| SOCIAL-01 | Relaciones | Amistades, grupos, reputación y actividades | Posterior |
| CHAT-01 | Chat provincial | Salas por provincia, moderación y reportes | Diferida |
| OPS-01 | Administración | Operación, soporte, métricas y auditoría | Crítica |

Los módulos se dividen por dominio, no por pantallas. Por ejemplo, el módulo de banco no debe calcular nóminas, y el módulo de empleo no debe escribir saldos directamente.

## 2. Empleo

Tipos a investigar: empleo público, empleo privado, trabajo por cuenta propia, cooperativas y empresas privadas; además de trabajos eventuales y autoempleo. Las categorías deben reflejar la legislación de referencia sin convertir el juego en un asesor jurídico.

Cada puesto define:
- Identificador, sector, municipio, empleador y plazas.
- Requisitos de educación, habilidades, certificaciones y experiencia.
- Turno, jornada, descanso y condiciones.
- Salario bruto, periodicidad, deducciones legales del juego y salario neto.
- Riesgos, reputación y posibilidades de ascenso.
- Contrato, fecha de inicio/fin, periodo de prueba si procede y motivos de terminación.
- Control de asistencia y política frente a ausencias.

El empleo no debe crear dinero gratis: el salario debe estar respaldado por presupuesto público, ingresos del empleador o actividad económica simulada. Los salarios de NPC y vacantes deben reaccionar al sector, región, productividad y presupuesto.

## 3. Necesidades y tiempo personal

Modelo gradual y comprensible:
- Energía/fatiga.
- Alimentación.
- Higiene.
- Salud/bienestar general.
- Estado de ánimo o estrés (opcional, no diagnóstico médico).
- Necesidad de descanso.

No conviertas necesidades en castigos que obliguen a estar conectado continuamente. Debe existir un margen de tolerancia, notificaciones configurables y recuperación razonable offline.

### Siesta aprobada por el propietario

- Una siesta dura **30 segundos reales**.
- Al completarse recupera una cantidad **parcial** de energía/fatiga; no equivale a una noche completa ni repone automáticamente todas las necesidades.
- La acción es individual: no modifica, pausa ni acelera el reloj mundial, los turnos de otros jugadores, los viajes ni los cierres económicos.
- La cantidad recuperada, el enfriamiento, el número de usos y las condiciones de interrupción se definirán mediante pruebas de balanceo y controles antiabuso antes de implementarse.
- Si el jugador se desconecta durante la siesta, el servidor resolverá el estado de forma consistente e idempotente; el cliente no podrá conceder energía por su cuenta.

## 4. Vivienda y parcelas

- Cada parcela tiene un identificador, región, geometría, zonificación y disponibilidad.
- Un inmueble pertenece a una parcela y puede tener propietario, arrendatario, ocupantes, estado y obligaciones.
- La asignación de parcela debe ser transaccional y exclusiva.
- Operaciones: alquiler, compra, venta, depósito, mantenimiento, mejora, reforma y permisos.
- No permitir que una escritura, contrato o pago parcial cree una propiedad duplicada.
- La economía decide precios de suelo y alquiler por localización, servicios, estado, disponibilidad y demanda.
- Las restricciones legales reales se estudian; las reglas jugables se publican como reglas del juego.

## 5. Negocios y producción

Cada negocio tiene forma jurídica ficticia compatible con las formas económicas representadas, licencia/actividad de juego, propietario, empleados, inventario, proveedores, local, gastos, ingresos y obligaciones.

Ciclo de negocio:
1. Preparar caja y presupuesto.
2. Obtener materias primas o mercancía.
3. Organizar turnos y personal.
4. Producir o prestar servicio.
5. Exponer oferta y precios.
6. Atender demanda de jugadores y NPC.
7. Registrar ventas, costes, nóminas, pérdidas y tributos.
8. Cerrar periodo y actualizar indicadores.

Los cierres horarios pueden liquidar ventas ya realizadas y producción contratada; no deben fabricar un beneficio fijo por simplemente poseer una tienda.

## 6. Banco, inversiones y rankings

Némesis Bank ofrece cuentas personales, extractos, transferencias internas, depósitos, pagos, préstamos solo si existe un modelo de solvencia probado, y productos de ahorro. Las operaciones tienen límites, comisiones y trazabilidad.

Instrumentos de inversión futuros:
- Bonos públicos del mundo del juego.
- Participaciones en empresas ficticias.
- Fondos/cestas de activos simulados.
- Divisas ficticias del juego.
- Materias primas y contratos de mercado simulados.

Cada instrumento requiere precio, riesgo, reglas, liquidez, horario de negociación, costes, límites y método de valoración. No prometer beneficios; no usar dinero real ni datos de bolsas reales como si fueran ofertas del juego.

Rankings separados y explicables:
- Mayor patrimonio neto estimado.
- Mayor saldo bancario.
- Mayor ingreso legal por periodo.
- Negocio con mayor facturación/beneficio.
- Mayor contribución fiscal acumulada.
- Logros, empleo, vivienda y participación.

No mezclar saldo, patrimonio, facturación e impuestos en una sola lista. Publicar solo datos de juego y respetar privacidad.

## 7. Servicios de ciudades

La capa de servicios debe incluir progresivamente:
- Banco/agencia o terminal bancaria.
- Policlínico y hospital según tamaño urbano.
- Farmacia/abastecimiento sanitario simplificado.
- Policía/autoridad de seguridad simulada.
- Mercado, tiendas y puntos de abastecimiento.
- Escuelas, centros de formación y universidades donde proceda.
- Transporte, terminales y estaciones.
- Oficinas administrativas y servicios de vivienda.
- Parques, espacios culturales, deporte y ocio.

No todas las ciudades tienen por qué ofrecer el mismo nivel. La calidad, capacidad, distancia y presupuesto local importan. Sin embargo, cada provincia debe tener un centro de servicios funcional en la primera versión nacional.

## 8. Eventos y contenido

Eventos periódicos: ferias, campañas de empleo, mantenimiento de infraestructura, interrupciones de suministros, temporadas, eventos culturales y emergencias ficticias. Deben salir de un catálogo moderado y de reglas transparentes, no de random infinito.

El módulo de chat se deja para una fase posterior. Desde ahora se reservan contratos de identidad, canales, moderación, reportes, sanciones, retención y anti-spam para que no haya que rediseñar el núcleo más tarde.
