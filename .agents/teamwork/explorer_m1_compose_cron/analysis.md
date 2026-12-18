# Analysis: `docker-compose.yml` Remediation, Automated Backups & `expirar_pedidos` Scheduler (`M1_infra_secrets` — `P0-12` & `P0-03`)

**Summary:** The current `docker-compose.yml` exposes PostgreSQL on `0.0.0.0:5433` and attaches `db` to the external `proxy-network`, omits all `HEALTHCHECK`/`depends_on` health gating (creating a migration race in `deploy.yml`), lacks automated `pg_dump` backups, and has no scheduler for the 1-minute `expirar_pedidos` command. The remediation isolates `db`, `scheduler`, and `backup` on an internal bridge network (`amazoniaviva-network`, `internal: true`), keeps `proxy-network` strictly on `frontend` and `backend`, adds `HEALTHCHECK`s accounting for Django's `SECURE_SSL_REDIRECT` and Nginx Alpine's BusyBox `wget`, introduces a `postgres:15-alpine` `pg_dump -Fc` backup service with `postgres_backups` volume and retention, adds a non-root 1-minute `scheduler` service overriding the backend `HEALTHCHECK`, and preserves full compatibility with `.github/workflows/deploy.yml`.

---

## 1. Current State & Evidence

| File | Lines | Observed Issue | Risk / Impact |
|---|---|---|---|
| `docker-compose.yml` | 52–53 | `db` defines `ports: ["5433:5432"]` | Binds PostgreSQL directly to `0.0.0.0:5433` on the VPS host (`P0-12`) |
| `docker-compose.yml` | 62–63, 89–90 | `db` is attached to `proxy-network` (`external: true`); `amazoniaviva-network` (lines 87–88) is declared but unused | Exposes DB container on the shared reverse-proxy network |
| `docker-compose.yml` | 17–18, 24–63 | No `HEALTHCHECK` on `db`, `backend`, `frontend`; `frontend` only uses `depends_on: [backend]` without `condition: service_healthy`; `backend` has no `depends_on` on `db` | `deploy.yml:163-164` runs `docker compose up -d db` immediately followed by `migrate`, risking connection-refused errors during DB startup |
| `docker-compose.yml` | 48–63, 93–94 | Only `postgres_data` volume exists; no automated `pg_dump` service or `postgres_backups` volume | Zero automated recovery point for production data (`P0-12`) |
| `autenticacion/management/commands/expirar_pedidos.py` | 7–13 | Requires execution every minute (`help = '... ejecutar cada minuto.'`) to call `liberar_pedido(pk)` on expired `Pendiente` orders (`compras.py:116-132`) | Without a scheduler, expired pending orders permanently lock `Productos.stock` and `ReservaFecha` quotas (`P0-03`) |
| `amazoniaviva/settings.py` | 59, 116–122 | `SECURE_SSL_REDIRECT = not DEBUG`, `SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')`, `ALLOWED_HOSTS` enforced | Any HTTP healthcheck to `backend:8000` without `X-Forwarded-Proto: https` and a valid `Host` receives `301` redirect or `400 Bad Request` |
| `amazoniaviva/Dockerfile` | 1–17 | Base `python:3.12-slim` (no `curl`/`wget`); `M1` upgrades add non-root `USER` and `HEALTHCHECK` | Compose `backend` healthcheck must use Python stdlib and match `Dockerfile`; `scheduler` using `backend` image will inherit `Dockerfile`'s `HEALTHCHECK` unless explicitly overridden |
| `frontend_project/Dockerfile` & `nginx.conf` | `Dockerfile:11-18`; `nginx.conf:4-11` | `nginx:alpine` serves SPA on `listen 80;` (`127.0.0.1:80`); Alpine includes BusyBox `wget` (not `curl`) | `frontend` healthcheck should use `wget -q -O /dev/null http://127.0.0.1:80/` (IPv4 avoids `[::1]` mismatch) |
| `.env.example` | 1–25 | Defines `DATABASE_URL=postgresql://usuario:password@localhost:5432/amazoniaviva`; omits `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `BACKUP_RETENTION_DAYS` | `docker-compose.yml:55-57` requires `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`; inside Compose containers `DATABASE_URL` must target host `db`, not `localhost` |

---

## 2. Architecture & Connectivity Verification

### 2.1 Network Topology
```
[External Reverse Proxy / Internet]
               │
        (proxy-network: external)
         ┌─────┴─────┐
         ▼           ▼
   [frontend:80]  [backend:8000]   <── Outbound internet (Cloudinary, Wompi, SMTP) via proxy-network
                     │
     (amazoniaviva-network: bridge, internal: true)
         ┌───────────┼───────────┐
         ▼           ▼           ▼
     [db:5432]  [scheduler]  [backup]
