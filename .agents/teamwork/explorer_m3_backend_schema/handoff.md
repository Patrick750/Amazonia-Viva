# Handoff Report — `explorer_m3_backend_schema` (`M3_checkout_wompi_tz` Focus 1: `P0-01` & `P0-02`)

**Summary**: `Venta` currently lacks shipping address columns and `procesar_compra` discards any `envio` payload while immediately deleting `Items` from the user's cart even in `CHECKOUT_MODE='pending'`. This report specifies the exact schema and migration `0021_venta_envio_campos.py`, backend shipping validation and serialization across checkout/dispatch/exports/buyer views, Wompi-safe cart preservation with stale/duplicate pending-order protection, and the exact updates and new tests required in `autenticacion/tests.py`.

---

## 1. Observation

### 1.1 `P0-01` — Shipping Data Captured in Frontend but Missing in Backend & Schema
1. **Frontend form contract** (`frontend_project/src/views/pago.vue:33-56, 101-109, 164-173, 293-359`):
   - `requiereEnvio` is true when `productosSeleccionados.value.length > 0` (`pago.vue:33-36`).
   - `envio` object keys: `nombre`, `telefono`, `direccion`, `apto`, `ciudad`.
   - Frontend validation (`pago.vue:105-108`): `nombre.trim().length >= 3`, `telefono.trim().length >= 7`, `direccion.trim().length >= 5`, `ciudad !== ''`; `apto` is optional (`pago.vue:352`).
   - `finalizarProcesoDePago()` (`pago.vue:164-173`) sends `{ clave_operacion, novedades_turistas, items }` and omits `envio`.
2. **`Venta` model** (`autenticacion/models.py:466-492`):
   - Fields present: `referencia_pago`, `ambiente_pago`, `clave_operacion`, `huella_operacion`, `estado_pago`, `moneda`, `vence_en`, `fecha`, `total`, `usuario`, `fotograficas`, `novedades_turistas`, `estado`.
   - No shipping fields exist on `Venta`.
   - Latest migration in repo: `autenticacion/migrations/0020_detalles_venta_fk_constraints_indices.py` (depends on `0019_ubicacion_compartida`).
   - `PROJECT.md:12, 52` reserves migration `0021_*` for `M3` (`envio_nombre`, `envio_telefono`, `envio_direccion`, `envio_apto`, `envio_ciudad`).
3. **Checkout schema & service**:
   - `autenticacion/schemas.py:12-16`: `CompraSerializer` only defines `clave_operacion`, `items`, `novedades_turistas` (used by `@extend_schema` on `ProcesarPagoView` at `autenticacion/views.py:1628`).
   - `autenticacion/views.py:1638`: `ProcesarPagoView.post` passes `request.data` directly to `procesar_compra(request.user, request.data)`.
   - `autenticacion/compras.py:36-98`: `procesar_compra` validates `clave_operacion`, `items`, `novedades_turistas`, computes `huella = hashlib.sha256(json.dumps([normalizados, novedades], sort_keys=True).encode()).hexdigest()` (`compras.py:59`), and calls `Venta.objects.create(...)` without any shipping fields (`compras.py:96-98`).
4. **Provider dispatch, reports & buyer order views**:
   - `GestionLogisticaProveedorAPIView` (`autenticacion/views.py:2104-2118`): returns `turista_data` with `id_transaccion`, `nombre`, `identificacion`, `contacto` (email), `producto_nombre`, `cupos`, `monto_total`, `id_detalle`, `estado`, `es_comprador`, `tipo_usuario`, `rol`. No shipping address or phone is returned.
   - `ExportarDespachoProveedorAPIView` (`autenticacion/vistas_reportes.py:198-240`) and `ExportarVentasGlobalesMensualAPIView` (`autenticacion/vistas_reportes.py:290-324`): read `telefono` only from `usr.agencia.numero_telefonico` or `usr.turista.numero_telefonico` (`vistas_reportes.py:203-213, 295-305`), and `ExportarManifiestoBase` (`vistas_reportes.py:339-512`) has no shipping columns in CSV/XLSX/PDF. (Note: `ExportarManifiestoBase._export_pdf` uses fixed `colWidths=[90, 60, 180, 80, 70, 40, 90, 120]` summing to `730` in `landscape(letter)` at line 487, and applies `escape(...)` on `tour_name`, `fecha`, `row['nombre']`, `row['estado']` at lines 467-482.)
   - `MisProductosTuristaView` (`autenticacion/views.py:2285-2301`): returns product order cards (`id_detalle`, `id_transaccion`, `producto_id`, `producto_nombre`, `producto_imagen`, `cantidad`, `precio_unitario`, `precio_total`, `estado`, etc.) with no shipping info.

