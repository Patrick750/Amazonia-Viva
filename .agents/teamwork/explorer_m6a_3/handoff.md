# Handoff Report — `explorer_m6a_3` (`M6a_p1_backend_ops` Wave 3 Step a: Tests, `DEBUG=false` Compatibility, Docs & Versioning)

- **Type**: Hard Handoff
- **Milestone**: `M6a_p1_backend_ops` (Scope 3 of 3)
- **Active Branch**: `docs/mej-005-pagos`
- **Protected Branch (`main`)**: `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (untouched)
- **Repository Mutated**: No (read-only exploration; only `.agents/teamwork/explorer_m6a_3/*` written)

**Core Summary**: Three HTTP test classes in `autenticacion/tests.py` (`46` tests) omit `@override_settings(DEBUG=True, SECURE_SSL_REDIRECT=False)` and fail with `301` under `DEBUG=false`, while lines `1444` and `1477` reference removed `timezone.UTC` instead of `dt_timezone.utc`. Additionally, `ImagenesPerfilTests.imagen()` (`b'x'*100`) will break once `P1-03` magic-byte validation is added unless updated to real PNG bytes, `expirar_pedidos` and several hardened/carry-forward endpoints lack tests, `.env.example` lacks `POSTGRES_*`/`BACKUP_*`/`RECORRIDOS_*`, and `README.md`/`documentacion/` contain stale Render/Neon/`VOIDED` notes and lack consolidated VPS/Wompi/backup-restore runbooks.

---

## 1. Observation

### 1.1 `DEBUG=false` & `check --deploy` Compatibility (`amazoniaviva/settings.py` & `autenticacion/tests.py`)
1. **Unprotected test classes in `autenticacion/tests.py`**:
   - `SeedActividadesTests` (`autenticacion/tests.py:1188`): `TransactionTestCase` without `@override_settings` (2 command/ORM tests; no HTTP calls).
   - `RecorridosGpsTests` (`autenticacion/tests.py:1224`): `TestCase` without `@override_settings` (**27 HTTP tests** via `APIClient()`).
   - `GrupoRecorridoTests` (`autenticacion/tests.py:1482`): `TestCase` without `@override_settings` (**10 HTTP tests** via `APIClient()`).
   - `ImagenesPerfilTests` (`autenticacion/tests.py:1579`): `TestCase` without `@override_settings` (**9 HTTP tests** via `APIClient()`).
   - Total HTTP tests failing under `DEBUG=false`: `27 + 10 + 9 = 46` tests because `amazoniaviva/settings.py:159` sets `SECURE_SSL_REDIRECT = not DEBUG` (`True` when `DEBUG=false`), causing `SecurityMiddleware` (`settings.py:136`) to return `301 Moved Permanently` on HTTP `APIClient` requests.
2. **Removed Django attribute `timezone.UTC` in `autenticacion/tests.py`**:
   - `autenticacion/tests.py:2` imports `from datetime import date, timedelta, timezone as dt_timezone`.
   - `autenticacion/tests.py:1444`: `ahora = timezone.datetime(hoy_utc.year, hoy_utc.month, hoy_utc.day, 3, 0, tzinfo=timezone.UTC)`
   - `autenticacion/tests.py:1477`: `with patch('autenticacion.vistas_recorridos.timezone.now', return_value=timezone.datetime(2026, 10, 29, 3, 0, tzinfo=timezone.UTC)):`
   - `requirements.txt:9` pins `Django==6.0.2` (where `django.utils.timezone.UTC` is not provided, whereas `dt_timezone.utc` is used at `autenticacion/tests.py:2148, 2199, 2423`).
3. **Settings inspection (`amazoniaviva/settings.py`)**:
   - `settings.py:42-45`: `SECRET_KEY` requires `>= 50` chars when `not DEBUG`.
   - `settings.py:47-50`: `FRONTEND_URL` defaults to `'http://localhost:5173' if DEBUG else 'https://amazoniaviva.adsoproject.dev'`.
   - `settings.py:80`: `ALLOWED_HOSTS` defaults to `'localhost,127.0.0.1,api.adsoproject.dev'`. (Django's `DiscoverRunner.setup_test_environment()` appends `'testserver'` during tests; `amazoniaviva/Dockerfile:29` and `docker-compose.yml:55` extract the first non-wildcard host from `ALLOWED_HOSTS` for the `/admin/login/` healthcheck.)
   - `settings.py:121-132`: `STORAGES['staticfiles']['BACKEND'] = 'whitenoise.storage.CompressedManifestStaticFilesStorage'`. Works under `DEBUG=False` as long as tests do not render Django static templates before `collectstatic` (currently no test hits `/admin/`).
   - `settings.py:149-158`: `CORS_ALLOWED_ORIGINS` and `CSRF_TRUSTED_ORIGINS` fallback defaults unconditionally include `http://localhost`, `http://127.0.0.1`, `http://localhost:5173`, `http://localhost:4173`, `http://localhost:8000` even when `DEBUG=False` (unlike `FRONTEND_URL` at line 49).
   - `settings.py:159-165`: `SECURE_SSL_REDIRECT = not DEBUG`, `SESSION_COOKIE_SECURE = not DEBUG`, `CSRF_COOKIE_SECURE = not DEBUG`, `SECURE_HSTS_SECONDS = 31536000 if not DEBUG else 0`, `SECURE_HSTS_INCLUDE_SUBDOMAINS = not DEBUG`, `SECURE_HSTS_PRELOAD = not DEBUG`, `SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')`.

### 1.2 Test Coverage Gaps & M2–M5 Carry-Forward Hardening
1. **Existing test break risk under `P1-03`**:
   - `autenticacion/tests.py:1595-1596`: `ImagenesPerfilTests.imagen()` creates `SimpleUploadedFile('foto.png', b'x' * tamano, content_type=tipo)`. Adding magic-byte/Pillow validation in `PerfilFotoView` (`autenticacion/views.py:1776-1787`) will break 6 existing `ImagenesPerfilTests` methods unless `imagen()` generates real PNG bytes for valid image tests while keeping raw invalid bytes for rejection tests.
2. **`expirar_pedidos` management command (`autenticacion/management/commands/expirar_pedidos.py:10-23`)**:
   - Selects `Venta.objects.filter(estado_pago='Pendiente', vence_en__lte=timezone.now()).order_by('pk').values_list('pk', flat=True)` and calls `liberar_pedido(pk)` (`autenticacion/compras.py:201-218`). Zero tests exist in `autenticacion/tests.py`.
3. **`DetalleFeedbackView` (`autenticacion/vistas_experiencias.py:144-224`)**:
   - Currently `permission_classes = [IsTurista]` (line `146`) — blocks `Agencia` buyers from rating products (`P1-02`).
   - `autenticacion/tests.py:2089-2090` only tests `404` for unpaid `det_paq_legacy`; no tests cover happy-path `GET`/`POST`, `Agencia` buyer access, product ratings, `puntuacion` invalid values (`bool`, `0`, `6`, `'5'`), cancelled/returned detail rejection, or idempotent update (`ExperienciaCalificacion` uniqueness).
4. **Upload / ZIP / Excel (`autenticacion/views.py:569-803, 1776-1797`, `autenticacion/views_productos.py:114-287`, `autenticacion/serializers_productos.py:20-24`, `autenticacion/vistas_experiencias.py:117-142, 296-364`)**:
   - Zero tests for `CargaMasivaPaquetesAPIView`, `CargaMasivaProductosAPIView`, `SubirEvidenciaView` happy/invalid file path, `ProductoSerializer` file upload magic bytes, or `DescargarEvidenciasZipView` happy/bounded-stream path.
5. **`DashboardKPIsView` (`autenticacion/views.py:1315-1335`)**:
   - Lines `1320, 1326-1327` call `int(...)` without bounds/exception handling (`months`, `month`, `year`), causing `500 ValueError` on invalid query params. Zero invalid-param tests exist.
6. **Carry-forward items from M2–M5 (`GATE_STATUS.md` & `reviewer_m5_i2_1/handoff.md`)**:
   - **M2 (`autenticacion/views.py:1109-1117`, `FavoritoView.post`)**: `_parse_pos_int` lacks `<= 2147483647` int32 upper bound, `.isascii()` on `.isdigit()`, and `isinstance(request.data, dict)` guard.
   - **M2 (`autenticacion/vistas_reportes.py:31-65, 175-182`)**:
     - `ExportarDespachoProveedorAPIView.post` (`175-182`) rejects `bool`, **not** `float` (`int(1.9) == 1`) or `> 2147483647`.
     - `ExportarManifiestoAgenciaAPIView.post` (`31-65`) passes unvalidated `paquete_id` to `get_object_or_404`, calls `.upper()` on `formato` without `str(...)` guard, uses bare `except:` on `mes`, and passes unvalidated `fecha` string to `ReservaFecha.objects.filter(..., fecha=fecha)`.
   - **M2 (`vistas_experiencias.py:186` stale comment)**: Already removed (verified via `grep -rn "Integer" autenticacion/vistas_*.py`).
   - **M3 (`schemas.py:16`, `compras.py:117`)**: Already resolved (`allow_null=True` and `.order_by('pk')` present).
   - **M4 (`autenticacion/vistas_liquidacion.py:321-338`, `SolicitudRetiroSerializer`)**: `DictField` allows `max_length=150` while `SolicitudRetiro` (`autenticacion/models.py:628-632`) defines `banco` `100`, `cuenta` `100`, `tipo_cuenta` `50`, `numero_documento` `50` — strings of 51..150 chars cause Postgres `DataError` (500). Also line `333` uses `datos['cuenta'].isdigit()` without `.isascii()`.
   - **M5 (`autenticacion/views.py:125-148`, `VerificarEmail.post` and `1848-1861`, `ConfirmarPasswordView.post`)**: Both use `CredentialsThrottle` and call `request.data.get(...)` without checking `isinstance(request.data, dict)` (`[]` causes `500 AttributeError`); `ConfirmarPasswordView` also calls `check_password(password)` without `isinstance(password, str)`.

### 1.3 Documentation, `.env.example` & Versioning (`README.md`, `.env.example`, `documentacion/`, `scripts/versionamiento.py`, `tests/test_versionamiento.py`)
1. **Live versioning verification executed directly**:
   - `cat VERSION` → `5.28.1`
   - `python3 scripts/versionamiento.py check` → `Versión consistente: 5.28.1` (exit `0`).
   - `python3 -m unittest discover -s tests -p 'test_versionamiento.py' -v` → `Ran 22 tests in 2.573s — OK` (exit `0`).
   - `scripts/versionamiento.py:170` requires `README.md` to contain `Versión: **5.28.1**` (or `Versión actual: **5.28.1**`), and lines `164-167` require `frontend_project/package.json` & `package-lock.json` at `5.28.1`.
2. **Stale / missing items in `README.md` (`README.md:1-83`)**:
   - Line `3`: `Versión: **5.28.1**` (MUST preserve verbatim).
   - Lines `18, 20`: Still reference `Render + Neon` and `Despliegue: Render` instead of VPS + Docker Compose + Nginx + Gunicorn + GitHub Actions.
   - Lines `39-45`: Omit idempotent catalog seed commands (`seed_groups`, `seed_actividades`, `seed_dificultades_actividades`, `seed_categorias_paquetes`, `seed_categorias_productos`, `seed_estandar_paquetes`), `America/Bogota` timezone, and Docker Compose startup.
   - Line `52`: Uses `npm install` instead of `npm ci` (and omits `npm run build`).
   - Line `66+`: Missing links to `documentacion/rotacion-y-purga-secretos.md` and production operations/runbooks (TLS proxy, `expirar_pedidos` scheduler, `pg_dump` backup/restore, Wompi Sandbox E2E, legal/email verification).
3. **Missing variables in `.env.example` (`.env.example:1-44`)**:
   - Used by `docker-compose.yml` (`122-181`) and `amazoniaviva/settings.py` (`197-201, 209-214, 267-270`) but absent from `.env.example`:
     - `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` (required by `db`, `backup`, and `settings.py` fallback)
     - `DB_CONN_MAX_AGE`, `DB_CONNECT_TIMEOUT`, `DB_STATEMENT_TIMEOUT_MS`, `DB_LOCK_TIMEOUT_MS` (optional tuning with safe defaults)
     - `BACKUP_RETENTION_DAYS=14`, `BACKUP_INTERVAL_SECONDS=86400` (`docker-compose.yml:124-125`)
     - `RECORRIDOS_ZONA_HORARIA=America/Bogota`, `RECORRIDOS_DISTANCIA_MAXIMA_M=3000` (`settings.py:267,270`)
     - `VITE_API_URL` (frontend Docker build arg / environment documentation)
   - Line `7` (`DATABASE_URL`) only shows `@localhost:5432`, without noting `@db:5432` for Docker Compose.
4. **Stale items & missing runbooks in `documentacion/`**:
   - `documentacion/seguridad-implementada.md`:
     - Line `3`: `Versión: 5.0.0. Fecha: 6 de octubre de 2026. Cambios preparados localmente; no desplegados.` (stale).
     - Line `9, 98`: Claims `db.sqlite3` and scripts were removed from Git tracking; however, `git ls-files db.sqlite3 create_test_users.py ...` shows those 16 paths are **still in `.git/index`** (read-only `.git` in sandbox prevented `git rm --cached` during M1; must be untracked outside sandbox before commit).
     - Line `31`: Still says throttle uses `REMOTE_ADDR` only (update to match M6a `P1-05` trusted proxy IP handling + throttled `signup/*`, `TokenRefreshView`, `/admin/login/`).
     - Line `37-49`: `POST /api/venta/procesar/` omits `envio` for physical products (`P0-01`) and states cart cleanup happens on `procesar_compra` without noting cart items are now preserved while `Pendiente` and cleared only on `Pagado`/`Simulado` confirmation (`P0-02`).
     - Line `61`: Should explicitly note `'Llegó'` is excluded from withdrawable balance (`Entregado`, `Realizado`, `Completado` only).
     - Line `82`: `VOIDED después de aprobación elimina el respaldo liquidable y registra Reembolsado; no repone productos físicos entregados.` — **STALE** (`P0-04` fixed `wompi.py` to restore `Productos.stock` on `VOIDED` and record `'Reembolso'` for packages vs `'Reembolsado'` for products).
     - Line `92`: Cites `62 pruebas` on PostgreSQL 18 (stale; suite now has `177+` tests in `autenticacion/tests.py` + `22` in `tests/test_versionamiento.py`).
     - Lines `102-112`: Lacks concrete runbooks for reverse-proxy TLS/headers, automated `pg_dump` + restore drill, `expirar_pedidos` scheduler monitoring, `America/Bogota` timezone alignment, email verification/reset SMTP checks, Ley 1581 / RNT / unified cancellation config (`30+/15-29/7-14/<7`), Wompi Sandbox E2E sign-off, and rollback/incident response.
   - `documentacion/instructivo-versionamiento.md:34, 212`: References temporary branch `codex/mej-004-auth-ux` in `deploy.yml` instead of `main`-only production deployment (`P1-06`).
   - `documentacion/rotacion-y-purga-secretos.md`: Verified complete and accurate (`163` lines, `git-filter-repo` + external rotation steps + `main` protection warning). Should be linked directly from `README.md`.

---

## 2. Logic Chain

1. From Observation 1.1(1), because `amazoniaviva/settings.py:159` ties `SECURE_SSL_REDIRECT = not DEBUG` directly to `DEBUG`, any `APIClient` HTTP test class without `@override_settings(DEBUG=True, SECURE_SSL_REDIRECT=False, ...)` receives `301` redirects when the test runner starts with `DEBUG=false`. Adding the decorator to `RecorridosGpsTests`, `GrupoRecorridoTests`, and `ImagenesPerfilTests` (plus `SeedActividadesTests` for uniform test settings) fixes all 46 failing tests without weakening production defaults.
2. From Observation 1.1(2), `timezone.UTC` on `autenticacion/tests.py:1444, 1477` raises `AttributeError` on Django 6.0.2 (`django.utils.timezone` dropped `utc`/`UTC`); replacing it with `dt_timezone.utc` (already imported on line 2) restores compatibility with Django 6.0.2.
3. From Observation 1.1(3), `settings.py:149-158` leaves localhost origins in `CORS_ALLOWED_ORIGINS` and `CSRF_TRUSTED_ORIGINS` fallback defaults even when `DEBUG=False`; gating localhost origins on `if DEBUG` (mirroring `FRONTEND_URL` at line 49) tightens production defaults without breaking `check --deploy` or Docker healthchecks. Adding a dedicated `DeploySecuritySettingsTests` class exercising `DEBUG=False` (`SECURE_SSL_REDIRECT=True`, `X-Forwarded-Proto: https`, and `django.core.checks.run_checks(tags=['security'], include_deployment_checks=True)`) provides regression proof inside `autenticacion/tests.py`.
4. From Observation 1.2(1)–(6), `worker_m6a` will likely implement `P1-02`/`P1-03`/`P1-04`/`P1-05` hardening concurrently with tests; updating `ImagenesPerfilTests.imagen()` to emit real PNG bytes prevents false failures under magic-byte validation, while implementing the M2–M5 carry-forward guards (`FavoritoView`, `vistas_reportes.py`, `SolicitudRetiroSerializer`, `VerificarEmail`, `ConfirmarPasswordView`) alongside focused unit/integration tests closes every remaining `400`-vs-`500` edge case and command gap (`expirar_pedidos`).
5. From Observation 1.3(1)–(4), updating `README.md` (preserving `Versión: **5.28.1**`), `.env.example`, `documentacion/seguridad-implementada.md`, `documentacion/instructivo-versionamiento.md`, and adding a dedicated operational runbook (`documentacion/despliegue-y-operacion.md`) resolves `P1-09` and the Wave 3 certification checklist (`AC9`) while keeping `scripts/versionamiento.py check` (`5.28.1`) and `tests/test_versionamiento.py` (`22/22`) green.

---

## 3. Caveats

1. **No Django / Node / Docker runtime in sandbox**: `django`, `node`, `npm`, `docker`, and `psql` are absent in this host environment, so `manage.py check`, `manage.py test autenticacion --noinput`, and `DEBUG=false python manage.py check --deploy --tag security --fail-level WARNING` could not be executed locally; all Django/DRF behavior was verified by direct code reading and `scripts/versionamiento.py check` + `tests/test_versionamiento.py`.
2. **Parallel Wave 3 explorations (`explorer_m6a_1`, `explorer_m6a_2`)**: Exact constant names, error message strings, or max size limits chosen by `explorer_m6a_1`/`explorer_m6a_2` for `P1-03` (upload/ZIP/Excel limits), `P1-04` (return window days), and `P1-05` (proxy IP header / auth throttles) were not visible at the time of this report. `worker_m6a` should match the exact HTTP status codes/constants implemented from those peer handoffs when writing assertions for the new tests below.
3. **Git index untracking (`db.sqlite3`, test scripts)**: `git ls-files` still lists `db.sqlite3` and the test scripts because `.git` cannot be modified inside the sandbox; documentation must state that `git rm --cached` must be executed outside the sandbox before pushing.

---

## 4. Conclusion — Exact Implementation Plan for `worker_m6a`

### 4.1 `DEBUG=false` & `check --deploy` Compatibility
1. **`amazoniaviva/settings.py` (lines `149-158`)**:
   - Gate localhost fallback origins behind `DEBUG` (matching `FRONTEND_URL` at lines `47-50`):
     - `_default_cors = 'http://localhost,http://127.0.0.1,http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173,http://127.0.0.1:4173,https://amazoniaviva.adsoproject.dev' if DEBUG else 'https://amazoniaviva.adsoproject.dev'`
     - `_default_csrf = 'http://localhost,http://127.0.0.1,http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173,http://127.0.0.1:4173,http://localhost:8000,https://api.adsoproject.dev,https://amazoniaviva.adsoproject.dev' if DEBUG else 'https://api.adsoproject.dev,https://amazoniaviva.adsoproject.dev'`
   - Keep `ALLOWED_HOSTS` default `'localhost,127.0.0.1,api.adsoproject.dev'` (`settings.py:80`) unchanged so `amazoniaviva/Dockerfile:29` and `docker-compose.yml:55` healthchecks remain valid.
2. **`autenticacion/tests.py` (lines `1188, 1224, 1444, 1477, 1482, 1579`)**:
   - Add `@override_settings(DEBUG=True, SECURE_SSL_REDIRECT=False, PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])` directly above:
     - `class SeedActividadesTests(TransactionTestCase):` (`line 1188`)
     - `class RecorridosGpsTests(TestCase):` (`line 1224`)
     - `class GrupoRecorridoTests(TestCase):` (`line 1482`)
     - `class ImagenesPerfilTests(TestCase):` (`line 1579`)
   - Replace `timezone.UTC` with `dt_timezone.utc` at:
     - `autenticacion/tests.py:1444`: `ahora = timezone.datetime(hoy_utc.year, hoy_utc.month, hoy_utc.day, 3, 0, tzinfo=dt_timezone.utc)`
     - `autenticacion/tests.py:1477`: `with patch('autenticacion.vistas_recorridos.timezone.now', return_value=timezone.datetime(2026, 10, 29, 3, 0, tzinfo=dt_timezone.utc)):`
3. **Update `ImagenesPerfilTests.imagen()` (`autenticacion/tests.py:1595-1596`)**:
   - Replace `b'x' * tamano` with a valid minimal PNG payload (e.g. a real 1×1 PNG byte sequence generated once via `io.BytesIO` + `PIL.Image.new('RGB', (1, 1)).save(buf, format='PNG')` or valid PNG header + IHDR/IDAT/IEND bytes, padded only for oversized failure tests) so `ImagenesPerfilTests` passes once `P1-03` magic-byte/Pillow validation is enabled, and add explicit invalid-bytes test (`SimpleUploadedFile('fake.png', b'%PDF-1.4\n...', content_type='image/png')` → `400`).

### 4.2 M2–M5 Carry-Forward Backend Hardening
1. **`autenticacion/views.py:125-148` (`VerificarEmail.post`)**:
   - Guard `if not isinstance(request.data, dict): return Response({'error': 'Formato de solicitud inválido.'}, status=status.HTTP_400_BAD_REQUEST)` at the top of `post()`.
2. **`autenticacion/views.py:1848-1861` (`ConfirmarPasswordView.post`)**:
   - Guard `if not isinstance(request.data, dict): return Response({'error': 'Formato de solicitud inválido.'}, status=status.HTTP_400_BAD_REQUEST)` at the top of `post()`.
   - Guard `if not isinstance(password, str) or not password: return Response({"error": "La contraseña es obligatoria."}, status=status.HTTP_400_BAD_REQUEST)`.
3. **`autenticacion/views.py:1096-1125` (`FavoritoView.post`)**:
   - Guard `if not isinstance(request.data, dict): return Response({'error': 'Formato de solicitud inválido.'}, status=status.HTTP_400_BAD_REQUEST)`.
   - In `_parse_pos_int(val)` (`1109-1117`): enforce `1 <= val <= 2147483647` and `s.isascii() and s.isdigit()` (`1 <= parsed <= 2147483647`).
4. **`autenticacion/vistas_reportes.py:31-65` (`ExportarManifiestoAgenciaAPIView.post`) & `175-182` (`ExportarDespachoProveedorAPIView.post`)**:
   - In `ExportarManifiestoAgenciaAPIView.post`:
     - Guard `isinstance(request.data, dict)`.
     - Use `formato = str(request.data.get('formato', 'XLS')).upper()`.
     - Validate `paquete_id` rejecting `bool`/`float` and enforcing `1 <= paquete_pk <= 2147483647` (`400` on invalid).
     - Validate `mes` with strict `YYYY-MM` parsing (`len(parts) == 2`, `1900 <= y <= 9999`, `1 <= m <= 12`, `400` on `ValueError`/`TypeError`).
     - Validate `fecha` with `date.fromisoformat(str(fecha).strip())` (`400` on `ValueError`/`TypeError`).
   - In `ExportarDespachoProveedorAPIView.post` (`175-182`):
     - Change `if isinstance(producto_id, bool):` to `if isinstance(producto_id, (bool, float)):` and check `if not (1 <= producto_pk <= 2147483647): raise ValueError`.
5. **`autenticacion/vistas_liquidacion.py:326-338` (`SolicitudRetiroSerializer.validate`)**:
   - Enforce DB column bounds (`models.py:628-632`):
     - `len(datos['numero']) <= 50`, `len(datos['cuenta']) <= 100`, `len(datos['titular']) <= 150`.
     - For `transferencia_bancaria`: `len(datos['banco']) <= 100`, `len(datos['tipo_cuenta']) <= 50`.
   - At line `333`: replace `not datos['cuenta'].isdigit()` with `not (datos['cuenta'].isascii() and datos['cuenta'].isdigit())`.

### 4.3 Focused New Tests in `autenticacion/tests.py`
Append well-scoped test classes (each decorated with `@override_settings(DEBUG=True, SECURE_SSL_REDIRECT=False, PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])` except the `DEBUG=False` deploy check test):
1. **`ExpirarPedidosCommandTests(TestCase)`**:
   - `test_expirar_pedidos_releases_expired_pending_and_preserves_active_and_paid`: tests `call_command('expirar_pedidos')` releases expired `Pendiente` (`vence_en <= now`) restoring `Productos.stock` and deleting `ReservaFecha`, while preserving non-expired `Pendiente` and `Pagado` orders.
   - `test_expirar_pedidos_is_idempotent`: running `expirar_pedidos` twice does not double-restore stock and reports `Pedidos liberados: 0` on the second run.
2. **`DetalleFeedbackHardeningTests(TestCase)`**:
   - Turista and Agencia buyers (`IsComprador`) can `GET`/`POST` feedback (`1..5`) on paid, non-cancelled product/package details (`200`), recalculating `Productos.rating` / `PaqueteTuristico.rating`.
   - Rejects third-party detail (`404`), unpaid (`404`), cancelled/returned/rejected detail (`400`/`404`), and invalid `puntuacion` (`0`, `6`, `True`, `'5'`, missing → `400`).
   - Repeat `POST` updates existing `ExperienciaCalificacion` cleanly (count remains `1`, no `MultipleObjectsReturned`).
3. **`UploadZipAndExcelValidationTests(TestCase)`**:
   - Rejects spoofed MIME image bytes (`b'%PDF...'` or `b'<svg>...'` named `.png`), oversized files, and invalid `DescargarEvidenciasZipView` access (`403`) / empty evidences (`404`) / excessive ZIP byte budget with mocked `requests.Session.get`.
   - Tests `POST /api/pack/carga-masiva/` and `POST /api/productos/carga-masiva/` with valid `.xlsx` / `.csv` (created via `openpyxl` in `BytesIO`), rejecting unsupported extension (`400`), empty workbook (`400`), oversized/over-row files (`400`), and invalid/non-positive prices (`<= 0`).
4. **`EndpointValidationAndCarryForwardTests(TestCase)`**:
   - `DashboardKPIsView` (`GET /api/dashboard/stats/`): rejects `months=abc`, `months=0`, `months=-1`, `months=121`, `month=0`, `month=13`, `month=abc`, `year=abc`, `year=1800` with `400` (not `500`), while valid params return `200`.
   - `VerificarEmail` (`POST /api/verificaremail/`) & `ConfirmarPasswordView` (`POST /api/confirmar-password/`): return `400` on `[]`, `'str'`, `123` (and non-string `password` on `ConfirmarPasswordView`).
   - `FavoritoView.post`: rejects `9999999999` (`> 2147483647`), Unicode digit `'²'`, `bool`, and `[]` with `400`.
   - `ExportarDespachoProveedorAPIView` & `ExportarManifiestoAgenciaAPIView`: reject `paquete_id: 1.5`, `paquete_id: 9999999999`, `mes: '2026-13'`, `fecha: 'bad-date'`, `formato: 123` with `400`.
   - `SolicitudRetiroSerializer` / `POST /api/liquidacion/solicitar-retiro/`: rejects `numero` of `51` chars, `banco` of `101` chars, `cuenta` with Unicode digits `'٣'*10` with `400`.
   - Postventa return window (`SolicitarDevolucionAPIView`), proxy IP throttle (`HTTP_X_FORWARDED_FOR`), and newly throttled auth endpoints (`signup/*`, `TokenRefreshView`) aligned with `worker_m6a`'s `P1-04`/`P1-05` edits.
5. **`DeploySecuritySettingsTests(TestCase)`**:
   - `@override_settings(DEBUG=False, SECURE_SSL_REDIRECT=True, SESSION_COOKIE_SECURE=True, CSRF_COOKIE_SECURE=True, SECURE_HSTS_SECONDS=31536000, SECURE_HSTS_INCLUDE_SUBDOMAINS=True, SECURE_HSTS_PRELOAD=True, SECRET_KEY='s'*60, ALLOWED_HOSTS=['testserver', 'api.adsoproject.dev'])`:
     - Asserts `django.core.checks.run_checks(tags=['security'], include_deployment_checks=True)` yields `[]` (0 security warnings/errors).
     - Asserts HTTP `GET /api/config/legal/` returns `301` without `HTTP_X_FORWARDED_PROTO='https'` and `200` with `HTTP_X_FORWARDED_PROTO='https'`.

### 4.4 Documentation, `.env.example` & Versioning (`README.md`, `.env.example`, `documentacion/`)
*(Do **NOT** modify `VERSION`, `CHANGELOG.md`, `scripts/versionamiento.py`, `tests/test_versionamiento.py`, `frontend_project/package.json`, `frontend_project/package-lock.json`, or `README.md` line 3 `Versión: **5.28.1**`.)*
1. **`README.md`**:
   - Keep line 3 `Versión: **5.28.1**` untouched.
   - Lines `18, 20`: Replace `Render + Neon` / `Despliegue: Render` with `VPS + Docker Compose + Nginx + Gunicorn + PostgreSQL` and CI/CD via GitHub Actions (`main`).
   - Lines `31-56`: Document Docker Compose workflow (`docker compose up -d --build`), required idempotent catalog seeds (`seed_groups`, `seed_actividades`, `seed_dificultades_actividades`, `seed_categorias_paquetes`, `seed_categorias_productos`, `seed_estandar_paquetes`), `TIME_ZONE = 'America/Bogota'`, `npm ci` + `npm run build` for frontend, and `DEBUG=false` production checks.
   - Lines `64-67`: Link `documentacion/despliegue-y-operacion.md`, `documentacion/seguridad-implementada.md`, and `documentacion/rotacion-y-purga-secretos.md`.
2. **`.env.example`**:
   - Add `POSTGRES_DB=amazoniaviva`, `POSTGRES_USER=postgres`, `POSTGRES_PASSWORD=`, `DB_CONN_MAX_AGE=60`, `DB_CONNECT_TIMEOUT=10`, `DB_STATEMENT_TIMEOUT_MS=30000`, `DB_LOCK_TIMEOUT_MS=10000`.
   - Add comment on `DATABASE_URL` noting `@db:5432` in Docker Compose vs `@localhost:5432` locally.
   - Add `BACKUP_RETENTION_DAYS=14`, `BACKUP_INTERVAL_SECONDS=86400`.
   - Add `RECORRIDOS_ZONA_HORARIA=America/Bogota`, `RECORRIDOS_DISTANCIA_MAXIMA_M=3000`.
   - Add `# Frontend build (Docker ARG / Vite): VITE_API_URL=https://api.adsoproject.dev`.
3. **`documentacion/seguridad-implementada.md`**:
   - Update header (`Versión: 5.28.1`) and stale sections:
     - Line `9, 98`: Clarify `.gitignore`/`.dockerignore` exclude `db.sqlite3`/test scripts and note `git rm --cached` must be confirmed (`git ls-files db.sqlite3` empty) prior to release push.
     - Line `31`: Update throttle description to match `M6a` proxy IP handling and auth endpoint throttles.
     - Lines `37-49`: Include `envio` object in `POST /api/venta/procesar/` and state cart items are preserved while `Pendiente` and cleared only upon `Pagado`/`Simulado` confirmation.
     - Line `61`: State `'Llegó'` is excluded from withdrawable balance (`Entregado`, `Realizado`, `Completado` only).
     - Line `82`: Fix stale `VOIDED` note — `VOIDED` restores `Productos.stock`, deletes `ReservaFecha`, and marks `'Reembolso'` (packages) / `'Reembolsado'` (products).
     - Line `92`: Update test inventory & reference `documentacion/despliegue-y-operacion.md` for runbooks.
4. **`documentacion/instructivo-versionamiento.md` (lines `34, 212`)**:
   - Update reference from temporary branch `codex/mej-004-auth-ux` to `main` (`workflow_run` after `Version Bump on Merge` + `workflow_dispatch`).
5. **Create `documentacion/despliegue-y-operacion.md`** (comprehensive production runbook covering all Wave 1–3 operational procedures):
   - **Pre-release Git & Secret Hygiene**: verifying `git rm --cached` on `db.sqlite3`/scripts (`git ls-files`) + linking `rotacion-y-purga-secretos.md` (`fce7974`/`e99c488`).
   - **VPS Reverse Proxy & TLS**: Nginx/Traefik SSL termination, overwriting `X-Forwarded-Proto` (`https`) & `X-Real-IP`/`X-Forwarded-For`, security headers, `/api/` vs SPA proxy rules, and `curl` verification.
   - **PostgreSQL, `America/Bogota`, Seeds & `expirar_pedidos`**: internal-only `amazoniaviva-network` (port `5433` closed), `TIME_ZONE='America/Bogota'`, idempotent catalog seeds order, `scheduler` service running `expirar_pedidos` every 60s + `/tmp/scheduler.heartbeat` healthcheck.
   - **Backup & Restore Drill**: `backup` container (`pg_dump -Fc -Z 6`, retention 14 days) + exact `pg_restore` verification into an isolated test database before production changes.
   - **Email Verification, Legal Config & Cancellation Policy**: `EMAIL_*`, `FRONTEND_URL`, `EMAIL_VERIFICATION_REQUIRED`, `CORPORATE_*` (`RNT`, `NIT`, Ley 1581 `/terminos` and `/privacidad`), and unified tour cancellation policy (`30+/15-29/7-14/<7`).
   - **Wompi Sandbox E2E & Go-Live Gate**: exact sandbox test checklist (approved, declined, expired via `expirar_pedidos`, `VOIDED` stock/cupos restoration, `Revision` late webhook) required **before** switching `CHECKOUT_MODE=pending` and `ALLOW_WITHDRAWALS=true`.
   - **Rollback & Incident Response**: stop writes (`CHECKOUT_MODE=disabled`, `ALLOW_WITHDRAWALS=false`), pin previous image digest/SHA, restore verified `pg_dump` backup, and run `invalidar_sesiones` / `auditar_operaciones`.

---

## 5. Verification Method

Run after `worker_m6a` applies the edits:
```bash
# 1. Branch & protected main integrity
git branch --show-current                              # must equal docs/mej-005-pagos
git rev-parse main                                     # must equal 8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7

# 2. Versioning & unit checks (runnable in sandbox)
python3 scripts/versionamiento.py check                # must output: Versión consistente: 5.28.1
python3 -m unittest discover -s tests -p 'test_versionamiento.py' -v   # must pass 22/22
python3 -B -c "import ast, pathlib; [ast.parse(p.read_text(encoding='utf-8')) for p in pathlib.Path('.').rglob('*.py') if not any(x in p.parts for x in ('.git','venv','.venv','scratch')) and 'temp_views_' not in p.name]; print('AST_OK')"

# 3. Django / Postgres checks (in CI or Django runtime)
python manage.py check
python manage.py makemigrations --check --dry-run
DEBUG=false python manage.py check --deploy --tag security --fail-level WARNING
DEBUG=false python manage.py test autenticacion --noinput
```

**Invalidation Conditions**:
- `git rev-parse main` != `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`.
- `python3 scripts/versionamiento.py check` exits non-zero or reports version != `5.28.1`.
- Any test in `autenticacion/tests.py` fails under `DEBUG=false` (`301` redirect, `AttributeError: timezone.UTC`, or `ImagenesPerfilTests` failing magic-byte validation).
- Any carry-forward endpoint (`VerificarEmail`, `ConfirmarPasswordView`, `FavoritoView`, `Exportar*`, `SolicitudRetiroSerializer`, `DashboardKPIsView`) returns `500` instead of `400` on malformed input.
