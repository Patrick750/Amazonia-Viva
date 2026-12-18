# Hard Handoff Report — `reviewer_m6a_1` (`M6a_p1_backend_ops` Backend Security, Endpoints & Tests Review)

- **Type**: Hard Handoff
- **Milestone**: `M6a_p1_backend_ops` (Wave 3, Step c — Backend Security, Endpoints & Tests Review)
- **Timestamp (UTC)**: `2026-12-12T15:15:01Z`
- **Verdict**: **REQUEST_CHANGES**
- **Active Branch**: `docs/mej-005-pagos`
- **Protected Branch (`main`)**: `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (untouched)
- **Integrity Check**: No integrity violations detected (no hardcoded test results, no dummy/facade implementations, no fabricated verification outputs; `worker_m6a` accurately reported missing Python packages in sandbox).

---

## Review Summary

**Verdict**: **REQUEST_CHANGES**

`worker_m6a`'s core backend security hardening (`uploads.py`, `vistas_experiencias.py`, `views_productos.py`, `views.py` bulk/KPI/carry-forwards, `operaciones_pedidos.py` + migration `0023`, `vistas_reportes.py`, `vistas_liquidacion.py`, `settings.py`, `amazoniaviva/urls.py`) is generally well-structured and faithful to the `M6a` specification. However, **two deterministic runtime test failures** were introduced in `autenticacion/tests.py` that will break `python manage.py test autenticacion`, plus **one adversarial bucket-sharing flaw** in `autenticacion/throttles.py`:

1. **[Critical] `DetalleFeedbackHardeningTests` inserts duplicate `ExperienciaCalificacion` violating DB `UniqueConstraint`** (`autenticacion/tests.py:3657-3658` vs `models.py:618` / `0020_detalles_venta_fk_constraints_indices.py:317`) — guaranteed `IntegrityError` crash at test runtime.
2. **[Critical] `DeploySecuritySettingsTests` uses `SECRET_KEY='s' * 60` which fails Django `security.W009`** (`autenticacion/tests.py:4010, 4015-4016`) — guaranteed assertion failure on `self.assertEqual(errores, [])`.
3. **[Major] `CredentialsThrottle.get_ident` parses untrusted leftmost `X-Forwarded-For` entries, allowing malformed `XFF` to force fallback to shared `REMOTE_ADDR`** (`autenticacion/throttles.py:51-54`).

---

## 1. Observation

### 1.1 Local Verification Commands Executed (Verbatim)
1. `git rev-parse main` → `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (exit `0`)
2. `git branch --show-current` → `docs/mej-005-pagos` (exit `0`)
3. `python3 scripts/versionamiento.py check` → `Versión consistente: 5.28.1` (exit `0`)
4. `python3 -m unittest discover -s tests -v` → `Ran 22 tests in 2.482s` / `OK` (exit `0`)
5. Python AST parse across all non-scratch `.py` files → `AST_OK: 80` (exit `0`)
6. Package availability probe (`django`, `PIL`, `openpyxl`, `yaml`, `rest_framework`):
   - `django MISSING: No module named 'django'`
   - `PIL MISSING: No module named 'PIL'`
   - `openpyxl MISSING: No module named 'openpyxl'`
   - `yaml MISSING: No module named 'yaml'`
   - `rest_framework MISSING: No module named 'rest_framework'`

### 1.2 Direct File Observations

1. **Test Runtime Crash #1 — `autenticacion/tests.py:3657-3658` vs `autenticacion/models.py:617-623`**:
   - `autenticacion/models.py:617-618`:
     ```python
     constraints = [
         models.UniqueConstraint(fields=['detalle_venta'], name='exp_calificacion_unica_detalle'),
     ```
   - `autenticacion/migrations/0020_detalles_venta_fk_constraints_indices.py:316-318`: adds `exp_calificacion_unica_detalle` on `ExperienciaCalificacion(detalle_venta)`.
   - `autenticacion/tests.py:1824-1826` (`DataIntegrityAndReportsTests`) explicitly verifies that creating a second `ExperienciaCalificacion` for the same `detalle_venta` raises `IntegrityError`.
   - Yet `autenticacion/tests.py:3657-3658` (`DetalleFeedbackHardeningTests.test_future_tour_rejected_past_tour_promoted_and_duplicate_rows_safe`) executes:
     ```python
     3657:         ExperienciaCalificacion.objects.create(detalle_venta=det_pas, puntuacion=2, comentario='Inicial 1')
     3658:         ExperienciaCalificacion.objects.create(detalle_venta=det_pas, puntuacion=3, comentario='Inicial 2')
     ```

