# Handoff Report — `explorer_m3_wompi_queries_tz` (`M3_checkout_wompi_tz` Focus 2)

**Summary**: Completed read-only investigation for `P0-03` (`estado_pago='Pagado'` query filters), `P0-04` (Wompi `VOIDED` stock restoration, `'Reembolso'` vs `'Reembolsado'` detail statuses, idempotency, locking order), `P0-05` (`TIME_ZONE = 'America/Bogota'` unification and UTC `.date()`/`.strftime()`/Wompi `Z` traps), and concrete test additions for `autenticacion/tests.py`. `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`) and project source files were not modified.

---

## 1. Observation

### 1.1 `Venta.estado_pago` Values & `Simulado` Behavior (`P0-03`)
1. `autenticacion/models.py:471`: `Venta.estado_pago` choices are strictly:
   `[('Pendiente', 'Pendiente'), ('Pagado', 'Pagado'), ('Simulado', 'Simulado'), ('Fallido', 'Fallido'), ('Reembolsado', 'Reembolsado'), ('Revision', 'Revision')]`.
   There is **no** `'Expirado'` state; expired pending orders are transitioned by `liberar_pedido()` (`autenticacion/compras.py:131`) to `venta.estado = 'Cancelado'`, `venta.estado_pago = 'Fallido'`, and `det.estado = 'Cancelado'`.
2. `autenticacion/compras.py:97-98`: When `settings.CHECKOUT_MODE == 'demo'` (`demo = True`), `procesar_compra` creates `Venta` with `estado='Completado'` and `estado_pago='Simulado'` (**not** `'Pagado'`).
3. `autenticacion/wompi.py:149`: When `APPROVED` is verified from Wompi, `procesar_evento` sets `venta.estado_pago = 'Pagado' if settings.WOMPI_ENVIRONMENT == 'prod' else 'Simulado'`. Thus **both** `CHECKOUT_MODE='demo'` and Wompi Sandbox (`WOMPI_ENVIRONMENT='test'`) produce `'Simulado'`, **not** `'Pagado'`.
4. `autenticacion/vistas_liquidacion.py:81, 152, 154`: Already filters strictly `venta__estado_pago='Pagado'` (deliberately excluding `'Simulado'`, verified by `autenticacion/tests.py:280-286` and `607-612`).
5. `autenticacion/operaciones_pedidos.py:24, 58`: Allows `('Pagado', 'Simulado')` for `cambiar_producto` and `cancelar_tour`.
6. `documentacion/seguridad-implementada.md:18`: Historical pre-Wompi `Venta` rows migrated in `0014`/`0015` received `estado_pago='Pendiente'` even when `venta.estado == 'Completado'` and `detalle.estado == 'Confirmado'`.

### 1.2 Queries Currently Leaking Non-Paid Orders (`P0-03`)
Inspected all operational, KPI, report, experiencia, recorrido, and catalog queries:

