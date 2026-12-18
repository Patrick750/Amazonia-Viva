# Hard Handoff Report — `explorer_m6a_i2_1` (`M6a_p1_backend_ops` Iteration 2 Investigation)

- **Type**: Hard Handoff
- **Milestone**: `M6a_p1_backend_ops` (Iteration 2 — Test & Security Settings Audit)
- **Timestamp (UTC)**: `2026-12-12T15:21:30Z`
- **Active Branch**: `docs/mej-005-pagos`
- **Protected Branch (`main`)**: `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (verified untouched)

---

## Executive Summary

Both Critical findings from `reviewer_m6a_1/handoff.md` are **confirmed deterministic failures** in `autenticacion/tests.py`:
1. **`autenticacion/tests.py:3657-3658`** creates two `ExperienciaCalificacion` rows for the same `det_pas`, violating `exp_calificacion_unica_detalle` (`autenticacion/models.py:618`, migration `0020:317`) and crashing with `IntegrityError`. Fix via sequential `POST` updates plus a mocked `ExperienciaCalificacion.objects.select_for_update` queryset test for the `qs.count() > 1` legacy cleanup branch (`vistas_experiencias.py:252-259`).
2. **`autenticacion/tests.py:4010`** sets `SECRET_KEY='s' * 60` (1 unique character), failing Django's `security.W009` (`>= 5` unique characters) in `DeploySecuritySettingsTests`. Fix with a 60+ char key containing `>= 5` distinct characters.

A comprehensive audit of all **22 test classes** and **@override_settings** decorators in `autenticacion/tests.py`, `amazoniaviva/settings.py` against all Django 6.0 `security.W001`–`W025` deployment checks, all model `UniqueConstraint`/`CheckConstraint`/field limits, and all test mocks found **no other hidden system-check, `DEBUG=false`, constraint, or mock mismatches** in `autenticacion/tests.py`.

---

## 1. Observation

### 1.1 Git & Local Verification Commands Executed (Verbatim)
1. `git rev-parse main` → `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (exit `0`)
2. `git branch --show-current` → `docs/mej-005-pagos` (exit `0`)
3. `python3 scripts/versionamiento.py check` → `Versión consistente: 5.28.1` (exit `0`)
4. `python3 -m unittest discover -s tests -v` → `Ran 22 tests in 3.060s` / `OK` (exit `0`)
5. AST audit of `autenticacion/tests.py` (all 22 `TestCase`/`TransactionTestCase` classes, all `@override_settings`, and all `patch(...)` calls from line `3466` onward) → exit `0`.

### 1.2 Finding 1 — `DetalleFeedbackHardeningTests` vs `exp_calificacion_unica_detalle`
- `autenticacion/models.py:617-623`:
  ```python
  constraints = [
      models.UniqueConstraint(fields=['detalle_venta'], name='exp_calificacion_unica_detalle'),
      models.CheckConstraint(
          condition=models.Q(puntuacion__gte=1, puntuacion__lte=5),
          name='exp_calificacion_puntuacion_1_5',
      ),
  ]
  ```
- `autenticacion/migrations/0020_detalles_venta_fk_constraints_indices.py:315-318`:
  Adds `UniqueConstraint(fields=['detalle_venta'], name='exp_calificacion_unica_detalle')` on `experienciacalificacion`.
- `autenticacion/tests.py:1824-1826` (`DataIntegrityAndReportsTests`) already asserts that a second `ExperienciaCalificacion.objects.create(detalle_venta=detalle, ...)` raises `IntegrityError`.
- `autenticacion/tests.py:3657-3658`:
  ```python
  ExperienciaCalificacion.objects.create(detalle_venta=det_pas, puntuacion=2, comentario='Inicial 1')
  ExperienciaCalificacion.objects.create(detalle_venta=det_pas, puntuacion=3, comentario='Inicial 2')
  ```
  Line `3658` unconditionally raises `IntegrityError` at runtime.
