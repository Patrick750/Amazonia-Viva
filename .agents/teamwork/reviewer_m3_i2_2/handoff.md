# Review & Adversarial Handoff Report — `reviewer_m3_i2_2` (`M3_checkout_wompi_tz` Iteration 2, Focus 2)

## Review Summary

**Verdict**: **APPROVE**

Independent quality review and adversarial challenge of `M3_checkout_wompi_tz` Iteration 2 Focus 2 (`P0-01`..`P0-05`: operational `Pagado` queries, `America/Bogota` TZ parity, frontend `pago.vue` / `fechaColombia.js` parity, `worker_m3_i2` 4-file scope compliance, and `main` branch protection) found **zero Critical or Major defects** and **zero integrity violations**. All M3 operational and frontend contracts align cleanly, `worker_m3_i2` modified exclusively its 4 owned files, and `main` remains untouched at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`. Live Django and Vite build validations remain pending CI/Docker execution because neither `django` nor `node`/`npm` is installed in the host sandbox.

---

## 1. Observation

### 1.1 Automated Checks & Git / Scope Verification (Executed Directly)
- **`git rev-parse --abbrev-ref HEAD`**: `docs/mej-005-pagos`
- **`git rev-parse HEAD`**: `5a6ba920cc6c105ab851c0b534e17f3736f7ae8`
- **`git rev-parse main`**: `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (untouched).
- **`worker_m3_i2` file-modification boundary check**:
  - `find . -maxdepth 5 -not -path './.git*' -not -path './.agents*' -newer autenticacion/views.py -printf "%TY-%Tm-%Td %TH:%TM:%TS %p\n"` returned **exactly 4 files**:
    - `2026-12-04 18:36:15.0590824800 ./autenticacion/tests.py`
    - `2026-12-04 18:36:16.1410951970 ./autenticacion/schemas.py`
    - `2026-12-04 18:36:17.2531083700 ./autenticacion/compras.py`
    - `2026-12-04 18:36:18.2191198950 ./autenticacion/management/commands/expirar_pedidos.py`
  - Confirmed zero files outside `worker_m3_i2`'s 4 owned files were altered during Iteration 2.
- **`python3 scripts/versionamiento.py check`**: `Versión consistente: 5.28.1` (exit `0`).
- **`python3 -m unittest discover -s tests -v`**: `Ran 22 tests in 5.852s` — `OK` (exit `0`).
- **Python AST parse (`amazoniaviva/` + `autenticacion/`)**: `AST OK: 72 files` (exit `0`).
- **Vue SFC tag balance check**:
  - `frontend_project/src/views/pago.vue`: `script=1/1, template=7/7, style=1/1`
  - `frontend_project/src/views/carrito.vue`: `script=1/1, template=1/1, style=1/1`
  - `frontend_project/src/views/detalle-paquete.vue`: `script=1/1, template=3/3, style=1/1`
  - `frontend_project/src/views/mis-reservas.vue`: `script=1/1, template=8/8, style=1/1`
  - `frontend_project/src/views/mis-productos.vue`: `script=1/1, template=1/1, style=1/1`
- **Host runtime availability check**:
  - `python3 -c "import django; print(django.__version__)"`: `ModuleNotFoundError: No module named 'django'` (no `.venv`/`venv`/`env`).
  - `which node npm`: not installed; `frontend_project/node_modules` does not exist.
- **Timezone anti-pattern grep**:
  - `grep -rnE "timezone\.now\(\)\.date\(\)|tz\.now\(\)\.date\(\)|date\.today\(\)|datetime\.date\.today" amazoniaviva/ autenticacion/ --exclude-dir=migrations`: single match at `autenticacion/tests.py:1437` (`hoy_utc = timezone.now().date()` intentionally used to build a `03:00 UTC` test timestamp); `0` matches in production code.
  - `grep -rnE "toISOString\(\)\.(split|slice)"` across M3 frontend files: single match at `frontend_project/src/utils/fechaColombia.js:21` inside `sumarDiasISO` using pure `Date.UTC(y, m - 1, d + dias)`.