| File & Lines | Query / View | Current Filter | Leaked States |
|---|---|---|---|
| `autenticacion/views.py:1085-1152, 1184` | `DashboardKPIsView._get_agencia_kpis` | `Detalles_Venta.objects.filter(paquete__in=paquetes_ids)` + `.exclude(estado__in=['Cancelado', 'Rechazado'])` | `Pendiente`, `Fallido`, `Reembolsado`, `Revision`, `Simulado`; also fails to exclude `Reembolso`/`Reembolsado` in detail status |
| `autenticacion/views.py:1225-1295` | `DashboardKPIsView._get_proveedor_kpis` | `Detalles_Venta.objects.filter(producto__in=productos_ids)` + `.exclude(estado__in=['Cancelado', 'Rechazado'])`; `Venta.objects.filter(detalles_venta__producto__in=...)` (line `1253`) | `Pendiente`, `Fallido`, `Reembolsado`, `Revision`, `Simulado` in revenue, units sold, pending count, ratings, charts, and `Total Clientes`; also fails to exclude `Reembolsado`/`Devuelto` |
| `autenticacion/views.py:1668-1671` | `MisReservasView.get` | `Detalles_Venta.objects.filter(venta__usuario=request.user, paquete__isnull=False)` | `Pendiente` (`Pendiente de Pago`), `Fallido` (`Cancelado`), `Revision`, `Reembolsado`, `Simulado` |
| `autenticacion/views.py:1856, 1860, 2000` | `GestionLogisticaAgenciaAPIView.get` | `Detalles_Venta.objects.filter(paquete__in=...)`; `ReservaFecha.objects.filter(paquete__agencia_id=user.pk)`; `Detalles_Venta.objects.filter(paquete__in=..., estado='Cancelado')` | `Pendiente` holds leak into `reservasAgrupadas` (`Pendiente de Pago`); `Fallido` leaks into `rechazadosAgrupados` (line `1951`) and `cancelaciones` (`monto_reembolso` at `2009`!) |
| `autenticacion/views.py:2052` | `GestionLogisticaProveedorAPIView.get` | `Detalles_Venta.objects.filter(producto__in=...)` | `Pendiente`, `Fallido`, `Revision`, `Simulado` |
| `autenticacion/views.py:2242-2247` | `MisProductosTuristaView.get` | `Detalles_Venta.objects.filter(venta__usuario=user, producto__isnull=False)` | `Pendiente` (`Pendiente de Pago`), `Fallido` (`Cancelado`), `Revision`, `Simulado` |
| `autenticacion/vistas_reportes.py:44, 49` | `ExportarManifiestoAgenciaAPIView.post` | `ReservaFecha.objects.filter(paquete=paquete, ...)` | `Pendiente` holds leak into passenger manifest (and any `ReservaFecha` tied to non-paid/cancelled detail) |
| `autenticacion/vistas_reportes.py:146-149, 175-179, 188-191` | `ExportarDespachoProveedorAPIView.post` | `Detalles_Venta.objects.filter(id__in=...)` / `Detalles_Venta.objects.filter(producto=producto, ...)` | `Pendiente`, `Fallido`, `Reembolsado`, `Revision`, `Simulado` |
| `autenticacion/vistas_reportes.py:277-281` | `ExportarVentasGlobalesMensualAPIView.post` | `Detalles_Venta.objects.filter(producto__in=mis_productos_ids, venta__fecha__year=y, venta__fecha__month=m)` | `Pendiente`, `Fallido`, `Revision`, `Simulado` |
| `autenticacion/vistas_experiencias.py:30-44` | `ExperienciasDashboardView.get` | `Detalles_Venta.objects.filter(paquete__in=..., estado='Confirmado'/'Realizado')` | Legacy `Confirmado` rows with `venta.estado_pago='Pendiente'` |
| `autenticacion/vistas_experiencias.py:225-241` | `MisExperienciasTuristaView.get` | `Detalles_Venta.objects.filter(venta__usuario=user, paquete__isnull=False, estado='Confirmado'/'Realizado')` | Legacy `Confirmado` rows with `venta.estado_pago='Pendiente'` |
| `autenticacion/vistas_experiencias.py:147, 160` | `DetalleFeedbackView.get/post` | `get_object_or_404(Detalles_Venta, pk=pk, venta__usuario=request.user)` | Allows rating `Pendiente`/`Fallido`/`Cancelado`/`Reembolsado` items (`P1-04` overlap) |
| `autenticacion/vistas_recorridos.py:107-110, 288-290` | `reserva_habilitada`, `RecorridosHabilitadosTuristaView` | `venta__estado='Completado', estado='Confirmado'` (no `venta__estado_pago` filter) | Legacy `Completado` rows with `venta.estado_pago='Pendiente'` |
| `autenticacion/views.py:265-267, 647-648, 800-801` | `PaquetesTuristicos`, `CatalogoTours`, `CatalogoProductos` raw SQL | `SELECT SUM(dv.cantidad) FROM autenticacion_detalles_venta dv WHERE ...` and `COUNT(ec.id)` | `Pendiente`, `Fallido`, `Cancelado`, `Rechazado`, `Reembolsado` in `reservas_totales`, `ventas_totales`, `num_calificaciones` |
| `autenticacion/serializers.py:371, 435, 452, 500, 517, 563, 568, 789` & `serializers_productos.py:53, 58` | `get_reservas_totales`, `get_ventas_totales`, `get_num_calificaciones` | `Detalles_Venta.objects.filter(...)` without `venta__estado_pago` or state exclusion | Same leaks in `SerializerCatalogoTour`, `SerializerDetalleTour`, `SerializerCatalogoProducto`, `SerializerDetalleProducto`, `SerializersPaquetes`, `ProductoSerializer` |
| *(Intentional hold)* `autenticacion/views.py:268-277, 650-657`; `serializers.py:24-36, 381-392` | `cupos_disponibles` / `calcular_cupos_disponibles` | `ReservaFecha` where `venta__estado__in=['Completado', 'Pendiente']` excluding `['Cancelado', 'Rechazado']` | Intentionally includes active `Pendiente` 30-min holds (`vence_en`); should also exclude `'Reembolso'`/`'Reembolsado'` |

### 1.3 Wompi `VOIDED` Stock Restoration & Detail Statuses (`P0-04`)
1. `autenticacion/wompi.py:164-170`:
   ```python
   elif estado == 'VOIDED' and venta.estado_pago in {'Pagado', 'Simulado'}:
       venta.estado_pago = 'Reembolsado'
       venta.estado = 'Cancelado'
       venta.detalles_venta.update(estado='Reembolsado')
       venta.reservas_fecha_venta.all().delete()
       resultado = 'Anulado'
   ```
   - Does **not** restore `Productos.stock` (decremented at `autenticacion/compras.py:105-106`).
   - Uses `'Reembolsado'` for **all** `detalles_venta`, including package details!
2. `autenticacion/models.py:494-509`:
   - `ESTADO_PRODUCTO_CHOICES`: `'Reembolsado'` (line `498`).
   - `ESTADO_PAQUETE_CHOICES`: `'Reembolso'` (line `508`).
