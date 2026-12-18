# Baseline Remediation Report — Amazonia Viva

- **Timestamp (UTC)**: 2026-11-20T23:08:30Z
- **Working Branch**: `docs/mej-005-pagos` (`5a6ba920cc6c105ab5851c0b534e17f3736f7ae8`)
- **`main` Branch (untouched)**: `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (`tag: v5.28.1`, `origin/main`)
- **Version Check (`python3 scripts/versionamiento.py check`)**: `Versión consistente: 5.28.1` (exit code 0)

---

## 1. Git State & Migrations

- `git rev-parse --abbrev-ref HEAD`: `docs/mej-005-pagos`
- `git rev-parse HEAD`: `5a6ba920cc6c105ab5851c0b534e17f3736f7ae8`
- `git rev-parse main`: `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`
- `git diff --name-status main..HEAD`:
  - `M documentacion/plan-mejoras-sistema.md`
- `git status --short`:
  - `?? .agents/` (repository working tree is otherwise clean)
- **Latest migration in `autenticacion/migrations/`**: `0019_ubicacion_compartida.py` (sequence `0001_initial.py` through `0019_ubicacion_compartida.py`, including merge migration `0009_merge_0006_turista_foto_portada_0008_items_cantidad.py`).

### Tracked Test, Seed, Database, and Scratch Files (`git ls-files`)

| File / Path | Size | Tracked in Git? | Excluded in `.gitignore`? | Excluded in `.dockerignore`? | Notes |
|---|---:|:---:|:---:|:---:|---|
| `db.sqlite3` | 1.1 MB | Yes | Yes (line 8) | Yes (`*.sqlite3`, line 9) | Tracked despite `.gitignore`; needs `git rm` / `git rm --cached`. |
| `create_test_users.py` | 4.0 KB | Yes | No | No | Hardcoded password `pac131pap`; creates/overwrites passwords for 20 `@test.com` agencies and 50 tourists. Included in Docker image (`COPY . .`). |
| `create_test_products.py` | 3.7 KB | Yes | No | No | Hardcoded provider `proveer@gmail.com` / `pac131pap`; seeds 18 products. Included in Docker image. |
| `update_test_products.py` | 3.8 KB | Yes | No | No | Mutates `proveer@gmail.com` info, ratings, dummy `ProductoImagen`. Included in Docker image. |
| `enrich_extra_attributes.py` | 2.1 KB | Yes | No | No | Mutates `Categorias` and `Productos` for `proveer@gmail.com`. Included in Docker image. |
| `autenticacion/management/commands/reservar_hoy.py` | 4.5 KB | Yes | No | No | Management command inside `autenticacion/`; directly tested by `autenticacion/tests.py:1362-1384`. |
| `temp_views_0891f6b.py` | 172 KB | Yes | No | Yes (`temp_views_*.py`, line 12) | Tracked snapshot/temp file in repo root. |
| `scratch/` (9 files) | — | Yes | No | Yes (`scratch`, line 10) | `extract_changelog.py`, `refactor_views.py`, `test_axios.js`, `test_upload.py`, `test_zip.py`, `ux-form-audit/{before-desktop.png,before-mobile.png,before-report.json,before-tablet.png}`. |
| `autenticacion/tests.py` | 77 KB | Yes | No | No | Main Django test suite. |
| `tests/test_versionamiento.py` | — | Yes | No | No | Versioning script unit tests. |

*(No external references to `create_test_users`, `create_test_products`, `update_test_products`, `enrich_extra_attributes`, or `temp_views_0891f6b` were found in code/CI/docs via grep.)*

---

## 2. `reservar_hoy.py` and `ReservarHoyCommandTests` Coupling

- **File**: `autenticacion/management/commands/reservar_hoy.py` (lines 1–95)
  - Hardcoded defaults at lines 12–14:
    - `CORREOS = ['karolquesada76@gmail.com', 'ortizpatrick750@gmail.com']` (personal Gmail addresses in source)
    - `PAQUETE = 'Caminata Ancestral Tikuna - Amazonia E'`
    - `AGENCIA = 'amazoniaexpeditions@test.com'`
  - `_crear_reserva` (lines 83–94) creates `Venta(estado='Completado', estado_pago='Simulado', ...)`, `Detalles_Venta(estado='Confirmado')`, and `ReservaFecha`.
- **Tests**: `autenticacion/tests.py` lines 1362–1385 (`ReservarHoyCommandTests`):
  - `test_crea_una_reserva_para_hoy_por_turista_y_es_idempotente` (lines 1370–1375)
  - `test_dry_run_no_escribe` (lines 1377–1379)
  - `test_falla_si_un_correo_no_es_turista` (lines 1381–1384)
  - Calls `call_command('reservar_hoy', correos=[...], paquete='Selva', agencia=self.agencia.email, ...)` using `fixtures()`.
- **Implication for Wave 1**: Untracking/removing `autenticacion/management/commands/reservar_hoy.py` will break `ReservarHoyCommandTests` in `autenticacion/tests.py` unless `ReservarHoyCommandTests` is updated/removed alongside it (or `reservar_hoy.py` is kept only outside production image/paths with tests adjusted accordingly). Note `ORIGINAL_REQUEST.md` Acceptance Criteria line 53 requires `reservar_hoy.py` not be tracked by Git (`git ls-files`) nor included in the production Docker image.

---

## 3. Infrastructure, Docker, Ignore, Nginx, and CI/CD Inspection

### `.gitignore` (14 lines)
- Ignores `venv/`, `env/`, `.venv/`, `.env`, `.env.*` (`!.env.example`), `.DS_Store`, `Thumbs.db`, `__pycache__`, `db.sqlite3`, `frontend_project/dist/`, `frontend_project/node_modules/`.
- Missing patterns if artifacts are meant to stay ignored locally: `scratch/`, `temp_views_*.py`, `.agents/`.

### `.dockerignore` (14 lines)
- Excludes `.git`, `.env`, `.env.*`, `!.env.example`, `venv`, `.venv`, `**/node_modules`, `**/__pycache__`, `*.sqlite3`, `scratch`, `output.txt`, `temp_views_*.py`, `frontend_project/dist`.
- Does **not** exclude `create_test_*.py`, `update_test_products.py`, `enrich_extra_attributes.py`, `.agents`, `documentacion`, `tests`.

### `amazoniaviva/Dockerfile` (17 lines)
- `FROM python:3.12-slim`, installs `libpq-dev`, `pip install --no-cache-dir -r requirements.txt`, `COPY . .`.
- `CMD ["gunicorn", "--bind", "0.0.0.0:8000", "amazoniaviva.wsgi:application"]`.
- **Gaps vs Wave 1 criteria**:
  - No `collectstatic` step.
  - No Gunicorn `--workers` or `--timeout` configured (defaults to 1 worker, 30s timeout).
  - Runs as `root` (no `USER` directive).
  - No `HEALTHCHECK` instruction.

### `docker-compose.yml` (94 lines)
- `frontend`: `patrick190/amazoniaviva_frontend:latest`, `expose: ["80"]`, `depends_on: [backend]`, memory limit `128M`, network `proxy-network` (external).
- `backend`: `patrick190/amazoniaviva_backend:latest`, `env_file: [.env]`, `expose: ["8000"]`, memory limit `1G`, network `proxy-network`.
  - No `depends_on` on `db` (with `condition: service_healthy`), no `HEALTHCHECK`.
- `db`: `postgres:15-alpine`, `ports: ["5433:5432"]` (**exposed on `0.0.0.0:5433`**), `volumes: [postgres_data:/var/lib/postgresql/data]`, `env_file: [.env]`, network `proxy-network`.
  - No `HEALTHCHECK`.
- **Missing services/jobs**: No automated `pg_dump` backup service/cron and no 1-minute scheduler/cron for `python manage.py expirar_pedidos`.

### `frontend_project/Dockerfile` (19 lines)
- Builder (`node:20-slim`): uses `RUN npm install` (line 6) instead of `npm ci`, then `RUN npm run build`.
- Runtime (`nginx:alpine`): copies `/app/dist` and `nginx.conf` to `/etc/nginx/conf.d/default.conf`, exposes `80`.

### `frontend_project/nginx.conf` (23 lines)
- Basic SPA routing (`try_files $uri $uri/ /index.html;` for `/`, `try_files $uri =404;` for `/assets/`, `error_page 500 502 503 504 /50x.html`).
- **Missing hardening**: security headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`, CSP), `server_tokens off;`, gzip compression, cache-control headers on hashed `/assets/`, `client_max_body_size` / method restrictions.

