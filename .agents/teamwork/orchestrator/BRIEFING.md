# BRIEFING — 2026-11-20T19:35:00Z

## Mission
Realizar una inspección diagnóstica integral (estrictamente de solo lectura sobre el repositorio) de Amazonia-Viva para evaluar su preparación para producción general con clientes reales, ejecutando todas las pruebas y compilaciones locales disponibles y emitiendo un informe con rúbrica por área, evidencia verificable, severidad y veredicto.

## 🔒 My Identity
- Archetype: teamwork_orchestrator
- Roles: orchestrator, user_liaison, human_reporter, successor
- Working directory: /home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator/
- Original parent: Sentinel
- Original parent conversation ID: 29af81de-faf5-4328-ae04-6b6767d4c5df

## 🔒 My Workflow
- **Pattern**: Diagnostic Assessment (Read-Only Multi-Agent Inspection + Empirical Execution + Review & Audit)
- **Scope document**: /home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/ORIGINAL_REQUEST.md
1. **Decompose**: Split diagnostic inspection into parallel domain tracks (Backend/Data, Frontend/User Flows, Security/Deploy/Docs, Empirical Build/Test Execution), followed by independent Reviewer synthesis/challenge and Forensic Audit of evidence and repo cleanliness.
2. **Dispatch & Execute**: Dispatch Explorers + Challenger in parallel → Synthesize → Dispatch Reviewer + Auditor → Produce final diagnostic report in `.agents/teamwork/orchestrator/DIAGNOSTIC_REPORT.md` and handoff.
3. **On failure**: Retry → Replace → Redistribute → Degrade (Auditor non-skippable).
4. **Succession**: Threshold 16 spawns.
- **Work items**:
  1. Survey & deep inspection: Backend, Data & Migrations (`explorer_backend_data`) [pending]
  2. Survey & deep inspection: Frontend UI & Core User Flows (`explorer_frontend_flows`) [pending]
  3. Survey & deep inspection: Security, Secrets, Deployment & Ops Docs (`explorer_security_deploy`) [pending]
  4. Empirical execution of all local checks, tests & builds (`challenger_checks`) [pending]
  5. Independent review & adversarial verification (`reviewer_1`) [pending]
  6. Forensic audit of evidence accuracy & zero repo modifications (`auditor_1`) [pending]
  7. Final Diagnostic Report & Parent Delivery [pending]
- **Current phase**: 1
- **Current focus**: Preparing and dispatching Phase 1 investigation & execution agents

## 🔒 Key Constraints
- STRICTLY READ-ONLY on repository files: ZERO modifications to source, config, test, or documentation files.
- Write metadata/reports ONLY inside `.agents/teamwork/`.
- Never reuse a subagent after it has delivered its handoff — always spawn fresh.
- Every claim in the final report must cite exact file paths, observed configs, or executed command outputs.

## Current Parent
- Conversation ID: 29af81de-faf5-4328-ae04-6b6767d4c5df
- Updated: 2026-11-20T19:35:00Z

## Key Decisions Made
- Decomposed diagnostic inspection into 4 parallel initial agents (3 Explorers covering all codebase/doc layers + 1 Challenger executing all local checks/tests/builds) followed by Reviewer and Auditor verification before final delivery.

## Team Roster
| Agent | Type | Work Item | Status | Conv ID |
|-------|------|-----------|--------|---------|

## Succession Status
- Succession required: no
- Spawn count: 0 / 16
- Pending subagents: none
- Predecessor: none
- Successor: not yet spawned

## Active Timers
- Heartbeat cron: not started
- Safety timer: none

## Artifact Index
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/ORIGINAL_REQUEST.md` — Authoritative request
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator/DISPATCH.md` — Dispatch log
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator/progress.md` — Orchestrator progress