3. `autenticacion/vistas_liquidacion.py:222` includes both `'Reembolsado'` and `'Reembolso'` in `_get_estados_por_tipo("reembolso")` (though line `229` `_tipo_movimiento` omits `'Reembolso'`, relevant for `M4`).
4. `frontend_project/src/views/mis-productos.vue:55, 72, 393`, `frontend_project/src/components/perfil/GestionReservas.vue:596`, and `frontend_project/src/components/perfil/VentasProveedor.vue:65`: all use `'Reembolsado'` for product details. `mis-reservas.vue:118-127` groups `Confirmado`, `Realizado`, `Rechazado`, and everything else under `canceladas`.
5. `autenticacion/operaciones_pedidos.py:35-37`: `cambiar_producto` already increments `prod.stock += detalle.cantidad` when transitioning `'Pendiente de Empaque' -> 'Cancelado'` or `'Rechazado'`.
6. `documentacion/seguridad-implementada.md:82`: Explicitly states *"VOIDED después de aprobación elimina el respaldo liquidable y registra Reembolsado; no repone productos físicos entregados."*
7. Locking order across transaction engine:
   - `wompi.py:127-129`: `Usuario` (`sorted(owners)`) → `Venta`.
   - `compras.py:117-127` (`liberar_pedido`): `Venta` → `Detalles_Venta.order_by('producto_id', 'paquete_id')` → `Productos` / `PaqueteTuristico`.
   - `operaciones_pedidos.py:16-21, 52-63`: `Usuario` (`sorted({owner, buyer})`) → `Detalles_Venta` → `Productos` / `PaqueteTuristico`.
8. Idempotency in `wompi.py`:
   - Checksum deduplication (`wompi.py:107, 130`: `EventoPago.objects.filter(checksum=checksum).exists()`).
   - State guard (`wompi.py:164`: `venta.estado_pago in {'Pagado', 'Simulado'}`) blocks re-execution even if a second `VOIDED` webhook arrives with a new `timestamp`/`checksum`.

### 1.4 Timezone (`TIME_ZONE = 'America/Bogota'`) (`P0-05`)
1. `amazoniaviva/settings.py:243, 246, 253`: `TIME_ZONE = 'UTC'`, `RECORRIDOS_ZONA_HORARIA = config('RECORRIDOS_ZONA_HORARIA', default='America/Bogota')`, `USE_TZ = True`.
2. **Critical Django `USE_TZ=True` semantics**: Changing `TIME_ZONE = 'America/Bogota'` makes `timezone.localdate()`, `timezone.localtime()`, and ORM `__date` / `TruncDate` / `TruncMonth` operate in `America/Bogota` (UTC-5). However, `timezone.now()` **still** returns UTC (`+00:00`), so `timezone.now().date()`, `date.today()`, `dt.date()`, and `timezone.now().strftime(...)` **remain UTC or OS-clock**!
3. Every affected location observed in `autenticacion/`:
   - `autenticacion/models.py:363` (`PaqueteTuristico.save`): `timezone.now().date()` (UTC).
   - `autenticacion/serializers.py:303` (`SerializersCreateNewPack.validate`): `timezone.now().date()` (UTC).
   - `autenticacion/views.py:601` (`CatalogoTours.get`): `tz.now().date()` (UTC).
   - `autenticacion/views.py:1064-1066` (`DashboardKPIsView.get`): `now = timezone.now()`, `now.month`, `now.year` (UTC month boundary at 19:00 COT!).
   - `autenticacion/views.py:1126, 1274` (`DashboardKPIsView._get_*_kpis`): `timezone.now().date()` (UTC).
   - `autenticacion/views.py:1794` (`MisReservasView.get`): `detalle.venta.fecha.date()` (UTC date of `DateTimeField`).
   - `autenticacion/views.py:1844, 1969, 2008` (`GestionLogisticaAgenciaAPIView.get`): `date.today()` (`1844`), `det.venta.fecha.date()` (`1969`), `str(dc.venta.fecha)` (`2008`).
   - `autenticacion/views.py:2086` (`GestionLogisticaProveedorAPIView.get`): `vp.venta.fecha.date()`.
   - `autenticacion/vistas_experiencias.py:50, 77, 251, 311`: `det.venta.fecha.date()` (`50, 251`), `ev.fecha_subida.strftime(...)` (`77`), `date.today()` (`311`).
   - `autenticacion/vistas_reportes.py:95, 218, 308`: `venta.fecha.strftime('%Y-%m-%d %H:%M')` formats UTC when `venta.fecha` is UTC.
   - `autenticacion/vistas_liquidacion.py:197, 419, 472, 486, 522`: `v.fecha.isoformat()` (`197`, sliced `[:10]` at `450, 493`) and `timezone.now().strftime(...)` (`419, 472, 486, 522`) (owned by M4, documented for completeness).
   - `autenticacion/management/commands/seed_paquetes.py:98, 209` (`date.today()`) and `seed_ventas.py:77` (`timezone.now().date()`).
   - **Critical Wompi formatting trap (`autenticacion/wompi.py:43`)**:
     `vencimiento = venta.vence_en.isoformat(timespec='milliseconds').replace('+00:00', 'Z')`
     Under PostgreSQL with `TIME_ZONE = 'America/Bogota'`, a `Venta` reloaded from DB (e.g., via `EstadoPedidoView` -> `checkout_url(venta)`) can have `venta.vence_en` with `-05:00` offset, causing `.replace('+00:00', 'Z')` to emit `...-05:00` instead of UTC `...Z` expected by Wompi!
   - Already safe/correct:
     - `autenticacion/compras.py:26, 30` (`timezone.localdate()` — automatically switches to Bogotá once `TIME_ZONE = 'America/Bogota'`).
     - `autenticacion/operaciones_pedidos.py:61` (`timezone.localdate()` — automatically switches to Bogotá).
     - `autenticacion/vistas_recorridos.py:38-40` (`fecha_de_hoy()` uses `ZoneInfo(settings.RECORRIDOS_ZONA_HORARIA)`).
     - `autenticacion/views.py:1711` and `vistas_experiencias.py:27, 222` (call `fecha_de_hoy()`).
   - Existing tests in `autenticacion/tests.py`:
     - Lines `241, 251, 259, 261, 429, 1454` use `timezone.localdate()`; `1546-1547` use `timezone.localtime()`/`timezone.localdate()`; `1133-1143, 1165-1168` test `fecha_de_hoy()` using UTC-aware `03:00 UTC` mock. None break when `TIME_ZONE = 'America/Bogota'`; `1546-1547` actually *depend* on `venta__fecha__date` matching `timezone.localdate(venta.fecha)`.

