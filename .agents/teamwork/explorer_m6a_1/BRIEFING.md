# BRIEFING — 2026-12-10T20:06:34Z

## Mission
Investigate M6a backend P1 security/integrity items and M2-M5 carry-forwards and produce an exact, line-numbered implementation plan for `worker_m6a`.

## 🔒 My Identity
- Archetype: `teamwork_explorer` (`explorer_m6a_1`)
- Roles: Explorer, Synthesizer
- Working directory: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m6a_1/`
- Original parent: `fd72f5ff-7c2b-4d12-acd9-76736ddae49b`
- Milestone: `M6a_p1_backend_ops`

## 🔒 Key Constraints
- Read-only investigation — do NOT modify any repository source files.
- Do NOT touch, checkout, merge, rebase, reset, or alter `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`). Active branch must remain `docs/mej-005-pagos`.
- `M6a` strict file ownership: `autenticacion/**`, `amazoniaviva/**`, `frontend_project/Dockerfile`, `frontend_project/nginx.conf`, `.github/**`, `README.md`, `.env.example`, `documentacion/**`, `scripts/**`, `tests/**`. Never recommend edits to `frontend_project/src/**`.
- Output: Hard Handoff in `.agents/teamwork/explorer_m6a_1/handoff.md` + `send_message` summary to parent.

## Current Parent
- Conversation ID: `fd72f5ff-7c2b-4d12-acd9-76736ddae49b`
- Updated: 2026-12-10T20:06:34Z

## Investigation State
- **Explored paths**: `ORIGINAL_REQUEST.md`, `PROJECT.md`, `INFORME_DIAGNOSTICO.md`, `review_verdict_report.md`, `GATE_STATUS.md` (gen2-gen6), `reviewer_m2_2_r3/handoff.md`, `reviewer_m3_i2_1/handoff.md`, `reviewer_m3_i2_2/handoff.md`, `reviewer_m5_i2_1/handoff.md`, `autenticacion/{vistas_experiencias,throttles,permissions,urls,serializers_productos,views_productos,operaciones_pedidos,vistas_liquidacion,vistas_reportes,views,serializers,models,compras,wompi,tests}.py`, `autenticacion/migrations/0020..0022`, `amazoniaviva/{settings,urls,Dockerfile}`, `docker-compose.yml`, `requirements.txt`, and frontend caller references (read-only).
- **Key findings**: Complete line-numbered plan written to `handoff.md` covering all 5 scopes, including test fixture caveat (`ImagenesPerfilTests.imagen`), migration `0023` (`Detalles_Venta.entregado_en`), and confirmation that `vistas_experiencias.py:186` stale comment was already removed in M3.
- **Unexplored areas**: None within M6a backend/ops scope.

## Key Decisions Made
- Recommended shared `autenticacion/uploads.py` module for magic-byte + Pillow image verification, `.xlsx` zip-bomb inspection, and bulk row/col/cell limits.
- Recommended `Detalles_Venta.entregado_en` (`0023` migration) to enforce the 5-business-day return window (`Ley 1480 de 2011` / `ConfigLegalView`) with `venta.fecha` fallback for legacy rows.
- Recommended trusted-proxy right-most `X-Forwarded-For` extraction (`TRUSTED_PROXY_COUNT`) + `POST`-only `/admin/login/` throttling so Docker `HEALTHCHECK` (`GET /admin/login/`) remains intact.

## Artifact Index
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m6a_1/DISPATCH.md` — Dispatch record
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m6a_1/BRIEFING.md` — Situational awareness
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m6a_1/progress.md` — Heartbeat log
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m6a_1/handoff.md` — Hard Handoff report & implementation plan for `worker_m6a`