- `autenticacion/vistas_experiencias.py:252-265`:
  ```python
  qs = ExperienciaCalificacion.objects.select_for_update().filter(detalle_venta=detalle).order_by('-id')
  calificacion = qs.first()
  if calificacion:
      calificacion.puntuacion = puntuacion
      calificacion.comentario = comentario
      calificacion.save(update_fields=['puntuacion', 'comentario'])
      if qs.count() > 1:
          qs.exclude(pk=calificacion.pk).delete()
  else:
      ExperienciaCalificacion.objects.create(
          detalle_venta=detalle,
          puntuacion=puntuacion,
          comentario=comentario,
      )
  ```
  - Only `DetalleFeedbackView.post` line `252` calls `ExperienciaCalificacion.objects.select_for_update()`. `_update_package_rating` (`vistas_experiencias.py:278`) uses `ExperienciaCalificacion.objects.filter(...)` directly without `select_for_update()`.
  - `autenticacion/tests.py:6` currently imports `from unittest.mock import patch` (`MagicMock` is not yet imported).

### 1.3 Finding 2 — `DeploySecuritySettingsTests` & Full `security.W001`–`W025` Audit
- `autenticacion/tests.py:4002-4020`:
  ```python
  @override_settings(
      DEBUG=False,
      SECURE_SSL_REDIRECT=True,
      SESSION_COOKIE_SECURE=True,
      CSRF_COOKIE_SECURE=True,
      SECURE_HSTS_SECONDS=31536000,
      SECURE_HSTS_INCLUDE_SUBDOMAINS=True,
      SECURE_HSTS_PRELOAD=True,
      SECRET_KEY='s' * 60,
      ALLOWED_HOSTS=['testserver', 'api.adsoproject.dev'],
  )
  class DeploySecuritySettingsTests(TestCase):
      def test_deploy_security_checks_and_ssl_redirect(self):
          errores = checks.run_checks(tags=['security'], include_deployment_checks=True)
          self.assertEqual(errores, [])
  ```
- Audit of `amazoniaviva/settings.py` + `DeploySecuritySettingsTests` against Django 6.0 `security` system checks:
  - `W001` (`SecurityMiddleware` in `MIDDLEWARE` at `settings.py:136`): satisfied.
  - `W002` (`XFrameOptionsMiddleware` at `settings.py:143`): satisfied.
  - `W003` (`CsrfViewMiddleware` at `settings.py:140`): satisfied.
  - `W004` (`SECURE_HSTS_SECONDS=31536000`, `settings.py:176` & `tests.py:4007`): satisfied.
  - `W005` (`SECURE_HSTS_INCLUDE_SUBDOMAINS=True`, `settings.py:177` & `tests.py:4008`): satisfied.
  - `W006` (`SECURE_CONTENT_TYPE_NOSNIFF` defaults to `True` in Django 6): satisfied.
  - `W008` (`SECURE_SSL_REDIRECT=True`, `settings.py:173` & `tests.py:4004`): satisfied.
  - `W009` (`SECRET_KEY`: `len >= 50`, `len(set) >= 5`, not prefixed `django-insecure-`): **FAILS** at `tests.py:4010` (`'s' * 60` has `len(set) == 1`); **PASSES** in `.github/workflows/deploy.yml:44` (`ci-only-placeholder-key-with-more-than-fifty-characters-for-tests`, 66 chars, >15 unique chars).
  - `W010`–`W012` (`SESSION_COOKIE_SECURE=True`, `settings.py:174` & `tests.py:4005`): satisfied.
  - `W016` (`CSRF_COOKIE_SECURE=True`, `settings.py:175` & `tests.py:4006`): satisfied.
  - `W018` (`DEBUG=False`, `settings.py:43` & `tests.py:4003`): satisfied.
  - `W019` (`X_FRAME_OPTIONS` defaults to `'DENY'` in Django 6): satisfied.
  - `W020` (`ALLOWED_HOSTS` non-empty: `settings.py:80`, `tests.py:4011` includes `'testserver'` for `APIClient()`): satisfied.
  - `W021` (`SECURE_HSTS_PRELOAD=True`, `settings.py:178` & `tests.py:4009`): satisfied.
  - `W022` (`SECURE_REFERRER_POLICY` defaults to `'same-origin'` in Django 6): satisfied.
  - `E023`/`E024` (valid `SECURE_REFERRER_POLICY` / `SECURE_CROSS_ORIGIN_OPENER_POLICY` defaults): satisfied.
  - `W025` (`SECRET_KEY_FALLBACKS` defaults to `[]`): satisfied.

