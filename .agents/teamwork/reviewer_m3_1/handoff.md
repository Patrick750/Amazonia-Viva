# Handoff Report — `reviewer_m3_1` (M3 Review Focus 1: Schema `0021`, Checkout/Cart, Wompi Lifecycle & Tests)

**Verdict**: **REQUEST_CHANGES**

---

## 1. Observation

### 1.1 Verification Commands Executed Directly
- **AST check** (`python3 -c "import ast, glob; files = sorted(glob.glob('amazoniaviva/**/*.py', recursive=True) + glob.glob('autenticacion/**/*.py', recursive=True)); [ast.parse(open(f, encoding='utf-8').read(), filename=f) for f in files]; print(f'AST OK: {len(files)} files')"`):
  - Output: `AST OK: 72 files` (exit 0).
- **Versioning check** (`python3 scripts/versionamiento.py check`):
  - Output: `Versión consistente: 5.28.1` (exit 0).
- **Repo unit tests** (`python3 -m unittest discover -s tests -v`):
  - Output: `Ran 22 tests in 6.184s` — `OK` (exit 0).
- **Django presence check** (`python3 -c "import django; print(django.__version__)"`):
  - Output: `ModuleNotFoundError: No module named 'django'`. No `.venv`/`venv`/`env` exists in the repository.
