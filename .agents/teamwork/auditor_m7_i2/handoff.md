# Hard Handoff Report — Forensic Integrity Audit (`auditor_m7_i2`, `M7_validation_certification` I1 + I2)

- **Type**: Hard Handoff
- **Milestone**: `M7_validation_certification` (Iteration 1 + Iteration 2, Step e — Forensic Integrity Audit)
- **Timestamp (UTC)**: `2026-12-12T22:10:05Z`
- **Repository Root**: `/home/patrick/Documentos/Proyectos/Amazonia-Viva`
- **Active Branch**: `docs/mej-005-pagos` (`5a6ba920cc6c105ab5851c0b534e17f3736f7ae8`)
- **Protected Branch (`main`)**: `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` *(verified untouched)*
- **Integrity Mode (from `ORIGINAL_REQUEST.md`)**: `development` (Development Mode)

---

## Forensic Audit Report

**Work Product**: `documentacion/certificacion-produccion.md`, `documentacion/seguridad-implementada.md:32,104`, `README.md:90`, and Oleadas 1–3 safeguards on `docs/mej-005-pagos` (`v5.28.1`)  
**Profile**: General Project (`development` mode)  
**Verdict**: **CLEAN**

### Phase Results
- **Protected Branch & Git Integrity**: **PASS** — `git rev-parse main` == `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`, `git branch --show-current` == `docs/mej-005-pagos`, `git log -n 3 main` intact (`8702a23` `v5.28.1`), and `.git/index` legacy entries == exact `19` paths matching `documentacion/certificacion-produccion.md:37-55` verbatim (zero hidden `.env` or unexpected `.sqlite3`/test scripts tracked).
- **Pre-Populated Artifact Detection**: **PASS** — `find . -not -path './.git/*' -not -path './.agents/*' -not -path './frontend_project/node_modules/*' \( -name '*.log' -o -name '*result*' -o -name '*output*' \)` returned `0` files.
- **Exclusive Ownership & Work Product Authenticity (`worker_m7` + `worker_m7_i2`)**: **PASS** — `find ... -newer documentacion/seguridad-implementada.md` confirms only `README.md` (`10:53:58`) and `documentacion/certificacion-produccion.md` (`16:56:24`) were modified/created after `seguridad-implementada.md` (`10:53:57`), proving `worker_m7_i2` exclusively modified `documentacion/certificacion-produccion.md` during Iteration 2. `seguridad-implementada.md:32,104` matches `autenticacion/throttles.py:10-23,76` and `views.py`, and `README.md:90` links `documentacion/certificacion-produccion.md`.
- **Honest Host Runtime Absence Disclosure**: **PASS** — Independent probe confirms `python3` (`/usr/bin/python3`, `3.14.10`, `PyYAML 6.0.4`, `Pillow 13.0.0`), while `node`, `npm`, `docker`, `psql`, `nginx` are `NOT_FOUND` and `django`, `rest_framework`, `psycopg`, `psycopg2` raise `ModuleNotFoundError`. `python3 manage.py check` exits `1` with `ModuleNotFoundError: No module named 'django'`. Both `documentacion/certificacion-produccion.md` (Section 3.1–3.2, Compuertas 1–4) and worker handoffs disclose this honestly without fabricating runtime passes.
- **Independent Test & Static Audit Re-Execution**: **PASS** — `python3 scripts/versionamiento.py check` (`Versión consistente: 5.28.1`, exit `0`); `python3 -m unittest discover -s tests -v` (`Ran 22 tests in 5.572s`, `OK`, exit `0`); Python AST (`80` files, `0` errors); YAML `safe_load` (`4` files, `0` errors); `autenticacion/tests.py` AST (`4,177` lines, `22` classes, `194` test methods); migration DAG (`24` files, root `0001_initial`, single leaf `0023_detalles_venta_entregado_en`, `0009` merging `0006` & `0008`); model-vs-migration parity (`25` constraints, `12` indexes, `0` diff); Vue SFC/imports/`STATIC_LINKS` (`67` `.vue`, `25` `.js`, `0` import errors, `115` total / `89` non-`path:` links, `0` unmatched); GFM markdown links/anchors (`0` broken files/anchors across `README.md` and M6/M7 docs; sole pre-existing `documentacion/plan-mejoras-sistema.md:372`); and `certificacion-produccion.md` citations (`57` tokens, `171` line numbers, `0` missing, `0` inverted, `0` out-of-bounds).
- **Facade / Hardcoded Output / Oleadas 1–3 Safeguards Spot-Check**: **PASS** — AST scan across `autenticacion/` and `amazoniaviva/` found `NOT_IMPLEMENTED_ERROR: []` and zero dummy/constant-return facades (only `__exit__ -> False` in `tests.py:3803` and `BaseThrottle.wait -> 60` in `throttles.py:86`). Spot-checks confirm `CHECKOUT_MODE=disabled`, `ALLOW_WITHDRAWALS=false`, `PAYMENT_PROVIDER=none` defaults in `.env.example:55-58` & `amazoniaviva/settings.py:64-68`; `STORAGES` without `STATICFILES_STORAGE`; `TIME_ZONE = 'America/Bogota'`; `Wompi` (`VOIDED` stock restoration, `503 WompiUnavailable`); `compras.py` (`envio_*`, cart preservation while `Pendiente`); `ExportarDespachoProveedorAPIView` (`producto__proveedor_id`); `vistas_liquidacion.py` (`Decimal`, `'Llegó'` excluded, `ALLOW_WITHDRAWALS` check); `auth_emails.py`; `terminos.vue` (`133` lines), `privacidad.vue` (`112` lines), `NotFound.vue` (`55` lines); removal of `VerificarCredenciales`, `datos_gobierno.json`, and `dashboard.vue` demo KPIs; and hardening in `deploy.yml`, `nginx.conf`, `amazoniaviva/Dockerfile`, and `frontend_project/Dockerfile`.

