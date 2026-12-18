# Soft Handoff — `orchestrator_remediation_gen4` → `orchestrator_remediation_gen5`

## Milestone State
- **Protected Branch (`DO NOT TOUCH`)**: `main` @ `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (`v5.28.1`).
- **Active Working Branch**: `docs/mej-005-pagos`.
- **`M1_infra_secrets` (Oleada 1: `P0-11`, `P0-12`, `P0-03` infra)**: **DONE (`PASS`)** in `.agents/teamwork/orchestrator_remediation_gen2/GATE_STATUS.md`.
- **`M2_data_detalles_venta` (Oleada 1: `P0-08`, `P1-07`)**: **DONE (`PASS`)** in `.agents/teamwork/orchestrator_remediation_gen3/GATE_STATUS.md`.
- **`M3_checkout_wompi_tz` (Oleada 2: `P0-01`, `P0-02`, `P0-03` queries, `P0-04`, `P0-05`)**: **DONE (`PASS`)** in `.agents/teamwork/orchestrator_remediation_gen4/GATE_STATUS.md`:
  - `worker_m3_i2` fixed `autenticacion/tests.py:235-249` (`test_partial_cart_preserved` cancels pending order via `/cancelar/` before `demo` sub-step without weakening `pendiente_igual`), `autenticacion/schemas.py:16` (`allow_null=True` on `apto`), `autenticacion/compras.py:117` (`.order_by('pk')`), and `autenticacion/management/commands/expirar_pedidos.py:14` (`.order_by('pk')`).
  - 5-way Gate passed: `reviewer_m3_i2_1` (**APPROVE**), `reviewer_m3_i2_2` (**APPROVE**), `challenger_m3_i2_1` (**CONFIRM**), `challenger_m3_i2_2` (**CONFIRM**), `auditor_m3_i2` (**CLEAN**).
- **`M4_liquidacion_catalogo_carrito` (Oleada 2: `P0-06`, `P0-07`)**: **IN_PROGRESS (Iteration 1 Steps a–c DONE; Steps d–f pending in gen5)**:
  - Step a (3 Explorers): `explorer_m4_1`, `explorer_m4_2`, `explorer_m4_3` all completed.
  - Step b (2 Disjoint Workers):
    - `worker_m4_backend` (**DONE**): modified `autenticacion/vistas_liquidacion.py`, `autenticacion/schemas.py`, `autenticacion/serializers.py`, `autenticacion/views.py`, `autenticacion/tests.py` (`LiquidacionP006Tests` + `CarritoPaquetesTests`).
    - `worker_m4_frontend` (**DONE**): modified `frontend_project/src/views/liquidacion.vue`, `frontend_project/src/composables/useCatalogo.js`, `frontend_project/src/views/detalle-paquete.vue`, `frontend_project/src/views/detalle-producto.vue`, `frontend_project/src/composables/useCarrito.js`, `frontend_project/src/views/carrito.vue`, `frontend_project/src/views/login.vue`, `frontend_project/src/views/signup.vue`, `frontend_project/src/api/axios.js` (leaving M5 cancellation copy untouched in `detalle-paquete.vue` & `carrito.vue`).
  - Step c (2 Independent Reviewers):
    - `reviewer_m4_1` (**APPROVE**): wrote complete review to `.agents/teamwork/reviewer_m4_1/handoff.md` (then hit `429 RESOURCE_EXHAUSTED` right before sending final message).
    - `reviewer_m4_2` (**APPROVE**): wrote `.agents/teamwork/reviewer_m4_2/handoff.md` and sent `APPROVE` message (hit `429 RESOURCE_EXHAUSTED` after completion).
  - Remaining for M4 Gate:
    - Step d: Spawn 2 Challengers (`challenger_m4_1` empirical backend, `challenger_m4_2` empirical frontend & contract parity).
    - Step e: Spawn 1 Forensic Auditor (`auditor_m4`).
    - Step f: Evaluate Gate in `GATE_STATUS.md` and mark `M4_liquidacion_catalogo_carrito` = `DONE` in `PROJECT.md` (if all pass).
- **`M5_auth_legal_mocks` (Oleada 2: `P0-09`, `P0-10`)**: **PLANNED** (blocked on M4 PASS).
- **`M6a_p1_backend_ops` & `M6b_p1_frontend` (Oleada 3)**: **PLANNED** (disjoint ownership, run in parallel after M5 PASS).
- **`M7_validation_certification` (Oleada 3)**: **PLANNED** (final validation & release readiness report).

## Active Subagents
- None. All 16/16 spawned subagents in gen4 are idle/errored; heartbeat cron (`task-24`) and safety timer (`task-163`) have been cancelled.

## Pending Decisions & Constraints
1. **Critical Git Constraint**: Never touch, checkout, merge, rebase, reset, or rewrite history on `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`).
2. **Quota Alert (`429 RESOURCE_EXHAUSTED`)**: Both `reviewer_m4_1` and `reviewer_m4_2` encountered `RESOURCE_EXHAUSTED (code 429): Individual quota reached ... Resets in ~4h24m` at `23:54:25Z–23:54:40Z` (after completing their `handoff.md` reports). Sentinel/gen5 should be aware in case immediate subagent spawns hit 429.
3. **Host Runtime Absence**: `django`, `node`, and `npm` are not installed on this host; verification relies on `versionamiento.py check`, `tests/test_versionamiento.py`, Python AST, isolated Python simulation harnesses, and Vue SFC/JS balance checks, with live CI/Docker execution documented in `M7`.
4. **Minor Non-Blocking Notes Carried Forward to `M6a_p1_backend_ops` / `M6b_p1_frontend`**:
   - From M1: `.env.example` documenting `POSTGRES_*` & `BACKUP_*`; pre-commit `git rm --cached` commands for `db.sqlite3`/`__pycache__`.
   - From M2: `vistas_experiencias.py:186` stale comment; `FavoritoView.post` int32 upper bound & `.isascii()`; `ExportarDespachoProveedorAPIView` float `paquete_id` & `ExportarManifiestoAgenciaAPIView` date/month validation.
   - From M3: `views.py:2385` (`GestionAnularSalidaAgenciaAPIView`) `estado_pago` pre-filter; `DashboardKPIsView` `TruncMonth` naive date check; `pago.vue` `maxlength` on shipping inputs.
   - From M4 (`reviewer_m4_1` & `reviewer_m4_2`): `vistas_liquidacion.py:321-338` (`SolicitudRetiroSerializer` length caps `numero`/`tipo_cuenta <= 50`, `banco`/`cuenta <= 100` matching `models.py:600-604` + `.isascii()` on wallet `cuenta`); `liquidacion.vue:225` unused `montoParsed`; `detalle-paquete.vue:248-265` `errorCupos` check for `fijo`; `carrito.vue:44-60` `cuposStatus` refresh on `PATCH` rollback.

## Remaining Work (Concrete Next Steps for `orchestrator_remediation_gen5`)
1. Initialize `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen5/` (`DISPATCH.md`, `BRIEFING.md`, `progress.md`, `PROJECT.md`, `GATE_STATUS.md`).
2. **Finish `M4_liquidacion_catalogo_carrito` Iteration 1 Gate**:
   - Spawn `challenger_m4_1` (empirical backend verification for `vistas_liquidacion.py`, `schemas.py`, `serializers.py`, `views.py`, `tests.py`), `challenger_m4_2` (empirical frontend & contract verification across the 9 modified frontend files), and `auditor_m4` (`teamwork_auditor` forensic integrity audit).
   - Collect verdicts in `GATE_STATUS.md` (`reviewer_m4_1` APPROVE + `reviewer_m4_2` APPROVE already recorded) and close `M4_liquidacion_catalogo_carrito` as `PASS` / `DONE` (or loop to Iteration 2 if any Challenger/Auditor finds a defect).
3. **Execute `M5_auth_legal_mocks` (`P0-09`, `P0-10`)**:
   - Email verification + password reset (migration `0022_*` + endpoints + Vue UI + tests), remove `VerificarCredenciales` mock (`views.py:1552-1604`) & `(Simulación)` UI & `dashboard.vue` demo KPI fallback, add real `/terminos` & `/privacidad` pages + `signup.vue` checkbox + `footer.vue` links, configurable RNT (replacing `RNT No. 12345`), unified cancellation policy across backend & frontend (updating `detalle-paquete.vue` & `carrito.vue` 24h copy).
4. **Execute Wave 3 (`M6a_p1_backend_ops` & `M6b_p1_frontend` in parallel, then `M7_validation_certification`)**.

## Key Artifacts
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/ORIGINAL_REQUEST.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen4/PROJECT.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen4/GATE_STATUS.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen4/BRIEFING.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen4/progress.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/worker_m4_backend/handoff.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/worker_m4_frontend/handoff.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/reviewer_m4_1/handoff.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/reviewer_m4_2/handoff.md`
