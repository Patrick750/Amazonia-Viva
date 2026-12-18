# Hard Handoff Report — `explorer_m7_i2_2` (`M7_validation_certification`, Iteration 2, Step a)

- **Type**: Hard Handoff
- **Milestone**: `M7_validation_certification` (Iteration 2, Step a — `autenticacion/tests.py` & Line Citation Accuracy Audit)
- **Timestamp (UTC)**: `2026-12-12T21:53:26Z`
- **Active Branch**: `docs/mej-005-pagos`
- **Protected Branch (`main`)**: `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (verified untouched)
- **Target File Audited**: `documentacion/certificacion-produccion.md` (read-only; no project files modified)

**Core Summary**: Auditing every line citation, AST class span, symbol name, migration DAG description, and static metric in `documentacion/certificacion-produccion.md` confirmed all 4 `reviewer_m7_1` citation/precision findings (including the out-of-bounds `autenticacion/tests.py:3570-4190` on a `4,177`-line file and `tests.py` decorator bleed at lines `24, 26, 27, 28, 29`) plus 5 additional minor boundary/scope inaccuracies (`.dockerignore:1-34`, `schemas.py:12-25`, `auth_emails.py:15-109`, `views.py:65-130`, `router/index.js:73-230,258-295`, `vistas_experiencias.py:180-304`, `throttles.py:10-112`, and `414-496` attributed to `WompiTests` instead of `SecurityTests`). All `22` test classes (`194` test methods), `24` migrations (`0001..0023`), `25` model constraints / `12` indexes, `20` `meta.roles` routes, and `5` `seed_*` commands are verified real.

---

## 1. Observation

### 1.1 Git State & Host Verification
- `git branch --show-current` -> `docs/mej-005-pagos` (exit `0`).
- `git rev-parse main` -> `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (exit `0`).
- `PYTHON_AST`: `checked=80 errors=0` (exit `0`).
- `YAML_PARSE`: `checked=4 errors=0` (`./.github/workflows/deploy.yml`, `./.github/workflows/pr-lint.yml`, `./.github/workflows/version-on-merge.yml`, `./docker-compose.yml`).
- `VUE_SFC`: `vue_files=67 js_files=25 sfc_issues=6` (`WelcomeItem.vue`, `IconCommunity.vue`, `IconDocumentation.vue`, `IconEcosystem.vue`, `IconSupport.vue`, `IconTooling.vue`).
- `tests/test_versionamiento.py` AST method count: `22` `test_*` methods.

### 1.2 Complete AST Inventory of `autenticacion/tests.py`
Direct `ast.parse` on `autenticacion/tests.py` (`4,177` lines via `splitlines()` / `4,178` 1-indexed lines with trailing newline; `22` classes; `194` `test_*` methods):

| # | Class Name | Class Span (`lineno..end_lineno`) | Span With Decorators | `test_*` Methods |
|---|---|---|---|---|
| 1 | `SecurityTests` | `76..558` | `74..558` | `44` |
| 2 | `ConcurrencyTests` | `563..648` | `561..648` | `5` |
| 3 | `WompiTests` | `656..990` | `651..990` | `24` |
| 4 | `EstandarPaquetesTests` | `998..1195` | `993..1195` | `13` |
| 5 | `SeedActividadesTests` | `1200..1233` | `1198..1233` | `2` |
| 6 | `RecorridosGpsTests` | `1238..1492` | `1236..1492` | `27` |
| 7 | `GrupoRecorridoTests` | `1498..1592` | `1496..1592` | `10` |
| 8 | `ImagenesPerfilTests` | `1597..1694` | `1595..1694` | `9` |
| 9 | `DataIntegrityAndReportsTests` | `1699..1910` | `1697..1910` | `5` |
| 10 | `OperationalPaymentFilterTests` | `1918..2150` | `1913..2150` | `5` |
| 11 | `TimezoneBogotaTests` | `2159..2253` | `2153..2253` | `3` |
| 12 | `LiquidacionP006Tests` | `2262..2470` | `2256..2470` | `6` |
| 13 | `CarritoPaquetesTests` | `2479..2708` | `2473..2708` | `6` |
| 14 | `AuthVerificationAndRecoveryTests` | `2721..3137` | `2711..3137` | `10` |
| 15 | `LegalVerificationRemovalTests` | `3145..3271` | `3140..3271` | `4` |
| 16 | `ConfigLegalAndCancellationTests` | `3280..3463` | `3274..3463` | `4` |
| 17 | `ExpirarPedidosCommandTests` | `3468..3565` | `3466..3565` | `2` |
| 18 | `SeedCategoriasProductosTests` | `3570..3600` | `3568..3600` | `1` |
| 19 | `DetalleFeedbackHardeningTests` | `3605..3716` | `3603..3716` | `3` |
| 20 | `UploadZipAndExcelValidationTests` | `3721..3959` | `3719..3959` | `3` |
| 21 | `EndpointValidationAndCarryForwardTests` | `3964..4154` | `3962..4154` | `7` |
| 22 | `DeploySecuritySettingsTests` | `4168..4175` | `4157..4175` | `1` |