---

## 1. Observation (Verbatim Forensic Evidence)

### 1.1 Git, Protected Branch, Index, Artifacts, and Timestamps
```text
=== GIT REV ===
8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7
docs/mej-005-pagos
5a6ba920cc6c105ab5851c0b534e17f3736f7ae8
=== GIT LOG MAIN ===
8702a23 (tag: v5.28.1, origin/main, origin/HEAD, main) chore(version-bump): 5.28.1 (origen: dec85d6 - chore(repo): parch [0.0.1] fusionar main en la rama MEJ-003 y resolver conflictos)
ee9b87e (tag: v5.28.0) chore(version-bump): 5.28.0 (origen: 02f78b - feat(perfil): low [0.1.0] ampliar a 20 MB el tamaño de la foto y la portada)
188695b (tag: v5.27.2) chore(version-bump): 5.27.2 (origen: 37a65c6 - fix(perfil): parch [0.0.1] pruebas de imágenes sin credenciales de Cloudinary)
=== GIT LS-FILES LEGACY 19 ===
     1	amazoniaviva/__pycache__/__init__.cpython-312.pyc
     2	amazoniaviva/__pycache__/urls.cpython-312.pyc
     3	amazoniaviva/__pycache__/wsgi.cpython-312.pyc
     4	autenticacion/management/commands/reservar_hoy.py
     5	create_test_products.py
     6	create_test_users.py
     7	db.sqlite3
     8	enrich_extra_attributes.py
     9	scratch/extract_changelog.py
    10	scratch/refactor_views.py
    11	scratch/test_axios.js
    12	scratch/test_upload.py
    13	scratch/test_zip.py
    14	scratch/ux-form-audit/before-desktop.png
    15	scratch/ux-form-audit/before-mobile.png
    16	scratch/ux-form-audit/before-report.json
    17	scratch/ux-form-audit/before-tablet.png
    18	temp_views_0891f6b.py
    19	update_test_products.py
=== PRE-POPULATED ARTIFACTS ===
(empty)
=== MTIME / FILE OWNERSHIP ===
-rw-r--r-- 1 patrick patrick 5210 2026-12-12 10:53:58.424771842 -0500 README.md
-rw-r--r-- 1 patrick patrick 27511 2026-12-12 16:56:24.202145322 -0500 documentacion/certificacion-produccion.md
-rw-r--r-- 1 patrick patrick 14676 2026-12-12 10:53:57.594775789 -0500 documentacion/seguridad-implementada.md
=== FILES NEWER THAN seguridad-implementada.md ===
2026-12-12 10:53:58.4247718420 ./README.md
2026-12-12 16:56:24.2021453220 ./documentacion/certificacion-produccion.md
```
Broad `git ls-files | grep -E '(\.sqlite|\.pyc$|\.env$|^scratch/|test_.*|reservar_hoy|temp_views|create_test|update_test|enrich_extra)'` returned only the 19 legacy paths above plus `tests/test_versionamiento.py`.

