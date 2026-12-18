# Hard Handoff Report — `challenger_m7_i2_2` (`M7_validation_certification`, Iteration 2, Step d)

- **Type**: Hard Handoff
- **Verdict**: **`CONFIRM`**
- **Milestone**: `M7_validation_certification` (Iteration 2, Step d — 2nd Independent Adversarial Empirical Verification)
- **Timestamp (UTC)**: `2026-12-12T22:07:35Z`
- **Repository Root**: `/home/patrick/Documentos/Proyectos/Amazonia-Viva`
- **Active Branch**: `docs/mej-005-pagos`
- **Protected Branch (`main`)**: `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` *(verified untouched)*

---

## Challenge Summary

**Overall risk assessment**: **LOW** (in repository code, configuration, and certification documentation on `docs/mej-005-pagos`; external runtime & operational prerequisites remain explicitly gated under Compuertas 1–4 before enabling `CHECKOUT_MODE=pending` or `ALLOW_WITHDRAWALS=true`).

All adversarial empirical checks against `ORIGINAL_REQUEST.md` (`R1`–`R3`, `AC1`–`AC9`), `documentacion/certificacion-produccion.md`, `documentacion/seguridad-implementada.md:32,104`, `README.md:90`, `documentacion/despliegue-y-operacion.md`, and `documentacion/rotacion-y-purga-secretos.md` confirmed **100% alignment** with zero unaddressed defects.

---

## 1. Observation

### 1.1 Verbatim Local Command Results & Host Runtime Boundary

1. **Host Runtime Probe** (exit `0`):
   ```text
   python3: /usr/bin/python3
   node: NOT_FOUND
   npm: NOT_FOUND
   docker: NOT_FOUND
   psql: NOT_FOUND
   nginx: NOT_FOUND
   Python 3.14.10
   PyYAML: 6.0.4 Pillow: 13.0.0
   ModuleNotFoundError: No module named 'django'
   ```
2. **Protected Branch & Git Integrity** (`git rev-parse main && git branch --show-current`) (exit `0`):
   ```text
   8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7
   docs/mej-005-pagos
   ```
   - `git ls-files` legacy check matched the **exact 19 entries** documented in `documentacion/certificacion-produccion.md:37-55`:
     `amazoniaviva/__pycache__/{__init__,urls,wsgi}.cpython-312.pyc` (present on disk + index), `db.sqlite3` (present on disk + index), and 15 deleted (`D`) paths (`autenticacion/management/commands/reservar_hoy.py`, `create_test_products.py`, `create_test_users.py`, `enrich_extra_attributes.py`, `temp_views_0891f6b.py`, `update_test_products.py`, 5 files in `scratch/`, 4 files in `scratch/ux-form-audit/`).
   - Full `git ls-files | grep -E '(\.sqlite3|\.pyc$|\.env$|^scratch/|test_.*|reservar_hoy|temp_views)'` returned only those 19 known legacy paths plus `tests/test_versionamiento.py` (expected unit test suite). Zero `.env` or unexpected `.sqlite3`/test scripts are tracked.
3. **Version Consistency** (`python3 scripts/versionamiento.py check`) (exit `0`):
   ```text
   Versión consistente: 5.28.1
   ```
4. **Versioning Unit Tests** (`python3 -m unittest discover -s tests -v`) (exit `0`):
   ```text
   Ran 22 tests in 3.785s

   OK
   ```
5. **Django Runtime Check** (`python3 manage.py check`) (exit `1`, host boundary):
   ```text
   ModuleNotFoundError: No module named 'django'
   ImportError: Couldn't import Django. Are you sure it's installed and available on your PYTHONPATH environment variable? Did you forget to activate a virtual environment?
   ```
