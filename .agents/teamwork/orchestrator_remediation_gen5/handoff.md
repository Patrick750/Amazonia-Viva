# Soft Handoff — `orchestrator_remediation_gen5` → `orchestrator_remediation_gen6`

## Milestone State
- **Protected Branch (`DO NOT TOUCH`)**: `main` @ `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (`v5.28.1`).
- **Active Working Branch**: `docs/mej-005-pagos`.
- **`M1_infra_secrets` (Oleada 1: `P0-11`, `P0-12`, `P0-03` infra)**: **DONE (`PASS`)** in `.agents/teamwork/orchestrator_remediation_gen2/GATE_STATUS.md`.
- **`M2_data_detalles_venta` (Oleada 1: `P0-08`, `P1-07`)**: **DONE (`PASS`)** in `.agents/teamwork/orchestrator_remediation_gen3/GATE_STATUS.md`.
- **`M3_checkout_wompi_tz` (Oleada 2: `P0-01`..`P0-05`)**: **DONE (`PASS`)** in `.agents/teamwork/orchestrator_remediation_gen4/GATE_STATUS.md`.
- **`M4_liquidacion_catalogo_carrito` (Oleada 2: `P0-06`, `P0-07`)**: **DONE (`PASS`)** in `.agents/teamwork/orchestrator_remediation_gen5/GATE_STATUS.md`:
  - 5-way Gate passed: `reviewer_m4_1` (**APPROVE**), `reviewer_m4_2` (**APPROVE**), `challenger_m4_1` (**CONFIRM**), `challenger_m4_2` (**CONFIRM**), `auditor_m4` (**CLEAN**).
- **`M5_auth_legal_mocks` (Oleada 2: `P0-09`, `P0-10`)**: **IN_PROGRESS (Iteration 1 FAIL; Iteration 2 Steps a–b DONE; Steps c–f pending in Gen 6)**:
  - Iteration 1 implemented all `P0-09` & `P0-10` backend (`amazoniaviva/settings.py`, `.env.example`, `autenticacion/models.py`, `autenticacion/migrations/0022_usuario_verificacion_terminos_docs.py`, `autenticacion/admin.py`, `autenticacion/auth_emails.py`, `autenticacion/throttles.py`, `autenticacion/operaciones_pedidos.py`, `autenticacion/serializers.py`, `autenticacion/views.py`, `autenticacion/urls.py`, `autenticacion/tests.py`, deleted `autenticacion/fixtures/datos_gobierno.json`) and 26 frontend files (`frontend_project/src/**`).
  - Iteration 1 Reviewers (`reviewer_m5_1`, `reviewer_m5_2`) returned `REQUEST_CHANGES` (`GATE_STATUS.md`).
  - Iteration 2 Step a (`explorer_m5_i2_1..3`) & Step b (`worker_m5_i2`) **DONE**:
    - `autenticacion/serializers.py:153-163` (`EmailNotVerifiedError.__init__` preserves raw `bool` `False` on `self.detail` instead of DRF `ErrorDetail('False')`).
    - `autenticacion/throttles.py:18` (`isinstance(request.data, dict)` guard in `CredentialsThrottle.allow_request`).
    - `autenticacion/tests.py:2818-2819, 3052, 3109-3112, 3200, 3213, 3225, 3327` (`assertIs(..., False)` + `blocked.json()`, `prods_*.data` list indexing, `IntentosCredenciales` resets, non-dict JSON throttle test).
    - `frontend_project/src/components/perfil/GestionReservas.vue:391-404, 424-437, 783-792` (guarded `monto_reembolso !== null && monto_reembolso !== undefined` with `'Por conciliar'`/`'Según política'` instead of `COP 0`, `'REEMBOLSO SEGÚN POLÍTICA'` label, optimistic `unshift` `estado`/`cancelado_por`/`porcentaje_reembolso`).
    - `frontend_project/src/views/signup.vue:284-320` (`429` handling, inline field error population, `detail`/`username`/`numero_identidad`/`numero_telefonico`/`non_field_errors` surfacing).
  - Remaining for M5 Iteration 2 Gate in Gen 6:
    - Step c: Spawn 2 Reviewers (`reviewer_m5_i2_1` Backend, `reviewer_m5_i2_2` Frontend & Contract Parity).
    - Step d: Spawn 2 Challengers (`challenger_m5_i2_1` empirical Backend, `challenger_m5_i2_2` empirical Frontend).
    - Step e: Spawn 1 Forensic Auditor (`auditor_m5_i2`, non-skippable).
    - Step f: Evaluate 5-way Gate in `GATE_STATUS.md` and mark `M5_auth_legal_mocks` = `DONE` in `PROJECT.md`.
- **`M6a_p1_backend_ops` & `M6b_p1_frontend` (Oleada 3)**: **PLANNED** (disjoint ownership per `PROJECT.md`, run in parallel after M5 PASS).
- **`M7_validation_certification` (Oleada 3)**: **PLANNED** (final validation & release readiness certification report).

## Active Subagents
- None. All 16/16 spawned subagents in gen5 are idle/errored; heartbeat cron (`task-281`) cancelled and safety timer (`task-282`) done.

## Pending Decisions & Constraints
1. **Critical Git Constraint**: Never touch, checkout, merge, rebase, reset, or rewrite history on `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`).
2. **Host Runtime Absence**: `django`, `node`, and `npm` are not installed on this host; verification relies on `versionamiento.py check`, `tests/test_versionamiento.py`, Python AST, isolated Python simulation harnesses, and Vue SFC/HTML balance checks, with live CI/Docker execution documented in `M7`.
3. **Non-Blocking Minor Notes Carried Forward to `M6a_p1_backend_ops` / `M6b_p1_frontend`**:
   - From M1: `.env.example` documenting `POSTGRES_*` & `BACKUP_*`; pre-commit `git rm --cached` commands for `db.sqlite3`/`__pycache__`.
   - From M2: `vistas_experiencias.py:186` stale comment; `FavoritoView.post` int32 upper bound & `.isascii()`; `ExportarDespachoProveedorAPIView` float `paquete_id` & `ExportarManifiestoAgenciaAPIView` date/month validation.
   - From M3: `views.py:2385` (`GestionAnularSalidaAgenciaAPIView`) `estado_pago` pre-filter; `DashboardKPIsView` `TruncMonth` naive date check; `pago.vue` `maxlength` on shipping inputs.
   - From M4: `vistas_liquidacion.py:321-338` (`SolicitudRetiroSerializer` length caps `numero`/`tipo_cuenta <= 50`, `banco`/`cuenta <= 100` + `.isascii()` on wallet `cuenta`); `liquidacion.vue:225` unused `montoParsed`; `detalle-paquete.vue:248-265` `errorCupos` check for `fijo`; `carrito.vue:44-60` `cuposStatus` refresh on `PATCH` rollback.
   - From M5 (`explorer_m5_i2_1` & `reviewer_m5_2`): `autenticacion/views.py:126` (`VerificarEmail.post`) guard `isinstance(request.data, dict)` on `request.data.get('email')` (M6a); `VistaPerfilPublico.vue:62-67` paginated `CatalogoTours` already scheduled in `M6b`.

## Remaining Work (Concrete Next Steps for `orchestrator_remediation_gen6`)
1. Initialize `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen6/` (`DISPATCH.md`, `BRIEFING.md`, `progress.md`, `PROJECT.md`, `GATE_STATUS.md`).
2. **Finish `M5_auth_legal_mocks` Iteration 2 Gate**:
   - Dispatch `reviewer_m5_i2_1`, `reviewer_m5_i2_2` -> `challenger_m5_i2_1`, `challenger_m5_i2_2` -> `auditor_m5_i2`.
   - Evaluate 5-way Gate in `GATE_STATUS.md` and mark `M5_auth_legal_mocks` = `DONE` in `PROJECT.md`.
3. **Execute Wave 3 (`M6a_p1_backend_ops` & `M6b_p1_frontend` in parallel per disjoint ownership in `PROJECT.md`, then `M7_validation_certification`)**.

## Key Artifacts
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/ORIGINAL_REQUEST.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen5/PROJECT.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen5/GATE_STATUS.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen5/BRIEFING.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen5/progress.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/worker_m5_backend_r2/handoff.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/worker_m5_frontend_r2/handoff.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/reviewer_m5_1/handoff.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/reviewer_m5_2/handoff.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/worker_m5_i2/handoff.md`