### 1.2 Host Runtimes, Version Check, Unit Tests, and `manage.py check`
```text
=== HOST RUNTIMES ===
python3: /usr/bin/python3
node: NOT_FOUND
npm: NOT_FOUND
docker: NOT_FOUND
psql: NOT_FOUND
nginx: NOT_FOUND
Python 3.14.10
mod yaml: OK (6.0.4)
mod PIL: OK (13.0.0)
mod django: ERR (ModuleNotFoundError: No module named 'django')
mod rest_framework: ERR (ModuleNotFoundError: No module named 'rest_framework')
mod psycopg: ERR (ModuleNotFoundError: No module named 'psycopg')
mod psycopg2: ERR (ModuleNotFoundError: No module named 'psycopg2')
=== VERSIONAMIENTO CHECK ===
Versión consistente: 5.28.1
=== UNITTEST ===
Ran 22 tests in 5.572s

OK
=== MANAGE.PY CHECK ===
ModuleNotFoundError: No module named 'django'
ImportError: Couldn't import Django. Are you sure it's installed and available on your PYTHONPATH environment variable? Did you forget to activate a virtual environment?
EXIT_CODE=1
```

### 1.3 Static AST, YAML, Migrations, Model Parity, Vue, Markdown, Citations, and Facade Scan
```text
PYTHON_AST: checked=80 errors=0 detail=[]
YAML_PARSE: checked=4 errors=0 files=['.github/workflows/deploy.yml', '.github/workflows/pr-lint.yml', '.github/workflows/version-on-merge.yml', 'docker-compose.yml'] detail=[]
TESTS_PY_INVENTORY: lines=4177 classes=22 test_methods=194
  CLASS SecurityTests: 76..558 (with_dec=74..558, methods=44)
  CLASS WompiTests: 656..990 (with_dec=651..990, methods=24)
  CLASS DataIntegrityAndReportsTests: 1699..1910 (with_dec=1697..1910, methods=5)
  CLASS OperationalPaymentFilterTests: 1918..2150 (with_dec=1913..2150, methods=5)
  CLASS TimezoneBogotaTests: 2159..2253 (with_dec=2153..2253, methods=3)
  CLASS LiquidacionP006Tests: 2262..2470 (with_dec=2256..2470, methods=6)
  CLASS CarritoPaquetesTests: 2479..2708 (with_dec=2473..2708, methods=6)
  CLASS AuthVerificationAndRecoveryTests: 2721..3137 (with_dec=2711..3137, methods=10)
  CLASS LegalVerificationRemovalTests: 3145..3271 (with_dec=3140..3271, methods=4)
  CLASS ConfigLegalAndCancellationTests: 3280..3463 (with_dec=3274..3463, methods=4)
  CLASS ExpirarPedidosCommandTests: 3468..3565 (with_dec=3466..3565, methods=2)
  CLASS SeedCategoriasProductosTests: 3570..3600 (with_dec=3568..3600, methods=1)
  CLASS DeploySecuritySettingsTests: 4168..4175 (with_dec=4157..4175, methods=1)
MIG_DAG: total=24 roots=['0001_initial'] leaves=['0023_detalles_venta_entregado_en']
MIG_0009_DEPS: ['0006_turista_foto_portada', '0008_items_cantidad']
CONSTRAINTS_PARITY: model=25 mig=25 model_only=[] mig_only=[]
INDEXES_PARITY: model=12 mig=12 model_only=[] mig_only=[]
VUE_SFC: vue_files=67 js_files=25 sfc_issues=6 import_errors=0
  sfc_issues_detail: [('WelcomeItem.vue', True, False), ('IconCommunity.vue', True, False), ('IconDocumentation.vue', True, False), ('IconEcosystem.vue', True, False), ('IconSupport.vue', True, False), ('IconTooling.vue', True, False)]
STATIC_LINKS: total=115 no_path=89 unmatched=0 detail=[]
MD_LINKS: files=10 internal_checked=26 broken_files=[('documentacion/plan-mejoras-sistema.md', 372, '/home/patrickortiz/.codex/skills/diseno-ux-web/SKILL.md')] broken_anchors=[]
CERT_CITATIONS_FIXED: tokens=57 checked_numbers=171 missing=[] inverted=[] oob=[]
NOT_IMPLEMENTED_ERROR: []
SINGLE_CONSTANT_RETURN_FUNCS:
  ('autenticacion/tests.py', 3803, '__exit__', False)
  ('autenticacion/throttles.py', 86, 'wait', 60)
```