```

- **`frontend` <-> `backend`:** Both sit on `proxy-network`. The SPA (`frontend_project/src/api/axios.js:3`) calls `VITE_API_URL` (`https://api.adsoproject.dev/`) through the external reverse proxy on `proxy-network` -> `backend:8000`. If `nginx.conf` ever proxies `/api/` internally, `backend:8000` is also resolvable over `proxy-network`.
- **`backend` <-> `db`:** Both sit on `amazoniaviva-network` (`internal: true`), so `backend` resolves `db:5432` privately while retaining internet egress via `proxy-network` for Cloudinary, Wompi API, and Gmail SMTP.
- **`db`, `scheduler`, `backup` isolation:** Connected ONLY to `amazoniaviva-network` (`internal: true`) with zero published `ports:`. Neither the host (`0.0.0.0:5433`) nor `proxy-network` can reach PostgreSQL, and `db`/`scheduler`/`backup` have no outbound internet access (`expirar_pedidos` -> `liberar_pedido` in `autenticacion/compras.py:116-132` only performs PostgreSQL ORM updates).

### 2.2 `HEALTHCHECK` Design & `SECURE_SSL_REDIRECT` Alignment

1. **`db` (`postgres:15-alpine`):**
   ```yaml
   healthcheck:
     test: ["CMD-SHELL", "pg_isready -h 127.0.0.1 -U \"$$POSTGRES_USER\" -d \"$$POSTGRES_DB\""]
     interval: 10s
     timeout: 5s
     retries: 5
     start_period: 20s
   ```
   - **Why `-h 127.0.0.1`:** During PostgreSQL container initialization (`docker-entrypoint.sh`), Postgres listens temporarily on the Unix socket (`/var/run/postgresql`) before opening TCP `0.0.0.0:5432`. Passing `-h 127.0.0.1` guarantees TCP readiness for `backend`, `scheduler`, and `backup`.
   - **`$$` escaping:** Prevents Compose from expanding `$POSTGRES_USER` at YAML parse time if using `env_file`, letting the container shell expand it at runtime.

2. **`backend` (`amazoniaviva/Dockerfile` parity + `SECURE_SSL_REDIRECT`):**
   - `amazoniaviva/settings.py:116,122` enables `SECURE_SSL_REDIRECT = True` when `DEBUG=false`, honoring `SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')`.
   - `amazoniaviva/settings.py:59` enforces `ALLOWED_HOSTS`.
   - `python:3.12-slim` lacks `curl`/`wget`. Using Python's stdlib `urllib.request`:
     ```yaml
     healthcheck:
       test:
         - CMD-SHELL
         - >
           python -c "import os, urllib.request;
           raw = os.environ.get('ALLOWED_HOSTS', 'localhost').split(',')[0].strip() or 'localhost';
           host = ('health.' + raw.lstrip('.')) if raw.startswith('.') else raw;
           req = urllib.request.Request('http://127.0.0.1:8000/api/categorias-paquetes/', headers={'Host': host, 'X-Forwarded-Proto': 'https'});
           resp = urllib.request.urlopen(req, timeout=5);
           assert resp.status == 200"
       interval: 30s
       timeout: 10s
       retries: 3
       start_period: 30s
     ```
   - **Why `/api/categorias-paquetes/` (or `/health/` if `explorer_m1_settings_docker` adds one):**
     - `CatalogoTours.get` (`autenticacion/views.py:598-602`) executes a write (`UPDATE`) on `GET`, so it MUST NOT be used for healthchecks.
     - `/` has no route (`404` in `amazoniaviva/urls.py`).
     - `/api/categorias-paquetes/` (`autenticacion/views.py:745-755`) is `AllowAny`, read-only, returns `200 OK` JSON (`[]` even on an empty migrated DB), and verifies both Gunicorn/Django and PostgreSQL connectivity. (If `explorer_m1_settings_docker` introduces a dedicated `/api/health/` endpoint in `amazoniaviva/urls.py`, both `amazoniaviva/Dockerfile` and `docker-compose.yml` must point to the exact same path.)

