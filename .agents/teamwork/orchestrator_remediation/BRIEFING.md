# BRIEFING — 2026-11-20T23:05:12Z

## Mission
Implementar la hoja de ruta en 3 oleadas (Oleada 1: Infra/Secretos/Datos, Oleada 2: Flujos de Negocio/Pagos/Legal, Oleada 3: Remediación P1 y Certificación) sobre la rama de trabajo actual de Amazonia Viva (`v5.28.1`) sin modificar la referencia de la rama `main`.

## 🔒 My Identity
- Archetype: `teamwork_orchestrator`
- Roles: orchestrator, user_liaison, human_reporter, successor
- Working directory: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation`
- Original parent: Sentinel (`bd7a7998-696a-4888-91a6-1cc13197833d`)
- Original parent conversation ID: `bd7a7998-696a-4888-91a6-1cc13197833d`

## 🔒 My Workflow
- **Pattern**: Project Pattern — Direct (iteration loop) across serialized/disjoint milestones (`M1` -> `M2` -> `M3` -> `M4` -> `M5` -> `M6a`/`M6b` -> `M7`)
- **Scope document**: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation/PROJECT.md`
1. **Decompose**: Por frontera de módulo y archivo para evitar conflictos de escritura y mantener linearidad de migraciones Django (`M1` -> `M2` -> `M3` -> `M4` -> `M5` -> `M6a`/`M6b` -> `M7`).
2. **Dispatch & Execute**: Direct (iteration loop) per milestone: 3 Explorers -> 1 Worker -> 2 Reviewers -> 2 Challengers -> 1 Forensic Auditor -> Gate (`GATE_STATUS.md`).
3. **On failure**: Retry -> Replace -> Skip (non-critical only; Auditor NEVER skipped) -> Redistribute -> Redesign.
4. **Succession**: Self-succeed at 16 spawns (`handoff.md` + update `BRIEFING.md` + kill timers + spawn successor via `self` if supported).
- **Work items**:
  0. Survey baseline git/runtime state [done]
  1. M1_infra_secrets (Oleada 1: P0-11, P0-12, P0-03 infra) [in-progress]
  2. M2_data_detalles_venta (Oleada 1: P0-08, P1-07) [pending]
  3. M3_checkout_wompi_tz (Oleada 2: P0-01, P0-02, P0-03 queries, P0-04, P0-05) [pending]
  4. M4_liquidacion_catalogo_carrito (Oleada 2: P0-06, P0-07) [pending]
  5. M5_auth_legal_mocks (Oleada 2: P0-09, P0-10) [pending]
  6. M6a_p1_backend_ops (Oleada 3: P1-02 backend, P1-03..P1-06, P1-08, P1-09) [pending]
  7. M6b_p1_frontend (Oleada 3: P1-01, P1-02 frontend, P1-10) [pending]
  8. M7_validation_certification (Oleada 3: Validación final y certificación) [pending]
- **Current phase**: 2 (Executing M1_infra_secrets Iteration 1)
- **Current focus**: M1_infra_secrets — Steps c, d, e (2 Reviewers, 2 Challengers, 1 Forensic Auditor)

## 🔒 Key Constraints
- CRITICAL GIT CONSTRAINT: Never touch, checkout, merge, rebase, reset, or rewrite history on `main`. All changes on current working branch only.
- Dispatch-only: never edit source code or run build/test commands directly.
- Never reuse a subagent after it has delivered its handoff — always spawn fresh.
- Always pass `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/ORIGINAL_REQUEST.md` to every subagent.
- Forensic Auditor (`teamwork_auditor`) is a non-skippable hard binary veto.
- Integrity mode: development.

## Current Parent
- Conversation ID: `bd7a7998-696a-4888-91a6-1cc13197833d`
- Updated: 2026-11-20T23:05:12Z

## Key Decisions Made
- Decomposed 3 waves into 8 sequential/disjoint milestones (`M1`..`M7`) delegated to sub-orchestrators to guarantee linear Django migrations (`0020+`) and disjoint file ownership.

## Team Roster
| Agent | Type | Work Item | Status | Conv ID |
|---|---|---|---|---|
| explorer_baseline_remediation | teamwork_explorer | Baseline git/runtime survey | completed | 3c3aefbb-469a-4f12-b861-dd963f553dff |
| explorer_m1_git_secrets | teamwork_explorer | M1 Step a: Git & secrets | completed | 707a52d8-d1a7-4f4a-ac52-f6c9305819c0 |
| explorer_m1_settings_docker | teamwork_explorer | M1 Step a: STORAGES & Dockerfile | completed | c7c941c9-345f-4ca4-a5c4-ebeff59834a0 |
| explorer_m1_compose_cron | teamwork_explorer | M1 Step a: Compose, pg_dump, cron | completed | e752f009-871d-4ab7-bca0-4e7e62bb9081 |
| worker_m1_infra | teamwork_worker | M1 Step b: Implement P0-11/P0-12/P0-03 infra | completed | 65e2fd7c-d797-490d-b95f-566652581cba |
| worker_m1_cleanup | teamwork_worker | M1 Step b2: Remove obsolete working-tree files | completed | f74b12f0-75bd-4ca9-88d3-b5673ed65da3 |
| reviewer_m1_1 | teamwork_reviewer | M1 Step c: Review Settings/Dockerfile/Git | completed | fa8ef304-7ca3-4889-a175-ce029917e71e |
| reviewer_m1_2 | teamwork_reviewer | M1 Step c: Review Compose/Backup/Cron/Docs | errored (DNS) | 1620de2c-ebcd-411c-b91e-771a84be270d |
| challenger_m1_1 | teamwork_challenger | M1 Step d: Empirical Infra/Compose/Git check | errored (DNS) | 5cf14988-92f7-4d2b-a418-275ae49d8d4b |
| challenger_m1_2 | teamwork_challenger | M1 Step d: Empirical Python AST/Tests check | completed | eaa64f39-5bc1-43e4-81b5-65eb7dcf9ae2 |
| auditor_m1 | teamwork_auditor | M1 Step e: Forensic Integrity Audit | completed | 366cb5c3-c52c-4413-8181-68684ce92fa6 |
| reviewer_m1_2_r2 | teamwork_reviewer | M1 Step c: Review Compose/Backup/Cron/Docs (replacement) | in-progress | 8a1aedaf-286e-46f4-8a54-1d2b1dc0da2b |
| challenger_m1_1_r2 | teamwork_challenger | M1 Step d: Empirical Infra/Compose/Git check (replacement) | completed | 2b9d3d60-12a2-47fd-a9e3-19dcebb98f3f |

## Succession Status
- Succession required: no
- Spawn count: 13 / 16
- Pending subagents: 8a1aedaf-286e-46f4-8a54-1d2b1dc0da2b
- Predecessor: none
- Successor: not yet spawned

## Active Timers
- Heartbeat cron: 308a5c8f-25c8-4389-b0ed-b3354831c667/task-22
- Safety timer: active (600s batch)

## Artifact Index
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/ORIGINAL_REQUEST.md` — Authoritative user request
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_gen2/INFORME_DIAGNOSTICO.md` — Diagnostic report
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/reviewer_verdict_gen2/review_verdict_report.md` — Adversarial review report
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation/progress.md` — Liveness & progress log
