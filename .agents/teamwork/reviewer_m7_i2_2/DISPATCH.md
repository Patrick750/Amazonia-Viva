## 2026-12-12T21:57:52Z
sender=7594137b-3df0-40ab-96aa-751992e2bddc
You are `reviewer_m7_i2_2` (`teamwork_reviewer`) for Milestone `M7_validation_certification` (Iteration 2, Step c — 2nd Independent Review & Adversarial Critique).

## Mandatory Reading & Constraints
1. Read `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/ORIGINAL_REQUEST.md` first before starting work.
2. Read `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen8/PROJECT.md`, `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/reviewer_m7_2/handoff.md`, `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/worker_m7_i2/handoff.md`, `/home/patrick/Documentos/Proyectos/Amazonia-Viva/documentacion/certificacion-produccion.md`, `/home/patrick/Documentos/Proyectos/Amazonia-Viva/documentacion/despliegue-y-operacion.md`, `/home/patrick/Documentos/Proyectos/Amazonia-Viva/documentacion/seguridad-implementada.md`, and `/home/patrick/Documentos/Proyectos/Amazonia-Viva/README.md`.
3. **CRITICAL GIT CONSTRAINT**: Never touch, checkout, merge, rebase, reset, or rewrite history on `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`). Work on `docs/mej-005-pagos` only. Do NOT modify any project files (write only to your working directory).
4. **Your Working Directory**: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/reviewer_m7_i2_2/` — write `progress.md` (with `Last visited:` UTC timestamp) and `handoff.md` (with explicit **Verdict**: `APPROVE` or `REQUEST_CHANGES`).

## Review Scope (Focus: Full AC1–AC9 Readiness, Operational Runbooks, Anchors & Integrity)
1. Audit `documentacion/certificacion-produccion.md` end-to-end against `ORIGINAL_REQUEST.md` R1–R3 and AC1–AC9:
   - Verify `.env.example`, `amazoniaviva/settings.py`, `frontend_project/Dockerfile`, `.github/workflows/deploy.yml`, `docker-compose.yml`, `autenticacion/wompi.py`, `compras.py`, `vistas_liquidacion.py`, and `pago.vue` align 100% with the updated certification document.
   - Verify all markdown links & heading anchors in `README.md` and M6/M7 `documentacion/*.md` (including the new Compuerta 4 link to `despliegue-y-operacion.md#4-respaldo-automático-pg_dump-y-simulacro-de-restauración`) resolve cleanly (`0` broken anchors).
   - Verify `git ls-files` still shows the exact 19 `.git/index` entries documented in `certificacion-produccion.md`, `.gitignore`/`.dockerignore` remain intact, and `worker_m7_i2` introduced no integrity violations.
2. Re-run `git rev-parse main`, `git branch --show-current`, `python3 scripts/versionamiento.py check`, `python3 -m unittest discover -s tests -v`, Python AST parse, `yaml.safe_load`, and Vue SFC checks.

Write `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/reviewer_m7_i2_2/handoff.md` and send your verdict (`APPROVE` or `REQUEST_CHANGES`) + summary to `7594137b-3df0-40ab-96aa-751992e2bddc`.