2. **Test Runtime Failure #2 — `autenticacion/tests.py:4002-4020`**:
   - `autenticacion/tests.py:4010`: `SECRET_KEY='s' * 60`
   - `autenticacion/tests.py:4015-4016`:
     ```python
     4015:         errores = checks.run_checks(tags=['security'], include_deployment_checks=True)
     4016:         self.assertEqual(errores, [])
     ```
   - Django's `check_secret_key` (`security.W009`) requires both `len(SECRET_KEY) >= 50` AND `len(set(SECRET_KEY)) >= 5` (`SECRET_KEY_MIN_UNIQUE_CHARACTERS = 5`). `'s' * 60` has `len(set(...)) == 1`.

3. **Throttle IP Extraction — `autenticacion/throttles.py:43-57`**:
   ```python
   48:             try:
   49:                 remote_ip = ipaddress.ip_address(remote_addr)
   50:                 if remote_ip.is_private or remote_ip.is_loopback:
   51:                     candidates = [part.strip() for part in xff.split(',') if part.strip()]
   52:                     parsed_ips = [str(ipaddress.ip_address(cand)) for cand in candidates]
   53:                     if len(parsed_ips) >= trusted_proxies:
   54:                         return parsed_ips[-trusted_proxies]
   55:             except ValueError:
   56:                 pass
   57:         return remote_addr or 'unknown'
   ```

4. **Scope 1 (`uploads.py`, `serializers_productos.py`, `serializers.py`, `views.py`, `views_productos.py`, `vistas_experiencias.py`)**:
   - `autenticacion/uploads.py:6-150`:
     - `validar_archivo_imagen`: checks `0 < size <= max_bytes` (`10 MB` default, `20 MB` for `PerfilFotoView`), MIME allowlist (`jpeg`/`png`/`webp`/`gif`), magic bytes (`\xff\xd8\xff`, `\x89PNG\r\n\x1a\n`, `GIF87a`/`GIF89a`, `RIFF....WEBP`), MIME/magic parity, Pillow `img.format` parity, `width * height <= 25_000_000`, `img.verify()`, and `archivo.seek(0)` in `finally:`.
     - `validar_xlsx_zip_seguro`: checks `<= 5 MB`, `PK\x03\x04`, `<= 200` ZIP entries, path traversal (`not nombre`, `startswith('/')`, `'\\' in nombre`, `'..' in nombre.split('/')`), `info.file_size <= 25 MB`, streamed decompression byte counter (`<= 25 MB`), `[Content_Types].xml` & `xl/workbook.xml` presence, `archivo.seek(0)` in `finally:`.
   - `autenticacion/serializers_productos.py:21-26` & `autenticacion/serializers.py:248-253`: both use `ListField(child=serializers.ImageField(validators=[validar_archivo_imagen]), max_length=10, ...)`.
   - `autenticacion/views.py:2003` (`PerfilFotoView.post`): calls `validar_archivo_imagen(archivo, max_bytes=MAX_IMAGEN_PERFIL_BYTES)`.
   - `autenticacion/vistas_experiencias.py`:
     - `SubirEvidenciaView` (`142-177`): checks `estado_pago == 'Pagado'`, `estado in ('Confirmado', 'Realizado')`, `1..20` files, validates all via `validar_archivo_imagen` before `transaction.atomic()`.
     - `DetalleFeedbackView` (`180-304`): `permission_classes = [IsComprador]`, `isinstance(request.data, dict)`, validates `puntuacion` (`int`, not `bool`, `1..5`) and `comentario` (`str`, `<= 2000`), locks `Detalles_Venta` via `select_for_update()`, promotes past `'Confirmado'` tours (`fecha_act < fecha_de_hoy()`), enforces `'Realizado'`/`'Entregado'`, uses `ExperienciaCalificacion.objects.select_for_update().filter(detalle_venta=detalle).order_by('-id')` (safe against `MultipleObjectsReturned`), excludes `ESTADOS_CALIFICACION_EXCLUIDOS` from `Avg`, logs with `logger.exception`.
     - `DescargarEvidenciasZipView` (`374-483`): checks `estado_pago == 'Pagado'`, caps to `50`, uses `tempfile.SpooledTemporaryFile(max_size=5 * 1024 * 1024)`, `_url_evidencia_permitida` (`https` in prod + `*.cloudinary.com`), `stream=True`, `timeout=(5, 20)`, `allow_redirects=False`, per-image `20 MB` & total `100 MB` caps, closes `tmp` on exception, returns `FileResponse`.
   - `autenticacion/views_productos.py:164-368` (`CargaMasivaProductosAPIView.post`) & `autenticacion/views.py:594-1001` (`CargaMasivaPaquetesAPIView`):
     - Reject `<= 0` or `> 5 MB`, reject legacy `.xls`, CSV null-byte + UTF-8 check, `.xlsx` `validar_xlsx_zip_seguro` + `load_workbook(..., read_only=True, data_only=True)` + `wb.close()` in `finally:`, `MAX_BULK_COLS=50`, `MAX_BULK_ROWS=500`, `MAX_CELL_CHARS=2000`, `Decimal` price validation (`>= 0.01`), integer stock/capacity, no silent `'General'` category creation, `transaction.atomic()`, and MEJ-003 fields/template/adventure validation in `CargaMasivaPaquetesAPIView`.
     - Minor note: `CargaMasivaProductosAPIView.get()` (`views_productos.py:128-162`) does not call `wb.close()` (unlike `CargaMasivaPaquetesAPIView.get()` at `views.py:637`).

