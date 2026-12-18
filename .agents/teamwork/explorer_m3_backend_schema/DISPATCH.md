## 2026-12-01T17:07:34Z

From: `21bf12be-0ab1-413a-9894-5cc4215bee35`
Role: `explorer_m3_backend_schema` (`teamwork_explorer`)

TASK (`M3_checkout_wompi_tz` — Focus 1: `Venta` Shipping Fields + Migration `0021` + Checkout/Cart Preservation Backend):
1. `P0-01` (`Venta` Shipping Address Persistence):
   - Inspect `autenticacion/models.py`, `autenticacion/migrations/`, `autenticacion/serializers.py`, `autenticacion/compras.py`, `autenticacion/views.py`, `autenticacion/vistas_reportes.py`, `autenticacion/tests.py`.
   - Design migration `0021_*`: exact fields on `Venta` (`envio_nombre`, `envio_telefono`, `envio_direccion`, `envio_apto`, `envio_ciudad`), types/lengths/defaults, validation rules when cart contains physical products vs tour-only purchases, how shipping data is returned in provider dispatch (`GestionLogisticaProveedorAPIView` / `ExportarDespachoProveedorAPIView`) and tourist order views.
2. `P0-02` (Backend Cart Preservation & Wompi Retry/Confirm):
   - Inspect `autenticacion/compras.py`, `autenticacion/wompi.py`, `autenticacion/views.py`, `autenticacion/models.py`.
   - Determine how `procesar_compra` currently clears `Items` (cart) immediately on checkout even when `estado_pago == 'Pendiente'` (Wompi), design how to preserve `Items` while `estado_pago == 'Pendiente'` (or clear `Items` upon `Pagado`/`Simulado` confirmation in `wompi.py` / `compras.py`) AND prevent duplicate/stale pending orders when retrying checkout. Also check `liberar_pedido` / `expirar_pedidos` interaction with pending orders and stock reservations.
3. Propose specific unit/integration tests to add to `autenticacion/tests.py`.
