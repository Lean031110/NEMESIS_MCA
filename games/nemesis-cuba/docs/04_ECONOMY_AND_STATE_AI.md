# 04 — Economía, banca y Estado inteligente

## 1. Instituciones distintas

### Némesis Bank

Nombre de producto recomendado: **Némesis Bank**. Nombre institucional interno propuesto: **Banco Central Némesis (BCN)**.

Responsabilidades:
- Cuentas de los jugadores y organizaciones.
- Depósitos, transferencias, pagos, extractos y conciliación.
- Moneda del juego, reservas, liquidez y emisión autorizada.
- Mercado cambiario ficticio e infraestructura de pagos.
- Supervisión de límites bancarios y alertas de fraude.

### Tesorería del Estado

Entidad separada del banco:
- Recauda impuestos, tasas y multas confirmadas.
- Mantiene presupuesto anual y caja disponible.
- Paga salarios públicos, compras, transferencias y obras.
- Mantiene deuda, obligaciones y activos públicos.
- Publica informes del presupuesto y ejecución.

Un pago de impuesto mueve dinero de una cuenta del jugador a la cuenta de Tesorería mediante Némesis Bank. El Banco no “se queda” todos los impuestos ni la Tesorería crea dinero automáticamente.

## 2. Contabilidad obligatoria

Libro mayor de doble partida, append-only:
- Cada transacción tiene identificador único, fecha, autor/servicio, referencia, moneda, estado y clave de idempotencia.
- Cada asiento tiene como mínimo una línea débito y otra crédito.
- Por moneda, total débito = total crédito.
- Saldos visibles son proyecciones del libro, no campos editables libremente.
- Corregir un error con asiento reverso/compensatorio; nunca borrar el historial.
- Dinero se almacena como entero en unidades mínimas. Nada de float/double para cantidades monetarias.
- Conciliaciones automáticas detectan descuadres y bloquean la clase de operación afectada.
- Emisión y destrucción de moneda se contabilizan contra cuentas especiales de contrapartida y límites de política.

Invariantes: no transacciones duplicadas, no transferencias parciales, no saldo negativo salvo crédito explícito aprobado, no doble cobro de impuesto, no cobro retroactivo oculto.

## 3. Fuentes y sumideros

Fuentes legítimas:
- Nóminas respaldadas por producción/ventas o presupuesto.
- Venta de bienes y servicios.
- Contratos, recompensas y eventos con presupuesto definido.
- Intereses que correspondan a un instrumento y una obligación real del sistema.

Sumideros:
- Impuestos, alquileres, servicios, transporte y mantenimiento.
- Compras a NPC/proveedores y costes de producción.
- Comisiones, licencias, formación y trámites.
- Reparaciones, depreciación y costes de capital.

Cada fuente/sumidero debe tener propietario, regla, límite, frecuencia y cuenta contable. El dinero no aparece por un cron job sin contrapartida.

## 4. Estado algorítmico sin LLM

Nombre de sistema propuesto: **Núcleo de Gestión Estatal (NGE)**. No es un chatbot ni una mente consciente. Es un controlador económico compuesto por:
1. Sensores: precios, inventarios, oferta, demanda, salarios, desempleo, producción, recaudación, gasto, deuda, liquidez y desigualdad.
2. Estimador: calcula indicadores y detecta anomalías, con intervalos de confianza cuando el dato sea incierto.
3. Simulador de escenarios: prueba cambios en un entorno sombra antes de proponerlos.
4. Motor de reglas: verifica límites legales/de juego, umbrales, prioridades y cooldowns.
5. Optimizador/controlador: busca estabilidad, cobertura de servicios y sostenibilidad presupuestaria bajo restricciones.
6. Ejecutor: aplica políticas aprobadas y versionadas.
7. Auditor: registra inputs, decisión, versión, resultado esperado y resultado observado.

Técnicas a comparar: reglas deterministas, control de realimentación, optimización lineal/entera o heurística bajo restricciones y simulación multiagente. Elegir lo más simple que funcione. No introducir redes neuronales porque “suena a IA”.