---

## 2. Logic Chain

1. **From Observation 1.1 & 1.2 → Exact `P0-03` Filter Strategy**:
   - Because `Venta.estado_pago` defaults to `'Pendiente'` and `liberar_pedido()` sets `'Fallido'`, any query on `Detalles_Venta` or `ReservaFecha` without a `venta__estado_pago` filter exposes unpaid/abandoned/failed checkouts and inflates revenue/counts in `DashboardKPIsView`, `GestionLogistica*`, `MisReservasView`, `MisProductosTuristaView`, `Exportar*`, and catalog totals.
   - Because historical pre-Wompi rows carry `venta.estado='Completado', detalle.estado='Confirmado', venta.estado_pago='Pendiente'`, `ExperienciasDashboardView`, `MisExperienciasTuristaView`, `DetalleFeedbackView`, and `vistas_recorridos` must also require `venta__estado_pago='Pagado'`.
   - **Important `Simulado` / `Reembolsado` Nuance**:
     - `vistas_liquidacion.py` MUST stay strictly `venta__estado_pago='Pagado'` (never `'Simulado'` or `'Reembolsado'`).
     - `DashboardKPIsView` and `ExportarManifiestoAgenciaAPIView` / `ExportarDespachoProveedorAPIView` / `ExportarVentasGlobalesMensualAPIView` and catalog counters MUST use strictly `venta__estado_pago='Pagado'` (and exclude `['Cancelado', 'Rechazado', 'Reembolsado', 'Reembolso', 'Devuelto']` details) so simulated/unpaid/refunded sales never inflate revenue or passenger/dispatch lists.
     - For `MisReservasView`, `MisProductosTuristaView`, `GestionLogisticaAgenciaAPIView`, `GestionLogisticaProveedorAPIView`:
       - Strict `venta__estado_pago='Pagado'` satisfies `ORIGINAL_REQUEST.md` AC4 and `PROJECT.md` line 23 literally.
       - *Optional refinement to confirm at implementation*: if a previously `Pagado` order is later `VOIDED` by Wompi (`estado_pago='Reembolsado'`), `MisProductosTuristaView`, `GestionLogisticaProveedorAPIView`, and frontend `mis-productos.vue` / `GestionReservas.vue` / `VentasProveedor.vue` have explicit `'Reembolsado'` UI badges in their `Anulados` tabs — so `venta__estado_pago__in=('Pagado', 'Reembolsado')` for `MisProductosTuristaView` and `GestionLogistica*` preserves visibility of voided orders in the `Anulados` tab while still blocking `Pendiente`/`Fallido`/`Revision`/`Simulado`. (Whereas `MisReservasView` and `mis-reservas.vue` have no `Reembolso` badge, though `else` maps to `Canceladas`).
       - Note on Sandbox E2E (`WOMPI_ENVIRONMENT='test'`): since `wompi.py:149` writes `'Simulado'` in test mode, any Sandbox E2E check of `MisReservasView`/`MisProductosTuristaView`/`GestionLogistica*` would see empty lists under strict `'Pagado'` unless either Sandbox E2E verifies via `/api/venta/<id>/estado/` + DB, OR an explicit setting-gated helper (`('Pagado', 'Simulado')` ONLY when `settings.CHECKOUT_MODE == 'demo' or (settings.PAYMENT_PROVIDER == 'wompi' and settings.WOMPI_ENVIRONMENT == 'test')`) is used for non-financial list views — **never** for `vistas_liquidacion.py` or `DashboardKPIsView`! (Caution: because `WOMPI_ENVIRONMENT` defaults to `'test'` in `settings.py:48`, any helper MUST also check `PAYMENT_PROVIDER == 'wompi'` so default unit tests remain strict `'Pagado'`).

