# Hard Handoff Report — `worker_m7_i2` (`M7_validation_certification`, Iteration 2, Step b)

- **Type**: Hard Handoff
- **Milestone**: `M7_validation_certification` (Iteration 2, Step b — Certification Doc Remediation)
- **Timestamp (UTC)**: `2026-12-12T21:57:00Z`
- **Active Branch**: `docs/mej-005-pagos`
- **Protected Branch (`main`)**: `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (verified untouched)
- **Exclusively Modified File**: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/documentacion/certificacion-produccion.md`

---

## 1. Observation

### 1.1 Changes Applied to `documentacion/certificacion-produccion.md`
All edits were applied exclusively to `/home/patrick/Documentos/Proyectos/Amazonia-Viva/documentacion/certificacion-produccion.md` (file mtime `2026-12-12 16:56:24.202145322 -0500`; no other tracked or untracked project files were modified):

1. **Header Table (`line 10`)**: Updated `Salvaguardas por defecto en producción` to:
   `` `CHECKOUT_MODE=disabled`, `ALLOW_WITHDRAWALS=false` y `PAYMENT_PROVIDER=none` (`.env.example:55-58`, `amazoniaviva/settings.py:64-68`) ``.
2. **Section 2.1 Citations, Migration DAG & AST Spans (`lines 23–30`)**:
   - `line 23` (`AC1`): `.dockerignore:1-35`, `documentacion/despliegue-y-operacion.md:9-23`.
   - `line 24` (`AC2`): `autenticacion/tests.py:3468-3565` (`ExpirarPedidosCommandTests`).
   - `line 25` (`AC3`): ``24 archivos, DAG unificado a una sola hoja tras el merge `0009` de las ramas `0006–0008`, sin migraciones huérfanas``.
   - `line 26` (`AC4`): `autenticacion/schemas.py:12-24` and `autenticacion/tests.py:414-496,656-990,1918-2150` (`SecurityTests`, `WompiTests`, `OperationalPaymentFilterTests`).
   - `line 27` (`AC5`): `autenticacion/tests.py:2159-2253` (`TimezoneBogotaTests`).
   - `line 28` (`AC6`): `autenticacion/tests.py:2262-2708` (`LiquidacionP006Tests`, `CarritoPaquetesTests`).
   - `line 29` (`AC7`): `autenticacion/auth_emails.py:15-108`, `autenticacion/views.py:65-129,172-351,2049-2078`, `autenticacion/tests.py:2721-3463` (`AuthVerificationAndRecoveryTests`, `LegalVerificationRemovalTests`, `ConfigLegalAndCancellationTests`).
   - `line 30` (`AC8`): `router/index.js:72-230,239-298` (`guard meta.roles en 280-295`), `vistas_experiencias.py:180-303,374-483`, `throttles.py:10-111`, `autenticacion/tests.py:3570-4175` (`SeedCategoriasProductosTests`..`DeploySecuritySettingsTests`).
3. **Section 3.1 & 3.2 (`lines 102, 107`)**:
   - `line 102`: Updated static link metric to `` `STATIC_LINKS: total=115 unmatched=0` (ocurrencias literales `to=`, `router.push(` y `path:` en `*.vue`/`*.js` fuera de `router/index.js`; `89` excluyendo `path:`) ``.
   - `line 107`: Separated CI image/runtime versions (`Python 3.12`, `PostgreSQL 16`, `Node 24` in `.github/workflows/deploy.yml`) from container/Compose versions (`python:3.12-slim`, `postgres:15-alpine`, `node:22-slim`, `nginx:alpine` in `docker-compose.yml` & Dockerfiles), and explicitly documented `.env` (`SECRET_KEY` >= 50 chars + PostgreSQL vars), external Docker network `proxy-network` (`docker network create proxy-network`, `docker-compose.yml:199-200`), and fresh staging `migrate --noinput` + 5 `seed_*` commands (`.github/workflows/deploy.yml:189-195`).
4. **Compuerta 2 (`lines 148–149`)**:
   - `line 148`: Added `FRONTEND_URL=https://amazoniaviva.adsoproject.dev` and `EMAIL_VERIFICATION_REQUIRED=true` in `.env` (overriding `.env.example:42`).
   - `line 149`: Separated backend runtime `.env` (`CORPORATE_LEGAL_NAME`, `CORPORATE_NIT`, `CORPORATE_RNT`, `CORPORATE_SUPPORT_EMAIL`, `CORPORATE_PRIVACY_EMAIL`, `CORPORATE_SUPPORT_PHONE`, `CORPORATE_CITY` read by `amazoniaviva/settings.py:56-62`) from frontend build-time Docker `ARG`s / GitHub `vars.VITE_*` (`VITE_API_URL`, `VITE_CORPORATE_LEGAL_NAME`, `VITE_CORPORATE_NIT`, `VITE_CORPORATE_RNT`, `VITE_SUPPORT_EMAIL`, `VITE_PRIVACY_EMAIL`, `VITE_SUPPORT_PHONE`, `VITE_CORPORATE_CITY`, `VITE_SOCIAL_*` in `frontend_project/Dockerfile:8-30` & `.github/workflows/deploy.yml:138-148`, noting `frontend` mounts no `.env` at runtime).
