# Handoff Report — `explorer_m3_i2_3` (`M3_checkout_wompi_tz` Iteration 2 Parity & Regression Check)

**Summary**: Independent read-only verification confirms **full M3 regression parity** across `amazoniaviva/settings.py`, `autenticacion/operaciones_pedidos.py`, `autenticacion/views.py`, `autenticacion/vistas_reportes.py`, `autenticacion/vistas_experiencias.py`, `autenticacion/vistas_recorridos.py`, `autenticacion/serializers.py`, `frontend_project/src/views/pago.vue`, and M3 date/timezone helpers. **No file outside `autenticacion/tests.py`, `autenticacion/schemas.py`, and `autenticacion/compras.py` requires changes to pass M3.** Out-of-scope M4/M5/M6 items remain cleanly separated, and `main` is untouched at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`.

---

## 1. Observation

### 1.1 Git State & Local Checks Executed
- **Branch & `main` ref**:
  - `git rev-parse --abbrev-ref HEAD`: `docs/mej-005-pagos`
  - `git rev-parse HEAD`: `5a6ba920cc6c105ab851c0b534e17f3736f7ae8`
  - `git rev-parse main`: `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (untouched).
- **`git status --short`** (no files modified by this agent):
  - Modified tracked files from `M1`/`M2`/`M3`: `.dockerignore`, `.gitignore`, `amazoniaviva/Dockerfile`, `amazoniaviva/settings.py`, `autenticacion/compras.py`, `autenticacion/management/commands/{auditar_operaciones,expirar_pedidos,seed_compras_agencias,seed_paquetes,seed_ventas}.py`, `autenticacion/models.py`, `autenticacion/operaciones_pedidos.py`, `autenticacion/schemas.py`, `autenticacion/serializers.py`, `autenticacion/serializers_productos.py`, `autenticacion/tests.py`, `autenticacion/urls.py`, `autenticacion/views.py`, `autenticacion/vistas_experiencias.py`, `autenticacion/vistas_pagos.py`, `autenticacion/vistas_recorridos.py`, `autenticacion/vistas_reportes.py`, `autenticacion/wompi.py`, `docker-compose.yml`, `documentacion/seguridad-implementada.md`, `frontend_project/src/composables/recorridos/almacenOffline.js`, `frontend_project/src/views/{carrito,detalle-paquete,mis-productos,mis-reservas,pago}.vue`.
  - Deleted tracked files from `M1`: `autenticacion/management/commands/reservar_hoy.py`, `create_test_products.py`, `create_test_users.py`, `enrich_extra_attributes.py`, `scratch/*`, `temp_views_0891f6b.py`, `update_test_products.py`.
  - Untracked files: `.agents/`, `autenticacion/migrations/0020_detalles_venta_fk_constraints_indices.py`, `autenticacion/migrations/0021_venta_envio_campos.py`, `documentacion/rotacion-y-purga-secretos.md`, `frontend_project/src/utils/` (`fechaColombia.js`).
- **Versioning check** (`python3 scripts/versionamiento.py check`): `Versión consistente: 5.28.1` (exit `0`).
- **Versioning unit tests** (`python3 -m unittest discover -s tests -v`): `Ran 22 tests in 5.755s — OK` (exit `0`).
- **Python AST check**: `AST OK: 72 files` across `amazoniaviva/` and `autenticacion/` (exit `0`).
- **Backend TZ grep** (`timezone\.now\(\)\.date\(\)|tz\.now\(\)\.date\(\)|date\.today\(\)|datetime\.date\.today` in `amazoniaviva/` and `autenticacion/` excluding `migrations/`): single match at `autenticacion/tests.py:1433` (`hoy_utc = timezone.now().date()` intentionally used to build a `03:00 UTC` test timestamp in `RecorridosGpsTests`); `0` matches in production code.

### 1.2 Backend Operational, Reporting & TZ Verification
1. **`amazoniaviva/settings.py`**:
   - Line `243`: `TIME_ZONE = 'America/Bogota'`
   - Line `246`: `RECORRIDOS_ZONA_HORARIA = config('RECORRIDOS_ZONA_HORARIA', default='America/Bogota')`
   - Line `253`: `USE_TZ = True`
2. **`autenticacion/operaciones_pedidos.py`**:
   - `cambiar_producto` (`9-40`): requires `detalle.venta.estado_pago in ('Pagado', 'Simulado')` (`24`), restores `Productos.stock` on `'Cancelado'`/`'Rechazado'` (`35-37`).
   - `cancelar_tour` (`44-66`): requires `detalle.venta.estado_pago in ('Pagado', 'Simulado')` and `detalle.estado == 'Confirmado'` (`58`), validates `reserva.fecha < timezone.localdate()` (`61`) in `America/Bogota`.
