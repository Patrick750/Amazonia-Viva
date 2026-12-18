# BRIEFING — 2026-11-20T23:08:30Z

## Mission
Establish read-only baseline of git state, tracked artifacts, container/CI files, management command/tests, and available runtimes for Amazonia-Viva remediation.

## 🔒 My Identity
- Archetype: teamwork_explorer
- Roles: explorer_baseline_remediation (read-only investigation, synthesis)
- Working directory: /home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_baseline_remediation/
- Original parent: 308a5c8f-25c8-4389-b0ed-b3354831c667
- Milestone: baseline_remediation

## 🔒 Key Constraints
- Read-only investigation — do NOT modify any repository files
- NEVER touch/checkout/modify the `main` branch
- Write only to own working directory

## Current Parent
- Conversation ID: 308a5c8f-25c8-4389-b0ed-b3354831c667
- Updated: 2026-11-20T23:08:30Z

## Investigation State
- **Explored paths**: git refs/ls-files/migrations, `autenticacion/management/commands/reservar_hoy.py`, `autenticacion/tests.py:1345-1385`, `create_test_users.py`, `create_test_products.py`, `update_test_products.py`, `enrich_extra_attributes.py`, `.gitignore`, `.dockerignore`, `amazoniaviva/Dockerfile`, `docker-compose.yml`, `frontend_project/Dockerfile`, `frontend_project/nginx.conf`, `.github/workflows/deploy.yml`, runtime environment.
- **Key findings**:
  - `HEAD` is `docs/mej-005-pagos` (`5a6ba920cc6c105ab5851c0b534e17f3736f7ae8`); `main` is `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (`v5.28.1`).
  - `db.sqlite3`, `create_test_*.py`, `update_test_products.py`, `enrich_extra_attributes.py`, `reservar_hoy.py`, `temp_views_0891f6b.py`, `scratch/*` are all tracked in Git; `create_*`/`update_*`/`enrich_*`/`reservar_hoy.py` are not excluded in `.dockerignore`.
  - `autenticacion/tests.py:1362-1385` (`ReservarHoyCommandTests`) directly tests `reservar_hoy.py` via `call_command`.
  - Latest migration is `0019_ubicacion_compartida.py`.
  - Local environment has only Python 3.14.9 stdlib (no Django, pip, node, npm, docker, psql, uv); `versionamiento.py check` passes (`5.28.1`).
- **Unexplored areas**: None within requested scope.

## Key Decisions Made
- Documented `reservar_hoy.py` <-> `ReservarHoyCommandTests` coupling so Wave 1 does not break tests.

## Artifact Index
- `.agents/teamwork/explorer_baseline_remediation/DISPATCH.md` — dispatch log
- `.agents/teamwork/explorer_baseline_remediation/BRIEFING.md` — working memory
- `.agents/teamwork/explorer_baseline_remediation/progress.md` — liveness heartbeat
- `.agents/teamwork/explorer_baseline_remediation/baseline_report.md` — full baseline report
- `.agents/teamwork/explorer_baseline_remediation/handoff.md` — 5-component handoff report