3. **`frontend` (`nginx:alpine`):**
   ```yaml
   healthcheck:
     test: ["CMD-SHELL", "wget -q -O /dev/null http://127.0.0.1:80/ || exit 1"]
     interval: 30s
     timeout: 5s
     retries: 3
     start_period: 10s
   ```
   - Uses BusyBox `wget` included in `nginx:alpine` and targets `127.0.0.1:80` (IPv4) matching `listen 80;` in `frontend_project/nginx.conf:4`.

4. **`scheduler` (`HEALTHCHECK` override):**
   - **Critical catch:** Because `scheduler` uses the `backend` image (`patrick190/amazoniaviva_backend:latest`), it inherits `amazoniaviva/Dockerfile`'s Gunicorn `HEALTHCHECK` unless overridden in `docker-compose.yml`. Since `scheduler` does not run Gunicorn on port `8000`, failing to override `healthcheck` would permanently mark `scheduler` as `unhealthy`.
   - Overriding with a `/tmp/scheduler.heartbeat` file check (updated by the loop on each run) confirms the 60s loop is actively executing as the non-root user.

---

## 3. Proposed `docker-compose.yml` Remediation

```yaml
services:
  # Frontend / Web Server
  frontend:
    container_name: amazoniaviva-frontend
    build:
      context: ./frontend_project
      dockerfile: Dockerfile
    image: patrick190/amazoniaviva_frontend:latest
    deploy:
      resources:
        limits:
          memory: 128M
        reservations:
          memory: 64M
    expose:
      - "80"
    depends_on:
      backend:
        condition: service_healthy
    healthcheck:
      test: ["CMD-SHELL", "wget -q -O /dev/null http://127.0.0.1:80/ || exit 1"]
      interval: 30s
      timeout: 5s
      retries: 3
      start_period: 10s
    networks:
      - proxy-network
    restart: unless-stopped

  # Django Application (Backend)
  backend:
    container_name: amazoniaviva-backend
    build:
      context: .
      dockerfile: amazoniaviva/Dockerfile
    image: patrick190/amazoniaviva_backend:latest
    deploy:
      resources:
        limits:
          memory: 1G
        reservations:
          memory: 512M
    env_file:
      - .env
    expose:
      - "8000"
    depends_on:
      db:
        condition: service_healthy
    healthcheck:
      test:
        - CMD-SHELL
        - >
          python -c "import os, urllib.request;
          raw = os.environ.get('ALLOWED_HOSTS', 'localhost').split(',')[0].strip() or 'localhost';
          host = ('health.' + raw.lstrip('.')) if raw.startswith('.') else raw;
          req = urllib.request.Request('http://127.0.0.1:8000/api/categorias-paquetes/', headers={'Host': host, 'X-Forwarded-Proto': 'https'});
          resp = urllib.request.urlopen(req, timeout=5);
          assert resp.status == 200"
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 30s
    networks:
      - amazoniaviva-network
      - proxy-network
    restart: unless-stopped

  # 1-Minute Scheduler (expirar_pedidos)
  scheduler:
    container_name: amazoniaviva-scheduler
    build:
      context: .
      dockerfile: amazoniaviva/Dockerfile
    image: patrick190/amazoniaviva_backend:latest
    command:
      - sh
      - -c
      - |
        trap 'exit 0' TERM INT
        echo "[scheduler] Starting expirar_pedidos loop (60s interval)..."
        while true; do
          python manage.py expirar_pedidos || echo "[scheduler] ERROR executing expirar_pedidos at $$(date -u +%Y-%m-%dT%H:%M:%SZ)" >&2
          touch /tmp/scheduler.heartbeat
          sleep 60 &
          wait $$!
        done
    env_file:
      - .env
    depends_on:
      db:
        condition: service_healthy
    healthcheck:
      test: ["CMD-SHELL", "find /tmp/scheduler.heartbeat -mmin -3 | grep -q ."]
      interval: 60s
      timeout: 5s
      retries: 3
      start_period: 30s
    deploy:
      resources:
        limits:
          memory: 256M
        reservations:
          memory: 64M
    security_opt:
      - no-new-privileges:true
    cap_drop:
      - ALL
    networks:
      - amazoniaviva-network
    restart: unless-stopped

  # Automated PostgreSQL Backup (pg_dump -Fc + retention)
  backup:
    image: postgres:15-alpine
    container_name: amazoniaviva-backup
    command:
      - sh
      - -c
      - |
        set -eu
        trap 'exit 0' TERM INT
        export PGPASSWORD="$${POSTGRES_PASSWORD}"
        mkdir -p /backups
        RETENTION_DAYS="$${BACKUP_RETENTION_DAYS:-14}"
        INTERVAL_SECS="$${BACKUP_INTERVAL_SECONDS:-86400}"
        while true; do
          TS=$$(date -u +%Y%m%dT%H%M%SZ)
          TARGET="/backups/amazoniaviva_$${TS}.dump"
          TMP="$${TARGET}.tmp"
          echo "[backup] Starting pg_dump at $${TS}..."
          if pg_dump -h db -p 5432 -U "$$POSTGRES_USER" -d "$$POSTGRES_DB" -Fc -Z 6 -f "$$TMP" && [ -s "$$TMP" ]; then
            mv "$$TMP" "$$TARGET"
            echo "[backup] Completed $${TARGET} ($$(du -h "$$TARGET" | cut -f1))"
            find /backups -type f -name 'amazoniaviva_*.dump' -mtime +"$${RETENTION_DAYS}" -delete
          else
            rm -f "$$TMP"
            echo "[backup] ERROR: pg_dump failed at $${TS}" >&2
          fi
          sleep "$${INTERVAL_SECS}" &
          wait $$!
        done
    env_file:
      - .env
    volumes:
      - postgres_backups:/backups
    depends_on:
      db:
        condition: service_healthy
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -h db -p 5432 -U \"$$POSTGRES_USER\" -d \"$$POSTGRES_DB\" && [ -d /backups ]"]
      interval: 60s
      timeout: 5s
      retries: 3
      start_period: 20s
    deploy:
      resources:
        limits:
          memory: 256M
        reservations:
          memory: 64M
    security_opt:
      - no-new-privileges:true
    networks:
      - amazoniaviva-network
    restart: unless-stopped

  # PostgreSQL Database (Internal Only — NO host ports)
  db:
    image: postgres:15-alpine
    container_name: amazoniaviva_db
    restart: unless-stopped
    environment:
      - POSTGRES_DB=${POSTGRES_DB}
      - POSTGRES_USER=${POSTGRES_USER}
      - POSTGRES_PASSWORD=${POSTGRES_PASSWORD}
    env_file:
      - .env
    volumes:
      - postgres_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -h 127.0.0.1 -U \"$$POSTGRES_USER\" -d \"$$POSTGRES_DB\""]
      interval: 10s
      timeout: 5s
      retries: 5
      start_period: 20s
    deploy:
      resources:
        limits:
          memory: 512M
        reservations:
          memory: 128M
    networks:
      - amazoniaviva-network

networks:
  amazoniaviva-network:
    driver: bridge
    internal: true
  proxy-network:
    external: true

volumes:
  postgres_data:
  postgres_backups:
```

