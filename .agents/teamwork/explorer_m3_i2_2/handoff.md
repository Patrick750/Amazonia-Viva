# Handoff Report — `explorer_m3_i2_2` (`M3_checkout_wompi_tz` Iteration 2)

**Core Summary**: Both minor findings from `reviewer_m3_1/handoff.md` are safe to address cleanly with minimal two-line edits (`allow_null=True` on `EnvioCompraSerializer.apto` at `autenticacion/schemas.py:16`, and `.order_by('pk')` on `vencidas` at `autenticacion/compras.py:117` plus optionally `autenticacion/management/commands/expirar_pedidos.py:14`), while keeping `liberar_pedido` ordering intact to avoid inverting `Venta -> Productos` lock hierarchy. Zero remaining defects were found in `wompi.py`, `vistas_pagos.py`, `urls.py`, `models.py`, `0021_venta_envio_campos.py`, or `expirar_pedidos.py` for `P0-01`, `P0-02`, `P0-04`, and `P0-05`.

---

## 1. Observation

### 1.1 Environment & Baseline Verification
Executed directly (no project files modified):
- `git rev-parse --abbrev-ref HEAD`: `docs/mej-005-pagos`
- `git rev-parse main`: `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (untouched)
- `python3 scripts/versionamiento.py check`: `Versión consistente: 5.28.1` (exit 0)
- Python AST check across 72 `.py` files in `amazoniaviva/` and `autenticacion/`: `AST OK: 72 files` (exit 0)

### 1.2 `autenticacion/schemas.py` vs Runtime Validation (`autenticacion/compras.py` & `autenticacion/views.py`)
- `autenticacion/views.py:1631`: `ProcesarPagoView.post` uses `@extend_schema(request=CompraSerializer, responses={200: CompraRespuestaSerializer, 201: CompraRespuestaSerializer}, ...)` solely for OpenAPI schema generation (`drf_spectacular`); runtime input validation is performed by `procesar_compra(request.user, request.data)` (`views.py:1641`).
- `autenticacion/schemas.py:12-17` (`EnvioCompraSerializer`):
  - `nombre`: `CharField(min_length=3, max_length=150)` <-> `compras.py:56`: `_campo('nombre', 3, 150, ..., obligatorio=True)`
  - `telefono`: `CharField(min_length=7, max_length=30)` <-> `compras.py:57`: `_campo('telefono', 7, 30, ..., obligatorio=True)`
  - `direccion`: `CharField(min_length=5, max_length=255)` <-> `compras.py:58`: `_campo('direccion', 5, 255, ..., obligatorio=True)`
  - `apto`: `CharField(max_length=120, required=False, allow_blank=True, default='')` (`schemas.py:16`) <-> `compras.py:43-45, 59`: `val = raw_envio.get(clave, ''); if val is None: val = ''`, `obligatorio=False`, `max_len=120`. **`allow_null=True` is missing on `schemas.py:16`.**
  - `ciudad`: `CharField(min_length=2, max_length=100)` <-> `compras.py:60`: `_campo('ciudad', 2, 100, ..., obligatorio=True)`
- `autenticacion/schemas.py:20-24` (`CompraSerializer`):
  - `clave_operacion`: `UUIDField()` <-> `compras.py:87`: `UUID(str(data.get('clave_operacion')))`
  - `items`: `ArticuloCompraSerializer(many=True)` <-> `compras.py:90-92`: `list` of length `1..100`
  - `novedades_turistas`: `ListField(required=False)` <-> `compras.py:108-109`: defaults to `[]`, rejects `None` (`not isinstance(novedades, list)`), so omitting `allow_null=True` matches runtime behavior.
  - `envio`: `EnvioCompraSerializer(required=False, allow_null=True)` <-> `compras.py:37-40, 107`: optional/nullable when `not has_productos`.
- `autenticacion/schemas.py:5-9` (`ArticuloCompraSerializer`):
  - `tipo`: `ChoiceField(choices=['producto', 'paquete', 'tour'])` <-> `compras.py:95`
  - `id`: `IntegerField(min_value=1)` <-> `compras.py:98` (`1..2147483647`)
  - `cantidad`: `IntegerField(min_value=1, max_value=1000)` <-> `compras.py:99` (`raw.get('cantidad', 1)`, range `1..1000`)
  - `fecha_reserva`: `DateField(required=False, allow_null=True)` <-> `compras.py:21-25, 103`
- `autenticacion/schemas.py:27-34` (`CompraRespuestaSerializer`): matches `ProcesarPagoView.post` (`views.py:1651-1654`) keys (`exito`, `checkout_url`, `venta_id`, `total`, `moneda`, `estado_pago`, `mensaje`).

### 1.3 `autenticacion/compras.py` (`vencidas`, `.order_by('pk')`, Lock Ordering)
- `autenticacion/compras.py:113-120`:
  ```python
  Usuario.objects.select_for_update().get(pk=user.pk)
  ahora = timezone.now()
  vencidas = list(
      Venta.objects.filter(usuario=user, estado_pago='Pendiente', vence_en__lte=ahora)
      .values_list('pk', flat=True)
  )
  for v_pk in vencidas:
      liberar_pedido(v_pk)
  ```
  `vencidas` has no `.order_by('pk')`. Likewise `autenticacion/management/commands/expirar_pedidos.py:14` has no `.order_by('pk')`:
  ```python
  ids = list(Venta.objects.filter(estado_pago='Pendiente', vence_en__lte=timezone.now()).values_list('pk', flat=True))
  ```
- Lock hierarchies observed across all transactional paths:
  - `procesar_compra` (`compras.py:113-162`): `Usuario(user.pk)` -> (`liberar_pedido(v_pk)`: `Venta(v_pk)` -> `Productos` asc by `producto_id` -> `PaqueteTuristico` asc by `paquete_id`) -> `normalizados` (`Productos` asc by `id` -> `PaqueteTuristico` asc by `id` per line 105).
  - `liberar_pedido` (`compras.py:200-217`): `Venta(venta_id)` -> `venta.detalles_venta.order_by('producto_id', 'paquete_id')` -> `Productos` -> `PaqueteTuristico`. (In PostgreSQL, `ORDER BY producto_id, paquete_id` defaults to `NULLS LAST`, so `Productos` precede `PaqueteTuristico`, matching `compras.py:105`.)
  - `procesar_evento` (`wompi.py:127-182`): `Usuario` (sorted `owners` including `original.usuario_id`, `Productos.proveedor_id`, `PaqueteTuristico.agencia_id`) -> `Venta(original.pk)` -> (`liberar_pedido` OR `Detalles_Venta` by `pk` OR `Detalles_Venta` by `('producto_id', 'paquete_id', 'pk')` -> `Productos` -> `PaqueteTuristico`).
  - `CancelarPedidoPendienteView` (`vistas_pagos.py:69-74`): `Usuario(request.user.pk)` -> `Venta(pk)` -> `liberar_pedido(venta.pk)`.
  - `expirar_pedidos` (`expirar_pedidos.py:14-18`): `liberar_pedido(pk)` (`Venta` -> `Productos` -> `PaqueteTuristico`).
  - `operaciones_pedidos.py:16-22, 52-63`: `Usuario` (sorted `{owner, comprador}`) -> `Detalles_Venta` -> `Productos` / `PaqueteTuristico`.
- `amazoniaviva/settings.py:193`: PostgreSQL `lock_timeout` is configured (`default=10000` ms).

### 1.4 Verification of `P0-01`, `P0-02`, `P0-04`, `P0-05` Across Target Backend Files
- **`autenticacion/models.py:466-496` & `autenticacion/migrations/0021_venta_envio_campos.py:1-39`**:
  - `Venta` adds `envio_nombre` (150), `envio_telefono` (30), `envio_direccion` (255), `envio_apto` (120), `envio_ciudad` (100), all `CharField(max_length=..., blank=True, default='')`, matching `0021` verbatim. `0021` depends on `0020_detalles_venta_fk_constraints_indices`, the sole preceding leaf migration (`migrations/` contains `0001`..`0021`).
  - `PaqueteTuristico.save` (`models.py:363`) uses `timezone.localdate()`.
- **`autenticacion/wompi.py:1-187`**:
  - `checkout_url` (`44`): converts `venta.vence_en` with `.astimezone(dt_timezone.utc).isoformat(timespec='milliseconds').replace('+00:00', 'Z')` (Bogota TZ safe).
  - `procesar_evento` (`106-186`): fast-path + locked `EventoPago` checksum idempotency, external HTTP `consultar_transaccion` executed *outside* `transaction.atomic()`, `owners` locked in `sorted(owners)` order before `Venta`, `APPROVED` sets `Pagado` (`prod`) / `Simulado` (`test`) and clears only purchased items via `limpiar_carrito_por_venta(venta)` (`156`), late `APPROVED` sets `'Revision'` without re-consuming stock/seats (`143-147, 158-161`), `DECLINED`/`ERROR`/`VOIDED` on `'Pendiente'` releases stock/seats while preserving cart (`162-165`), `VOIDED` on `'Pagado'`/`'Simulado'` restores `Productos.stock` **only** when `detalle.estado == 'Pendiente de Empaque'` (`169-173`), sets `'Reembolsado'` for products vs `'Reembolso'` for packages (`174-177`), deletes `ReservaFecha` (`179`), and sets `Venta` to `('Cancelado', 'Reembolsado')` (`180-181`).
- **`autenticacion/vistas_pagos.py:1-76` & `autenticacion/urls.py:27-30, 67`**:
  - `PedidoPendienteActivoView` (`IsComprador`, `GET /api/venta/pendiente/` at `urls.py:27`, before `venta/<int:pk>/...`) filters `usuario=request.user, estado_pago='Pendiente', vence_en__gt=timezone.now()`, ordered by `('-fecha', '-pk')`, returning `{'venta_id': None}` when absent.
  - `CancelarPedidoPendienteView` (`IsComprador`, `POST /api/venta/<int:pk>/cancelar/`) locks `Usuario` then `Venta`, allows idempotent cancellation of `('Pendiente', 'Fallido')` via `liberar_pedido(venta.pk)`, rejects confirmed payments.
  - `EstadoPedidoView` and `WompiWebhookView` match M3 contract.
- **`autenticacion/management/commands/expirar_pedidos.py:1-23`**:
  - Uses `timezone.now()` (`vence_en__lte=timezone.now()`, excluding `vence_en=None`) and isolates each `liberar_pedido(pk)` in `try/except Exception` with `logger.exception`.
- **Cross-check of `timezone` / `date` usage (`P0-05`)**:
  - `amazoniaviva/settings.py:243, 253` sets `TIME_ZONE = 'America/Bogota'`, `USE_TZ = True`.
  - Grep across `autenticacion/` (excluding migrations) found zero `date.today()` or `datetime.now()` calls; all M3 checkout/cancellation/logistics/reports paths use `timezone.localdate()`, `timezone.localtime()`, or `timezone.now()`. (Remaining `timezone.now().strftime(...)` calls in `vistas_liquidacion.py:419,472,486,522` belong to Milestone `M4_liquidacion_catalogo_carrito` per `PROJECT.md`.)

---

## 2. Logic Chain

1. **Schema parity (`schemas.py:16`)**: Because `EnvioCompraSerializer` documents `POST /api/venta/procesar/` in OpenAPI (`views.py:1631`) and `normalizar_envio` (`compras.py:44-45, 59`) explicitly normalizes `None` to `''` for `apto`, adding `allow_null=True` on `EnvioCompraSerializer.apto` eliminates the only M3 OpenAPI schema discrepancy without affecting runtime validation. (`CompraSerializer.novedades_turistas` deliberately lacks `allow_null=True` because `compras.py:108-109` rejects `None`.)
2. **Deterministic `vencidas` ordering (`compras.py:115-118`)**: Because PostgreSQL returns unordered `SELECT` rows in arbitrary heap order, adding `.order_by('pk')` to `vencidas` (`compras.py:117`) — and optionally to `expirar_pedidos.py:14` — enforces deterministic ascending `Venta.pk` lock order when multiple expired orders exist, with zero risk of regression.
3. **Lock-order safety (`compras.py:119-162`)**: Across the system, every path follows `Usuario -> Venta -> Productos -> PaqueteTuristico` except the intra-transaction transition in `procesar_compra` from `liberar_pedido` (`Productos`/`PaqueteTuristico` of expired orders) to `normalizados` (`Productos`/`PaqueteTuristico` of the new order). Trying to pre-lock `normalizados` items *before* `liberar_pedido` would cause `procesar_compra` to hold `Productos` while requesting `Venta` in `liberar_pedido`, directly inverting lock order with `expirar_pedidos.py` and `wompi.py` (`Venta -> Productos`) and creating a much worse deadlock hazard. Likewise, extracting `liberar_pedido` outside `@transaction.atomic` conflicts with Django `TestCase` savepoints and `procesar_compra`'s `Usuario` serialization. Therefore, keeping the existing `liberar_pedido` placement with `.order_by('pk')` added to `vencidas` is the safest, cleanest design.
4. **M3 backend files for `P0-01`, `P0-02`, `P0-04`, `P0-05`**: All observations in `wompi.py`, `vistas_pagos.py`, `urls.py`, `models.py`, `0021_venta_envio_campos.py`, and `expirar_pedidos.py` align completely with `PROJECT.md` contracts and show zero remaining defects.

---

## 3. Caveats

1. **Django Runtime Absent in Sandbox**: As in `reviewer_m3_1/handoff.md`, `django` is not installed in the host Python environment (`ModuleNotFoundError`), so live ORM/PostgreSQL lock-plan verification and `manage.py test autenticacion` could not be executed locally; conclusions are established via full code trace and static AST/version checks.
2. **Existing Iteration 2 Blocker Outside These Files**: `autenticacion/tests.py:235-245` (`test_partial_cart_preserved`) still requires the test fix identified by `reviewer_m3_1` (outside the scope of this backend edge-case investigation).
3. **Non-M3 Minor Observations**: `ArticuloCompraSerializer.cantidad` (`schemas.py:8`) omits `required=False, default=1` (whereas `compras.py:99` defaults `cantidad` to `1`), and `vistas_liquidacion.py:419,472,486,522` uses `timezone.now().strftime` (explicitly scoped to `M4_liquidacion_catalogo_carrito` in `PROJECT.md`).

---

## 4. Conclusion

**Assessment**: Clean — apply two tiny, regression-free polish fixes; zero remaining `P0-01`/`P0-02`/`P0-04`/`P0-05` defects in the inspected M3 backend files.

### Exact Fix Recommendations

1. **`autenticacion/schemas.py:16`** — add `allow_null=True` for OpenAPI parity with `normalizar_envio`:
   - Before:
     ```python
     apto = serializers.CharField(max_length=120, required=False, allow_blank=True, default='')
     ```
   - After:
     ```python
     apto = serializers.CharField(max_length=120, required=False, allow_blank=True, allow_null=True, default='')
     ```

2. **`autenticacion/compras.py:115-118`** — add `.order_by('pk')` for deterministic `Venta` lock ordering (clean, regression-free; do **not** reorder item locking before `liberar_pedido`):
   - Before:
     ```python
     vencidas = list(
         Venta.objects.filter(usuario=user, estado_pago='Pendiente', vence_en__lte=ahora)
         .values_list('pk', flat=True)
     )
     ```
   - After:
     ```python
     vencidas = list(
         Venta.objects.filter(usuario=user, estado_pago='Pendiente', vence_en__lte=ahora)
         .order_by('pk')
         .values_list('pk', flat=True)
     )
     ```

3. **Optional consistency polish (`autenticacion/management/commands/expirar_pedidos.py:14`)** — add `.order_by('pk')`:
   - Before:
     ```python
     ids = list(Venta.objects.filter(estado_pago='Pendiente', vence_en__lte=timezone.now()).values_list('pk', flat=True))
     ```
   - After:
     ```python
     ids = list(Venta.objects.filter(estado_pago='Pendiente', vence_en__lte=timezone.now()).order_by('pk').values_list('pk', flat=True))
     ```

---

## 5. Verification Method

1. Inspect `autenticacion/schemas.py:16`, `autenticacion/compras.py:115-120`, and `autenticacion/management/commands/expirar_pedidos.py:14` after applying the recommended edits.
2. Run in a Django + PostgreSQL environment (together with the `test_partial_cart_preserved` fix):
   ```bash
   python3 scripts/versionamiento.py check
   python3 manage.py check
   python3 manage.py makemigrations --check --dry-run
   python3 manage.py test autenticacion --noinput
   git rev-parse main  # must equal 8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7
   ```
3. **Invalidation conditions**:
   - `drf_spectacular` schema check (`manage.py spectacular --validate` if run) flags `EnvioCompraSerializer.apto`.
   - Any test in `SecurityTests`, `ConcurrencyTests`, `WompiTests`, `OperationalPaymentFilterTests`, or `TimezoneBogotaTests` fails.
   - `git rev-parse main` differs from `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`.