- Also verified `autenticacion/tests.py:414-496` via `view_file`: contains `test_product_purchase_requires_valid_shipping_and_persists_envio` (`414-477`), `test_tour_only_purchase_does_not_require_shipping` (`479-489`), and `test_idempotency_conflict_on_changed_shipping_address` (`491-495`), all inside `SecurityTests` (`76..558`), NOT `WompiTests`.

### 1.3 Migrations DAG & Model/Constraint Parity (`certificacion-produccion.md:25,70,81`)
- `autenticacion/migrations/`: `24` files (`0001_initial.py` .. `0023_detalles_venta_entregado_en.py`).
- Branch & merge structure observed via AST `Migration.dependencies`:
  - `0006_items_fecha_reserva_and_more` -> `[('autenticacion', '0005_venta_novedades_turistas')]`
  - `0006_turista_foto_portada` -> `[('autenticacion', '0005_venta_novedades_turistas')]`
  - `0007_detalles_venta_estado` -> `[('autenticacion', '0006_items_fecha_reserva_and_more')]`
  - `0008_items_cantidad` -> `[('autenticacion', '0007_detalles_venta_estado')]`
  - `0009_merge_0006_turista_foto_portada_0008_items_cantidad` -> `[('autenticacion', '0006_turista_foto_portada'), ('autenticacion', '0008_items_cantidad')]`
  - Single leaf node: `['0023_detalles_venta_entregado_en']`.
- `0020_detalles_venta_fk_constraints_indices.py`: `11` `migrations.AddIndex(`, `18` `migrations.AddConstraint(`.
- `autenticacion/models.py` (`738` lines): `12` `models.Index(`, `15` `models.CheckConstraint(`, `10` `models.UniqueConstraint(` (`25` constraints total).

### 1.4 Verification of Every Other Citation in `documentacion/certificacion-produccion.md`