### 1.2 Backend Operational `Pagado` Queries & `America/Bogota` TZ Inspection
1. **`amazoniaviva/settings.py`**:
   - `TIME_ZONE = 'America/Bogota'` (`243`), `RECORRIDOS_ZONA_HORARIA = config('RECORRIDOS_ZONA_HORARIA', default='America/Bogota')` (`246`), `USE_TZ = True` (`253`).
2. **`autenticacion/operaciones_pedidos.py`**:
   - `cambiar_producto` (`9-40`): requires `detalle.venta.estado_pago in ('Pagado', 'Simulado')` (`24`); restores `Productos.stock` on `'Cancelado'` / `'Rechazado'` (`35-37`).
   - `cancelar_tour` (`44-66`): requires `detalle.venta.estado_pago in ('Pagado', 'Simulado')` and `detalle.estado == 'Confirmado'` (`58`); validates `reserva.fecha < timezone.localdate()` (`61`) in `America/Bogota`.
3. **`autenticacion/views.py`**:
   - `PaquetesTuristicos` (`236-340`), `CatalogoTours` (`587-708`), `CatalogoProductos` (`773-850`): filter `v.estado_pago = 'Pagado'` for `reservas_totales`, `ventas_totales`, and `num_calificaciones` (`268, 649, 650, 802, 803`); exclude `('Cancelado', 'Rechazado', 'Reembolso', 'Reembolsado')` (+ `'Devuelto'` for products); preserve `v.estado IN ('Completado', 'Pendiente')` in `reservas_completadas` (`273, 655`) for active `Pendiente` `ReservaFecha` holds; auto-expire past fixed packages via `tz.localdate()` (`603`).
   - `DashboardKPIsView` (`1056-1374`): uses `timezone.localtime()` (`1066`) and `timezone.localdate()` (`1130, 1277`); filters `venta__estado_pago='Pagado'` and `detalle_venta__venta__estado_pago='Pagado'` across KPIs, daily/monthly charts, unique clients, and satisfaction averages (`1087, 1106, 1188, 1229, 1254`); excludes cancelled/rejected/refunded/returned states.
   - `MisReservasView` (`1657-1810`): filters `venta__estado_pago='Pagado'` (`1673`), computes `hoy = fecha_de_hoy()` (`1716`), and formats `fecha_compra` with `timezone.localdate(detalle.venta.fecha)` (`1798`).
   - `GestionLogisticaAgenciaAPIView` (`1828-2037`): uses `timezone.localdate()` (`1848`) and `timezone.localdate(dc.venta.fecha)` (`1979, 2022`), filters `venta__estado_pago='Pagado'` (`1862, 1869, 2012`), handles `'Cancelado'`, `'Rechazado'`, `'Reembolso'`, `'Reembolsado'` (`1884, 1963, 2013`).
   - `GestionLogisticaProveedorAPIView` (`2039-2164`): filters `venta__estado_pago='Pagado'` (`2068`), formats date with `timezone.localdate(vp.venta.fecha)` (`2103`), exposes `envio: {nombre, telefono, direccion, apto, ciudad}` (`2126-2132`), and handles `'Cancelado'`, `'Rechazado'`, `'Reembolsado'`, `'Devuelto'` (`2081, 2093`).
   - `MisProductosTuristaView` (`2206-2340`): filters `venta__estado_pago='Pagado'` (`2268`), formats `fecha_pedido` with `timezone.localtime(det.venta.fecha).isoformat()` (`2320`), exposes `envio` (`2321-2327`), and includes `'Reembolsado'` in `TERMINAL_STATES` (`2221`).
   - `GestionAnularSalidaAgenciaAPIView` (`2385`): pre-existing query `Detalles_Venta.objects.filter(venta_id__in=ventas, paquete=paquete.pk, estado='Confirmado')` omits `venta__estado_pago__in=('Pagado', 'Simulado')` (deferred to `M6a` per `PROJECT.md`; `cancelar_tour` at `operaciones_pedidos.py:58` guards payment state).