### 1.2 `P0-02` — Destructive Cart Clearing, Wompi Lifecycle & Existing Test Coupling
1. **Immediate cart deletion on pending checkout** (`autenticacion/compras.py:95-112`):
   - `demo = settings.CHECKOUT_MODE == 'demo'` (`compras.py:95`).
   - `Venta` is created with `estado_pago='Simulado' if demo else 'Pendiente'` and `vence_en=None if demo else timezone.now() + timedelta(minutes=30)` (`compras.py:96-98`).
   - Regardless of `demo` vs `Pendiente`, lines 110-111 unconditionally execute:
     ```python
     Items.objects.filter(carrito__usuario=user, carrito__status=True,
         **({'producto_id': obj.pk} if producto else {'paquetes_id': obj.pk})).delete()
     ```
2. **Wompi confirmation & cancellation** (`autenticacion/wompi.py:38-51, 135-173`; `autenticacion/vistas_pagos.py:26-49`):
   - `wompi.checkout_url(venta)` (`wompi.py:40`) returns `None` if `venta.estado_pago != 'Pendiente'`, `venta.ambiente_pago != settings.WOMPI_ENVIRONMENT`, `not venta.vence_en`, or `venta.vence_en <= timezone.now()`. Also line 43 uses `.isoformat(timespec='milliseconds').replace('+00:00', 'Z')` (assuming UTC offset `+00:00`).
   - `wompi.procesar_evento` (`wompi.py:135-155`) on `APPROVED` + `venta.estado_pago == 'Pendiente'` within `vence_en` transitions `venta.estado = 'Completado'`, `venta.estado_pago = 'Pagado'` (prod) or `'Simulado'` (test), updates `Detalles_Venta.estado`, and creates `EventoPago` — it never clears `Items`.
   - On `DECLINED`, `ERROR`, `VOIDED` while `Pendiente` (`wompi.py:160-163`), or late `APPROVED` (`wompi.py:142-146`), or `CancelarPedidoPendienteView` (`vistas_pagos.py:42-49`), or `expirar_pedidos` (`autenticacion/management/commands/expirar_pedidos.py:10-13`), `liberar_pedido(venta.pk)` (`compras.py:116-133`) restores `Productos.stock`, deletes `ReservaFecha`, sets `Detalles_Venta.estado='Cancelado'`, and sets `Venta.estado='Cancelado'`, `Venta.estado_pago='Fallido'`.
3. **Retry & stale/duplicate pending order gaps in `procesar_compra`** (`autenticacion/compras.py:61-87`):
   - Expired orders (`estado_pago='Pendiente'`, `vence_en__lte=now`) are NOT cleaned up by `procesar_compra` if `expirar_pedidos` has not yet run (up to 60s cron lag or in dev/tests).
   - If an existing `Venta` with the same `(usuario, clave_operacion)` is already `Fallido` (cancelled/declined/expired), `compras.py:62-66` still returns `(existente, False)` with `200 OK` and `checkout_url=None`.
   - If a user retries with a new `clave_operacion` while having an active `Pendiente` order (`vence_en > now`), `procesar_compra` either fails stock/capacity validation (`obj.stock < cantidad`) or creates duplicate `Pendiente` `Venta` rows if stock > cantidad.
