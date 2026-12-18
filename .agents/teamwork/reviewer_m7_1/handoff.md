# Hard Handoff Report — `reviewer_m7_1` (`M7_validation_certification`, Iteration 1, Step c)

- **Type**: Hard Handoff
- **Milestone**: `M7_validation_certification` (Iteration 1, Step c — 1st Independent Review & Adversarial Critique)
- **Timestamp (UTC)**: `2026-12-12T16:01:00Z`
- **Active Branch**: `docs/mej-005-pagos`
- **Protected Branch (`main`)**: `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (verified untouched)
- **Verdict**: **`REQUEST_CHANGES`**

---

## Review Summary

**Verdict**: **`REQUEST_CHANGES`**

**Overall Risk Assessment (Adversarial)**: **MEDIUM** (Operational footgun in production activation sequence + inaccurate/out-of-bounds test line citations in the certification matrix; zero integrity violations, `main` untouched, and `seguridad-implementada.md` + `README.md` are accurate).

`worker_m7` produced a well-structured certification report (`documentacion/certificacion-produccion.md`), accurately synced `documentacion/seguridad-implementada.md` (`lines 32, 104`) and `README.md` (`line 90`), respected exclusive documentation ownership, preserved `main`, and honestly disclosed absent host runtimes and the 19 `.git/index` entries. However, independent verification and adversarial stress-testing uncovered **2 Major defects** (plus **3 Minor defects**) in `documentacion/certificacion-produccion.md` that must be corrected before certification approval.

---

## 1. Observation

### 1.1 Independent Host Re-Verification (Verbatim Command Results)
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
   Ran 22 tests in 2.953s

   OK
   ```
4. **Python AST, YAML Parse & `autenticacion/tests.py` Inventory** (exit `0`):
   ```text
   PYTHON_AST: checked=80 errors=0
   YAML_PARSE: checked=4 errors=0
   TESTS_PY_INVENTORY: classes=22 test_methods=194
   ```
   Exact AST class ranges (`class` / `with decorators`) in `autenticacion/tests.py` (total `4,177` lines; `4,178` with trailing newline):
   - `OperationalPaymentFilterTests`: `1918..2150` (`1913..2150` with decorators)
   - `TimezoneBogotaTests`: `2159..2253` (`2153..2253` with decorators)
   - `LiquidacionP006Tests`: `2262..2470` (`2256..2470` with decorators)
   - `CarritoPaquetesTests`: `2479..2708` (`2473..2708` with decorators)
   - `AuthVerificationAndRecoveryTests`: `2721..3137` (`2711..3137` with decorators)
   - `LegalVerificationRemovalTests`: `3145..3271` (`3140..3271` with decorators)
   - `ConfigLegalAndCancellationTests`: `3280..3463` (`3274..3463` with decorators)
   - `ExpirarPedidosCommandTests`: `3468..3565` (`3466..3565` with decorators)
   - `SeedCategoriasProductosTests`: `3570..3600` (`3568..3600` with decorators)
   - `DetalleFeedbackHardeningTests`: `3605..3716` (`3603..3716` with decorators)
   - `UploadZipAndExcelValidationTests`: `3721..3959` (`3719..3959` with decorators)
   - `EndpointValidationAndCarryForwardTests`: `3964..4154` (`3962..4154` with decorators)
   - `DeploySecuritySettingsTests`: `4168..4175` (`4157..4175` with decorators)
5. **Vue SFC, Imports & Static Links Audit (`frontend_project/src/`)** (exit `0`):
   ```text
   VUE_SFC: vue_files=67 js_files=25 sfc_issues=6 import_errors=0
   sfc_issues detail: ['WelcomeItem.vue', 'IconCommunity.vue', 'IconDocumentation.vue', 'IconEcosystem.vue', 'IconSupport.vue', 'IconTooling.vue']
   STATIC_LINKS: total=115 unmatched=0
   ```
6. **Legacy `.git/index` Tracked Paths (`git ls-files ...`)** (exit `0`):
   Confirmed exact **19 entries** (`3` `amazoniaviva/__pycache__/*.pyc`, `db.sqlite3`, `autenticacion/management/commands/reservar_hoy.py`, `5` root scripts, `9` `scratch/` files).
