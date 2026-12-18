# Hard Handoff Report — `explorer_m7_1` (`M7_validation_certification`, Step a — Oleada 1 AC1–AC3 Audit)

- **Type**: Hard Handoff
- **Milestone**: `M7_validation_certification` (Iteration 1, Step a — Oleada 1 AC1–AC3 & Git/Infra/Data Parity Audit)
- **Timestamp (UTC)**: `2026-12-12T15:52:00Z`
- **Active Branch**: `docs/mej-005-pagos`
- **Protected Branch (`main`)**: `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (verified untouched)

**Core Summary**: AC2 (`STORAGES`, backend `Dockerfile`, `docker-compose.yml`) and AC3 (`Detalles_Venta` FK/constraint/index migrations `0001`–`0023` and `ExportarDespachoProveedorAPIView`) are fully implemented in source/config with zero schema-migration drift. AC1 operational guides, `.gitignore`, and `.dockerignore` are in place and `main` is untouched, while **19 legacy paths** (`db.sqlite3`, 3 `amazoniaviva/__pycache__/*.pyc`, 6 test/temp scripts, and 9 `scratch/` files) remain tracked in `.git/index` (`git ls-files`) due to the read-only `.git` sandbox and require the documented host `git rm --cached` + `git add -u` cleanup prior to push/merge.

---

## 1. Observation

### 1.1 AC1 — Git State, Secrets & Test Scripts

1. **Branch & `main` Reference Integrity** (`git rev-parse main && git branch --show-current`):
   ```text
   8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7
   docs/mej-005-pagos
   ```
2. **Working Tree vs `.git/index` (`git status --short` and `ls -la`)**:
   - Deleted in working tree (` D` in `git status --short`), still staged in `.git/index`:
     - `autenticacion/management/commands/reservar_hoy.py`
     - `create_test_products.py`
     - `create_test_users.py`
     - `enrich_extra_attributes.py`
     - `temp_views_0891f6b.py`
     - `update_test_products.py`
     - `scratch/extract_changelog.py`, `scratch/refactor_views.py`, `scratch/test_axios.js`, `scratch/test_upload.py`, `scratch/test_zip.py`, `scratch/ux-form-audit/before-desktop.png`, `scratch/ux-form-audit/before-mobile.png`, `scratch/ux-form-audit/before-report.json`, `scratch/ux-form-audit/before-tablet.png`
   - Still present on disk **and** still tracked in `.git/index` (absent from `git status --short` because working-tree bytes still match `HEAD`):
     - `db.sqlite3` (`1056768` bytes, `nov 10 13:31`)
     - `amazoniaviva/__pycache__/__init__.cpython-312.pyc` (`165` bytes)
     - `amazoniaviva/__pycache__/urls.cpython-312.pyc` (`1125` bytes)
     - `amazoniaviva/__pycache__/wsgi.cpython-312.pyc` (`663` bytes)
   - Verbatim output of `git ls-files db.sqlite3 create_test_users.py create_test_products.py update_test_products.py enrich_extra_attributes.py temp_views_0891f6b.py scratch autenticacion/management/commands/reservar_hoy.py 'amazoniaviva/__pycache__/*.pyc'` (19 entries):
     ```text
     amazoniaviva/__pycache__/__init__.cpython-312.pyc
     amazoniaviva/__pycache__/urls.cpython-312.pyc
     amazoniaviva/__pycache__/wsgi.cpython-312.pyc
     autenticacion/management/commands/reservar_hoy.py
     create_test_products.py
     create_test_users.py
     db.sqlite3
     enrich_extra_attributes.py
     scratch/extract_changelog.py
     scratch/refactor_views.py
     scratch/test_axios.js
     scratch/test_upload.py
     scratch/test_zip.py
     scratch/ux-form-audit/before-desktop.png
     scratch/ux-form-audit/before-mobile.png
     scratch/ux-form-audit/before-report.json
     scratch/ux-form-audit/before-tablet.png
     temp_views_0891f6b.py
     update_test_products.py
     ```
   - Context from `.agents/teamwork/orchestrator_remediation_gen2/GATE_STATUS.md:16`: `.git` is mounted read-only in this sandbox, so `git rm --cached` and `git add -u` were deferred to outside-sandbox host execution.
3. **`.gitignore` (`/home/patrick/Documentos/Proyectos/Amazonia-Viva/.gitignore`, lines 1–35)**:
   - Lines `7–17`: ignores `__pycache__/`, `*.py[cod]`, `db.sqlite3`, `*.sqlite3*`, `.env`, `.env.*`, `!.env.example`.
   - Lines `22–34`: ignores `scratch/`, `temp_views_*.py`, `output.txt`, `backups/`, `*.dump`, `*.sql`, `*replacements*.txt`, `*.pem`, `*.key`, `staticfiles/`.
4. **`.dockerignore` (`/home/patrick/Documentos/Proyectos/Amazonia-Viva/.dockerignore`, lines 1–36)**:
   - Lines `1–11`: excludes `.git`, `.github`, `.vscode`, `.ecc`, `.agents`, `.env`, `.env.*`, `!.env.example`, `venv`, `env`, `.venv`.
   - Lines `13–24`: excludes `**/__pycache__`, `*.py[cod]`, `*.sqlite3`, `*.sqlite3-*`, `scratch`, `output.txt`, `temp_views_*.py`, `create_test_*.py`, `update_test_*.py`, `enrich_extra_attributes.py`, `autenticacion/management/commands/reservar_hoy.py`, `setup_dev.bat`.
   - Lines `25–34`: excludes `backups`, `*.dump`, `*.sql`, `*replacements*.txt`, `*.pem`, `*.key`, `staticfiles`, `documentacion`, `tests`, `frontend_project/dist`. (Preserves `frontend_project/src/assets/public/amazon_logo.png` used by `vistas_reportes.py:479, 572`.)
5. **Pre-Release Git Cleanup & Historical Secret Rotation/Purge Docs**:
   - `documentacion/despliegue-y-operacion.md:11-23` documents the exact commands:
     ```bash
     git rm --cached db.sqlite3 \
       amazoniaviva/__pycache__/__init__.cpython-312.pyc \
       amazoniaviva/__pycache__/urls.cpython-312.pyc \
       amazoniaviva/__pycache__/wsgi.cpython-312.pyc 2>/dev/null || true
     git add -u
     git ls-files db.sqlite3 create_test_users.py create_test_products.py \
       update_test_products.py enrich_extra_attributes.py temp_views_0891f6b.py \
       scratch autenticacion/management/commands/reservar_hoy.py 'amazoniaviva/__pycache__/*.pyc'
     # Resultado obligatorio: salida vacía
     ```
   - `documentacion/rotacion-y-purga-secretos.md` (lines `1–163`) verifies commits `e99c488` (`2026-02-18`) and `fce7974` (`2026-06-18`) via `git show --stat` (confirmed present in repo history), enforces the rule **rotate externally first, purge via `git-filter-repo` on a `--mirror` clone during a maintenance window, never rewrite `main` in-place during active development** (`lines 5–6, 93`), details rotation for Cloudinary, PostgreSQL, SMTP, Django `SECRET_KEY` + `invalidar_sesiones`, SSH/GitHub Secrets/Docker Hub/Wompi (`lines 38–88`), and specifies `--replace-text /tmp/secret-replacements.txt` + `--invert-paths` for `db.sqlite3`, `*.pyc`, and the removed scripts/scratch (`lines 122–137`).
   - `documentacion/seguridad-implementada.md:9` also documents the `git ls-files` / `git rm --cached` check.

### 1.2 AC2 — `amazoniaviva/settings.py`, `amazoniaviva/Dockerfile`, `docker-compose.yml`

1. **`amazoniaviva/settings.py`**:
   - **Lines 121–132**: Defines `STORAGES`:
     - `'default'`: `'cloudinary_storage.storage.MediaCloudinaryStorage'` when `_CLOUDINARY_CONFIGURED` (`lines 103–106`), else `'django.core.files.storage.FileSystemStorage'`.
     - `'staticfiles'`: `'whitenoise.storage.CompressedManifestStaticFilesStorage'`.
   - **Lines 136–137**: `WhiteNoiseMiddleware` placed immediately after `django.middleware.security.SecurityMiddleware`.
   - **Lines 295–296**: `STATIC_URL = '/static/'`, `STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')`.
   - **Grep check** (`grep -rnE "STATICFILES_STORAGE|WHITENOISE_|DEFAULT_FILE_STORAGE" amazoniaviva/ autenticacion/`): **0 matches** (empty output).
   - `requirements.txt:31, 34`: `whitenoise==6.8.2`, `gunicorn`.