### Design Notes on Specific Choices
1. **Why `sh` loop with `trap` + `wait` instead of `cron`/`supercronic`:**
   - Standard Debian `cron` requires root privileges, does not preserve container `.env` variables, and adds packages to `amazoniaviva/Dockerfile`.
   - The `sh` loop runs natively as the non-root `USER` configured in `amazoniaviva/Dockerfile`, inherits `.env` directly, prevents overlapping runs if a batch takes >60s, avoids stale DB connections (fresh `manage.py` process per run, ~0 MB idle RAM between runs), handles `SIGTERM` immediately via `sleep 60 & wait $$!`, and logs straight to `docker compose logs -f scheduler`.
2. **Why `$$` in inline `docker-compose.yml` scripts:**
   - Docker Compose interpolates `$VAR` and `${VAR}` against host/`.env` before launching the container. Runtime shell variables inside `command:` / `healthcheck:` (`$$TS`, `$$TARGET`, `$$POSTGRES_USER`, `$$!`) MUST be escaped as `$$` so Compose passes `$TS` etc. literally into the container shell.
3. **Why `cap_drop: [ALL]` was NOT added to `backup` or can be tested:**
   - Wait: `backup` writes to a named volume `/backups` owned by `root` unless `chown`ed. Keeping `backup` without `cap_drop: ALL` (or dropping non-storage caps while keeping `DAC_OVERRIDE`/`FOWNER` if needed, or keeping `no-new-privileges: true`) ensures `mkdir -p /backups` and `mv`/`find` never hit `EACCES` on existing or fresh Docker named volumes. `scheduler` only writes `/tmp/scheduler.heartbeat` (`/tmp` is `1777`), so `cap_drop: [ALL]` + `no-new-privileges:true` is completely safe on `scheduler` as non-root `USER`.