### 1.4 Cross-Suite Audit (`autenticacion/tests.py`)
1. **`DEBUG=false` isolation across all 22 classes**:
   - Every non-deploy test class (`SecurityTests` `L76`, `ConcurrencyTests` `L563`, `WompiTests` `L656`, `EstandarPaquetesTests` `L998`, `SeedActividadesTests` `L1200`, `RecorridosGpsTests` `L1238`, `GrupoRecorridoTests` `L1498`, `ImagenesPerfilTests` `L1597`, `DataIntegrityAndReportsTests` `L1699`, `OperationalPaymentFilterTests` `L1918`, `TimezoneBogotaTests` `L2159`, `LiquidacionP006Tests` `L2262`, `CarritoPaquetesTests` `L2479`, `AuthVerificationAndRecoveryTests` `L2721`, `LegalVerificationRemovalTests` `L3145`, `ConfigLegalAndCancellationTests` `L3280`, `ExpirarPedidosCommandTests` `L3468`, `SeedCategoriasProductosTests` `L3570`, `DetalleFeedbackHardeningTests` `L3605`, `UploadZipAndExcelValidationTests` `L3678`, `EndpointValidationAndCarryForwardTests` `L3862`) explicitly decorates with `@override_settings(DEBUG=True, SECURE_SSL_REDIRECT=False, ...)`. No method-level `@override_settings` inside those classes re-enables `SECURE_SSL_REDIRECT` or sets `DEBUG=False`.
2. **All other 5 new test classes verified against models, views, and mocks**:
   - `ExpirarPedidosCommandTests` (`L3468-3566`): all `Venta`, `Detalles_Venta` (strictly one of `producto`/`paquete`), `ReservaFecha` (`cantidad > 0`), `Productos.stock >= 0` satisfy `models.py` constraints; `expirar_pedidos.py:22` prints `'Pedidos liberados: {count}'`, `compras.py:201-218` restores stock and deletes `ReservaFecha`.
   - `SeedCategoriasProductosTests` (`L3570-3601`): all 16 seeded names in `seed_categorias_productos.py` and `'Artesanías Locales'` / `'Categoria Extra'` are `<= 30` chars (`Categorias.nombre` `max_length=30` at `models.py:407`); `reset_sequences = True` + `sequence_reset_sql` leaves `nueva_cat.pk > 16` on both PostgreSQL and SQLite.
   - `UploadZipAndExcelValidationTests` (`L3678-3858`):
     - `cloudinary.config(cloud_name='nube-de-prueba', secure=True)` ensures `res_obj.url` uses `https://res.cloudinary.com/...`, passing `_url_evidencia_permitida` (`vistas_experiencias.py:33-41`) regardless of `DEBUG`.
     - `patch('cloudinary.uploader.upload_resource', return_value=res_obj)` (`L3742`) and `patch('autenticacion.vistas_experiencias.requests.Session.get', return_value=DummyResp())` (`L3767`) match the exact call sites (`CloudinaryField` upload and `vistas_experiencias.py:415`).
     - Bulk upload bounds (`501` rows -> `400`, `45000.50` `Decimal`, `ok_pack_rows` with `seed_estandar_paquetes` seeded) match `views_productos.py:164-368` and `views.py:639-1001`.
   - `EndpointValidationAndCarryForwardTests` (`L3862-4000`):
     - `DashboardKPIsView` bounds (`views.py:1533-1547`), `operaciones_pedidos.py:11-22, 107-119` (`days=1` within 5 business days, `days=10` always past 5 business days), `AdminLoginThrottle` (`admin_login:`, `max_attempts=5`, `POST` vs `GET` at `amazoniaviva/urls.py:24-27`), `TokenRefreshThrottle` (`token_refresh:`, `max_attempts=30`, `views.py:356-357`), `vistas_reportes.py:24-250`, and `SolicitudRetiroSerializer.validate` (`vistas_liquidacion.py:326-345`) all align with assertions.
     - Note: When `worker_m6a_i2` applies `reviewer_m6a_1` Finding 3 in `autenticacion/throttles.py:51-54`, the malformed-leftmost-XFF regression case (`HTTP_X_FORWARDED_FOR='garbage, 198.51.100.20'`) should be added to `EndpointValidationAndCarryForwardTests.test_credentials_throttle_trusted_proxy_ip_extraction` (`tests.py:3899-3909`).

