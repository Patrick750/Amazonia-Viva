# Handoff Report — `worker_m3_backend_r3` (`M3_checkout_wompi_tz` Backend)

**Status**: Complete (Hard Handoff)  
**Branch**: `docs/mej-005-pagos` (`main` untouched at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`)

---

## 1. Observation

### 1.1 Pre-existing Working Tree Audit
When `worker_m3_backend_r3` resumed from `worker_m3_backend` / `worker_m3_backend_r2`:
1. **`amazoniaviva/settings.py:243`**: `TIME_ZONE = 'America/Bogota'` was already set alongside `USE_TZ = True` and M1/M2 `STORAGES` / `DATABASES` pooling settings.
2. **`autenticacion/models.py:491-495`**: `Venta` already had `envio_nombre` (150), `envio_telefono` (30), `envio_direccion` (255), `envio_apto` (120), `envio_ciudad` (100) with `blank=True, default=''`, and `PaqueteTuristico.save` (`models.py:360-363`) already used `timezone.localdate()`.
3. **`autenticacion/migrations/0021_venta_envio_campos.py`**: Already created with dependency `('autenticacion', '0020_detalles_venta_fk_constraints_indices')` and the 5 `AddField` operations on `venta`.
4. **`autenticacion/schemas.py:12-25`**: `EnvioCompraSerializer` and `CompraSerializer.envio` were already added.
5. **`autenticacion/compras.py:35-218`**: `normalizar_envio`, `limpiar_carrito_por_venta`, lock ordering (`0 if it['tipo'] == 'producto' else 1, it['id']`), expired pending auto-release (`vence_en__lte=ahora`), `Fallido` retry rejection, duplicate active pending order guard (`400` with `venta_id`), `envio_*` persistence, and `if demo: limpiar_carrito_por_venta(venta)` were already implemented.
6. **`autenticacion/wompi.py:44, 151-183`**: `dt_timezone.utc` UTC `Z` conversion in `checkout_url`, `limpiar_carrito_por_venta(venta)` inside `transaction.atomic()` on `APPROVED`, `order_by('pk')` on `APPROVED`, and `VOIDED` stock restoration (`Pendiente de Empaque` only) + `'Reembolsado'`/`'Reembolso'` detail states were already implemented.
7. **`autenticacion/vistas_pagos.py:27-50` & `autenticacion/urls.py:27`**: `PedidoPendienteActivoView` (`IsComprador`) at `GET /api/venta/pendiente/` was already implemented.
8. **`autenticacion/management/commands/expirar_pedidos.py`**, **`seed_paquetes.py`**, **`seed_ventas.py`**, and **`autenticacion/serializers_productos.py`**: Already updated (`try/except Exception` + logger, `timezone.localdate()`, and `ProductoSerializer` `Pagado` filters).
9. **Incomplete files identified in audit**:
   - `autenticacion/views.py`, `autenticacion/vistas_reportes.py`, `autenticacion/vistas_experiencias.py`, `autenticacion/vistas_recorridos.py`, `autenticacion/serializers.py`, and `autenticacion/tests.py` still lacked `P0-01` shipping exposure/exports, `P0-03` strict `venta__estado_pago='Pagado'` filtering, `P0-05` `timezone.localdate`/`localtime` replacements, and M3 test coverage.

### 1.2 Completed Edits by `worker_m3_backend_r3`
1. **`autenticacion/views.py`**:
   - `PaquetesTuristicos` (`265-279`), `CatalogoTours` (`603, 648-657`), `CatalogoProductos` (`802-803`): Updated raw SQL to join `autenticacion_venta` and filter `v.estado_pago = 'Pagado'` and exclude `'Cancelado', 'Rechazado', 'Reembolso', 'Reembolsado'` (+ `'Devuelto'` for products); kept active `Pendiente` holds in `reservas_completadas` while excluding `'Reembolso'`, `'Reembolsado'`; replaced `tz.now().date()` with `tz.localdate()`.
   - `DashboardKPIsView` (`1066, 1086-1298`): Used `timezone.localtime()` and `timezone.localdate()`; enforced `venta__estado_pago='Pagado'` (and `detalle_venta__venta__estado_pago='Pagado'`) and excluded cancelled/rejected/refunded/returned details across `_get_agencia_kpis` and `_get_proveedor_kpis`.
   - `MisReservasView` (`1671-1675, 1798`): Added `venta__estado_pago='Pagado'` and `timezone.localdate(detalle.venta.fecha)` for `fecha_compra`.
   - `GestionLogisticaAgenciaAPIView` (`1847-2016`): Replaced `date.today()` / `.fecha.date()` / `str(dc.venta.fecha)` with `timezone.localdate()` / `timezone.localdate(...)`; added `venta__estado_pago='Pagado'` on `detalles_qs`, `reservas_query`, `detalles_cancelados`, and included `'Reembolso'`, `'Reembolsado'`.
   - `GestionLogisticaProveedorAPIView` (`2058-2120`): Added `venta__estado_pago='Pagado'`, `timezone.localdate(vp.venta.fecha)`, `'Reembolsado'`/`'Devuelto'` in `is_rejected_p`, and `'envio': {nombre, telefono, direccion, apto, ciudad}` in `turista_data`.
   - `MisProductosTuristaView` (`2253-2315`): Added `venta__estado_pago='Pagado'`, `timezone.localtime(det.venta.fecha).isoformat()`, and `'envio'` dict in response items.
2. **`autenticacion/vistas_reportes.py`**:
   - Added `venta__estado_pago='Pagado'` and excluded cancelled/rejected/refunded/returned details in `ExportarManifiestoAgenciaAPIView`, `ExportarDespachoProveedorAPIView`, and `ExportarVentasGlobalesMensualAPIView`.
   - Replaced `venta.fecha.strftime(...)` with `timezone.localtime(...).strftime(...)`.
   - Added `envio_nombre`, `envio_telefono`, `envio_direccion` (combining `envio_direccion` + `envio_apto`), and `envio_ciudad` in provider exports (`telefono` prefers `envio_telefono`), and updated `ExportarManifiestoBase._export_csv`, `_export_xlsx`, `_export_pdf` with `include_shipping=False` default (`include_shipping=True` for provider reports, `escape()` in PDF `Paragraph`, `colWidths` summing to `730` in `landscape(letter)`).
3. **`autenticacion/vistas_experiencias.py`**:
   - Added `venta__estado_pago='Pagado'` to `ExperienciasDashboardView`, `MisExperienciasTuristaView`, `DetalleFeedbackView` (plus active state validation on `POST` and `detalle_venta__venta__estado_pago='Pagado'` in `_update_package_rating` / `_update_product_rating`).
   - Replaced `det.venta.fecha.date()`, `ev.fecha_subida.strftime(...)`, and `date.today()` with `timezone.localdate(...)` / `timezone.localtime(...)` / `timezone.localdate()`.
4. **`autenticacion/vistas_recorridos.py`**:
   - Added `venta__estado_pago='Pagado'` in `reserva_habilitada` (`109`) and `RecorridosHabilitadosTuristaView.get` (`291`).
5. **`autenticacion/serializers.py`**:
   - Replaced `timezone.now().date()` with `timezone.localdate()` (`303`).
   - Updated `SerializersPaquetes`, `SerializerCatalogoTour`, `SerializerCatalogoProducto`, `SerializerDetalleProducto`, `SerializerDetalleTour` to filter `venta__estado_pago='Pagado'` / `detalle_venta__venta__estado_pago='Pagado'` and exclude cancelled/rejected/refunded/returned details, while keeping active `Pendiente` `ReservaFecha` holds in `get_cupos_disponibles`.
6. **`autenticacion/tests.py`**:
   - Updated `payload()`, `test_unexpected_failure_rolls_back_and_hides_details`, and `test_partial_cart_preserved`.
   - Added `P0-01`/`P0-02` tests in `SecurityTests`, `P0-02`/`P0-04`/`P0-05` tests in `WompiTests`, `OperationalPaymentFilterTests` (`P0-03`), and `TimezoneBogotaTests` (`P0-05`).

### 1.3 Verification Commands Executed
- `ast.parse` on all 72 `.py` files in `amazoniaviva/` and `autenticacion/`: `AST OK: 72 Python files parsed cleanly` (exit 0).
- `python3 scripts/versionamiento.py check`: `Versión consistente: 5.28.1` (exit 0).
- `python3 -m unittest discover -s tests -v`: `Ran 22 tests in 5.310s — OK` (exit 0).
- `grep -rnE "timezone\.now\(\)\.date\(\)|tz\.now\(\)\.date\(\)|date\.today\(\)|\.fecha\.date\(\)|fecha_subida\.strftime|venta\.fecha\.strftime" amazoniaviva/ autenticacion/ | grep -v migrations | grep -v tests.py | grep -v vistas_liquidacion.py`: returned zero matches (`ZERO_TZ_VIOLATIONS`).
- `git rev-parse --abbrev-ref HEAD`: `docs/mej-005-pagos`; `git rev-parse main`: `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (untouched).
- `python3 manage.py check`: `ModuleNotFoundError: No module named 'django'` (Django/DRF/ReportLab/OpenPyXL/PostgreSQL are not installed in this host sandbox).

---

## 2. Logic Chain

1. **Pre-existing M3 Audit**: Reviewing `git diff` across owned files showed `P0-01` schema/checkout, `P0-02` cart preservation/`PedidoPendienteActivoView`, `P0-04` Wompi `VOIDED`, and `settings.py` `America/Bogota` were implemented by `worker_m3_backend`/`r2`, while operational queries (`P0-03`), shipping exposure/exports (`P0-01`), remaining `date.today()`/`dt.date()`/`strftime` traps (`P0-05`), and `tests.py` were incomplete.
2. **Strict `Pagado` & Refund Separation (`P0-03`, `P0-04`)**: Filtering `venta__estado_pago='Pagado'` and excluding `Cancelado`/`Rechazado`/`Reembolso`/`Reembolsado`/`Devuelto` across operational views, KPIs, catalogs, experiences, recorridos, and exports ensures `Pendiente`, `Fallido`, `Simulado`, `Revision`, `Reembolsado`, and legacy `Completado`+`Pendiente` rows never inflate metrics or expose unpaid fulfillment items, while `ReservaFecha` capacity checks retain active `Pendiente` 30-min holds.
3. **Shipping & PDF Geometry (`P0-01`)**: Adding `envio` dict to `GestionLogisticaProveedorAPIView` and `MisProductosTuristaView` and `include_shipping=True` to `ExportarDespachoProveedorAPIView` and `ExportarVentasGlobalesMensualAPIView` exposes buyer shipping data without breaking `ExportarManifiestoAgenciaAPIView` or exceeding the 730pt `landscape(letter)` table width.
4. **Timezone Consistency (`P0-05`)**: With `TIME_ZONE = 'America/Bogota'`, replacing all remaining `.now().date()`, `date.today()`, `venta.fecha.date()`, and raw `strftime` calls with `timezone.localdate` / `timezone.localtime` prevents UTC day/month drift between 19:00 and 23:59 COT, while `checkout_url` continues emitting UTC `Z` for Wompi.

---

## 3. Caveats

1. **Django Runtime Absence**: Django and project Python dependencies are not installed on this host (`ModuleNotFoundError: No module named 'django'`), so `manage.py check`, `makemigrations --check --dry-run`, `migrate`, and `manage.py test autenticacion --noinput` could not be executed locally and must run in CI/Docker.
2. **`vistas_liquidacion.py` Untouched**: Per exclusive ownership constraints, `autenticacion/vistas_liquidacion.py` (which still has `timezone.now().strftime(...)` and `'Reembolso'` mapping owned by M4) was not modified.
3. **Frontend Untouched**: `frontend_project/**` was not modified (owned by `worker_m3_frontend_r3`).

---

## 4. Conclusion

All 6 sections of `M3_checkout_wompi_tz` Backend (`P0-01`, `P0-02`, `P0-03` queries, `P0-04`, `P0-05`, and `autenticacion/tests.py`) are complete and statically verified on branch `docs/mej-005-pagos`, with `main` preserved at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`.

---

## 5. Verification Method

Run in a Django/PostgreSQL environment (CI or Docker):
```bash
python scripts/versionamiento.py check
python -m unittest discover -s tests -v
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py migrate --noinput
python manage.py test autenticacion --noinput
DEBUG=false SECURE_SSL_REDIRECT=false python manage.py test autenticacion --noinput
DEBUG=false python manage.py check --deploy --tag security --fail-level WARNING
git rev-parse main  # must equal 8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7
```

**Invalidation conditions**:
- `makemigrations --check --dry-run` reports pending model changes.
- Any failure in `SecurityTests`, `ConcurrencyTests`, `WompiTests`, `OperationalPaymentFilterTests`, `TimezoneBogotaTests`, `RecorridosGpsTests`, or `DataIntegrityAndReportsTests`.