5. **Scope 2 (`DashboardKPIsView` & Catalog Contracts)**:
   - `autenticacion/views.py:1533-1547`: `_parse_query_int` enforces ASCII digits & bounds (`months: 1..60`, `month: 1..12`, `year: 2000..2100`), raising DRF `ValidationError` (400).
   - `autenticacion/views.py:1559, 1595, 1625-1629, 1700, 1743, 1771-1775`: uses `bogota_tz = timezone.get_current_timezone()`, aware `start_dt_range = timezone.make_aware(datetime(rel_year, rel_month, 1, 0, 0, 0), bogota_tz)` with `.filter(venta__fecha__gte=start_dt_range)` and `TruncMonth`/`TruncDate(..., tzinfo=bogota_tz)`.
   - `CatalogoTours` (`views.py:1004-1128`) & `CatalogoProductos` (`views.py:1193-1276`) contracts preserved unchanged.

6. **Scope 3 (Postventa 5-Business-Day Return Window)**:
   - `autenticacion/models.py:550`: `entregado_en = models.DateTimeField(null=True, blank=True)`.
   - `autenticacion/migrations/0023_detalles_venta_entregado_en.py:8-18`: depends on `('autenticacion', '0022_usuario_verificacion_terminos_docs')` and adds `entregado_en` matching `models.py`.
   - `autenticacion/operaciones_pedidos.py:11-22, 107-119`: `RETRACT_BUSINESS_DAYS = 5`, `sumar_dias_habiles` counts Mon–Fri, `cambiar_producto` sets `entregado_en = timezone.now()` on `'Entregado'` and enforces `timezone.localdate() <= sumar_dias_habiles(fecha_entrega, 5)` on buyer `'Devuelto'`.

7. **Scope 4 (Throttles, `settings.py`, `urls.py`, M2–M4 Carry-Forwards)**:
   - `amazoniaviva/settings.py:149-180`: gates localhost CORS/CSRF defaults behind `if DEBUG`, adds `TRUSTED_PROXY_COUNT = config('TRUSTED_PROXY_COUNT', default=1, cast=int)`.
   - `autenticacion/views.py:356-357` & `autenticacion/urls.py:32`: `RefreshTokenView` with `TokenRefreshThrottle` (`30/min`).
   - `amazoniaviva/urls.py:24-32`: `admin_login_throttled` throttles `POST /admin/login/` via `AdminLoginThrottle` (`5/min`) while leaving `GET /admin/login/` unthrottled for Docker `HEALTHCHECK`.
   - `isinstance(request.data, dict)` guards verified on `VerificarEmail`, `ConfirmarPasswordView`, `Logout`, `FavoritoView`, `CarritoView` (`post`/`patch`), `GestionAnularReserva*`, `GestionActualizarEstadoPedidoAPIView`, `SolicitarDevolucionAPIView`, `CancelarPedidoTuristaAPIView`, `GestionAnularSalidaAgenciaAPIView`, and all 3 views in `vistas_reportes.py`.
   - Carry-forwards verified: `FavoritoView._parse_pos_int` (`views.py:1314-1324`), `vistas_reportes._parse_int32_id` + strict `mes`/`fecha`/`formato`/`detalles_ids` (`vistas_reportes.py:24-362`), `GestionAnularSalidaAgenciaAPIView` (`views.py:2892-2928` with `venta__estado_pago__in=('Pagado', 'Simulado')`), `SolicitudRetiroSerializer.validate` (`vistas_liquidacion.py:326-345` with DB column length caps & ASCII digits).