## 5. Variables objetivo

Objetivos simultáneos, ponderados y con restricciones:
- Inflación y estabilidad de precios.
- Empleo y productividad.
- Acceso a bienes esenciales.
- Liquidez y capacidad de pago.
- Solvencia de Tesorería.
- Continuidad de servicios públicos.
- Equilibrio regional y movilidad.
- Concentración de mercado y riesgo sistémico.
- Satisfacción/retención sin manipulación psicológica.

No existe una única función objetivo perfecta. Documenta trade-offs y bandas; no optimices solo PIB o recaudación.

## 6. Restricciones de seguridad del NGE

- No puede editar código ni activar módulos sin aprobación de despliegue.
- No puede crear multas fuera de un catálogo y una infracción verificada.
- No puede alterar transacciones ya confirmadas.
- No puede cambiar tasas fuera de bandas y límites de variación definidos.
- No puede crear impuestos retroactivos.
- No puede dejar un servicio esencial sin financiación mínima sin registrar una crisis y escalar a revisión.
- No puede cambiar políticas con efecto inmediato a mitad de un periodo sin regla transitoria.
- Cada política tiene versión, fecha de vigencia, fórmula, objetivo, simulación previa, límite, explicación y condición de rollback.
- Toda acción excepcional requiere revisión del operador y registro.
- Operador humano puede pausar una política, pero no editar saldos sin auditoría.

## 7. ¿Puede un jugador hacerse más rico que el Estado?

No se debe prometer que el saldo bancario de la Tesorería siempre superará el dinero de cualquier jugador. Esa comparación confunde caja líquida con patrimonio total: el Estado también posee infraestructura, suelo, reservas, empresas y obligaciones. Un jugador puede tener más efectivo que la caja disponible de una institución sin que el Estado sea “más pobre” en términos patrimoniales.

Solución de diseño:
- Publicar patrimonio neto del sector público, caja, deuda, ingresos y gastos por separado.
- Controlar monopolios, concentración, riesgo sistémico y evasión con reglas generales y procesos de apelación.
- Evitar límites arbitrarios de riqueza y confiscaciones automáticas.
- Dar oportunidad de competir, no igualdad forzada de resultados.
- No conceder privilegios secretos a administradores o cuentas especiales.

## 8. Multas e impuestos

Cada impuesto debe declarar hecho imponible, base, fórmula, tasa, periodo, exenciones, cuenta receptora, fecha de vigencia, notificación y apelación. Cada multa debe declarar infracción, prueba, agente que la registra, fórmula/intervalo, fecha, vencimiento y proceso de impugnación.

La legislación cubana real es inspiración y fuente de investigación, pero el juego necesita reglas internas comprensibles y revisables. Nunca etiquetar una tasa ficticia como tasa legal cubana vigente.

## 9. Inversiones y mercado

Primera etapa: productos ficticios sencillos y transparentes, no dinero real:
- Depósitos/ahorro con interés claramente calculado.
- Bonos públicos simulados con plazo, cupón, riesgo de incumplimiento y reglas de pago.
- Acciones de empresas del juego cuando exista valoración contable suficiente.
- Divisas internas y mercado de bienes.

El motor de negociación debe especificar tipos de órdenes, prioridad precio-tiempo, spread, liquidez, límites, comisiones, suspensiones, mercado cerrado, circuit breakers, errores y reversos. Precio no equivale a valor garantizado; mostrar escenarios y riesgos. No copiar datos de bolsa real ni usar marcas reales sin licencia.

## 10. Pruebas económicas previas

Simular meses/años virtuales con:
- Población baja, media y alta.
- Entrada y salida masiva de jugadores.
- Aumento de precios de insumos, escasez y choques de transporte.
- Concentración de riqueza, monopolios y evasión.
- Quiebra de empleadores y bancos.
- Pérdida de liquidez de Tesorería.
- Diferentes tasas, impuestos y subsidios.
- Bots, arbitraje, duplicación de órdenes y abuso de reembolsos.

No lanzar economía si los tests no muestran estabilidad bajo perturbaciones razonables y conciliación contable exacta.