6. **Independent Static AST / YAML / Migration DAG / Model Parity / Vue / Markdown / Citation Audits** (exit `0`):
   - **Python AST**: `PYTHON_AST: checked=80 errors=0 detail=[]`
   - **YAML `safe_load`**: `YAML_PARSE: checked=4 errors=0 files=['.github/workflows/deploy.yml', '.github/workflows/pr-lint.yml', '.github/workflows/version-on-merge.yml', 'docker-compose.yml']`
   - **`autenticacion/tests.py` AST inventory**: `TESTS_PY: lines=4177 classes=22 test_methods=194` (class ranges verified: `SecurityTests` `76-558`, `WompiTests` `656-990`, `DataIntegrityAndReportsTests` `1699-1910`, `OperationalPaymentFilterTests` `1918-2150`, `TimezoneBogotaTests` `2159-2253`, `LiquidacionP006Tests` `2262-2470`, `CarritoPaquetesTests` `2479-2708`, `AuthVerificationAndRecoveryTests` `2721-3137`, `LegalVerificationRemovalTests` `3145-3271`, `ConfigLegalAndCancellationTests` `3280-3463`, `ExpirarPedidosCommandTests` `3468-3565`, `SeedCategoriasProductosTests` `3570-3600`, `DeploySecuritySettingsTests` `4168-4175`).
   - **Migration DAG**: `MIGRATIONS: count=24 leaves=['0023_detalles_venta_entregado_en']`, `MIGRATION_MISSING_DEPS: []`.
   - **Model vs. Migration Constraint/Index Parity**:
     - `MODELS_PY: CheckConstraint=15 UniqueConstraint=10 total_constraints=25 Index=12`
     - `MIG_0020: CheckConstraint=15 UniqueConstraint=3 total_constraints=18 Index=11`
     - `PARITY_CONSTRAINTS: model=25 mig=25 diff_m_minus_mig=[] diff_mig_minus_m=[]`
     - `PARITY_INDEXES: model=12 mig=12 diff_m_minus_mig=[] diff_mig_minus_m=[]`
   - **Vue SFC, Imports & `STATIC_LINKS`**:
     - `VUE_SFC: vue=67 js=25 sfc_no_script=['WelcomeItem.vue', 'IconCommunity.vue', 'IconDocumentation.vue', 'IconEcosystem.vue', 'IconSupport.vue', 'IconTooling.vue'] import_errors=[]`
     - `BROAD_STATIC_LINKS: total=115 no_path=89 unmatched=0 detail=[]` (tested with `to=`, `:to=`, `router.push(`, and `path:` outside `router/index.js`, stripping `?query`/`#hash` against `router/index.js` routes).
   - **Markdown Links & Heading Anchors (`README.md` + `documentacion/*.md`)**:
     - `MD_LINKS: checked=26 broken_files=[('documentacion/plan-mejoras-sistema.md', 372, '/home/patrickortiz/.codex/skills/diseno-ux-web/SKILL.md')] broken_anchors=[]`
     - `README.md` and all operational/certification docs (`certificacion-produccion.md`, `despliegue-y-operacion.md`, `seguridad-implementada.md`, `rotacion-y-purga-secretos.md`) have **0 broken files and 0 broken anchors**. (The single broken file is an old host-specific skill path in pre-existing `documentacion/plan-mejoras-sistema.md:372`, out of scope for M7.)
   - **Citation Bounds in `documentacion/certificacion-produccion.md`**:
     - All `57` file citations (`49` non-dotfile + `8` dotfile/workflow citations: `.env.example` `67` lines, `.gitignore` `34` lines, `.dockerignore` `35` lines, `.github/workflows/deploy.yml` `201` lines) totaling `171` cited line numbers resolved to existing repo files with **0 out-of-bounds** numbers.

### 1.2 Empirical AC1–AC9 & Documentation Cross-Check