4. **Critical coupling in `autenticacion/tests.py`**:
   - `payload(producto, **kwargs)` (`tests.py:41-44`) creates `producto` checkout payloads **without** `envio`, and is reused across `SecurityTests`, `ConcurrencyTests`, and `WompiTests`.
   - `test_unexpected_failure_rolls_back_and_hides_details` (`tests.py:204-211`) patches `autenticacion.compras.Items.objects.filter` to simulate an unexpected DB exception.
   - `test_partial_cart_preserved` (`tests.py:224-230`) runs with `CHECKOUT_MODE='pending'` (`tests.py:47`) and asserts `selected` is deleted immediately after `self.post_compra()`.
   - `test_tour_fee_and_pending_capacity` (`tests.py:243-248`) calls `self.post_compra(self.tour_payload(cantidad=2))` twice in a row with different `clave_operacion` (same `huella`) on a `capacidad=3` package and asserts `201` then **`400`** with `ReservaFecha.objects.count() == 1`.

---

## 2. Logic Chain

### 2.1 `P0-01` — `Venta` Schema, Migration `0021`, Validation & Reporting
1. **Model fields (`autenticacion/models.py`)**:
   - Because `pago.vue:46-52` collects 5 string fields (`nombre`, `telefono`, `direccion`, `apto`, `ciudad`) only when physical products are present, adding 5 `CharField`s to `Venta` with `blank=True, default=''` avoids nullable string ambiguity (`None` vs `''`), cleanly supports tour-only orders (`''`), and requires zero data backfill on existing `Venta` rows:
     - `envio_nombre = models.CharField(max_length=150, blank=True, default='')`
     - `envio_telefono = models.CharField(max_length=30, blank=True, default='')`
     - `envio_direccion = models.CharField(max_length=255, blank=True, default='')`
     - `envio_apto = models.CharField(max_length=120, blank=True, default='')`
     - `envio_ciudad = models.CharField(max_length=100, blank=True, default='')`
2. **Migration `0021_venta_envio_campos.py`**:
   - Depends on `('autenticacion', '0020_detalles_venta_fk_constraints_indices')` (`PROJECT.md:12, 52`).
   - Performs 5 `migrations.AddField` operations on `venta` with `blank=True, default=''`. In PostgreSQL 11+, adding `NOT NULL` columns with a constant `DEFAULT ''` is a metadata-only DDL operation with no full-table rewrite lock.
3. **Request schema & validation (`autenticacion/schemas.py`, `autenticacion/compras.py`)**:
   - Update `CompraSerializer` in `schemas.py` with `EnvioCompraSerializer` (`nombre`, `telefono`, `direccion`, `apto` optional, `ciudad`) and `envio = EnvioCompraSerializer(required=False, allow_null=True)` so OpenAPI docs match the contract.
   - In `procesar_compra(user, data)` (`compras.py`):
     - Compute `has_productos = any(it['tipo'] == 'producto' for it in normalizados)`.
     - Extract and normalize `envio`:
       - If `has_productos`: `data.get('envio')` must be a `dict`; strip and validate `nombre` (`3..150` chars), `telefono` (`7..30` chars), `direccion` (`5..255` chars), `ciudad` (`2..100` chars), and optional `apto` (`0..120` chars; `None` -> `''`). Raise `ValidationError({'error': '...'})` on violation (matching `pago.vue:105-108` and `pago.vue:195`).
       - If `not has_productos` (tour-only): `envio` is optional; if omitted/`None`, store `''` for all 5 fields (if a dict is supplied, validate it is a `dict` or normalize/ignore; storing `''` prevents stale `sessionStorage` data from polluting tour-only sales).
     - Include `envio_normalizado` in `huella` (`hashlib.sha256(json.dumps([normalizados, novedades, envio_normalizado], sort_keys=True).encode()).hexdigest()`), so reusing a `clave_operacion` with a different shipping address is rejected as a conflict (`'Esta clave ya se usó con otra compra.'`), while identical retries succeed idempotently.
     - Persist `envio_nombre`, `envio_telefono`, `envio_direccion`, `envio_apto`, `envio_ciudad` in `Venta.objects.create(...)`.
