# BRIEFING — 2026-11-20T23:18:00Z

## Mission
Investigate `M1_infra_secrets` (`P0-11`): Git/Docker tracking of `db.sqlite3`, test/temp/scratch files, `reservar_hoy.py`, `ReservarHoyCommandTests`, `.gitignore`, `.dockerignore`, historical secrets in `fce7974`/`e99c488`, and produce a concrete remediation plan for the Worker without touching `main`.

## 🔒 My Identity
- Archetype: explorer
- Roles: investigation, synthesis
- Working directory: /home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m1_git_secrets/
- Original parent: 308a5c8f-25c8-4389-b0ed-b3354831c667
- Milestone: M1_infra_secrets (P0-11)

## 🔒 Key Constraints
- Read-only investigation — do NOT modify any repository files
- NEVER touch/checkout/modify `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`)
- NEVER paste real secret values into reports (list only credential types/paths/env keys exposed)
- Write outputs to working directory (`analysis.md`, `handoff.md`)

## Current Parent
- Conversation ID: 308a5c8f-25c8-4389-b0ed-b3354831c667
- Updated: 2026-11-20T23:18:00Z

## Investigation State
- **Explored paths**: `db.sqlite3`, `create_test_users.py`, `create_test_products.py`, `update_test_products.py`, `enrich_extra_attributes.py`, `autenticacion/management/commands/reservar_hoy.py`, `temp_views_0891f6b.py`, `scratch/*`, `.gitignore`, `.dockerignore`, `frontend_project/.dockerignore`, `autenticacion/tests.py`, `documentacion/seguridad-implementada.md`, `documentacion/plan-seguridad.md`, `amazoniaviva/settings.py`, `amazoniaviva/Dockerfile`, `docker-compose.yml`, `.github/workflows/deploy.yml`, `autenticacion/vistas_reportes.py`, git history (`e99c488`, `fce7974`, `amazoniaviva/settings.py`, `amazoniaviva/__pycache__/`).
- **Key findings**:
  1. All 7 target items (`db.sqlite3`, 4 root scripts, `temp_views_0891f6b.py`, 9 `scratch/*` files, `reservar_hoy.py`) plus 3 legacy `.pyc` files in `amazoniaviva/__pycache__/` are tracked in Git.
  2. `ReservarHoyCommandTests` (`autenticacion/tests.py:1362-1385`) and imports `StringIO`/`CommandError` (lines 2, 10) are the only references to `reservar_hoy`.
  3. `autenticacion/vistas_reportes.py:314,396` depends on `frontend_project/src/assets/public/amazon_logo.png` — `.dockerignore` must NOT exclude `frontend_project/` wholesale.
  4. Historical exposure spans `e99c488` through `250952e` (`SECRET_KEY`, `DATABASES` creds, `CLOUDINARY_*`, `EMAIL_HOST_USER`), PLUS compiled bytecode `amazoniaviva/__pycache__/settings.cpython-312.pyc` (`e99c488`..`639f3cc`) and `db.sqlite3` binaries.
- **Unexplored areas**: None within `P0-11` scope (`git-filter-repo` is not installed locally in sandbox, noted as caveat).

## Key Decisions Made
- Recommend `git rm --cached` for `db.sqlite3` and tracked `.pyc` files, `git rm` for obsolete test/temp/scratch scripts + `reservar_hoy.py`.
- Keep `frontend_project/src/assets/public/amazon_logo.png` accessible in Docker build context while hardening `.dockerignore`.
- Include bytecode `.pyc` path removal alongside `--replace-text` in `documentacion/rotacion-y-purga-secretos.md`.

## Artifact Index
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m1_git_secrets/DISPATCH.md` — Task dispatch log
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m1_git_secrets/progress.md` — Heartbeat
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m1_git_secrets/analysis.md` — Detailed P0-11 remediation plan
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m1_git_secrets/handoff.md` — 5-component handoff report