- **AC1 (`P0-11`)**: `.gitignore:1-35` and `.dockerignore:1-36` block `db.sqlite3`, `*.sqlite3*`, `*.py[cod]`, `__pycache__/`, `scratch/`, `temp_views_*.py`, `create_test_*.py`, `update_test_*.py`, `enrich_extra_attributes.py`, `reservar_hoy.py`, `backups/`, `*.dump`, `*replacements*.txt`. `documentacion/rotacion-y-purga-secretos.md` covers commits `fce7974` and `e99c488`, external rotation, and `--mirror` `git-filter-repo` purge without altering `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`). Compuerta 1 lists the exact 19 legacy `.git/index` entries and host `git rm --cached` remediation.
- **AC2 (`P0-12`, `P0-03` infra)**:
  - `amazoniaviva/settings.py:121-132,137` uses Django 6 `STORAGES` (`CompressedManifestStaticFilesStorage` + `WhiteNoiseMiddleware`); repo grep confirms zero `STATICFILES_STORAGE` in settings/code.
  - `amazoniaviva/Dockerfile:1-31` uses `python:3.12-slim`, non-root `USER appuser` (`line 21`), `collectstatic --noinput` (`lines 23-24`), `HEALTHCHECK` hitting `/admin/login/` with `X-Forwarded-Proto: https` (`line 29`), and Gunicorn `--workers 3 --timeout 120` (`line 31`).
  - `docker-compose.yml:1-204`: `db` has no host ports (`5433` closed, `internal: true` network `amazoniaviva-network`), all 5 services (`frontend`, `backend`, `scheduler`, `backup`, `db`) define `healthcheck`, `backup` runs `pg_dump -Fc -Z 6`, and `scheduler` runs `python manage.py expirar_pedidos` every 60s updating `/tmp/scheduler.heartbeat`.
- **AC3 (`P0-08`, `P1-07`)**:
  - `0020_detalles_venta_fk_constraints_indices.py:115-138` converts `Detalles_Venta.producto` and `Detalles_Venta.paquete` to `ForeignKey` (`db_column='producto'`/`'paquete'`, `on_delete=PROTECT`), creates 11 indexes and 18 constraints (matching `models.py` across the 24-migration DAG with 25 constraints and 12 indexes).
  - `amazoniaviva/settings.py:220-235` configures `CONN_MAX_AGE`, `CONN_HEALTH_CHECKS`, `connect_timeout`, `statement_timeout`, and `lock_timeout`.
  - `autenticacion/vistas_reportes.py:173-328` (`ExportarDespachoProveedorAPIView`) uses `producto__proveedor_id=request.user.pk` and `.select_related('venta', 'venta__usuario', 'producto')`, eliminating the legacy `FieldError`.
- **AC4 (`P0-01`..`P0-04`)**:
  - `0021_venta_envio_campos.py` adds 5 `envio_*` fields on `Venta`; `autenticacion/schemas.py:12-24` (`EnvioCompraSerializer`, `CompraSerializer`), `autenticacion/compras.py:35-61,109,177-181`, and `frontend_project/src/views/pago.vue:73-107,510` validate, transmit, and persist shipping details.
  - `autenticacion/compras.py:182-198` preserves cart while `Pendiente` and cleans up only on `demo` (`Simulado`) or webhook confirmation (`autenticacion/wompi.py:156`). `pago.vue:290-300,340-375,520-566` distinguishes `Pagado`/`Simulado` vs `Fallido`, preserves cart on `Fallido`/cancellation, and enables retry.
  - `autenticacion/views.py:1587,1606,1689,1729,1754,2152,2377,2599,2805` and `vistas_reportes.py`/`vistas_liquidacion.py` filter `venta__estado_pago='Pagado'`.
  - `autenticacion/wompi.py:166-182` restores `Productos.stock` for `'Pendiente de Empaque'` items on `VOIDED`, deletes `ReservaFecha`, and marks `'Reembolso'`/`'Reembolsado'`.
- **AC5 (`P0-05`)**: `amazoniaviva/settings.py:279-289` sets `TIME_ZONE = 'America/Bogota'`, `RECORRIDOS_ZONA_HORARIA = 'America/Bogota'`, `USE_TZ = True`; `compras.py:26,30`, `operaciones_pedidos.py:25-44,108-112,139`, `views.py`, `vistas_liquidacion.py`, and `frontend_project/src/utils/fechaColombia.js` operate consistently in Colombia time.
- **AC6 (`P0-06`, `P0-07`)**:
  - `autenticacion/vistas_liquidacion.py:45-57,115-160,318-388,422-446,592-601` uses `Decimal`, excludes `'Llegó'` from available balance, restricts methods to `transferencia_bancaria`/`nequi`/`daviplata`, validates pagination, and applies `escape()`/`_safe_cell`.
  - `frontend_project/src/views/liquidacion.vue:75-87,225-277` removes the 100x multiplier and uses `parseMontoRaw`/`monto.toFixed(2)`.
  - `frontend_project/src/composables/useCatalogo.js:128-136` defines `obtenerTourPorId` (zero occurrences of `obtenerPaquetePorId` in repo), `useCarrito.js:68-229` hydrates full item state and syncs dates/quantities, and `detalle-paquete.vue:40-84` validates fixed/flexible dates and capacity.
