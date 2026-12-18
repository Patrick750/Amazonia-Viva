# Handoff Report — `challenger_m3_i2_1` (`M3_checkout_wompi_tz` Iteration 2)

**Verdict**: **CONFIRM**

---

## 1. Observation

### 1.1 Baseline Repository & Environment Checks
Executed directly in `/home/patrick/Documentos/Proyectos/Amazonia-Viva`:
1. `python3 scripts/versionamiento.py check` -> exit `0`, output: `Versión consistente: 5.28.1`.
2. `python3 -m unittest discover -s tests -v` -> exit `0`, output: `Ran 22 tests in 5.741s` (`OK`).
3. `python3 -c "import ast, glob; files = sorted(glob.glob('amazoniaviva/**/*.py', recursive=True) + glob.glob('autenticacion/**/*.py', recursive=True)); [ast.parse(open(f, encoding='utf-8').read(), filename=f) for f in files]; print(f'AST OK: {len(files)} files')"` -> exit `0`, output: `AST OK: 72 files`.
4. `git rev-parse main` -> `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (untouched); `git rev-parse --abbrev-ref HEAD` -> `docs/mej-005-pagos`.
5. Sandbox runtime availability check: `django` (`No module named 'django'`), `rest_framework`, and `pytz` are absent in `/usr/bin/python3`; stdlib `zoneinfo` is available.

### 1.2 Direct Source Inspection
1. `autenticacion/tests.py:235-249` (`SecurityTests.test_partial_cart_preserved`):
   - Creates `carrito`, `selected` (`producto=self.producto`), `remaining` (`paquetes=self.paquete`).
   - Runs `pending_resp = self.post_compra()` (`CHECKOUT_MODE='pending'`), asserts `201`, asserts both `selected` and `remaining` exist.
   - Calls `POST /api/venta/{pending_resp.data['venta_id']}/cancelar/`, asserts `200`, asserts both items still exist.
   - Enters `with override_settings(CHECKOUT_MODE='demo'):`, calls `self.post_compra()`, asserts `201`, asserts `selected` deleted and `remaining` preserved.
2. `autenticacion/schemas.py:12-17` (`EnvioCompraSerializer`) and `autenticacion/models.py:491-495` (`Venta`):
   - `EnvioCompraSerializer.apto` is `serializers.CharField(max_length=120, required=False, allow_blank=True, allow_null=True, default='')`.
   - `max_length` values (`nombre=150`, `telefono=30`, `direccion=255`, `apto=120`, `ciudad=100`) match `Venta.envio_*` fields.
3. `autenticacion/compras.py:35-61, 64-81, 114-139, 200-218` and `autenticacion/management/commands/expirar_pedidos.py:13-22`:
   - `compras.py:115-119`: `Venta.objects.filter(usuario=user, estado_pago='Pendiente', vence_en__lte=ahora).order_by('pk').values_list('pk', flat=True)`.
   - `expirar_pedidos.py:14`: `Venta.objects.filter(estado_pago='Pendiente', vence_en__lte=timezone.now()).order_by('pk').values_list('pk', flat=True)`.
   - `compras.py:129-134`: `pendiente_igual` filters `estado_pago='Pendiente'` and `vence_en__gt=ahora`.
4. `autenticacion/wompi.py:39-52, 162-182`:
   - `VOIDED` on `Pendiente` delegates to `liberar_pedido(venta.pk)`.
   - `VOIDED` on `Pagado`/`Simulado` restores `producto.stock += detalle.cantidad` ONLY when `detalle.estado == 'Pendiente de Empaque'`, sets `detalle.estado = 'Reembolsado'` for products and `'Reembolso'` for packages, deletes `venta.reservas_fecha_venta.all()`, and sets `venta.estado_pago = 'Reembolsado'`, `venta.estado = 'Cancelado'`.
   - `checkout_url` converts `venta.vence_en` with `.astimezone(dt_timezone.utc).isoformat(timespec='milliseconds').replace('+00:00', 'Z')`.
5. `amazoniaviva/settings.py:243, 253`: `TIME_ZONE = 'America/Bogota'`, `USE_TZ = True`. Scan of `autenticacion/**/*.py` (excluding `tests.py`) found zero naive `date.today(`, `datetime.now(`, or `datetime.utcnow(` calls.

### 1.3 Empirical Simulation & Adversarial Harness Execution (`/tmp/m3_i2_verify.py`, deleted after run)
Constructed an ephemeral isolated Django/DRF/in-memory-ORM shim in `/tmp/m3_i2_verify.py` (zero repo files modified) that directly imported and executed the actual repository modules (`autenticacion.compras`, `autenticacion.wompi`, `autenticacion.vistas_pagos`, `autenticacion.operaciones_pedidos`, `autenticacion.schemas`, `autenticacion.management.commands.expirar_pedidos`):
- **Output (`exit 0`)**:
  - `PASS [1]: Full test_partial_cart_preserved + partial qty + tour cart isolation verified!`
  - `PASS [2]: EnvioCompraSerializer AST + Venta max_length alignment + normalizar_envio edge cases verified!`
  - `PASS [3]: vencidas .order_by('pk'), expirar_pedidos, VOIDED idempotency, and America/Bogota boundaries verified!`
  - `ALL EMPIRICAL CHECKS PASSED`

Verified scenarios inside the harness:
1. **`test_partial_cart_preserved` sequence & adversarial sub-cases**:
   - `pending` checkout (`CHECKOUT_MODE='pending'`) -> `v1` created (`estado_pago='Pendiente'`), `producto.stock` `3 -> 2`, `selected` and `remaining` preserved.
   - Adversarial check: calling `procesar_compra` in `demo` mode *before* cancelling `v1` raises `ValidationError` (`pendiente_igual`, `venta_id == v1.pk`).
   - `CancelarPedidoPendienteView.post(turista, v1.pk)` -> `200`, `liberar_pedido` restores `producto.stock == 3`, sets `v1.estado='Cancelado'`, `v1.estado_pago='Fallido'`, `det.estado='Cancelado'`, preserves `selected` and `remaining`. Repeated cancel returns `200` with stock still `3`; foreign user raises `Http404`.
   - `demo` checkout (`CHECKOUT_MODE='demo'`) with fresh `clave_operacion` and identical `items`/`envio` (identical `huella_operacion`) -> `pendiente_igual` skips `Fallido` `v1`, creates `v2` (`estado_pago='Simulado'`, `estado='Completado'`, `vence_en=None`), decrements stock `3 -> 2`, `limpiar_carrito_por_venta` deletes `selected` and preserves `remaining`.
   - Additional sub-cases: partial cart quantity (`item.cantidad=3`, bought `1` -> decremented to `2`); package purchase deletes package item and preserves product item.
2. **`EnvioCompraSerializer` & `normalizar_envio` edge cases**:
   - AST check confirmed `EnvioCompraSerializer` field specs (`apto` has `allow_null=True, allow_blank=True, required=False, default='', max_length=120`) and 1:1 `max_length` parity with `Venta.envio_*`.
   - `normalizar_envio`: `apto=None`, `''`, `'   '`, `'  Apto 5  '`, omitted `apto`, `' ' + 'x'*120 + ' '` all normalized cleanly; `'x'*121`, `123`, `True`, `['A']` raised `ValidationError`.
   - Required fields (`nombre` 3..150, `telefono` 7..30, `direccion` 5..255, `ciudad` 2..100): exact stripped min/max pass; stripped `< min` (e.g. `'  ab  '`), `> max`, `None`, `int`, `bool` all raise `ValidationError`.
   - Missing/invalid `envio` (`None`, `[]`, `'Calle 1'`, `42`, `{}`) rejected when `requiere_envio=True` and ignored (returning `vacio`) when `requiere_envio=False` (tour-only).
   - `huella_operacion` input equivalence confirmed across `apto` omitted / `None` / `''` / `'   '`.
3. **`vencidas` `.order_by('pk')`, `expirar_pedidos`, `VOIDED` idempotency, and `America/Bogota` boundaries**:
   - Out-of-order expired `Pendiente` PKs `(100, 10, 50)` + non-expired `(5)`, `vence_en=None` `(25)`, `Pagado` `(15)`: `procesar_compra` invoked `liberar_pedido` in exact ascending order `[10, 50, 100]` via `.order_by('pk').values_list('pk', flat=True)`, restoring stock and leaving `5, 25, 15` untouched.
   - `expirar_pedidos.Command.handle()` with out-of-order PKs `(200, 120, 160)` invoked `liberar_pedido` in exact order `[120, 160, 200]`; simulated exception on `160` was caught/logged and `200` still released (`Pedidos liberados: 2`).
   - `wompi.procesar_evento`:
     - `VOIDED` on `Pagado` mixed order: restored product stock `1 -> 3` once, set product detail `'Reembolsado'`, package detail `'Reembolso'`, deleted `ReservaFecha`, set `venta.estado_pago='Reembolsado'`, `venta.estado='Cancelado'`. Replay with same checksum exited early; replay with distinct `tx_id` (`tx-void-2`) did not double-restore stock (`stock == 3`).
     - `VOIDED` on `Entregado` product: stock stayed `2`, detail marked `'Reembolsado'`.
     - `VOIDED` on `Pendiente`: `liberar_pedido` restored stock `1 -> 2` once and set `'Fallido'`.
   - `America/Bogota` (`ZoneInfo('America/Bogota')`):
     - `2026-10-29T03:00:00Z` == `2026-10-28 22:00 COT`: `localdate() == date(2026, 10, 28)`, `PaqueteTuristico` with `fecha_realizacion=2026-10-28` stays `activo=True`, fixed tour checkout for `2026-10-28` succeeds, `cancelar_tour` succeeds, flexible `+7` days rejects `2026-11-03` and accepts `2026-11-04`.
     - `2026-11-01T02:00:00Z` == `2026-10-31 21:00 COT`: `localdate() == date(2026, 10, 31)`, `strftime('%Y-%m') == '2026-10'`.
     - `wompi.checkout_url` with `BOGOTA_TZ`-aware `vence_en` (`2026-10-28T22:30:00-05:00`) emitted `expiration-time=2026-10-29T03:30:00.000Z`.

---

## 2. Logic Chain

1. Observation 1.2.1 + 1.3.1 establish that `SecurityTests.test_partial_cart_preserved` accurately models the real Wompi/demo retry lifecycle: pending checkout leaves cart intact, explicit cancellation transitions the pending sale to `Fallido` and restores stock without touching cart items, and the subsequent demo checkout passes `pendiente_igual` and clears only the purchased item via `limpiar_carrito_por_venta`.
2. Observation 1.2.2 + 1.3.2 establish that `EnvioCompraSerializer` matches `Venta.envio_*` field limits and `normalizar_envio` semantics across `apto=None`, `apto=''`, whitespace trimming, boundary lengths, and tour-only vs physical-product payloads.
3. Observation 1.2.3-1.2.5 + 1.3.3 establish deterministic ascending PK locking on expired pending orders in both `compras.py` and `expirar_pedidos.py`, single-shot stock restoration on `VOIDED` across `Pendiente`/`Pagado`/`Entregado`/mixed orders in `wompi.py`, and consistent `America/Bogota` midnight/month boundary behavior.
4. Observation 1.1 confirms repository versioning (`5.28.1`), all 22 `tests/test_versionamiento.py` unit tests, AST syntax across all 72 backend `.py` files, and an untouched `main` branch (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`).

---

## 3. Caveats

1. **Django / PostgreSQL Runtime Absent in Host Sandbox**: Because `django` and `rest_framework` are not installed in the host sandbox Python environment, empirical runtime checks executed against an isolated in-memory ORM/Django shim rather than live Django + PostgreSQL. Live execution of `manage.py check`, `makemigrations --check --dry-run`, and `manage.py test autenticacion --noinput` (especially `ConcurrencyTests` with real `SELECT ... FOR UPDATE` and `DashboardKPIsView` `TruncDate`/`TruncMonth` SQL queries) remains pending in CI/Docker.
2. **Non-blocking Schema Note**: `ProcesarPagoView.post` (`autenticacion/views.py:1641`) delegates `request.data` directly to `procesar_compra`/`normalizar_envio` rather than validating via `CompraSerializer`; `EnvioCompraSerializer` governs OpenAPI documentation (`@extend_schema`) and is aligned with `normalizar_envio` for string inputs.

---

## 4. Conclusion

**Verdict**: **CONFIRM**

M3 Iteration 2 backend remediation is empirically verified as sound across all tested flows, edge cases, lock-ordering fixes, `VOIDED` idempotency, `America/Bogota` boundary behavior, and baseline repository checks, with `main` untouched at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` and zero project source files modified during verification.

---

## 5. Verification Method

Run in `/home/patrick/Documentos/Proyectos/Amazonia-Viva`:
1. Host baseline checks:
   ```bash
   python3 scripts/versionamiento.py check
   python3 -m unittest discover -s tests -v
   python3 -c "import ast, glob; files = sorted(glob.glob('amazoniaviva/**/*.py', recursive=True) + glob.glob('autenticacion/**/*.py', recursive=True)); [ast.parse(open(f, encoding='utf-8').read(), filename=f) for f in files]; print(f'AST OK: {len(files)} files')"
   git rev-parse main  # expected: 8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7
   ```
2. Full Django + PostgreSQL verification in CI/Docker:
   ```bash
   python3 manage.py check
   python3 manage.py makemigrations --check --dry-run
   python3 manage.py test autenticacion --noinput
   ```
3. **Invalidation conditions**:
   - Any failure in `autenticacion` tests (including `SecurityTests.test_partial_cart_preserved`, `WompiTests`, `TimezoneBogotaTests`, `ConcurrencyTests`) under Django + PostgreSQL.
   - `git rev-parse main` != `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`.
