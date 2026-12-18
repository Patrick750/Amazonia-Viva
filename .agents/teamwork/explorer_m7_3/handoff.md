# Handoff Report — `explorer_m7_3` (Milestone `M7_validation_certification`, Step a: Oleada 3 AC8–AC9)

**Summary**: All **AC8** P1 remediations across Frontend, Backend, Nginx, Dockerfile, and `.github/workflows/deploy.yml` are directly verified in code and configuration on `docs/mej-005-pagos`, with `main` untouched at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`. Under **AC9**, all locally runnable host checks passed (`versionamiento.py check` = `5.28.1`, `22` versioning unit tests `OK`, `80` Python AST parses, `4` YAML parses, `67` Vue SFCs / `25` JS modules / `69` static routes with `0` errors), while Django/Node/Docker/Nginx runtime validations remain **deferred to CI/staging** because `django`, `node`, `npm`, `docker`, `psql`, and `nginx` are not installed on this host; exact pre-activation gates and a blueprint for `documentacion/certificacion-produccion.md` are provided below.

---

## 1. Observation

### 1.1 Git State & Branch Safety
- `git branch --show-current`: `docs/mej-005-pagos`
- `git rev-parse HEAD`: `5a6ba920cc6c105ab5851c0b534e17f3736f7ae8`
- `git rev-parse main`: `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (untouched)
- `git ls-files db.sqlite3 create_test_users.py create_test_products.py update_test_products.py enrich_extra_attributes.py temp_views_0891f6b.py scratch autenticacion/management/commands/reservar_hoy.py 'amazoniaviva/__pycache__/*.pyc'` returned **19 entries still tracked in `.git/index`** (marked `D` in `git status --short`):
  - `amazoniaviva/__pycache__/__init__.cpython-312.pyc`
  - `amazoniaviva/__pycache__/urls.cpython-312.pyc`
  - `amazoniaviva/__pycache__/wsgi.cpython-312.pyc`
  - `autenticacion/management/commands/reservar_hoy.py`
  - `create_test_products.py`, `create_test_users.py`, `db.sqlite3`, `enrich_extra_attributes.py`, `temp_views_0891f6b.py`, `update_test_products.py`
  - `scratch/extract_changelog.py`, `scratch/refactor_views.py`, `scratch/test_axios.js`, `scratch/test_upload.py`, `scratch/test_zip.py`, `scratch/ux-form-audit/before-desktop.png`, `scratch/ux-form-audit/before-mobile.png`, `scratch/ux-form-audit/before-report.json`, `scratch/ux-form-audit/before-tablet.png`

### 1.2 AC8 — Frontend P1 Fixes
- **404 Route & Catch-All**:
  - `frontend_project/src/router/index.js:226-230`: defines `{ path: '/:pathMatch(.*)*', name: 'not_found', component: () => import('@/views/NotFound.vue') }`.
  - `frontend_project/src/router/index.js:258`: marks `to.name === 'not_found'` as public in `router.beforeEach`.
  - `frontend_project/src/views/NotFound.vue:1-56`: renders 404 UI with `volverAtras`, `<router-link to="/">`, and `<router-link to="/catalogo/tours">`.
- **Broken Links**:
  - `frontend_project/src/router/index.js:28-231`: defines routes `/`, `/auth/signup`, `/auth/login`, `/auth/verificar-email`, `/auth/recuperar-password`, `/auth/restablecer-password`, `/terminos`, `/privacidad`, `/estandar-paquetes`, `/panel/compras`, `/panel/mis-productos`, `/panel/gestion-ventas`, `/panel/liquidacion`, `/perfil`, `/perfil/:id`, `/mi-perfil`, etc.
  - `frontend_project/src/components/footer.vue:36-50, 83-84`, `frontend_project/src/config/navigation.js:2-26`, `frontend_project/src/views/login.vue:163`, `frontend_project/src/views/signup.vue:588-590`, `frontend_project/src/views/pago.vue:899-901`, `frontend_project/src/views/checkout-viajeros.vue:562-564`, `frontend_project/src/views/carrito.vue:656`, `frontend_project/src/views/detalle-paquete.vue:602,794`: all point to valid defined routes. Static route audit found `69` unique `(file, path)` links and `0` unmatched paths.