2. **From Observation 1.3 → Exact `P0-04` `VOIDED` Implementation**:
   - Inside `wompi.py:164-169`, `owners` and `venta` are already locked under `transaction.atomic()`.
   - Locking `venta.detalles_venta.select_for_update().order_by('producto_id', 'paquete_id', 'pk')` matches the lock hierarchy of `compras.py:120` (`liberar_pedido`) and `operaciones_pedidos.py:16-21`, guaranteeing deadlock freedom with concurrent `procesar_compra`, `cambiar_producto`, `cancelar_tour`, and `SolicitarRetiroView`.
   - Iterating each `detalle`:
     - If `detalle.producto_id`:
       - Restore `Productos.stock += detalle.cantidad` **only** if `detalle.estado == 'Pendiente de Empaque'` (using `Productos.objects.select_for_update().filter(pk=detalle.producto_id).first()`). Items already `'Cancelado'` or `'Rechazado'` already had stock restored by `operaciones_pedidos.py:35-37`; items `'Enviado'`/`'En Tránsito'`/`'Llegó'`/`'Entregado'`/`'Devuelto'` have left the warehouse (`seguridad-implementada.md:82`); items `'Reembolsado'` were already refunded.
       - Set `detalle.estado = 'Reembolsado'` and save `update_fields=['estado']`.
     - Else (`detalle.paquete_id`):
       - Lock `PaqueteTuristico.objects.select_for_update().filter(pk=detalle.paquete_id).first()` (matching `liberar_pedido`).
       - Set `detalle.estado = 'Reembolso'` (exact `ESTADO_PAQUETE_CHOICES` value at `models.py:508`) and save `update_fields=['estado']`.
   - Delete `venta.reservas_fecha_venta.all().delete()`, set `venta.estado_pago = 'Reembolsado'`, `venta.estado = 'Cancelado'`, `resultado = 'Anulado'`.
   - Idempotency is guaranteed at 3 levels: `EventoPago(checksum unique)`, `if estado == 'VOIDED' and venta.estado_pago in {'Pagado', 'Simulado'}`, and `detalle.estado == 'Pendiente de Empaque'`.

3. **From Observation 1.4 → Exact `P0-05` `America/Bogota` Unification**:
   - Setting `TIME_ZONE = 'America/Bogota'` in `amazoniaviva/settings.py:243` automatically fixes `compras.py:26,30`, `operaciones_pedidos.py:61`, and Django ORM `__date` / `TruncDate` / `TruncMonth` lookups.
   - Replacing every remaining `timezone.now().date()`, `date.today()`, `<dt>.date()`, and unlocalized `strftime` with `timezone.localdate()`, `timezone.localdate(<dt>)`, and `timezone.localtime(<dt>)` eliminates the 19:00–23:59 COT (00:00–04:59 UTC) day-shift across `models.py`, `serializers.py`, `views.py`, `vistas_experiencias.py`, and `vistas_reportes.py`.
   - Converting `venta.vence_en.astimezone(dt_timezone.utc)` in `wompi.py:43` prevents PostgreSQL `TIME_ZONE='America/Bogota'` from breaking Wompi's UTC `Z` `expiration-time` format.

---

## 3. Caveats

1. **Test execution blocked in local sandbox**: As documented in `INFORME_DIAGNOSTICO.md`, Django/Python dependencies (`django`, `psycopg2`, `openpyxl`, `reportlab`) are not installed in this host sandbox, so all conclusions are derived from static inspection of source files and `git diff`. Runtime verification must be executed in CI or a Python/Django environment.
2. **Design choice on `'Pagado'` vs `('Pagado', 'Reembolsado')` vs `'Simulado'`**:
   - `DashboardKPIsView`, `vistas_liquidacion.py`, and `Exportar*` reports must strictly require `venta__estado_pago='Pagado'`.
   - For `MisProductosTuristaView` and `GestionLogistica*`, excluding `'Reembolsado'` (strict `'Pagado'`) hides Wompi-voided orders from the `Anulados` tab; including `('Pagado', 'Reembolsado')` keeps them visible under `Anulados` while still blocking `Pendiente`/`Fallido`/`Revision`/`Simulado`. Implementer/orchestrator should confirm whether strict `'Pagado'` or `('Pagado', 'Reembolsado')` is preferred for those list views (strict `'Pagado'` satisfies AC4 verbatim).
3. **`vistas_liquidacion.py` ownership (`M4`)**: `vistas_liquidacion.py:229` (`_tipo_movimiento` missing `'Reembolso'`), `197`, and `419/472/486/522` (`timezone.now().strftime`) belong to `M4_liquidacion_catalogo_carrito` per `PROJECT.md:26` and are noted here only for awareness.
4. **In-flight M3 sibling focus areas**: `Venta` shipping fields (`P0-01`) and Wompi cart preservation (`P0-02`) are covered by sibling explorers (`explorer_m3_backend_schema`, `explorer_m3_frontend_pago`) and do not conflict with the edits specified here.

---

## 4. Conclusion — Exact Implementation Plan

