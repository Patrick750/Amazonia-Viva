# Handoff Report — `reviewer_m3_i2_1` (`M3_checkout_wompi_tz` Iteration 2, Focus 1)

**Verdict**: **APPROVE**

---

## 1. Observation

### 1.1 Verification Commands Executed Directly
- **Versioning check** (`python3 scripts/versionamiento.py check`):
  - Output: `Versión consistente: 5.28.1` (exit `0`).
- **Repository unit tests** (`python3 -m unittest discover -s tests -v`):
  - Output: `Ran 22 tests in 5.984s` — `OK` (exit `0`).
- **Python AST parse across `amazoniaviva/` and `autenticacion/`**:
  - Command: `python3 -c "import ast, glob; files = sorted(glob.glob('amazoniaviva/**/*.py', recursive=True) + glob.glob('autenticacion/**/*.py', recursive=True)); [ast.parse(open(f, encoding='utf-8').read(), filename=f) for f in files]; print(f'AST OK: {len(files)} files')"`
  - Output: `AST OK: 72 files` (exit `0`).
- **Git integrity check**:
  - `git rev-parse --abbrev-ref HEAD`: `docs/mej-005-pagos`
  - `git rev-parse main`: `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (untouched).
  - `ls -1 autenticacion/migrations/` confirms `0021_venta_envio_campos.py` is the sole leaf migration after `0020_detalles_venta_fk_constraints_indices.py`.
- **Django runtime check & test attempt**:
  - `python3 manage.py check` -> `ModuleNotFoundError: No module named 'django'` / `ImportError: Couldn't import Django...`
  - `python3 manage.py makemigrations --check --dry-run` -> `ModuleNotFoundError: No module named 'django'`
  - `python3 manage.py test autenticacion --noinput` -> `ModuleNotFoundError: No module named 'django'`

### 1.2 Independent File-by-File Code & Test Inspections
1. **`autenticacion/tests.py:235-249`** (`SecurityTests.test_partial_cart_preserved`):
   ```python
   def test_partial_cart_preserved(self):
       carrito = Carrito.objects.create(usuario=self.turista, status=True)
       selected = Items.objects.create(carrito=carrito, producto=self.producto, precio=1)
       remaining = Items.objects.create(carrito=carrito, paquetes=self.paquete, precio=1)
       pending_resp = self.post_compra()
       self.assertEqual(pending_resp.status_code, 201)
       self.assertTrue(Items.objects.filter(pk=selected.pk).exists())
       self.assertTrue(Items.objects.filter(pk=remaining.pk).exists())
       self.assertEqual(self.client.post(f"/api/venta/{pending_resp.data['venta_id']}/cancelar/").status_code, 200)
       self.assertTrue(Items.objects.filter(pk=selected.pk).exists())
       self.assertTrue(Items.objects.filter(pk=remaining.pk).exists())
       with override_settings(CHECKOUT_MODE='demo'):
           self.assertEqual(self.post_compra().status_code, 201)
       self.assertFalse(Items.objects.filter(pk=selected.pk).exists())
       self.assertTrue(Items.objects.filter(pk=remaining.pk).exists())
   ```
2. **`autenticacion/tests.py` M3 Test Suites**:
   - `SecurityTests` (`398-543`): `test_product_purchase_requires_valid_shipping_and_persists_envio`, `test_tour_only_purchase_does_not_require_shipping`, `test_idempotency_conflict_on_changed_shipping_address`, `test_expired_pending_order_auto_released_on_retry_and_duplicate_active_blocked`, `test_expirar_pedidos_command_releases_only_expired_and_preserves_cart`. Cross-checked `envio` response keys in `autenticacion/views.py:2126-2131, 2321-2326` and `autenticacion/vistas_reportes.py:245-259, 348-362, 402-405, 470-473, 544-552` — exact key parity confirmed.
   - `WompiTests` (`830-975`): `test_missing_credentials_blocks_new_checkout_before_reserving`, `test_pending_checkout_preserves_cart_and_wompi_approval_clears_only_purchased_items`, `test_declined_wompi_webhook_preserves_cart_items`, `test_voided_paid_product_restores_stock_once_and_marks_reembolsado`, `test_voided_mixed_order_sets_reembolso_on_package_and_reembolsado_on_product`, `test_voided_does_not_double_restore_cancelled_or_delivered_product`, `test_checkout_url_expiration_always_utc_z_under_bogota_tz`.
   - `TimezoneBogotaTests` (`2122-2223`): `test_settings_timezone_is_america_bogota`, `test_bogota_night_boundary_across_package_checkout_and_cancel`, `test_late_month_utc_sale_grouped_in_october_bogota`.
