# Soft Handoff — `orchestrator_remediation_gen7` → `orchestrator_remediation_gen8`

## Milestone State
- **Protected Branch (`DO NOT TOUCH`)**: `main` @ `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (`v5.28.1`).
- **Active Working Branch**: `docs/mej-005-pagos`.
- **`M1_infra_secrets` (Oleada 1: `P0-11`, `P0-12`, `P0-03` infra)**: **DONE (`PASS`)** in `.agents/teamwork/orchestrator_remediation_gen2/GATE_STATUS.md`.
- **`M2_data_detalles_venta` (Oleada 1: `P0-08`, `P1-07`)**: **DONE (`PASS`)** in `.agents/teamwork/orchestrator_remediation_gen3/GATE_STATUS.md`.
- **`M3_checkout_wompi_tz` (Oleada 2: `P0-01`..`P0-05`)**: **DONE (`PASS`)** in `.agents/teamwork/orchestrator_remediation_gen4/GATE_STATUS.md`.
- **`M4_liquidacion_catalogo_carrito` (Oleada 2: `P0-06`, `P0-07`)**: **DONE (`PASS`)** in `.agents/teamwork/orchestrator_remediation_gen5/GATE_STATUS.md`.
- **`M5_auth_legal_mocks` (Oleada 2: `P0-09`, `P0-10`)**: **DONE (`PASS`)** in `.agents/teamwork/orchestrator_remediation_gen6/GATE_STATUS.md`.
- **`M6b_p1_frontend` (Oleada 3: Frontend `P1` + M3–M5 carry-forwards)**: **DONE (`PASS`)** in `.agents/teamwork/orchestrator_remediation_gen7/GATE_STATUS.md`:
  - 5-way Gate passed: `reviewer_m6b_1` (**APPROVE**), `reviewer_m6b_2` (**APPROVE**), `challenger_m6b_1` (**CONFIRM**), `challenger_m6b_2` (**CONFIRM**), `auditor_m6b` (**CLEAN**).
- **`M6a_p1_backend_ops` (Oleada 3: Backend/Ops/CI/Tests/Docs `P1` + M1–M5 carry-forwards)**: **IN_PROGRESS (Iteration 3 Steps a–c DONE, awaiting Steps d–f)**:
  - **Iteration 2**: `worker_m6a_i2` fixed all 3 Iteration 1 findings (`DetalleFeedbackHardeningTests` `UniqueConstraint`, `DeploySecuritySettingsTests` `SECRET_KEY` `W009`, `CredentialsThrottle` leftmost XFF), added `request.data` dict/scalar/`getlist` guards (`NewPack`, `UpdatePack`, `ProcesarPagoView`, `procesar_compra`, `ProductosAPIView`, `ProductoDetalleAPIView`), `CargaMasivaProductosAPIView.get` `wb.close()`, int32 `> 2147483647` bounds, corrupted `.xlsx` XML -> `400`, `frontend_project/Dockerfile:40` `sed` ordering, and `documentacion/despliegue-y-operacion.md` notes. `reviewer_m6a_i2_1` and `reviewer_m6a_i2_2` both returned **REQUEST_CHANGES** on a single remaining Critical defect: `autenticacion/tests.py:4009-4010` (`REMOTE_ADDR='203.0.113.5'` has `ipaddress.is_private == True` in Python 3.12+/3.14).
  - **Iteration 3**:
    - Step a (`explorer_m6a_i3_1..3`) **DONE**: confirmed `autenticacion/tests.py:4009-4010` was the sole remaining deterministic failure across all 194 test methods and confirmed 0 AST/import/circular/migration diffs across `0001..0023` & `models.py`.
    - Step b (`worker_m6a_i3`) **DONE**: updated `autenticacion/throttles.py` (`_TRUSTED_PROXY_NETWORKS` explicit RFC 1918/loopback/link-local/ULA CIDRs + `_is_trusted_proxy_ip(remote_ip)`) and `autenticacion/tests.py:4009-4015` (`'8.8.8.8'`, `'::ffff:8.8.8.8'`, `'203.0.113.5'` non-trusted assertions).
    - Step c (`reviewer_m6a_i3_1`, `reviewer_m6a_i3_2`) **DONE**: both issued **APPROVE** (`reviewer_m6a_i3_1/handoff.md`, `reviewer_m6a_i3_2/handoff.md`).
  - **Remaining for `M6a_p1_backend_ops` Iteration 3**: Step d (`challenger_m6a_i3_1`, `challenger_m6a_i3_2`) -> Step e (`auditor_m6a_i3`) -> Step f (Gate `PASS` in `GATE_STATUS.md`, mark `M6a` = `DONE`).
- **`M7_validation_certification` (Oleada 3)**: **PLANNED** (executes immediately after `M6a_p1_backend_ops` Gate PASS).

## Active Subagents
- None. All 16/16 spawned subagents in Gen 7 are idle/completed; heartbeat cron (`11ae8c99-d735-49da-9ef3-9917475855e1/task-27`) has been killed and all safety timers are consumed/cleared.

## Pending Decisions & Constraints
1. **Critical Git Constraint**: Never touch, checkout, merge, rebase, reset, or rewrite history on `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`). All changes stay on `docs/mej-005-pagos`.
2. **Host Runtime & Read-Only `.git` Constraints**:
   - `django`, `rest_framework`, `openpyxl`, `node`, `npm`, and `docker` are not installed on this container (`PIL` and `PyYAML` are installed). Local checks cover `scripts/versionamiento.py check` (`5.28.1`), `tests/test_versionamiento.py` (`22/22 OK`), Python AST (`80` files), `yaml.safe_load` (`deploy.yml`, `docker-compose.yml`), Vue SFC/HTML/JS/import checks, and standalone AST-extracted Python harnesses.
   - `.git` is mounted read-only in this sandbox, so the pre-existing `.git/index` entries (`db.sqlite3`, `amazoniaviva/__pycache__/*.pyc`, deleted test scripts, `scratch/`) require running `git rm --cached ... && git add -u` on the host before committing/pushing (documented in `documentacion/despliegue-y-operacion.md:13-22`).
3. **Minor Non-Blocking Note**: `reviewer_m6a_i3_1` and `reviewer_m6a_i3_2` noted `documentacion/seguridad-implementada.md:32` mentions `"privado o loopback"` while `throttles.py` now uses explicit proxy CIDRs (`_TRUSTED_PROXY_NETWORKS`) — optional prose alignment in `M7` if desired, non-blocking.

## Remaining Work (Concrete Next Steps for `orchestrator_remediation_gen8`)
1. Initialize `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen8/` (`DISPATCH.md`, `BRIEFING.md`, `progress.md`, `PROJECT.md`, `GATE_STATUS.md`).
2. **Complete `M6a_p1_backend_ops` Iteration 3 (Steps d–f)**:
   - Step d: Spawn 2 Challengers (`challenger_m6a_i3_1`, `challenger_m6a_i3_2`) to empirically verify `autenticacion/throttles.py`, `autenticacion/tests.py`, and full `M6a` backend/ops/CI/migration invariants.
   - Step e: Spawn 1 Forensic Auditor (`auditor_m6a_i3`) to audit `M6a_p1_backend_ops` (`I1 + I2 + I3`).
   - Step f: Record Gate **PASS** in `GATE_STATUS.md` and mark `M6a_p1_backend_ops` = `DONE` in `PROJECT.md`.
3. **Execute `M7_validation_certification`** (full Project Pattern cycle or verification/certification pass once `M6a` & `M6b` are both `DONE`):
   - Run all locally runnable validations (`git rev-parse main` == `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`, `git branch --show-current`, `python3 scripts/versionamiento.py check`, `python3 -m unittest discover -s tests -v`, Python AST parse, `yaml.safe_load`, Vue SFC/HTML/import checks, migration/model parity, `git status` / `.git/index` inventory).
   - Verify AC1–AC9 item by item with exact file/line evidence.
   - Produce the final launch-readiness certification report (e.g., `documentacion/certificacion-produccion.md` or `CERTIFICACION_PRODUCCION.md` + `M7` gate artifacts) documenting exact commands and pass/fail gates for:
     1. Host `git rm --cached` pre-commit/push hygiene,
     2. CI/staging execution (`python manage.py check`, `makemigrations --check --dry-run`, `DEBUG=false manage.py check --deploy --tag security --fail-level WARNING`, `python manage.py test autenticacion --noinput`, `npm ci && npm run build`, `docker build` + `nginx -t`),
     3. Mandatory 5-scenario Wompi Sandbox E2E verification, and
     4. `pg_dump` / isolated `pg_restore` backup & restore drill before enabling `CHECKOUT_MODE=pending` and `ALLOW_WITHDRAWALS=true`.
   - Report final completion to Sentinel (`bd7a7998-696a-4888-91a6-1cc13197833d`).

## Key Artifacts
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/ORIGINAL_REQUEST.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen7/PROJECT.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen7/GATE_STATUS.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen7/BRIEFING.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen7/progress.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/auditor_m6b/handoff.md` (`M6b` Gate **PASS**)
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/worker_m6a_i2/handoff.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/worker_m6a_i3/handoff.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/reviewer_m6a_i3_1/handoff.md` (`APPROVE`)
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/reviewer_m6a_i3_2/handoff.md` (`APPROVE`)