### 4.1 `P0-03`: Query Filters (`venta__estado_pago='Pagado'`)
1. **`autenticacion/views.py`**:
   - **`DashboardKPIsView.get` (`1064-1066`)**: use `now = timezone.localtime()`.
   - **`DashboardKPIsView._get_agencia_kpis` (`1085, 1101, 1126, 1184`)**:
     - `detalles_base = Detalles_Venta.objects.filter(paquete__in=paquetes_ids, venta__estado_pago='Pagado')`
     - Exclude `estado__in=['Cancelado', 'Rechazado', 'Reembolso', 'Reembolsado']` at lines `1091, 1096, 1112, 1144`.
     - Add `detalle_venta__venta__estado_pago='Pagado'` to `ExperienciaCalificacion.objects.filter(...)` at lines `1101` and `1184`.
   - **`DashboardKPIsView._get_proveedor_kpis` (`1225, 1247, 1253, 1274`)**:
     - `detalles_base = Detalles_Venta.objects.filter(producto__in=productos_ids, venta__estado_pago='Pagado')`
     - Exclude `estado__in=['Cancelado', 'Rechazado', 'Reembolsado', 'Devuelto']` at lines `1231, 1236, 1261, 1291`.
     - Add `detalle_venta__venta__estado_pago='Pagado'` at line `1247`.
     - Add `estado_pago='Pagado'` to `Venta.objects.filter(...)` at line `1253`.
   - **`MisReservasView.get` (`1668-1671`)**:
     - Add `venta__estado_pago='Pagado'` (and `venta__estado_pago__in=('Pagado', 'Reembolsado')` only if voided bookings should show in `Canceladas`, noting `mis-reservas.vue` expects `Confirmado`/`Realizado`/`Rechazado`/`Cancelado`).
   - **`GestionLogisticaAgenciaAPIView.get` (`1856, 1860, 2000`)**:
     - Add `venta__estado_pago='Pagado'` to `detalles_qs` (`1856`), `reservas_query` (`1860`), and `detalles_cancelados` (`2000`).
     - In `is_rejected` (`1874`) and `1953`, also include `'Reembolso'` if `Reembolsado` sales are ever surfaced.
   - **`GestionLogisticaProveedorAPIView.get` (`2052`)**:
     - Add `venta__estado_pago='Pagado'` (or `venta__estado_pago__in=('Pagado', 'Reembolsado')` if `Reembolsado` items should appear in `rechazadosAgrupados` with `is_rejected_p = vp.estado in ['Cancelado', 'Rechazado', 'Reembolsado', 'Devuelto']` at `2076`).
   - **`MisProductosTuristaView.get` (`2244`)**:
     - Add `venta__estado_pago='Pagado'` (or `('Pagado', 'Reembolsado')` if refunded orders should stay visible in the `Anulados` tab).
   - **Catalog raw SQL (`265-267`, `647-648`, `800-801`)**:
     - Join `autenticacion_venta v ON v.id = dv.venta_id` and filter `v.estado_pago = 'Pagado'` (and `dv.estado NOT IN ('Cancelado', 'Rechazado', 'Reembolso', 'Reembolsado', 'Devuelto')` for `reservas_totales`/`ventas_totales`).
2. **`autenticacion/vistas_reportes.py`**:
   - **`ExportarManifiestoAgenciaAPIView.post` (`44, 49`)**: add `venta__estado_pago='Pagado'` and filter out cancelled/rejected/refunded details (e.g., `venta_id__in=Detalles_Venta.objects.filter(paquete=paquete, venta__estado_pago='Pagado').exclude(estado__in=['Cancelado', 'Rechazado', 'Reembolso', 'Reembolsado']).values('venta_id')`).
   - **`ExportarDespachoProveedorAPIView.post` (`146, 175, 188`)**: add `venta__estado_pago='Pagado'` in all 3 queryset branches.
   - **`ExportarVentasGlobalesMensualAPIView.post` (`277`)**: add `venta__estado_pago='Pagado'`.
3. **`autenticacion/vistas_experiencias.py`**:
   - `ExperienciasDashboardView.get` (`30, 41`): add `venta__estado_pago='Pagado'`.
   - `MisExperienciasTuristaView.get` (`225, 237`): add `venta__estado_pago='Pagado'`.
   - `DetalleFeedbackView.get/post` (`147, 160`): add `venta__estado_pago='Pagado'` (and exclude cancelled/rejected/refunded states in `post`).
4. **`autenticacion/vistas_recorridos.py`**:
   - `reserva_habilitada` (`107-110`) and `RecorridosHabilitadosTuristaView.get` (`288-290`): add `venta__estado_pago='Pagado'` alongside `venta__estado='Completado', estado='Confirmado'`.
5. **`autenticacion/serializers.py` & `autenticacion/serializers_productos.py`**:
   - `serializers.py:371, 435, 500, 563, 789` and `serializers_productos.py:53`: add `venta__estado_pago='Pagado'` and `.exclude(estado__in=['Cancelado', 'Rechazado', 'Reembolso', 'Reembolsado', 'Devuelto'])`.
   - `serializers.py:452, 517, 568` and `serializers_productos.py:58`: add `detalle_venta__venta__estado_pago='Pagado'`.
   - `serializers.py:24-27, 381-386`: add `'Reembolso'`, `'Reembolsado'` to `detalles_excluidos` / `detalles_cancelados`, keeping `'Pendiente'` active holds in `ReservaFecha`.