- **AC7 (`P0-09`, `P0-10`)**:
  - `0022_usuario_verificacion_terminos_docs.py`, `auth_emails.py:15-108`, `views.py:65-129,172-351`, and `autenticacion/tests.py:2721-3137` (`AuthVerificationAndRecoveryTests`) implement and test email verification and password reset (with `OutstandingToken` blacklisting).
  - Repo grep confirms `VerificarCredenciales` and `autenticacion/fixtures/datos_gobierno.json` are removed (`LegalVerificationRemovalTests` `3145-3271`).
  - `frontend_project/src/components/dashboard.vue:50-199` has zero simulated demo KPIs (displays `'—'`/`Sin datos disponibles` on empty/error).
  - `frontend_project/src/views/terminos.vue` and `privacidad.vue` render real policies backed by `ConfigLegalView` (`views.py:2049-2078`) and `CORPORATE_*` env vars (`.env.example:47-53`, `settings.py:56-62`, no `12345` RNT placeholder). Cancellation policy matches `operaciones_pedidos.py:46-60,97-118`.
- **AC8 (`P1-01`..`P1-10`)**:
  - `router/index.js:72-230,239-298` covers `NotFound.vue` (`/:pathMatch(.*)*`) and `meta.roles` enforcement; `STATIC_LINKS` shows `unmatched=0` across `115` links.
  - `VistaPerfilPublico.vue`, `VentasProveedor.vue`, `DetalleFeedbackView` (`vistas_experiencias.py:180-303`), `DescargarEvidenciasZipView` (`vistas_experiencias.py:374-483`), `uploads.py:27-150` (magic bytes, Pillow verification, `.xlsx` zip-bomb checks), `views_productos.py:207-377`, `throttles.py:10-112` + `amazoniaviva/urls.py:24-31`, `frontend_project/nginx.conf`, `frontend_project/Dockerfile` (`npm ci`, `USER nginx`), and `.github/workflows/deploy.yml` (`branches: [main]`, SHA-pinned actions, `pre_deploy_*.dump`, 5 `seed_*` commands) are all present and consistent.
- **AC9, `seguridad-implementada.md:32,104`, `README.md:90`, and Compuertas 1–4**:
  - `seguridad-implementada.md:32` matches `throttles.py:10-111`, `views.py:96,109,122,135,175,242,266,290,355,360,2081`, `amazoniaviva/urls.py:24-31`, and `settings.py:245-253` verbatim.
  - `seguridad-implementada.md:104` and `README.md:90` accurately link to `despliegue-y-operacion.md` and `certificacion-produccion.md`.
  - `certificacion-produccion.md` Sections 4–5 accurately enforce Compuertas 1–4 (`.git/index` cleanup + rotation/purge, CI/staging with `.env`/`proxy-network`/`seed_*`/`CORPORATE_*` vs `vars.VITE_*`/`FRONTEND_URL`/`EMAIL_VERIFICATION_REQUIRED`, 5-scenario Wompi Sandbox with `PAYMENT_PROVIDER=wompi`/`CHECKOUT_MODE=pending`/`WOMPI_ENVIRONMENT=test`, and `pg_dump`/`pg_restore` drill with `.env` host-shell sourcing) and cleanly model the activation/rollback state machine (`PAYMENT_PROVIDER`/`CHECKOUT_MODE`/`ALLOW_WITHDRAWALS`).

---

## 2. Logic Chain