7. **Ownership & Timestamp Verification (`ls -lt` & `git status --short documentacion README.md`)**:
   - `worker_m7` modified only `documentacion/seguridad-implementada.md` (`10:53:57`), `README.md` (`10:53:58`), and `documentacion/certificacion-produccion.md` (`10:54:50`). No source code, tests, migrations, Docker/Nginx/CI configs, or `VERSION` files were modified after `M6a` (`10:36:21`).

### 1.2 Findings & Adversarial Challenges

#### [Major] Finding 1 (Adversarial) — `PAYMENT_PROVIDER=wompi` omitted from Section 5.1 Production Activation Sequence
- **Where**: `documentacion/certificacion-produccion.md:176-182` (Section `5.1 Progresión controlada en .env`).
- **What & Why**:
  - `.env.example:58` sets `PAYMENT_PROVIDER=none` and `amazoniaviva/settings.py:68` defaults `PAYMENT_PROVIDER = config('PAYMENT_PROVIDER', default='none')`.
  - Section 5.1 Step 2 (`line 176`) instructs configuring `WOMPI_ENVIRONMENT=prod`, `WOMPI_PUBLIC_KEY`, `WOMPI_PRIVATE_KEY`, `WOMPI_INTEGRITY_SECRET`, `WOMPI_EVENTS_SECRET`, and `WOMPI_REDIRECT_URL`, and Step 3 (`line 178`) instructs setting `CHECKOUT_MODE=pending` and `ALLOW_WITHDRAWALS=false` — **omitting `PAYMENT_PROVIDER=wompi`**.
  - Verified in `autenticacion/compras.py:184` (`ambiente_pago=settings.WOMPI_ENVIRONMENT if settings.PAYMENT_PROVIDER == 'wompi' and not demo else ''`), `autenticacion/views.py:2114,2127`, `autenticacion/vistas_pagos.py:46,60`, and `autenticacion/wompi.py:25` (`verificar_configuracion()` raises `503 WompiUnavailable` if `PAYMENT_PROVIDER != 'wompi'`): following Section 5.1 verbatim from `.env.example` keeps `PAYMENT_PROVIDER=none`, causing `ambiente_pago=''`, `checkout_url=None`, and broken production checkout.
  - Contrast: `documentacion/seguridad-implementada.md:86` correctly states `Configurar PAYMENT_PROVIDER=wompi, CHECKOUT_MODE=pending`.
- **Suggestion**: Explicitly add `PAYMENT_PROVIDER=wompi` to Step 2 (`line 176`) and/or Step 3 (`line 178`) of `documentacion/certificacion-produccion.md`.

#### [Major] Finding 2 — Out-of-Bounds and Misaligned `autenticacion/tests.py` Line Citations
- **Where**: `documentacion/certificacion-produccion.md:24, 26, 28, 30` (and minor boundary off-by-one at `lines 27, 29`).
- **What & Why**:
  - `line 30` (`AC8`): cites `autenticacion/tests.py:3570-4190`. Actual `autenticacion/tests.py` has **4,177 lines** (`4,178` with trailing newline); line `4190` does not exist. The AC8 test classes (`SeedCategoriasProductosTests`..`DeploySecuritySettingsTests`) span `3570–4175` (`3568–4175` with decorators).
  - `line 24` (`AC2`): cites `autenticacion/tests.py:3468-3568` (`ExpirarPedidosCommandTests`). `ExpirarPedidosCommandTests` is `3468–3565`; line `3568` is `@override_settings(...)` of `SeedCategoriasProductosTests`.
  - `line 26` (`AC4`): cites `autenticacion/tests.py:414-496,656-990,1918-2158` (`WompiTests`, `OperationalPaymentFilterTests`). `OperationalPaymentFilterTests` is `1918–2150`; line `2158` is inside `@override_settings(...)` of `TimezoneBogotaTests`.
  - `line 28` (`AC6`): cites `autenticacion/tests.py:2262-2719` (`LiquidacionP006Tests`, `CarritoPaquetesTests`). `LiquidacionP006Tests` is `2262–2470` and `CarritoPaquetesTests` is `2479–2708`; line `2719` is inside `@override_settings(...)` of `AuthVerificationAndRecoveryTests`.
- **Suggestion**: Update the `autenticacion/tests.py` line ranges to exact AST boundaries:
  - `AC2` (`line 24`): `3468-3565` (or `3466-3565`)
  - `AC4` (`line 26`): `414-496,656-990,1918-2150`
  - `AC5` (`line 27`): `2159-2253`
  - `AC6` (`line 28`): `2262-2708`
  - `AC7` (`line 29`): `2721-3463`
  - `AC8` (`line 30`): `3570-4175` (or `3568-4175`)