3. **`autenticacion/views.py`**:
   - Catalog & agency list views (`PaquetesTuristicos` `265-279`, `CatalogoTours` `603, 649-659`, `CatalogoProductos` `802-803`): filter paid sales (`v.estado_pago = 'Pagado'`), exclude `('Cancelado', 'Rechazado', 'Reembolso', 'Reembolsado')` (+ `'Devuelto'` for products), preserve `v.estado IN ('Completado', 'Pendiente')` in `reservas_completadas` for active `Pendiente` `ReservaFecha` holds, and expire past fixed packages via `tz.localdate()` (`603`).
   - `DashboardKPIsView` (`1056-1374`): uses `timezone.localtime()` (`1066`) and `timezone.localdate()` (`1130, 1277`), filters `venta__estado_pago='Pagado'` and `detalle_venta__venta__estado_pago='Pagado'` across KPIs, daily/monthly charts, client counts, and ratings (`1087, 1106, 1188, 1229, 1254`), and excludes cancelled/rejected/refunded/returned states.
   - `MisReservasView` (`1657-1810`): filters `venta__estado_pago='Pagado'` (`1673`), uses `fecha_de_hoy()` (`1715-1716`) for `Confirmado -> Realizado` transition, and formats `fecha_compra` with `timezone.localdate(detalle.venta.fecha)` (`1798`).
   - `GestionLogisticaAgenciaAPIView` (`1828-2037`): uses `timezone.localdate()` (`1848`) and `timezone.localdate(det.venta.fecha)` (`1979, 2022`), filters `venta__estado_pago='Pagado'` (`1862, 1869, 2012`), and handles `'Reembolso'`/`'Reembolsado'` (`1884, 1963, 2013`).
   - `GestionLogisticaProveedorAPIView` (`2039-2164`): filters `venta__estado_pago='Pagado'` (`2068`), uses `timezone.localdate(vp.venta.fecha)` (`2103`), exposes `envio: {nombre, telefono, direccion, apto, ciudad}` (`2126-2132`), and handles `'Reembolsado'`/`'Devuelto'` (`2081, 2093`).
   - `MisProductosTuristaView` (`2206-2340`): filters `venta__estado_pago='Pagado'` (`2268`), exposes `fecha_pedido` via `timezone.localtime(det.venta.fecha).isoformat()` (`2320`) and `envio` (`2321-2327`), and includes `'Reembolsado'` in `TERMINAL_STATES` (`2221`).
   - `GestionAnularSalidaAgenciaAPIView` (`2385`): pre-existing query `Detalles_Venta.objects.filter(venta_id__in=ventas, paquete=paquete.pk, estado='Confirmado')` omits `venta__estado_pago__in=('Pagado', 'Simulado')`, but `cancelar_tour` (`operaciones_pedidos.py:58`) already guards payment state and normal `Pendiente`/`Fallido` rows never carry `estado='Confirmado'`.
4. **`autenticacion/vistas_reportes.py`**:
   - `ExportarManifiestoAgenciaAPIView` (`24-133`), `ExportarDespachoProveedorAPIView` (`135-282`), `ExportarVentasGlobalesMensualAPIView` (`284-378`): all enforce `venta__estado_pago='Pagado'`, exclude cancelled/rejected/refunded (+ `'Devuelto'` for products), format timestamps with `timezone.localtime(...)` (`109, 249, 352`), and pass `envio_nombre`, `envio_telefono`, `envio_direccion` (joining `envio_direccion` + `envio_apto`), `envio_ciudad` with `include_shipping=True` (`245-260, 279-281, 348-363, 375-377`).
   - `ExportarManifiestoBase` (`380-606`): emits shipping columns in CSV/XLSX/PDF when `include_shipping=True`, uses `xml.sax.saxutils.escape(...)` (`536-537, 556, 559, 562, 571, 576`), and uses `col_widths` summing to `730` in `landscape(letter)` (`564, 579`).
5. **`autenticacion/vistas_experiencias.py`**:
   - `ExperienciasDashboardView` (`19-115`) & `MisExperienciasTuristaView` (`227-293`): use `fecha_de_hoy()` (`27, 235`), `timezone.localdate(det.venta.fecha)` (`52, 266`), `timezone.localtime(ev.fecha_subida)` (`79`), and filter `venta__estado_pago='Pagado'` (`32, 44, 240, 253`).
   - `DetalleFeedbackView` (`144-223`): filters `venta__estado_pago='Pagado'` (`153, 171, 205, 218`) and rejects `'Cancelado', 'Rechazado', 'Reembolso', 'Reembolsado', 'Devuelto', 'Pendiente de Pago'` (`173`).
   - `DescargarEvidenciasZipView` (`296-363`): uses `timezone.localdate()` (`326`).
