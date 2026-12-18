# BRIEFING — 2026-12-01T19:33:35Z

## Mission
Complete M3 backend remediation (`P0-01` shipping persistence/exposure, `P0-02` cart preservation & Wompi retry/recovery, `P0-03` strict `Pagado` operational queries & KPIs, `P0-04` Wompi `VOIDED` stock restoration, `P0-05` `America/Bogota` timezone, and backend tests) after reconciling partial edits from `worker_m3_backend`.

## 🔒 My Identity
- Archetype: teamwork_worker
- Roles: implementer, qa, specialist
- Working directory: /home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/worker_m3_backend_r2/
- Original parent: 21bf12be-0ab1-413a-9894-5cc4215bee35
- Milestone: M3_checkout_wompi_tz

## 🔒 Key Constraints
- Do NOT touch `main` branch (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`). Work only on `docs/mej-005-pagos`.
- Do NOT touch M1/M2 edits already in the working tree or `frontend_project/**`.
- Own ONLY the M3 backend files listed in dispatch.
- Do NOT cheat or fabricate verification outputs.

## Current Parent
- Conversation ID: 21bf12be-0ab1-413a-9894-5cc4215bee35
- Updated: 2026-12-01T19:33:35Z

## Task Summary
- **What to build**: M3 backend fixes P0-01 through P0-05 + tests.
- **Success criteria**: All M3 backend requirements implemented, verified via syntax/tests/static checks.
- **Interface contracts**: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen3/PROJECT.md`
- **Code layout**: Standard Django root + `autenticacion/` + `amazoniaviva/`

## Key Decisions Made
- Initial startup: inspect partial edits on disk before applying remaining changes.

## Artifact Index
- `.agents/teamwork/worker_m3_backend_r2/DISPATCH.md` — dispatch log
- `.agents/teamwork/worker_m3_backend_r2/progress.md` — liveness heartbeat
- `.agents/teamwork/worker_m3_backend_r2/handoff.md` — final report

## Change Tracker
- **Files modified**: TBD after git diff inspection
- **Build status**: pending
- **Pending issues**: reconcile partial edits and complete M3 backend

## Quality Status
- **Build/test result**: pending
- **Lint status**: pending
- **Tests added/modified**: pending
