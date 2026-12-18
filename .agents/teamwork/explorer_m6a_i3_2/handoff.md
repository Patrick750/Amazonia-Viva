# Hard Handoff Report — `explorer_m6a_i3_2` (`M6a_p1_backend_ops` Iteration 3 Defensive Audit of `autenticacion/tests.py`)

- **Type**: Hard Handoff
- **Milestone**: `M6a_p1_backend_ops` (Iteration 3, Step a — Defensive Audit)
- **Timestamp (UTC)**: `2026-12-12T15:34:40Z`
- **Active Branch**: `docs/mej-005-pagos`
- **Protected Branch (`main`)**: `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (verified untouched)

---

## Executive Summary

A full line-by-line and AST-assisted defensive audit of all **22 test classes (194 test methods, lines 1–4172)** in `autenticacion/tests.py` against `autenticacion/models.py`, `autenticacion/migrations/0001..0023`, `autenticacion/throttles.py`, `amazoniaviva/settings.py`, `amazoniaviva/urls.py`, `autenticacion/urls.py`, all backend views/serializers/helpers, and `.github/workflows/deploy.yml` (`python-version: '3.12'`, PostgreSQL 16, `DEBUG='false'`) confirms:

1. **Exactly ONE deterministic CI test failure exists**: `EndpointValidationAndCarryForwardTests.test_credentials_throttle_trusted_proxy_ip_extraction` (`autenticacion/tests.py:4009-4010` vs `autenticacion/throttles.py:61`) uses `REMOTE_ADDR='203.0.113.5'` (`TEST-NET-3`), which has `is_private == True` (`is_global == False`) in Python 3.12+ `ipaddress`, causing `CredentialsThrottle.get_ident` to trust `HTTP_X_FORWARDED_FOR='1.2.3.4'` and return `'1.2.3.4'` instead of `'203.0.113.5'`.
2. **All other 193 test methods across all 22 classes pass static/semantic parity checks** for Python 3.12, Django 6.0.2, PostgreSQL 16, and `DEBUG=false` CI settings (`max_length`, `Decimal` precision, `CheckConstraint`/`UniqueConstraint`, `America/Bogota` timezone boundaries, `SECRET_KEY` security checks, `override_settings`, `patch(...)` scopes, `SimpleUploadedFile` magic bytes/OOXML, `APIClient` routing, and WhiteNoise static storage under `/admin/login/`).

---

## 1. Observation

### 1.1 Verbatim Command Verification
1. `git rev-parse main` → `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (exit `0`)
2. `git branch --show-current` → `docs/mej-005-pagos` (exit `0`)
3. `python3 scripts/versionamiento.py check` → `Versión consistente: 5.28.1` (exit `0`)
4. `python3 -m unittest discover -s tests -v` → `Ran 22 tests in 3.499s` / `OK` (exit `0`)
5. AST + `max_length` + migration audit across `autenticacion/migrations/0001..0023` and `autenticacion/tests.py`:
   - `All migrations AST OK`
   - `max_length check complete` (zero violations in `.objects.create` / `.objects.create_user` / `.objects.create_superuser`)
   - `TOTAL TEST METHODS: 194` across 22 classes (`19` `TestCase` subclasses, `3` `TransactionTestCase` subclasses: `ConcurrencyTests`, `SeedActividadesTests`, `SeedCategoriasProductosTests`).
6. `ipaddress` + `SECRET_KEY` probe (`python3 -c`):
   ```
   203.0.113.5      is_private=True  is_loopback=False is_global=False
   198.51.100.20    is_private=True  is_loopback=False is_global=False
   172.18.0.10      is_private=True  is_loopback=False is_global=False
   10.0.0.5         is_private=True  is_loopback=False is_global=False
   ::1              is_private=True  is_loopback=True  is_global=False
   2001:0db8::1     is_private=True  is_loopback=False is_global=False
   1.2.3.4          is_private=False is_loopback=False is_global=True
   8.8.8.8          is_private=False is_loopback=False is_global=True
   93.184.216.34    is_private=False is_loopback=False is_global=True
   SECRET_KEY len: 60 unique: 29 insecure_prefix: False
   ```