6. **`autenticacion/vistas_recorridos.py`**:
   - `fecha_de_hoy()` (`38-40`): uses `ZoneInfo(settings.RECORRIDOS_ZONA_HORARIA)` (`America/Bogota`).
   - `reserva_habilitada` (`107-111`) & `RecorridosHabilitadosTuristaView` (`289-292`): enforce `venta__estado='Completado', venta__estado_pago='Pagado', estado='Confirmado'`.
7. **`autenticacion/serializers.py` & `autenticacion/serializers_productos.py`**:
   - `calcular_cupos_disponibles` (`12-36`) & `SerializersPaquetes.get_cupos_disponibles` (`380-411`): preserve `venta__estado__in=['Completado', 'Pendiente']` holds while excluding `['Cancelado', 'Rechazado', 'Reembolso', 'Reembolsado']`.
   - `SerializersCreateNewPack.validate` (`303`): uses `timezone.localdate()`.
   - `SerializersPaquetes.get_reservas_totales` (`371-377`), `SerializerCatalogoTour` (`440-445, 461-464`), `SerializerCatalogoProducto` (`512-517, 533-536`), `SerializerDetalleProducto` (`582-587, 591-594`), `SerializerDetalleTour` (`815-820`), `ProductoSerializer` (`53-65`): all enforce `venta__estado_pago='Pagado'` / `detalle_venta__venta__estado_pago='Pagado'` and exclude inactive detail states.

### 1.3 Frontend `pago.vue` & M3 Date/TZ Helpers
1. **`frontend_project/src/views/pago.vue`**:
   - `requiereEnvio` (`73-75`) & `envioNormalizado` (`98-107`) validate `nombre >= 3`, `telefono >= 7`, `direccion >= 5`, `ciudad >= 2`, optional `apto`, matching `EnvioCompraSerializer` (`schemas.py:12-17`) and `normalizar_envio` (`compras.py:35-61`).
   - `huellaPedido` (`413-422`) and `finalizarProcesoDePago` (`501-511`) include `envio` iff `requiereEnvio` is true.
   - `safeJsonParse` (`31-39`) wraps JSON reads; `esUrlWompiSegura` (`41-42, 1049`) checks `https://checkout.wompi.co/`; `400` `venta_id` recovery (`544-556`) retrieves pending status and surfaces `modalError` (`1042-1044`).
   - Status modal (`123-199, 975-1113`) differentiates `Pagado`, `Simulado`, `Pendiente`, `Fallido`, `Revision`, `Reembolsado`; `limpiarCompraConfirmada` (`237-257`) runs only on `Pagado`/`Simulado` (`290-292, 520-522`), preserving cart on `Pendiente`/`Fallido`.
   - Bounded Wompi polling (`215-230, 300-334`) + `formatearFechaHoraColombia(resultadoPedido.vence_en)` (`7, 1028`) + navigation targets (`/`, `/carrito`, `/panel/reservas`, `/panel/compras`, `/panel/mis-productos`, `/catalogo/tours`) all match `frontend_project/src/router/index.js` (`29, 84, 110, 145, 175, 181`).
2. **`frontend_project/src/utils/fechaColombia.js` (`1-53`) & M3 frontend callers**:
   - `hoyEnColombia()`, `sumarDiasISO()`, `diasDesdeHoyColombia()`, and `formatearFechaHoraColombia()` anchor to `America/Bogota`.
   - Used consistently by `almacenOffline.js` (`2, 15, 29, 35`), `carrito.vue` (`17, 22, 73-76`), `detalle-paquete.vue` (`7, 39`), `mis-reservas.vue` (`6, 30, 46, 92`), and `mis-productos.vue` (`4, 208`).

### 1.4 Scope Boundary & Iteration 2 Pending Files
- **Files requiring changes for M3 closure**:
  - **Only within `{autenticacion/tests.py, autenticacion/schemas.py, autenticacion/compras.py}`**:
    1. `autenticacion/tests.py:235-245` (`test_partial_cart_preserved`): **Required fix** — second `self.post_compra()` under `CHECKOUT_MODE='demo'` currently collides with the active `Pendiente` order (`compras.py:128-138`) and will fail (`400 != 201`) in CI.
    2. `autenticacion/schemas.py:16` (`EnvioCompraSerializer.apto`): optional minor parity tweak (`allow_null=True`) to match `normalizar_envio` (`compras.py:44-45`).
    3. `autenticacion/compras.py:115-120` (`vencidas`): optional minor lock-ordering improvement (`.order_by('pk')` / separate short transaction release).
  - **Outside those 3 files**: **0 files** need changes to pass M3.

---

## 2. Logic Chain