#### Exact Matches (Verified PASS)
- `line 10`: `.env.example:55-56` (`CHECKOUT_MODE=disabled`, `ALLOW_WITHDRAWALS=false`); `amazoniaviva/settings.py:64-67` (`CHECKOUT_MODE`, `ALLOW_WITHDRAWALS`).
- `line 23`: `.gitignore:7-34` (`34` lines total); `documentacion/rotacion-y-purga-secretos.md` (exists).
- `line 24`: `amazoniaviva/settings.py:121-137,295-296`; `amazoniaviva/Dockerfile:1-31` (`31` lines total); `docker-compose.yml:1-204` (`204` lines total, `5` services with `healthcheck`, `internal: true` on `amazoniaviva-network`, no host ports on `db`); `autenticacion/management/commands/expirar_pedidos.py:13-22` (`22` lines total).
- `line 25`: `amazoniaviva/settings.py:220-235`; `autenticacion/vistas_reportes.py:173-328` (`ExportarDespachoProveedorAPIView` ends at `327`, `328` blank); `autenticacion/tests.py:1699-1910` (`DataIntegrityAndReportsTests`).
- `line 26`: `autenticacion/models.py:519-523` (`envio_nombre`..`envio_ciudad`) + `0021_venta_envio_campos.py`; `autenticacion/compras.py:35-61,108-113,177-220`; `autenticacion/wompi.py:136-182`; `autenticacion/vistas_pagos.py:27-75`; `autenticacion/views.py:1587,1606,1689,1729,1754,2152,2377,2599,2805` (all 9 lines contain `venta__estado_pago='Pagado'` or `detalle_venta__venta__estado_pago='Pagado'`); `frontend_project/src/views/pago.vue:73-107,237-375,520-566,665-736`.
- `line 27`: `amazoniaviva/settings.py:279-289`; `autenticacion/compras.py:26,30`; `autenticacion/operaciones_pedidos.py:25-44,108-112,139`; `frontend_project/src/utils/fechaColombia.js:5-52`.
- `line 28`: `autenticacion/vistas_liquidacion.py:16,47-63,126-240,319-446,592-600`; `frontend_project/src/views/liquidacion.vue:75-138,227-274,741-771,968-1014`; `frontend_project/src/composables/useCatalogo.js:26-91,128-136,168-251`; `frontend_project/src/composables/useCarrito.js:68-229`; `frontend_project/src/views/detalle-paquete.vue:40-84,243-289,687-770`; `frontend_project/src/views/carrito.vue:23-163,345-431`.
- `line 29`: `autenticacion/views.py:172-351,2049-2078`; `.env.example:47-53`.
- `line 30`: `autenticacion/vistas_experiencias.py:374-483` (`DescargarEvidenciasZipView`); `autenticacion/uploads.py:27-150`; `autenticacion/views.py:712-714,922-999`; `autenticacion/views_productos.py:207-209,310-377`.
- `line 66`: `wompi.py:166-182` (`VOIDED`).
- `line 69`: `useCatalogo.js:135` (inside `obtenerTourPorId`, `128-136`).
- `line 75`: `meta.roles` in `20` routes (`router/index.js` has `20` `roles: [` definitions).
- `line 80`: `5` idempotent `seed_*` commands in `.github/workflows/deploy.yml:191-195` (`seed_groups`, `seed_actividades`, `seed_estandar_paquetes`, `seed_categorias_paquetes`, `seed_categorias_productos`).
- `lines 156, 193`: Markdown anchors in `documentacion/despliegue-y-operacion.md`:
  - `#6-compuerta-obligatoria-checklist-e2e-en-wompi-sandbox` -> `despliegue-y-operacion.md:112` (`## 6. Compuerta Obligatoria: Checklist E2E en Wompi Sandbox`).
  - `#7-procedimiento-de-reversión-rollback-e-incidentes` -> `despliegue-y-operacion.md:137` (`## 7. Procedimiento de Reversión (Rollback) e Incidentes`).

#### Discrepancies, Out-of-Bounds & Precision Defects Found
1. **`line 23` (`.dockerignore:1-34`)**: `.dockerignore` has `35` non-empty lines (`line 35` is `frontend_project/.vscode`; `line 36` is trailing EOF).
2. **`line 23` (`documentacion/despliegue-y-operacion.md:9-24`)**: Section 1 content ends at `line 23`; `line 24` is blank before `---` on `line 25`.
3. **`line 24` (`autenticacion/tests.py:3468-3568`)**: `ExpirarPedidosCommandTests` spans `3468-3565` (`3466-3565` with `@override_settings`). Line `3568` is inside `@override_settings` of `SeedCategoriasProductosTests`.
4. **`line 25` (`grafo lineal sin hojas faltantes`)**: Migrations `0006_items_fecha_reserva_and_more` and `0006_turista_foto_portada` branch from `0005` and merge at `0009_merge_0006_turista_foto_portada_0008_items_cantidad`; the graph is a unified single-leaf DAG, not strictly linear.
5. **`line 26` (`autenticacion/schemas.py:12-25`)**: `EnvioCompraSerializer` (`12-17`) and `CompraSerializer` (`20-24`) end at `line 24`; `line 25` is blank.
6. **`line 26` (`autenticacion/tests.py:414-496,656-990,1918-2158` (`WompiTests`, `OperationalPaymentFilterTests`))**:
   - `OperationalPaymentFilterTests` spans `1918-2150` (`1913-2150` with decorators). Line `2158` is inside `@override_settings` of `TimezoneBogotaTests` (`2153-2158`).
   - Lines `414-496` belong to `SecurityTests` (`76-558`), not `WompiTests` (`656-990`).