8. **Scope 5 (`autenticacion/tests.py`)**:
   - `@override_settings(DEBUG=True, SECURE_SSL_REDIRECT=False, PASSWORD_HASHERS=[...])` verified on `SeedActividadesTests` (`1198`), `RecorridosGpsTests` (`1236`), `GrupoRecorridoTests` (`1496`), `ImagenesPerfilTests` (`1595`).
   - `dt_timezone.utc` verified at `1458` and `1491` (zero `timezone.UTC` occurrences remain).
   - `_png_bytes()` (`40-43`) + `ImagenesPerfilTests.imagen()` (`1613-1620`) verified valid PNG bytes for valid-image tests and raw/oversized bytes for rejection tests.
   - All 6 new test classes inspected (`ExpirarPedidosCommandTests`, `SeedCategoriasProductosTests`, `DetalleFeedbackHardeningTests`, `UploadZipAndExcelValidationTests`, `EndpointValidationAndCarryForwardTests`, `DeploySecuritySettingsTests`): other than the two Critical bugs in Findings 1 & 2 above, imports, mocks (`cloudinary.uploader.upload_resource`, `requests.Session.get`), status codes, and throttle isolation across test methods are sound.

---

## Findings

### [Critical] Finding 1 — `DetalleFeedbackHardeningTests` crashes with `IntegrityError` on duplicate `ExperienciaCalificacion`
- **What**: `test_future_tour_rejected_past_tour_promoted_and_duplicate_rows_safe` calls `ExperienciaCalificacion.objects.create(detalle_venta=det_pas, ...)` twice for the same `det_pas`.
- **Where**: `autenticacion/tests.py:3657-3658`
- **Why**: `ExperienciaCalificacion` enforces `UniqueConstraint(fields=['detalle_venta'], name='exp_calificacion_unica_detalle')` (`autenticacion/models.py:618`, migration `0020:317`). Inserting a second row for `det_pas` unconditionally raises `django.db.utils.IntegrityError` at runtime before the view is even invoked.
- **Suggestion**: Remove line 3658's second `.create()` call; test idempotent update via two sequential `POST` calls to `/api/experiencias/{det_pas.pk}/feedback/` (verifying `count() == 1` and updated score/comment), and if testing the view's `qs.count() > 1` fallback path, mock the queryset inside the test rather than violating the DB constraint.

### [Critical] Finding 2 — `DeploySecuritySettingsTests` fails `security.W009` due to single-character `SECRET_KEY`
- **What**: `DeploySecuritySettingsTests` sets `SECRET_KEY='s' * 60` and asserts `checks.run_checks(tags=['security'], include_deployment_checks=True) == []`.
- **Where**: `autenticacion/tests.py:4010, 4015-4016`
- **Why**: Django's `check_secret_key` (`security.W009`) requires both `len(SECRET_KEY) >= 50` and `len(set(SECRET_KEY)) >= 5`. Because `'s' * 60` has only 1 unique character, `checks.run_checks` will emit `Warning(..., id='security.W009')` and fail `self.assertEqual(errores, [])`.
- **Suggestion**: Set `SECRET_KEY` in `@override_settings` to a test string with >= 50 chars and >= 5 distinct characters (e.g., `'test-deploy-secret-key-with-distinct-chars-0123456789-abcdef'`).

### [Major] Finding 3 — `CredentialsThrottle.get_ident` lets malformed leftmost `X-Forwarded-For` trigger shared `REMOTE_ADDR` bucket fallback
- **What**: `parsed_ips = [str(ipaddress.ip_address(cand)) for cand in candidates]` validates every hop in `X-Forwarded-For`, including untrusted client-supplied leftmost values.
- **Where**: `autenticacion/throttles.py:51-54`
- **Why**: When `TRUSTED_PROXY_COUNT=1`, Nginx appends `, <real_client_ip>` to whatever `X-Forwarded-For` the client sent. An attacker sending `X-Forwarded-For: invalid` causes `ipaddress.ip_address('invalid')` to raise `ValueError`, making `get_ident()` fall back to `remote_addr` (the proxy container IP) instead of extracting `candidates[-trusted_proxies]` (`<real_client_ip>`). This allows attackers to share/exhaust the proxy IP throttle bucket across malformed requests.
- **Suggestion**: Parse only the right-most `trusted_proxies`-th candidate (`if len(candidates) >= trusted_proxies: return str(ipaddress.ip_address(candidates[-trusted_proxies]))`), ignoring untrusted leftmost hops.

