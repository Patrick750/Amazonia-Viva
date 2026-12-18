# Hard Handoff Report — `challenger_m6a_i3_2` (`M6a_p1_backend_ops` Iteration 3 Adversarial Empirical Verification 2)

- **Type**: Hard Handoff
- **Milestone**: `M6a_p1_backend_ops` (Iteration 3, Step d — Adversarial Empirical Verification 2)
- **Timestamp (UTC)**: `2026-12-12T15:45:32Z`
- **Verdict**: **CONFIRM**
- **Active Branch**: `docs/mej-005-pagos` (`HEAD`: `5a6ba920cc6c105ab5851c0b534e17f3736f7ae8`)
- **Protected Branch (`main`)**: `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (verified untouched)
- **Write Integrity**: Read-only against source/tests; modified only `.agents/teamwork/challenger_m6a_i3_2/` metadata.

---

## 1. Observation

### 1.1 Baseline Git, Versioning, Unittest & AST Commands Executed Directly
1. `git rev-parse main` → `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (exit `0`).
2. `git branch --show-current` → `docs/mej-005-pagos` (exit `0`).
3. `git diff -- VERSION CHANGELOG.md frontend_project/package.json frontend_project/package-lock.json` → empty output (exit `0`).
4. `python3 scripts/versionamiento.py check` → `Versión consistente: 5.28.1` (exit `0`).
5. `python3 -m unittest discover -s tests -v` → `Ran 22 tests in 2.743s` / `OK` (exit `0`).
6. Non-scratch `.py` AST parse (`pathlib.Path('.').rglob('*.py')`, excluding `.git`, `.agents`, `venv`, `.venv`, `scratch`, `temp_views_*`) → `AST_OK: 80` (exit `0`).
7. `python3 manage.py check` → `ModuleNotFoundError: No module named 'django'` (confirms host Python 3.14.10 lacks Django/DRF/OpenPyXL/PostgreSQL runtime).

### 1.2 Empirical Stress-Testing of Backend Modules (Direct Execution via In-Memory Stubs)
1. **`autenticacion/uploads.py`** (executed directly with `Pillow` + `zipfile` + `StubValidationError`):
   - `validar_archivo_imagen`: passed 12/12 adversarial cases (`None`, empty file, `> MAX_IMAGEN_BYTES`, `image/svg+xml`, PNG magic bytes declared as `image/jpeg`, corrupted PNG payload, 5001x5001 pixel bomb `> 25_000_000` pixels, plus valid PNG/JPEG/WEBP/GIF returning stream rewound to offset `0`). Output: `UPLOADS_IMAGE_OK: all 12 adversarial image checks passed`.
   - `validar_xlsx_zip_seguro`: passed 9/9 adversarial cases (`None`, empty file, `> MAX_BULK_FILE_BYTES`, non-PK signature, missing `[Content_Types].xml`/`xl/workbook.xml`, `../evil.txt` path traversal, `> MAX_XLSX_ENTRIES` (`202` entries), compressed 26 MB ZIP bomb, plus valid minimal OOXML zip rewound to `0`). Output: `UPLOADS_XLSX_OK: all 9 adversarial ZIP/OOXML checks passed`.
2. **`autenticacion/throttles.py`** (executed directly across 33 IP/XFF/proxy edge cases and subclass inheritance check):
   - Verified `AuthEmailThrottle`, `RegistroThrottle`, `TokenRefreshThrottle`, and `AdminLoginThrottle` all inherit `CredentialsThrottle` without overriding `get_ident` or `_parse_ip`.
   - Verified trusted proxy CIDRs (`172.18.0.10`, `::ffff:172.18.0.10`, `::ffff:127.0.0.1`, `10.0.0.1`, `192.168.1.1`, `169.254.169.254`, `::1`, `fc00::1`, `fd12:3456::1`, `fe80::1`, `fe80::1%eth0`) extract client IP from right (`TRUSTED_PROXY_COUNT`), while non-trusted/special/documentation/CGNAT/boundary IPs (`8.8.8.8`, `::ffff:8.8.8.8`, `203.0.113.5`, `::ffff:203.0.113.5`, `198.51.100.20`, `192.0.2.1`, `2001:db8::1`, `100.64.0.1`, `172.15.255.255`, `172.32.0.1`, `0.0.0.0`) ignore XFF and return normalized `remote_ip`, and malformed rightmost hops / `TRUSTED_PROXY_COUNT <= 0` / insufficient hops / `''` / `'not-an-ip'` fall back safely. Output: `THROTTLES_OK: all 33 adversarial IP/XFF checks passed`.