7. **`line 27` (`autenticacion/tests.py:2159-2254`)**: `TimezoneBogotaTests` spans `2159-2253` (`2153-2253` with decorators); `line 2254` is blank.
8. **`line 28` (`autenticacion/tests.py:2262-2719`)**: `LiquidacionP006Tests` (`2262-2470`) + `CarritoPaquetesTests` (`2479-2708`) end at `2708` (`2256-2708` with decorators). Line `2719` is inside `@override_settings` of `AuthVerificationAndRecoveryTests` (`2711-2720`).
9. **`line 29` (`autenticacion/auth_emails.py:15-109`)**: `auth_emails.py` has `108` code lines (`return True` on `line 108`; `line 109` is the trailing blank EOF line in 1-indexed `view_file`).
10. **`line 29` (`autenticacion/views.py:65-130`)**: `_respuesta_registro`..`RegistroTurista` ends at `line 129`; `line 130` is blank.
11. **`line 29` (`autenticacion/tests.py:2721-3464`)**: `AuthVerificationAndRecoveryTests` (`2721-3137`), `LegalVerificationRemovalTests` (`3145-3271`), and `ConfigLegalAndCancellationTests` (`3280-3463`) end at `3463` (`2711-3463` with decorators); `line 3464` is blank.
12. **`line 30` (`router/index.js:73-230,258-295`)**: `/panel/dashboard` route object opens at `line 72` (`{`, `path` on `73`); `router.beforeEach` spans `239-298` (with `meta.requiresAuth`/`meta.roles` guard at `280-295`, whereas `258` is `|| to.name === 'not_found'`).
13. **`line 30` (`vistas_experiencias.py:180-304`)**: `DetalleFeedbackView` ends at `line 303`; `line 304` is blank.
14. **`line 30` (`throttles.py:10-112`)**: `_TRUSTED_PROXY_NETWORKS`..`AdminLoginThrottle` ends at `line 111`; `line 112` is blank.
15. **`line 30` (`autenticacion/tests.py:3570-4190`)**: **Out of bounds** — `autenticacion/tests.py` has `4,177` lines (`4,178` with trailing newline), so `line 4190` does not exist. AST span for `SeedCategoriasProductosTests`..`DeploySecuritySettingsTests` is `3570-4175` (`3568-4175` with decorators).
16. **`line 102` (`STATIC_LINKS: total=80 unmatched=0`)**: Regex `(?:to=["']|router\.push\(["']|path:\s*["'])(/[^"'${}\s?#]*)` across `frontend_project/src/**/*.{vue,js}` excluding `router/index.js` yields **`115`** occurrences (`0` unmatched); without `path:` it yields **`89`** occurrences (`0` unmatched). `80` has no extraction pattern documented and is not directly reproduced by standard `to=`/`router.push(`/`path:` regexes.
17. **`line 107` (`Python 3.12, PostgreSQL 16, Node 24 ... conforme a .github/workflows/deploy.yml y docker-compose.yml`)**: `.github/workflows/deploy.yml:32,89,99` uses `Python 3.12`, `postgres:16-alpine`, `Node 24`, whereas `docker-compose.yml:114,169` uses `postgres:15-alpine` and `frontend_project/Dockerfile:1` uses `node:22-slim`.
18. **`line 149` (`Verificar en .env y variables VITE_*`)**: `CORPORATE_*` are backend runtime `.env` keys (`.env.example:47-53`, `settings.py:56-62`), whereas `VITE_*` are Docker build-time `ARG`s passed via GitHub Repository Variables `vars.VITE_*` (`.github/workflows/deploy.yml:138-148`, `frontend_project/Dockerfile:8-30`).
19. **`lines 176–178` (Cross-reference to `reviewer_m7_1` Major Finding 1)**: Section 5.1 omits `PAYMENT_PROVIDER=wompi` (`.env.example:58` defaults `PAYMENT_PROVIDER=none`, `settings.py:68`).

---

## 2. Logic Chain
1. Running `ast.parse` on `autenticacion/tests.py` (`4,177` non-EOF lines) directly established exact class start/end lines and decorator start lines for all `22` classes (`Observation 1.2`). Comparing those against `certificacion-produccion.md:24,26,27,28,29,30` proves `line 30` (`4190`) is out-of-bounds and `lines 24, 26, 28` extend into adjacent classes' `@override_settings` decorators, while `line 26` omits `SecurityTests` for `414-496`.
2. Parsing `Migration.dependencies` across all `24` migration files (`Observation 1.3`) proved the graph branches at `0006` and merges at `0009`, leaving one leaf (`0023`), making `"grafo lineal"` at `line 25` imprecise.
3. Inspecting boundary lines (`lineno - 1 .. end + 1`) of every other cited file (`Observation 1.4`) revealed minor off-by-one/blank-line boundaries on `.dockerignore:1-34` (`1-35`), `schemas.py:12-25` (`12-24`), `auth_emails.py:15-109` (`15-108`), `views.py:65-130` (`65-129`), `router/index.js:73-230,258-295` (`72-230,239-298` or `72-230,280-295`), `vistas_experiencias.py:180-304` (`180-303`), and `throttles.py:10-112` (`10-111`), plus the `STATIC_LINKS` scope mismatch (`115` / `89` vs undocumented `80`), CI vs Compose PG/Node versions at `line 107`, and `VITE_*` build-arg vs `.env` distinction at `line 149`.

