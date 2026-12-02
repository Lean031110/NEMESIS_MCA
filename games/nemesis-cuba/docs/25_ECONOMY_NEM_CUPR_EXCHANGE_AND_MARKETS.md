# 25 — CUP, NEM, CUP-R, CADECA y mercados

**Estado:** propuesta de rediseño; reemplaza la regla de no conversión de NC-016.

## 1. Tres saldos
| Saldo | Origen | Uso | Transferencia/retiro |
|---|---|---|---|
| CUP libre | trabajo, producción, contratos y recompensas | economía general | P2P limitado; nunca retiro |
| NEM | compra real aprobada | catálogo premium y conversión | no P2P ni retiro |
| CUP-R | conversión NEM en CADECA | catálogo restringido | no P2P ni retiro |

Todos son saldos ficticios internos. La compra NEM es una transacción real independiente, sujeta a elegibilidad de proveedor, territorios, edad, impuestos, reembolsos y distribución.

## 2. CUP-R
Saldo denominado en CUP, pero restringido por categoría. Usos posibles: determinados servicios NPC, transporte seleccionado, trámites ficticios y catálogo estatal de conveniencia. Prohibido: salarios, impuestos, apuestas, préstamos, capital empresarial, inventario revendible, alquileres que generen renta, transferencia P2P o conversión inversa. Lista pública y versionada.

## 3. Tasa NEM→CUP-R
Fórmula visible: CUP-R recibido = NEM convertidos × tasa vigente − spread/fee publicado. No representa tipo de cambio de CUP cubano ni valor fuera del juego.

Automática: cesta fija de bienes NPC, índice de poder adquisitivo CUP, promedio móvil de 7 días, banda de variación, límites por cuenta/periodo, spread visible y revisión de reservas/consumo CUP-R. El saldo total de CUP no puede ser la única variable.

Manual: dos aprobadores, motivo, vigencia, aviso y auditoría. Sin retroactividad. CADECA de todas las ciudades consulta servicio central para evitar arbitraje local. Cotización con TTL, idempotencia y asiento contable atómico.

## 4. Compra NEM
Orden pendiente → proveedor → webhook firmado → verificación de firma/importe/moneda/cuenta/estado/no-replay → acreditación única → recibo. Reembolso/chargeback produce asiento compensatorio, nunca edición directa. Función apagada hasta aprobación legal/proveedor/canal. No ocultar ubicación o beneficiario real.

## 5. Premium y balance
NEM puede comprar ropa, accesorios, peinados, gestos, stickers, temas, prestigio visual, interiores, fachadas y vehículos de exhibición. Casas y carros premium no generan renta, producción, carga, velocidad sustancial, probabilidades ni acceso exclusivo a recursos. Buffs solo cosméticos o comodidad no competitiva. Un buff que altere energía, salud, salario, producción, velocidad laboral o combate sería ventaja pagada y requiere aprobación aparte; recomendación: excluirlo.

## 6. CADECA
Servicio físico del mundo conectado a cotizador nacional: tasa, spread, límites, categorías permitidas, conversor, confirmación, recibos, historial y estado. No es banco real ni caja de efectivo.

## 7. Mercado nacional
- Clasificados tipo Revolico: anuncios estructurados de venta/alquiler; no mueve saldos.
- Mercado P2P: listing único, stock reservado, escrow CUP, entrega, disputa y reputación.
- Compra estatal/NPC: presupuesto, necesidad, calidad, almacén y precio de referencia finitos.
- Alquiler: contrato, activo, periodo, tarifa, depósito, condiciones, daños, mantenimiento, cancelación y devolución.

Publicación social enlaza listing único, no crea una segunda oferta. Sin fotos de usuario en la fase textual inicial.

## 8. Negocios y cadenas
Regla ficticia de progresión: TCP inicia con máximo 3 locales/negocios activos. Para ampliar, exige contabilidad estable, impuestos, capital, empleados, reputación, plan y formación, y conversión a MiPyME ficticia. Actividades técnicas requieren título o responsable cualificado. No representa automáticamente legislación cubana real. Cadenas son matrices con sucursales, inventario, plantilla, gerente y resultados locales/consolidados. Oferta por ciudad/provincia depende de demanda, infraestructura y recursos.

## 9. Trading futuro
Nombre provisional para unidad de cuenta de inversión: **NÉX (Nexo de Inversión)**. Alternativa NVC (Némesis Valor). Ficticia, no cripto, no convertible a NEM/CUP-R ni dinero real, sin retiro. Mercado simulado de acciones/bonos solo después de ledger, tesorería y antifraude.

## 10. Métricas
Ledger de doble partida; emisión/destrucción por motivo; concentración de riqueza; velocidad; índice de precios; stock; diferencia regional; volumen CUP-R por categoría; fraude/reversos/disputas. La IA propone política versionada; un servicio transaccional ejecuta con límites y asientos.

## 11. Precedencia y mercados formales/informales

La economía de tres saldos de este documento es canónica. Documento 15 queda como historial cuando contradiga la conversión NEM→CUP-R.

Revolico es exclusivamente el mercado de clasificados informales de jugadores: publicación y negociación a precio del vendedor, con stock real, reserva, escrow, entrega y disputa. El Mercado Estatal es una app distinta: la administración virtual publica convocatorias con precio fijo, cantidad máxima, condiciones de calidad, lugar de entrega y presupuesto. El Estado solo compra lo presupuestado y necesario.

Las cadenas productivas conectan jugadores y empresas en cada etapa: productores, proveedores, transportistas, almacenes, transformadores, comercios y consumidores. Los servicios estatales (electricidad, infraestructura, bancos, terminales, permisos y compra pública) afectan a toda la cadena, pero no eliminan la actividad privada ni garantizan compras infinitas. Proveedores NPC y reservas de emergencia reducen el riesgo de bloqueo si un jugador se desconecta. Véase documento 31.

Toda transmisión exitosa de vivienda incorpora el impuesto de propiedad definido en documento 30. Bodega y remesas tienen calendarios y límites en documento 31.
