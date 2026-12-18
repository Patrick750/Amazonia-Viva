# Hard Handoff Report — `challenger_m7_i2_1` (`M7_validation_certification`, Iteration 2, Step d)

- **Type**: Hard Handoff
- **Milestone**: `M7_validation_certification` (Iteration 2, Step d — Adversarial Empirical Verification 1)
- **Timestamp (UTC)**: `2026-12-12T22:02:31Z`
- **Active Branch**: `docs/mej-005-pagos` (`5a6ba92`)
- **Protected Branch (`main`)**: `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` *(verified untouched)*
- **Verdict**: **`CONFIRM`**

---

## Challenge Summary

**Verdict**: **`CONFIRM`**

**Overall risk assessment**: **LOW** (Zero reproducible bugs, zero out-of-bounds or missing citations, zero decorator bleed across `autenticacion/tests.py`, exact model-to-migration constraint/index parity, and complete alignment of the env/activation/rollback state machine and operational Compuertas 1–4. Runtime Django/Node/Docker/Wompi/restore execution remains gated on CI/staging/host outside this runtime-free host.)

---

## 1. Observation

### 1.1 Citation & Bounds Verification (`documentacion/certificacion-produccion.md`)
Executed a Python AST/regex citation parser directly against `/home/patrick/Documentos/Proyectos/Amazonia-Viva/documentacion/certificacion-produccion.md`:
- `TOTAL_CITE_TOKENS: 57`
- `CHECKED_NUMBERS=171 MISSING=[] AMBIGUOUS=[] INVERTED=[] OOB=[]`
- `BLANK_ENDPOINTS (3)`: `autenticacion/vistas_reportes.py:328` (trailing blank line inside `ExportarDespachoProveedorAPIView`), `autenticacion/tests.py:496` (blank separator inside `SecurityTests` `76-558` between `test_idempotency_conflict_on_changed_shipping_address` and `test_expired_pending_order_auto_released_on_retry_and_duplicate_active_blocked`), `frontend_project/src/views/detalle-paquete.vue:84` (blank separator inside `<script setup>`).
- Independent AST inventory of `autenticacion/tests.py`:
  - `TESTS_PY_INVENTORY: lines=4177 classes=22 test_methods=194` (note: file has trailing newline; `splitlines()` = `4177`, editor line view `Total Lines: 4178` with empty line 4178).
  - Every cited span in `certificacion-produccion.md:24-30` matches exact AST class/method spans with zero decorator bleed into adjacent classes:
    - `SecurityTests`: `76-558` (`with_dec=74-558`, `44` methods) — cited `414-496` is strictly inside.
    - `WompiTests`: `656-990` (`with_dec=651-990`, `24` methods) — exact match.
    - `DataIntegrityAndReportsTests`: `1699-1910` (`with_dec=1697-1910`, `5` methods) — exact match.
    - `OperationalPaymentFilterTests`: `1918-2150` (`with_dec=1913-2150`, `5` methods) — exact match.
    - `TimezoneBogotaTests`: `2159-2253` (`with_dec=2153-2253`, `3` methods) — exact match.
    - `LiquidacionP006Tests`..`CarritoPaquetesTests`: `2262-2470` (`6` methods) + `2479-2708` (`6` methods) — cited `2262-2708`, exact match.
    - `AuthVerificationAndRecoveryTests`..`ConfigLegalAndCancellationTests`: `2721-3137` (`10`), `3145-3271` (`4`), `3280-3463` (`4`) — cited `2721-3463`, exact match.
    - `ExpirarPedidosCommandTests`: `3468-3565` (`with_dec=3466-3565`, `2` methods) — exact match.
    - `SeedCategoriasProductosTests`..`DeploySecuritySettingsTests`: `3570-3600` (`1`), `3605-3716` (`3`), `3721-3959` (`3`), `3964-4154` (`7`), `4168-4175` (`1`) — cited `3570-4175`, exact match.