### `.github/workflows/deploy.yml` (171 lines)
- **Triggers (lines 5–13)**:
  - `push` on `codex/mej-003-estandar-paquetes`
  - `workflow_run` (`Version Bump on Merge` completed on `main`)
  - `workflow_dispatch`
- **Branch guard (lines 78–84)**: allows `main|codex/mej-003-estandar-paquetes`.
- **`verify` job**: Postgres 16 service, Python 3.12, Node 24, runs `versionamiento.py check`, `test_versionamiento.py`, `manage.py check`, `makemigrations --check --dry-run`, `manage.py test autenticacion --noinput`, `DEBUG=false python manage.py check --deploy --tag security --fail-level WARNING`, and `npm ci && npm run build` in `frontend_project`.
- **`build-and-deploy` job**: builds & pushes `:latest` backend/frontend images to Docker Hub, SSHs to VPS, updates git checkout to `$RELEASE_SHA`, runs `docker compose pull`, `up -d db`, `migrate --noinput`, `seed_estandar_paquetes`, `up -d --build`, `check --deploy`, `docker image prune -f`.

---

## 4. Available Runtimes & Local Execution Capability

| Tool | Status | Details |
|---|---|---|
| `python` / `python3` | Available | `/usr/bin/python3` (`Python 3.14.9`) |
| `django` (in `python3`) | **Not installed** | `No module named django`; no local `venv`/`.venv`/`pyenv`/`virtualenv` found |
| `pip` / `uv` | **Not installed** | Not found in PATH |
| `node` / `npm` | **Not installed** | Not found in PATH; `~/.nvm` absent |
| `docker` | **Not installed** | Not found in PATH |
| `psql` | **Not installed** | Not found in PATH |
| `scripts/versionamiento.py check` | **Passed** | `Versión consistente: 5.28.1` |

**Impact on local validation**: `python3 scripts/versionamiento.py check` (and stdlib `unittest` for `tests/test_versionamiento.py`) can run locally. Django checks (`manage.py check`, `makemigrations --check --dry-run`, `manage.py test autenticacion`), frontend builds (`npm ci && npm run build`), and Docker builds cannot run in this environment unless runtimes/dependencies are provisioned or verified in CI (`deploy.yml`).