### 1.2 Audit Area 1 — IP Address Literals, `REMOTE_ADDR`, `HTTP_X_FORWARDED_FOR`, `ALLOWED_HOSTS`, URLs
- **Full IP scan across `**/*test*.py`**:
  - Only `autenticacion/tests.py` contains IP literals, exclusively inside `EndpointValidationAndCarryForwardTests.test_credentials_throttle_trusted_proxy_ip_extraction` (`autenticacion/tests.py:4001-4047`).
  - Line `4009-4010` (**DEFECT**):
    ```python
    4009: req_public = rf.post('/api/login/', REMOTE_ADDR='203.0.113.5', HTTP_X_FORWARDED_FOR='1.2.3.4')
    4010: self.assertEqual(throttle.get_ident(req_public), '203.0.113.5')
    ```
    Interacts with `autenticacion/throttles.py:61`:
    ```python
    61: if isinstance(xff, str) and xff and trusted_proxies > 0 and (remote_ip.is_private or remote_ip.is_loopback):
    ```
    In Python 3.12+, `203.0.113.0/24` has `is_private=True`, so `get_ident` returns `'1.2.3.4'` instead of `'203.0.113.5'`.
  - Lines `4006-4007`, `4012-4046`: `'198.51.100.20'` and `'2001:0db8::1'` appear only inside `HTTP_X_FORWARDED_FOR` (client hops) while `REMOTE_ADDR` is `'172.18.0.10'` or `'::1'` (trusted proxy hops). `throttles.py:61` evaluates `is_private`/`is_loopback` only on `remote_ip` (`REMOTE_ADDR`), never on `XFF` candidates, so all remaining 8 assertions (`req_trusted`, `req_bad_left`, `req_bad_right`, `req_ipv6`, `req_zero`, `req_neg`, `req_two_ok`, `req_two_bad`) pass.