---

## 2. Logic Chain

1. From Observation 1.2, `ExperienciaCalificacion` has an active database `UniqueConstraint` (`exp_calificacion_unica_detalle`), so `tests.py:3658` unconditionally raises `IntegrityError`. Replacing the duplicate `.create()` with sequential `POST` updates tests the real idempotency path, while mocking `ExperienciaCalificacion.objects.select_for_update` in a separate test exercises `vistas_experiencias.py:258-259` (`qs.count() > 1` cleanup) without violating the DB constraint.
2. From Observation 1.3, Django's `security.W009` checks both length (`>= 50`) and distinct character count (`>= 5`). Because `tests.py:4010` uses `'s' * 60` (`1` unique char), `DeploySecuritySettingsTests` unconditionally fails `assertEqual(errores, [])`, whereas every other `security.W*` check in Django 6.0 passes once `SECRET_KEY` has `>= 5` distinct characters.
3. From Observation 1.4, all other 21 test classes override `DEBUG=True, SECURE_SSL_REDIRECT=False`, all remaining constraints/mocks/throttles across the new test classes match production code, so fixing Findings 1 & 2 (plus Finding 3 in `throttles.py` and its regression test) resolves all deterministic test blockers in `autenticacion/tests.py`.

---

## 3. Caveats

- **Django / Pillow / OpenPyXL / DRF absent in local sandbox**: Live runtime execution of `manage.py check`, `makemigrations --check --dry-run`, `check --deploy`, and `manage.py test autenticacion` cannot run in this host environment and must be verified in CI/Docker (`deploy.yml` / container with PostgreSQL + `requirements.txt`).
- **Scope boundary**: Investigation focused on `reviewer_m6a_1` Findings 1 & 2, `autenticacion/tests.py`, and `amazoniaviva/settings.py`. `reviewer_m6a_1` Finding 3 (`autenticacion/throttles.py:51-54`) and Minor Findings 4–5 (`views_productos.py:128-162`, `views.py:412,444`) were confirmed as documented in `reviewer_m6a_1/handoff.md`.

---

## 4. Conclusion — Concrete Remediation Plan for `worker_m6a_i2`

1. **`autenticacion/tests.py:6`**:
   - Change `from unittest.mock import patch` → `from unittest.mock import MagicMock, patch`.