4. **Exposure in dispatch, exports & tourist views (`autenticacion/views.py`, `autenticacion/vistas_reportes.py`)**:
   - `GestionLogisticaProveedorAPIView` (`views.py:2104-2118`): add `'envio': {'nombre': vp.venta.envio_nombre, 'telefono': vp.venta.envio_telefono, 'direccion': vp.venta.envio_direccion, 'apto': vp.venta.envio_apto, 'ciudad': vp.venta.envio_ciudad}` to `turista_data` (additive, non-breaking).
   - `MisProductosTuristaView` (`views.py:2285-2301`): add the same `'envio'` dict to each returned item.
   - `ExportarDespachoProveedorAPIView` (`vistas_reportes.py:198-240`) & `ExportarVentasGlobalesMensualAPIView` (`vistas_reportes.py:290-324`):
     - Prefer `det.venta.envio_telefono` (fallback to profile `telefono` for pre-`0021` rows) in `'telefono'`.
     - Add `'envio_nombre'`, `'envio_telefono'`, `'envio_direccion'` (combining `envio_direccion` + `envio_apto`), and `'envio_ciudad'` to each row dict, and pass `include_shipping=True` to `ExportarManifiestoBase` (`_export_csv`, `_export_xlsx`, `_export_pdf`), leaving `ExportarManifiestoAgenciaAPIView` (`include_shipping=False`) unchanged.
     - In `_export_pdf`: when `include_shipping=True`, include an `'Envío'` column using `Paragraph(escape(...), style_cell)` and rebalance `colWidths` so total width remains `730` inside `landscape(letter)` (`732` usable width).

### 2.2 `P0-02` — Cart Preservation, Wompi Confirmation & Retry Deduplication
1. **Extract `limpiar_carrito_por_venta(venta)` in `autenticacion/compras.py`**:
   - Looks up `Carrito.objects.filter(usuario_id=venta.usuario_id, status=True).first()`.
   - For each `detalle` in `venta.detalles_venta.all()`, locates the matching `Items` row (`producto_id` or `paquetes_id`). If `item.cantidad <= detalle.cantidad`, deletes it; otherwise decrements `item.cantidad -= detalle.cantidad` and saves `cantidad`.
   - Partial cart selection is preserved in all modes (`selected` removed, unselected `remaining` untouched).
2. **Preserve `Items` during `Pendiente` checkout (`autenticacion/compras.py`)**:
   - In `procesar_compra`: call `limpiar_carrito_por_venta(venta)` **only** when `demo` is `True` (`estado_pago == 'Simulado'`).
   - When `not demo` (`estado_pago == 'Pendiente'`), do **not** delete `Items` in `procesar_compra`.
3. **Clear `Items` upon Wompi `APPROVED` confirmation (`autenticacion/wompi.py:148-155`)**:
   - Inside `with transaction.atomic():` in `procesar_evento`, in the `estado == 'APPROVED' and venta.estado_pago == 'Pendiente'` and `finalized <= venta.vence_en` branch, after updating `venta` and `detalles_venta`, call `limpiar_carrito_por_venta(venta)`.
   - On `DECLINED`, `ERROR`, `VOIDED` while `Pendiente`, or late `APPROVED` (`Revision`), or `liberar_pedido`, `Items` is untouched so the buyer retains their cart for retry.
