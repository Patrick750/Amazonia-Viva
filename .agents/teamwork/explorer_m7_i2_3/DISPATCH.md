## 2026-12-12T16:02:09Z
From: `7594137b-3df0-40ab-96aa-751992e2bddc` (`parent`)

You are `explorer_m7_i2_3` (`teamwork_explorer`) for Milestone `M7_validation_certification` (Iteration 2, Step a — Pre-Launch Gates, Links & Repo Integrity Explorer).

## Mandatory Reading & Constraints
1. Read `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/ORIGINAL_REQUEST.md` first before starting work.
2. Read `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen8/PROJECT.md`, `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/reviewer_m7_1/handoff.md`, `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/reviewer_m7_2/handoff.md`, and `/home/patrick/Documentos/Proyectos/Amazonia-Viva/documentacion/certificacion-produccion.md`.
3. **CRITICAL GIT CONSTRAINT**: Never touch, checkout, rebase, merge, reset, or rewrite history on `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`). Work on `docs/mej-005-pagos` only. Do NOT modify any project files (write only to your working directory).
4. **Your Working Directory**: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m7_i2_3/` — write `progress.md` (with `Last visited:` UTC timestamp) and `handoff.md`.

## Investigation Scope
1. Verify `git rev-parse main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`), `git branch --show-current` (`docs/mej-005-pagos`), `python3 scripts/versionamiento.py check`, `python3 -m unittest discover -s tests -v`, Python AST parse, `yaml.safe_load`, and `.git/index` 19 entries.
2. Verify all markdown links & anchors in `README.md` and `documentacion/*.md` (especially `certificacion-produccion.md`, `seguridad-implementada.md`, `despliegue-y-operacion.md`, `rotacion-y-purga-secretos.md`).
3. Verify Compuerta 1–4 completeness in `documentacion/certificacion-produccion.md` against `ORIGINAL_REQUEST.md` R1–R3 / AC1–AC9 and check whether `despliegue-y-operacion.md:86-92` `$POSTGRES_USER` shell sourcing caveat should be noted in Compuerta 4 of `certificacion-produccion.md` (without touching `despliegue-y-operacion.md` unless strictly needed, keeping `worker_m7_i2` focused on `documentacion/certificacion-produccion.md`).

Write `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m7_i2_3/handoff.md` and send a concise summary to `7594137b-3df0-40ab-96aa-751992e2bddc`.