- **`ALLOWED_HOSTS` & `HTTP_X_FORWARDED_PROTO`**:
  - Only `DeploySecuritySettingsTests` (`4161`) overrides `ALLOWED_HOSTS=['testserver', 'api.adsoproject.dev']` and tests `HTTP_X_FORWARDED_PROTO='https'` (`4170`), matching `APIClient`'s default `testserver` host and `settings.py:179` (`SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')`).
  - All other 21 classes use `DEBUG=True, SECURE_SSL_REDIRECT=False` and Django's test runner `testserver` host.
- **URL routes**:
  - Every `/api/...` and `/admin/login/` path in `tests.py` matches `amazoniaviva/urls.py:30-36` and `autenticacion/urls.py:27-116` (and `/api/pagos/webhook/` at line `411` explicitly asserts `404` for the removed unverified webhook route; `/api/verificar-credenciales/` at line `3159` explicitly asserts `404` for the removed mock route).

### 1.3 Audit Area 2 — Models, Constraints, `Decimal`, `max_length`, `timezone`, `SECRET_KEY`, `override_settings`, `patch`, `SimpleUploadedFile`, `Client`/`APIClient`
1. **`max_length` & `Decimal` precision**:
   - Every fixture and `.objects.create`/`.create_user` call across `tests.py` respects `models.py` `max_length` (e.g., `Turista.numero_identidad` `max_length=15`, `Productos.nombre` `max_length=40`, `Agencia.nombre_agencia` `max_length=50`, `Venta.envio_*` `max_length=30..255`).
   - `Decimal` calculations match model `max_digits`/`decimal_places` and backend rounding (`ROUND_HALF_UP` in `compras.py:166`, `operaciones_pedidos.py:66`; `8%` commission in `vistas_liquidacion.py:132-133`; `f"${ingresos_total:,.0f}"` in `views.py:1676,1828` on `200.50` -> `'$200'` and `100.25` -> `'$100'`).
2. **`CheckConstraint` & `UniqueConstraint` (Django 6.0 `condition=` syntax)**:
   - All `CheckConstraint` definitions in `models.py` and `migrations/0020_detalles_venta_fk_constraints_indices.py` use Django 6.0 `condition=` syntax (no removed `check=` kwargs).
   - `DataIntegrityAndReportsTests` (`1699-1910`) directly tests every `CheckConstraint`, `UniqueConstraint` (`Favoritos`, `ExperienciaCalificacion`), and `PROTECT` deletion constraint inside `with self.assertRaises(IntegrityError), transaction.atomic():` blocks (safe on PostgreSQL 16 where failed statements abort the subtransaction unless wrapped in `transaction.atomic()`).
   - `DetalleFeedbackHardeningTests` (`3641-3716`) no longer violates `exp_calificacion_unica_detalle` (`UniqueConstraint(fields=['detalle_venta'])`), using sequential `POST` updates and a scoped `patch.object(ExperienciaCalificacion.objects, 'select_for_update', ...)` for the legacy-duplicate cleanup path.
3. **Timezone (`America/Bogota`)**:
   - `settings.py:279-289`: `TIME_ZONE = 'America/Bogota'`, `RECORRIDOS_ZONA_HORARIA = 'America/Bogota'`, `USE_TZ = True`.
   - `TimezoneBogotaTests` (`2159-2254`), `RecorridosGpsTests` (`1453-1493`), `OperationalPaymentFilterTests` (`1918-2151`), `LiquidacionP006Tests` (`2440-2470`), and `EndpointValidationAndCarryForwardTests` (`3969-3998`, `4122-4150`) use `timezone.localdate()`, `timezone.localtime()`, `fecha_de_hoy()`, and `TruncDate`/`TruncMonth(..., tzinfo=bogota_tz)` consistently.
   - `sumar_dias_habiles(..., 5)` in `test_postventa_five_business_days_return_window` (`3978-3998`): `now - 1 day` is always within 5 business days (>= 6–7 calendar days), and `now - 10 days` is always past 5 business days (<= 7 calendar days) regardless of day of week.
4. **`SECRET_KEY` & `override_settings` & `DEBUG=false` CI environment (`.github/workflows/deploy.yml:44-48`)**:
   - CI runs with `SECRET_KEY` (64 chars), `DEBUG='false'`, `CHECKOUT_MODE='disabled'`, `ALLOW_WITHDRAWALS='false'`, `PAYMENT_PROVIDER='none'` (default), `EMAIL_BACKEND` overridden to `locmem` by Django's `setup_test_environment()`.
   - Every test class explicitly overrides `DEBUG`, `SECURE_SSL_REDIRECT`, and feature flags (`CHECKOUT_MODE`, `ALLOW_WITHDRAWALS`, `PAYMENT_PROVIDER`) as needed, and `DeploySecuritySettingsTests` (`4152-4171`) overrides `DEBUG=False` with `SECRET_KEY` of length 60 (29 unique chars, no `django-insecure-` prefix), passing all `checks.run_checks(tags=['security'], include_deployment_checks=True)` checks including `security.W009`.
   - **Static files check on `/admin/login/` (`4053`)**: `settings.py:130` configures `CompressedManifestStaticFilesStorage` and `deploy.yml` runs `manage.py test` without `collectstatic`; however, `EndpointValidationAndCarryForwardTests` sets `DEBUG=True`, and Django's `HashedFilesMixin._url` returns the unhashed URL immediately when `settings.DEBUG and not force`, avoiding `ValueError: Missing staticfiles manifest entry for 'admin/css/base.css'`.
5. **`patch(...)` targets & `Cloudinary` / `SimpleUploadedFile` / `APIClient`**:
   - Every `patch(...)` and `patch.object(...)` uses a `with` context manager (no leaked global patches) and targets valid module paths (`autenticacion.compras.Detalles_Venta.objects.create`, `autenticacion.wompi.consultar_transaccion`, `autenticacion.wompi.requests.get`, `autenticacion.vistas_recorridos.timezone.now`, `django.utils.timezone.now`, `cloudinary.uploader.upload_resource`, `cloudinary.uploader.destroy`, `ExperienciaCalificacion.objects.select_for_update`, `autenticacion.vistas_experiencias.requests.Session.get`).
   - `ImagenesPerfilTests` (`1601-1603`) and `UploadZipAndExcelValidationTests` (`3723-3726`) restore `cloudinary.config()` via `self.addCleanup(...)` and set `cloud_name='nube-de-prueba'` (`secure=True` in `UploadZipAndExcelValidationTests`, ensuring `https://res.cloudinary.com/...` passes `_url_evidencia_permitida` in `vistas_experiencias.py:33-41`).
   - All `SimpleUploadedFile` payloads match `uploads.py` (`_png_bytes()` magic bytes + Pillow `verify()`, SVG/PDF rejection, `20*1024*1024+1` boundary, 21-file cap, OOXML ZIP checks, and `ET.ParseError` on `xl/workbook.xml = b'<broken'`).