#### [Minor] Finding 3 — `VITE_*` Build-Time Args vs Runtime `.env` Clarification
- **Where**: `documentacion/certificacion-produccion.md:149` (Compuerta 2).
- **What & Why**: States `"Verificar en .env y variables VITE_* los datos legales corporativos reales (CORPORATE_NIT, CORPORATE_RNT, correos de soporte/privacidad, teléfono)..."`. In `frontend_project/Dockerfile:8-30` and `.github/workflows/deploy.yml:138-148`, `VITE_*` variables (`VITE_CORPORATE_NIT`, `VITE_CORPORATE_RNT`, `VITE_SUPPORT_EMAIL`, `VITE_PRIVACY_EMAIL`, `VITE_SUPPORT_PHONE`) are Docker **build-time `ARG`s** (configured as GitHub Repository Variables `vars.VITE_*`), whereas `CORPORATE_*` live in runtime `.env` for the backend container (`/api/config/legal/`).
- **Suggestion**: Clarify `"CORPORATE_* en .env del backend y variables de build VITE_* (GitHub vars) para el frontend"`.

#### [Minor] Finding 4 — Migration Graph Description (`"grafo lineal"`)
- **Where**: `documentacion/certificacion-produccion.md:25` (`AC3`).
- **What & Why**: Describes `0001_initial .. 0023_detalles_venta_entregado_en` as `"24 archivos, grafo lineal sin hojas faltantes"`. Strictly speaking, `0006_items_fecha_reserva_and_more` and `0006_turista_foto_portada` branch and merge at `0009_merge_0006_turista_foto_portada_0008_items_cantidad` (a single-leaf DAG / linear-merged graph, as `explorer_m7_1` stated).
- **Suggestion**: Change `"grafo lineal"` to `"DAG unificado sin hojas faltantes"`.

#### [Minor] Finding 5 — `STATIC_LINKS` Extraction Scope Note
- **Where**: `documentacion/certificacion-produccion.md:102`.
- **What & Why**: Reports `STATIC_LINKS: total=80 unmatched=0` without noting the extraction pattern (vs `115` raw occurrences or `68–69` `to=`/`router.push(` links), though all counts consistently yield `unmatched=0`.
- **Suggestion**: Add parenthetical note clarifying `to=`, `router.push(`, and `path:` links across `*.vue`/`*.js` (excluding `router/index.js`).

### 1.3 Verified Claims (Spot-Checks & Cross-File Parity)
- `documentacion/seguridad-implementada.md:32` → verified against `autenticacion/throttles.py:10-23,29,76,93,99,105,111`, `autenticacion/views.py:96,109,122,135,175,242,266,290,355,360,2081`, and `amazoniaviva/urls.py:21,25` → **PASS**.
- `documentacion/seguridad-implementada.md:104` → cross-reference `[certificacion-produccion.md](certificacion-produccion.md)` → **PASS**.
- `README.md:90` → `[certificacion-produccion.md](documentacion/certificacion-produccion.md)` under `## Seguridad y operación` → **PASS**.
- `certificacion-produccion.md` symbol & line checks: `TimezoneBogotaTests` (`tests.py:2159`), `0001`..`0023` (24 migrations), `0020` (`11` `AddIndex`, `18` `AddConstraint`) vs `models.py` (`12` `Index`, `25` `CheckConstraint`/`UniqueConstraint`), `views.py:1587,1606,1689,1729,1754,2152,2377,2599,2805` (`venta__estado_pago='Pagado'`), `views.py:65-130,172-351,712-714,922-999,2049-2078`, `vistas_reportes.py:173-328`, `vistas_liquidacion.py:16,47-63,126-240,319-446,592-600`, `vistas_experiencias.py:180-304,374-483`, `uploads.py:27-150`, `views_productos.py:207-209,310-377`, `throttles.py:10-112`, `docker-compose.yml` (`5` services with `healthcheck`, `internal: true` network, closed `5433`), `router/index.js` (`20` routes with `meta.roles`, `pathMatch` catch-all), `despliegue-y-operacion.md` anchors (`#6-...` at `L112`, `#7-...` at `L137`), `auth_emails.py:15-109` (`109` lines total in 1-indexed view) → **PASS**.
- Integrity check: No fabricated test outputs; absent host runtimes (`django`, `node`, `npm`, `docker`, `psql`, `nginx`) and 19 `.git/index` entries pending host `git rm --cached` are transparently documented → **PASS**.