- **`safeRedirect.js`**:
  - `frontend_project/src/utils/safeRedirect.js:1-31`: `obtenerRedirectSeguro(rawRedirect, fallback = '/')` rejects non-strings, empty strings, control characters/backslashes/encoded slashes (`/[\x00-\x1f\x7f\\]/`, `/^\/(%2f|%5c)/i`), protocol-relative (`//`) or non-`/` prefixes, cross-origin URLs (`parsed.origin !== window.location.origin`), and `/auth/` destinations.
  - Wired at `frontend_project/src/router/index.js:5,274` and `frontend_project/src/views/login.vue:6,92`.
- **`meta.roles` Guard Enforcement**:
  - `frontend_project/src/router/index.js:73-225`: `meta: { requiresAuth: true, roles: [...] }` present on all 20 protected routes (`agencia`, `proveedor`, `turista` combinations).
  - `frontend_project/src/router/index.js:280-295`: validates `token` + `rol` and checks `to.meta.roles.map(r => r.toLowerCase()).includes(rol.toLowerCase())`, redirecting unauthorized roles to `'/'`.
- **`VistaPerfilPublico.vue`**:
  - `frontend_project/src/components/perfil/VistaPerfilPublico.vue:48-124`: paginated fetch (`api/catalogo/tours/` up to 10 pages of 100 for `agencia`; `api/catalogo/productos/` for `proveedor`) with `catalogError` + Retry button (`L444-453`).
  - `L126-155, 246-292`: `sanitizarUrlHttps` restricts external links (`facebook`, `instagram`, `tiktok`, `web`) to `https:`; digit-filtered `https://wa.me/...` and `tel:...`.
  - `L239-242, 331-342`: verification badge uses real flags (`documentos_verificados_admin === true || proveedor_validado === true`).
  - `L296-304, 473-537`: accessible Teleport contact modal (`role="dialog"`, `aria-modal="true"`, Esc/backdrop close).
- **`VentasProveedor.vue`**:
  - `frontend_project/src/components/perfil/VentasProveedor.vue:81`: `NAV_ITEMS` links `'Ver Ventas'` to `/panel/gestion-reservas` (valid route in `router/index.js:179`).
  - `L94-106, 510-513`: exposes `errorMsg` + Retry UI.
  - `L264-276, 329-330, 356-357`: `leerErrorBlob` parses JSON errors from Blob downloads.
  - `L280-283, 299`: confirmation dialogs for `'Devuelto'` and `anularPedido`.
  - `L740-743`: displays `order.envio` (`ciudad`, `direccion`, `apto`, `telefono`).
  - `L571-585, 611, 776, 800`: accessible tablist/tabs and `aria-label` attributes.

### 1.3 AC8 — Backend P1 Fixes (`DetalleFeedbackView` & Upload/ZIP/Excel Validations)
- **`DetalleFeedbackView`**:
  - `autenticacion/urls.py:95` -> `autenticacion/vistas_experiencias.py:180-304`, `permission_classes = [IsComprador]` (`L182`).
  - `get()` (`L184-207`): scopes to `venta__usuario=request.user, venta__estado_pago='Pagado'`, excludes `ESTADOS_CALIFICACION_EXCLUIDOS` (`L26`), uses `order_by('-id').first()` (`L195`), supports both `paquete` and `producto` (`L196-201`).
  - `post()` (`L209-273`): enforces `dict` body (`L210`), integer `1 <= puntuacion <= 5` excluding `bool` (`L215`), string `comentario <= 2000` (`L219-223`), `transaction.atomic()` + `select_for_update()` (`L227-233`), promotes past `Confirmado` tours using `fecha_de_hoy()` in `America/Bogota` (`L238-243`), enforces `'Realizado'` for tours (`L244-245`) and `'Entregado'` for products (`L247-248`), deduplicates legacy ratings (`L252-265`), and recomputes average rating excluding unpaid/cancelled rows (`L275-303`).