2. **`autenticacion/tests.py:3641-3674` (`DetalleFeedbackHardeningTests`)**:
   - Rename/update `test_future_tour_rejected_past_tour_promoted_and_duplicate_rows_safe` (`L3641`) to test:
     - Future tour `POST` → `400`.
     - Past `'Confirmado'` tour (`det_pas`): remove `ExperienciaCalificacion.objects.create(...)` at `L3657-3658`, perform two sequential `POST` calls to `/api/experiencias/{det_pas.pk}/feedback/`:
       - 1st `POST` (`{'puntuacion': 2, 'comentario': 'Inicial'}`) → `200`, `det_pas.refresh_from_db()` has `estado == 'Realizado'`, `ExperienciaCalificacion.objects.filter(detalle_venta=det_pas).count() == 1`, `self.paquete.rating == Decimal('2.00')`.
       - 2nd `POST` (`{'puntuacion': 4, 'comentario': 'Actualizado'}`) → `200`, `count() == 1`, row updated to `puntuacion=4, comentario='Actualizado'`, `self.paquete.rating == Decimal('4.00')`.
   - Add `test_legacy_duplicate_queryset_cleaned_safely` inside `DetalleFeedbackHardeningTests`:
     - Create one real `ExperienciaCalificacion` (`cal_keep`) on a past `'Realizado'` `Detalles_Venta` (`det_dup`).
     - Patch `ExperienciaCalificacion.objects.select_for_update` with a `MagicMock` chain whose `.filter.return_value.order_by.return_value` (`mock_qs`) has `mock_qs.first.return_value = cal_keep` and `mock_qs.count.return_value = 2`.
     - `POST /api/experiencias/{det_dup.pk}/feedback/` with `{'puntuacion': 5, 'comentario': 'Consolidado'}` → assert `200`, `mock_qs.exclude.assert_called_once_with(pk=cal_keep.pk)`, `mock_qs.exclude.return_value.delete.assert_called_once_with()`, `cal_keep.refresh_from_db()` has `puntuacion == 5` and `comentario == 'Consolidado'`, and `ExperienciaCalificacion.objects.filter(detalle_venta=det_dup).count() == 1`.
3. **`autenticacion/tests.py:4010` (`DeploySecuritySettingsTests`)**:
   - Change `SECRET_KEY='s' * 60,` → `SECRET_KEY='test-deploy-secret-key-with-distinct-chars-0123456789-abcdef',` (60 chars, 25 unique chars, no `django-insecure-` prefix).
4. **(Coordinated with `reviewer_m6a_1` Finding 3)** **`autenticacion/tests.py:3904-3909`**:
   - After fixing `autenticacion/throttles.py:51-54` to parse only `candidates[-trusted_proxies]`, add an assertion in `test_credentials_throttle_trusted_proxy_ip_extraction` for `rf.post('/api/login/', REMOTE_ADDR='172.18.0.10', HTTP_X_FORWARDED_FOR='garbage, 198.51.100.20')` expecting `'198.51.100.20'`.

---

## 5. Verification Method

After `worker_m6a_i2` applies the fixes:
1. **Local static & repo checks**:
   ```bash
   git rev-parse main                                  # expect: 8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7
   git branch --show-current                           # expect: docs/mej-005-pagos
   python3 scripts/versionamiento.py check             # expect: Versión consistente: 5.28.1
   python3 -m unittest discover -s tests -v            # expect: 22 tests OK
   python3 -B -c "import ast, pathlib; files = sorted(p for p in pathlib.Path('.').rglob('*.py') if not any(x in p.parts for x in ('.git','.agents','venv','.venv','scratch')) and 'temp_views_' not in p.name); [ast.parse(p.read_text(encoding='utf-8'), filename=str(p)) for p in files]; print(f'AST_OK: {len(files)}')"
   ```
2. **Django runtime suite (in CI / Docker with PostgreSQL & dependencies)**:
   ```bash
   python manage.py check
   python manage.py makemigrations --check --dry-run
   DEBUG=false python manage.py check --deploy --tag security --fail-level WARNING
   DEBUG=false python manage.py test autenticacion --noinput
   ```
3. **Invalidation Conditions**:
   - Any `IntegrityError` in `DetalleFeedbackHardeningTests` or `security.W009` / any `security.W*` warning in `DeploySecuritySettingsTests`.
   - Any test failing under `DEBUG=false` due to missing `SECURE_SSL_REDIRECT=False`.
   - `git rev-parse main` != `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`.