6. **PostgreSQL 16 & `TransactionTestCase` semantics**:
   - `ConcurrencyTests` (`563-649`) closes thread DB connections via `close_old_connections()` in `finally:` and uses `@skipUnlessDBFeature('has_select_for_update')`.
   - `SeedActividadesTests` (`1200-1234`) and `SeedCategoriasProductosTests` (`3570-3600`) use `TransactionTestCase` with `reset_sequences = True` and verify `sequence_reset_sql` advances sequences past explicit IDs on PostgreSQL.

---

## 2. Logic Chain

1. Observation 1.2 confirms every test method in `autenticacion/tests.py` except `autenticacion/tests.py:4009-4010` aligns with `models.py`, `migrations/0001..0023`, `settings.py`, `urls.py`, backend views/serializers, Django 6.0.2 `HashedFilesMixin`, PostgreSQL 16 transaction/sequence semantics, and CI's `DEBUG='false'` environment.
2. Observation 1.1(6) & 1.2 confirms `autenticacion/tests.py:4009-4010` (`REMOTE_ADDR='203.0.113.5'`) fails deterministically in Python 3.12+ because `ipaddress.ip_address('203.0.113.5').is_private` is `True`, causing `CredentialsThrottle.get_ident` (`autenticacion/throttles.py:61`) to extract `'1.2.3.4'` from `HTTP_X_FORWARDED_FOR`.
3. Therefore, fixing `autenticacion/tests.py:4009-4010` (using a genuinely globally-routable IP such as `'8.8.8.8'` and `'::ffff:8.8.8.8'`, and optionally narrowing `autenticacion/throttles.py:61` via an explicit `_is_trusted_proxy_ip` network helper covering RFC 1918 / loopback / link-local / ULA instead of `is_private`) resolves the sole remaining deterministic CI failure in `autenticacion/tests.py`.

---

## 3. Caveats

- **Django / DRF / OpenPyXL / PostgreSQL Absent in Host Sandbox**: `/usr/bin/python3` here lacks `django`, `rest_framework`, and `openpyxl`, and PostgreSQL 16 is not running in this sandbox. All Django/PostgreSQL runtime conclusions rely on static/AST inspection of `tests.py`, `models.py`, `migrations/0001..0023`, backend modules, and verified Python 3.14 / `ipaddress` / `SECRET_KEY` / `tests/` execution; live execution in CI / Docker (`M7_validation_certification`) remains mandatory.

---

## 4. Conclusion

1. **No other latent Python 3.12 / Django 6.0.2 / PostgreSQL 16 / `DEBUG=false` failures were found** across the other 193 test methods of `autenticacion/tests.py`.
2. **Actionable fix for Iteration 3 worker**:
   - In `autenticacion/tests.py:4009-4010`: replace `REMOTE_ADDR='203.0.113.5'` with a global IP (e.g., `'8.8.8.8'`, plus `'::ffff:8.8.8.8'` -> `'8.8.8.8'`).
   - Recommended defense in depth in `autenticacion/throttles.py`: replace `remote_ip.is_private or remote_ip.is_loopback` with an explicit `_is_trusted_proxy_ip(remote_ip)` check over private/proxy CIDRs (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `127.0.0.0/8`, `169.254.0.0/16`, `::1/128`, `fc00::/7`, `fe80::/10`), and assert in `tests.py` that RFC 5737 `'203.0.113.5'` is NOT treated as a trusted proxy either.
3. **Git state verified intact**: `main` == `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`, current branch == `docs/mej-005-pagos`.

---

## 5. Verification Method

1. **Local checks (host)**:
   ```bash
   git rev-parse main                                  # expect: 8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7
   git branch --show-current                           # expect: docs/mej-005-pagos
   python3 scripts/versionamiento.py check             # expect: Versión consistente: 5.28.1
   python3 -m unittest discover -s tests -v            # expect: Ran 22 tests ... OK
   python3 -c "import ipaddress; ip=ipaddress.ip_address('8.8.8.8'); assert not ip.is_private and not ip.is_loopback and ip.is_global"
   ```
2. **CI / Docker runtime checks (Python 3.12 + PostgreSQL 16 + `DEBUG=false`)**:
   ```bash
   python manage.py check
   python manage.py makemigrations --check --dry-run
   python manage.py test autenticacion --noinput
   DEBUG=false python manage.py check --deploy --tag security --fail-level WARNING
   ```
3. **Invalidation Conditions**:
   - Any failure in `python manage.py test autenticacion --noinput` in CI.
   - `git rev-parse main` != `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`.
