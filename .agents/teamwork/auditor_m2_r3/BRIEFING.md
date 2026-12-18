# BRIEFING — 2026-12-01T13:54:00Z

## Mission
Perform an independent forensic integrity audit of all M2 (`M2_data_detalles_venta`: `P0-08` + `P1-07`) changes across the repository and issue an evidence-backed `CLEAN` or `INTEGRITY VIOLATION` verdict.

## 🔒 My Identity
- Archetype: forensic_auditor
- Roles: critic, specialist, auditor
- Working directory: /home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/auditor_m2_r3/
- Original parent: 21bf12be-0ab1-413a-9894-5cc4215bee35
- Target: M2_data_detalles_venta

## 🔒 Key Constraints
- Audit-only — do NOT modify implementation code or repository source files
- Trust NOTHING — verify everything independently
- CRITICAL GIT CONSTRAINT: Do NOT touch, checkout, merge, rebase, reset, or modify the `main` branch (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`).
- Integrity mode from ORIGINAL_REQUEST.md: `development`

## Current Parent
- Conversation ID: 21bf12be-0ab1-413a-9894-5cc4215bee35
- Updated: 2026-12-01T13:54:00Z

## Audit Scope
- **Work product**: M2 changes (`autenticacion/models.py`, `autenticacion/migrations/0020_detalles_venta_fk_constraints_indices.py`, `amazoniaviva/settings.py`, `autenticacion/tests.py`, `autenticacion/compras.py`, `autenticacion/operaciones_pedidos.py`, `autenticacion/wompi.py`, `autenticacion/views.py`, `autenticacion/vistas_experiencias.py`, `autenticacion/vistas_reportes.py`, `autenticacion/management/commands/*`)
- **Profile loaded**: General Project (Integrity Mode: Development, plus task-specific forensic checks from dispatch)
- **Audit type**: forensic integrity check

## Audit Progress
- **Phase**: investigating
- **Checks completed**: Read ORIGINAL_REQUEST.md, PROJECT.md, worker handoffs
- **Checks remaining**: Phase 1 source & diff inspection, pre-populated artifact check, Python/Django environment discovery & test execution, static AST/schema parity checks, git main & versionamiento checks, Phase 2 flagging, adversarial stress-test, handoff report
- **Findings so far**: TBD

## Attack Surface
- **Hypotheses tested**: None yet
- **Vulnerabilities found**: None yet
- **Untested angles**: All M2 files and runtime tests

## Loaded Skills
- None (no external Antigravity skill paths specified in dispatch)

## Key Decisions Made
- Initialized audit workspace and read ground-truth ORIGINAL_REQUEST.md (mode: development) and PROJECT.md.

## Artifact Index
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/auditor_m2_r3/DISPATCH.md` — Dispatch log
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/auditor_m2_r3/progress.md` — Liveness heartbeat
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/auditor_m2_r3/handoff.md` — Final audit report (to be written)