### 4.2 `P0-04`: Wompi `VOIDED` Stock Restoration (`autenticacion/wompi.py:164-169`)
Replace lines `164-169` in `autenticacion/wompi.py` with:
```python
        elif estado == 'VOIDED' and venta.estado_pago in {'Pagado', 'Simulado'}:
            for detalle in venta.detalles_venta.select_for_update().order_by('producto_id', 'paquete_id', 'pk'):
                if detalle.producto_id:
                    if detalle.estado == 'Pendiente de Empaque':
                        producto = Productos.objects.select_for_update().filter(pk=detalle.producto_id).first()
                        if producto:
                            producto.stock += detalle.cantidad
                            producto.save(update_fields=['stock'])
                    detalle.estado = 'Reembolsado'
                elif detalle.paquete_id:
                    PaqueteTuristico.objects.select_for_update().filter(pk=detalle.paquete_id).first()
                    detalle.estado = 'Reembolso'
                detalle.save(update_fields=['estado'])
            venta.reservas_fecha_venta.all().delete()
            venta.estado_pago = 'Reembolsado'
            venta.estado = 'Cancelado'
            resultado = 'Anulado'
```
Also in `wompi.py:150` (`APPROVED`), order locks deterministically: `venta.detalles_venta.select_for_update().order_by('pk')`.

### 4.3 `P0-05`: `TIME_ZONE = 'America/Bogota'` Unification
1. `amazoniaviva/settings.py:243`: change `TIME_ZONE = 'UTC'` → `TIME_ZONE = 'America/Bogota'` (keep `USE_TZ = True` and `RECORRIDOS_ZONA_HORARIA`).
2. `autenticacion/wompi.py:43`: convert `venta.vence_en` to UTC explicitly before formatting `'Z'`:
   `from datetime import timezone as dt_timezone`
   `vencimiento = venta.vence_en.astimezone(dt_timezone.utc).isoformat(timespec='milliseconds').replace('+00:00', 'Z')`
3. Replace UTC/naive date calls with `timezone.localdate()` / `timezone.localdate(<dt>)` / `timezone.localtime(<dt>)`:
   - `autenticacion/models.py:363`: `timezone.now().date()` → `timezone.localdate()`
   - `autenticacion/serializers.py:303`: `timezone.now().date()` → `timezone.localdate()`
   - `autenticacion/views.py:601`: `tz.now().date()` → `tz.localdate()`
   - `autenticacion/views.py:1064`: `now = timezone.now()` → `now = timezone.localtime()`
   - `autenticacion/views.py:1126, 1274`: `timezone.now().date()` → `timezone.localdate()`
   - `autenticacion/views.py:1794`: `detalle.venta.fecha.date()` → `timezone.localdate(detalle.venta.fecha)`
   - `autenticacion/views.py:1844`: `date.today()` → `timezone.localdate()`
   - `autenticacion/views.py:1969`: `det.venta.fecha.date()` → `timezone.localdate(det.venta.fecha)`
   - `autenticacion/views.py:2008`: `str(dc.venta.fecha)` → `str(timezone.localdate(dc.venta.fecha))`
   - `autenticacion/views.py:2086`: `vp.venta.fecha.date()` → `timezone.localdate(vp.venta.fecha)`
   - `autenticacion/vistas_experiencias.py:50, 251`: `det.venta.fecha.date()` → `timezone.localdate(det.venta.fecha)`
   - `autenticacion/vistas_experiencias.py:77`: `ev.fecha_subida.strftime(...)` → `timezone.localtime(ev.fecha_subida).strftime(...)`
   - `autenticacion/vistas_experiencias.py:311`: `date.today()` → `timezone.localdate()`
   - `autenticacion/vistas_reportes.py:95, 218, 308`: `*.venta.fecha.strftime('%Y-%m-%d %H:%M')` → `timezone.localtime(*.venta.fecha).strftime('%Y-%m-%d %H:%M')`
   - `autenticacion/management/commands/seed_paquetes.py:98, 209` and `seed_ventas.py:77`: replace `date.today()` / `timezone.now().date()` with `timezone.localdate()`.

### 4.4 Proposed Tests for `autenticacion/tests.py`
1. **In `WompiTests` (`P0-04` + `P0-05`)**:
   - `test_voided_paid_product_restores_stock_once_and_marks_reembolsado`: buy product (stock 3→2), webhook `APPROVED` (`Pagado`), webhook `VOIDED` → stock=3, `estado_pago='Reembolsado'`, `estado='Cancelado'`, `detalle.estado='Reembolsado'`. Resend identical webhook AND send a second distinct `VOIDED` webhook (different timestamp/checksum) → stock stays 3.
   - `test_voided_mixed_order_sets_reembolso_on_package_and_reembolsado_on_product`: checkout with 1 product (`Pendiente de Empaque`) + 1 tour (`Confirmado` + `ReservaFecha`), `APPROVED`, then `VOIDED` → product `detalle.estado == 'Reembolsado'` + stock restored; package `detalle.estado == 'Reembolso'`; `ReservaFecha.objects.count() == 0`.
   - `test_voided_does_not_double_restore_cancelled_or_delivered_product`:
     - Subcase A: cancel item via `/api/mis-productos/cancelar/` (`stock` restored 2→3), then `VOIDED` → `stock` stays 3.
     - Subcase B: mark item `'Entregado'`, then `VOIDED` → `stock` stays 2, `detalle.estado == 'Reembolsado'`, `_calcular_saldos(self.proveedor)['saldo_disponible'] == 0`.
   - `test_checkout_url_expiration_always_utc_z_under_bogota_tz`: call `self.venta.refresh_from_db()` then `checkout_url(self.venta)` → `expiration-time` ends with `'Z'` and does not contain `'-05:00'`.
