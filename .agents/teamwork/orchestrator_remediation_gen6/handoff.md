# Soft Handoff — `orchestrator_remediation_gen6` → `orchestrator_remediation_gen7`

## Milestone State
- **Protected Branch (`DO NOT TOUCH`)**: `main` @ `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (`v5.28.1`).
- **Active Working Branch**: `docs/mej-005-pagos`.
- **`M1_infra_secrets` (Oleada 1: `P0-11`, `P0-12`, `P0-03` infra)**: **DONE (`PASS`)** in `.agents/teamwork/orchestrator_remediation_gen2/GATE_STATUS.md`.
- **`M2_data_detalles_venta` (Oleada 1: `P0-08`, `P1-07`)**: **DONE (`PASS`)** in `.agents/teamwork/orchestrator_remediation_gen3/GATE_STATUS.md`.
- **`M3_checkout_wompi_tz` (Oleada 2: `P0-01`..`P0-05`)**: **DONE (`PASS`)** in `.agents/teamwork/orchestrator_remediation_gen4/GATE_STATUS.md`.
- **`M4_liquidacion_catalogo_carrito` (Oleada 2: `P0-06`, `P0-07`)**: **DONE (`PASS`)** in `.agents/teamwork/orchestrator_remediation_gen5/GATE_STATUS.md`.
- **`M5_auth_legal_mocks` (Oleada 2: `P0-09`, `P0-10`)**: **DONE (`PASS`)** in `.agents/teamwork/orchestrator_remediation_gen6/GATE_STATUS.md`:
  - 5-way Gate passed: `reviewer_m5_i2_1` (**APPROVE**), `reviewer_m5_i2_2` (**APPROVE**), `challenger_m5_i2_1` (**CONFIRM**), `challenger_m5_i2_2` (**CONFIRM**), `auditor_m5_i2` (**CLEAN**).
- **`M6a_p1_backend_ops` (Oleada 3: Backend/Ops/CI/Tests/Docs `P1` + M1–M5 carry-forwards)**: **IN_PROGRESS (Iteration 1 FAIL; ready for Iteration 2)**:
  - Iteration 1 Step a (`explorer_m6a_1..3`) & Step b (`worker_m6a`) **DONE**: implemented `autenticacion/uploads.py`, `0023_detalles_venta_entregado_en.py`, `DetalleFeedbackView`, `SubirEvidenciaView`, `DescargarEvidenciasZipView`, `CargaMasivaProductosAPIView`, `CargaMasivaPaquetesAPIView`, `DashboardKPIsView`, `CredentialsThrottle`/`TokenRefreshThrottle`/`AdminLoginThrottle`, `settings.py` CORS/CSRF gating, M2–M5 carry-forwards, `frontend_project/nginx.conf`, `frontend_project/Dockerfile`, `.github/workflows/deploy.yml`, `seed_categorias_productos.py`, `.env.example`, `autenticacion/tests.py` (`DEBUG=false` + 6 new test suites), `README.md`, `documentacion/seguridad-implementada.md`, `documentacion/instructivo-versionamiento.md`, and `documentacion/despliegue-y-operacion.md`.
  - Iteration 1 Step c: `reviewer_m6a_2` returned **APPROVE** (`reviewer_m6a_2/handoff.md`), `reviewer_m6a_1` returned **REQUEST_CHANGES** (`reviewer_m6a_1/handoff.md`) with:
    1. **[Critical]** `autenticacion/tests.py:3657-3658` (`DetalleFeedbackHardeningTests`): inserts two `ExperienciaCalificacion` rows for the same `detalle_venta`, violating `UniqueConstraint(fields=['detalle_venta'], name='exp_calificacion_unica_detalle')` (`models.py:618`, migration `0020:317`) — deterministic `IntegrityError`.
    2. **[Critical]** `autenticacion/tests.py:4010, 4015-4016` (`DeploySecuritySettingsTests`): `SECRET_KEY='s' * 60` has only 1 unique character and fails Django's `security.W009` check (`>= 5` unique chars).
    3. **[Major]** `autenticacion/throttles.py:51-54` (`CredentialsThrottle.get_ident`): validates every hop in `HTTP_X_FORWARDED_FOR` instead of only `candidates[-trusted_proxies]`, allowing malformed leftmost `XFF` values to force fallback to the shared proxy `REMOTE_ADDR` bucket (plus add a test for `HTTP_X_FORWARDED_FOR='invalid, 198.51.100.20'`).
    4. **[Minor]** `autenticacion/views_productos.py:128-162` (`CargaMasivaProductosAPIView.get` missing `wb.close()`), `autenticacion/views.py:412, 444` (`NewPack`/`UpdatePack` missing `isinstance(request.data, dict)` guard), and optional `reviewer_m6a_2` polish in `frontend_project/Dockerfile:40` (`sed` `/var/run/nginx.pid` before `/run/nginx.pid`).
- **`M6b_p1_frontend` (Oleada 3: Frontend `P1` + M3–M5 carry-forwards)**: **IN_PROGRESS (Iteration 1 Step c partially complete)**:
  - Step a (`explorer_m6b_1..3`) & Step b (`worker_m6b`) **DONE**: implemented all router/404/broken-link/safe-redirect fixes (`NotFound.vue`, `safeRedirect.js`, `App.vue`, `router/index.js`, `login.vue`, `axios.js`, `header.vue`, `home.vue`, `feedback-experiencia.vue`, `detalle-paquete.vue`, `detalle-producto.vue`), `VistaPerfilPublico.vue`, `VentasProveedor.vue`, `GestionReservas.vue`, `useCatalogo.js`, `catalogo.vue`, error surfacing & A11y (`P1-10`/`P1-02`), simulated ETA/stats cleanup (`mis-productos.vue`, `home.vue`), and M3–M5 carry-forwards (`pago.vue`, `liquidacion.vue`, `useCarrito.js`, `carrito.vue`, `signup.vue`).
  - Step c: `reviewer_m6b_1` returned **APPROVE** (`reviewer_m6b_1/handoff.md`, 3 minor non-blocking notes: case-sensitive `/auth/` check in `safeRedirect.js:24`/`router/index.js:272`, `selectedDateGroup` cleanup in `GestionReservas.vue:933-945`, nested `<main>` in `VistaPerfilPublico.vue:435` & missing `:alt` in `VentasProveedor.vue:792`).
  - Remaining for `M6b_p1_frontend`: 2nd Reviewer (`reviewer_m6b_2`) -> 2 Challengers (`challenger_m6b_1`, `challenger_m6b_2`) -> 1 Forensic Auditor (`auditor_m6b`) -> Gate.
- **`M7_validation_certification` (Oleada 3)**: **PLANNED** (executes after `M6a` & `M6b` Gates PASS).

## Active Subagents
- None. All 16/16 spawned subagents in gen6 are idle/completed; heartbeat cron (`task-206`) and safety timer (`task-207`) are cancelled.

## Pending Decisions & Constraints
1. **Critical Git Constraint**: Never touch, checkout, merge, rebase, reset, or rewrite history on `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`).
2. **Host Runtime & Read-Only `.git` Constraints**:
   - `django`, `PIL`, `openpyxl`, `yaml`, `rest_framework`, `node`, `npm`, and `docker` are not installed on this container; verification relies on `scripts/versionamiento.py check`, `tests/test_versionamiento.py`, Python AST, and SFC/HTML/import checks, with full CI/Docker/Wompi Sandbox/Backup-Restore checklist documented in `M7`.
   - `.git` is mounted read-only in this sandbox, so the 19 pre-existing `.git/index` entries (`db.sqlite3`, `amazoniaviva/__pycache__/*.pyc`, deleted test scripts, `scratch/`) require running `git rm --cached ... && git add -u` on the host before committing/pushing.

## Remaining Work (Concrete Next Steps for `orchestrator_remediation_gen7`)
1. Initialize `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen7/` (`DISPATCH.md`, `BRIEFING.md`, `progress.md`, `PROJECT.md`, `GATE_STATUS.md`).
2. **Complete `M6a_p1_backend_ops` Iteration 2**:
   - Step a: 3 Explorers inspecting `reviewer_m6a_1/handoff.md` (and `reviewer_m6a_2/handoff.md` minor notes) -> Step b: `worker_m6a_i2` fixing the 2 Critical test bugs, 1 Major `CredentialsThrottle.get_ident` bug, and Minor notes -> Step c: 2 Reviewers -> Step d: 2 Challengers -> Step e: 1 Forensic Auditor -> Step f: Gate (`GATE_STATUS.md`, mark `M6a` = `DONE`).
3. **Complete `M6b_p1_frontend` Iteration 1** (in parallel where disjoint):
   - Spawn `reviewer_m6b_2` (2nd Reviewer, completing Step c alongside `reviewer_m6b_1` APPROVE) -> Step d: 2 Challengers -> Step e: 1 Forensic Auditor -> Step f: Gate (`GATE_STATUS.md`, mark `M6b` = `DONE`).
4. **Execute `M7_validation_certification`** (once `M6a` & `M6b` Gates PASS; escalate to Gen 8 via Sentinel if Gen 7 reaches 16/16 spawns before M7 completes):
   - Full runnable checks (`versionamiento.py check`, `tests/test_versionamiento.py`, Python AST, Vue SFC/HTML/import checks, `git rev-parse main` == `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`), AC1–AC9 verification, and final certification report detailing exact CI/staging, Wompi Sandbox E2E, host `git rm --cached`, and backup/restore drill steps prior to enabling `CHECKOUT_MODE` and `ALLOW_WITHDRAWALS`.

## Key Artifacts
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/ORIGINAL_REQUEST.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen6/PROJECT.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen6/GATE_STATUS.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen6/BRIEFING.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen6/progress.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/worker_m6a/handoff.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/worker_m6b/handoff.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/reviewer_m6a_1/handoff.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/reviewer_m6a_2/handoff.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/reviewer_m6b_1/handoff.md`