4. **`autenticacion/vistas_reportes.py`**:
   - `ExportarManifiestoAgenciaAPIView` (`24-133`), `ExportarDespachoProveedorAPIView` (`135-282`), `ExportarVentasGlobalesMensualAPIView` (`284-378`): all enforce `venta__estado_pago='Pagado'`, exclude inactive detail states, format timestamps with `timezone.localtime(...)` (`109, 249, 352`), and pass `envio_nombre`, `envio_telefono`, `envio_direccion` (joining `envio_direccion` + `envio_apto`), `envio_ciudad` with `include_shipping=True` (`245-260, 279-281, 348-363, 375-377`).
   - `ExportarManifiestoBase` (`380-606`): emits shipping columns in CSV/XLSX/PDF when `include_shipping=True` and escapes PDF cell text via `xml.sax.saxutils.escape(...)` (`536-537, 556, 559, 562, 571, 576`).
5. **`autenticacion/vistas_experiencias.py`** & **`autenticacion/vistas_recorridos.py`**:
   - `ExperienciasDashboardView` (`19-115`) and `MisExperienciasTuristaView` (`227-293`): use `fecha_de_hoy()`, `timezone.localdate(det.venta.fecha)`, `timezone.localtime(ev.fecha_subida)`, and `venta__estado_pago='Pagado'`.
   - `DetalleFeedbackView` (`144-223`): enforces `venta__estado_pago='Pagado'` (`153, 171, 205, 218`) and excludes `'Cancelado', 'Rechazado', 'Reembolso', 'Reembolsado', 'Devuelto', 'Pendiente de Pago'` (`173`).
   - `DescargarEvidenciasZipView` (`326`): uses `timezone.localdate()`.
   - `vistas_recorridos.py`: `fecha_de_hoy()` (`38-40`) uses `ZoneInfo(settings.RECORRIDOS_ZONA_HORARIA)`; `reserva_habilitada` (`107-111`) and `RecorridosHabilitadosTuristaView` (`289-292`) require `venta__estado='Completado', venta__estado_pago='Pagado', estado='Confirmado'`.
6. **`autenticacion/serializers.py`** & **`autenticacion/serializers_productos.py`**:
   - `calcular_cupos_disponibles` (`12-36`) & `SerializersPaquetes.get_cupos_disponibles` (`380-411`): preserve `venta__estado__in=['Completado', 'Pendiente']` holds while excluding `['Cancelado', 'Rechazado', 'Reembolso', 'Reembolsado']`.
   - `SerializersCreateNewPack.validate` (`303`): uses `timezone.localdate()`.
   - `SerializersPaquetes.get_reservas_totales` (`371-377`), `SerializerCatalogoTour` (`440-445, 461-464`), `SerializerCatalogoProducto` (`512-517, 533-536`), `SerializerDetalleProducto` (`582-587, 591-594`), `SerializerDetalleTour` (`815-820`), and `ProductoSerializer` (`53-65`): all enforce `venta__estado_pago='Pagado'` / `detalle_venta__venta__estado_pago='Pagado'` and exclude cancelled/rejected/refunded/returned details.