---

## 3. Caveats
- Host environment (`Python 3.14.10`, no `django`/`node`/`npm`/`docker`/`psql`/`nginx`) prevents runtime test execution; only static AST/file/YAML/regex verification was performed here.
- `explorer_m7_i2_1` is handling the operational/Wompi/activation deep-dive (`PAYMENT_PROVIDER=wompi`, Compuertas 1–4); item #19 in Section 1.4 is cross-referenced solely for completeness.
- `tests.py` class ranges in the replacement table below are given as AST class body spans (`class ...` to last statement), noting decorator start lines where helpful for `worker_m7_i2` consistency.

---

## 4. Conclusion & Exact Replacement Table for `worker_m7_i2`

Apply the following exact replacements in `documentacion/certificacion-produccion.md` (on branch `docs/mej-005-pagos` only):

| Line | Current Text in `certificacion-produccion.md` | Exact Verified Replacement | Severity / Reason |
|---|---|---|---|
| `23` | `.dockerignore:1-34` | `.dockerignore:1-35` | Minor off-by-one (`frontend_project/.vscode` at line 35) |
| `23` | `documentacion/despliegue-y-operacion.md:9-24` | `documentacion/despliegue-y-operacion.md:9-23` | Minor trailing blank line (`24` is blank) |
| `24` | `autenticacion/tests.py:3468-3568` (`ExpirarPedidosCommandTests`) | `autenticacion/tests.py:3468-3565` (`ExpirarPedidosCommandTests`) *(or `3466-3565` con decorador)* | **Major (`reviewer_m7_1` F2)**: `3568` bleeds into `SeedCategoriasProductosTests` decorator |
| `25` | `24 archivos, grafo lineal sin hojas faltantes` | `24 archivos, DAG unificado a una sola hoja tras el merge \`0009\` de las ramas \`0006–0008\`, sin migraciones huérfanas` | Minor (`reviewer_m7_1` F4): branch/merge at `0006–0009` |
| `26` | `autenticacion/schemas.py:12-25` | `autenticacion/schemas.py:12-24` | Minor trailing blank line (`25` is blank) |
| `26` | `autenticacion/tests.py:414-496,656-990,1918-2158` (`WompiTests`, `OperationalPaymentFilterTests`) | `autenticacion/tests.py:414-496,656-990,1918-2150` (`SecurityTests`, `WompiTests`, `OperationalPaymentFilterTests`) | **Major (`reviewer_m7_1` F2)**: `2158` bleeds into `TimezoneBogotaTests` decorator; `414-496` belong to `SecurityTests` |
| `27` | `autenticacion/tests.py:2159-2254` (`TimezoneBogotaTests`) | `autenticacion/tests.py:2159-2253` (`TimezoneBogotaTests`) | Minor (`reviewer_m7_1` F2): `2254` is blank |
| `28` | `autenticacion/tests.py:2262-2719` (`LiquidacionP006Tests`, `CarritoPaquetesTests`) | `autenticacion/tests.py:2262-2708` (`LiquidacionP006Tests`, `CarritoPaquetesTests`) | **Major (`reviewer_m7_1` F2)**: `2719` bleeds into `AuthVerificationAndRecoveryTests` decorator |
| `29` | `autenticacion/auth_emails.py:15-109` | `autenticacion/auth_emails.py:15-108` | Minor off-by-one (`109` is trailing EOF blank line) |
| `29` | `autenticacion/views.py:65-130,172-351,2049-2078` | `autenticacion/views.py:65-129,172-351,2049-2078` | Minor trailing blank line (`130` is blank) |
| `29` | `autenticacion/tests.py:2721-3464` (`AuthVerificationAndRecoveryTests`, `LegalVerificationRemovalTests`, `ConfigLegalAndCancellationTests`) | `autenticacion/tests.py:2721-3463` (`AuthVerificationAndRecoveryTests`, `LegalVerificationRemovalTests`, `ConfigLegalAndCancellationTests`) | Minor (`reviewer_m7_1` F2): `3464` is blank |
| `30` | `router/index.js:73-230,258-295` | `router/index.js:72-230,239-298` *(or `72-230,280-295` for guard roles check)* | Minor boundary (`72` opens route object; `beforeEach` starts at `239`, `meta.roles` at `280-295`) |
| `30` | `vistas_experiencias.py:180-304,374-483` | `vistas_experiencias.py:180-303,374-483` | Minor trailing blank line (`304` is blank) |
| `30` | `throttles.py:10-112` | `throttles.py:10-111` | Minor trailing blank line (`112` is blank) |
| `30` | `autenticacion/tests.py:3570-4190` | `autenticacion/tests.py:3570-4175` (`SeedCategoriasProductosTests`..`DeploySecuritySettingsTests`) *(or `3568-4175` con decoradores)* | **Major (`reviewer_m7_1` F2)**: `4190` is out-of-bounds (`tests.py` has `4,177` lines) |
| `102` | `STATIC_LINKS: total=80 unmatched=0` | `STATIC_LINKS: total=115 unmatched=0 (ocurrencias literales \`to=\`, \`router.push(\` y \`path:\` en \`*.vue\`/\`*.js\` fuera de \`router/index.js\`; 89 excluyendo \`path:\`)` | Minor (`reviewer_m7_1` F5): align count & extraction pattern |
| `107` | `(`Python 3.12`, `PostgreSQL 16`, `Node 24`, `Docker` y `Nginx`, conforme a `.github/workflows/deploy.yml` y `docker-compose.yml`)` | `(`Python 3.12`, `PostgreSQL 16` y `Node 24` en `.github/workflows/deploy.yml`; `python:3.12-slim`, `postgres:15-alpine`, `node:22-slim` y `nginx:alpine` en `docker-compose.yml` y Dockerfiles)` | Minor (`reviewer_m7_2` F2): CI vs Compose/Dockerfile image versions |
| `149` | `Verificar en `.env` y variables `VITE_*` los datos legales corporativos reales (`CORPORATE_NIT`, `CORPORATE_RNT`, correos de soporte/privacidad, teléfono)` | `Verificar los datos legales corporativos reales (`CORPORATE_*` en `.env` del backend y `ARG`/`vars.VITE_*` de build en GitHub Actions / `frontend_project/Dockerfile`: `VITE_CORPORATE_NIT`, `VITE_CORPORATE_RNT`, `VITE_SUPPORT_EMAIL`, `VITE_PRIVACY_EMAIL`, `VITE_SUPPORT_PHONE`)` | Minor (`reviewer_m7_1` F3): build-time `VITE_*` vs runtime `.env` |

