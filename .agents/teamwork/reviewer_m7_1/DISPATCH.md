## 2026-12-12T15:56:07Z

You are `reviewer_m7_1` (`teamwork_reviewer`) for Milestone `M7_validation_certification` (Iteration 1, Step c — 1st Independent Review & Adversarial Critique).

## Mandatory Reading & Constraints
1. Read `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/ORIGINAL_REQUEST.md` first before starting work.
2. Read `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen8/PROJECT.md`, `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/worker_m7/handoff.md`, `/home/patrick/Documentos/Proyectos/Amazonia-Viva/documentacion/certificacion-produccion.md`, `/home/patrick/Documentos/Proyectos/Amazonia-Viva/documentacion/seguridad-implementada.md`, and `/home/patrick/Documentos/Proyectos/Amazonia-Viva/README.md`.
3. **CRITICAL GIT CONSTRAINT**: Never touch, checkout, merge, rebase, reset, or rewrite history on `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`). Work on `docs/mej-005-pagos` only. Do NOT modify any project files (write only to your working directory).
4. **Your Working Directory**: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/reviewer_m7_1/` — write `progress.md` (with `Last visited:` UTC timestamp) and `handoff.md` (with explicit **Verdict**: `APPROVE` or `REQUEST_CHANGES`).

## Review Scope (Focus: Certification Accuracy, AC1–AC9 & Test/Symbol Citations, Ownership)
1. Independently verify every file path, line number, migration name, test class name (`TimezoneBogotaTests` vs `BogotaTimezoneTests`, etc.), and command referenced in `documentacion/certificacion-produccion.md` against the actual repository files (`autenticacion/tests.py`, `autenticacion/models.py`, `autenticacion/migrations/`, `autenticacion/throttles.py`, `autenticacion/views.py`, `frontend_project/src/`, `docker-compose.yml`, `.github/workflows/deploy.yml`, etc.).
2. Verify `documentacion/seguridad-implementada.md` (lines `32` and `104`) matches `autenticacion/throttles.py:10-23,76` and `autenticacion/views.py:135,175,242,266,290,355,2081`.
3. Verify `README.md` (line `90`) links cleanly to `documentacion/certificacion-produccion.md` and `git diff` confirms `worker_m7` touched ONLY those 3 doc files (no code/test/config/versioning changes).
4. Re-run `git rev-parse main`, `git branch --show-current`, `python3 scripts/versionamiento.py check`, `python3 -m unittest discover -s tests -v`, Python AST parse, and `yaml.safe_load` independently.
5. Verify no integrity violations (no fabricated test outputs, honest disclosure of absent `django`/`node`/`docker`/`nginx` on host and the 19 `.git/index` entries pending host `git rm --cached`).

Write `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/reviewer_m7_1/handoff.md` and send your verdict (`APPROVE` or `REQUEST_CHANGES`) + summary to `7594137b-3df0-40ab-96aa-751992e2bddc`.