3. **`autenticacion/operaciones_pedidos.py`** (executed directly):
   - Verified `sumar_dias_habiles` (Friday + 5 -> next Friday, Saturday + 5 -> next Friday, Monday + 5 -> next Monday) and `calcular_politica_cancelacion_tour` tier boundaries (`30 -> 100%`, `29 -> 80%`, `15 -> 80%`, `14 -> 40%`, `7 -> 40%`, `6 -> 0%`, `0 -> 0%`, `agencia=True -> 100%`, `-1 -> ValidationError`). Output: `OPERACIONES_PEDIDOS_OK: business days & cancellation policy boundaries passed`.
4. **Decimal / Int32 Bounds Probe**:
   - Verified 16 edge cases (`-1`, `2147483648`, `1.5`, `NaN`, `Infinity`, `-Infinity`, `1e100`, `1e1000000000`, `abc`, `True`, `1e-5` rejected; `0`, `2147483647`, `10`, `10.00`, `1e2` accepted). Output: `DECIMAL_INT32_ADVERSARIAL_OK: 16 edge cases passed`.

### 1.3 Backend AST & Code Inspections
1. **Request Dict / Scalar / `getlist` Guards** (`DICT_GUARDS_OK: 19 endpoints/functions verified`):
   - `isinstance(request.data, dict)` (or `isinstance(data, dict)` in `autenticacion/compras.py:86`) verified via AST on `NewPack.post` (`views.py:415`), `UpdatePack.put` (`views.py:445`), `ProcesarPagoView.post` (`views.py:2117`), `procesar_compra` (`compras.py:86`), `ProductosAPIView.post` (`views_productos.py:61`), `ProductoDetalleAPIView.put` (`views_productos.py:98`), `DetalleFeedbackView.post` (`vistas_experiencias.py:210`), plus `VerificarEmail`, `Logout`, `ConfirmarPasswordView`, `FavoritoView`, `CarritoView` (`post`/`patch`), and `Gestion*` views.
   - `NewPack.post` (`views.py:418-419`) and `UpdatePack.put` (`views.py:453-457`) normalize `nombre` to scalar string/number (excluding `bool`/`dict`/`list`) before `nombre__iexact`.
   - `ProductosAPIView.post` (`views_productos.py:67`) and `ProductoDetalleAPIView.put` (`views_productos.py:103`) check `hasattr(request.data, 'getlist')` before calling `.getlist(key)`, supporting both `QueryDict` multipart and JSON `dict`.
2. **Bulk Upload Hardening & Resource Cleanup** (`BULK_UPLOAD_AST_OK`):
   - `CargaMasivaProductosAPIView.get` (`views_productos.py:134-173`) and `CargaMasivaPaquetesAPIView.get` (`views.py:606-646`) wrap workbook generation in `try ... finally: wb.close()` with no bare `except:`.
   - Both `post()` handlers enforce `<= 2147483647` int32 bounds (`views_productos.py:242,272`, `views.py:768,814`), close `wb` in `finally`, re-raise `(Http404, APIException)`, and map `(InvalidFileException, zipfile.BadZipFile, ET.ParseError, KeyError, ValueError, TypeError, EOFError, OSError)` to HTTP `400`.
3. **Feedback, `anular_salida`, & Catalog Queries**:
   - `DetalleFeedbackView.post` (`vistas_experiencias.py:209-273`) validates integer `puntuacion` (`1..5`, excluding `bool`), string `comentario <= 2000`, locks `Detalles_Venta` with `select_for_update()`, requires `venta__estado_pago='Pagado'`, promotes past `Confirmado` tours to `Realizado`, requires `Entregado` for products, updates existing `ExperienciaCalificacion` or cleans legacy duplicates safely under `exp_calificacion_unica_detalle`.
   - `GestionAnularSalidaAgenciaAPIView.post` (`views.py:2934-2945`) filters both `ReservaFecha` and `Detalles_Venta` by `venta__estado_pago__in=('Pagado', 'Simulado')`, skipping unpaid legacy rows.
   - `CatalogoTours` (`views.py:1080-1106`) and `CatalogoProductos` (`views.py:1238-1251`) reference `dv.paquete = p.id` / `dv.producto = p.id` (matching `db_column` in `models.py:545-546`) and filter `v.estado_pago = 'Pagado'`.
   - `autenticacion/tests.py` AST verified 4 target `M6a` test classes (`DetalleFeedbackHardeningTests`: 3 tests/21 asserts, `UploadZipAndExcelValidationTests`: 3 tests/35 asserts, `EndpointValidationAndCarryForwardTests`: 7 tests/37 asserts, `DeploySecuritySettingsTests`: 1 test/3 asserts).

