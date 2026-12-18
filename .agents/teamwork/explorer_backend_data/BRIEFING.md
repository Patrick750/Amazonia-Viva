# BRIEFING — 2026-11-20T19:45:00Z

## Mission
Read-only diagnostic inspection of Amazonia-Viva repository inventory, Django backend business logic/server layer, data & migrations, core backend user flows, and automated backend test coverage for production readiness with real customers.

## 🔒 My Identity
- Archetype: teamwork_explorer
- Roles: investigation, synthesis
- Working directory: /home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_backend_data/
- Original parent: ce0a39a3-306b-49df-925c-1001c2cfa102
- Milestone: Production readiness diagnostic

## 🔒 Key Constraints
- Read-only investigation — NEVER modify, create, or delete any project source, config, test, migration, or documentation file.
- Write files ONLY inside `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_backend_data/`.

## Current Parent
- Conversation ID: ce0a39a3-306b-49df-925c-1001c2cfa102
- Updated: 2026-11-20T19:45:00Z

## Investigation State
- **Explored paths**: ORIGINAL_REQUEST.md, DISPATCH.md, AGENTS.md, root directory listing
- **Key findings**: Root contains Django project (`amazoniaviva/`, `autenticacion/`), `frontend_project/`, `scripts/`, `tests/`, plus suspicious root artifacts (`db.sqlite3`, `temp_views_0891f6b.py`, `create_test_products.py`, `create_test_users.py`, `scratch/`).
- **Unexplored areas**: `amazoniaviva/`, `autenticacion/`, `scripts/`, `tests/`, `requirements.txt`, `VERSION`, runtime checks & test execution.

## Key Decisions Made
- Initialized BRIEFING.md and progress.md; next step is inventorying backend files and running read-only diagnostic commands (`python manage.py check`, `makemigrations --check --dry-run`, `test`, `versionamiento.py check`).

## Artifact Index
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_backend_data/DISPATCH.md` — Dispatch instructions
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_backend_data/progress.md` — Heartbeat and step progress
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_backend_data/analysis.md` — Pending detailed technical report
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_backend_data/handoff.md` — Pending final handoff
