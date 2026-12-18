# BRIEFING — 2026-12-10T20:06:00Z

## Mission
Investigate and produce a line-numbered implementation plan for `worker_m6a` covering `frontend_project/nginx.conf`, `frontend_project/Dockerfile`, `.github/workflows/deploy.yml`, `autenticacion/management/commands/seed_categorias_productos.py` (and sibling management commands), `.env.example`, and `git ls-files` cleanliness.

## 🔒 My Identity
- Archetype: teamwork_explorer
- Roles: investigation, synthesis
- Working directory: /home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m6a_2/
- Original parent: fd72f5ff-7c2b-4d12-acd9-76736ddae49b
- Milestone: M6a_p1_backend_ops

## 🔒 Key Constraints
- Read-only investigation — do NOT modify repository source files.
- DO NOT touch, checkout, merge, rebase, reset, or alter `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`). Active branch must remain `docs/mej-005-pagos`.
- M6a strict file ownership: `autenticacion/**`, `amazoniaviva/**`, `frontend_project/Dockerfile`, `frontend_project/nginx.conf`, `.github/**`, `README.md`, `.env.example`, `documentacion/**`, `scripts/**`, `tests/**`. Never recommend edits to `frontend_project/src/**`.
- Write Hard Handoff to `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m6a_2/handoff.md` and message parent `fd72f5ff-7c2b-4d12-acd9-76736ddae49b`.

## Current Parent
- Conversation ID: fd72f5ff-7c2b-4d12-acd9-76736ddae49b
- Updated: 2026-12-10T20:06:00Z

## Investigation State
- **Explored paths**: `ORIGINAL_REQUEST.md`, `PROJECT.md`, `INFORME_DIAGNOSTICO.md`, `review_verdict_report.md`, `ops_sec_report.md`, `GATE_STATUS.md`, `reviewer_m1_2_r2/handoff.md`, `worker_m1_infra/handoff.md`, `frontend_project/nginx.conf`, `frontend_project/Dockerfile`, `frontend_project/package.json`, `frontend_project/package-lock.json`, `frontend_project/vite.config.js`, `frontend_project/index.html`, `frontend_project/public/sw.js`, `frontend_project/src/api/axios.js` (+ grep `VITE_*`, external URLs, geolocation/wompi), `.github/workflows/deploy.yml`, `.github/workflows/pr-lint.yml`, `.github/workflows/version-on-merge.yml`, `scripts/versionamiento.py`, `docker-compose.yml`, `amazoniaviva/Dockerfile`, `amazoniaviva/settings.py`, `amazoniaviva/urls.py`, `.env.example`, `.gitignore`, `.dockerignore`, `README.md`, `documentacion/seguridad-implementada.md`, `autenticacion/models.py`, all 18 files in `autenticacion/management/commands/`, `git ls-files` & `.git` writability.
- **Key findings**:
  1. `nginx.conf`: lacks security headers, `server_tokens off`, `gzip`, `client_max_body_size`, dotfile hiding, `/healthz`, and PWA `Cache-Control` (must repeat security headers inside every `location` using `add_header`; `Permissions-Policy` needs `geolocation=(self)`).
  2. `frontend_project/Dockerfile`: uses `npm install`, lacks `ARG VITE_*` (11 `VITE_*` vars exist in `src/`), runs as `root`, lacks `HEALTHCHECK`. Must keep port `80` (`libcap` `cap_net_bind_service=+ep` + `USER nginx` + `/tmp/nginx.pid`) for `docker-compose.yml` compatibility.
  3. `deploy.yml`: deploys from `codex/mej-003-estandar-paquetes`, uses `appleboy/ssh-action@master` & unpinned actions, lacks `pg_dump` pre-migrate backup, runs `--build` after `pull`, omits `VITE_*` build-args, and only runs `seed_estandar_paquetes` (missing 4 other catalog seeds).
  4. `seed_categorias_productos.py`: line 28 `.filter(id__gt=16).delete()` risks `ProtectedError` / data loss and lacks `@transaction.atomic` + `sequence_reset_sql`; all 7 demo seeds already guard `DEBUG=true` & `CHECKOUT_MODE=demo`.
  5. `.env.example` & `git ls-files`: `.env.example` missing `POSTGRES_*`, `BACKUP_*`, `RECORRIDOS_*`; 19 pre-existing `.git/index` entries remain tracked only because `.git` is read-only in sandbox.
- **Unexplored areas**: Runtime Docker/Nginx/Django execution blocked by absent local runtimes & read-only `.git`.

## Key Decisions Made
- Preserve port 80 in `frontend_project/Dockerfile` + `nginx.conf` via `libcap` so `docker-compose.yml` (outside M6a ownership) remains intact.
- Pin all 7 GitHub Actions in `deploy.yml` to verified commit SHAs.

## Artifact Index
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m6a_2/DISPATCH.md` — Dispatch log
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m6a_2/BRIEFING.md` — Persistent working memory
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m6a_2/progress.md` — Liveness heartbeat
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m6a_2/handoff.md` — Hard Handoff report