### 1.2 AC1–AC9 & Static Code/Infra/Frontend Invariants (Verbatim Execution)
1. **Git State (`git rev-parse main && git branch --show-current`)**:
   - `main` = `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (untouched)
   - Current branch = `docs/mej-005-pagos`
2. **Version Consistency (`python3 scripts/versionamiento.py check`)**:
   - `Versión consistente: 5.28.1` (exit `0`)
3. **Versioning Unit Tests (`python3 -m unittest discover -s tests -v`)**:
   - `Ran 22 tests in 3.617s` / `OK` (exit `0`)
4. **Host Django Check (`python3 manage.py check`)**:
   - Failed as documented in Section 3.1 due to host lacking Django (`ModuleNotFoundError: No module named 'django'`).
5. **Python AST & YAML `safe_load`**:
   - `PYTHON_AST: checked=80 errors=0 []`
   - `YAML_PARSE: checked=4 errors=0 files=['.github/workflows/deploy.yml', '.github/workflows/pr-lint.yml', '.github/workflows/version-on-merge.yml', 'docker-compose.yml']`
6. **Vue SFC, Imports, `STATIC_LINKS`, & Router Roles (`frontend_project/src/`)**:
   - `VUE_SFC: vue_files=67 js_files=25 sfc_issues=6 import_errors=0`
   - `sfc_issues=[('WelcomeItem.vue', True, False), ('IconCommunity.vue', True, False), ('IconDocumentation.vue', True, False), ('IconEcosystem.vue', True, False), ('IconSupport.vue', True, False), ('IconTooling.vue', True, False)]` (template-only Vue 3 SFCs without `<script>`)
   - `STATIC_LINKS: total=115 no_path=89 unmatched=0 []`
   - `ROUTER_META_ROLES: 20` (`router/index.js:280-295` guard enforces `to.meta.roles` case-insensitively)
7. **Migration DAG & Model Constraint/Index Parity**:
   - `MIG_DAG: total=24 roots=['0001_initial'] leaves=['0023_detalles_venta_entregado_en']`
   - `MULTI_DEP 0009_merge_0006_turista_foto_portada_0008_items_cantidad: ['0006_turista_foto_portada', '0008_items_cantidad']`
   - `MODEL_CONSTRAINTS (25)` vs `MIG_CONSTRAINTS (25)` (`24` `AddConstraint` + `1` `CreateModel` in `0019_ubicacion_compartida.py` for `ubicacion_compartida_unica`): `IN_MODEL_ONLY: set()`, `IN_MIG_ONLY: set()`
   - `INDEXES_PARITY: model=12 mig=12 diff=set()` (`0020_detalles_venta_fk_constraints_indices.py`: `AddConstraint=18 AddIndex=11`)
   - `DC_SERVICES: ['frontend', 'backend', 'scheduler', 'backup', 'db'] | WITH_HEALTHCHECK (5): ['frontend', 'backend', 'scheduler', 'backup', 'db']`
   - `views.py` `Pagado` filters at lines `1587,1606,1689,1729,1754,2152,2377,2599,2805` all verified verbatim.
8. **Legacy `.git/index` Audit (`git ls-files`)**:
   - Explicit query and broad wildcard sweep (`*.pyc`, `*.sqlite3`, `*.sqlite`, `.env`, `*scratch*`, `*temp_views*`, `*create_test_*`, `*update_test_*`, `*enrich_extra_*`, `*reservar_hoy*`) both returned exact `19` entries matching `certificacion-produccion.md:37-55`.
9. **GFM Markdown Links & Heading Anchors (`README.md` + `documentacion/*.md`)**:
   - `MD_LINKS: files=10 internal_checked=26 broken_files=1 broken_anchors=0`
   - Sole `BROKEN_FILE`: pre-existing `('documentacion/plan-mejoras-sistema.md', 372, '/home/patrickortiz/.codex/skills/diseno-ux-web/SKILL.md')`. Zero broken files or anchors in `README.md`, `certificacion-produccion.md`, `despliegue-y-operacion.md`, `seguridad-implementada.md`, `rotacion-y-purga-secretos.md`, `instructivo-versionamiento.md`, `versionamiento.md`, `plan-seguridad.md`, and `ecc.md`.

### 1.3 Env / Activation / Rollback State-Machine Check
1. **Default / Initial Deploy (`certificacion-produccion.md:10,177`)**:
   - `.env.example:55-58` and `amazoniaviva/settings.py:64-68` default to `CHECKOUT_MODE=disabled`, `ALLOW_WITHDRAWALS=false`, `PAYMENT_PROVIDER=none`.
   - `views.py:2112` returns `503` when `CHECKOUT_MODE == 'disabled'`; `vistas_liquidacion.py:353` blocks withdrawals when `ALLOW_WITHDRAWALS` is falsy; `wompi.py:25` raises `WompiUnavailable` (`503`) when `PAYMENT_PROVIDER != 'wompi'`.
2. **Section 3.2 & Compuerta 2 Layer Separation (`certificacion-produccion.md:107,148-149`)**:
   - `.github/workflows/deploy.yml:32,89,99` uses `postgres:16-alpine`, Python `3.12`, Node `24`; `docker-compose.yml` & Dockerfiles use `python:3.12-slim`, `postgres:15-alpine`, `node:22-slim`, `nginx:alpine`.
   - `amazoniaviva/settings.py:42-45` enforces `len(SECRET_KEY) >= 50` when `DEBUG=False`; `docker-compose.yml:199-200` requires external `proxy-network`; `.github/workflows/deploy.yml:189-195` executes `migrate --noinput` + 5 `seed_*` commands.
   - `amazoniaviva/settings.py:47-51` vs `.env.example:42` (`FRONTEND_URL=http://localhost:5173`) confirms overriding `FRONTEND_URL=https://amazoniaviva.adsoproject.dev` in `.env` is necessary.
   - `amazoniaviva/settings.py:56-62` reads 7 `CORPORATE_*` runtime env vars; `frontend_project/Dockerfile:8-30` and `.github/workflows/deploy.yml:138-148` bake 11 `VITE_*` build-time ARGs (`frontend` service in `docker-compose.yml:3-28` mounts no `.env`).
3. **Compuerta 3 & Section 5.1 Step 3 (`certificacion-produccion.md:156,180`)**:
   - Compuerta 3 sets `PAYMENT_PROVIDER=wompi`, `CHECKOUT_MODE=pending`, `WOMPI_ENVIRONMENT=test` (`wompi.py:150` sets `'Simulado'` for `'test'` and `'Pagado'` for `'prod'`).
   - Section 5.1 Step 3 sets `PAYMENT_PROVIDER=wompi`, `CHECKOUT_MODE=pending`, `ALLOW_WITHDRAWALS=false` before `--force-recreate`. Confirmed that omitting `PAYMENT_PROVIDER=wompi` leaves `ambiente_pago=''` (`compras.py:184`), `checkout_url=None` (`views.py:2127`), and `503 WompiUnavailable` (`wompi.py:25`) on webhooks.
4. **Compuerta 4 & Section 5.2 Rollback (`certificacion-produccion.md:165,195`)**:
   - `despliegue-y-operacion.md:86-92` runs `docker compose exec -T db psql -U "$POSTGRES_USER" ...` in host shell; sourcing `.env` (`set -a; . ./.env; set +a`) or `sh -c` with `\$POSTGRES_USER` prevents empty `$POSTGRES_USER` expansion.
   - Section 5.2 rollback (`CHECKOUT_MODE=disabled`, `ALLOW_WITHDRAWALS=false`, plus `PAYMENT_PROVIDER=none` for full webhook/`checkout_url` suspension via `503` at `wompi.py:25` and `vistas_pagos.py:23,46,60`) matches code behavior.

### 1.4 Stress Test Matrix

| Scenario | Expected Behavior | Empirical Observation | Result |
|---|---|---|---|
| Citation line/bounds & AST span bleed | `0` missing, `0` OOB, exact 22 class spans | `57` tokens / `171` nums / `0` OOB / `4,177` lines / `22` classes / `194` methods | **PASS** |
| Model vs migration constraints/indexes | 100% name parity (`25` constraints, `12` indexes) | `24 AddConstraint` + `1 CreateModel (0019)` = `25`; `diff=set()` for both | **PASS** |
| `PAYMENT_PROVIDER=none` + `CHECKOUT_MODE=pending` trap | `ambiente_pago=''`, `checkout_url=None`, webhook `503` | Verified at `compras.py:184`, `views.py:2127`, `wompi.py:25`; prevented by Section 5.1 Step 3 | **PASS** |
| `frontend` runtime `.env` vs build `ARG`s | `frontend` uses no runtime `.env`; `VITE_*` baked at build | Verified `docker-compose.yml:3-28`, `frontend_project/Dockerfile:8-30`, `deploy.yml:138-148` | **PASS** |
| `psql -U "$POSTGRES_USER"` host expansion | Requires host `.env` sourcing or container env | Verified `despliegue-y-operacion.md:86-92` & Compuerta 4 line `165` mitigation | **PASS** |

---

## 2. Logic Chain
1. Programmatic citation parsing (`171` line numbers, `0` OOB/missing/inverted), AST inspection of `autenticacion/tests.py` (`22` classes, `194` methods), and AST comparison of `models.py` against `0001..0023` (`25` constraints, `12` indexes, `0` diff) directly prove that all code and test references in `documentacion/certificacion-produccion.md` are exact.
2. Direct execution of `git`, `versionamiento.py check` (`5.28.1`), `tests/test_versionamiento.py` (`22/22 OK`), Python AST (`80/80`), YAML `safe_load` (`4/4`), Vue SFC/imports/`STATIC_LINKS` (`115` total, `89` excl. `path:`, `0` unmatched), `git ls-files` (`19` entries), and GFM link/anchor resolution (`0` broken in `README.md` + M6/M7 docs) empirically confirms every static repository invariant without relying on prior agent logs.
3. Tracing `.env.example`, `settings.py`, `frontend_project/Dockerfile`, `deploy.yml`, `docker-compose.yml`, `compras.py`, `wompi.py`, `vistas_pagos.py`, and `views.py` verifies that the Section 3.2 prerequisites, Compuertas 1–4, Section 5.1 activation sequence, and Section 5.2 rollback sequence accurately reflect the implemented state machine.

---

## 3. Caveats
- Host environment lacks `django`, `node`, `npm`, `docker`, `psql`, and `nginx`, so Django runtime commands (`manage.py check`, `makemigrations --check`, `check --deploy`, `test autenticacion`), `npm ci && npm run build`, Docker Compose build/config, Nginx `-t`, Wompi Sandbox E2E, and `pg_restore` cannot be executed locally on this host; all remain properly gated behind `certificacion-produccion.md` Section 3.2 and Compuertas 1–4.
- Host `.git/index` cleanup (`19` legacy paths) remains pending outside the read-only `.git` sandbox under Compuerta 1.

---

## 4. Conclusion
**Verdict: `CONFIRM`**. Every empirical check passed with zero reproducible defects. `documentacion/certificacion-produccion.md` accurately reflects the codebase, infrastructure, test suite, and operational state machine on `docs/mej-005-pagos`, with `main` untouched at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` and external production activation properly gated behind Compuertas 1–4.

---

## 5. Verification Method
From `/home/patrick/Documentos/Proyectos/Amazonia-Viva`:
1. `git rev-parse main && git branch --show-current` -> `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` / `docs/mej-005-pagos`.
2. `python3 scripts/versionamiento.py check` -> `Versión consistente: 5.28.1`.
3. `python3 -m unittest discover -s tests -v` -> `Ran 22 tests` / `OK`.
4. Re-run AST/citation/migration-parity/Vue/GFM checks reported in Section 1.1–1.2.
5. **Invalidation conditions**: any change to `main`, any project file modified outside `documentacion/certificacion-produccion.md`, any citation OOB or constraint/index parity mismatch, or enabling `CHECKOUT_MODE=pending` / `ALLOW_WITHDRAWALS=true` before Compuertas 1–4 pass.