### [Minor] Finding 4 — Missing `wb.close()` in `CargaMasivaProductosAPIView.get`
- **What**: `CargaMasivaProductosAPIView.get()` creates `wb = openpyxl.Workbook()` without `try ... finally: wb.close()`.
- **Where**: `autenticacion/views_productos.py:128-162`
- **Why**: Inconsistency with `CargaMasivaPaquetesAPIView.get()` (`views.py:598-637`) and `post()` methods; leaves workbook handles open until GC.
- **Suggestion**: Wrap `CargaMasivaProductosAPIView.get()` in `try ... finally: wb.close()`.

### [Minor] Finding 5 — `NewPack.post` and `UpdatePack.put` call `request.data.get` without `isinstance(request.data, dict)`
- **What**: `request.data.get('nombre')` is called before `SerializersCreateNewPack`.
- **Where**: `autenticacion/views.py:412, 444`
- **Why**: Sending JSON `[]` as an authenticated agency returns 500 `AttributeError` instead of 400.
- **Suggestion**: Guard `if not isinstance(request.data, dict): return Response({'error': 'Formato de solicitud inválido.'}, status=status.HTTP_400_BAD_REQUEST)`.

---

## Adversarial Challenge Report

**Overall risk assessment**: **MEDIUM** (High for CI test pass until Findings 1 & 2 are fixed)

| # | Severity | Assumption Challenged | Attack / Failure Scenario | Blast Radius | Mitigation |
|---|---|---|---|---|---|
| 1 | **Critical** | `ExperienciaCalificacion` can hold duplicate rows in `TestCase` DB | `DetalleFeedbackHardeningTests` calls `.create()` twice for `det_pas`; `0020` `UniqueConstraint` raises `IntegrityError` | Full `manage.py test autenticacion` suite fails in CI | Update `tests.py:3657-3658` to test via sequential `POST`s or mock |
| 2 | **Critical** | 60-char `SECRET_KEY='s'*60` satisfies Django deploy security checks | `security.W009` rejects `< 5` unique chars | `DeploySecuritySettingsTests` fails in CI | Use `>= 5` unique chars in `tests.py:4010` |
| 3 | **Major** | All hops in `X-Forwarded-For` are valid IPs | Attacker sends `X-Forwarded-For: bogus`; Nginx appends `, <client_ip>`; `ipaddress.ip_address('bogus')` throws `ValueError` -> falls back to proxy `REMOTE_ADDR` | Shared proxy throttle bucket exhaustion / evasion of per-IP key | Parse only `candidates[-trusted_proxies]` in `throttles.py:52-54` |
| 4 | **Low** | `CatalogoTours`/`CatalogoProductos` query params are numeric IDs | `?agencia_id=abc` / `?proveedor_id=abc` hits raw SQL `%s` -> Postgres `DataError` 500 | Unauthenticated 500 log noise on catalog endpoints (contract-preserving out of M6a scope) | Validate integer IDs in a follow-up P2 pass without altering response shapes |

### Verified Claims (`worker_m6a`)
- `git rev-parse main` == `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` → **PASS** (verified directly)
- `git branch --show-current` == `docs/mej-005-pagos` → **PASS** (verified directly)
- `python3 scripts/versionamiento.py check` → `Versión consistente: 5.28.1` → **PASS** (verified directly)
- `python3 -m unittest discover -s tests -v` → `Ran 22 tests — OK` → **PASS** (verified directly)
- AST parse across 80 `.py` files → `AST_OK: 80` → **PASS** (verified directly)
- `CatalogoTours` / `CatalogoProductos` contracts preserved → **PASS** (verified in `views.py:1004-1276`)
- `0023_detalles_venta_entregado_en.py` matches `models.py:550` and depends on `0022_*` → **PASS** (verified)
- `worker_m6a` claim that all 6 new test classes are runtime-sound → **FAIL** (Findings 1 & 2 above)

