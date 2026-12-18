# Handoff Report — `reviewer_m3_2` (M3 Focus 2 Review & Adversarial Challenge)

**Verdict**: **APPROVE**

**Scope**: Independent review and adversarial challenge of `M3_checkout_wompi_tz` Focus 2:
1. Backend operational `Pagado` queries, `envio` exposure/exports, and `America/Bogota` TZ replacements across `autenticacion/views.py`, `autenticacion/vistas_reportes.py`, `autenticacion/vistas_experiencias.py`, `autenticacion/vistas_recorridos.py`, `autenticacion/serializers.py`, `autenticacion/serializers_productos.py`, `autenticacion/management/commands/seed_paquetes.py`, and `autenticacion/management/commands/seed_ventas.py` (cross-checked against `compras.py`, `schemas.py`, `wompi.py`, `vistas_pagos.py`, `models.py`, `operaciones_pedidos.py`, `tests.py`).
2. Frontend `P0-01`, `P0-02`, and `P0-05` implementation and backend <-> frontend contract alignment across `frontend_project/src/views/pago.vue`, `frontend_project/src/utils/fechaColombia.js`, `frontend_project/src/composables/recorridos/almacenOffline.js`, `frontend_project/src/views/carrito.vue`, `frontend_project/src/views/detalle-paquete.vue`, `frontend_project/src/views/mis-reservas.vue`, and `frontend_project/src/views/mis-productos.vue` (cross-checked against `useCarrito.js`, `router/index.js`, `VentasProveedor.vue`).

---

## 1. Observation

