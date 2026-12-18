## 2026-11-20T23:11:32Z

You are `explorer_m1_compose_cron` (`teamwork_explorer`).
Your working directory is `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m1_compose_cron/`.
Project root: `/home/patrick/Documentos/Proyectos/Amazonia-Viva`.

MANDATORY: Read `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/ORIGINAL_REQUEST.md` and `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation/PROJECT.md` before starting.
CRITICAL: Read-only exploration! Do NOT modify any files in the repository, and NEVER touch/checkout/modify `main`.

Task (`M1_infra_secrets` — `P0-12` & `P0-03` `docker-compose.yml`, backups, `expirar_pedidos`):
1. Read `docker-compose.yml`, `.env.example`, `.github/workflows/deploy.yml`, `autenticacion/management/commands/expirar_pedidos.py`, `frontend_project/Dockerfile`, `frontend_project/nginx.conf`.
2. Design the exact `docker-compose.yml` remediation:
   - Remove `ports: ["5433:5432"]` from `db` so PostgreSQL is NEVER exposed on `0.0.0.0:5433`.
   - Separate networks: keep `proxy-network` (external) ONLY on `frontend` and `backend` (or as needed), and put `db`, `backend`, `scheduler`, `backup` on a private internal network (`amazoniaviva-network`, `internal: true` or bridge). Verify `frontend` <-> `backend` and `backend` <-> `db` connectivity!
   - Add `HEALTHCHECK` to `db` (`pg_isready`), `backend` (matching `amazoniaviva/Dockerfile` + `SECURE_SSL_REDIRECT`), and `frontend` (`wget`/`curl` or `nginx` check).
   - Add `depends_on` with `condition: service_healthy` so `backend`, `scheduler`, and `backup` wait for `db` to be healthy.
   - Add automated `pg_dump` backup service (e.g., `postgres:15-alpine` or lightweight cron/loop running `pg_dump -Fc` to a persistent `postgres_backups` volume with rotation/retention, plus clear restore command documentation).
   - Add 1-minute scheduler service using the `backend` image (running a safe loop or `supercronic`/cron every 60s executing `python manage.py expirar_pedidos`, with `env_file: .env`, `restart: unless-stopped`, memory limit, non-root user, and `depends_on: db: condition: service_healthy`).
3. Verify compatibility with `.github/workflows/deploy.yml` (check if `deploy.yml` runs `docker compose up -d db`, `docker compose run --rm backend ...`, `docker compose up -d --build`).
4. Write `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m1_compose_cron/analysis.md` and `handoff.md`, then send a concise `send_message` to `308a5c8f-25c8-4389-b0ed-b3354831c667`.