- **Upload / ZIP / Excel Security (`autenticacion/uploads.py`, `views.py`, `views_productos.py`, `vistas_experiencias.py`)**:
  - `autenticacion/uploads.py:39-85`: `validar_archivo_imagen` enforces non-empty size (`<= 10 MB` default, `<= 20 MB` profile), MIME allow-list (`image/jpeg|png|webp|gif`), magic-byte detection (`_detectar_formato_magic`, `L27-36`), MIME-to-magic match, Pillow format match, `MAX_IMAGE_PIXELS = 25_000_000`, and `img.verify()`. Used in `autenticacion/serializers.py:249`, `autenticacion/serializers_productos.py:22`, `autenticacion/vistas_experiencias.py:163`, `autenticacion/views.py:2025`.
  - `autenticacion/uploads.py:88-150`: `validar_xlsx_zip_seguro` enforces `<= 5 MB` (`MAX_BULK_FILE_BYTES`), `PK\x03\x04` header, `<= 200` ZIP entries (`MAX_XLSX_ENTRIES`), path traversal rejection (`/`, `\`, `..`), incremental streaming decompression cap `<= 25 MB` (`MAX_XLSX_UNCOMPRESSED_BYTES`), and required OOXML files (`[Content_Types].xml`, `xl/workbook.xml`).
  - `autenticacion/views.py:712-714, 922-999` & `autenticacion/views_productos.py:207-209, 310-377`: CSV (`<= 5 MB`, no NUL bytes, `utf-8-sig`, `<= 50` cols, `<= 500` rows) and `.xlsx` (`validar_xlsx_zip_seguro`, `read_only=True, data_only=True`, `<= 50` cols, `<= 500` rows, `<= 2000` chars/cell).
  - `autenticacion/vistas_experiencias.py:27-42, 374-483`: `DescargarEvidenciasZipView` caps `MAX_EVIDENCIAS_ZIP = 50`, `MAX_EVIDENCIA_IMAGE_BYTES = 20 MB`, `MAX_ZIP_TOTAL_BYTES = 100 MB`, restricts URLs to `res.cloudinary.com` / `*.cloudinary.com` (`https` when `DEBUG=false`), `allow_redirects=False`, bounded `SpooledTemporaryFile` streaming, and `FileResponse`.

### 1.4 AC8 — Nginx, Frontend Dockerfile & CI (`deploy.yml`)
- **`frontend_project/nginx.conf`**:
  - `L6`: `server_tokens off;`, `L7`: `client_max_body_size 25m;`
  - `L27-32` (and repeated inside `/index.html`, `/sw.js`, `/manifest.webmanifest`, `/assets/`, `/icons/`, `/`): `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy`, `Cross-Origin-Opener-Policy: same-origin`, `Content-Security-Policy` (`default-src 'self'`, `script-src 'self'`, `connect-src 'self' https://api.adsoproject.dev ...`, `object-src 'none'`, `frame-ancestors 'none'`).
  - `L34-38`: `/healthz` (`200 "ok\n"`); `L40-43`: dotfile block `~ /\.(?!well-known)` -> `404`; `L52,63,74`: `no-cache, no-store, must-revalidate` for `/index.html`, `/sw.js`, `/manifest.webmanifest`; `L85`: `immutable` for `/assets/`; `L108`: `try_files $uri $uri/ /index.html`.
- **`frontend_project/Dockerfile`**:
  - `L5-6`: `COPY package.json package-lock.json ./` + `RUN npm ci` (`frontend_project/package-lock.json` exists, 129K).
  - `L8-33`: `ARG`/`ENV` `VITE_*` build variables before `RUN npm run build`.
  - `L37-44`: `libcap` `setcap 'cap_net_bind_service=+ep' /usr/sbin/nginx`, removes `^user ` and moves `nginx.pid` to `/tmp/nginx.pid` **before** `chown -R nginx:nginx` and `COPY --chown=nginx:nginx`.
  - `L46`: `USER nginx`; `L50`: `HEALTHCHECK` calling `http://127.0.0.1:80/healthz`.
- **`.github/workflows/deploy.yml`**:
  - `L3-8, 74-80, 164-170`: deploys only from `main` (`branches: [main]`, `DEPLOY_BRANCH` enforced as `main`, exact 40-hex `RELEASE_SHA` checked out).
  - `L52, 84, 87, 97, 111, 116, 122, 132, 154`: all 7 action references are pinned to 40-hex commit SHAs.
  - `L30-103`: `verify` job runs against `postgres:16-alpine`, Python `3.12`, Node `24` (`versionamiento.py check`, `test_versionamiento.py`, `manage.py check`, `makemigrations --check --dry-run`, `manage.py test autenticacion --noinput`, `DEBUG=false python manage.py check --deploy --tag security --fail-level WARNING`, `npm ci && npm run build`).
  - `L172-201`: `build-and-deploy` creates `pre_deploy_${TS}_${RELEASE_SHA:0:7}.dump`, runs `migrate --noinput`, checks `/app/staticfiles/staticfiles.json`, runs 5 idempotent `seed_*` commands (no demo data), restarts services, runs `check --deploy --tag security --fail-level WARNING` and `/healthz`.

### 1.5 AC9 — Tool Availability & Local Validation Outputs
- **Host tool inventory**:
  - `python3 --version` -> `Python 3.14.10` (`python: /usr/bin/python`, `python3: /usr/bin/python3`)
  - `node`, `npm`, `docker`, `psql`, `nginx` -> `NOT FOUND`
  - Python packages: `yaml` (`INSTALLED`), `PIL` (`INSTALLED`); `django`, `rest_framework`, `openpyxl`, `reportlab`, `psycopg`, `psycopg2` -> `NOT INSTALLED` (no `.venv/` or `venv/` in workspace).
- **Verbatim local check outputs**:
  1. `python3 scripts/versionamiento.py check` (exit `0`):
     `Versión consistente: 5.28.1`
  2. `python3 -m unittest discover -s tests -v` (exit `0`):
     `Ran 22 tests in 2.926s` / `OK`
  3. Python AST parse across repository `.py` files (exit `0`):
     `PYTHON_AST: checked=80 errors=0`
  4. `yaml.safe_load` across `.yml` files (`docker-compose.yml`, `.github/workflows/deploy.yml`, `.github/workflows/pr-lint.yml`, `.github/workflows/version-on-merge.yml`) (exit `0`):
     `YAML_PARSE: checked=4 errors=0`
  5. Vue SFC, import, and static route audit across `frontend_project/src/` (exit `0`):
     `VUE_SFC: vue_files=67 js_files=25 sfc_issues=6 import_errors=0` (the 6 `sfc_issues` are valid Vue 3 template-only SFCs: `WelcomeItem.vue` and `components/icons/Icon*.vue`; `STATIC_LINKS: total=69 unmatched=0`).
  6. `python3 manage.py check` (exit `1`, expected due to missing Django):
     `ModuleNotFoundError: No module named 'django'` / `ImportError: Couldn't import Django.`
- **Test Inventory in `autenticacion/tests.py`**: `194` test methods across `22` classes (including M6a/Oleada 3 classes `DetalleFeedbackHardeningTests` L3605 [3 tests], `UploadZipAndExcelValidationTests` L3721 [3 tests], `EndpointValidationAndCarryForwardTests` L3964 [7 tests], `DeploySecuritySettingsTests` L4168 [1 test]).
- **Non-blocking Doc Sync Observation**: `documentacion/seguridad-implementada.md:32` says `CredentialsThrottle (login, verificación, confirmación de contraseña)`, which can be read ambiguously against `ConfirmarVerificacionEmailView` (`AuthEmailThrottle`, `autenticacion/views.py:175`). In `autenticacion/views.py`, `CredentialsThrottle` (`5/min`) is used on `VerificarEmail` (`L135`), `Login` (`L355`), and `ConfirmarPasswordView` (`L2081`), while `AuthEmailThrottle` (`5/min`) is used on `ConfirmarVerificacionEmailView` (`L175`), `ReenviarVerificacionEmailView` (`L242`), `SolicitarRecuperacionPasswordView` (`L266`), and `ConfirmarRecuperacionPasswordView` (`L290`).

---

## 2. Logic Chain

1. **AC8 Verification**: By direct file inspection of all frontend routes/components (`router/index.js`, `NotFound.vue`, `safeRedirect.js`, `VistaPerfilPublico.vue`, `VentasProveedor.vue`, `footer.vue`, `navigation.js`), backend upload/feedback handlers (`uploads.py`, `vistas_experiencias.py`, `views.py`, `views_productos.py`), and ops/CI configs (`nginx.conf`, `frontend_project/Dockerfile`, `.github/workflows/deploy.yml`), combined with static AST/YAML/import/link verification, every P1 item scoped in AC8 is implemented and consistent. Local `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`) remains untouched.
2. **AC9 Local vs Deferred Split**: Host verification confirms syntax/versioning/YAML/Vue static integrity (`22` versioning tests + `80` AST + `4` YAML + `67` Vue SFCs + `69` static routes pass), while `manage.py` and `npm`/`docker`/`nginx` execution is blocked on this host solely by absent runtimes (`django`, `node`, `npm`, `docker`, `psql`, `nginx`). Therefore, full runtime certification requires executing the exact deferred commands in CI/staging + the 4 mandatory pre-activation gates before changing `CHECKOUT_MODE=disabled` or `ALLOW_WITHDRAWALS=false`.
3. **Host Index Hygiene Gap Before Push**: `git ls-files` shows the 19 deleted legacy files/bytecode remain in `.git/index` (because they were deleted from the working tree without `git rm --cached`/commit yet). Cleaning `.git/index` on the host prior to push is Gate 1 before CI/staging deployment.