### 1.1 Verification Commands Executed Directly
- `git rev-parse --abbrev-ref HEAD`: `docs/mej-005-pagos`
- `git rev-parse main`: `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (untouched; no repo source files modified during review)
- `python3 scripts/versionamiento.py check`: `Versión consistente: 5.28.1` (exit `0`)
- `python3 -m unittest discover -s tests -v`: `Ran 22 tests in 6.341s — OK` (exit `0`)
- `ast.parse` across all 72 `.py` files in `amazoniaviva/` and `autenticacion/`: `AST OK: 72 files` (exit `0`)
- TZ regression grep (`timezone\.now\(\)\.date\(\)|tz\.now\(\)\.date\(\)|date\.today\(\)|\.fecha\.date\(\)|fecha_subida\.strftime|venta\.fecha\.strftime|datetime\.date\.today` across `amazoniaviva/` and `autenticacion/`, excluding `migrations/` and `tests.py`): `0` matches.
- Frontend `JSON.parse` grep across the 7 owned frontend files: only `pago.vue:34` (inside `safeJsonParse` `try/catch`) and `almacenOffline.js:19` (inside `leer()` `try/catch`).
- Typo grep for `"Volver al Incio"` across `frontend_project/src/`: `0` matches.
- Runtime availability check: `which node npm django-admin` returned no `node`, `npm`, or `django-admin` in this sandbox; `python3 manage.py check` cannot run locally due to missing `django`.

### 1.2 Backend Review Findings (`P0-01`, `P0-03`, `P0-05`)
1. **Strict `venta__estado_pago='Pagado'` filtering & `ReservaFecha` holds (`P0-03`)**:
   - `autenticacion/views.py`:
     - `PaquetesTuristicos` (`265-279`), `CatalogoTours` (`649-659`), `CatalogoProductos` (`802-803`): Raw SQL joins `autenticacion_venta v ON v.id = dv.venta_id` (using verified DB column names `dv.paquete` / `dv.producto` per `models.py:517-518`), filters `v.estado_pago = 'Pagado'`, and excludes `Cancelado`/`Rechazado`/`Reembolso`/`Reembolsado` (+ `Devuelto` for products). Meanwhile `reservas_completadas` in `PaquetesTuristicos` (`270-279`) and `CatalogoTours` (`652-659`) preserves `v.estado IN ('Completado', 'Pendiente')` while excluding `dv2.estado IN ('Cancelado', 'Rechazado', 'Reembolso', 'Reembolsado')`, keeping active 30-min `Pendiente` `ReservaFecha` holds in `cupos_disponibles`.
     - `DashboardKPIsView` (`1087-1188` `_get_agencia_kpis`, `1229-1299` `_get_proveedor_kpis`): Filters `venta__estado_pago='Pagado'` and `detalle_venta__venta__estado_pago='Pagado'`, excludes cancelled/rejected/refunded/returned detail statuses, and computes `clientes` from `detalles_mes.exclude(...)` (`1259`).
     - `MisReservasView` (`1671-1675`), `GestionLogisticaAgenciaAPIView` (`1860-1870, 2010-2014`), `GestionLogisticaProveedorAPIView` (`2066-2069`), `MisProductosTuristaView` (`2268`): All strictly filter `venta__estado_pago='Pagado'` and include `'Reembolso'`/`'Reembolsado'`/`'Devuelto'` in rejection/cancellation lists.
   - `autenticacion/vistas_reportes.py`:
     - `ExportarManifiestoAgenciaAPIView` (`41-64`), `ExportarDespachoProveedorAPIView` (`161-220`), `ExportarVentasGlobalesMensualAPIView` (`313-322`): All enforce `venta__estado_pago='Pagado'` and exclude `Cancelado`/`Rechazado`/`Reembolso`/`Reembolsado` (+ `Devuelto` for products).
   - `autenticacion/vistas_experiencias.py`:
     - `ExperienciasDashboardView` (`30-46`), `MisExperienciasTuristaView` (`238-256`), `DetalleFeedbackView` (`149-154, 167-174, 203-206, 216-219`): All enforce `venta__estado_pago='Pagado'`, and `DetalleFeedbackView.post` rejects inactive detail states (`Cancelado`, `Rechazado`, `Reembolso`, `Reembolsado`, `Devuelto`, `Pendiente de Pago`).
   - `autenticacion/vistas_recorridos.py`:
     - `reserva_habilitada` (`107-111`) and `RecorridosHabilitadosTuristaView.get` (`289-292`): Enforce `venta__estado='Completado', venta__estado_pago='Pagado', estado='Confirmado'`.
   - `autenticacion/serializers.py` & `autenticacion/serializers_productos.py`:
     - `calcular_cupos_disponibles` (`24-36`) and `SerializersPaquetes.get_cupos_disponibles` (`386-397`) preserve `Pendiente` `ReservaFecha` holds while adding `'Reembolso'`, `'Reembolsado'` to excluded detail states.
     - `SerializersPaquetes.get_reservas_totales` (`371-377`), `SerializerCatalogoTour` (`440-445, 461-464`), `SerializerCatalogoProducto` (`512-517, 533-536`), `SerializerDetalleProducto` (`582-587, 591-594`), `SerializerDetalleTour` (`815-820`), `ProductoSerializer` (`53-65`): All enforce `venta__estado_pago='Pagado'` / `detalle_venta__venta__estado_pago='Pagado'` and exclude cancelled/rejected/refunded/returned details.
2. **Shipping exposure & report exports (`P0-01`)**:
   - `GestionLogisticaProveedorAPIView` (`2126-2132`) and `MisProductosTuristaView` (`2321-2327`) both return `'envio': {'nombre', 'telefono', 'direccion', 'apto', 'ciudad'}`.
   - `ExportarDespachoProveedorAPIView` (`245-260, 279-281`) and `ExportarVentasGlobalesMensualAPIView` (`348-363, 375-377`) compute `envio_tel`, `envio_dir` (joining `envio_direccion` and `envio_apto`), `envio_nombre`, `envio_ciudad` and pass `include_shipping=True` to `ExportarManifiestoBase`.
   - `ExportarManifiestoBase` (`387-606`): Adds shipping columns to CSV/XLSX/PDF when `include_shipping=True`, leaves `ExportarManifiestoAgenciaAPIView` (`include_shipping=False`) untouched, escapes dynamic text via `xml.sax.saxutils.escape(...)` (`536, 537, 556, 559, 562, 571, 576`), and uses `col_widths = [70, 50, 115, 65, 50, 185, 35, 75, 85]` (`sum == 730` in `landscape(letter)`).
3. **Timezone (`America/Bogota`) replacements (`P0-05`)**:
   - `views.py:603, 1066, 1130, 1277, 1798, 1848, 1979, 2022, 2103, 2320` use `timezone.localdate()` / `timezone.localtime()`.
   - `vistas_reportes.py:109, 249, 352` use `timezone.localtime(...).strftime('%Y-%m-%d %H:%M')`.
   - `vistas_experiencias.py:52, 79, 266, 326` use `timezone.localdate(...)`, `timezone.localtime(...)`, and `timezone.localdate()` (alongside `fecha_de_hoy()` at `27, 235`).
   - `serializers.py:303`, `seed_paquetes.py:99, 210`, `seed_ventas.py:77` use `timezone.localdate()` (and `seed_ventas.py:63-66, 100-103` also correctly uses M2 FK kwargs `paquete=paquete, producto=None`).
   - `autenticacion/tests.py:1883-2219`: Adds comprehensive `OperationalPaymentFilterTests` and `TimezoneBogotaTests` with real assertions and no integrity violations.

### 1.3 Frontend Review Findings (`P0-01`, `P0-02`, `P0-05`) & Contract Alignment
1. **`pago.vue` (`P0-01`)**:
   - `requiereEnvio` (`73-75`) matches backend `has_productos` (`compras.py:106`).
   - `envioNormalizado` (`98-107`) trims `{ nombre, telefono, direccion, apto, ciudad }`, aligning with `EnvioCompraSerializer` (`schemas.py:12-17`) and `normalizar_envio` (`compras.py:35-61`). Validation lengths (`nombre >= 3`, `telefono >= 7`, `direccion >= 5`, `ciudad >= 2`, optional `apto`) match backend 1:1, including `<option value="Otra">` (`len == 4 >= 2`).
   - `huellaPedido` (`413-422`) and `finalizarProcesoDePago` payload (`501-511`) both conditionally include `envio: envioNormalizado.value` when `requiereEnvio` is true and omit it for tour-only purchases.
   - `extraerMensajeError` (`44-70`) handles string responses, `error`, `detail`, `mensaje`, and recursively flattens DRF nested dicts/lists while skipping `venta_id`.
   - `400` `venta_id` recovery (`544-556`) handles scalar or DRF-list `venta_id`, writes `checkout_pending_venta`, awaits `consultarPedido({ ventaIdOverride: ventaIdPendiente, iniciarPolling: false })`, and sets `modalError` afterwards so it remains visible inside the `Pendiente` modal.
2. **`pago.vue` (`P0-02`)**:
   - `safeJsonParse` (`31-39`) wraps the sole `JSON.parse` in `pago.vue`; `envio` fields are normalized with `String(... ?? '')` (`84-92`) and `obtenerViajerosGuardados()` guarantees an array (`109-112`).
   - Status-driven modal (`132-199`, `975-1113`) renders distinct themes, icons, badges, titles, and action buttons for `Pagado`, `Simulado` (`Modo prueba · Sin cobro real`), `Pendiente`, `Fallido` (`Pago no completado`), `Revision`, and `Reembolsado`.
   - `itemsCarrito`, `checkout_viajeros`, and `checkout_envio` are preserved on `Pendiente` and `Fallido` and never mutate stock locally; `limpiarCompraConfirmada()` (`237-257`) runs exclusively on `Pagado` or `Simulado` (`290-292, 520-522`), calling `actualizarStockLocal`, removing only purchased `(tipo, id)` pairs, clearing `checkout_*` keys, and calling `cargarDesdeBackend()`.
   - `limpiarOperacionPendiente()` (`232-235`) clears `checkout_operacion` and `checkout_pending_venta` on `Fallido`, `Revision`, `Reembolsado`, `cancelarPedidoPendiente()`, and `reintentarPago()`, forcing `obtenerClaveOperacion()` (`424-432`) to issue a fresh `crypto.randomUUID()` on retry.
   - Bounded Wompi return polling (`215-230, 300-334, 390-397`): `MAX_POLLING_INTENTOS = 12`, `POLLING_INTERVALO_MS = 3000`, `pollingErroresConsecutivos < 3`, cleaned up on `onBeforeUnmount(detenerPolling)`.
   - `esUrlWompiSegura` (`41-42, 1049`) validates `^https:\/\/checkout\.wompi\.co\/`; `modalError` renders inside the modal (`1042-1044`) with `role="alert"`; concurrency guards (`cargandoPago`, `consultandoPedido`, `cancelandoPedido`, `redirigiendoWompi`) disable buttons and short-circuit handlers; `"Volver al inicio"` typo is fixed (`1109`).
3. **`fechaColombia.js` & `P0-05` views**:
   - `frontend_project/src/utils/fechaColombia.js` (`1-53`) cleanly implements `hoyEnColombia()`, `sumarDiasISO()`, `diasDesdeHoyColombia()`, and `formatearFechaHoraColombia()` anchored to `America/Bogota`.
   - `almacenOffline.js` (`2, 15`), `carrito.vue` (`17, 22, 73-76`), `detalle-paquete.vue` (`7, 39`), `mis-reservas.vue` (`6, 30, 46, 92`), and `mis-productos.vue` (`4, 208`) all use the shared `America/Bogota` helpers and remove UTC/device-local date bugs.

---

## 2. Logic Chain (Review & Adversarial Stress-Testing)

1. **Review Verdict (`APPROVE`)**: Every requirement in `M3_checkout_wompi_tz` Focus 2 (`P0-01` shipping payload/exposure/exports, `P0-02` Wompi status modal/cart preservation/polling/safety, `P0-03` strict `Pagado` query filtering preserving `Pendiente` holds, `P0-05` `America/Bogota` date unification) is verified implemented and contract-aligned across backend and frontend, with zero integrity violations (`tests.py` asserts real DB/HTTP/timezone behavior; no hardcoded/bypassed logic).
2. **Adversarial Stress-Test Results**:
   - **Empty `sessionStorage` on Wompi return / new tab**: If a user returns to `/pago?venta_id=123` with empty `sessionStorage`, `limpiarCompraConfirmada()` still calls `await cargarDesdeBackend()` (`pago.vue:256`) which syncs DB `Items` cleared by `wompi.py:156`, and `mostrarBotonReservas`/`mostrarBotonProductos` (`201-213`) fall back cleanly to `rolUsuario`. **PASS**.
   - **DRF `ValidationError` dict shape on `400` `venta_id` recovery (`compras.py:135-138` vs `pago.vue:544-556`)**: DRF wraps `ValidationError({'error': '...', 'venta_id': pk})` values as lists; `pago.vue:545` handles both scalar and array `venta_id`, `extraerMensajeError` flattens list/dict values while skipping `venta_id`, and `modalError` is assigned *after* `consultarPedido` clears old `modalError`. **PASS**.
   - **PDF table geometry & XML injection (`vistas_reportes.py:536-565`)**: `col_widths` for `include_shipping=True` sum to `[70, 50, 115, 65, 50, 185, 35, 75, 85] = 730` (`landscape(letter)` content width = `732`), and dynamic fields in `Paragraph`s use `escape()`. **PASS**.
   - **Midnight UTC vs Bogotá boundary (`19:00–23:59 COT`)**: Backend uses `timezone.localdate()` / `timezone.localtime()` / `fecha_de_hoy()`, and frontend uses `hoyEnColombia()`, `sumarDiasISO()`, `diasDesdeHoyColombia()`, and `formatearFechaHoraColombia()` (`America/Bogota`). `VentasProveedor.vue:358` intentionally formats backend `YYYY-MM-DD` strings (`timezone.localdate(vp.venta.fecha)`) with `timeZone: 'UTC'` to avoid local-TZ off-by-one shifts. **PASS**.
   - **Non-blocking observations (no M3 changes requested)**:
     - *Minor (pre-existing)*: `autenticacion/views.py:2385` (`GestionAnularSalidaAgenciaAPIView`) queries `Detalles_Venta.objects.filter(venta_id__in=ventas, paquete=paquete.pk, estado='Confirmado')` without filtering `venta__estado_pago__in=('Pagado', 'Simulado')`. If a legacy `Confirmado` row (`estado_pago='Pendiente'`) shares that date, `cancelar_tour` (`operaciones_pedidos.py:58`) will raise `ValidationError` and roll back the batch. (Low likelihood in production; worth addressing in M6a/cleanup.)
     - *Minor (cross-milestone)*: `carrito.vue:22, 75-76` still applies the `+7` minimum date check to all tours (including `fijo` tours within 7 days); restricting `+7` to `tipo_paquete === 'flexible'` is explicitly scoped to `M4_liquidacion_catalogo_carrito` (`P0-07`, `PROJECT.md:27`).
     - *Design note*: Under strict `venta__estado_pago='Pagado'` filtering in `MisProductosTuristaView` and `GestionLogisticaProveedorAPIView`, orders later voided by Wompi (`estado_pago='Reembolsado'`) are excluded from `Anulados` / `rechazadosAgrupados` (verified intentional by `OperationalPaymentFilterTests` and AC4).

---

## 3. Caveats

1. **No Django or Node.js runtime in sandbox**: `django` and `node`/`npm` are not installed in this host environment, so `python manage.py check`, `python manage.py makemigrations --check --dry-run`, `python manage.py test autenticacion --noinput`, and `cd frontend_project && npm ci && npm run build` could **not** be executed here. Approval is based on full line-by-line source/contract review plus Python AST/unittest/grep checks; live Django/PostgreSQL tests and Vite build must pass in CI/Docker before release.
2. **Scope boundary**: `vistas_liquidacion.py` (`M4`), `useCarrito.js` stock hydration / `carrito.vue` `flexible`-only `+7` (`M4`), and `mis-reservas.vue` / `pago.vue` cancellation policy copy alignment (`M5`) remain intentionally deferred to their assigned milestones per `PROJECT.md`.

---

## 4. Conclusion

**Verdict**: **APPROVE**

`M3_checkout_wompi_tz` Focus 2 satisfies all correctness, contract-alignment, timezone, shipping, and adversarial safety requirements on branch `docs/mej-005-pagos`, with `main` preserved untouched at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` and zero integrity violations.

---

## 5. Verification Method

Execute in a CI/Docker environment with Python/Django/PostgreSQL and Node.js (`>=20.19` / `>=22.12`):
```bash
git rev-parse main  # must equal 8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7
python scripts/versionamiento.py check
python -m unittest discover -s tests -v
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py migrate --noinput
python manage.py test autenticacion --noinput
DEBUG=false SECURE_SSL_REDIRECT=false python manage.py test autenticacion --noinput
DEBUG=false python manage.py check --deploy --tag security --fail-level WARNING
cd frontend_project && npm ci && npm run build
```

**Invalidation conditions**:
- Any failure in `OperationalPaymentFilterTests`, `TimezoneBogotaTests`, `WompiTests`, `SecurityTests`, `DataIntegrityAndReportsTests`, or `RecorridosGpsTests`.
- `makemigrations --check --dry-run` reporting ungenerated migrations.
- `npm run build` reporting Vite/Vue SFC compilation errors in `pago.vue` or updated frontend files.
- Any modification to `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`).
