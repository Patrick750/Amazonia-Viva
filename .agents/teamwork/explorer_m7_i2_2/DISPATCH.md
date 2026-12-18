## 2026-12-12T16:02:07Z
Sender: `7594137b-3df0-40ab-96aa-751992e2bddc` (`parent`)

You are `explorer_m7_i2_2` (`teamwork_explorer`) for Milestone `M7_validation_certification` (Iteration 2, Step a — `autenticacion/tests.py` & Line Citation Accuracy Explorer).

## Mandatory Reading & Constraints
1. Read `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/ORIGINAL_REQUEST.md` first before starting work.
2. Read `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen8/PROJECT.md`, `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/reviewer_m7_1/handoff.md`, `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/reviewer_m7_2/handoff.md`, and `/home/patrick/Documentos/Proyectos/Amazonia-Viva/documentacion/certificacion-produccion.md`.
3. **CRITICAL GIT CONSTRAINT**: Never touch, checkout, merge, rebase, reset, or rewrite history on `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`). Work on `docs/mej-005-pagos` only. Do NOT modify any project files (write only to your working directory).
4. **Your Working Directory**: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m7_i2_2/` — write `progress.md` (with `Last visited:` UTC timestamp) and `handoff.md`.

## Investigation Scope
Audit ALL line citations, symbol names, class spans, and counts inside `documentacion/certificacion-produccion.md` (especially Sections 2.1, 2.2, and 3) against the real repository files:
1. Run AST on `autenticacion/tests.py` to get the exact start/end line numbers (class line and end line, and with decorators) of ALL 22 test classes (specifically verifying `reviewer_m7_1` Major Finding 2 on `certificacion-produccion.md:24,26,27,28,29,30`).
2. Check every other file path and line range cited in `documentacion/certificacion-produccion.md` (models, migrations `0001..0023` including `0006–0009` DAG merge wording at `line 25`, views, serializers, wompi, compras, liquidacion, frontend views/composables/router, Dockerfile, nginx.conf, deploy.yml, docker-compose.yml, `STATIC_LINKS` scope note at `line 102`).
3. Report any other off-by-one or stale line numbers found anywhere in `documentacion/certificacion-produccion.md` and give `worker_m7_i2` an exact replacement table.

Write `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m7_i2_2/handoff.md` and send a concise summary to `7594137b-3df0-40ab-96aa-751992e2bddc`.