- **Git integrity** (`git rev-parse --abbrev-ref HEAD && git rev-parse main`):
  - Working branch: `docs/mej-005-pagos`
  - `main`: `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (untouched).

### 1.2 File-by-File Observations
1. **`autenticacion/models.py` <-> `autenticacion/migrations/0021_venta_envio_campos.py`**:
   - `autenticacion/models.py:491-495` defines on `Venta`:
     - `envio_nombre = models.CharField(max_length=150, blank=True, default='')`
     - `envio_telefono = models.CharField(max_length=30, blank=True, default='')`
     - `envio_direccion = models.CharField(max_length=255, blank=True, default='')`
     - `envio_apto = models.CharField(max_length=120, blank=True, default='')`
     - `envio_ciudad = models.CharField(max_length=100, blank=True, default='')`
   - `autenticacion/migrations/0021_venta_envio_campos.py:8-38` declares `dependencies = [('autenticacion', '0020_detalles_venta_fk_constraints_indices')]` and 5 `migrations.AddField` operations on `model_name='venta'` with exact field/option parity. `0020` is the sole preceding leaf migration.
   - `PaqueteTuristico.save` (`autenticacion/models.py:357-367`) uses `timezone.localdate()`.
2. **`autenticacion/schemas.py:12-25`**:
   - `EnvioCompraSerializer` defines `nombre` (`3..150`), `telefono` (`7..30`), `direccion` (`5..255`), `apto` (`max_length=120, required=False, allow_blank=True, default=''`), `ciudad` (`2..100`).
   - `CompraSerializer` includes `envio = EnvioCompraSerializer(required=False, allow_null=True)`.
3. **`autenticacion/compras.py:35-218`**:
   - `normalizar_envio(raw_envio, requiere_envio)` (`35-61`) returns empty strings when `not requiere_envio`; when `requiere_envio`, requires `dict`, strips strings, and validates `nombre >= 3`, `telefono >= 7`, `direccion >= 5`, `ciudad >= 2`, `apto` optional (`None` -> `''`).
   - `normalizados.sort(key=lambda it: (0 if it['tipo'] == 'producto' else 1, it['id']))` (`105`) orders products before packages.
   - `huella = hashlib.sha256(json.dumps([normalizados, novedades, envio], sort_keys=True).encode()).hexdigest()` (`111`) includes `envio`.
   - After `Usuario.objects.select_for_update().get(pk=user.pk)` (`113`), `procesar_compra` releases expired `Pendiente` orders (`vence_en__lte=ahora`, `114-120`), rejects `Fallido` retries with `ValidationError` (`125-126`), and rejects duplicate active `Pendiente` orders (`estado_pago='Pendiente', huella_operacion=huella, vence_en__gt=ahora`) with `ValidationError({'error': ..., 'venta_id': pendiente_igual.pk})` (`128-138`).
   - `if demo: limpiar_carrito_por_venta(venta)` (`194-195`) clears purchased `Items` (or decrements quantity) only when `CHECKOUT_MODE == 'demo'`.
   - `liberar_pedido` (`200-217`) locks `Venta`, iterates `venta.detalles_venta.order_by('producto_id', 'paquete_id')` (in PostgreSQL `NULLS LAST`, so `Productos` before `PaqueteTuristico`), restores `Productos.stock`, deletes `ReservaFecha`, marks details `'Cancelado'`, and sets `Venta` to `('Cancelado', 'Fallido')`.
4. **`autenticacion/wompi.py:44, 123-186`**:
   - `checkout_url` (`44`) converts `venta.vence_en` with `.astimezone(dt_timezone.utc).isoformat(timespec='milliseconds').replace('+00:00', 'Z')`.
   - `procesar_evento` (`123-130`) collects `owners` using `d.producto_id` / `d.paquete_id` and locks `Usuario` in `sorted(owners)` order before `Venta.objects.select_for_update()`.
   - On `APPROVED` within `vence_en` (`148-157`), iterates `venta.detalles_venta.select_for_update().order_by('pk')` and calls `limpiar_carrito_por_venta(venta)`.
   - On `VOIDED` when `venta.estado_pago in {'Pagado', 'Simulado'}` (`166-182`), iterates `venta.detalles_venta.select_for_update().order_by('producto_id', 'paquete_id', 'pk')`, restores `Productos.stock` ONLY when `detalle.estado == 'Pendiente de Empaque'`, sets product detail `estado = 'Reembolsado'` vs package detail `estado = 'Reembolso'`, deletes `venta.reservas_fecha_venta.all()`, and sets `Venta` to `estado_pago = 'Reembolsado'`, `estado = 'Cancelado'`.
5. **`autenticacion/vistas_pagos.py:27-50`, `autenticacion/urls.py:27`, `amazoniaviva/settings.py:243`, `autenticacion/management/commands/expirar_pedidos.py:13-22`**:
   - `PedidoPendienteActivoView` (`IsComprador`) is mapped at `path('venta/pendiente/', ...)` -> `GET /api/venta/pendiente/` (before `venta/<int:pk>/...`) and returns the latest `estado_pago='Pendiente', vence_en__gt=ahora` order for `request.user` or `{'venta_id': None}`.
   - `amazoniaviva/settings.py:243` sets `TIME_ZONE = 'America/Bogota'` with `USE_TZ = True` (`253`).
   - `expirar_pedidos.py` queries `vence_en__lte=timezone.now()` (excluding `vence_en=None`) and isolates each `liberar_pedido(pk)` call in `try/except Exception` with `logger.exception`.
6. **`autenticacion/tests.py:41-55, 215-245, 394-538, 833-971, 2118-2219`**:
   - `payload()` (`41-55`) supplies default valid `envio`.
   - `test_unexpected_failure_rolls_back_and_hides_details` (`215-222`) patches `autenticacion.compras.Detalles_Venta.objects.create`.
   - **`test_partial_cart_preserved` (`235-245`)**:
     ```python
     self.assertEqual(self.post_compra().status_code, 201)
     self.assertTrue(Items.objects.filter(pk=selected.pk).exists())
     self.assertTrue(Items.objects.filter(pk=remaining.pk).exists())
     with override_settings(CHECKOUT_MODE='demo'):
         self.assertEqual(self.post_compra().status_code, 201)
     self.assertFalse(Items.objects.filter(pk=selected.pk).exists())
     self.assertTrue(Items.objects.filter(pk=remaining.pk).exists())
     ```
   - New tests in `SecurityTests` (`394-538`), `WompiTests` (`833-971`), and `TimezoneBogotaTests` (`2118-2219`) cover `P0-01`, `P0-02`, `P0-04`, and `P0-05`.

---

## 2. Logic Chain & Findings

### Review Summary
- **Integrity Violations**: None detected (no hardcoded test outputs, no dummy implementations, no fabricated logs).
- **Schema `0021`, `schemas.py`, `wompi.py`, `vistas_pagos.py`, `urls.py`, `settings.py`, `expirar_pedidos.py`**: All verified as structurally sound and aligned with `PROJECT.md`.
- **Blocking Test Defect**: Tracing `test_partial_cart_preserved` (`autenticacion/tests.py:235-245`) against `autenticacion/compras.py:128-138` shows a deterministic test failure:
  1. Line `239` calls `self.post_compra()` under `CHECKOUT_MODE='pending'` for `self.turista` with `payload(self.producto)`, creating an active `Venta` (`estado_pago='Pendiente'`, `vence_en = now + 30 min`, `huella_operacion = H`).
  2. Line `243` calls `self.post_compra()` under `override_settings(CHECKOUT_MODE='demo')` for the **same** `self.turista` with a new `clave_operacion` (`uuid4()`) and the **exact same** `items`, `novedades_turistas`, and `envio` (`huella_operacion = H`).
  3. In `procesar_compra`, the duplicate active pending check (`compras.py:128-138`) executes **before** `demo = settings.CHECKOUT_MODE == 'demo'` (`compras.py:167`), matches the active `Pendiente` order from line `239`, and raises `ValidationError` (HTTP `400`).
  4. Therefore, line `243` (`self.assertEqual(self.post_compra().status_code, 201)`) will fail (`400 != 201`) and line `244` (`self.assertFalse(Items.objects.filter(pk=selected.pk).exists())`) will also fail when `python manage.py test autenticacion --noinput` runs in CI/Docker.

### Findings

#### [Major] Finding 1: `test_partial_cart_preserved` will deterministically fail (`400 != 201`) against the duplicate pending order guard
- **What**: `test_partial_cart_preserved` calls `self.post_compra()` in `pending` mode and immediately calls `self.post_compra()` again in `demo` mode for the same user and identical payload without liberating/cancelling the active `Pendiente` order or using a distinct payload/user.
- **Where**: `autenticacion/tests.py:235-245` interacting with `autenticacion/compras.py:128-138`.
- **Why**: `procesar_compra` rejects a new `clave_operacion` with identical `huella` while an active `Pendiente` order exists (`vence_en__gt=ahora`), regardless of `CHECKOUT_MODE`. Because `django` is absent in the host sandbox, this regression was not caught locally and will break CI (`python manage.py test autenticacion --noinput`).
- **Suggestion**: In `test_partial_cart_preserved`, either cancel/liberate the pending `Venta` from line `239` (e.g., `liberar_pedido(Venta.objects.get().pk)`) before the `override_settings(CHECKOUT_MODE='demo')` step, or test `demo` mode with a separate buyer (`self.otro` with their own `Carrito`) / distinct quantity (`payload(self.producto, items=[...cantidad=2])` with `selected` updated accordingly).

#### [Minor] Finding 2: Theoretical lock-order inversion when `procesar_compra` auto-releases expired orders before acquiring new item locks
- **What**: Inside `@transaction.atomic` in `procesar_compra`, `liberar_pedido(v_pk)` (`autenticacion/compras.py:115-120`) locks `Productos`/`PaqueteTuristico` from expired orders before the loop (`compras.py:141-162`) locks `Productos`/`PaqueteTuristico` from `normalizados`.
- **Where**: `autenticacion/compras.py:115-120, 141-162`.
- **Why** (Adversarial Challenge): If user `U` has an expired `Pendiente` order for product `B` and concurrently checks out product `A` (`A < B`) at the exact moment user `V` checks out `[A, B]`, `U` holds lock `B` (via `liberar_pedido`) and requests `A`, while `V` holds `A` and requests `B`, creating a theoretical PostgreSQL deadlock risk (mitigated in practice by `lock_timeout=10000` and low collision probability). Also `vencidas` (`115-118`) omits `.order_by('pk')`.
- **Suggestion**: Consider ordering `vencidas` deterministically (`.order_by('pk')`) and optionally releasing expired orders in an independent short transaction or pre-sorting lock acquisition if mixed-cart concurrency is stressed. (Non-blocking for M3.)

#### [Minor] Finding 3: `EnvioCompraSerializer.apto` OpenAPI schema parity
- **What**: `EnvioCompraSerializer.apto` (`autenticacion/schemas.py:16`) sets `required=False, allow_blank=True, default=''` without `allow_null=True`, whereas `normalizar_envio` (`autenticacion/compras.py:44-45`) explicitly accepts `None` for `apto`.
- **Where**: `autenticacion/schemas.py:16`.
- **Why**: Minor discrepancy in OpenAPI schema documentation (`drf_spectacular`) if a client sends `"apto": null` (which `normalizar_envio` accepts).
- **Suggestion**: Add `allow_null=True` to `EnvioCompraSerializer.apto` if convenient. (Non-blocking.)

### Verified Claims
- `0021_venta_envio_campos.py` dependency (`0020_detalles_venta_fk_constraints_indices`) and 5 `envio_*` field definitions match `autenticacion/models.py:491-495` → verified via `view_file` → **PASS**
- `PaqueteTuristico.save` uses `timezone.localdate()` (`models.py:363`) → verified via `view_file` → **PASS**
- `autenticacion/compras.py` (`normalizar_envio`, `huella` with `envio`, auto-release `vence_en__lte=ahora`, `Fallido` rejection, duplicate active `Pendiente` rejection with `venta_id`, `limpiar_carrito_por_venta` only in `demo`, `(0/1, id)` product-before-package lock order matching PostgreSQL `NULLS LAST` in `liberar_pedido`) → verified via `view_file` → **PASS**
- `autenticacion/wompi.py` (`checkout_url` UTC `Z` conversion via `dt_timezone.utc`, `APPROVED` `limpiar_carrito_por_venta` + `order_by('pk')`, `VOIDED` stock restore ONLY for `Pendiente de Empaque`, `'Reembolsado'` for products vs `'Reembolso'` for packages, `ReservaFecha` deletion, idempotency via `EventoPago` checksum + `estado_pago` guard) → verified via `view_file` → **PASS**
- `PedidoPendienteActivoView` (`GET /api/venta/pendiente/`, `IsComprador`), `TIME_ZONE = 'America/Bogota'`, `expirar_pedidos.py` per-item exception isolation → verified via `view_file` → **PASS**
- `ast.parse` (72 files), `python3 scripts/versionamiento.py check` (`5.28.1`), `python3 -m unittest discover -s tests -v` (22 tests OK), `git rev-parse main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`) → verified via `run_command` → **PASS**
- `autenticacion/tests.py` (`test_partial_cart_preserved` lines 235-245) → verified via code trace → **FAIL** (will raise 400 instead of 201 on line 243)

### Unverified Items
- Live Django/PostgreSQL runtime execution (`python manage.py check`, `python manage.py makemigrations --check --dry-run`, `python manage.py migrate`, `python manage.py test autenticacion --noinput`) — not executed locally because `django` is not installed in the host sandbox (`ModuleNotFoundError: No module named 'django'`).

---

## 3. Caveats

1. **Host Sandbox Lacks Django**: Static analysis and `tests/test_versionamiento.py` ran locally, while Django runtime checks and `autenticacion/tests.py` execution require CI or a Docker container with project dependencies.
2. **Scope Separation**: Operational views/serializers/reports (`views.py`, `vistas_reportes.py`, `vistas_experiencias.py`, `vistas_recorridos.py`, `serializers.py`) and frontend (`pago.vue`) were only spot-checked for contract compatibility where relevant to Focus 1 (`P0-01`/`P0-02`/`P0-04`/`P0-05`), as dedicated reviews cover those areas.

---

## 4. Conclusion

**Verdict**: **REQUEST_CHANGES**

Schema `0021`, `schemas.py`, `compras.py`, `wompi.py`, `vistas_pagos.py`, `urls.py`, `settings.py`, and `expirar_pedidos.py` are well-implemented and satisfy `P0-01`, `P0-02`, `P0-04`, and `P0-05` with strong idempotency and lock discipline. However, **`autenticacion/tests.py:235-245` (`test_partial_cart_preserved`) contains a deterministic test logic bug** where the second `self.post_compra()` call (under `CHECKOUT_MODE='demo'`) will be rejected with HTTP `400` by `compras.py:128-138` (`pendiente_igual`) instead of returning `201`. Fix `test_partial_cart_preserved` (e.g., liberate/cancel the pending order before the `demo` sub-step or use a distinct user/payload) before approving M3.

---

## 5. Verification Method

1. Inspect `autenticacion/tests.py:235-245` after the fix to confirm the `demo` checkout sub-step does not collide with an active `Pendiente` order with identical `(usuario, huella)`.
2. Run in a Django + PostgreSQL environment (CI/Docker):
   ```bash
   python3 scripts/versionamiento.py check
   python3 -m unittest discover -s tests -v
   python3 manage.py check
   python3 manage.py makemigrations --check --dry-run
   python3 manage.py migrate --noinput
   python3 manage.py test autenticacion --noinput
   git rev-parse main  # must equal 8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7
   ```
3. **Invalidation conditions**:
   - `test_partial_cart_preserved` or any test in `SecurityTests`, `ConcurrencyTests`, `WompiTests`, `OperationalPaymentFilterTests`, or `TimezoneBogotaTests` fails.
   - `makemigrations --check --dry-run` detects unmigrated model changes.
   - `git rev-parse main` differs from `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`.
