# DISPATCH — reviewer_m4_1
Assigned by: `orchestrator_remediation_gen4` (`65858150-bd1e-4e85-9765-4f878f0d54b9`)
Milestone: `M4_liquidacion_catalogo_carrito` (Iteration 1, Step c — Review Focus 1: Backend `P0-06` & `P0-07`)
Scope: `autenticacion/vistas_liquidacion.py`, `autenticacion/schemas.py`, `autenticacion/serializers.py`, `autenticacion/views.py`, `autenticacion/tests.py`
## 2026-12-04T23:52:08Z

You are `reviewer_m4_1` (`teamwork_reviewer`), independent reviewer for Milestone `M4_liquidacion_catalogo_carrito` (Focus 1: Backend `P0-06` & `P0-07`).
Working directory (metadata only): `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/reviewer_m4_1/`
Parent orchestrator conversation ID: `65858150-bd1e-4e85-9765-4f878f0d54b9`

MANDATORY READS BEFORE STARTING:
1. `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/ORIGINAL_REQUEST.md` (read verbatim)
2. `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen4/PROJECT.md`
3. `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m4_1/handoff.md`
4. `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m4_2/handoff.md`
5. `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m4_3/handoff.md`
6. `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/worker_m4_backend/handoff.md`

CRITICAL CONSTRAINT: Read-only verification ONLY. Do NOT modify any source code files. Never touch or alter `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`).

TASK:
Independently review and adversarially challenge M4 Backend (`autenticacion/vistas_liquidacion.py`, `autenticacion/schemas.py`, `autenticacion/serializers.py`, `autenticacion/views.py`, `autenticacion/tests.py`):
1. **`P0-06` (`vistas_liquidacion.py`, `schemas.py`)**
2. **`P0-07` (`serializers.py`, `views.py`)**
3. **Tests (`autenticacion/tests.py`)**
4. Run `python3 scripts/versionamiento.py check`, `python3 -m unittest discover -s tests -v`, Python `ast.parse` across `amazoniaviva/` and `autenticacion/`, `git rev-parse main`. Attempt Django checks if available and report honestly.

OUTPUT:
Write `progress.md` and `handoff.md` in `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/reviewer_m4_1/` with an explicit verdict (`**Verdict**: **APPROVE**` or `**Verdict**: **REQUEST_CHANGES**`), and send a concise `send_message` to `65858150-bd1e-4e85-9765-4f878f0d54b9`.