2. **`amazoniaviva/Dockerfile` (lines 1–31)**:
   - **Line 1**: `FROM python:3.12-slim`.
   - **Lines 14–21**: Creates system group/user `appuser`, creates `/app/staticfiles`, `COPY --chown=appuser:appuser . .`, switches to `USER appuser`.
   - **Lines 23–24**: Runs `collectstatic --noinput` as `appuser` with build-only placeholder `SECRET_KEY`.
   - **Lines 28–29**: `HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3` probing `http://127.0.0.1:8000/admin/login/` with `Host` parsed from `ALLOWED_HOSTS` and `X-Forwarded-Proto: https`.
   - **Line 31**: `CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "3", "--timeout", "120", "--max-requests", "1000", "--max-requests-jitter", "100", "--access-logfile", "-", "--error-logfile", "-", "amazoniaviva.wsgi:application"]`.
3. **`docker-compose.yml` (lines 1–204)**:
   - **YAML validation**: `python3 -c "import yaml; data = yaml.safe_load(open('docker-compose.yml')); print('YAML OK, services:', list(data['services'].keys()))"` -> `YAML OK, services: ['frontend', 'backend', 'scheduler', 'backup', 'db']`.
   - **Database isolation (`db`, lines 168–193)**: Uses `postgres:15-alpine`, defines **no `ports:`** (port `5433` completely closed), attached exclusively to `amazoniaviva-network` (`internal: true`, lines `196–198`).
   - **Service `healthcheck` coverage**:
     - `frontend` (`lines 20–25`): `wget -q -O /dev/null http://127.0.0.1:80/ || exit 1`
     - `backend` (`lines 50–62`): Python `urllib.request` probe to `http://127.0.0.1:8000/admin/login/`
     - `scheduler` (`lines 92–97`): `find /tmp/scheduler.heartbeat -mmin -3 | grep -q .`
     - `backup` (`lines 149–154`): `pg_isready ... && [ -d /backups ]`
     - `db` (`lines 180–185`): `pg_isready -h 127.0.0.1 -U "$$POSTGRES_USER" -d "$$POSTGRES_DB"`
   - **`backup` (`lines 113–165`)**: `postgres:15-alpine`, atomic `pg_dump -h db -p 5432 -U "$$POSTGRES_USER" -d "$$POSTGRES_DB" -Fc -Z 6 -f "$$TMP"` -> `mv "$$TMP" "$$TARGET"`, retention `BACKUP_RETENTION_DAYS:-14`, interval `BACKUP_INTERVAL_SECONDS:-86400`, volume `postgres_backups:/backups`. (Note: `.env.example:10-25` documents `POSTGRES_*` and `BACKUP_*`.)
   - **`scheduler` (`lines 69–110`)**: Runs `python manage.py expirar_pedidos` every 60s (`sleep 60 & wait $$!`, `trap 'exit 0' TERM INT`), touches `/tmp/scheduler.heartbeat`, `no-new-privileges:true`, `cap_drop: ALL`. `autenticacion/management/commands/expirar_pedidos.py:13-22` queries `Venta.objects.filter(estado_pago='Pendiente', vence_en__lte=timezone.now())` and calls `liberar_pedido(pk)`.