---

## 3. Caveats

1. **Host Runtime Limitations**: Django (`python manage.py ...`), PostgreSQL concurrency/constraint tests, `npm ci && npm run build`, `docker compose config` / `docker build`, and `nginx -t` could **not** be executed locally on this host due to missing `django`, `node`, `npm`, `docker`, `psql`, and `nginx`.
2. **Workflow SHA Pinning Scope**: `.github/workflows/deploy.yml` pins all 7 actions to 40-hex SHAs, whereas `.github/workflows/pr-lint.yml:16,21` and `.github/workflows/version-on-merge.yml:20,24,48` still reference `@v4`/`@v5` tags (outside `deploy.yml` AC8 scope; non-blocking).
3. **Static Link Audit Scope**: The automated regex link check verified static string paths (`69` paths, `0` unmatched); dynamic expressions (e.g., template-literal `:to` bindings) were spot-checked in `VistaPerfilPublico.vue`, `VentasProveedor.vue`, `header.vue`, and `footer.vue`.

---

## 4. Conclusion

### 4.1 AC8 & AC9 Readiness Assessment
- **AC8**: **Code & Configuration Complete** — all scoped P1 fixes are verified in repository files on `docs/mej-005-pagos`, and `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`) is untouched.
- **AC9**: **Local Checks Passed; Runtime & External Pre-Activation Gates Open** — repository is ready for PR/CI/staging certification, **not** for immediate `CHECKOUT_MODE=pending` / `ALLOW_WITHDRAWALS=true` activation until the 4 gates below are executed and signed off.