2. **In a new `OperationalPaymentFilterTests` class (`P0-03`)**:
   - Create `Pagado`, `Pendiente`, `Fallido` (`Cancelado` detail), `Simulado`, and `Revision` sales (both products and tours, including a legacy `Completado`/`Confirmado` with `estado_pago='Pendiente'`) for the same tourist/agency/provider.
   - Assert `DashboardKPIsView` (`/api/dashboard/stats/`) for both agency and provider sums **only** the `Pagado` non-cancelled item(s) in `Ingresos Totales`, `Tours Vendidos`, `Total Productos Vendidos`, `Total Clientes`, and `chart_data`.
   - Assert `MisReservasView` (`/api/mis-reservas/`), `MisProductosTuristaView` (`/api/mis-productos/`), `GestionLogisticaAgenciaAPIView` (`/api/agencia/gestion-logistica/`), and `GestionLogisticaProveedorAPIView` (`/api/proveedor/gestion-logistica/`) exclude `Pendiente`, `Fallido`, and `Revision` rows.
   - Assert `ExportarManifiestoAgenciaAPIView`, `ExportarDespachoProveedorAPIView`, and `ExportarVentasGlobalesMensualAPIView` return `404` when only `Pendiente`/`Fallido` orders exist, and include only `Pagado` rows when mixed.
   - Assert `ExperienciasDashboardView`, `MisExperienciasTuristaView`, `RecorridosHabilitadosTuristaView`, and `RecorridoTuristaView` exclude legacy `Confirmado` rows with `venta.estado_pago='Pendiente'`.
   - Assert `/api/catalogo/tours/` and `/api/catalogo/productos/` `reservas_totales` / `ventas_totales` exclude unpaid/cancelled rows.
3. **In a new `TimezoneBogotaTests` class (`P0-05`)**:
   - Assert `settings.TIME_ZONE == 'America/Bogota'` and `settings.USE_TZ is True`.
   - Mock `django.utils.timezone.now` at `2026-10-29T03:00:00Z` (= `2026-10-28 22:00 COT`):
     - `PaqueteTuristico(fecha_realizacion=date(2026, 10, 28), activo=True).save()` keeps `activo=True`.
     - `GET /api/catalogo/tours/` does NOT deactivate fixed package with `fecha_realizacion=date(2026, 10, 28)`.
     - `procesar_compra` accepts fixed tour on `2026-10-28` and flexible tour on `2026-11-04` (`+7` days from `2026-10-28`), and rejects `2026-11-03`.
     - `cancelar_tour` allows cancelling a tour scheduled on `2026-10-28`.
   - Create a `Pagado` sale at `2026-11-01T02:00:00Z` (`2026-10-31 21:00 COT`) and verify `MisReservasView` `fecha_compra == '2026-10-31'`, `GestionLogisticaProveedorAPIView` groups under `'2026-10-31'`, and `DashboardKPIsView` `?month=10&year=2026` counts it in October.

---

## 5. Verification Method

Once the worker applies the changes in `M3`:
1. **Static & Settings Verification**:
   - Confirm `git rev-parse main` equals `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`.
   - Run `grep -rnE "timezone\.now\(\)\.date\(\)|date\.today\(\)|\.fecha\.date\(\)" autenticacion/ | grep -v migrations` → must return zero matches in runtime code (all replaced by `timezone.localdate()`).
2. **Django & Test Suite (in CI or Python/Postgres environment)**:
   ```bash
   python scripts/versionamiento.py check
   python manage.py check
   python manage.py makemigrations --check --dry-run
   python manage.py test autenticacion --noinput
   DEBUG=false SECURE_SSL_REDIRECT=false python manage.py test autenticacion --noinput
   ```
   (Specifically verify `WompiTests`, `OperationalPaymentFilterTests`, `TimezoneBogotaTests`, `RecorridosGpsTests`, and `DataIntegrityAndReportsTests` pass on PostgreSQL so `select_for_update()` and `AT TIME ZONE 'America/Bogota'` are exercised against real Postgres).
3. **Invalidation Conditions**:
   - Any test creating `Venta` with `estado_pago='Simulado'` expecting it in `DashboardKPIsView`, `Exportar*`, or `vistas_liquidacion.py` invalidates strict `Pagado` filtering.
   - Any `VOIDED` test setting `detalle.estado='Entregado'` expecting stock to be restored invalidates the non-delivered stock guard.