1. All M3 requirements (`P0-01` shipping persistence/exposure/exports, `P0-02` Wompi cart preservation/modal differentiation/polling, `P0-03` strict `venta__estado_pago='Pagado'` filtering while keeping `Pendiente` `ReservaFecha` holds, `P0-04` `VOIDED` stock/detail restoration, `P0-05` `America/Bogota` TZ unification) were cross-checked directly across backend models, services, views, reports, serializers, and frontend views/utils/router.
2. Every operational endpoint (`views.py`, `vistas_reportes.py`, `vistas_experiencias.py`, `vistas_recorridos.py`, `serializers.py`, `serializers_productos.py`) and operational helper (`operaciones_pedidos.py`, `settings.py`) already satisfies M3 contracts and `America/Bogota` date semantics.
3. Frontend `pago.vue` and `fechaColombia.js` (plus `almacenOffline.js`, `carrito.vue`, `detalle-paquete.vue`, `mis-reservas.vue`, `mis-productos.vue`) align 1:1 with the backend `procesar_compra` / `vistas_pagos.py` / `wompi.py` contracts and `router/index.js`.
4. The remaining out-of-scope items observed during inspection belong explicitly to later milestones per `PROJECT.md` and should NOT be mixed into M3:
   - **`M4_liquidacion_catalogo_carrito`**: `vistas_liquidacion.py` (`estados_disponibles` `'Llegó'`, `'pse'`, `nombre_empresa`, pagination, `'Reembolso'` mapping, TZ), `liquidacion.vue` (100x decimal/fields/keys), `useCarrito.js` (`stock` hydration, `email` storage), `carrito.vue:22, 75-76` (`+7` days restricted to `flexible` only), `useCatalogo.js:135`.
   - **`M5_auth_legal_mocks`**: email verification & password reset flows, removing `VerificarCredenciales` mock (`views.py:1552-1604`), `dashboard.vue` demo KPI fallback removal, T&C/Privacy pages, RNT configurability, and unifying cancellation policy tier copy across `mis-reservas.vue` / `pago.vue` and backend.
   - **`M6a_p1_backend_ops` & `M6b_p1_frontend`**: `DetalleFeedbackView` (`IsComprador`/completed/`MultipleObjectsReturned`), `DashboardKPIsView` query param validation, `GestionAnularSalidaAgenciaAPIView` (`views.py:2385` defensive `estado_pago` filter), upload/ZIP/Excel hardening, postventa return window, `MisProductosTuristaView` / `VentasProveedor.vue` `STATE_TIMELINE` cleanup, `GestionReservas.vue:765` (`new Date().toISOString()`), `dashboard.vue:188-189` initial filter state, router 404/broken links/`meta.roles`, `nginx.conf`, `deploy.yml`.

---

## 3. Caveats

1. **No Django or Node.js runtime in host sandbox**: `python3 manage.py check`, `python3 manage.py makemigrations --check --dry-run`, `python3 manage.py test autenticacion --noinput`, and `cd frontend_project && npm ci && npm run build` could not run locally in this sandbox; verification rests on line-by-line source/contract inspection, `versionamiento.py check`, `tests/test_versionamiento.py`, AST parsing (72 files), and regex sweeps.
2. **Pre-existing dirty working tree**: `git status` shows all accumulated `M1` + `M2` + `M3` changes uncommitted on `docs/mej-005-pagos`; `main` remains untouched at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`.

---

## 4. Conclusion

- **No files outside `autenticacion/tests.py`, `autenticacion/schemas.py`, and `autenticacion/compras.py` need changes for `M3_checkout_wompi_tz` Iteration 2.**
- Once Iteration 2 fixes `autenticacion/tests.py:235-245` (`test_partial_cart_preserved`) — and optionally applies the minor `schemas.py:16` / `compras.py:115-120` improvements — M3 has full operational/frontend parity and is ready for re-review and CI/Docker validation, with `M4`/`M5`/`M6` scopes cleanly preserved.

---

## 5. Verification Method

Run in CI/Docker with Django/PostgreSQL and Node.js after Iteration 2 edits to `{autenticacion/tests.py, autenticacion/schemas.py, autenticacion/compras.py}`:
```bash
git rev-parse main  # must equal 8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7
python3 scripts/versionamiento.py check
python3 -m unittest discover -s tests -v
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test autenticacion --noinput
cd frontend_project && npm ci && npm run build
```
**Invalidation conditions**:
- Any failure in `autenticacion/tests.py` (including `test_partial_cart_preserved`, `SecurityTests`, `ConcurrencyTests`, `WompiTests`, `OperationalPaymentFilterTests`, `TimezoneBogotaTests`, `RecorridosGpsTests`, `DataIntegrityAndReportsTests`).
- `makemigrations --check --dry-run` reporting pending migrations.
- `npm run build` failing on `pago.vue` or `fechaColombia.js` imports.
- `git rev-parse main` differing from `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`.