### 4.2 Exact Deferred Validation Commands (CI / Staging / Docker)
Run in CI (`.github/workflows/deploy.yml` `verify` job with PostgreSQL 16 + Python 3.12 + Node 24) and/or Docker staging:
```bash
python scripts/versionamiento.py check
python -m unittest discover -s tests -p 'test_versionamiento.py'
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test autenticacion --noinput
DEBUG=false python manage.py check --deploy --tag security --fail-level WARNING
cd frontend_project && npm ci && npm run build
docker compose config -q
docker compose build
docker compose run --rm --no-deps --entrypoint nginx frontend -t
```

### 4.3 Mandatory 4-Gate Pre-Activation Sequence (Before `CHECKOUT_MODE=pending` & `ALLOW_WITHDRAWALS=true`)
1. **Gate 1 — Host `git rm --cached` & Clean Commit/Push Hygiene**:
   - Execute `git rm --cached` for the 19 legacy tracked paths (`db.sqlite3`, test scripts, `reservar_hoy.py`, `scratch/*`, `amazoniaviva/__pycache__/*.pyc`) and `git add -u`, confirm `git ls-files` returns empty for those paths (`documentacion/despliegue-y-operacion.md:11-22`), commit on `docs/mej-005-pagos` per `documentacion/versionamiento.md`, and merge to `main` via PR (never rewriting `main` locally).
   - Execute external credential rotation (Cloudinary, PostgreSQL, SMTP, `SECRET_KEY` + `invalidar_sesiones`, VPS SSH, Docker Hub, Wompi) and coordinate maintenance-window `git-filter-repo` purge per `documentacion/rotacion-y-purga-secretos.md`.
