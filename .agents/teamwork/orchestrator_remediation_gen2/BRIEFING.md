# BRIEFING — 2026-11-21T23:01:00Z

## Mission
Implementar la hoja de ruta en 3 oleadas (Oleada 1: Infra/Secretos/Datos, Oleada 2: Flujos de Negocio/Pagos/Legal, Oleada 3: Remediación P1 y Certificación) sobre la rama de trabajo actual de Amazonia Viva (`v5.28.1`, `docs/mej-005-pagos`) sin modificar la referencia de la rama `main`.

## 🔒 My Identity
- Archetype: `teamwork_orchestrator`
- Roles: orchestrator, user_liaison, human_reporter, successor
- Working directory: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen2`
- Original parent: Sentinel (`bd7a7998-696a-4888-91a6-1cc13197833d`)
- Original parent conversation ID: `bd7a7998-696a-4888-91a6-1cc13197833d`

## 🔒 My Workflow
- **Pattern**: Project Pattern — Direct (iteration loop) across serialized/disjoint milestones (`M1` done -> `M2` -> `M3` -> `M4` -> `M5` -> `M6a`/`M6b` -> `M7`), with succession at 16 spawns.
- **Scope document**: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen2/PROJECT.md`
1. **Decompose**: Milestone decomposition per module boundary & linear Django migrations (`0020+`) inherited from `orchestrator_remediation/PROJECT.md`.
2. **Dispatch & Execute**: Direct (iteration loop) per milestone: 3 Explorers -> 1 Worker -> 2 Reviewers -> 2 Challengers -> 1 Forensic Auditor -> Gate (`GATE_STATUS.md`).
3. **On failure**: Retry -> Replace -> Skip (non-critical only; Auditor NEVER skipped) -> Redistribute -> Redesign.
4. **Succession**: Self-succeed at 16 spawns (`handoff.md` + update `BRIEFING.md` + kill timers + spawn successor).
- **Work items**:
  0. Survey baseline git/runtime state [done]
  1. M1_infra_secrets (Oleada 1: P0-11, P0-12, P0-03 infra) [done]
  2. M2_data_detalles_venta (Oleada 1: P0-08, P1-07) [in-progress]
  3. M3_checkout_wompi_tz (Oleada 2: P0-01, P0-02, P0-03 queries, P0-04, P0-05) [pending]
  4. M4_liquidacion_catalogo_carrito (Oleada 2: P0-06, P0-07) [pending]
  5. M5_auth_legal_mocks (Oleada 2: P0-09, P0-10) [pending]
  6. M6a_p1_backend_ops (Oleada 3: P1-02 backend, P1-03..P1-06, P1-08, P1-09) [pending]
  7. M6b_p1_frontend (Oleada 3: P1-01, P1-02 frontend, P1-10) [pending]
  8. M7_validation_certification (Oleada 3: Validación final y certificación) [pending]
- **Current phase**: 2 (Executing M2_data_detalles_venta Iteration 1, Steps c/d/e: 2 Reviewers, 2 Challengers, 1 Forensic Auditor)
- **Current focus**: M2_data_detalles_venta

## 🔒 Key Constraints
- CRITICAL GIT CONSTRAINT: Never touch, checkout, merge, rebase, reset, or rewrite history on `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`). All changes on `docs/mej-005-pagos` only.
- Dispatch-only: never edit source code or run build/test commands directly.
- Never reuse a subagent after it has delivered its handoff — always spawn fresh.
- Always pass `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/ORIGINAL_REQUEST.md` to every subagent.
- Forensic Auditor (`teamwork_auditor`) is a non-skippable hard binary veto.
- Integrity mode: development.

## Current Parent
- Conversation ID: `bd7a7998-696a-4888-91a6-1cc13197833d`
- Updated: 2026-11-21T23:01:00Z

## Key Decisions Made
- Evaluated M1 gate (`PASS`).
- Both M2 workers (`worker_m2_schema_settings`, `worker_m2_callers_reports`) completed.
- Initial 5 M2 verification agents errored on 22:56:52Z DNS outage; replaced all 5 (`_r2`) immediately.