3. **`autenticacion/schemas.py:12-17`**:
   - Line `16`: `apto = serializers.CharField(max_length=120, required=False, allow_blank=True, allow_null=True, default='')`
4. **`autenticacion/compras.py:113-139, 200-218`**:
   - Lines `115-119`: `vencidas = list(Venta.objects.filter(usuario=user, estado_pago='Pendiente', vence_en__lte=ahora).order_by('pk').values_list('pk', flat=True))`
   - Lines `129-139`: `pendiente_igual` guard (`usuario=user, estado_pago='Pendiente', huella_operacion=huella, vence_en__gt=ahora`) preserved intact.
   - Lines `105, 142-163, 205`: `normalizados` and `liberar_pedido` preserve `Usuario -> Venta -> Productos (asc) -> PaqueteTuristico (asc)` lock order (PostgreSQL `NULLS LAST` places `producto_id` non-null rows before `paquete_id` rows).
5. **`autenticacion/management/commands/expirar_pedidos.py:14`**:
   - Line `14`: `ids = list(Venta.objects.filter(estado_pago='Pendiente', vence_en__lte=timezone.now()).order_by('pk').values_list('pk', flat=True))`
6. **`autenticacion/models.py`, `autenticacion/migrations/0021_venta_envio_campos.py`, `autenticacion/wompi.py`, `autenticacion/vistas_pagos.py`, `autenticacion/urls.py`, `amazoniaviva/settings.py`**:
   - `models.py:491-495` matches `0021_venta_envio_campos.py:13-37` (`dependencies = [('autenticacion', '0020_detalles_venta_fk_constraints_indices')]`).
   - `wompi.py:44, 123-186` preserves UTC `Z` `expiration-time`, `sorted(owners)` locking, `limpiar_carrito_por_venta` on `APPROVED`, `VOIDED` stock restoration gated on `detalle.estado == 'Pendiente de Empaque'`, `'Reembolsado'` vs `'Reembolso'`, and `ReservaFecha` cleanup.
   - `vistas_pagos.py:27-75` and `urls.py:27-30` preserve `PedidoPendienteActivoView` (`venta/pendiente/`), `CancelarPedidoPendienteView` (`venta/<int:pk>/cancelar/`), `WompiWebhookView`, and `EstadoPedidoView`.
   - `settings.py:243, 253` defines `TIME_ZONE = 'America/Bogota'` and `USE_TZ = True`.

---

## 2. Logic Chain & Reviews

### Quality Review Summary
**Verdict**: **APPROVE**

1. **Resolution of `test_partial_cart_preserved` (`autenticacion/tests.py:235-249`)**:
   - Line `239`: `self.post_compra()` under `CHECKOUT_MODE='pending'` creates `Venta #1` (`estado_pago='Pendiente'`, `vence_en = now + 30m`, `huella = H`), decrements `self.producto.stock` (`3 -> 2`), and leaves both `selected` and `remaining` in `Items` (lines `241-242`).
   - Line `243`: `POST /api/venta/{venta_id}/cancelar/` routes to `CancelarPedidoPendienteView.post` (`vistas_pagos.py:64-75`), locks `Usuario` then `Venta`, verifies `estado_pago in ('Pendiente', 'Fallido')`, and calls `liberar_pedido(venta.pk)` (`compras.py:200-218`), which restores `self.producto.stock` (`2 -> 3`), sets `Detalles_Venta.estado = 'Cancelado'`, and sets `Venta` to `('Cancelado', 'Fallido')` without touching `Carrito`/`Items` (lines `244-245`).
   - Lines `246-247`: Under `override_settings(CHECKOUT_MODE='demo')`, `self.post_compra()` generates a new `clave_operacion` with identical `huella = H`. Because `Venta #1` now has `estado_pago='Fallido'`, `pendiente_igual` (`compras.py:129-134`) does **not** match it, while `pendiente_igual` remains 100% intact for active `Pendiente` orders (verified in `tests.py:492-495`). `procesar_compra` creates `Venta #2` (`estado_pago='Simulado'`, HTTP `201`), decrements stock (`3 -> 2`), and executes `limpiar_carrito_por_venta(venta)`, deleting `selected` and preserving `remaining` (lines `248-249`).
2. **Schema & Ordering Fixes (`schemas.py:16`, `compras.py:117`, `expirar_pedidos.py:14`)**:
   - `EnvioCompraSerializer.apto` (`allow_null=True`) now matches `normalizar_envio` (`compras.py:44-45`), which accepts `None` and normalizes it to `''` before computing `huella`.
   - Adding `.order_by('pk')` to `vencidas` (`compras.py:117`) and `expirar_pedidos.py:14` makes `Venta` row locking deterministic across expired orders without altering the `Usuario -> Venta -> Productos -> PaqueteTuristico` lock hierarchy.