4. **Prevent stale/duplicate pending orders on retry (`autenticacion/compras.py`)**:
   - Inside `procesar_compra`, right after `Usuario.objects.select_for_update().get(pk=user.pk)`:
     1. **Auto-release expired pending orders of `user`**:
        ```python
        ahora = timezone.now()
        vencidas = list(
            Venta.objects.filter(usuario=user, estado_pago='Pendiente', vence_en__lte=ahora)
            .values_list('pk', flat=True)
        )
        for v_pk in vencidas:
            liberar_pedido(v_pk)
        ```
        This guarantees a user is never blocked by their own expired pending order even if the 1-minute `expirar_pedidos` cron has not fired yet.
     2. **Handle `existente` by `clave_operacion`**:
        - If `existente.huella_operacion != huella`: raise `ValidationError({'error': 'Esta clave ya se usó con otra compra.'})`.
        - If `existente.estado_pago == 'Fallido'`: raise `ValidationError({'error': 'Este pedido expiró o fue cancelado. Inicia un nuevo intento de pago.'})` (so a cancelled/expired `clave_operacion` does not return `200` with `checkout_url=None`).
        - Otherwise (`Pendiente` with `vence_en > ahora`, or `Simulado`/`Pagado`): return `(existente, False)` (resumes active Wompi `checkout_url` via `ProcesarPagoView`!).
     3. **Guard against duplicate active pending order with a different `clave_operacion`**:
        - Check `pendiente_igual = Venta.objects.filter(usuario=user, estado_pago='Pendiente', huella_operacion=huella, vence_en__gt=ahora).first()`.
        - If found: raise `ValidationError({'error': 'Ya tienes un pedido pendiente de pago para esta compra. Complétalo o cancélalo para reintentar.', 'venta_id': pendiente_igual.pk})`.
        - Why raise `400` with `venta_id` instead of silently returning `200` or auto-cancelling?
          1. Prevents duplicate `Pendiente` `Venta` rows and duplicate stock/cupo reservations in DB.
          2. Gives the client (`pago.vue`) the `venta_id` so it can immediately resume (`GET /api/venta/<pk>/estado/`) or cancel (`POST /api/venta/<pk>/cancelar/`) the pending order.
          3. Preserves the exact contract tested by `test_tour_fee_and_pending_capacity` (`autenticacion/tests.py:243-248`), which sends the identical payload twice with different `clave_operacion` and asserts `400` on the second call.
   - **Optional helper endpoint for cross-tab recovery** (`autenticacion/vistas_pagos.py` + `urls.py`):
     - Adding `GET /api/venta/pendiente/` (`PedidoPendienteActivoView`, `permission_classes=[IsComprador]`) returning the user's latest non-expired `Pendiente` `Venta` (`{venta_id, total, moneda, estado_pago, checkout_url, vence_en}` or `204`/null payload) allows `pago.vue` to recover or cancel an active pending order even if `sessionStorage` was lost or the user changed cart items before returning to `/pago`.
5. **Interaction with `liberar_pedido` & `expirar_pedidos`**:
   - `expirar_pedidos.py:11-12` queries `Venta.objects.filter(estado_pago='Pendiente', vence_en__lte=timezone.now())` (safely ignoring legacy `vence_en=None` rows) and calls `liberar_pedido(pk)`, which is idempotent (`if venta.estado_pago != 'Pendiente': return False`), restores `Productos.stock`, deletes `ReservaFecha`, marks `Detalles_Venta.estado = 'Cancelado'`, sets `Venta.estado='Cancelado', estado_pago='Fallido'`, and leaves `Items` intact.
   - Because `expirar_pedidos.py` iterates `list(ids)` without per-item error isolation, wrapping each `liberar_pedido(pk)` in `try/except Exception` + logging prevents one bad row from aborting the batch.
6. **Impact on existing tests (`autenticacion/tests.py`)**:
   - `payload(producto, **kwargs)` (`tests.py:41-44`): must include default valid `envio` (`{'nombre': 'Turista Prueba', 'telefono': '3001234567', 'direccion': 'Calle 10 # 20-30', 'apto': '', 'ciudad': 'Leticia'}`) so existing product-checkout tests continue to pass `P0-01` validation.
   - `test_unexpected_failure_rolls_back_and_hides_details` (`tests.py:204-211`): must patch `autenticacion.compras.Detalles_Venta.objects.create` instead of `autenticacion.compras.Items.objects.filter`, because `pending` mode no longer calls `Items.objects.filter` in `procesar_compra`.
   - `test_partial_cart_preserved` (`tests.py:224-230`): must be updated to verify that in `pending` mode `selected` and `remaining` both stay in `Items` until Wompi `APPROVED` confirms (and remain on `DECLINED`), while in `demo` mode `selected` is deleted immediately and `remaining` is preserved.