### 1.3 Frontend `pago.vue`, `fechaColombia.js`, and Contract Parity
1. **`frontend_project/src/views/pago.vue`**:
   - `requiereEnvio` (`73-75`) and `envioNormalizado` (`98-107`) validate `nombre >= 3`, `telefono >= 7`, `direccion >= 5`, `ciudad >= 2`, optional `apto`, matching `EnvioCompraSerializer` (`autenticacion/schemas.py:12-17`, including Iteration 2 `allow_null=True` on `apto`) and `normalizar_envio` (`autenticacion/compras.py:35-61`).
   - `huellaPedido` (`413-422`) and `finalizarProcesoDePago` (`501-511`) include `envio` iff `requiereEnvio` is true, and key `clave_operacion` UUIDs in `sessionStorage` to `huellaPedido`.
   - `safeJsonParse` (`31-39`) protects all `sessionStorage` reads; `esUrlWompiSegura` (`41-42, 379, 1049`) enforces `^https://checkout\.wompi\.co/`; `400` `venta_id` recovery (`544-556`) fetches existing order status and displays `modalError` (`1042-1044`).
   - Status modal (`123-199, 975-1113`) differentiates `Pagado`, `Simulado`, `Pendiente`, `Fallido`, `Revision`, `Reembolsado`; `limpiarCompraConfirmada` (`237-257`) executes only on `Pagado`/`Simulado` (`290-292, 520-522`), preserving the cart on `Pendiente`/`Fallido`.
   - `cancelarPedidoPendiente` (`340-363`) calls `POST api/venta/${venta_id}/cancelar/` (`CancelarPedidoPendienteView` in `vistas_pagos.py:64-75`), clears `checkout_operacion` + `checkout_pending_venta` (`limpiarOperacionPendiente`), and transitions the modal cleanly to `'Fallido'` without touching the cart.
   - Bounded Wompi polling (`MAX_POLLING_INTENTOS=12`, `POLLING_INTERVALO_MS=3000`, `pollingErroresConsecutivos < 3`, cleared in `onBeforeUnmount` at `230`) + `formatearFechaHoraColombia(resultadoPedido.vence_en)` (`1028`) + navigation targets (`/`, `/carrito`, `/panel/reservas`, `/panel/compras`, `/panel/mis-productos`, `/catalogo/tours`) all match `frontend_project/src/router/index.js` (`29, 84, 110, 145, 175, 181`).
2. **`frontend_project/src/utils/fechaColombia.js` & M3 callers**:
   - `hoyEnColombia()`, `sumarDiasISO()`, `diasDesdeHoyColombia()`, and `formatearFechaHoraColombia()` anchor to `America/Bogota` without browser-TZ drift.
   - Used consistently in `almacenOffline.js` (`2, 15, 29, 35`), `carrito.vue` (`17, 22, 73-76`), `detalle-paquete.vue` (`7, 39`), `mis-reservas.vue` (`6, 30, 46, 92`), and `mis-productos.vue` (`4, 208`).

---

## 2. Logic Chain