## Team Roster
| Agent | Type | Work Item | Status | Conv ID |
|---|---|---|---|---|
| `explorer_m2_models` | `teamwork_explorer` | M2 Step a: Models, constraints, `on_delete`, `0020` migration | completed | `8fe60a6d-dee3-4483-b16e-b5507fedc5d5` |
| `explorer_m2_callers` | `teamwork_explorer` | M2 Step a: `Detalles_Venta` callers & `ExportarDespachoProveedorAPIView` | completed | `a75354bb-01e5-484e-bb8e-54c6caef246e` |
| `explorer_m2_db_tests` | `teamwork_explorer` | M2 Step a: `DATABASES` pooling/timeouts & `tests.py` | completed | `721d3122-7766-49db-b459-040e544cca42` |
| `worker_m2_data` | `teamwork_worker` | M2 Step b: Implement `P0-08` & `P1-07` | errored (DNS) | `80dc533a-478e-485c-be42-efacc5922ba6` |
| `worker_m2_data_r2` | `teamwork_worker` | M2 Step b: Implement `P0-08` & `P1-07` (replacement) | errored (DNS) | `63640ac4-6d68-484e-83c1-614bf3995989` |
| `worker_m2_schema_settings` | `teamwork_worker` | M2 Step b Part A: `models.py`, `0020`, `settings.py`, `tests.py` | completed | `60b51c57-b694-4678-b003-8db09f099da2` |
| `worker_m2_callers_reports` | `teamwork_worker` | M2 Step b Part B: Callers & `vistas_reportes.py` | completed | `8039cee2-e0b7-48ca-8175-eb07645efdbd` |
| `reviewer_m2_1` | `teamwork_reviewer` | M2 Step c: Review schema/0020/settings/tests | errored (DNS) | `792f9e00-8893-43aa-9613-a2bf8c367f38` |
| `reviewer_m2_2` | `teamwork_reviewer` | M2 Step c: Review callers/reports | errored (DNS) | `5b8aad30-b858-4b59-a51e-a4bd4d326160` |
| `challenger_m2_1` | `teamwork_challenger` | M2 Step d: Empirical schema/migration/DB | errored (DNS) | `b8340378-1347-4d8f-b03c-60937d62efec` |
| `challenger_m2_2` | `teamwork_challenger` | M2 Step d: Empirical callers/reports/XML | errored (DNS) | `f644dd00-520a-44a9-94ea-46a16a859389` |
| `auditor_m2` | `teamwork_auditor` | M2 Step e: Forensic audit | errored (DNS) | `c144c029-af9f-402c-b09f-65c1f2954c07` |
| `reviewer_m2_1_r2` | `teamwork_reviewer` | M2 Step c: Review schema/0020/settings/tests (R2) | in-progress | `08a36288-6ea2-453a-b5b4-06a54707c5af` |
| `reviewer_m2_2_r2` | `teamwork_reviewer` | M2 Step c: Review callers/reports (R2) | in-progress | `6ead54c4-8783-47bd-978d-903b2ca83700` |
| `challenger_m2_1_r2` | `teamwork_challenger` | M2 Step d: Empirical schema/migration/DB (R2) | in-progress | `1c7221d5-e350-4678-a3a1-1ffb40069a2b` |
| `challenger_m2_2_r2` | `teamwork_challenger` | M2 Step d: Empirical callers/reports/XML (R2) | in-progress | `028f545e-bef2-46b3-a6ce-029649a8f8e2` |
| `auditor_m2_r2` | `teamwork_auditor` | M2 Step e: Forensic audit (R2) | in-progress | `569e473e-2331-4600-aabd-5e1e4daae243` |

## Succession Status
- Succession required: yes (once pending M2 verification subagents complete & M2 gate is recorded)
- Spawn count: 17 / 16
- Pending subagents: `08a36288-6ea2-453a-b5b4-06a54707c5af`, `6ead54c4-8783-47bd-978d-903b2ca83700`, `1c7221d5-e350-4678-a3a1-1ffb40069a2b`, `028f545e-bef2-46b3-a6ce-029649a8f8e2`, `569e473e-2331-4600-aabd-5e1e4daae243`
- Predecessor: `orchestrator_remediation`
- Successor: not yet spawned

## Active Timers
- Heartbeat cron: `38cc2f6a-fd61-4a9e-a073-3e60cf1511a0/task-32` (`*/10 * * * *`)
- Safety timer: 600s active

## Artifact Index
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/ORIGINAL_REQUEST.md` — Authoritative user request
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen2/PROJECT.md` — Living project scope & milestone status
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen2/GATE_STATUS.md` — Gate verdicts across milestones
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen2/progress.md` — Liveness & progress log
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/worker_m2_schema_settings/handoff.md` — M2 Part A implementation handoff
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/worker_m2_callers_reports/handoff.md` — M2 Part B implementation handoff
