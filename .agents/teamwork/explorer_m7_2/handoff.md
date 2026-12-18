# Handoff Report — `explorer_m7_2` (Oleada 2 AC4–AC7 & Doc Sync Audit)

**Summary**: Read-only code and documentation audit on branch `docs/mej-005-pagos` (`main` untouched at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`) confirms **AC4, AC5, AC6, and AC7 are fully implemented** with aligned frontend/backend contracts and automated tests in `autenticacion/tests.py`. Two minor documentation sync items are scoped for `worker_m7`: updating `documentacion/seguridad-implementada.md:32` to include link-local networks (`_TRUSTED_PROXY_NETWORKS`) and linking `documentacion/certificacion-produccion.md` in `README.md:85-90`.

---

## 1. Observation

### Git State
- `git rev-parse --abbrev-ref HEAD && git rev-parse main` returned:
  - `docs/mej-005-pagos`
  - `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`

### AC4 — Shipping on `Venta`, Wompi Lifecycle, Paid Filter, `VOIDED` Stock Restore
1. **Shipping fields, validation, and frontend dispatch**:
   - `autenticacion/models.py:519-523`: `Venta` defines `envio_nombre` (`max_length=150`), `envio_telefono` (`max_length=30`), `envio_direccion` (`max_length=255`), `envio_apto` (`max_length=120`), `envio_ciudad` (`max_length=100`), all `blank=True, default=''`.
   - `autenticacion/migrations/0021_venta_envio_campos.py:13-37`: Adds all five `envio_*` fields on `venta`, depending on `0020_detalles_venta_fk_constraints_indices`.
   - `autenticacion/schemas.py:12-25`: `EnvioCompraSerializer` defines `nombre`, `telefono`, `direccion`, `apto` (optional), `ciudad`; `CompraSerializer` includes `envio = EnvioCompraSerializer(required=False, allow_null=True)`.
   - `autenticacion/compras.py:35-61,108-113,177-181`: `normalizar_envio(data.get('envio'), has_productos)` requires valid shipping fields when physical products are present (returning empty strings for tour-only orders), includes `envio` in `huella_operacion`, and persists all five `envio_*` fields on `Venta.objects.create(...)`.
   - `autenticacion/views.py:2858-2864` (`MisProductosTuristaView`) and `2657-2663` (`GestionLogisticaProveedorAPIView`), plus `autenticacion/vistas_reportes.py:290-310,403-423,446-462,506-530,596-619`, expose and export `envio` fields.
   - `frontend_project/src/views/pago.vue:73-107,421,435-442,510,665-736`: Shows the shipping form when `requiereEnvio` (`productosSeleccionados.value.length > 0`), validates field lengths, persists draft in `sessionStorage` (`checkout_envio`), and sends `envio: envioNormalizado.value` in `POST api/venta/procesar/`.
2. **Wompi lifecycle: cart preservation until confirmation/retry & `Fallido` vs `Pagado`**:
   - `autenticacion/compras.py:64-81,128-130,182-186,197-198,202-220`:
     - `procesar_compra` sets `estado='Pendiente'`, `estado_pago='Pendiente'` (unless `CHECKOUT_MODE == 'demo'`, which sets `'Completado'`/`'Simulado'`), and only calls `limpiar_carrito_por_venta(venta)` when `demo` (`lines 197-198`).
     - Reusing a `clave_operacion` belonging to a `'Fallido'` sale raises `ValidationError` prompting a new payment attempt (`lines 128-129`).
     - `liberar_pedido(venta_id)` (`lines 202-220`) restores `Productos.stock += det.cantidad`, deletes `venta.reservas_fecha_venta`, and transitions `venta.estado='Cancelado'`, `venta.estado_pago='Fallido'`.
   - `autenticacion/wompi.py:136-165`:
     - On `APPROVED` for `'Pendiente'` (within `vence_en`), sets `venta.estado='Completado'`, `venta.estado_pago='Pagado' if settings.WOMPI_ENVIRONMENT == 'prod' else 'Simulado'`, transitions details to `'Pendiente de Empaque'` / `'Confirmado'`, and calls `limpiar_carrito_por_venta(venta)` (`line 156`).
     - On `APPROVED` when late or already `'Fallido'`, sets `venta.estado_pago = 'Revision'` without consuming stock (`lines 143-147,158-161`).
     - On `DECLINED`, `ERROR`, or `VOIDED` when `'Pendiente'`, calls `liberar_pedido(venta.pk)` (`lines 162-165`), setting `estado_pago='Fallido'`.
   - `autenticacion/vistas_pagos.py:27-75`: Exposes `PedidoPendienteActivoView` (`GET api/venta/pendiente/`), `EstadoPedidoView` (`GET api/venta/<pk>/estado/`), and `CancelarPedidoPendienteView` (`POST api/venta/<pk>/cancelar/`).
   - `frontend_project/src/views/pago.vue:123-199,237-375,520-566,1052-1102`: Differentiates `Pagado`, `Simulado`, `Pendiente`, `Fallido`, `Revision`, `Reembolsado`; clears cart/session only on `Pagado`/`Simulado` (`limpiarCompraConfirmada` at `lines 237-257,290-292,520-522`), preserves cart on `Pendiente`/`Fallido`/`cancelarPedidoPendiente`, and offers `Reintentar pago` (`reintentarPago` at `lines 365-375`) and `Cancelar pedido pendiente`.
3. **Paid filtering (`venta__estado_pago='Pagado'`) across listings, manifests, and `DashboardKPIsView`**:
   - `autenticacion/views.py`:
     - `DashboardKPIsView._get_agencia_kpis` (`lines 1587,1606,1689`) and `_get_proveedor_kpis` (`lines 1729,1754`): filter `venta__estado_pago='Pagado'` / `detalle_venta__venta__estado_pago='Pagado'`.
     - Catalog SQL subqueries (`lines 520,1089-1090,1245-1246`), `MisReservasView` (`line 2152`), `GestionLogisticaAgenciaAPIView` (`lines 2377,2384,2527`), `GestionLogisticaProveedorAPIView` (`line 2599`), and `MisProductosTuristaView` (`line 2805`): filter `estado_pago = 'Pagado'`.
   - `autenticacion/serializers.py:471,540,562,621,648,696,706,945` and `autenticacion/serializers_productos.py:56,66`: filter `venta__estado_pago='Pagado'`.
   - `autenticacion/vistas_reportes.py:68,83,98,210,240,260,370`: agency manifests and provider dispatch/global exports filter `venta__estado_pago='Pagado'`.
   - `autenticacion/vistas_liquidacion.py:115,204,206`: liquidation balances and movements filter `venta__estado_pago='Pagado'`.
4. **`VOIDED` restoring `Productos.stock`**:
   - `autenticacion/wompi.py:166-182`: For `estado == 'VOIDED'` on `venta.estado_pago in {'Pagado', 'Simulado'}`, locks owners and `venta`, iterates `venta.detalles_venta.select_for_update().order_by('producto_id', 'paquete_id', 'pk')`, increments `producto.stock += detalle.cantidad` when `detalle.producto_id` and `detalle.estado == 'Pendiente de Empaque'` (preventing double-restoration if already cancelled or delivered), sets `detalle.estado = 'Reembolsado'` (products) or `'Reembolso'` (packages), deletes `venta.reservas_fecha_venta.all()`, and saves `venta.estado_pago = 'Reembolsado'`, `venta.estado = 'Cancelado'`.
   - Verified in `autenticacion/tests.py:414-496` (shipping), `853-981` (cart preservation, `DECLINED` preservation, `VOIDED` stock restore once, mixed order, no double-restore).

### AC5 — Unified `America/Bogota` Timezone
- `amazoniaviva/settings.py:279,282,289`: `TIME_ZONE = 'America/Bogota'`, `RECORRIDOS_ZONA_HORARIA = config('RECORRIDOS_ZONA_HORARIA', default='America/Bogota')`, `USE_TZ = True`.
- `autenticacion/compras.py:26,30`: `fecha_item` checks `fecha < timezone.localdate()` and flexible 7-day minimum `timezone.localdate() + timedelta(days=7)`.
- `autenticacion/operaciones_pedidos.py:25-44,108-112,139`: `calcular_politica_cancelacion_tour`, 5-business-day retract deadline (`timezone.localdate(fecha_ref_dt)` vs `timezone.localdate()`), and `cancelar_tour` (`reserva.fecha < timezone.localdate()`) all use `America/Bogota` local dates.
- `autenticacion/views.py:1553,1581,1617,1630,1647,1651,1722,1765,1777,2363,2494,2550,2634,2857,2929`: `DashboardKPIsView` uses `timezone.localtime()` and `bogota_tz = timezone.get_current_timezone()` on `TruncDate`/`TruncMonth`; logistics/reservation/cancellation views use `timezone.localdate(...)` and `timezone.localtime(...)`.
- `autenticacion/vistas_liquidacion.py:248,384,404,520,579,593,629` and `autenticacion/vistas_reportes.py:147,294,407`: use `timezone.localtime(...)`.
- `autenticacion/management/commands/expirar_pedidos.py:14`: compares `vence_en__lte=timezone.now()`; `autenticacion/wompi.py:44` converts `vence_en.astimezone(dt_timezone.utc)` for Wompi `expiration-time` (`Z`).
- `frontend_project/src/utils/fechaColombia.js:5-52`: defines `ZONA_HORARIA_COLOMBIA = 'America/Bogota'`, `hoyEnColombia()`, `sumarDiasISO()`, `diasDesdeHoyColombia()`, `formatearFechaHoraColombia()`, consumed by `carrito.vue:18,23,103`, `detalle-paquete.vue:7,40-46`, `liquidacion.vue:4,52,326`, `mis-reservas.vue:6,30,46,92`, `mis-productos.vue:4`, `pago.vue:7,1034`, `almacenOffline.js:2`.
- `frontend_project/src/components/perfil/GestionReservas.vue:948-951` and `VentasProveedor.vue:120,380`: use `timeZone: 'UTC'` strictly on `YYYY-MM-DD` date strings already converted by `timezone.localdate(...)` on the backend (`autenticacion/views.py:2634`), preventing UTC-midnight-to-UTC-5 off-by-one shifts.
- Verified in `autenticacion/tests.py:982-990` and `2160-2254` (`BogotaTimezoneTests`).

### AC6 — `liquidacion.vue` + `vistas_liquidacion.py`, `useCatalogo.js` / `useCarrito.js` / `detalle-paquete.vue` / `carrito.vue`
1. **`liquidacion.vue` & `vistas_liquidacion.py`**:
   - **100x bug fixed**: `frontend_project/src/views/liquidacion.vue:75-87,227-235,274` parses amounts via `parseMontoRaw()` and posts `monto: monto.toFixed(2)`; `autenticacion/vistas_liquidacion.py:126,132-133,238-240,319` computes with `Decimal` and `DecimalField(max_digits=12, decimal_places=2)`.
   - **`'Llegó'` excluded from withdrawable balance**: `autenticacion/vistas_liquidacion.py:47-56,127-130` places `'Llegó'` in `ESTADOS_PENDIENTES` (not `ESTADOS_DISPONIBLES`), keeping it in `saldo_pendiente` until `'Entregado'`.
   - **Methods**: `vistas_liquidacion.py:163-171,320-345` allows only `transferencia_bancaria`, `nequi`, `daviplata` (PSE excluded) with length, ASCII 10-digit wallet, and `ahorros`/`corriente` checks; `liquidacion.vue:252-269,968-1014` matches all three methods and validations.
   - **Pagination & date filters**: `vistas_liquidacion.py:174-188,196-197,426-446` validates `page >= 1`, `1 <= page_size <= 100`, ISO dates, `fecha_desde <= fecha_hasta`; `liquidacion.vue:89-102,119-138,741-771` renders `paginasVisibles` and `irPagina()`.
   - **XML escape**: `vistas_liquidacion.py:16,592,600` wraps `nombre_empresa` and `m["concepto"]` in `xml.sax.saxutils.escape(...)` for ReportLab `Paragraph`, and `_safe_cell` (`lines 60-63`) neutralizes spreadsheet formula injection.
   - Verified in `autenticacion/tests.py:2256-2471` (`LiquidacionP006Tests`).
2. **`useCatalogo.js`, `useCarrito.js`, `detalle-paquete.vue`, `carrito.vue`**:
   - `frontend_project/src/composables/useCatalogo.js:128-136`: `obtenerTourPorId(id)` returns `res.data` on success and `null` on error (no broken `tours.value.find(...)` bug at line 135). `cargarTours` (`lines 26-54`) and `cargarTodosTours` (`lines 56-91`) support paginated responses (`res.data.results`, `total_pages`). `agregarAlCarrito` (`lines 168-251`) enforces `stockLimit` and surfaces backend errors.
   - `frontend_project/src/composables/useCarrito.js:68-106,113-164,182-229`: `cargarDesdeBackend` preserves `seleccionado` and hydrates `stock`, `disponible`, `tipo_paquete`, `fecha_realizacion`, `fecha_reserva`; `agregarItem`, `actualizarCantidad`, and `actualizarFecha` enforce stock limits and roll back optimistic state on PATCH errors.
   - `frontend_project/src/views/detalle-paquete.vue:40-84,128-134,243-289,687-770`: blocks expired fixed tours (`fechaFijaVencida`), enforces 7-day minimum on flexible tours (`fechaMinima`, `fechaFlexibleInvalida`), queries live seats (`consultarCupos`), disables button when invalid/sold out (`line 762`), and passes `fecha_reserva`, `tipo_paquete`, `fecha_realizacion`, and `stock` to `agregarAlCarrito`.
   - `frontend_project/src/views/carrito.vue:23-70,94-163,345-431,515-550`: validates `fechaMinima`, `disponible`, `stock`, and `cuposDisponiblesTour` before checkout (`irAPago`).
   - Verified in `autenticacion/tests.py:2479-2650+` (`CarritoPaquetesTests`).

### AC7 — Auth Flows, Mock Removal, Legal Pages, RNT, Cancellation Policy
1. **Email verification & password reset flows + automated tests**:
   - `autenticacion/migrations/0022_usuario_verificacion_terminos_docs.py:48-85`: adds `email_verificado`, `email_verificado_en`, `verificacion_enviada_en`, `terminos_aceptados_en`, `documentos_verificados_admin` (marking pre-existing accounts verified in migration).
   - `autenticacion/auth_emails.py:15-109`: signed verification tokens (`EMAIL_VERIFICATION_SALT`, `EMAIL_VERIFICATION_TIMEOUT`, 60s resend cooldown) and password reset links using `default_token_generator` + `urlsafe_base64_encode`.
   - `autenticacion/views.py:65-130,172-350` and `autenticacion/urls.py:38-41`: `Registro*` sends verification email; `Login` enforces `email_verificado`; `ConfirmarVerificacionEmailView`, `ReenviarVerificacionEmailView`, `SolicitarRecuperacionPasswordView`, and `ConfirmarRecuperacionPasswordView` (which blacklists all `OutstandingToken`s on reset at `lines 342-343`) are throttled by `AuthEmailThrottle`.
   - `frontend_project/src/router/index.js:44-57,247-249` and `frontend_project/src/views/verificar-email.vue`, `recuperar-password.vue`, `restablecer-password.vue`: public routes and views connected to the 4 endpoints.
   - Automated tests in `autenticacion/tests.py:2740-3138` (signup emails across 3 roles, login blocked with `403 email_not_verified` until verified, single-use/tampered/expired verification tokens, resend cooldown/non-enumeration/throttle, reset non-enumeration, password validation, JWT blacklisting on reset, token invalidation/replay/expiry, `create_superuser` verified).
2. **Removal of `VerificarCredenciales` mock & `dashboard.vue` fallback demo KPIs**:
   - `grep` across `autenticacion/` and `frontend_project/src/` confirms `VerificarCredenciales` and `datos_gobierno.json` do not exist; `autenticacion/tests.py:3150-3161` explicitly asserts `not os.path.exists(fixture_path)`, `not hasattr(views, 'VerificarCredenciales')`, and `404` on `POST /api/verificar-credenciales/`.
   - `frontend_project/src/components/dashboard.vue:50-126,156-199`: `roleMetadata` contains only structural metadata (`// 3. METADATOS ESTRUCTURALES POR ROL (SIN DATOS DEMO)`); on API error or missing KPI, `currentConfig` sets `value: '—'` and `trend: 'Sin datos'` (no demo numbers), and `autenticacion/tests.py:3253-3271` verifies real zero-state KPIs from `DashboardKPIsView`.
3. **Real Legal pages, configurable RNT (no `12345` placeholder), unified cancellation policy**:
   - `amazoniaviva/settings.py:56-62` & `.env.example:47-53`: `CORPORATE_LEGAL_NAME`, `CORPORATE_NIT`, `CORPORATE_RNT`, `CORPORATE_SUPPORT_EMAIL`, `CORPORATE_PRIVACY_EMAIL`, `CORPORATE_SUPPORT_PHONE`, `CORPORATE_CITY` (defaulting `CORPORATE_RNT=''`).
   - `autenticacion/views.py:2049-2078` (`ConfigLegalView` at `GET /api/config/legal/`, `AllowAny`): serves corporate config and canonical `politica_cancelacion` (`tours`: >=30d 100%, 15-29d 80%, 7-14d 40%, 0-6d 0%; `productos`: `'Pendiente de Empaque'` free cancel, 5 business days retract; `pedidos_pendientes_minutos: 30`; `requiere_conciliacion: true`).
   - `grep` for `12345` in `autenticacion/` and `frontend_project/src/` returns zero RNT placeholders.
   - `frontend_project/src/composables/useConfigLegal.js:4-66`, `frontend_project/src/components/footer.vue:82-92`, `frontend_project/src/views/terminos.vue:1-134`, `frontend_project/src/views/privacidad.vue:1-113`, `frontend_project/src/router/index.js:59-67`: render real Terms & Privacy pages (Ley 1581/2012, Ley 1480/2011, Ley 679/2001, Ley 1336/2009) and conditional RNT (showing generic intermediary legend when `CORPORATE_RNT` is unset).
   - Cancellation policy consistency: `autenticacion/operaciones_pedidos.py:11-75`, `autenticacion/views.py:2063-2077,2308-2340` (`CancelarReservaView`), `frontend_project/src/views/terminos.vue:66-100`, `frontend_project/src/views/pago.vue:904-954`, `frontend_project/src/views/mis-reservas.vue:163-170`, `frontend_project/src/views/carrito.vue:655`, and `frontend_project/src/views/detalle-paquete.vue:793` all match the exact 30+/15–29/7–14/0–6 tiering, same-day Bogota cancellation eligibility (`dias >= 0`), immediate slot release, manual reconciliation note, and `Pendiente de Empaque` / 5-business-day product rules. Verified in `autenticacion/tests.py:3280-3464` (`ConfigLegalAndCancellationTests`).

### Minor Doc Sync Check
1. **`documentacion/seguridad-implementada.md:32` vs `autenticacion/throttles.py:10-23`**:
   - `autenticacion/throttles.py:10-23` defines `_TRUSTED_PROXY_NETWORKS` as:
     - Loopback: `127.0.0.0/8`, `::1/128`
     - Private (RFC 1918 / ULA): `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `fc00::/7`
     - Link-local: `169.254.0.0/16`, `fe80::/10`
     - `_is_trusted_proxy_ip(ip)` checks `any(ip in net for net in _TRUSTED_PROXY_NETWORKS)` (`lines 22-23`), rather than calling `ip.is_private` (which in Python 3.12+ changed semantics for documentation/reserved blocks).
   - `documentacion/seguridad-implementada.md:32` currently states: `"cuando REMOTE_ADDR es privado o loopback."`
   - **Recommended wording update for `worker_m7`** at `documentacion/seguridad-implementada.md:32`:
     Change `"cuando REMOTE_ADDR es privado o loopback."` to:
     `"cuando REMOTE_ADDR pertenece a una red de proxy de confianza configurada en _TRUSTED_PROXY_NETWORKS (loopback, privada RFC 1918/ULA o link-local)."`
2. **Documentation index for `documentacion/certificacion-produccion.md`**:
   - There is no `documentacion/README.md` or `documentacion/index.md`.
   - `README.md:85-90` (`## Seguridad y operación`) is the project documentation index, listing `despliegue-y-operacion.md`, `seguridad-implementada.md`, and `rotacion-y-purga-secretos.md`.
   - **Recommended link placement for `worker_m7`**:
     - Add a bullet in `README.md:85-90` under `## Seguridad y operación`:
       `- Certificación de preparación para producción y checklist de liberación: [certificacion-produccion.md](documentacion/certificacion-produccion.md).`
     - Optionally add a cross-reference in `documentacion/seguridad-implementada.md:104` or `documentacion/despliegue-y-operacion.md:5`.

---

## 2. Logic Chain
1. By direct inspection of `models.py`, `0021`, `compras.py`, `schemas.py`, and `pago.vue`, shipping fields are conditionally required, validated, hashed into idempotency, persisted on `Venta`, and dispatched from `pago.vue`, satisfying AC4 part 1.
2. By direct inspection of `compras.py`, `wompi.py`, `vistas_pagos.py`, `pago.vue`, `views.py`, `serializers.py`, `vistas_reportes.py`, `vistas_liquidacion.py`, and `tests.py:853-981`, the cart is preserved across `Pendiente`/`Fallido`/cancel/retry and cleared only on `Pagado`/`Simulado`; listings/manifests/KPIs filter `estado_pago='Pagado'`; and `VOIDED` restores `Productos.stock` once for `'Pendiente de Empaque'` items, satisfying AC4 parts 2–4.
3. By direct inspection of `settings.py`, `compras.py`, `operaciones_pedidos.py`, `views.py`, `vistas_liquidacion.py`, `vistas_reportes.py`, `wompi.py`, `fechaColombia.js`, and `tests.py:2160-2254`, `America/Bogota` is consistently used across backend and frontend date calculations, satisfying AC5.
4. By direct inspection of `liquidacion.vue`, `vistas_liquidacion.py`, `useCatalogo.js`, `useCarrito.js`, `detalle-paquete.vue`, `carrito.vue`, and `tests.py:2256-2650+`, all diagnosed defects (100x amount bug, `'Llegó'` in available balance, withdrawal methods, pagination/date bounds, XML escape, `useCatalogo.js:135`, cart state hydration/rollback, and fixed/flexible date/seat validation) are resolved, satisfying AC6.
5. By direct inspection of `auth_emails.py`, `views.py`, `0022`, `tests.py:2740-3464`, `dashboard.vue`, `terminos.vue`, `privacidad.vue`, `useConfigLegal.js`, `footer.vue`, `.env.example`, and `operaciones_pedidos.py`, email verification/password reset with tests, mock/demo removal, real legal pages, configurable RNT, and unified cancellation rules are all in place, satisfying AC7.
6. Comparing `documentacion/seguridad-implementada.md:32` against `autenticacion/throttles.py:10-23` shows the doc omits link-local networks (`169.254.0.0/16`, `fe80::/10`) and the explicit `_TRUSTED_PROXY_NETWORKS` allowlist; inspecting `README.md:85-90` and `documentacion/` confirms `README.md` serves as the doc index where `documentacion/certificacion-produccion.md` should be linked.

---

## 3. Caveats
- **Test execution not run by `explorer_m7_2`**: Per read-only investigation scope for AC4–AC7 & Doc Sync, this explorer verified code and test definitions statically; live execution of `python manage.py test autenticacion --noinput` and `npm run build` is delegated to `explorer_m7_3` / `worker_m7`.
- **Frontend UI flows**: `pago.vue`, `liquidacion.vue`, `dashboard.vue`, `verificar-email.vue`, `recuperar-password.vue`, `restablecer-password.vue`, `terminos.vue`, and `privacidad.vue` were verified by static code inspection (no live browser/E2E test runner exists in the repo).
- **Wompi Sandbox E2E & production `.env`**: Real Wompi Sandbox E2E and external `CORPORATE_NIT`/`CORPORATE_RNT` values depend on environment configuration prior to enabling `CHECKOUT_MODE=pending` / `ALLOW_WITHDRAWALS=true`.

---

## 4. Conclusion
- **AC4, AC5, AC6, AC7**: **PASS (code & automated test coverage verified)** on branch `docs/mej-005-pagos` (`main` untouched at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`).
- **Minor Doc Sync Recommendations for `worker_m7`**:
  1. Update `documentacion/seguridad-implementada.md:32` from `"cuando REMOTE_ADDR es privado o loopback"` to `"cuando REMOTE_ADDR pertenece a una red de proxy de confianza configurada en _TRUSTED_PROXY_NETWORKS (loopback, privada RFC 1918/ULA o link-local)"`.
  2. Link `[certificacion-produccion.md](documentacion/certificacion-produccion.md)` under `## Seguridad y operación` in `README.md:85-90` (and optionally cross-link from `documentacion/seguridad-implementada.md` / `documentacion/despliegue-y-operacion.md`).

---

## 5. Verification Method
To independently verify every claim above:
1. **Verify branch & untouched `main`**:
   ```bash
   git rev-parse --abbrev-ref HEAD   # expects docs/mej-005-pagos
   git rev-parse main                # expects 8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7
   ```
2. **Inspect key source files**:
   - AC4: `autenticacion/migrations/0021_venta_envio_campos.py`, `autenticacion/compras.py`, `autenticacion/wompi.py`, `autenticacion/views.py` (`DashboardKPIsView`), `frontend_project/src/views/pago.vue`.
   - AC5: `amazoniaviva/settings.py:279-289`, `autenticacion/operaciones_pedidos.py`, `frontend_project/src/utils/fechaColombia.js`.
   - AC6: `autenticacion/vistas_liquidacion.py`, `frontend_project/src/views/liquidacion.vue`, `frontend_project/src/composables/useCatalogo.js:128-136`, `useCarrito.js`, `detalle-paquete.vue`, `carrito.vue`.
   - AC7: `autenticacion/auth_emails.py`, `autenticacion/views.py:172-350,2049-2078`, `frontend_project/src/components/dashboard.vue`, `terminos.vue`, `privacidad.vue`, `footer.vue`, `useConfigLegal.js`.
   - Doc sync: `documentacion/seguridad-implementada.md:32`, `autenticacion/throttles.py:10-23`, `README.md:85-90`.
3. **Run backend test suite & frontend build** (by `explorer_m7_3`/`worker_m7`):
   ```bash
   python manage.py test autenticacion --noinput
   cd frontend_project && npm ci && npm run build
   ```
4. **Invalidation conditions**: Any subsequent edit to `autenticacion/` or `frontend_project/src/` after this audit, or failure of `autenticacion/tests.py` suites (`BogotaTimezoneTests`, `LiquidacionP006Tests`, `CarritoPaquetesTests`, `LegalVerificationRemovalTests`, `ConfigLegalAndCancellationTests`, and checkout/Wompi suites).