### 1.3 AC3 — `Detalles_Venta` Migrations, Constraints & `ExportarDespachoProveedorAPIView`

1. **Migration DAG & Topological Parity (`autenticacion/migrations/0001_initial.py` .. `0023_detalles_venta_entregado_en.py`)**:
   - AST graph check across all 24 migration files:
     ```text
     Leaves: ['0023_detalles_venta_entregado_en'] Missing: []
     Ordered count: 24 First: 0001_initial Last: 0023_detalles_venta_entregado_en
     ```
   - `0020_detalles_venta_fk_constraints_indices.py` (`331` lines) transitions `Detalles_Venta` from integer columns (`0001_initial.py:262-272`) in 6 ordered phases:
     - Lines `102–111`: `AlterField` allowing `null=True` on `producto` and `paquete`.
     - Line `113` (`limpiar_datos_previos`, lines `8–85`): converts sentinel `<= 0` and orphan `producto`/`paquete` IDs to `None`; cleans invalid `Items`, deduplicates `Favoritos`, deduplicates `ExperienciaCalificacion`.
     - Lines `115–138`: `AlterField` converting `Detalles_Venta.producto` (`db_column='producto'`, `on_delete=PROTECT`, `related_name='detalles_venta'`) and `Detalles_Venta.paquete` (`db_column='paquete'`, `on_delete=PROTECT`, `related_name='detalles_venta'`) to `ForeignKey`.
     - Lines `140–185`: `on_delete=PROTECT` on `Venta.usuario`, `SolicitudRetiro.usuario`, `PaqueteTuristico.agencia`, `Productos.categorias`, `Productos.proveedor`.
     - Lines `187–230`: 11 indexes (`idx_productos_disp_catalogo`, `idx_paquete_activo_tipo`, `idx_venta_estado_pago_vence`, `idx_venta_usuario_fecha`, `idx_venta_estado_pago`, `idx_detalles_venta_estado`, `idx_detalles_prod_estado`, `idx_detalles_paq_estado`, `idx_reservafecha_paq_fecha`, `idx_retiro_usuario_estado`, `idx_retiro_fecha`).
     - Lines `232–329`: 18 constraints including `productos_stock_no_negativo` (`stock >= 0`), `productos_precio_no_negativo`, `paqueteturistico_precio_no_negativo`, `paqueteturistico_capacidad_positiva`, `items_cantidad_positiva`, `items_precio_no_negativo`, `items_producto_o_paquete_exclusivo`, `favorito_unico_usuario_producto`, `favorito_unico_usuario_paquete`, `favorito_producto_o_paquete_exclusivo`, `venta_total_no_negativo`, `detalles_venta_cantidad_positiva` (`cantidad > 0`), `detalles_venta_precio_no_negativo` (`precio_unitario >= 0`), `detalles_venta_un_solo_tipo`, `reservafecha_cantidad_positiva`, `exp_calificacion_unica_detalle`, `exp_calificacion_puntuacion_1_5`, `solicitud_retiro_monto_positivo`.
   - `0021_venta_envio_campos.py` (5 `envio_*` fields on `Venta`), `0022_usuario_verificacion_terminos_docs.py` (verification/terms/admin-doc fields + `idx_usuario_email_verificado`), and `0023_detalles_venta_entregado_en.py` (`Detalles_Venta.entregado_en`).
   - **AST Constraint & Index Parity Check (`autenticacion/models.py` vs `autenticacion/migrations/`)**:
     ```text
     Model constraints - Mig constraints: []
     Mig constraints - Model constraints: []
     Model indexes - Mig indexes: []
     Mig indexes - Model indexes: []
     Total constraints: 25 Total indexes: 12
     ```
     (`Detalles_Venta` at `autenticacion/models.py:526-565`; `Productos` at `410-433`.)