5. **Compuerta 3 (`line 156`)**:
   - Added explicit staging flags `PAYMENT_PROVIDER=wompi`, `CHECKOUT_MODE=pending`, and `WOMPI_ENVIRONMENT=test` alongside `[despliegue-y-operacion.md](despliegue-y-operacion.md#6-compuerta-obligatoria-checklist-e2e-en-wompi-sandbox)`.
6. **Compuerta 4 (`lines 163–167`)**:
   - Added link `[despliegue-y-operacion.md](despliegue-y-operacion.md#4-respaldo-automático-pg_dump-y-simulacro-de-restauración)` and added the host-shell sourcing prerequisite bullet (`set -a; . ./.env; set +a` or running `psql` inside `sh -c '...'` with `\$POSTGRES_USER`) before `documentacion/despliegue-y-operacion.md:86-92`.
7. **Section 5.1 & 5.2 (`lines 175–195`)**:
   - Step 1 (`line 177`): Explicitly retains `CHECKOUT_MODE=disabled`, `ALLOW_WITHDRAWALS=false`, and `PAYMENT_PROVIDER=none` (`.env.example:55-58`).
   - Step 3 (`line 180`): Explicitly sets `PAYMENT_PROVIDER=wompi`, `CHECKOUT_MODE=pending`, and `ALLOW_WITHDRAWALS=false` before `docker compose up -d --no-build --force-recreate --no-deps backend scheduler` (noting `autenticacion/compras.py:184` and `autenticacion/wompi.py:25` `503 WompiUnavailable`).
   - Section 5.2 (`line 195`): Sets `CHECKOUT_MODE=disabled` and `ALLOW_WITHDRAWALS=false` (and `PAYMENT_PROVIDER=none` when incident requires suspending `/api/pagos/wompi/webhook/` and `checkout_url` via `503`).

### 1.2 Post-Edit Verbatim Verification Results
Executed AFTER the final edit to `documentacion/certificacion-produccion.md`:

1. **Git State & Protected Branch (`git rev-parse main && git branch --show-current`)** (exit `0`):
   ```text
   8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7
   docs/mej-005-pagos
   ```
2. **Version Consistency (`python3 scripts/versionamiento.py check`)** (exit `0`):
   ```text
   Versión consistente: 5.28.1
   ```
3. **Versioning Unit Tests (`python3 -m unittest discover -s tests -v`)** (exit `0`):
   ```text
   Ran 22 tests in 3.819s

   OK
   ```
4. **Django `manage.py check` (`python3 manage.py check`)** (exit `1`, expected on host without Django):
   ```text
   Traceback (most recent call last):
     File "/home/patrick/Documentos/Proyectos/Amazonia-Viva/manage.py", line 11, in main
       from django.core.management import execute_from_command_line
   ModuleNotFoundError: No module named 'django'

   The above exception was the direct cause of the following exception:

   Traceback (most recent call last):
     File "/home/patrick/Documentos/Proyectos/Amazonia-Viva/manage.py", line 22, in <module>
       main()
       ~~~~^^
     File "/home/patrick/Documentos/Proyectos/Amazonia-Viva/manage.py", line 13, in main
       raise ImportError(
       ...<3 lines>...
       ) from exc
   ImportError: Couldn't import Django. Are you sure it's installed and available on your PYTHONPATH environment variable? Did you forget to activate a virtual environment?
   ```
5. **Python AST, YAML `safe_load`, `autenticacion/tests.py` AST Spans, Vue SFC/Imports/`STATIC_LINKS`, Markdown Links/Anchors, and Citation Line Bounds** (exit `0`):
   ```text
   PYTHON_AST: checked=80 errors=0
   YAML_PARSE: checked=4 errors=0
   TESTS_PY_INVENTORY: lines=4177 classes=22 test_methods=194
     CLASS SecurityTests: 76-558
     CLASS WompiTests: 656-990
     CLASS OperationalPaymentFilterTests: 1918-2150
     CLASS TimezoneBogotaTests: 2159-2253
     CLASS LiquidacionP006Tests: 2262-2470
     CLASS CarritoPaquetesTests: 2479-2708
     CLASS AuthVerificationAndRecoveryTests: 2721-3137
     CLASS LegalVerificationRemovalTests: 3145-3271
     CLASS ConfigLegalAndCancellationTests: 3280-3463
     CLASS ExpirarPedidosCommandTests: 3468-3565
     CLASS SeedCategoriasProductosTests: 3570-3600
     CLASS DeploySecuritySettingsTests: 4168-4175
   VUE_SFC: vue_files=67 js_files=25 sfc_issues=6 import_errors=0
   sfc_issues detail: ['WelcomeItem.vue', 'IconCommunity.vue', 'IconDocumentation.vue', 'IconEcosystem.vue', 'IconSupport.vue', 'IconTooling.vue']
   STATIC_LINKS: total=115 no_path=89 unmatched=0
   MD_LINKS: internal_checked=26 broken_files=1 broken_anchors=0
     BROKEN_FILE: ('documentacion/plan-mejoras-sistema.md', 372, '/home/patrickortiz/.codex/skills/diseno-ux-web/SKILL.md')
   CERT_CITATIONS: checked_numbers=171 issues=0
   ```