---

## 2. Logic Chain

1. From Observation 1.2(1), `ExperienciaCalificacion` has an active `UniqueConstraint` on `detalle_venta`; therefore `tests.py:3658` will raise `IntegrityError` when `manage.py test autenticacion` runs.
2. From Observation 1.2(2), Django's `security.W009` requires `>= 5` unique characters in `SECRET_KEY`; therefore `tests.py:4010`'s `'s' * 60` will trigger a warning and fail `tests.py:4016`'s `assertEqual(errores, [])`.
3. From Observation 1.2(3), validating leftmost untrusted hops in `X-Forwarded-For` allows a client-supplied non-IP token to trigger `ValueError` and fall back to the shared proxy `REMOTE_ADDR`, degrading `CredentialsThrottle` isolation under `TRUSTED_PROXY_COUNT >= 1`.
4. Combining (1), (2), and (3), the work product cannot be approved until `worker_m6a` fixes the two deterministic test failures and hardens `CredentialsThrottle.get_ident`.

---

## 3. Caveats

1. **Django / Pillow / OpenPyXL Runtime Absent in Sandbox**: `django`, `PIL`, `openpyxl`, `yaml`, and `rest_framework` are not installed in this host environment, so `manage.py check`, `makemigrations --check --dry-run`, `check --deploy`, and `manage.py test autenticacion` could not be executed live here.
2. **Scope Boundary**: This review focused on backend security, endpoints, migrations, throttles, and tests (`reviewer_m6a_1` scope). Ops/CI/docs (`nginx.conf`, `frontend_project/Dockerfile`, `.github/workflows/deploy.yml`, `README.md`, `documentacion/*`) are reviewed separately by `reviewer_m6a_2` if dispatched.

---

## 4. Conclusion

Issue verdict **REQUEST_CHANGES**. `worker_m6a` must:
1. Fix `autenticacion/tests.py:3657-3658` (remove impossible duplicate `ExperienciaCalificacion.objects.create()` on the same `detalle_venta`).
2. Fix `autenticacion/tests.py:4010` (use a `>= 50` char `SECRET_KEY` with `>= 5` unique characters in `DeploySecuritySettingsTests`).
3. Harden `autenticacion/throttles.py:51-54` to parse only `candidates[-trusted_proxies]` so malformed untrusted leftmost `X-Forwarded-For` entries cannot force fallback to the proxy's `REMOTE_ADDR` (and add a test in `EndpointValidationAndCarryForwardTests` for `HTTP_X_FORWARDED_FOR='invalid, 198.51.100.20'`).
4. Optionally address Minor Findings 4 & 5 (`wb.close()` in `CargaMasivaProductosAPIView.get` and `isinstance(request.data, dict)` in `NewPack`/`UpdatePack`).

---

## 5. Verification Method

After `worker_m6a` applies the fixes, verify via:
1. **Static & Repo Integrity (local)**:
   ```bash
   git rev-parse main                                  # expect: 8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7
   git branch --show-current                           # expect: docs/mej-005-pagos
   python3 scripts/versionamiento.py check             # expect: Versión consistente: 5.28.1
   python3 -m unittest discover -s tests -v            # expect: 22 tests OK
   python3 -B -c "import ast, pathlib; files = sorted(p for p in pathlib.Path('.').rglob('*.py') if not any(x in p.parts for x in ('.git','.agents','venv','.venv','scratch')) and 'temp_views_' not in p.name); [ast.parse(p.read_text(encoding='utf-8'), filename=str(p)) for p in files]; print(f'AST_OK: {len(files)}')"
   ```
2. **Django Runtime Suite (in CI / Docker with PostgreSQL & dependencies installed)**:
   ```bash
   python manage.py check
   python manage.py makemigrations --check --dry-run
   DEBUG=false python manage.py check --deploy --tag security --fail-level WARNING
   DEBUG=false python manage.py test autenticacion --noinput
   ```
3. **Invalidation Conditions**:
   - Any `IntegrityError` in `DetalleFeedbackHardeningTests` or `security.W009` in `DeploySecuritySettingsTests`.
   - `CredentialsThrottle.get_ident` returning proxy `REMOTE_ADDR` when `HTTP_X_FORWARDED_FOR='garbage, 198.51.100.20'` with `TRUSTED_PROXY_COUNT=1`.
   - `git rev-parse main` != `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`.