### 1.4 Migrations & Models Parity (`0001..0023`)
- Parsed all 24 migration files (`0001_initial.py`..`0023_detalles_venta_entregado_en.py`, including historical `0006` branch + `0009_merge_*`):
  - Output: `DAG_SINGLE_LEAF_OK: 24 migrations, post-0009 linear chain 0009..0023 (15 migrations)` with single root `0001_initial` and single leaf `0023_detalles_venta_entregado_en`.
  - Topological replay of all 24 migrations vs `autenticacion/models.py` AST → `MISMATCHES: []` (`ALL_MODELS_MIGRATIONS_PARITY_OK`).
  - `Detalles_Venta` verified: `producto` & `paquete` `ForeignKey(on_delete=PROTECT, db_column='producto'/'paquete', null=True, blank=True)`, `entregado_en = DateTimeField(blank=True, null=True)` (`0023`), indexes (`idx_detalles_paq_estado`, `idx_detalles_prod_estado`, `idx_detalles_venta_estado`), constraints (`detalles_venta_cantidad_positiva`, `detalles_venta_precio_no_negativo`, `detalles_venta_un_solo_tipo`).

### 1.5 Ops / CI / Nginx / Docker / Seeds / Docs
- `.github/workflows/deploy.yml`: `yaml.safe_load` OK; `main`-only `workflow_run` trigger + `DEPLOY_BRANCH == main` guard; all 9 `uses:` pinned to 40-char SHAs; atomic `pg_dump -Fc -Z 6`, `migrate --noinput`, `staticfiles.json` check, all 5 seed management commands (verified present in `autenticacion/management/commands/`), `check --deploy --tag security --fail-level WARNING`.
- `docker-compose.yml`: `yaml.safe_load` OK; `db` has no `ports` (`5433` absent) and sits on `internal: true` `amazoniaviva-network`; `healthcheck` present on all 5 services (`frontend`, `backend`, `scheduler`, `backup`, `db`); `backup` runs `pg_dump`; `scheduler` runs `expirar_pedidos`.
- `frontend_project/Dockerfile`: `npm ci`, `/var/run/nginx.pid` before `/run/nginx.pid` in `sed` (line 40), `USER nginx`, `HEALTHCHECK` on `/healthz`, exact 11 `VITE_*` ARG parity with `deploy.yml`.
- `frontend_project/nginx.conf`: balanced braces, 9 `location` blocks, `/healthz`, dotfile deny, strict CSP (`script-src 'self'`, `object-src 'none'`, `frame-ancestors 'none'`, `form-action 'self' https://checkout.wompi.co`), and all 6 security headers replicated across every `location` block that uses `add_header`.
- `amazoniaviva/settings.py` & `urls.py`: `TIME_ZONE = 'America/Bogota'`, `USE_TZ = True`, `STORAGES` without `STATICFILES_STORAGE`, `DEBUG=False` security flags (`SECURE_SSL_REDIRECT`, `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, `SECURE_HSTS_SECONDS=31536000`, `SECURE_HSTS_INCLUDE_SUBDOMAINS`, `SECURE_HSTS_PRELOAD`), `AdminLoginThrottle` on `POST /admin/login/` before `admin.site.urls`.
- `seed_categorias_productos.py`: `@transaction.atomic`, `update_or_create`, `sequence_reset_sql`.
- `documentacion/despliegue-y-operacion.md`: documents `git rm --cached`, proxy headers, `VITE_API_URL` ↔ `connect-src`, `DOCKER_USERNAME == patrick190`, backup restore drill, Wompi Sandbox E2E gate, and rollback.

---

## 2. Logic Chain

1. Direct empirical execution of `autenticacion/uploads.py`, `autenticacion/throttles.py`, and `autenticacion/operaciones_pedidos.py` against 70 adversarial test inputs (image MIME/magic/pixel-bomb, XLSX ZIP-bomb/traversal/entry-count, trusted vs non-trusted/special/documentation/IPv4-mapped/malformed XFF IPs, business-day & tour cancellation tiers, and Decimal int32 bounds) produced 0 failures and confirmed Python-version-independent IP classification across CI (Python 3.12) and host (Python 3.14).
2. AST verification across `views.py`, `views_productos.py`, `vistas_experiencias.py`, `compras.py`, and `tests.py` confirmed all 19 dict/scalar/`getlist` request guards, `wb.close()` cleanup, int32 overflow bounds, corrupted OOXML XML/ZIP `400` handling, `DetalleFeedbackView` `UniqueConstraint` serialization, `anular_salida` paid-row filtering, and `CatalogoTours`/`CatalogoProductos` SQL column parity.
3. Topological replay of all 24 migrations (`0001..0023`) against `autenticacion/models.py` proved zero schema drift, single post-merge linear chain `0009..0023`, and single leaf `0023_detalles_venta_entregado_en`.
4. Static and YAML/Nginx/Dockerfile/Doc verification confirmed all `M6a` Ops/CI/Nginx/Seed/Doc deliverables satisfy `ORIGINAL_REQUEST.md` R1–R3 and `PROJECT.md` contracts while leaving `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`) untouched.

---

## 3. Caveats

1. **Django / DRF / OpenPyXL / PostgreSQL Absent in Host Sandbox**: As directly observed (`python3 manage.py check` → `ModuleNotFoundError: No module named 'django'`), runtime execution of `manage.py check`, `makemigrations --check --dry-run`, `DEBUG=false manage.py check --deploy --tag security --fail-level WARNING`, and `manage.py test autenticacion --noinput` remains deferred to `M7_validation_certification` (CI / Docker Python 3.12 + PostgreSQL 16).
2. **Host-Side `.git/index` Cleanup Pending**: Deleted test scripts, `db.sqlite3`, `scratch/`, and 3 `amazoniaviva/__pycache__/*.pyc` entries remain staged in `.git/index` (`git ls-files`) until the documented `git rm --cached` / `git add -u` step in `documentacion/despliegue-y-operacion.md:13-22` is run prior to push.
3. **Minor Non-Blocking Doc Phrasing**: `documentacion/seguridad-implementada.md:32` still uses the high-level phrase `"cuando REMOTE_ADDR es privado o loopback"` rather than naming `_TRUSTED_PROXY_NETWORKS`; non-blocking and scheduled/optional for `M7`.

---

## 4. Conclusion

**Verdict: CONFIRM**.

All `M6a_p1_backend_ops` (Iterations 1–3) backend, upload/request guard, throttle, migration/model parity, Ops, CI, Nginx, seed, and documentation invariants are empirically verified and consistent. No defects were reproduced within `M6a` scope, and `main` remains untouched at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`. Ready for `M6a_p1_backend_ops` Gate PASS and transition to `M7_validation_certification`.

---

## 5. Verification Method

1. **Re-run Host Empirical & Static Checks**:
   ```bash
   git rev-parse main                                  # expect: 8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7
   git branch --show-current                           # expect: docs/mej-005-pagos
   python3 scripts/versionamiento.py check             # expect: Versión consistente: 5.28.1
   python3 -m unittest discover -s tests -v            # expect: Ran 22 tests ... OK
   python3 -B -c "import ast, pathlib; files = sorted(p for p in pathlib.Path('.').rglob('*.py') if not any(x in p.parts for x in ('.git','.agents','venv','.venv','scratch')) and 'temp_views_' not in p.name); [ast.parse(p.read_text(encoding='utf-8'), filename=str(p)) for p in files]; print(f'AST_OK: {len(files)}')"
   ```
2. **Run Mandatory Runtime Checks in `M7_validation_certification` (Python 3.12 + PostgreSQL)**:
   ```bash
   python manage.py check
   python manage.py makemigrations --check --dry-run
   DEBUG=false python manage.py check --deploy --tag security --fail-level WARNING
   python manage.py test autenticacion --noinput
   ```
3. **Invalidation Conditions**:
   - Any failure in `python manage.py test autenticacion --noinput`, `makemigrations --check --dry-run`, or `DEBUG=false python manage.py check --deploy --tag security --fail-level WARNING`.
   - `git rev-parse main` != `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`.