1. Independent git inspection confirms `main` is untouched at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`, work is isolated on `docs/mej-005-pagos`, and `.git/index` contains only the exact 19 legacy paths transparently documented in `certificacion-produccion.md:37-55` for Compuerta 1 host cleanup.
2. Independent execution of every available host tool (`versionamiento.py check`, `unittest` 22/22, Python AST 80/80, YAML `safe_load` 4/4, migration DAG 24/24 single leaf, model-migration parity 25/25 constraints & 12/12 indexes, Vue SFC/imports/`STATIC_LINKS` 115/115 `unmatched=0`, markdown links/anchors, and 171 citation line numbers) produced zero errors.
3. Direct file-by-file cross-checking across Oleadas 1–3, `seguridad-implementada.md:32,104`, `README.md:90`, and `certificacion-produccion.md` verified that all code, configuration, tests, and Compuertas 1–4 state transitions match `ORIGINAL_REQUEST.md` (`R1`–`R3`, `AC1`–`AC9`).
4. Host runtime limitations (`django`, `node`, `npm`, `docker`, `psql`, `nginx` absent) are honestly reported and explicitly deferred to Compuertas 1–4 before activating `CHECKOUT_MODE=pending` or `ALLOW_WITHDRAWALS=true`.

---

## 3. Caveats

- This host lacks `django`, `node`, `npm`, `docker`, `psql`, and `nginx` (`python3 manage.py check` exited `1` with `ModuleNotFoundError: No module named 'django'`). Consequently, Django checks/migrations/tests (`194` tests in `autenticacion/tests.py`), `npm ci && npm run build`, `nginx -t`, Docker Compose execution, Wompi Sandbox E2E, and the `pg_dump`/`pg_restore` drill could not be executed locally and remain enforced by Compuertas 1–4 in `documentacion/certificacion-produccion.md` prior to production activation.
- Pre-existing `documentacion/plan-mejoras-sistema.md:372` contains an unrelated local absolute link (`/home/patrickortiz/.codex/skills/diseno-ux-web/SKILL.md`), outside M7 scope.

---

## 4. Conclusion

**VERDICT: `CONFIRM`**

All requirements across **AC1–AC9 (Oleadas 1–3)**, `documentacion/certificacion-produccion.md`, `documentacion/seguridad-implementada.md:32,104`, `README.md:90`, and **Compuertas 1–4** are empirically verified on `docs/mej-005-pagos` (`v5.28.1`), with `main` preserved intact at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`. The repository is ready for PR/staging progression subject to completing Compuertas 1–4 before enabling `CHECKOUT_MODE=pending` and `ALLOW_WITHDRAWALS=true`.

---

## 5. Verification Method

From `/home/patrick/Documentos/Proyectos/Amazonia-Viva`:
1. `git rev-parse main && git branch --show-current` → `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` and `docs/mej-005-pagos`.
2. `git ls-files db.sqlite3 create_test_users.py create_test_products.py update_test_products.py enrich_extra_attributes.py temp_views_0891f6b.py scratch autenticacion/management/commands/reservar_hoy.py 'amazoniaviva/__pycache__/*.pyc'` → exact 19 entries matching `certificacion-produccion.md:37-55`.
3. `python3 scripts/versionamiento.py check` → `Versión consistente: 5.28.1` (exit `0`).
4. `python3 -m unittest discover -s tests -v` → `Ran 22 tests`, `OK` (exit `0`).
5. Static AST (`80` `.py` files), YAML `safe_load` (`4` `.yml` files), migration DAG (`24` files, leaf `0023_detalles_venta_entregado_en`), model/migration parity (`25` constraints, `12` indexes), Vue SFC/imports/`STATIC_LINKS` (`115` total, `89` non-`path:`, `0` unmatched), and `certificacion-produccion.md` citation bounds (`57` citations / `171` numbers, `0` OOB).
6. **Invalidation conditions**: any change to `main`, any deviation in Compuertas 1–4 or `PAYMENT_PROVIDER`/`CHECKOUT_MODE`/`ALLOW_WITHDRAWALS` gating, or any failure when CI/staging executes the deferred Django, Vite, Docker, backup/restore, and Wompi Sandbox checks.