2. **Gate 2 — CI / Staging Validation Pass**:
   - Pass all deferred commands in Section 4.2 (`194` backend tests + `22` versioning tests + `vite build` + `check --deploy --tag security`).
   - Verify perimeter TLS proxy headers (`HSTS`, `X-Content-Type-Options`, `X-Frame-Options`, `CSP`, `X-Forwarded-Proto`), `scheduler` heartbeat (`/tmp/scheduler.heartbeat`), SMTP email verification/password reset delivery, real legal/RNT data at `/api/config/legal/`, `/terminos`, `/privacidad`, and `python manage.py auditar_operaciones`.
3. **Gate 3 — Mandatory 5-Scenario Wompi Sandbox E2E Verification** (`WOMPI_ENVIRONMENT=test`, isolated DB, `documentacion/despliegue-y-operacion.md:112-134`):
   - **S1 (`APPROVED`)**: cart preserved while `Pendiente`; webhook transitions `Pagado`/`Simulado`, clears cart, confirms on `/pago`, persists `Venta` shipping fields.
   - **S2 (`DECLINED` / `ERROR`)**: restores `Productos.stock` + deletes `ReservaFecha`, sets `Fallido`, preserves cart for retry, no success modal.
   - **S3 (`expirar_pedidos`)**: expired pending order transitioned to `Fallido` by 60s `scheduler`, restoring stock and quotas.
   - **S4 (`VOIDED`)**: post-approval void removes order from `/api/liquidacion/saldos/`, restores `Productos.stock`, deletes `ReservaFecha`, sets `'Reembolso'`/`'Reembolsado'`.
   - **S5 (`Revision`)**: late approval webhook on already-expired order marks `Revision` without re-deducting stock or adding withdrawable balance.
4. **Gate 4 — `pg_dump` + Isolated `pg_restore` Backup/Restore Drill** (`documentacion/despliegue-y-operacion.md:74-93`):
   - Confirm `.dump` in `/backups`, restore into isolated `amazonia_restore_drill` via `pg_restore --no-owner --no-privileges`, verify tables (`\dt`) and row counts, and drop `amazonia_restore_drill`.