---

## 2. Logic Chain
1. Directly re-running `git rev-parse main`, `git branch --show-current`, `versionamiento.py check`, `tests/test_versionamiento.py`, Python AST, YAML parse, Vue SFC/link audit, and filesystem mtimes confirmed that `worker_m7` kept `main` intact (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`), modified only the 3 scoped documentation files, and accurately synced `documentacion/seguridad-implementada.md:32,104` and `README.md:90`.
2. However, AST inspection of `autenticacion/tests.py` (`4,177` lines) proved that `documentacion/certificacion-produccion.md:30` cites a non-existent line (`4190`) and lines `24, 26, 28` extend into adjacent classes' `@override_settings` decorators (Major Finding 2).
3. Furthermore, cross-referencing `documentacion/certificacion-produccion.md:176-182` against `.env.example:58`, `amazoniaviva/settings.py:68`, `autenticacion/compras.py:184`, `autenticacion/views.py:2114,2127`, and `autenticacion/wompi.py:25` proved that Section 5.1 omits `PAYMENT_PROVIDER=wompi`, which would leave Wompi disabled (`ambiente_pago=''`, `503 WompiUnavailable`) if an operator activates `CHECKOUT_MODE=pending` following Section 5.1 verbatim (Major Finding 1).
4. Because a release certification document must neither contain out-of-bounds audit citations nor omit a required `.env` key in its production activation checklist, the verdict is **`REQUEST_CHANGES`**.

---

## 3. Caveats
- Host runtime limitations prevent live execution of `manage.py check`, `makemigrations --check --dry-run`, `check --deploy --tag security --fail-level WARNING`, `manage.py test autenticacion`, `npm ci && npm run build`, `docker compose`, and `nginx -t` on this host (`django`, `node`, `npm`, `docker`, `psql`, `nginx` absent); this limitation is transparently documented in `certificacion-produccion.md:92,103,105-118`.

---

## 4. Conclusion
**Verdict: `REQUEST_CHANGES`**.
`documentacion/seguridad-implementada.md` (`lines 32, 104`) and `README.md` (`line 90`) are approved as-is, and `worker_m7` maintained strict ownership and integrity compliance. Before approving `M7_validation_certification`, `worker_m7` must update `documentacion/certificacion-produccion.md` to:
1. Add `PAYMENT_PROVIDER=wompi` explicitly to Section 5.1 (`lines 176–178`) before recreating `backend` and `scheduler`.
2. Fix the out-of-bounds and misaligned `autenticacion/tests.py` line ranges in Section 2.1 (`lines 24, 26, 27, 28, 29, 30`, especially `3570-4190` -> `3570-4175`).
3. Address Minor Findings 3–5 (`VITE_*` build-time vs runtime `.env` distinction at `line 149`, `"DAG unificado"` at `line 25`, `STATIC_LINKS` scope note at `line 102`).

---

## 5. Verification Method
Run from `/home/patrick/Documentos/Proyectos/Amazonia-Viva`:
1. `git rev-parse main` -> `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`; `git branch --show-current` -> `docs/mej-005-pagos`.
2. `python3 scripts/versionamiento.py check` -> `Versión consistente: 5.28.1`.
3. `python3 -m unittest discover -s tests -v` -> `Ran 22 tests` / `OK`.
4. `wc -l autenticacion/tests.py` and Python `ast.parse` on `autenticacion/tests.py` to confirm class line spans (`ExpirarPedidosCommandTests` `3468-3565`, `OperationalPaymentFilterTests` `1918-2150`, `LiquidacionP006Tests`+`CarritoPaquetesTests` `2262-2708`, `SeedCategoriasProductosTests`..`DeploySecuritySettingsTests` `3570-4175`, total `4177` lines).
5. Inspect `documentacion/certificacion-produccion.md:176-182` alongside `.env.example:58` and `autenticacion/wompi.py:25` to confirm `PAYMENT_PROVIDER=wompi` is explicitly listed.
6. Invalidation conditions: `main` SHA changes, `versionamiento.py check` fails, or `PAYMENT_PROVIDER=wompi` / line citations remain uncorrected.
