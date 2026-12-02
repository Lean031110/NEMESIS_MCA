# 15 — CUP, NEM, monetización y juegos de azar

> **Aviso de precedencia (2026-12-02): documento histórico parcialmente supersedido.** Las secciones antiguas que afirman que NEM no se convierte en ningún otro saldo ya no describen la regla vigente. NC-026 y el documento 25 establecen CUP libre, NEM y conversión unidireccional NEM→CUP-R mediante CADECA. El documento 31 desarrolla mercados; el 33, la solicitud manual de compra. Este documento se conserva para el historial de diseño, límites premium y revisión de apuestas. Ante cualquier conflicto prevalecen NC-026/NC-027, documentos 25, 31 y 33, y DECISION_LOG.


**Estado:** especificación conceptual para seguir diseñando. No autoriza procesar pagos ni lanzar apuestas.  
**Regla principal:** CUP y NEM son saldos distintos con funciones distintas.

## 1. CUP — moneda principal del mundo

CUP es el nombre de la moneda principal ficticia de NÉMESIS CUBA. Aunque usa las siglas de la moneda cubana, **no es CUP real, no representa dinero cubano, no tiene valor fuera del juego y no puede cambiarse por dinero real**. Esta aclaración debe aparecer en la tienda, banco, casino, reglas, anuncios de recarga y ayuda.

CUP sirve para salarios y pagos de trabajos simulados; compra/venta de bienes y servicios; alquiler, vivienda, transporte, combustible y mantenimiento; inventario, proveedores, estudios, trámites y servicios; negocios, comercio interprovincial y actividades de ocio autorizadas.

CUP se obtiene de actividad económica simulada y presupuestada. No se vende por dinero real ni se crea al completar una operación visual. Sus fuentes incluyen salario respaldado por empleador, venta real de producto del juego, contratos, recompensas con presupuesto y servicios NPC contabilizados. Sus sumideros incluyen consumo, transporte, costes, impuestos, mantenimiento y comisiones.

## 2. NEM — moneda premium recargable

NEM es una moneda premium semejante a “diamantes”. El jugador puede adquirir paquetes de NEM mediante una recarga pagada con dinero real, siempre que exista proveedor autorizado, disponibilidad territorial, medios de pago compatibles, revisión legal, términos claros y cumplimiento de las reglas de la plataforma de distribución.

**La recarga es una compra de contenido digital; no es inversión, depósito, ahorro financiero ni promesa de rentabilidad.** El diseño no debe promocionar NEM como activo financiero ni atribuirle un precio de reventa.

### Usos admitidos en el diseño
- Skins del teléfono, temas, marcos, emojis propios y paquetes de stickers.
- Ropa, accesorios, animaciones 2D y personalización visual del avatar.
- Decoración puramente estética de la casa.
- Plantillas tipográficas, efectos visuales y estilos de perfil/reels textuales.
- Elementos coleccionables no transferibles y sin rendimiento económico.
- Pase de contenido narrativo o cosmético, si los términos se explican con claridad.

### Usos prohibidos en el diseño

NEM no puede convertirse en CUP ni comprarse/venderse contra CUP; retirarse, transferirse a otros jugadores, regalarse por jugadores, venderse en mercado o convertirse en un activo externo; comprar salarios, experiencia económica, materias primas, stock, vehículos productivos, licencias rentables o propiedades que generen beneficios; pagar para aumentar la probabilidad de ganar en casino/lotería; comprar seguidores, likes, impresiones, comentarios, ranking, reputación, estatus social o alcance comercial; aumentar rendimiento de inversiones, intereses, dividendos, producción, nómina o ingresos de negocios; obtener préstamos, crédito o rendimiento por estar guardado.

La tienda premium no puede convertirse en vía indirecta de riqueza: tampoco puede vender un objeto revendible por CUP, reducir costes productivos o ahorrar una cantidad que pueda transformarse en beneficio económico.

## 3. Dos libros y dos circuitos separados

Mantener ledgers independientes:
- **Ledger CUP:** libro mayor de doble partida para la economía del mundo.
- **Ledger NEM:** libro de compras, créditos de recarga, consumos premium, ajustes, reversos y reembolsos.

No se realizan conversiones entre los dos. Los saldos visibles son proyecciones del libro correspondiente. Los registros de pagos incluyen identificador de proveedor, referencia de recibo, estado, importe, moneda de pago real, NEM acreditado, fecha y resultado de validación. No guardar datos completos de tarjetas ni credenciales del proveedor.

La acreditación de NEM ocurre solo después de verificar el recibo del servidor con el proveedor. No confiar en confirmaciones del navegador. Reintentos y webhooks deben ser idempotentes. Reembolsos y contracargos se registran como operaciones compensatorias, sin borrar el histórico. El saldo comprado no debe expirar; cualquier condición de devolución o consumo se revisa con la ley y el proveedor aplicables.

## 4. Límites y controles antiabuso de NEM

