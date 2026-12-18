# Handoff — `explorer_m1_compose_cron` (`M1_infra_secrets`: `P0-12` & `P0-03` infra)

**Type:** Hard Handoff  
**Full Design & Proposed `docker-compose.yml`:** `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m1_compose_cron/analysis.md`

---

## 1. Observation

Direct read-only file and git inspections on working branch `docs/mej-005-pagos` (`5a6ba920cc6c105ab5851c0b534e17f3736f7ae8`; `main` untouched at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`):

1. **`docker-compose.yml` (`1–94`):**
   - `db` (`postgres:15-alpine`, lines `48–63`) publishes `ports: ["5433:5432"]` (lines `52–53`) and joins `networks: [proxy-network]` (lines `62–63`).
   - `amazoniaviva-network` (`driver: bridge`, lines `87–88`) is declared but unused by any service; `proxy-network` (`external: true`, lines `89–90`) is attached to all 3 services (`frontend`, `backend`, `db`).
   - `frontend` (`17–18`) has `depends_on: [backend]` without `condition: service_healthy`; `backend` (`24–46`) has no `depends_on` on `db`. Neither `frontend`, `backend`, nor `db` has a `healthcheck`.
   - `volumes` (`93–94`) defines only `postgres_data:`; no `backup` service or `postgres_backups` volume exists.
   - No scheduler/cron service exists for `expirar_pedidos`.
2. **`autenticacion/management/commands/expirar_pedidos.py` (`1–14`) & `autenticacion/compras.py` (`115–132`):**
   - `expirar_pedidos` (`help = 'Libera inventario y cupos de pedidos pendientes vencidos; ejecutar cada minuto.'`) filters `Venta.objects.filter(estado_pago='Pendiente', vence_en__lte=timezone.now())` and calls `liberar_pedido(pk)`, which performs PostgreSQL ORM updates inside `@transaction.atomic` (no Cloudinary/Wompi/SMTP calls).
3. **`amazoniaviva/settings.py` (`59, 116–122, 149–158, 227–249`) & `amazoniaviva/Dockerfile` (`1–17`):**
   - `ALLOWED_HOSTS` defaults to `localhost,127.0.0.1,api.adsoproject.dev`.
   - `SECURE_SSL_REDIRECT = not DEBUG` and `SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')`.
   - `amazoniaviva/Dockerfile` uses `python:3.12-slim` (no `curl`/`wget`) and `M1` upgrades add non-root `USER` + `HEALTHCHECK`.
   - `autenticacion/views.py:598–602`: `CatalogoTours.get` performs an `UPDATE` query on `GET`, whereas `CategoriaPaqueteListView` (`/api/categorias-paquetes/`, `views.py:745–755`) is `AllowAny`, read-only, and returns `200 OK` JSON even when empty.
4. **`frontend_project/Dockerfile` (`11–18`), `frontend_project/nginx.conf` (`4–11`), `frontend_project/src/api/axios.js` (`3`):**
   - `nginx:alpine` listens on port `80` (`listen 80;`, IPv4) and includes BusyBox `wget`. The SPA calls `VITE_API_URL` (`https://api.adsoproject.dev/`) via the external reverse proxy on `proxy-network`.
5. **`.github/workflows/deploy.yml` (`161–170`) & `.env.example` (`1–25`):**
   - `deploy.yml` executes: `docker compose pull`, `docker compose up -d db`, `docker compose run --rm backend python manage.py migrate --noinput`, `docker compose run --rm backend python manage.py seed_estandar_paquetes`, `docker compose up -d --build`, `docker compose exec -T backend python manage.py check --deploy --tag security --fail-level WARNING`, `docker image prune -f`.
   - `.env.example:7` sets `DATABASE_URL=postgresql://usuario:password@localhost:5432/amazoniaviva` and omits `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` referenced by `docker-compose.yml:55–57`.

---

## 2. Logic Chain

1. Removing `ports: ["5433:5432"]` from `db` and moving `db` exclusively to `amazoniaviva-network` (`driver: bridge`, `internal: true`) eliminates host-level (`0.0.0.0:5433`) and `proxy-network` exposure while keeping `db:5432` reachable by `backend`, `scheduler`, and `backup` (Obs. 1).
2. Keeping `proxy-network` on `frontend` and `backend` preserves external reverse-proxy routing (`frontend:80`, `backend:8000`), `frontend` <-> `backend` resolution, and `backend` outbound internet access (Cloudinary/Wompi/SMTP), while connecting `backend` to `amazoniaviva-network` gives it private `db:5432` access (Obs. 1, 4).
3. Using `pg_isready -h 127.0.0.1 -U "$$POSTGRES_USER" -d "$$POSTGRES_DB"` on `db` tests TCP readiness (avoiding false positives from Postgres's init-time Unix socket) and enables `depends_on: db: condition: service_healthy` on `backend`, `scheduler`, and `backup` — which also fixes the `up -d db` -> `run --rm backend ... migrate` startup race in `deploy.yml:163–164` (Obs. 1, 5).
4. Because `SECURE_SSL_REDIRECT = not DEBUG` triggers a `301` redirect on plain HTTP healthchecks, `backend`'s Python stdlib `HEALTHCHECK` (`urllib.request`) must send `X-Forwarded-Proto: https` and a `Host` derived from `ALLOWED_HOSTS` against a read-only `AllowAny` endpoint (`/api/categorias-paquetes/`, or `/api/health/` if added in `M1`) rather than `CatalogoTours.get` which mutates DB rows on `GET` (Obs. 3).
5. Because `scheduler` reuses `patrick190/amazoniaviva_backend:latest`, it will inherit `amazoniaviva/Dockerfile`'s Gunicorn `HEALTHCHECK` and fail unless `docker-compose.yml` overrides `healthcheck` on `scheduler` (e.g., `/tmp/scheduler.heartbeat` freshness check). Running `python manage.py expirar_pedidos` in a `sh` loop with `trap 'exit 0' TERM INT` + `sleep 60 & wait $$!` works as the non-root `USER` without installing `cron`, avoids stale DB connections, prevents overlapping executions, and requires no external network access (Obs. 2, 3).
6. Adding a `backup` service (`postgres:15-alpine`) on `amazoniaviva-network` running atomic `pg_dump -Fc -Z 6` writes to `postgres_backups:/backups` with configurable retention (`BACKUP_RETENTION_DAYS`, default 14) gives automated recovery points and matches the documented `pg_restore` procedure (Obs. 1, 5).
7. Every step in `deploy.yml:162–170` uses standard `docker compose` commands compatible with all 5 services (`frontend`, `backend`, `scheduler`, `backup`, `db`), provided `.env` on the VPS sets `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, and `DATABASE_URL` pointing to `@db:5432` (Obs. 5).

---

## 3. Caveats

- **Runtime not executed locally:** `docker` / `docker compose` was not executed in this read-only exploration; live Compose parsing (`docker compose config`) and container health convergence must be verified during implementation/CI.
- **Healthcheck path coordination with `amazoniaviva/Dockerfile`:** `explorer_m1_settings_docker` is designing `amazoniaviva/Dockerfile` in parallel. Implementer must ensure the `backend` `HEALTHCHECK` URL path in `amazoniaviva/Dockerfile` and `docker-compose.yml` are identical (`/api/categorias-paquetes/` or a newly added `/api/health/` endpoint).
- **Non-root `USER` in `scheduler`:** `scheduler` inherits the non-root `USER` from `amazoniaviva/Dockerfile` (or can explicitly match its username/UID if needed). It assumes `expirar_pedidos` needs write access only to PostgreSQL and `/tmp` (for `scheduler.heartbeat`), not `/app`.
- **`.env.example` / VPS `.env` alignment:** Existing `.env.example` omits `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `BACKUP_RETENTION_DAYS`, and uses `@localhost:5432` in `DATABASE_URL`; this should be updated in `M1` or `M6a` and verified in the VPS `.env`.
- **Off-host backups:** `postgres_backups` is a local Docker named volume; full VPS disk-loss resilience still requires off-host replication (`rclone`/SSH sync) documented in the runbook.

---

## 4. Conclusion

Implement the remediated `docker-compose.yml` specified in `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m1_compose_cron/analysis.md` (Section 3):
- Remove `ports: ["5433:5432"]` from `db` and restrict `db`, `scheduler`, and `backup` to `amazoniaviva-network` (`internal: true`), keeping `proxy-network` (`external: true`) solely on `frontend` and `backend`.
- Add `HEALTHCHECK` to `db` (`pg_isready -h 127.0.0.1`), `backend` (Python `urllib.request` with `X-Forwarded-Proto: https` + `ALLOWED_HOSTS` `Host`, synchronized with `amazoniaviva/Dockerfile`), `frontend` (BusyBox `wget -q -O /dev/null http://127.0.0.1:80/`), `scheduler` (heartbeat override), and `backup`.
- Enforce `depends_on` with `condition: service_healthy` from `backend`, `scheduler`, and `backup` -> `db`, and from `frontend` -> `backend`.
- Add the `scheduler` service (`patrick190/amazoniaviva_backend:latest`, non-root `USER`, 256M limit, `restart: unless-stopped`, 60s `expirar_pedidos` loop) and the `backup` service (`postgres:15-alpine`, daily `pg_dump -Fc -Z 6` to `postgres_backups`, 14-day retention) along with the `pg_restore` procedure in `documentacion/`/`README.md`.

---

## 5. Verification Method

After applying the changes in `M1` implementation:
1. **Compose syntax & schema check (no secrets leaked):**
   ```bash
   docker compose --env-file .env.example config --quiet
   ```
   (With dummy `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` exported if not in `.env.example` yet.)
2. **Network & port lock-down verification:**
   ```bash
   docker compose up -d
   docker compose ps
   ss -tulpn | grep 5433   # Must return empty (no host listener on 5433)
   docker inspect amazoniaviva_db --format '{{json .NetworkSettings.Networks}}'   # Must show ONLY amazoniaviva-network
   ```
3. **Healthcheck & `deploy.yml` flow verification:**
   ```bash
   docker compose run --rm backend python manage.py migrate --noinput
   docker compose exec -T backend python manage.py check --deploy --tag security --fail-level WARNING
   docker compose logs --tail=20 scheduler   # Must show "Pedidos liberados: ..." every 60s
   docker compose exec -T backup ls -lh /backups
   docker compose exec -T backup sh -c 'pg_restore --list "$(ls -t /backups/amazoniaviva_*.dump | head -n1)" | head -n 20'
   ```
4. **Git & `main` branch safety verification:**
   ```bash
   git rev-parse main   # Must equal 8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7
   ```