---

## 3. Caveats

1. **Runtime execution not available in this sandbox**: Per `INFORME_DIAGNOSTICO.md:45`, Django (`python manage.py check/test/makemigrations`) and Node/Docker are not installed on the local host; migration generation/checks and test execution must run in CI or container environment.
2. **Cross-focus coordination inside `M3_checkout_wompi_tz`**:
   - `autenticacion/views.py` (`GestionLogisticaProveedorAPIView`, `MisProductosTuristaView`) and `autenticacion/wompi.py` (`procesar_evento`, `checkout_url`) are also touched by `P0-03` (`venta__estado_pago='Pagado'` filtering), `P0-04` (`VOIDED` stock restoration), and `P0-05` (`checkout_url` line 43 `.replace('+00:00', 'Z')` needs `.astimezone(dt.timezone.utc)` once `TIME_ZONE='America/Bogota'`). The implementer should merge these edits carefully.
   - `frontend_project/src/views/pago.vue` (sending `envio`, keeping `checkout_operacion` until `Pagado`/`Simulado`, clearing on `Fallido`/cancel, handling `venta_id` from `400` or `GET /api/venta/pendiente/`) belongs to the `M3` frontend focus.
3. **Legacy `Venta` rows**: Existing `Venta` rows and `seed_ventas.py` / `seed_compras_agencias.py` rows will have empty strings `''` for `envio_*`; `ExportarDespachoProveedorAPIView` falls back to profile `telefono` / `nombre_u` when `envio_*` is empty.
4. **Lock ordering note**: `procesar_compra` sorts `normalizados` by `('tipo', 'id')` (`'paquete'` before `'producto'`), whereas `liberar_pedido` (`compras.py:120`) uses `order_by('producto_id', 'paquete_id')` (in PostgreSQL `NULLS LAST`, so `Productos` lock before `PaqueteTuristico`). If `expirar_pedidos` runs concurrently on an order containing both a product and a tour while `procesar_compra` locks the same pair, aligning `procesar_compra` or `liberar_pedido` lock order (e.g., `sorted` by `producto` first, then `paquete`, or locking `Usuario` first in `expirar_pedidos`) eliminates theoretical mixed-cart deadlock risk.

---

## 4. Conclusion

Implement `P0-01` and `P0-02` across these exact files and test cases:

1. **`autenticacion/models.py` (`Venta`, lines 466-492)**:
   - Add `envio_nombre` (`CharField(max_length=150, blank=True, default='')`), `envio_telefono` (`CharField(max_length=30, blank=True, default='')`), `envio_direccion` (`CharField(max_length=255, blank=True, default='')`), `envio_apto` (`CharField(max_length=120, blank=True, default='')`), `envio_ciudad` (`CharField(max_length=100, blank=True, default='')`).
2. **`autenticacion/migrations/0021_venta_envio_campos.py`**:
   - Depend on `('autenticacion', '0020_detalles_venta_fk_constraints_indices')` and `AddField` the 5 `envio_*` fields on `venta`.
3. **`autenticacion/schemas.py` (lines 12-16)**:
   - Add `EnvioCompraSerializer` (`nombre`, `telefono`, `direccion`, `apto` optional `allow_blank=True`, `ciudad`) and `envio = EnvioCompraSerializer(required=False, allow_null=True)` on `CompraSerializer`.
4. **`autenticacion/compras.py`**:
   - Add `normalizar_envio(raw_envio, requiere_envio)` validating required lengths (`nombre >= 3`, `telefono >= 7`, `direccion >= 5`, `ciudad >= 2`, `apto` optional) when `has_productos` is true, and returning empty strings when tour-only.
   - Include `envio_normalizado` in `huella` (`compras.py:59`) and save `envio_*` on `Venta.objects.create(...)`.
   - Right after `Usuario.objects.select_for_update().get(pk=user.pk)`, liberate any expired `Pendiente` orders of `user` (`vence_en__lte=now`).
   - Reject `Fallido` `clave_operacion` retries (`400`) and duplicate active `Pendiente` orders (`estado_pago='Pendiente', huella_operacion=huella, vence_en__gt=now`) with `ValidationError({'error': ..., 'venta_id': ...})`.
   - Extract `limpiar_carrito_por_venta(venta)`; call it in `procesar_compra` **only** when `demo` is `True`.