### 4.4 Recommended Structure & Content for `documentacion/certificacion-produccion.md` (for `worker_m7`)
Create `documentacion/certificacion-produccion.md` (and optionally sync `documentacion/seguridad-implementada.md:32` for `CredentialsThrottle` vs `AuthEmailThrottle`) with:
1. **Encabezado de Versión y Estado de Lanzamiento**: Version (`5.28.1`), branch/commit audited, current verdict (`LISTO PARA STAGING / BLOQUEADO PARA TRÁFICO REAL HASTA COMPLETAR COMPUERTAS EXTERNAS`), and explicit default guard (`CHECKOUT_MODE=disabled`, `ALLOW_WITHDRAWALS=false`).
2. **Matriz de Trazabilidad AC1–AC9**: Table mapping each acceptance criterion (`AC1`..`AC9`) / finding (`P0-01`..`P0-12`, `P1-01`..`P1-10`) to exact implemented files, migrations (`0020`..`0023`), and verification status.
3. **Registro de Validaciones Ejecutadas vs Diferidas**: Exact table showing:
   - Host-verified checks (`versionamiento.py check`, `test_versionamiento.py` 22/22, Python AST 80/80, YAML 4/4, Vue SFC/routes 67/25/69).
   - Host-unavailable checks deferred to CI/staging (`manage.py check`, `makemigrations --check --dry-run`, `test autenticacion` 194 methods, `check --deploy --tag security`, `npm ci && npm run build`, `docker compose config/build`, `nginx -t`) with environment prerequisites (`Python 3.12`, `PostgreSQL 16`, `Node 24`, `Docker`).
4. **Lista de Verificación Pre-Activación (4 Compuertas Obligatorias)** with `[ ]` sign-off checkboxes, owner, command, expected result, and date/evidence fields:
   - Compuerta 1: Higiene Git (`git rm --cached` + `git ls-files` vacío) y rotación/purga (`rotacion-y-purga-secretos.md`).
   - Compuerta 2: CI/Staging (`deploy.yml` `verify`, TLS/CORS/SMTP/RNT, `auditar_operaciones`).
   - Compuerta 3: Wompi Sandbox E2E (los 5 escenarios obligatorios `APPROVED`, `DECLINED/ERROR`, `expirar_pedidos`, `VOIDED`, `Revision`).
   - Compuerta 4: Simulacro `pg_dump` + `pg_restore` en base aislada (`amazonia_restore_drill`).
5. **Secuencia Controlada de Activación y Rollback**: Exact `.env` transitions (`WOMPI_ENVIRONMENT=prod`, `CHECKOUT_MODE=pending`, reconciliation + `ALLOW_WITHDRAWALS=true`), container recreate command (`docker compose up -d --no-build --force-recreate --no-deps backend scheduler`), and pointer to rollback in `documentacion/despliegue-y-operacion.md`.

---

## 5. Verification Method

Run independently from repo root (`/home/patrick/Documentos/Proyectos/Amazonia-Viva`):
1. **Git state & `main` invariance**:
   ```bash
   git branch --show-current
   git rev-parse main
   git ls-files db.sqlite3 create_test_users.py create_test_products.py update_test_products.py enrich_extra_attributes.py temp_views_0891f6b.py scratch autenticacion/management/commands/reservar_hoy.py 'amazoniaviva/__pycache__/*.pyc'
   ```
   Invalidation condition: `git rev-parse main` != `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` or current branch != `docs/mej-005-pagos`.
2. **Local runnable checks**:
   ```bash
   python3 scripts/versionamiento.py check
   python3 -m unittest discover -s tests -v
   ```
   Expected: `Versión consistente: 5.28.1` and `Ran 22 tests ... OK`.
3. **Key file inspections**:
   - Frontend: `frontend_project/src/router/index.js`, `frontend_project/src/utils/safeRedirect.js`, `frontend_project/src/views/NotFound.vue`, `frontend_project/src/components/perfil/VistaPerfilPublico.vue`, `frontend_project/src/components/perfil/VentasProveedor.vue`
   - Backend: `autenticacion/vistas_experiencias.py`, `autenticacion/uploads.py`, `autenticacion/views.py`, `autenticacion/views_productos.py`
   - Infra/CI: `frontend_project/nginx.conf`, `frontend_project/Dockerfile`, `.github/workflows/deploy.yml`
   - Docs: `documentacion/despliegue-y-operacion.md`, `documentacion/seguridad-implementada.md`, `documentacion/rotacion-y-purga-secretos.md`