Los valores se decidirán por pruebas, no se inventan aquí:
- Topes de recarga por periodo (diario, semanal y mensual).
- Límites de importe por operación y número de compras.
- Confirmación explícita del coste y cantidad antes de pagar.
- Historial descargable de compras y consumos.
- Protección frente a doble clic, repetición y webhook duplicado.
- Retención temporal de operaciones de alto riesgo hasta validar el recibo.
- Detección de cuentas vinculadas usadas para abusar de promociones o reembolsos.
- Alertas de gasto configurable y pausa voluntaria de compras.
- No auto-recarga por defecto.
- Prohibir que moderadores o administradores acrediten NEM sin una operación compensatoria y motivo auditable.
- Revisar edad mínima y controles parentales antes de habilitar compras.

La tienda debe explicar precio real, cantidad de NEM, contenido recibido, restricciones, política de reembolso y que NEM no se puede retirar ni convertir en dinero. No usar diseños que induzcan compras accidentales.

## 5. Prevención de riqueza artificial

- El NEM nunca entra en la oferta monetaria de CUP.
- Los objetos NEM son no transferibles y no revendibles.
- No se pueden comprar negocios, inventarios, vehículos de trabajo ni inmuebles con NEM.
- No se venden ventajas de rendimiento, multiplicadores salariales ni energía ilimitada.
- Las promociones comerciales se pagan en CUP con presupuestos del negocio y límites, nunca con NEM.
- Los eventos premium conceden contenido visual/narrativo, no dinero o recursos productivos.
- No hay recompensa por recargar, referir compradores o gastar más.
- Las cuentas nuevas no pueden mover grandes cantidades de CUP a cuentas ajenas aunque una cuenta vinculada tenga NEM.

## 6. Casino, lotería y apuestas

El casino y la lotería se diseñan como ocio simulado, no como servicio de apuestas con dinero real.

Reglas obligatorias:
1. **Nunca aceptar NEM** en apuesta, boleto, ficha, entrada ni comisión de azar.
2. No permitir premios en dinero real, bienes físicos, tarjetas regalo, servicios externos, criptomonedas ni valores canjeables.
3. No permitir que CUP se compre con dinero real, NEM u otro pago.
4. No convertir resultados de casino/lotería en NEM.
5. Separar el historial de apuestas del historial de recargas.
6. Mostrar reglas, probabilidades, límites, cooldowns y resultado de cada ronda.
7. Usar límites de pérdida/tiempo configurables y pausas; evitar mensajes que presionen a recuperar pérdidas.
8. No dar crédito para apostar ni permitir cuentas nuevas que evadan límites.
9. El generador de resultados debe ser del servidor, con semillas y auditoría apropiadas; el cliente no determina el resultado.
10. Si el análisis legal o de distribución concluye que la función no está permitida, se sustituirá por juegos de salón sin apuestas.

La presencia de CUP no convierte automáticamente el casino en algo libre de regulación o de clasificación por edad. Las reglas de Apple distinguen apuestas simuladas y reales; sus directrices someten juegos de azar y loterías a revisión legal y condiciones específicas. Google Play también establece límites para apuestas con artículos comprados y premios de valor real. La distribución PWA no elimina la necesidad de verificar las leyes de los territorios donde se ofrezca el juego. Consultar las fuentes actuales antes de habilitar cualquier apuesta.

## 7. Disponibilidad de pagos y restricciones por territorio

La selección de proveedor no es una decisión puramente técnica. A fecha 2026-12-02, Stripe publica que prohíbe el uso de sus servicios para operaciones directas o indirectas con personas ubicadas, residentes o ciudadanas de Cuba. No debe proponerse Stripe como proveedor para usuarios/operaciones que entren en esa restricción ni intentar sortearla mediante país, entidad, domicilio o identidad falsos. La OFAC de EE. UU. aclara que ciertas operaciones de plataformas de pago relacionadas con Cuba pueden estar permitidas cuando son incidentales a una transacción autorizada, con excepciones y restricciones específicas; esto no equivale a una autorización general. Cada combinación de operador, comprador, banco, proveedor, territorio y transacción requiere revisión propia. Véase `research/EXPANSION_RESEARCH_2026-12-02.md` y `research/SOURCES.md`.

Hasta que no haya una vía de pago jurídicamente admisible y aceptada por el proveedor, las recargas NEM permanecen apagadas. No crear una entidad ficticia ni ocultar la ubicación del operador o comprador para intentar habilitarlas.

## 8. Decisiones pendientes

- Proveedor de pagos, territorios y moneda de cobro.
- Si las recargas NEM se habilitan en el MVP o solo tras la beta.
- Topes por edad, periodo y operación.
- Política de reembolso, fraude y contracargo.
- Si casino/lotería se mantienen, se convierten en modalidad sin apuestas o se excluyen.
- Edad mínima y clasificación final del juego.

Hasta resolverlas, NEM se mantiene en el diseño como moneda premium prevista, pero las compras y juegos de azar tienen feature flags apagados.