---

## 4. Compatibility with `.github/workflows/deploy.yml`

Tracing `.github/workflows/deploy.yml:161-170` step by step:

| Step in `deploy.yml` | Command | Behavior with Remediated `docker-compose.yml` |
|---|---|---|
| Line 162 | `docker compose pull` | Pulls `patrick190/amazoniaviva_frontend:latest`, `patrick190/amazoniaviva_backend:latest` (used by `backend` & `scheduler`), and `postgres:15-alpine` (`db` & `backup`). Compatible. |
| Line 163 | `docker compose up -d db` | Starts `db` on `amazoniaviva-network` with `HEALTHCHECK`. Compatible (and no longer exposes `5433`). |
| Line 164 | `docker compose run --rm backend python manage.py migrate --noinput` | Docker Compose v2 `run` evaluates `backend.depends_on.db.condition: service_healthy`, waiting until `pg_isready -h 127.0.0.1` succeeds before running migrations! Fixes the previous startup race condition. |
| Line 165 | `docker compose run --rm backend python manage.py seed_estandar_paquetes` | Connects to `db:5432` over `amazoniaviva-network`. Compatible. |
| Line 168 | `docker compose up -d --build` | Builds/starts `db` (healthy) -> `backend` (healthy), `scheduler`, `backup` -> `frontend` (healthy). All 5 services converge cleanly. |
| Line 169 | `docker compose exec -T backend python manage.py check --deploy --tag security --fail-level WARNING` | Executes against running healthy `backend` container. Compatible. |
| Line 170 | `docker image prune -f` | Unchanged. |

**Prerequisite for VPS `.env` & `.env.example`:**
- `.env` on the VPS MUST define `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` (already referenced by `docker-compose.yml:55-57`), and `DATABASE_URL` MUST use host `db` (e.g. `postgresql://usuario:password@db:5432/amazoniaviva`) rather than `localhost`.
- `.env.example` (planned for `M6a` or `M1`) should document `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `BACKUP_RETENTION_DAYS`, `BACKUP_INTERVAL_SECONDS`, and clarify `@db:5432` for Docker Compose deployments.

---

## 5. Backup Verification & Restore Procedure (Runbook Snippet)

### List & Verify Backups
```bash
# List available backups in the persistent volume
docker compose exec -T backup ls -lh /backups

# Trigger an immediate manual backup (e.g., before risky migrations)
docker compose exec -T backup sh -c 'pg_dump -h db -p 5432 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc -Z 6 -f "/backups/manual_$(date -u +%Y%m%dT%H%M%SZ).dump"'

# Verify archive integrity without modifying DB
docker compose exec -T backup pg_restore --list /backups/amazoniaviva_<TIMESTAMP>.dump | head -n 30
```

### Restore Procedure (`pg_restore` into `db`)
```bash
# 1. Stop application writers so no connections or mutations occur during restore
docker compose stop backend scheduler

# 2. Take a safety snapshot of current DB state before overwriting (optional but recommended)
docker compose exec -T backup sh -c 'pg_dump -h db -p 5432 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc -Z 6 -f "/backups/pre_restore_$(date -u +%Y%m%dT%H%M%SZ).dump"'

# 3. Restore into PostgreSQL (using --clean --if-exists inside a single transaction)
docker compose exec -T backup sh -c 'pg_restore -h db -p 5432 -U "$POSTGRES_USER" -d "$POSTGRES_DB" --clean --if-exists --no-owner --no-privileges --single-transaction /backups/amazoniaviva_<TIMESTAMP>.dump'

# 4. Restart services and verify health + Django checks
docker compose start backend scheduler
docker compose ps
docker compose exec -T backend python manage.py check --deploy --tag security --fail-level WARNING
```

> **Disaster Recovery Note:** `postgres_backups` resides on the VPS host's Docker volume directory. To protect against full VPS disk loss, replicate `/backups` off-host daily (e.g., `rclone sync` to S3/B2 or `rsync`/Borg over SSH from a read-only mount or `docker cp` cron on the host).
