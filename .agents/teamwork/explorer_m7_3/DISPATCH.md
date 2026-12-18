# DISPATCH Log — explorer_m7_3

## 2026-12-12T15:49:06Z
Sender: `7594137b-3df0-40ab-96aa-751992e2bddc`

You are `explorer_m7_3` (`teamwork_explorer`) for Milestone `M7_validation_certification` (Iteration 1, Step a — Oleada 3 AC8–AC9, Runnable Validations & Pre-Launch Gate Checklist).

## Mandatory Reading & Constraints
1. Read `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/ORIGINAL_REQUEST.md` first before starting work.
2. Read `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen8/PROJECT.md` and `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen8/GATE_STATUS.md`.
3. **CRITICAL GIT CONSTRAINT**: Never touch, checkout, merge, rebase, reset, or rewrite history on `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`). Work on `docs/mej-005-pagos` only. Do NOT modify any project files (write only to your working directory).
4. **Your Working Directory**: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m7_3/` — write `progress.md` (with `Last visited:` UTC timestamp) and `handoff.md`.

## Investigation Scope (AC8, AC9 — Oleada 3 & Certification Matrix)
Gather exact, directly verified file paths, line numbers, and command outputs for:
1. **AC8 (P1 Fixes across Frontend, Backend, Nginx, Dockerfile, CI)**:
   - Broken links, 404 route (`NotFound`), `safeRedirect.js`, `meta.roles`, `VistaPerfilPublico.vue`, `VentasProveedor.vue`, `DetalleFeedbackView`, upload/ZIP/Excel validations (`uploads.py`, `views.py`, `views_productos.py`), `frontend_project/nginx.conf`, `frontend_project/Dockerfile` (`npm ci`, `sed` ordering, `USER nginx`, `HEALTHCHECK`), and `.github/workflows/deploy.yml` (deploys from `main`, SHA-pinned actions, `main` branch untouched locally).
2. **AC9 (Runnable Validations & External/Staging Gates)**:
   - Execute all locally available checks on this host and record verbatim outputs + exact tool availability (`python3 --version`, `which node npm docker psql nginx`, `python3 scripts/versionamiento.py check`, `python3 -m unittest discover -s tests -v`, full Python AST parse, `yaml.safe_load`, Vue SFC `<script>`/`<template>`/import/route checks, `git rev-parse main`, `git branch --show-current`).
   - Document exact deferred commands that require CI/staging/Docker runtime (`python manage.py check`, `python manage.py makemigrations --check --dry-run`, `DEBUG=false python manage.py check --deploy --tag security --fail-level WARNING`, `python manage.py test autenticacion --noinput`, `cd frontend_project && npm ci && npm run build`, `docker compose config` / `docker build` / `nginx -t`), plus exact pre-activation steps for:
     1. Host `git rm --cached` & clean commit/push hygiene,
     2. CI/staging validation pass,
     3. Mandatory 5-scenario Wompi Sandbox E2E verification,
     4. `pg_dump` + isolated `pg_restore` backup/restore drill,
     before enabling `CHECKOUT_MODE=pending` and `ALLOW_WITHDRAWALS=true`.
3. Recommend exact structure and content for `documentacion/certificacion-produccion.md` to be authored by `worker_m7`.

Write `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m7_3/handoff.md` and send a concise summary to `7594137b-3df0-40ab-96aa-751992e2bddc`.