1. Independent file-timestamp (`find -newer autenticacion/views.py`) and git checks prove `worker_m3_i2` edited only its 4 assigned files (`autenticacion/tests.py`, `autenticacion/schemas.py`, `autenticacion/compras.py`, `autenticacion/management/commands/expirar_pedidos.py`) and left `main` untouched at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`.
2. Direct source inspection across `settings.py`, `operaciones_pedidos.py`, `views.py`, `vistas_reportes.py`, `vistas_experiencias.py`, `vistas_recorridos.py`, `serializers.py`, and `serializers_productos.py` confirms every M3 operational listing, KPI, report, rating, and tour/route check enforces `estado_pago='Pagado'` while preserving `'Pendiente'` capacity holds, and anchors date comparisons/groupings to `America/Bogota` (`USE_TZ = True`, `timezone.localdate()` / `timezone.localtime()` / `fecha_de_hoy()`).
3. Direct inspection of `pago.vue`, `fechaColombia.js`, `almacenOffline.js`, `carrito.vue`, `detalle-paquete.vue`, `mis-reservas.vue`, `mis-productos.vue`, and `router/index.js` confirms 1:1 payload/error/cancellation/TZ parity with `schemas.py`, `compras.py`, `vistas_pagos.py`, and `views.py`.
4. Local static/unit checks (`versionamiento.py check`, 22 tests in `tests/`, 72-file Python AST parse, 5-file Vue SFC tag balance, and UTC-date anti-pattern sweeps) all pass without errors.

---

## 3. Findings & Adversarial Challenge Report

**Overall Risk Assessment**: **LOW** (for M3 scope; runtime verification in CI/Docker required prior to production cutover).

### Verified Claims
- `worker_m3_i2` touched only its 4 owned files → verified via `find -newer` & `stat` → **PASS**
- `main` branch untouched at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` → verified via `git rev-parse main` → **PASS**
- `python3 scripts/versionamiento.py check` (`5.28.1`) → verified via command execution → **PASS**
- `python3 -m unittest discover -s tests -v` (22 tests) → verified via command execution → **PASS**
- Python AST parse (`72` files in `amazoniaviva/`, `autenticacion/`) → verified via `ast.parse` → **PASS**
- `TIME_ZONE = 'America/Bogota'`, `USE_TZ = True`, `RECORRIDOS_ZONA_HORARIA = 'America/Bogota'` → verified in `amazoniaviva/settings.py:243-253` → **PASS**
- Operational `Pagado` filtering & Bogota TZ across `views.py`, `vistas_reportes.py`, `vistas_experiencias.py`, `vistas_recorridos.py`, `serializers*.py`, `operaciones_pedidos.py` → verified via line-by-line inspection → **PASS**
- Frontend `pago.vue` / `fechaColombia.js` / `router/index.js` / `EnvioCompraSerializer` / `CancelarPedidoPendienteView` parity → verified via cross-file inspection → **PASS**

### Minor / Non-Blocking Observations (Informational)
1. **[Minor] `vence_en` omitted from `EstadoPedidoView` and `ProcesarPagoView` responses**:
   - **Where**: `autenticacion/vistas_pagos.py:58-61`, `autenticacion/views.py:1651-1654` vs `frontend_project/src/views/pago.vue:1026-1029`.
   - **Why**: Only `PedidoPendienteActivoView` (`vistas_pagos.py:48`) returns `vence_en`. `pago.vue:1026` guards with `v-if="resultadoPedido?.estado_pago === 'Pendiente' && resultadoPedido?.vence_en"`, so the UI never crashes or shows `Invalid Date`, though the expiration timestamp is hidden immediately after checkout creation or Wompi redirect until reload. Non-blocking.
2. **[Minor] `pago.vue` shipping `<input>` fields lack HTML `maxlength` attributes**:
   - **Where**: `frontend_project/src/views/pago.vue:676-732` vs `autenticacion/schemas.py:13-17` (`150/30/255/120`).
   - **Why**: Overly long pasted strings pass client `esEnvioValido` and are rejected by backend `400`, surfaced via `extraerMensajeError` (`pago.vue:44-70`). Adding `maxlength` is nice-to-have UX polish. Non-blocking.
3. **[Minor] `DashboardKPIsView` compares `TruncMonth('venta__fecha')` against naive `datetime.date`**:
   - **Where**: `autenticacion/views.py:1147-1150, 1293-1296` (`mes_trunc__gte=start_date_range`).
   - **Why**: Pre-existing query compares a `TruncMonth` `DateTimeField` expression against a `datetime.date`, which may emit a Django `RuntimeWarning` in logs under `USE_TZ=True` depending on backend adapter, though `TimezoneBogotaTests` targets `DashboardKPIsView`. Non-blocking for M3; can be tightened in `M6a` if warnings appear in CI.

### Adversarial Challenges Stress-Tested
1. **UTC Midnight / End-of-Month Boundary (`19:00–23:59 COT`)**:
   - *Attack*: Purchase at `2026-11-01 02:00 UTC` (`2026-10-31 21:00 COT`) or cancel tour on `2026-10-28` at `22:00 COT` (`2026-10-29 03:00 UTC`).
   - *Result*: **PASS (by inspection)** — backend `USE_TZ=True` + `TIME_ZONE='America/Bogota'` + `timezone.localdate()` / `timezone.localtime()` / `fecha_de_hoy()` and frontend `hoyEnColombia()` / `formatearFechaHoraColombia()` both anchor to `America/Bogota`.