### 1.4 Oleadas 1–3 Spot-Check Evidence
- `.env.example:55-58` and `amazoniaviva/settings.py:64-76`: `CHECKOUT_MODE=disabled`, `ALLOW_WITHDRAWALS=false`, `PAYMENT_PROVIDER=none`, `WOMPI_ENVIRONMENT=test`.
- `amazoniaviva/settings.py:120-142,278-297`: `STORAGES` configured (`MediaCloudinaryStorage`/`FileSystemStorage` + `CompressedManifestStaticFilesStorage`), zero `STATICFILES_STORAGE` matches in `amazoniaviva/` or `autenticacion/`, `TIME_ZONE = 'America/Bogota'`, `RECORRIDOS_ZONA_HORARIA = 'America/Bogota'`, `USE_TZ = True`.
- `autenticacion/wompi.py:18-40,136-185`: `WompiUnavailable` (`503`) when `PAYMENT_PROVIDER != 'wompi'`, `VOIDED` restores `Productos.stock` for `'Pendiente de Empaque'`, deletes `reservas_fecha_venta`, sets `'Reembolsado'`/`'Reembolso'`.
- `autenticacion/compras.py:170-205`: persists `envio_*`, preserves cart when `Pendiente`, sets `ambiente_pago=''` if `PAYMENT_PROVIDER != 'wompi'`.
- `autenticacion/views.py:1587,1606,1689,1729,1754,2152,2377,2599,2805`: all filter `venta__estado_pago='Pagado'` (or `detalle_venta__venta__estado_pago='Pagado'`).
- `autenticacion/vistas_liquidacion.py:45-65,348-365`: `Decimal`, `'Llegó'` in `ESTADOS_PENDIENTES`, `_safe_cell`, `ALLOW_WITHDRAWALS` guard (`503`).
- `autenticacion/vistas_reportes.py:173-220`: `ExportarDespachoProveedorAPIView` queries `producto__proveedor_id=request.user.pk`, `venta__estado_pago='Pagado'`, `.select_related('venta', 'venta__usuario', 'producto')`.
- `autenticacion/auth_emails.py:1-109`, `frontend_project/src/views/terminos.vue` (`133` lines), `privacidad.vue` (`112` lines), `NotFound.vue` (`55` lines), `dashboard.vue:188` (`'Sin datos disponibles'`, zero mock KPIs), zero `VerificarCredenciales`/`datos_gobierno.json`/`obtenerPaquetePorId` in codebase.
- `.github/workflows/deploy.yml:1-202`, `amazoniaviva/Dockerfile:1-31`, `frontend_project/Dockerfile:1-53`, `frontend_project/nginx.conf`: verified authentic.