2. **`ExportarDespachoProveedorAPIView` (`autenticacion/vistas_reportes.py:173-328`)**:
   - `detalles_ids` branch (`lines 206–214`): filters `Detalles_Venta.objects.filter(id__in=detalles_ids, producto__proveedor_id=request.user.pk, venta__estado_pago='Pagado')` and `.select_related('venta', 'venta__usuario', 'producto')`.
   - `mes` branch (`lines 237–246`) & `fecha` branch (`lines 257–265`): filter `producto=producto` + `.select_related('venta', 'venta__usuario', 'producto')`.
   - `line 289`: reads `det.producto.nombre`.
   - Covered by `DataIntegrityAndReportsTests` (`autenticacion/tests.py:1699-1910`, specifically `test_detalles_venta_foreign_keys_select_related_and_un_solo_tipo`, `test_check_constraints_reject_negative_or_invalid_values`, `test_on_delete_protect_preserves_financial_and_catalog_history`, `test_exportar_despacho_proveedor_xls_pdf_csv_y_escape_xml`).

### 1.4 Versioning Check & Non-Blocking Doc Sync Note
- `python3 scripts/versionamiento.py check` -> `Versión consistente: 5.28.1` (exit `0`).
- `documentacion/seguridad-implementada.md:32` still phrases `CredentialsThrottle` as `"cuando REMOTE_ADDR es privado o loopback"`, whereas `M6a` Iteration 3 (`autenticacion/throttles.py:10-23, 76`) switched to explicit `_TRUSTED_PROXY_NETWORKS` / `_is_trusted_proxy_ip(remote_ip)` (noted in `PROJECT.md:51` for `M7`).