3. **Zero Regressions & Integrity**:
   - No integrity violations (no hardcoded test outputs, no dummy logic, no fabricated test results).
   - No regressions in `models.py`, `0021_venta_envio_campos.py`, `wompi.py`, `vistas_pagos.py`, or `urls.py`.

### Adversarial Challenge Summary
**Overall risk assessment**: **LOW**

- **Challenge 1 — Null/blank/omitted `apto` hash & validation parity**:
  - *Assumption challenged*: Client sends `"apto": null`, `"apto": ""`, or omits `"apto"`.
  - *Result*: **PASS**. `EnvioCompraSerializer` accepts all three (`required=False, allow_blank=True, allow_null=True, default=''`), and `normalizar_envio` (`compras.py:43-45, 59`) normalizes all three to `''` prior to computing `huella` (`compras.py:111`), preventing false idempotency mismatches or `None` DB writes (`Venta.envio_apto` has `null=False, default=''`). Non-string types (`123`, `True`, `{}`) still raise `ValidationError` (400).
- **Challenge 2 — `CancelarPedidoPendienteView` idempotency & post-confirmation safety**:
  - *Assumption challenged*: Repeated `/cancelar/` calls or `/cancelar/` after `APPROVED`/`Revision`/`Reembolsado`.
  - *Result*: **PASS**. Repeated `/cancelar/` on `'Fallido'` enters `liberar_pedido` which exits immediately (`estado_pago != 'Pendiente'`, returning `False`) without double-restoring stock; any confirmed/post-confirmation state (`Pagado`, `Simulado`, `Revision`, `Reembolsado`) raises `ValidationError` (400) at `vistas_pagos.py:72-73`.
- **Challenge 3 — Cross-user lock inversion during expired order auto-release**:
  - *Assumption challenged*: User `U` holds an expired `Pendiente` order on product `B` while checking out product `A` (`A < B`) concurrently with user `V` checking out `[A, B]`.
  - *Result*: **LOW / Accepted**. `vencidas` is now deterministically ordered by `pk`, and `liberar_pedido` locks `Productos` before `PaqueteTuristico`. Only the pre-noted theoretical cross-item edge case (`liberar_pedido` before `normalizados` locks) remains, bounded by `lock_timeout=10000` in `DATABASES` and atomic retry safety.

---

## 3. Caveats

1. **Django Runtime Absent in Host Sandbox**: `python3 manage.py check`, `python3 manage.py makemigrations --check --dry-run`, and `python3 manage.py test autenticacion --noinput` could not execute in this sandbox (`ModuleNotFoundError: No module named 'django'`). Live runtime execution of `autenticacion/tests.py` (including `test_partial_cart_preserved`) must run in CI/Docker with Django + PostgreSQL.
2. **Scope Boundary**: Focus 1 covers Schema `0021`, `tests.py`, `schemas.py`, `compras.py`, `wompi.py`, `vistas_pagos.py`, `expirar_pedidos.py`, `models.py`, and `urls.py`; operational views and frontend `pago.vue` are covered by Focus 2 reviews (only `envio` contract parity was spot-checked here).

---

## 4. Conclusion

**Verdict**: **APPROVE**

`worker_m3_i2`'s edits cleanly resolve the `test_partial_cart_preserved` `400 != 201` defect (`autenticacion/tests.py:235-249`) using `POST /api/venta/{id}/cancelar/` without weakening `pendiente_igual`, align `EnvioCompraSerializer.apto` (`autenticacion/schemas.py:16`), make expired-order locking deterministic via `.order_by('pk')` (`autenticacion/compras.py:117`, `autenticacion/management/commands/expirar_pedidos.py:14`), and introduce zero regressions in `models.py`, `0021_venta_envio_campos.py`, `wompi.py`, `vistas_pagos.py`, or `urls.py`. Local static checks (`ast.parse` on 72 files, `versionamiento.py check`, `tests/` 22 unit tests) pass, and `main` remains untouched at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`.

---

## 5. Verification Method

1. Inspect:
   - `autenticacion/tests.py:235-249`
   - `autenticacion/schemas.py:16`
   - `autenticacion/compras.py:115-139`
   - `autenticacion/management/commands/expirar_pedidos.py:14`
2. Run in CI / Docker with Django + PostgreSQL:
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
   - Any test in `SecurityTests` (including `test_partial_cart_preserved`), `ConcurrencyTests`, `WompiTests`, `OperationalPaymentFilterTests`, or `TimezoneBogotaTests` fails under Django/PostgreSQL.
   - `makemigrations --check --dry-run` reports unmigrated model changes.
   - `git rev-parse main` differs from `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`.