5. **`autenticacion/wompi.py` (lines 148-155)**:
   - Import and call `limpiar_carrito_por_venta(venta)` inside `with transaction.atomic():` when `estado == 'APPROVED'` and `finalized <= venta.vence_en`.
6. **`autenticacion/views.py` (`GestionLogisticaProveedorAPIView` lines 2104-2118, `MisProductosTuristaView` lines 2285-2301) & `autenticacion/vistas_reportes.py` (`ExportarDespachoProveedorAPIView`, `ExportarVentasGlobalesMensualAPIView`, `ExportarManifiestoBase`)**:
   - Return `'envio': {nombre, telefono, direccion, apto, ciudad}` in provider logistics and tourist product views.
   - Include shipping fields in provider CSV/XLSX/PDF exports (with `escape()` in ReportLab `Paragraph` and rebalanced `colWidths` summing to `730`).
7. **Proposed Tests in `autenticacion/tests.py`**:
   - Update `payload()` (`line 41`), `test_unexpected_failure_rolls_back_and_hides_details` (`line 205`), and `test_partial_cart_preserved` (`line 224`).
   - Add tests for:
     1. `test_product_purchase_requires_valid_shipping_and_persists_envio`: missing/incomplete `envio` on product purchase returns `400`; valid `envio` persists all 5 `envio_*` fields on `Venta` and appears in `GestionLogisticaProveedorAPIView`, `MisProductosTuristaView`, and `ExportarDespachoProveedorAPIView` (CSV/XLSX/PDF).
     2. `test_tour_only_purchase_does_not_require_shipping`: tour purchase without `envio` succeeds (`201`) with blank `envio_*` fields.
     3. `test_idempotency_conflict_on_changed_shipping_address`: reusing `clave_operacion` with altered `envio` returns `400`.
     4. `test_pending_checkout_preserves_cart_and_wompi_approval_clears_only_purchased_items`: in `pending` mode, `Items` stay in DB after `procesar/` and after `DECLINED`/`liberar_pedido`, and only purchased items are removed upon Wompi `APPROVED` webhook; `demo` mode clears purchased items immediately.
     5. `test_expired_pending_order_auto_released_on_retry_and_duplicate_active_blocked`: expired `Pendiente` order (`vence_en <= now`) is automatically liberated when user retries checkout (stock/cupo freed, new order `201`); retrying with the expired `clave_operacion` returns `400`; retrying an active non-expired `Pendiente` order with a new `clave_operacion` returns `400` with `venta_id` without creating duplicate `Venta` rows.
     6. `test_expirar_pedidos_command_releases_only_expired_and_preserves_cart`: `call_command('expirar_pedidos')` releases expired `Pendiente` orders, leaves active `Pendiente` and `vence_en=None` rows untouched, restores stock/cupos, and preserves `Items` in cart.

---

## 5. Verification Method

Once implemented in an environment with Django 6.0.2 + PostgreSQL/SQLite:
1. **Schema & migration checks**:
   - `python manage.py check`
   - `python manage.py makemigrations --check --dry-run` (must report `"No changes detected"` after adding `0021_venta_envio_campos.py`)
   - `python manage.py migrate --noinput`
2. **Test suite**:
   - `python manage.py test autenticacion --noinput`
   - `DEBUG=false python manage.py check --deploy --tag security --fail-level WARNING`
   - `python scripts/versionamiento.py check`
3. **Branch safety**:
   - `git rev-parse main` must still equal `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`.
4. **Invalidation conditions**:
   - Any migration drift detected by `makemigrations --check --dry-run`.
   - Any regression in `SecurityTests`, `ConcurrencyTests`, `WompiTests`, or `DataIntegrityAndReportsTests`.