---

## 2. Logic Chain

1. **AC1**: From Obs 1.1(1)–(5), `main` is strictly preserved at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`, `.gitignore` and `.dockerignore` block `db.sqlite3`, test/scratch scripts, and `__pycache__` from future commits and Docker production images, and `rotacion-y-purga-secretos.md` + `despliegue-y-operacion.md` provide complete rotation/purge procedures for `fce7974` and `e99c488`. However, Obs 1.1(2) shows 19 paths remain in `.git/index` solely because `.git` is read-only in this sandbox; therefore AC1 requires executing `git rm --cached` + `git add -u` on the host before pushing/merging `docs/mej-005-pagos`.
2. **AC2**: From Obs 1.2(1)–(3), `amazoniaviva/settings.py` uses `STORAGES` with zero `STATICFILES_STORAGE` legacy dependencies, `amazoniaviva/Dockerfile` performs `collectstatic` as non-root `appuser` and launches 3 Gunicorn workers with `--timeout 120` and `HEALTHCHECK`, and `docker-compose.yml` parses cleanly via `yaml.safe_load`, closes port `5433`, isolates `db` on an internal network, includes `HEALTHCHECK` on all 5 services, runs `pg_dump` backups, and executes `expirar_pedidos` every 60s. AC2 is code/config complete, pending Docker build/compose runtime verification in CI/staging.
3. **AC3**: From Obs 1.3(1)–(2), the 24 migrations form an unbroken linear/merged DAG to `0023_detalles_venta_entregado_en`, `0020` safely cleans legacy integers before converting `Detalles_Venta.producto`/`paquete` to `ForeignKey` with `PROTECT`, all 25 constraints and 12 indexes in `models.py` match the migrations with 0 diff, and `ExportarDespachoProveedorAPIView` uses valid FK lookups (`producto__proveedor_id`, `select_related('producto')`, `det.producto.nombre`) eliminating `FieldError`. Live execution of `makemigrations --check --dry-run` and `DataIntegrityAndReportsTests` remains pending in Python 3.12 + Django 6.0.2 + PostgreSQL CI/staging.

---

## 3. Caveats

- **Read-only `.git` index in sandbox**: `git ls-files` still lists 19 paths (`db.sqlite3`, 3 `.pyc`, 6 scripts, 9 `scratch/` files) until `git rm --cached` and `git add -u` are executed on the host outside the sandbox.
- **Django / PostgreSQL / Docker absent on host**: `python3` (`3.14.10`) has no `django` installed (`ModuleNotFoundError: No module named 'django'`), and `docker`/`postgres` runtime checks were not executed here; runtime parity of AC2 and AC3 relies on static/AST inspection until executed in CI (`deploy.yml`) or Docker/staging.

---

## 4. Conclusion & Recommendations for `worker_m7`

1. **Create `documentacion/certificacion-produccion.md`** (and link it from `README.md` / `documentacion/despliegue-y-operacion.md` if appropriate) containing an auditable AC1–AC9 certification matrix and pre-launch release gate checklist covering for AC1–AC3:
   - **Pre-push Host Git Index Gate (AC1)**: exact `git rm --cached db.sqlite3 amazoniaviva/__pycache__/*.pyc` + `git add -u` + `git ls-files ...` empty-output verification on `docs/mej-005-pagos` (preserving `main` `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` until coordinated PR/merge), plus post-launch maintenance-window credential rotation & `git-filter-repo` purge of `fce7974`/`e99c488` per `documentacion/rotacion-y-purga-secretos.md`.
   - **CI / Staging Django & Docker Gate (AC2 & AC3)**:
     - `python manage.py check`
     - `python manage.py makemigrations --check --dry-run`
     - `DEBUG=false python manage.py check --deploy --tag security --fail-level WARNING`
     - `python manage.py test autenticacion --noinput` (verifying `DataIntegrityAndReportsTests` on PostgreSQL)
     - `docker compose config --quiet`, `docker build -f amazoniaviva/Dockerfile .` (confirming `collectstatic`, `appuser`, `.dockerignore` exclusion of `db.sqlite3`/test scripts), and `docker compose up -d` verifying 5 `healthy` services + `scheduler` `expirar_pedidos` heartbeat.
   - **Mandatory `pg_dump` / `pg_restore` Drill Gate (AC2)**: step-by-step isolated restore drill into `amazonia_restore_drill` (per `documentacion/despliegue-y-operacion.md:78-93`), verifying non-empty `.dump`, `pg_restore --no-owner --no-privileges` exit `0`, critical row/table integrity (`autenticacion_venta`, `autenticacion_detalles_venta`, `autenticacion_productos`), and `DROP DATABASE amazonia_restore_drill` before enabling `CHECKOUT_MODE=pending` or `ALLOW_WITHDRAWALS=true`.
2. **Minor Doc Sync (`documentacion/seguridad-implementada.md:32`)**: update `"cuando REMOTE_ADDR es privado o loopback"` to reflect explicit trusted proxy CIDRs (`_TRUSTED_PROXY_NETWORKS` / `_is_trusted_proxy_ip` in `autenticacion/throttles.py:10-23, 76`).

---

## 5. Verification Method

1. **Host Verification (runnable now)**:
   - `git rev-parse main` == `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`; `git branch --show-current` == `docs/mej-005-pagos`.
   - `python3 -c "import yaml; yaml.safe_load(open('docker-compose.yml'))"` exits `0`.
   - `grep -rnE "STATICFILES_STORAGE|WHITENOISE_|DEFAULT_FILE_STORAGE" amazoniaviva/ autenticacion/` returns empty output.
   - AST constraint/index parity script comparing `autenticacion/models.py` and `autenticacion/migrations/[0-9]*.py` reports `0` differences (`Total constraints: 25 Total indexes: 12`) and `Leaves: ['0023_detalles_venta_entregado_en'] Missing: []`.
   - `python3 scripts/versionamiento.py check` outputs `Versión consistente: 5.28.1`.
2. **Outside-Sandbox / CI Verification**:
   - Host `git ls-files db.sqlite3 create_test_users.py create_test_products.py update_test_products.py enrich_extra_attributes.py temp_views_0891f6b.py scratch autenticacion/management/commands/reservar_hoy.py 'amazoniaviva/__pycache__/*.pyc'` returns empty output after `git rm --cached` + `git add -u`.
   - CI/Docker Python 3.12 + PostgreSQL: `python manage.py check`, `python manage.py makemigrations --check --dry-run`, `DEBUG=false python manage.py check --deploy --tag security --fail-level WARNING`, `python manage.py test autenticacion --noinput`.
3. **Invalidation Conditions**:
   - `git rev-parse main` != `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`.
   - `makemigrations --check --dry-run` detects unmigrated changes or `DataIntegrityAndReportsTests` fails in PostgreSQL CI.