---

## 2. Logic Chain
1. **Phase 1 (Mode-Agnostic Observation)**: Independent git, filesystem, runtime, AST, YAML, migration DAG, model parity, Vue static link, markdown GFM anchor, citation bounds, facade scan, and Oleadas 1–3 source spot-checks (`Observation 1.1`–`1.4`) found zero fabricated outputs, zero dummy/facade implementations, zero pre-populated result artifacts, zero out-of-bounds citations, exact 19 `.git/index` path disclosure, intact `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`), exclusive I2 ownership of `documentacion/certificacion-produccion.md`, and honest disclosure of missing host runtimes (`django`, `node`, `npm`, `docker`, `psql`, `nginx`) alongside mandatory Compuertas 1–4.
2. **Phase 2 (Mode-Specific Flagging under `ORIGINAL_REQUEST.md` `development` mode)**: Under Development Mode (`ORIGINAL_REQUEST.md:7,31`), prohibited patterns are hardcoded test results, facade/dummy implementations, and fabricated verification outputs/logs. None were observed (and all checked invariants also satisfy strict authenticity). Therefore, the verdict is **`CLEAN`**.

---

## 3. Caveats
- Host environment (`Python 3.14.10`, no `django`, `node`, `npm`, `docker`, `psql`, `nginx`) cannot execute Django runtime commands (`manage.py check`, `makemigrations --check`, `check --deploy`, `test autenticacion`), `npm ci && npm run build`, Docker Compose, Nginx `-t`, Wompi Sandbox E2E, or `pg_restore`; these remain honestly disclosed and gated behind Compuertas 1–4 in `documentacion/certificacion-produccion.md`.
- Host `.git/index` cleanup (`git rm --cached` + `git add -u` for the 19 legacy entries) remains pending outside the read-only `.git` sandbox under Compuerta 1.

---

## 4. Conclusion
**Verdict: `CLEAN`**. `M7_validation_certification` (Iteration 1 + Iteration 2) work products (`documentacion/certificacion-produccion.md`, `documentacion/seguridad-implementada.md:32,104`, `README.md:90`) and underlying Oleadas 1–3 remediations on `docs/mej-005-pagos` (`v5.28.1`) pass all Forensic Integrity Audit checks with zero integrity violations and `main` preserved untouched at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`.

---

## 5. Verification Method
Run from `/home/patrick/Documentos/Proyectos/Amazonia-Viva`:
1. `git rev-parse main && git branch --show-current` -> `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` and `docs/mej-005-pagos`.
2. `git ls-files db.sqlite3 create_test_users.py create_test_products.py update_test_products.py enrich_extra_attributes.py temp_views_0891f6b.py scratch autenticacion/management/commands/reservar_hoy.py 'amazoniaviva/__pycache__/*.pyc'` -> exact 19 entries matching `documentacion/certificacion-produccion.md:37-55`.
3. `python3 scripts/versionamiento.py check` -> `Versión consistente: 5.28.1` (exit `0`).
4. `python3 -m unittest discover -s tests -v` -> `Ran 22 tests`, `OK` (exit `0`).
5. `python3 manage.py check` -> exits `1` (`ModuleNotFoundError: No module named 'django'`), matching Section 3.1 host boundary disclosure.
6. **Invalidation conditions**: any mutation to `main`, any fabricated runtime output, any hidden tracked secret/artifact, or any out-of-bounds citation or facade implementation.