2. **`Pendiente` / `Simulado` / `Fallido` / `Reembolsado` Leakage into Operational Views & KPIs**:
   - *Attack*: Unpaid `Pendiente`, sandbox `Simulado`, failed `Fallido`, refunded `Reembolsado`, or legacy `Completado + estado_pago='Pendiente'` orders appearing in manifests, KPIs, buyer lists, or public ratings.
   - *Result*: **PASS (by inspection)** — all operational views, serializers, and exports require `estado_pago='Pagado'` while `calcular_cupos_disponibles` / `CatalogoTours` / `PaquetesTuristicos` retain `'Pendiente'` `ReservaFecha` holds to prevent overselling during active 30-min checkout windows.
3. **Cart Loss or Stuck `clave_operacion` on Cancel / Retry**:
   - *Attack*: User creates a `Pendiente` order, cancels via modal (`CancelarPedidoPendienteView`), and retries immediately.
   - *Result*: **PASS (by inspection)** — `pago.vue:347` calls `limpiarOperacionPendiente()` clearing both `checkout_operacion` and `checkout_pending_venta`, so retry generates a new UUID and backend `pendiente_igual` ignores the `'Fallido'` order.
4. **Wompi Open-Redirect & Polling Timer Leaks**:
   - *Attack*: Malicious/malformed `checkout_url` or unmounted component leaving background timers.
   - *Result*: **PASS (by inspection)** — `esUrlWompiSegura` enforces `^https://checkout\.wompi\.co/` (`pago.vue:41-42`), and `detenerPolling()` runs on `onBeforeUnmount` (`230`), navigation (`569`), cancellation (`342`), retry (`366`), and terminal states (`291-312`).
5. **Out-of-Scope `M4`/`M5`/`M6` Boundaries**:
   - *Check*: `carrito.vue:22, 75-76` (`+7` days for fixed tours -> `M4`), `useCarrito.js` (`M4`), `pago.vue:908-926` (cancellation tier copy -> `M5`), `GestionAnularSalidaAgenciaAPIView` (`views.py:2385` -> `M6a`), `MisProductosTuristaView` / `GestionLogisticaProveedorAPIView` `STATE_TIMELINE` (`M6b`).
   - *Result*: **PASS** — cleanly separated per `PROJECT.md`.

### Coverage Gaps
- **Django + PostgreSQL live test execution** (`manage.py check`, `manage.py makemigrations --check --dry-run`, `manage.py test autenticacion --noinput`) — **risk level: high** — **recommendation: investigate in CI/Docker** (`django` is absent on host).
- **Frontend Vite production build** (`cd frontend_project && npm ci && npm run build`) — **risk level: medium** — **recommendation: investigate in CI/Docker** (`node`/`npm` are absent on host).

---

## 4. Conclusion

**Verdict: `APPROVE`** for `M3_checkout_wompi_tz` Iteration 2 Focus 2 (`P0-01`..`P0-05` operational & frontend parity, `worker_m3_i2` 4-file scope, and `main` branch integrity). Proceed to CI/Docker execution of the Django test suite and Vite build to close the host runtime verification gap before advancing to `M4_liquidacion_catalogo_carrito`.

---

## 5. Verification Method

Run in CI or Docker with Python/Django + PostgreSQL and Node.js:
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
- Any failure in `autenticacion/tests.py` (especially `SecurityTests.test_partial_cart_preserved`, `OperationalPaymentFilterTests`, `TimezoneBogotaTests`, `WompiTests`, `DataIntegrityAndReportsTests`).
- `makemigrations --check --dry-run` reporting ungenerated migrations.
- `npm run build` failing on `pago.vue`, `fechaColombia.js`, or any M3 frontend module.
- `git rev-parse main` differing from `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`.
