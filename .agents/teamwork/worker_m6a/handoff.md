# Hard Handoff Report — `worker_m6a` (`M6a_p1_backend_ops`)

- **Type**: Hard Handoff
- **Milestone**: `M6a_p1_backend_ops` (Wave 3, Step b — Backend, Ops, CI, Tests & Docs P1 + M1–M5 Carry-Forwards)
- **Timestamp (UTC)**: `2026-12-10T20:23:00Z`
- **Active Branch**: `docs/mej-005-pagos`
- **Protected Branch (`main`)**: `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (untouched)
- **Ownership Compliance**: All edits strictly within `autenticacion/**`, `amazoniaviva/**`, `frontend_project/Dockerfile`, `frontend_project/nginx.conf`, `.github/**`, `README.md`, `.env.example`, and `documentacion/**`. Zero edits to `frontend_project/src/**`, `frontend_project/index.html`, `frontend_project/vite.config.js`, `frontend_project/public/**`, `VERSION`, `CHANGELOG.md`, `frontend_project/package.json`, `frontend_project/package-lock.json`, or `README.md` line 3 (`Versión: **5.28.1**`).

---

## 1. Observation

### 1.1 Environment & Repository Baseline
- Verified via shell checks:
  - `git branch --show-current` → `docs/mej-005-pagos`
  - `git rev-parse main` → `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`
  - Python packages in sandbox: `django`, `PIL`, `openpyxl`, `yaml`, and `rest_framework` are not installed (`No module named ...`).
- Verified `CatalogoProductos` and `CatalogoTours` in `autenticacion/views.py` were not modified, preserving their response contracts (`list` for `CatalogoProductos`, `{ count, page, page_size, total_pages, results }` for `CatalogoTours`).
- Verified `README.md` lines 1–4 still preserve `Versión: **5.28.1**` verbatim on line 3.

### 1.2 Implemented Files & Changes

1. **Shared Upload & OOXML Hardening (`autenticacion/uploads.py`, new)**:
   - Implemented `validar_archivo_imagen(archivo, max_bytes=MAX_IMAGEN_BYTES)` validating non-empty size (`<= 10 MB` default, `20 MB` for `PerfilFotoView`), MIME allowlist (`image/jpeg`, `image/png`, `image/webp`, `image/gif`), file magic bytes (`JPEG`, `PNG`, `GIF87a`/`GIF89a`, `RIFF....WEBP`), MIME/magic-byte consistency, pixel count (`<= 25_000_000`), and `PIL.Image.verify()`, always resetting `archivo.seek(0)`.
   - Implemented `validar_xlsx_zip_seguro(archivo)` validating `<= 5 MB`, `PK\x03\x04` signature, `<= 200` ZIP entries, path-traversal prevention, required `[Content_Types].xml` and `xl/workbook.xml`, and streamed decompression byte counting (`<= 25 MB`).
   - Wired `validar_archivo_imagen` + `max_length=10` into `ProductoSerializer.archivos_subidos` (`autenticacion/serializers_productos.py:19-24`) and `SerializersCreateNewPack.archivos_subidos` (`autenticacion/serializers.py:248-253`), and into `PerfilFotoView.post` (`autenticacion/views.py:2003`, with `MAX_IMAGEN_PERFIL_BYTES`).

2. **Experiences, Feedback & ZIP Streaming (`autenticacion/vistas_experiencias.py`)**:
   - `SubirEvidenciaView.post`: enforces `detalle.venta.estado_pago == 'Pagado'` and `detalle.estado in ('Confirmado', 'Realizado')`, `1..20` files, validates all images before creating any DB/Cloudinary rows inside `transaction.atomic()`.
   - `DetalleFeedbackView`: switched `permission_classes = [IsComprador]`; `get` filters out `ESTADOS_CALIFICACION_EXCLUIDOS` and handles product or package names; `post` validates `isinstance(request.data, dict)`, integer `puntuacion` (`1..5`, not `bool`), string `comentario` (`<= 2000`), locks `Detalles_Venta` inside `transaction.atomic()`, promotes past `'Confirmado'` tours (`fecha_act < fecha_de_hoy()`) to `'Realizado'`, requires `'Realizado'` for tours / `'Entregado'` for products, and replaces `update_or_create` with `select_for_update().filter(...).order_by('-id')` deduplicating any legacy duplicates cleanly without `MultipleObjectsReturned`.
   - `_update_package_rating` / `_update_product_rating`: exclude `ESTADOS_CALIFICACION_EXCLUIDOS` from `Avg` and replace `print(...)` with `logger.exception(...)`. Removed duplicate `permission_classes` in `MisExperienciasTuristaView`.
   - `DescargarEvidenciasZipView.get`: enforces `estado_pago == 'Pagado'`, caps to `MAX_EVIDENCIAS_ZIP = 50`, writes into `tempfile.SpooledTemporaryFile(max_size=5 * 1024 * 1024)`, enforces Cloudinary URL scheme/host validation, streams downloads with `timeout=(5, 20)`, `stream=True`, `allow_redirects=False`, `MAX_EVIDENCIA_IMAGE_BYTES = 20 MB`, `MAX_ZIP_TOTAL_BYTES = 100 MB`, and cleans up `tmp` on errors before returning `FileResponse`.

3. **Bulk Excel/CSV Hardening (`autenticacion/views_productos.py` & `autenticacion/views.py`)**:
   - `CargaMasivaProductosAPIView.post` (`views_productos.py:164-322`) and `CargaMasivaPaquetesAPIView` (`views.py:595-942`):
     - Reject empty or `> 5 MB` files, reject legacy `.xls`, enforce `b'\x00'` + UTF-8 check on CSV, run `validar_xlsx_zip_seguro` + `openpyxl.load_workbook(..., read_only=True, data_only=True)` + `wb.close()` in `finally:` on `.xlsx`, enforce `MAX_BULK_COLS=50`, `MAX_BULK_ROWS=500`, `MAX_CELL_CHARS=2000`, `Decimal` price validation (`>= 0.01` within model bounds), integer stock/capacity validation, explicit category lookup (no silent `'General'` creation on invalid ID), and `transaction.atomic()`.
     - `CargaMasivaPaquetesAPIView`: updated Excel template and row validation for MEJ-003 (`modalidades_turismo`, `fecha_realizacion` for `fijo` setting `activo`, `requisitos_participantes`, `condiciones_operacion`, `medidas_seguridad`, `informacion_sostenibilidad`, and adventure certification fields).

4. **`DashboardKPIsView` & Postventa 5-Business-Day Window**:
   - `DashboardKPIsView` (`autenticacion/views.py:1526-1790`): added `_parse_query_int` for `months` (`1..60`), `month` (`1..12`), `year` (`2000..2100`), used `bogota_tz = timezone.get_current_timezone()` in `TruncDate`/`TruncMonth` and aware `start_dt_range = timezone.make_aware(datetime(rel_year, rel_month, 1, 0, 0, 0), bogota_tz)` with `.filter(venta__fecha__gte=start_dt_range)` (and removed local `import datetime` inside both KPI methods).
   - `Detalles_Venta.entregado_en` added in `autenticacion/models.py:550` + migration `autenticacion/migrations/0023_detalles_venta_entregado_en.py` (depending on `0022_usuario_verificacion_terminos_docs`).
   - `autenticacion/operaciones_pedidos.py`: added `RETRACT_BUSINESS_DAYS = 5` and `sumar_dias_habiles`; `cambiar_producto` sets `entregado_en = timezone.now()` on `'Entregado'` and rejects buyer `'Devuelto'` past 5 business days.

5. **Throttles, Auth & Carry-Forwards**:
   - `amazoniaviva/settings.py`: gated `CORS_ALLOWED_ORIGINS` and `CSRF_TRUSTED_ORIGINS` localhost defaults behind `if DEBUG`, added `TRUSTED_PROXY_COUNT = config('TRUSTED_PROXY_COUNT', default=1, cast=int)`.
   - `autenticacion/throttles.py`: updated `CredentialsThrottle.allow_request` (handles both DRF `request.data` and Django `HttpRequest` `request.POST`) and `CredentialsThrottle.get_ident` (right-most `TRUSTED_PROXY_COUNT`-th validated IP from `HTTP_X_FORWARDED_FOR` only when `REMOTE_ADDR` is private/loopback and `TRUSTED_PROXY_COUNT >= 1`), and added `TokenRefreshThrottle` (`30/min`) and `AdminLoginThrottle` (`5/min`).
   - `autenticacion/views.py` + `autenticacion/urls.py`: added `RefreshTokenView` wired at `token/refresh/`.
   - `amazoniaviva/urls.py`: added `admin_login_throttled` at `path('admin/login/', ...)` throttling `POST` while keeping `GET /admin/login/` unthrottled for `HEALTHCHECK`.
   - Added `isinstance(request.data, dict)` (and string type checks where applicable) in `VerificarEmail.post`, `Logout.post`, `FavoritoView.post`, `CarritoView.post`/`patch`, `ConfirmarPasswordView.post`, `GestionAnularReservaAgenciaAPIView.post`, `GestionAnularReservaProveedorAPIView.post`, `GestionActualizarEstadoPedidoAPIView.post`, `SolicitarDevolucionAPIView.post`, `CancelarPedidoTuristaAPIView.post`, and `GestionAnularSalidaAgenciaAPIView.post`.
   - `FavoritoView.post._parse_pos_int`: added `1 <= val <= 2147483647` and `.isascii()`.
   - `autenticacion/vistas_reportes.py`: added `_parse_int32_id` (rejecting `bool`, `float`, non-ASCII digits, `<= 0`, `> 2147483647`), `isinstance(request.data, dict)`, `formato` type/allowlist check, strict `YYYY-MM` and `date.fromisoformat()` validation across `ExportarManifiestoAgenciaAPIView`, `ExportarDespachoProveedorAPIView`, and `ExportarVentasGlobalesMensualAPIView`.
   - `GestionAnularSalidaAgenciaAPIView.post`: validates `fecha >= timezone.localdate()`, `entero_positivo(paquete_id, 2147483647)`, and filters `venta__estado_pago__in=('Pagado', 'Simulado')`.
   - `SolicitudRetiroSerializer.validate` (`autenticacion/vistas_liquidacion.py:326-346`): enforces DB length caps (`numero <= 50`, `cuenta <= 100`, `titular <= 150`, `banco <= 100`, `tipo_cuenta <= 50`) and `.isascii() and .isdigit()` for wallet `cuenta`.

6. **Nginx, Frontend Dockerfile, Deploy CI, Seeds & `.env.example`**:
   - `frontend_project/nginx.conf`: added `server_tokens off`, `client_max_body_size 25m`, gzip, `/healthz`, dotfile blocking, `Permissions-Policy` (`geolocation=(self)`), CSP + security headers repeated inside every `location` with `add_header`, and SPA/PWA `Cache-Control` (`no-cache, no-store, must-revalidate` for `/index.html`, `/sw.js`, `/manifest.webmanifest`; `immutable` for `/assets/`).
   - `frontend_project/Dockerfile`: upgraded builder to `node:22-slim`, replaced `npm install` with `npm ci`, added all 11 `VITE_*` `ARG`/`ENV` build-args, configured `nginx:alpine` with `libcap` (`cap_net_bind_service=+ep`), `/tmp/nginx.pid`, `USER nginx` on port 80, and `/healthz` `HEALTHCHECK`.
   - `.github/workflows/deploy.yml`: removed `codex/mej-003-estandar-paquetes` (deploys `main` only), pinned all 7 actions to commit SHAs, tagged images with `:latest` + `:sha-${{ needs.verify.outputs.release_sha }}`, passed `VITE_*` `build-args`, added `docker compose up -d --wait db backup` + atomic `pg_dump -Fc -Z 6` pre-migrate backup, verified `/app/staticfiles/staticfiles.json`, added all 5 catalog seed commands, and deployed with `docker compose up -d --wait --no-build --remove-orphans` + post-deploy checks.
   - `autenticacion/management/commands/seed_categorias_productos.py`: removed `Categorias.objects.filter(id__gt=16).delete()`, wrapped in `@transaction.atomic`, and added `sequence_reset_sql` for `Categorias`.
   - `.env.example`: added `TRUSTED_PROXY_COUNT`, `POSTGRES_*`, `DB_*`, `BACKUP_*`, `RECORRIDOS_*`, `@db:5432` Docker note, and commented `VITE_API_URL`.

7. **Tests (`autenticacion/tests.py`) & Docs (`README.md`, `documentacion/`)**:
   - Added `@override_settings(DEBUG=True, SECURE_SSL_REDIRECT=False, PASSWORD_HASHERS=[...])` to `SeedActividadesTests`, `RecorridosGpsTests`, `GrupoRecorridoTests`, and `ImagenesPerfilTests`.
   - Replaced `timezone.UTC` with `dt_timezone.utc` at lines 1458 and 1490.
   - Updated `ImagenesPerfilTests.imagen()` to emit real PNG bytes (`_png_bytes()`) for valid PNG tests and added a spoofed-PNG rejection assertion.
   - Added 6 test classes: `ExpirarPedidosCommandTests`, `SeedCategoriasProductosTests`, `DetalleFeedbackHardeningTests`, `UploadZipAndExcelValidationTests`, `EndpointValidationAndCarryForwardTests`, and `DeploySecuritySettingsTests`.
   - Updated `README.md` (preserving `Versión: **5.28.1**` on line 3), `documentacion/seguridad-implementada.md`, `documentacion/instructivo-versionamiento.md`, and created `documentacion/despliegue-y-operacion.md`.

### 1.3 Validation Commands Executed & Observed Outputs
1. `git branch --show-current` → `docs/mej-005-pagos` (exit 0)
2. `git rev-parse main` → `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (exit 0)
3. `python3 scripts/versionamiento.py check` → `Versión consistente: 5.28.1` (exit 0)
4. `python3 -m unittest discover -s tests -v` → `Ran 22 tests in 2.908s — OK` (exit 0)
5. Python AST check across all 80 non-scratch `.py` files → `AST_OK: 80 files` (exit 0)
6. `git diff -- VERSION CHANGELOG.md frontend_project/package.json frontend_project/package-lock.json` → empty (exit 0)
7. `grep -n "timezone\.UTC" autenticacion/tests.py` → `NO_TIMEZONE_UTC`

---

## 2. Logic Chain

1. **Centralized upload/OOXML validation**: Extracting magic-byte, Pillow `verify()`/`MAX_IMAGE_PIXELS`, and OOXML zip-bomb checks into `autenticacion/uploads.py` ensures identical enforcement across `PerfilFotoView`, `ProductoSerializer`, `SerializersCreateNewPack`, `SubirEvidenciaView`, `CargaMasivaProductosAPIView`, and `CargaMasivaPaquetesAPIView`.
2. **Buyer feedback & concurrency safety**: Changing `DetalleFeedbackView` to `IsComprador` fixes `Agencia` product buyers while restricting rating to completed/delivered paid details, and locking `Detalles_Venta` + `ExperienciaCalificacion.objects.select_for_update().filter().order_by('-id')` prevents `MultipleObjectsReturned` and concurrent `IntegrityError`.
3. **Postventa return window**: Persisting `entregado_en` via migration `0023` and `operaciones_pedidos.cambiar_producto` provides an auditable delivery timestamp for the 5-business-day return policy declared in `ConfigLegalView` and `terminos.vue`.
4. **Proxy-aware throttling without breaking Docker healthchecks**: Counting `TRUSTED_PROXY_COUNT` from the right of `X-Forwarded-For` only when `REMOTE_ADDR` is private/loopback prevents IP-spoofing bypasses and shared proxy bucket lockouts, while splitting `POST /admin/login/` from `GET /admin/login/` keeps `docker-compose.yml` healthchecks green.
5. **Non-root Nginx on port 80 & CI immutability**: Granting `cap_net_bind_service=+ep` to `/usr/sbin/nginx` preserves `docker-compose.yml` port 80 compatibility without root; pinning actions by SHA, pushing `:sha-...` tags, running an atomic pre-migrate `pg_dump`, seeding all 5 catalogs, and deploying with `--no-build` eliminates VPS drift.
6. **`DEBUG=false` test compatibility & documentation**: Decorating the 4 unprotected test classes, fixing `dt_timezone.utc`, generating real PNG bytes in `ImagenesPerfilTests`, and adding unit/integration tests for every new behavior aligns the suite with CI's `DEBUG=false` gate and leaves explicit runbooks for host/staging/Wompi verification.

---

## 3. Caveats

1. **Django, Pillow, openpyxl, PyYAML, Node, and Docker absent in host sandbox**: Runtime execution of `manage.py check`, `makemigrations --check --dry-run`, `DEBUG=false manage.py check --deploy --tag security --fail-level WARNING`, `manage.py test autenticacion --noinput`, `yaml.safe_load`, `nginx -t`, and `docker build` could not run inside this container and MUST run in CI / host runtime (`M7_validation_certification`).
2. **Read-only `.git` index in sandbox**: As documented in `explorer_m6a_2`, the 19 pre-existing `.git/index` entries (`db.sqlite3`, `amazoniaviva/__pycache__/*.pyc`, deleted test scripts, `scratch/`) remain in `.git/index` because `.git` is read-only here; `git rm --cached ... && git add -u` must be run on the host before committing/pushing.
3. **Parallel `worker_m6b` files in `git diff`**: `git diff --name-only` shows pre-existing M1–M5 changes plus parallel `worker_m6b` edits in `frontend_project/src/**`; `worker_m6a` made zero edits to `frontend_project/src/**` or any `M6b`-owned file.

---

## 4. Conclusion

All Wave 3 `M6a_p1_backend_ops` backend security, upload/ZIP/Excel hardening, `DashboardKPIsView`, `0023` postventa return window, throttle/auth, Nginx, frontend Dockerfile, `deploy.yml`, `seed_categorias_productos.py`, `.env.example`, test compatibility/coverage, and operational documentation tasks are implemented on `docs/mej-005-pagos` with `main` untouched (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`) and all runnable sandbox checks passing.

---

## 5. Verification Method

Run in CI / host environment with Python dependencies, PostgreSQL, Docker, and Node installed:

```bash
# 1. Branch & protected main integrity
git branch --show-current                                  # expect: docs/mej-005-pagos
git rev-parse main                                         # expect: 8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7

# 2. Versioning & AST
python3 scripts/versionamiento.py check                    # expect: Versión consistente: 5.28.1
python3 -m unittest discover -s tests -p 'test_versionamiento.py' -v   # expect: 22 OK
python3 -B -c "import ast, pathlib; files = sorted(p for p in pathlib.Path('.').rglob('*.py') if not any(x in p.parts for x in ('.git','.agents','venv','.venv','scratch')) and 'temp_views_' not in p.name); [ast.parse(p.read_text(encoding='utf-8'), filename=str(p)) for p in files]; print(f'AST_OK: {len(files)}')"

# 3. YAML, Nginx & Frontend Docker build
python3 -c "import yaml; yaml.safe_load(open('.github/workflows/deploy.yml'))"
docker build -f frontend_project/Dockerfile --build-arg VITE_API_URL=https://api.adsoproject.dev/ frontend_project
docker run --rm --entrypoint nginx <built_image> -t

# 4. Django & PostgreSQL checks + full test suite
python manage.py check
python manage.py makemigrations --check --dry-run
DEBUG=false python manage.py check --deploy --tag security --fail-level WARNING
DEBUG=false python manage.py test autenticacion --noinput
```

**Invalidation Conditions**:
- `git rev-parse main` != `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`
- `scripts/versionamiento.py check` != `5.28.1` or `test_versionamiento.py` failure
- Any failure in `manage.py check`, `makemigrations --check`, `check --deploy --tag security`, `manage.py test autenticacion`, `yaml.safe_load`, `docker build`, or `nginx -t`
