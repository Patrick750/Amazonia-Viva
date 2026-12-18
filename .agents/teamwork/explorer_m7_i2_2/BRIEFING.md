# BRIEFING — 2026-12-12T16:02:07Z

## Mission
Audit all line citations, symbol names, class spans, migration DAG wording, and counts in `documentacion/certificacion-produccion.md` against the real repository files on `docs/mej-005-pagos` and produce an exact replacement table for `worker_m7_i2`.

## 🔒 My Identity
- Archetype: `teamwork_explorer` (`explorer_m7_i2_2`)
- Roles: Read-only investigation & synthesis
- Working directory: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m7_i2_2/`
- Original parent: `7594137b-3df0-40ab-96aa-751992e2bddc`
- Milestone: `M7_validation_certification` (Iteration 2, Step a)

## 🔒 Key Constraints
- Read-only investigation — do NOT modify any project files (write only inside `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m7_i2_2/`).
- Never touch, checkout, merge, rebase, reset, or rewrite history on `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`). Work on `docs/mej-005-pagos` only.

## Current Parent
- Conversation ID: `7594137b-3df0-40ab-96aa-751992e2bddc`
- Updated: `2026-12-12T21:53:26Z`

## Investigation State
- **Explored paths**:
  - `.agents/teamwork/ORIGINAL_REQUEST.md`, `orchestrator_remediation_gen8/PROJECT.md`, `reviewer_m7_1/handoff.md`, `reviewer_m7_2/handoff.md`
  - `documentacion/certificacion-produccion.md`, `documentacion/despliegue-y-operacion.md`
  - `autenticacion/tests.py` (full AST), `autenticacion/migrations/0001..0023` (full DAG), `autenticacion/models.py`, `schemas.py`, `compras.py`, `wompi.py`, `vistas_pagos.py`, `views.py`, `vistas_reportes.py`, `vistas_liquidacion.py`, `vistas_experiencias.py`, `uploads.py`, `views_productos.py`, `throttles.py`, `auth_emails.py`, `operaciones_pedidos.py`, `expirar_pedidos.py`
  - `amazoniaviva/settings.py`, `amazoniaviva/Dockerfile`, `docker-compose.yml`, `.github/workflows/deploy.yml`, `.env.example`, `.gitignore`, `.dockerignore`
  - `frontend_project/Dockerfile`, `frontend_project/nginx.conf`, `frontend_project/src/router/index.js`, `frontend_project/src/` (`VUE_SFC`, `STATIC_LINKS`)
- **Key findings**:
  - `autenticacion/tests.py` has `4,177` lines (`4,178` with trailing newline), `22` classes, `194` `test_*` methods. Confirmed `reviewer_m7_1` Major Finding 2 on lines `24, 26, 27, 28, 29, 30` (including out-of-bounds `4190`, decorator bleeds, and `414-496` belonging to `SecurityTests`).
  - Confirmed `0006–0009` migration branch/merge DAG (`24` files, single leaf `0023`), `STATIC_LINKS` (`115` with `path:` / `89` without `path:`, `0` unmatched vs undocumented `80`), CI vs Compose PG/Node versions (`line 107`), `VITE_*` build-args vs `.env` (`line 149`), plus 7 minor boundary/blank-line off-by-one citations (`.dockerignore:1-34`, `despliegue-y-operacion.md:9-24`, `schemas.py:12-25`, `auth_emails.py:15-109`, `views.py:65-130`, `router/index.js:73-230,258-295`, `vistas_experiencias.py:180-304`, `throttles.py:10-112`).
- **Unexplored areas**: None within read-only static citation scope (`explorer_m7_i2_1` handles operational/Wompi/`PAYMENT_PROVIDER=wompi` deep-dive).

## Key Decisions Made
- Produced an 18-row exact replacement table in `handoff.md` covering all verified Major and Minor line/symbol/wording fixes for `worker_m7_i2`.

## Artifact Index
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m7_i2_2/DISPATCH.md` — Dispatch log
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m7_i2_2/BRIEFING.md` — Persistent situational awareness
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m7_i2_2/progress.md` — Liveness heartbeat
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m7_i2_2/handoff.md` — Final 5-component report + exact replacement table
