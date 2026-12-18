## 2026-12-10T20:08:07Z

You are `worker_m6a` (`teamwork_worker`) for Milestone `M6a_p1_backend_ops` (Wave 3, Step b — Backend, Ops, CI, Tests & Docs P1 + M1–M5 Carry-Forwards).

**Your Working Directory**: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/worker_m6a/`

**MANDATORY READS FIRST**:
1. `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/ORIGINAL_REQUEST.md`
2. `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen6/PROJECT.md`
3. `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m6a_1/handoff.md`
4. `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m6a_2/handoff.md`
5. `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m6a_3/handoff.md`

**CRITICAL CONSTRAINTS**:
- DO NOT touch, checkout, merge, rebase, reset, or alter `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`). Active branch must remain `docs/mej-005-pagos`.
- EXCLUSIVE WRITE OWNERSHIP: `autenticacion/**`, `amazoniaviva/**`, `frontend_project/Dockerfile`, `frontend_project/nginx.conf`, `.github/**`, `README.md`, `.env.example`, `documentacion/**`, `scripts/**`, and `tests/**`. NEVER modify `frontend_project/src/**`, `frontend_project/index.html`, `frontend_project/vite.config.js`, `frontend_project/public/**`, nor `VERSION`, `CHANGELOG.md`, `frontend_project/package.json`, `frontend_project/package-lock.json`, or `README.md` line 3 (`Versión: **5.28.1**`).
- Preserve `CatalogoProductos` returning a `list` and `CatalogoTours` returning `{ count, page, page_size, total_pages, results }`.

**Objective & Implementation Scope**:
Apply reconciled implementation plans from `explorer_m6a_1` (Edit Groups A–H), `explorer_m6a_2` (Steps 1–5), and `explorer_m6a_3` (§4.1–4.4), run all runnable validations, and deliver Hard Handoff to `handoff.md` + summary via `send_message` to `fd72f5ff-7c2b-4d12-acd9-76736ddae49b`.
