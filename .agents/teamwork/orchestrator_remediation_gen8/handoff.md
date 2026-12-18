# Soft Handoff — `orchestrator_remediation_gen8` → `orchestrator_remediation_gen9`

## Milestone State
- **Protected Branch (`DO NOT TOUCH`)**: `main` @ `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (`v5.28.1`).
- **Active Working Branch**: `docs/mej-005-pagos`.
- **`M1_infra_secrets` (Oleada 1: `P0-11`, `P0-12`, `P0-03` infra)**: **DONE (`PASS`)** in `.agents/teamwork/orchestrator_remediation_gen2/GATE_STATUS.md`.
- **`M2_data_detalles_venta` (Oleada 1: `P0-08`, `P1-07`)**: **DONE (`PASS`)** in `.agents/teamwork/orchestrator_remediation_gen3/GATE_STATUS.md`.
- **`M3_checkout_wompi_tz` (Oleada 2: `P0-01`..`P0-05`)**: **DONE (`PASS`)** in `.agents/teamwork/orchestrator_remediation_gen4/GATE_STATUS.md`.
- **`M4_liquidacion_catalogo_carrito` (Oleada 2: `P0-06`, `P0-07`)**: **DONE (`PASS`)** in `.agents/teamwork/orchestrator_remediation_gen5/GATE_STATUS.md`.
- **`M5_auth_legal_mocks` (Oleada 2: `P0-09`, `P0-10`)**: **DONE (`PASS`)** in `.agents/teamwork/orchestrator_remediation_gen6/GATE_STATUS.md`.
- **`M6b_p1_frontend` (Oleada 3: Frontend `P1` + carry-forwards)**: **DONE (`PASS`)** in `.agents/teamwork/orchestrator_remediation_gen7/GATE_STATUS.md`.
- **`M6a_p1_backend_ops` (Oleada 3: Backend/Ops/CI/Tests/Docs `P1` + carry-forwards)**: **DONE (`PASS`)** in `.agents/teamwork/orchestrator_remediation_gen8/GATE_STATUS.md`:
  - Iteration 3 Gate passed 5-way: `reviewer_m6a_i3_1` (**APPROVE**), `reviewer_m6a_i3_2` (**APPROVE**), `challenger_m6a_i3_1` (**CONFIRM**), `challenger_m6a_i3_2` (**CONFIRM**), `auditor_m6a_i3` (**CLEAN**).
- **`M7_validation_certification` (Oleada 3: Validación final y certificación)**: **IN_PROGRESS (Iteration 2 Steps a–c + Step d1 DONE, awaiting Step d2 `challenger_m7_i2_2` -> Step e `auditor_m7_i2` -> Step f Gate PASS)**:
  - **Iteration 1**: `worker_m7` created `/home/patrick/Documentos/Proyectos/Amazonia-Viva/documentacion/certificacion-produccion.md`, synced `/home/patrick/Documentos/Proyectos/Amazonia-Viva/documentacion/seguridad-implementada.md` (`lines 32, 104`), and linked `certificacion-produccion.md` in `/home/patrick/Documentos/Proyectos/Amazonia-Viva/README.md` (`line 90`). `reviewer_m7_2` returned **APPROVE**, while `reviewer_m7_1` returned **REQUEST_CHANGES** (Major: omitted `PAYMENT_PROVIDER=wompi` in Section 5.1, out-of-bounds/misaligned `autenticacion/tests.py` line citations; Minor: `VITE_*` build ARGs vs runtime `.env`, `0006–0009` unified DAG wording, `STATIC_LINKS` scope).
  - **Iteration 2**:
    - Step a (`explorer_m7_i2_1`, `explorer_m7_i2_2`, `explorer_m7_i2_3`) **DONE**: verified exact `PAYMENT_PROVIDER=none`/`wompi` state machine, 18-row AST/citation replacement table (`autenticacion/tests.py` `4,177` lines / `22` classes / `194` methods), `STATIC_LINKS` (`115` total / `89` excl. `path:` / `0` unmatched), Compuerta 4 host-shell `$POSTGRES_USER` sourcing caveat, and GFM markdown anchors.
    - Step b (`worker_m7_i2`) **DONE**: applied all fixes exclusively to `documentacion/certificacion-produccion.md` and re-ran all post-edit host checks (`CERT_CITATIONS: checked_numbers=171 issues=0`).
    - Step c (`reviewer_m7_i2_1`, `reviewer_m7_i2_2`) **DONE**: both returned **APPROVE**.
    - Step d (1st Challenger `challenger_m7_i2_1`) **DONE**: returned **CONFIRM** (verified `57` cite tokens / `171` line numbers / `0` OOB, `25` constraints & `12` indexes `0` diff across `models.py` & `0001..0023`, `80/80` AST, `4/4` YAML, `22/22` tests, `5.28.1` versionamiento, `115/0` `STATIC_LINKS`, `0` broken M6/M7 MD links/anchors, and env/activation/rollback state machine).
  - **Remaining for `M7_validation_certification` Iteration 2**:
    1. Step d (2nd Challenger): `challenger_m7_i2_2` (`teamwork_challenger`) — empirically verify AC1–AC9 compliance across Oleadas 1–3, `documentacion/certificacion-produccion.md`, `documentacion/seguridad-implementada.md:32,104`, `README.md:90`, and pre-activation Compuertas 1–4.
    2. Step e (Forensic Auditor, non-skippable): `auditor_m7_i2` (`teamwork_auditor`) — audit `M7_validation_certification` (`I1 + I2`: `worker_m7`, `worker_m7_i2`, `documentacion/certificacion-produccion.md`, `documentacion/seguridad-implementada.md`, `README.md`, honest host runtime absence disclosure, `main` untouched).
    3. Step f (Gate): Record `M7_validation_certification` Gate **PASS** in `GATE_STATUS.md`, mark `M7_validation_certification` = `DONE` in `PROJECT.md`, cancel all timers, write final Hard Handoff, and report final project completion to Sentinel (`bd7a7998-696a-4888-91a6-1cc13197833d`).

## Active Subagents
- None. All `16/16` spawned subagents in Gen 8 are idle/completed; heartbeat cron (`7594137b-3df0-40ab-96aa-751992e2bddc/task-164`) has been killed (`manage_task(Action="kill")`), and no safety timers remain active.

## Pending Decisions & Constraints
1. **Critical Git Constraint**: Never touch, checkout, merge, rebase, reset, or rewrite history on `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`). All changes stay on `docs/mej-005-pagos`.
2. **Host Runtime & Read-Only `.git` Constraints**:
   - `django`, `node`, `npm`, `docker`, `psql`, and `nginx` are not installed on this container (`PIL` and `PyYAML` are installed). Local checks cover `scripts/versionamiento.py check` (`5.28.1`), `tests/test_versionamiento.py` (`22/22 OK`), Python AST (`80/80`), `yaml.safe_load` (`4/4`), Vue SFC/imports/`STATIC_LINKS` (`67`/`25`/`115`), migration/model parity (`24` migrations, `25` constraints, `12` indexes), and citation bounds (`171` nums, `0` OOB).
   - `.git` is mounted read-only in this sandbox, so the exact `19` legacy `.git/index` entries remain pending host-side `git rm --cached` + `git add -u` (`Compuerta 1`).
3. **Production Activation Safeguards**: `CHECKOUT_MODE=disabled`, `ALLOW_WITHDRAWALS=false`, and `PAYMENT_PROVIDER=none` remain enforced by default until Compuertas 1–4 pass.

## Remaining Work (Concrete Next Steps for `orchestrator_remediation_gen9`)
1. Initialize `.agents/teamwork/orchestrator_remediation_gen9/` (`DISPATCH.md`, `BRIEFING.md`, `progress.md`, `PROJECT.md`, `GATE_STATUS.md`).
2. Dispatch `challenger_m7_i2_2` (`M7` Iteration 2 Step d2) -> wait for **CONFIRM**.
3. Dispatch `auditor_m7_i2` (`M7` Iteration 2 Step e, non-skippable) -> wait for **CLEAN**.
4. Record `M7_validation_certification` Gate **PASS** in `GATE_STATUS.md` and `DONE` in `PROJECT.md`.
5. Cancel all timers, write final Hard `handoff.md`, and send final comprehensive completion report to Sentinel (`bd7a7998-696a-4888-91a6-1cc13197833d`).

## Key Artifacts
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/ORIGINAL_REQUEST.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen8/PROJECT.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen8/GATE_STATUS.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen8/BRIEFING.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen8/progress.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/auditor_m6a_i3/handoff.md` (`M6a` Gate **PASS**)
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/worker_m7_i2/handoff.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/reviewer_m7_i2_1/handoff.md` (`APPROVE`)
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/reviewer_m7_i2_2/handoff.md` (`APPROVE`)
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/challenger_m7_i2_1/handoff.md` (`CONFIRM`)
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/documentacion/certificacion-produccion.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/documentacion/seguridad-implementada.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/README.md`