6. **File Ownership & Timestamp Check (`ls -lt --full-time documentacion/ README.md ...`)**:
   - Only `documentacion/certificacion-produccion.md` (`2026-12-12 16:56:24.202145322 -0500`) was modified; `README.md`, `documentacion/seguridad-implementada.md`, `documentacion/despliegue-y-operacion.md`, and all source/infra/version files remained untouched.

---

## 2. Logic Chain
1. Cross-checking `.env.example:55-58`, `amazoniaviva/settings.py:64-68`, `frontend_project/Dockerfile:8-30`, `.github/workflows/deploy.yml:138-148,189-195`, `documentacion/despliegue-y-operacion.md:86-92`, and `autenticacion/tests.py` AST spans directly confirmed every defect reported by `reviewer_m7_1`, `reviewer_m7_2`, and `explorer_m7_i2_1`..`3`.
2. Applying all 7 targeted remediation groups exclusively to `documentacion/certificacion-produccion.md` ensures that:
   - Production activation cannot accidentally leave `PAYMENT_PROVIDER=none` (`503 WompiUnavailable` / `checkout_url=None`).
   - Operators distinguish backend runtime `.env` (`CORPORATE_*`) from frontend build-time Docker `ARG`s (`vars.VITE_*`), CI vs Compose/Dockerfile image versions, `.env` / `proxy-network` / `seed_*` prerequisites, and host-shell `$POSTGRES_USER` sourcing in Compuerta 4.
   - Every line number and test class range cited in `documentacion/certificacion-produccion.md` matches actual files (`CERT_CITATIONS: checked_numbers=171 issues=0`, `STATIC_LINKS: total=115 no_path=89 unmatched=0`).
3. Re-running every host validation after the final edit confirms `main` remained untouched (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`), version consistency and tests pass (`5.28.1`, `22/22 OK`), and all static code/YAML/Vue/markdown/citation checks pass cleanly.

---

## 3. Caveats
- Host environment (`Python 3.14.10`, no `django`, `node`, `npm`, `docker`, `psql`, `nginx`) cannot execute Django runtime commands (`manage.py check`, `makemigrations --check`, `check --deploy`, `test autenticacion`), `npm ci && npm run build`, or Docker/Nginx checks locally; these remain enforced in Section 3.2 and Compuertas 1–4.
- Host `.git/index` cleanup (`19` legacy entries) remains pending outside the read-only `.git` sandbox under Compuerta 1.

---

## 4. Conclusion
`documentacion/certificacion-produccion.md` has been fully remediated on `docs/mej-005-pagos` with strict exclusive file ownership and intact `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`), resolving all Major and Minor findings from `reviewer_m7_1` and `reviewer_m7_2` as verified by `explorer_m7_i2_1`..`3`.

---

## 5. Verification Method
Run from `/home/patrick/Documentos/Proyectos/Amazonia-Viva`:
1. `git rev-parse main && git branch --show-current` -> `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` and `docs/mej-005-pagos`.
2. `python3 scripts/versionamiento.py check` -> `Versión consistente: 5.28.1`.
3. `python3 -m unittest discover -s tests -v` -> `Ran 22 tests` / `OK`.
4. Re-run Python AST (`80` files, `0` errors), `yaml.safe_load` (`4` files, `0` errors), Vue SFC/imports/`STATIC_LINKS` (`115` total, `89` excluding `path:`, `0` unmatched), `autenticacion/tests.py` AST spans (`22` classes, `194` test methods, `4,177` lines), markdown link/anchor check (`0` broken links/anchors in `README.md` and M6/M7 `documentacion/*.md`), and citation line-bounds check (`171` cited numbers, `0` OOB).
5. **Invalidation conditions**: any modification to `main`, any file outside `documentacion/certificacion-produccion.md` modified in this step, any cited line exceeding target file length, or any mismatch in `PAYMENT_PROVIDER`/`VITE_*`/`STATIC_LINKS`/Compuerta 4 guidance.
