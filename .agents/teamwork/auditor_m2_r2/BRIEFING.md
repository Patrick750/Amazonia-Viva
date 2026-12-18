# BRIEFING — 2026-11-21T23:01:05Z

## Mission
Perform a read-only forensic integrity audit of `M2_data_detalles_venta` (`P0-08` + `P1-07`) covering `worker_m2_schema_settings` and `worker_m2_callers_reports`, and emit an explicit `CLEAN` or `INTEGRITY VIOLATION` verdict.

## 🔒 My Identity
- Archetype: forensic_auditor
- Roles: critic, specialist, auditor
- Working directory: /home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/auditor_m2_r2
- Original parent: 38cc2f6a-fd61-4a9e-a073-3e60cf1511a0
- Target: M2_data_detalles_venta (`P0-08` + `P1-07`)

## 🔒 Key Constraints
- Audit-only — do NOT modify implementation code or any repository files
- Trust NOTHING — verify everything independently
- Integrity mode: `development` (from `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/ORIGINAL_REQUEST.md`)
- Protected branch `main` must remain untouched at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`

## Current Parent
- Conversation ID: 38cc2f6a-fd61-4a9e-a073-3e60cf1511a0
- Updated: 2026-11-21T23:01:05Z

## Audit Scope
- **Work product**: `M2_data_detalles_venta` changes across `autenticacion/models.py`, `autenticacion/migrations/0020_detalles_venta_fk_constraints_indices.py`, `amazoniaviva/settings.py`, `autenticacion/tests.py`, and the 9 caller/report files (`compras.py`, `operaciones_pedidos.py`, `wompi.py`, `views.py`, `vistas_experiencias.py`, `vistas_reportes.py`, `auditar_operaciones.py`, `seed_ventas.py`, `seed_compras_agencias.py`)
- **Profile loaded**: General Project (Integrity mode: development)
- **Audit type**: forensic integrity check

## Audit Progress
- **Phase**: investigating
- **Checks completed**: Read ORIGINAL_REQUEST.md, worker handoffs, PROJECT.md
- **Checks remaining**: Source/diff inspection, security/invariants check, test authenticity check, independent command reproduction, pre-populated artifact check, branch integrity check, adversarial stress-testing, handoff report
- **Findings so far**: Pending

## Attack Surface
- **Hypotheses tested**: Pending
- **Vulnerabilities found**: Pending
- **Untested angles**: Pending

## Loaded Skills
- None

## Key Decisions Made
- Integrity mode confirmed directly from `ORIGINAL_REQUEST.md` as `development`.

## Artifact Index
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/auditor_m2_r2/DISPATCH.md` — Dispatch log
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/auditor_m2_r2/progress.md` — Liveness heartbeat
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/auditor_m2_r2/handoff.md` — Final forensic audit report (pending)