*(Plus coordinate with `explorer_m7_i2_1` on `lines 176–178` for `PAYMENT_PROVIDER=wompi`, Major Finding 1 of `reviewer_m7_1`.)*

---

## 5. Verification Method
Run from `/home/patrick/Documentos/Proyectos/Amazonia-Viva` on `docs/mej-005-pagos`:
1. Confirm `main` untouched & branch active: `git rev-parse main && git branch --show-current` -> `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` and `docs/mej-005-pagos`.
2. Re-run Python AST class span inspection on `autenticacion/tests.py`:
   ```bash
   python3 -c "import ast; src=open('autenticacion/tests.py').read(); t=ast.parse(src); print('lines:', len(src.splitlines())); [print(c.name, c.lineno, c.end_lineno) for c in t.body if isinstance(c, ast.ClassDef)]"
   ```
   Verify all 22 class spans match Section 1.2 and `documentacion/certificacion-produccion.md` contains no line number `> len(file.splitlines())` for any cited file.
3. Re-run `STATIC_LINKS` count with `(?:to=["']|router\.push\(["']|path:\s*["'])(/[^"'${}\s?#]*)` across `frontend_project/src/**/*.{vue,js}` excluding `router/index.js` -> `total=115 unmatched=0`.
4. **Invalidation conditions**: any modification to `main`, any line citation in `documentacion/certificacion-produccion.md` exceeding target file line count or bleeding into an adjacent test class's `@override_settings` decorator, or mismatch between `STATIC_LINKS` reported total and documented extraction pattern.
