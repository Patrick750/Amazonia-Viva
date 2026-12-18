# Hard Handoff Report — `explorer_m6a_2` (`M6a_p1_backend_ops`)

**Handoff Type:** Hard  
**Scope:** Wave 3 Step a (`M6a_p1_backend_ops`) — `frontend_project/nginx.conf`, `frontend_project/Dockerfile`, `.github/workflows/deploy.yml`, `seed_categorias_productos.py` & management commands, and M1 Carry-Forwards (`.env.example`, `git ls-files`).  
**Repository State:** Active branch `docs/mej-005-pagos`; `main` untouched at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`; read-only exploration (zero repository source/config files modified).

---

## 1. Observation

### 1.1 `frontend_project/nginx.conf` (Lines 1–23)
Observed verbatim (`frontend_project/nginx.conf:1-23`):
```nginx
1: include /etc/nginx/mime.types;
2: 
3: server {
4:     listen 80;
5:     server_name localhost;
6: 
7:     location / {
8:         root /usr/share/nginx/html;
9:         index index.html index.htm;
10:         try_files $uri $uri/ /index.html;
11:     }
12: 
13:     location /assets/ {
14:         root /usr/share/nginx/html;
15:         try_files $uri =404;
16:     }
17: 
18:     error_page 500 502 503 504 /50x.html;
19:     location = /50x.html {
20:         root /usr/share/nginx/html;
21:     }
22: }
```
- Missing `server_tokens off;`, `gzip` directives, `client_max_body_size`, security headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`, `Content-Security-Policy`), dotfile blocking (`location ~ /\.(?!well-known)`), and PWA/SPA `Cache-Control` rules (`index.html`, `/sw.js`, `/manifest.webmanifest` vs immutable `/assets/`).
- External origins actively used by `frontend_project/src/` and `frontend_project/public/sw.js` (confirmed via `grep` and `view_file`):
  - API: `import.meta.env.VITE_API_URL || 'https://api.adsoproject.dev/'` (`frontend_project/src/api/axios.js:3`).
  - Maps & Geocoding: `https://tile.openstreetmap.org`, `https://{s}.tile.openstreetmap.org` (`frontend_project/src/config/mapa.js:6`, `formulario.vue:503`, `detalle-paquete.vue:169`, `sw.js:81`), `https://nominatim.openstreetmap.org` (`formulario.vue:559,636`).
  - Geolocation API: `navigator.geolocation` used in `formulario.vue:567`, `useGrabacion.js:110`, `useMiUbicacion.js:38`, `diagnosticoUbicacion.js:7` — requires `geolocation=(self)` in `Permissions-Policy`.
  - Styles/Fonts/Images: `https://fonts.googleapis.com` & `https://fonts.gstatic.com` (`home.vue:514`, `catalogo.vue:656`, `mis-productos.vue:620`, `VentasProveedor.vue:874`), Cloudinary / Unsplash / `unpkg.com` Leaflet markers / `transparenttextures.com` / `via.placeholder.com` (`img-src 'self' data: blob: https:`).
  - Payments: Wompi checkout is external redirect (`https://checkout.wompi.co/`, `pago.vue:42`).
- `docker-compose.yml:15-25` exposes port `"80"` and healthchecks `http://127.0.0.1:80/`.

### 1.2 `frontend_project/Dockerfile` (Lines 1–19)
Observed verbatim (`frontend_project/Dockerfile:1-19`):
```dockerfile
1: FROM node:20-slim AS builder
2: 
3: WORKDIR /app
4: 
5: COPY package*.json .
6: RUN npm install
7: 
8: COPY . .
9: RUN npm run build
10: 
11: FROM nginx:alpine
12: 
13: COPY --from=builder /app/dist /usr/share/nginx/html
14: COPY nginx.conf /etc/nginx/conf.d/default.conf
15: 
16: EXPOSE 80
17: 
18: CMD ["nginx", "-g", "daemon off;"]
```
- Line 1 vs `frontend_project/package.json:28-30` (`"engines": { "node": "^20.19.0 || >=22.12.0" }`) and `deploy.yml:103` (`node-version: '24'`): `node:22-slim` (or `node:22-alpine`) satisfies `>=22.12.0`.
- Line 6 uses `npm install` instead of `npm ci` (`frontend_project/package-lock.json` is present, lockfile v3).
- No `ARG VITE_*` declarations for Vite build-time env vars. All `import.meta.env.VITE_*` references observed in `frontend_project/src/`:
  - `VITE_API_URL` (`src/api/axios.js:3`)
  - `VITE_SOCIAL_INSTAGRAM`, `VITE_SOCIAL_FACEBOOK`, `VITE_SOCIAL_YOUTUBE` (`src/components/footer.vue:113-115`)
  - `VITE_CORPORATE_LEGAL_NAME`, `VITE_CORPORATE_NIT`, `VITE_CORPORATE_RNT`, `VITE_SUPPORT_EMAIL`, `VITE_PRIVACY_EMAIL`, `VITE_SUPPORT_PHONE`, `VITE_CORPORATE_CITY` (`src/composables/useConfigLegal.js:21-27`)
- Runtime stage (`nginx:alpine`) runs as `root` and has no `HEALTHCHECK`.
- `docker-compose.yml:3-28` expects `frontend` to listen on port `80` (`expose: - "80"`, `healthcheck: wget -q -O /dev/null http://127.0.0.1:80/ || exit 1`), and `docker-compose.yml` is outside `M6a` ownership.

### 1.3 `.github/workflows/deploy.yml` (Lines 1–171)
Observed key lines:
- Lines 5–13: triggers on `push.branches: [codex/mej-003-estandar-paquetes]`, `workflow_run` (`Version Bump on Merge`, `branches: [main]`), and `workflow_dispatch`.
- Lines 78–84: `case "$DEPLOY_BRANCH" in main|codex/mej-003-estandar-paquetes)` permits temporary branch `codex/mej-003-estandar-paquetes`.
- Action tags currently unpinned to commit SHAs:
  - `actions/download-artifact@v4` (line 56)
  - `actions/checkout@v4` (lines 88, 116)
  - `actions/setup-python@v5` (line 91)
  - `actions/setup-node@v4` (line 101)
  - `docker/login-action@v3` (line 122)
  - `docker/build-push-action@v5` (lines 129, 138)
  - `appleboy/ssh-action@master` (line 146 — mutable branch!)
- Lines 134 & 142: tag only `:latest`; frontend build (lines 138–142) passes no `build-args` for `VITE_*`.
- Lines 157–170 (VPS SSH script):
  - Checks out `$RELEASE_SHA` on `$DEPLOY_BRANCH`, then runs `docker compose pull` (line 162), `docker compose up -d db` (line 163, without `--wait`), `migrate --noinput` (line 164, **no pre-deploy `pg_dump` backup!**), `seed_estandar_paquetes` only (line 165, missing `seed_groups`, `seed_actividades`, `seed_categorias_paquetes`, `seed_categorias_productos`), and `docker compose up -d --build` (line 168 — `--build` rebuilds on the VPS after `pull`, breaking CI artifact immutability!).
- Verified interaction with `.github/workflows/version-on-merge.yml` & `scripts/versionamiento.py:187-189`: `Version Bump on Merge` writes `versioned-sha.txt` artifact containing `git rev-parse HEAD` on `main`.
- Verified `amazoniaviva/Dockerfile:23-24`: `collectstatic --noinput` already runs during backend image build, and `docker-compose.yml:31-66` defines no persistent volume for `/app/staticfiles`.

### 1.4 `autenticacion/management/commands/seed_categorias_productos.py` & Sibling Commands
Observed in `autenticacion/management/commands/` (18 files total):
- `seed_categorias_productos.py:27-28`:
  ```python
  # Eliminar si hay sobrantes
  Categorias.objects.filter(id__gt=16).delete()
  ```
  - `Productos.categorias` (`autenticacion/models.py:421`) has `on_delete=models.PROTECT`: deleting `id > 16` crashes with `ProtectedError` if products reference any custom category, or destroys operator-created categories.
  - Lines 32–38 insert explicit `id=1..16` via `update_or_create(id=cat_id, ...)` **without resetting PostgreSQL sequence** (unlike `seed_actividades.py:85-88`), risking `IntegrityError` on subsequent `Categorias.objects.create()`.
  - Not wrapped in `@transaction.atomic`.
  - `Categorias.nombre` (`models.py:407`) is `CharField(max_length=30)` (all 16 names in lines 9–24 are <= 29 chars).
  - Zero tests for `seed_categorias_productos` in `autenticacion/tests.py`.
- Other catalog seeds verified safe & idempotent (no demo data):
  - `seed_groups.py` (`Group.objects.get_or_create`)
  - `seed_actividades.py` (`get_or_create` / `update_or_create` + `sequence_reset_sql`)
  - `seed_dificultades_actividades.py` (updates `Actividad` fields)
  - `seed_estandar_paquetes.py` (`@transaction.atomic`, `update_or_create`, calls `seed_dificultades_actividades`)
  - `seed_categorias_paquetes.py` (`CategoriaPaquete.objects.get_or_create`)
- All 7 demo commands (`setup_demo.py`, `seed_users.py`, `seed_products.py`, `enrich_data.py`, `seed_paquetes.py`, `seed_ventas.py`, `seed_compras_agencias.py`) already enforce `if not settings.DEBUG or settings.CHECKOUT_MODE != 'demo': raise CommandError(...)` at the top of `handle()`.
- Operational commands (`expirar_pedidos.py`, `auditar_operaciones.py`, `cambiar_estado_retiro.py`, `invalidar_sesiones.py`) contain no demo data.

### 1.5 M1 Carry-Forwards (`.env.example` & `git ls-files`)
- `.env.example` (lines 1–44) already documents `EMAIL_*`, `CORPORATE_*`, `CHECKOUT_MODE`, `ALLOW_WITHDRAWALS`, `PAYMENT_PROVIDER`, `WOMPI_*`, `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, `CSRF_TRUSTED_ORIGINS`, `DATABASE_URL`, `TEST_DATABASE_URL`, `CLOUDINARY_*`.
- **Missing in `.env.example`** (confirmed against `docker-compose.yml:124-125,173-175` and `amazoniaviva/settings.py:197-214,267,270`):
  - `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` (required by `docker-compose.yml` `db` & `backup` services)
  - `BACKUP_RETENTION_DAYS`, `BACKUP_INTERVAL_SECONDS` (used by `docker-compose.yml` `backup` service)
  - `RECORRIDOS_ZONA_HORARIA`, `RECORRIDOS_DISTANCIA_MAXIMA_M` (used by `amazoniaviva/settings.py:267,270`)
  - Optional DB tuning/fallback vars (`DB_HOST`, `DB_PORT`, `DB_CONN_MAX_AGE`, `DB_CONNECT_TIMEOUT`, `DB_STATEMENT_TIMEOUT_MS`, `DB_LOCK_TIMEOUT_MS`) and Docker note for `DATABASE_URL` host (`db` vs `localhost`), plus commented `VITE_*` build-time reference.
- `git ls-files` check executed:
  - Still returns **19 pre-existing index entries** from M1:
    - `db.sqlite3`
    - `amazoniaviva/__pycache__/__init__.cpython-312.pyc`
    - `amazoniaviva/__pycache__/urls.cpython-312.pyc`
    - `amazoniaviva/__pycache__/wsgi.cpython-312.pyc`
    - `autenticacion/management/commands/reservar_hoy.py` (`D` in working tree)
    - `create_test_products.py`, `create_test_users.py`, `enrich_extra_attributes.py`, `update_test_products.py`, `temp_views_0891f6b.py` (all `D` in working tree)
    - 9 files under `scratch/` (all `D` in working tree)
  - Verified root cause via Python `os.access`: `git_dir_writable: False index_writable: False` (sandbox mounts `.git` read-only, preventing `git rm --cached` / `git add -u` inside agent sandbox). Zero new `db.sqlite3`, `__pycache__`, or test scripts have been added.

---

## 2. Logic Chain

1. **Nginx security + SPA/PWA caching (`frontend_project/nginx.conf`)**: Because Nginx drops `server`-level `add_header` directives inside any `location` block that defines its own `add_header` (such as `Cache-Control` on `/assets/`, `/index.html`, `/sw.js`), security headers must be repeated in every `location` block that sets `add_header` so neither SPA HTML nor hashed assets lose hardening headers. `Permissions-Policy` must allow `geolocation=(self)` because `MEJ-001` GPS tracking uses `navigator.geolocation`.
2. **Non-root Frontend Container on Port 80 (`frontend_project/Dockerfile`)**: `docker-compose.yml:15-25` (outside M6a ownership) exposes `"80"` and healthchecks `http://127.0.0.1:80/`. Using `nginxinc/nginx-unprivileged` (port `8080`) without editing `docker-compose.yml` would break `frontend` healthcheck and `proxy-network` routing. Granting `cap_net_bind_service=+ep` via `libcap` on `/usr/sbin/nginx` in `nginx:alpine` + switching pid to `/tmp/nginx.pid` + `chown` on nginx dirs enables `USER nginx` while keeping port `80` 100% compatible with `docker-compose.yml`. Adding `ARG VITE_*` + `ENV VITE_*` in the `builder` stage before `npm run build` bakes runtime config without leaking build args into the runtime stage.
3. **CI/CD Deploy Consistency (`deploy.yml`)**: Removing `push: branches: [codex/mej-003-estandar-paquetes]` and restricting `case "$DEPLOY_BRANCH" in main)` ensures production deploys occur strictly from `main` (via `Version Bump on Merge` artifact SHA or `workflow_dispatch` on `main`). Pinning all 7 actions to exact commit SHAs eliminates `@master` supply-chain drift. Pushing both `:latest` and `:sha-${{ needs.verify.outputs.release_sha }}` while removing `--build` on the VPS ensures the exact tested CI images are deployed. Running `docker compose up -d --wait db backup` followed by an atomic `pg_dump -Fc -Z 6` inside `backup` before `migrate --noinput` protects production data prior to schema changes. Running all 5 catalog seed commands ensures a clean DB bootstrap without demo data.
4. **Safe Idempotent Catalog Seed (`seed_categorias_productos.py`)**: Removing `Categorias.objects.filter(id__gt=16).delete()` avoids `ProtectedError` and data loss; adding `@transaction.atomic` and `connection.ops.sequence_reset_sql(no_style(), [Categorias])` prevents `IntegrityError` on PostgreSQL after explicit-ID inserts.
5. **M1 Carry-Forwards**: `.env.example` requires `POSTGRES_*`, `BACKUP_*`, `RECORRIDOS_*` (plus optional `DB_*` / commented `VITE_*`) so fresh VPS setup from `.env.example` matches `docker-compose.yml` and `settings.py`. The 19 `git ls-files` entries remain solely because `.git` is read-only in the sandbox and must be documented for the host pre-commit step (`git rm --cached ... && git add -u`).

---

## 3. Caveats

- **Read-only `.git` sandbox**: `.git` is mounted read-only here (`os.access('.git/index', os.W_OK) == False`). `worker_m6a` will likely face the same constraint and cannot run `git rm --cached`; this must be executed outside the sandbox before committing.
- **No `docker`, `node`/`npm`, or `django` runtime locally**: Nginx syntax (`nginx -t`), `docker build`, `npm ci && npm run build`, and Django `seed_categorias_productos` tests cannot be executed inside this sandbox unless runtimes are available in CI/host.
- **CSP + Google Fonts / External Assets (`M6b` interaction)**: `nginx.conf` CSP must allow `https://fonts.googleapis.com` (`style-src`), `https://fonts.gstatic.com` (`font-src`), `https://nominatim.openstreetmap.org` & `https://*.tile.openstreetmap.org` (`connect-src`), and `https:` in `img-src` until `M6b` removes external CDN fonts/placeholders. Also if `VITE_API_URL` is customized to a domain other than `https://api.adsoproject.dev`, `connect-src` in `nginx.conf` must include that origin (or use `https:` if multi-domain).
- **`pr-lint.yml` and `version-on-merge.yml`**: Both currently use `@v4`/`@v5`; pinning them to SHAs is optional/recommended if desired, though only `deploy.yml` was explicitly scoped.

---

## 4. Conclusion — Exact Line-Numbered Implementation Plan for `worker_m6a`

### Step 1: Harden `frontend_project/nginx.conf` (replace lines 1–23)
Replace `frontend_project/nginx.conf:1-23` with:
- `include /etc/nginx/mime.types;`
- Inside `server {`:
  - `listen 80;`
  - `server_name _;` (or `localhost`; works behind reverse proxy regardless of `Host` header)
  - `server_tokens off;`
  - `client_max_body_size 25m;`
  - `root /usr/share/nginx/html;`
  - `index index.html index.htm;`
  - Gzip block:
    ```nginx
    gzip on;
    gzip_vary on;
    gzip_proxied any;
    gzip_comp_level 5;
    gzip_min_length 256;
    gzip_types text/plain text/css text/javascript application/javascript application/json application/manifest+json application/xml image/svg+xml;
    ```
  - Healthcheck endpoint (clean, no access log):
    ```nginx
    location = /healthz {
        access_log off;
        default_type text/plain;
        return 200 "ok\n";
    }
    ```
  - Dotfile protection:
    ```nginx
    location ~ /\.(?!well-known) {
        deny all;
        return 404;
    }
    ```
  - Security headers set on `server` AND repeated on every `location` block that uses `add_header`:
    - `add_header X-Content-Type-Options "nosniff" always;`
    - `add_header X-Frame-Options "DENY" always;`
    - `add_header Referrer-Policy "strict-origin-when-cross-origin" always;`
    - `add_header Permissions-Policy "geolocation=(self), camera=(), microphone=(), payment=(self)" always;`
    - `add_header Cross-Origin-Opener-Policy "same-origin" always;`
    - `add_header Content-Security-Policy "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src 'self' data: https://fonts.gstatic.com; img-src 'self' data: blob: https:; connect-src 'self' https://api.adsoproject.dev https://nominatim.openstreetmap.org https://tile.openstreetmap.org https://*.tile.openstreetmap.org; worker-src 'self'; manifest-src 'self'; object-src 'none'; base-uri 'self'; form-action 'self' https://checkout.wompi.co; frame-ancestors 'none';" always;`
  - Exact location cache rules (repeating all 6 security headers above inside each location that sets `Cache-Control`):
    - `location = /index.html` and `location = /sw.js` and `location = /manifest.webmanifest`: `add_header Cache-Control "no-cache, no-store, must-revalidate" always;`
    - `location /assets/`: `add_header Cache-Control "public, max-age=31536000, immutable" always; try_files $uri =404;`
    - `location /icons/`: `add_header Cache-Control "public, max-age=604800" always; try_files $uri =404;`
    - `location /`: `add_header Cache-Control "no-cache" always; try_files $uri $uri/ /index.html;`
  - Keep `error_page 500 502 503 504 /50x.html;` + `location = /50x.html { internal; }`

### Step 2: Harden `frontend_project/Dockerfile` (replace lines 1–19)
- **Builder stage (lines 1–9)**:
  - Use `FROM node:22-slim AS builder` (satisfies `package.json:29` `>=22.12.0`).
  - `COPY package.json package-lock.json ./`
  - `RUN npm ci` (replaces `RUN npm install` at line 6).
  - Declare build-time `ARG`s and `ENV`s before `RUN npm run build`:
    ```dockerfile
    ARG VITE_API_URL=https://api.adsoproject.dev/
    ARG VITE_CORPORATE_LEGAL_NAME="Amazonia Viva"
    ARG VITE_CORPORATE_NIT=""
    ARG VITE_CORPORATE_RNT=""
    ARG VITE_SUPPORT_EMAIL=""
    ARG VITE_PRIVACY_EMAIL=""
    ARG VITE_SUPPORT_PHONE=""
    ARG VITE_CORPORATE_CITY="Leticia, Amazonas - Colombia"
    ARG VITE_SOCIAL_INSTAGRAM=""
    ARG VITE_SOCIAL_FACEBOOK=""
    ARG VITE_SOCIAL_YOUTUBE=""
    ENV VITE_API_URL=$VITE_API_URL \
        VITE_CORPORATE_LEGAL_NAME=$VITE_CORPORATE_LEGAL_NAME \
        VITE_CORPORATE_NIT=$VITE_CORPORATE_NIT \
        VITE_CORPORATE_RNT=$VITE_CORPORATE_RNT \
        VITE_SUPPORT_EMAIL=$VITE_SUPPORT_EMAIL \
        VITE_PRIVACY_EMAIL=$VITE_PRIVACY_EMAIL \
        VITE_SUPPORT_PHONE=$VITE_SUPPORT_PHONE \
        VITE_CORPORATE_CITY=$VITE_CORPORATE_CITY \
        VITE_SOCIAL_INSTAGRAM=$VITE_SOCIAL_INSTAGRAM \
        VITE_SOCIAL_FACEBOOK=$VITE_SOCIAL_FACEBOOK \
        VITE_SOCIAL_YOUTUBE=$VITE_SOCIAL_YOUTUBE
    ```
  - `COPY . .` and `RUN npm run build`.
- **Runtime stage (lines 11–18)**:
  - `FROM nginx:alpine`
  - Grant non-root port-80 bind capability + configure non-root pid/ownership:
    ```dockerfile
    RUN apk add --no-cache libcap \
        && setcap 'cap_net_bind_service=+ep' /usr/sbin/nginx \
        && sed -i '/^user /d' /etc/nginx/nginx.conf \
        && sed -i 's|/run/nginx.pid|/tmp/nginx.pid|g; s|/var/run/nginx.pid|/tmp/nginx.pid|g' /etc/nginx/nginx.conf \
        && chown -R nginx:nginx /var/cache/nginx /var/log/nginx /etc/nginx/conf.d /usr/share/nginx/html
    ```
  - `COPY --from=builder --chown=nginx:nginx /app/dist /usr/share/nginx/html`
  - `COPY --chown=nginx:nginx nginx.conf /etc/nginx/conf.d/default.conf`
  - `USER nginx`
  - `EXPOSE 80`
  - `HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 CMD wget -q -O /dev/null http://127.0.0.1:80/healthz || exit 1`
  - `CMD ["nginx", "-g", "daemon off;"]`

### Step 3: Harden `.github/workflows/deploy.yml` (on active branch `docs/mej-005-pagos` ONLY)
1. **Lines 3–13 (`on:`)**: Remove `push: branches: - codex/mej-003-estandar-paquetes` (lines 6–8). Keep `workflow_run` (`workflows: ['Version Bump on Merge']`, `types: [completed]`, `branches: [main]`) and `workflow_dispatch`.
2. **Lines 78–84 (`Resolver referencia a desplegar`)**: Restrict `case "$DEPLOY_BRANCH" in main) ;; *) ... exit 1 ;; esac` (remove `codex/mej-003-estandar-paquetes`).
3. **Pin all GitHub Actions to verified commit SHAs**:
   - Line 56: `actions/download-artifact@6b208ae046db98c579e843aa6e9af5b4efb0430a # v4.1.7`
   - Lines 88, 116: `actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683 # v4.2.2`
   - Line 91: `actions/setup-python@0b93645e9fea7318ecaed2b359559ac225c90a2b # v5.3.0`
   - Line 101: `actions/setup-node@39370e3970a6d050c480ffad4ff0ed4d3fdee5af # v4.1.0`
   - Line 122: `docker/login-action@9780b0c442fcf11175811f0cfba87053b4f53bcb # v3.3.0`
   - Lines 129, 138: `docker/build-push-action@ca87b5914be1b8c5f89c51c4e1c94d0c91899144 # v6.15.0`
   - Line 146: `appleboy/ssh-action@0ff4204d59e8e51228ff73bce53f80d53301dee2 # v1.2.5`
4. **Lines 128–143 (Docker Build & Push)**:
   - Tag both backend and frontend with `:latest` AND `:sha-${{ needs.verify.outputs.release_sha }}`.
   - In `Build y Push Frontend`, explicitly set `file: ./frontend_project/Dockerfile` and pass `build-args` for `VITE_API_URL` and the `VITE_CORPORATE_*` / `VITE_SUPPORT_*` / `VITE_SOCIAL_*` vars from `${{ vars.* }}` with safe defaults.
5. **Lines 152–170 (Remote VPS deploy script)**:
   - Assert `DEPLOY_BRANCH == "main"` and `RELEASE_SHA` matches `^[0-9a-f]{40}$` and verify `[ "$(git rev-parse HEAD)" = "$RELEASE_SHA" ]` after checkout.
   - Pull images (`docker compose pull`).
   - Start DB & backup and wait healthy: `docker compose up -d --wait db backup`.
   - Take pre-deploy atomic `pg_dump` backup inside `backup` service (`/backups/pre_deploy_$(date -u +%Y%m%dT%H%M%SZ)_${RELEASE_SHA:0:7}.dump`) and verify non-empty before continuing.
   - Run `docker compose run --rm backend python manage.py migrate --noinput`.
   - Verify built staticfiles manifest exists in image: `docker compose run --rm backend test -f /app/staticfiles/staticfiles.json`.
   - Run all 5 idempotent catalog seeds (never demo seeds):
     ```bash
     docker compose run --rm backend python manage.py seed_groups
     docker compose run --rm backend python manage.py seed_actividades
     docker compose run --rm backend python manage.py seed_estandar_paquetes
     docker compose run --rm backend python manage.py seed_categorias_paquetes
     docker compose run --rm backend python manage.py seed_categorias_productos
     ```
   - Deploy pulled images WITHOUT `--build`: `docker compose up -d --wait --no-build --remove-orphans`.
   - Run post-deploy checks:
     `docker compose exec -T backend python manage.py check --deploy --tag security --fail-level WARNING`
     `docker compose exec -T frontend wget -q -O /dev/null http://127.0.0.1:80/healthz`
     `docker image prune -f`

### Step 4: Fix `autenticacion/management/commands/seed_categorias_productos.py` & Add Test
1. In `autenticacion/management/commands/seed_categorias_productos.py`:
   - Import `no_style` (`django.core.management.color`), `connection`, `transaction` (`django.db`).
   - Decorate `handle` with `@transaction.atomic`.
   - **Remove lines 27–28** (`Categorias.objects.filter(id__gt=16).delete()`).
   - Keep `update_or_create(id=cat_id, defaults={...})` for the 16 base categories.
   - After the loop (before final stdout), reset sequence just like `seed_actividades.py:85-88`:
     ```python
     sentencias = connection.ops.sequence_reset_sql(no_style(), [Categorias])
     with connection.cursor() as cursor:
         for sentencia in sentencias:
             cursor.execute(sentencia)
     ```
2. In `autenticacion/tests.py`: add a test class/methods verifying:
   - Calling `seed_categorias_productos` twice is idempotent (count stays 16).
   - Existing `Categorias` created with `id > 16` (even linked to a `Productos` row) is preserved untouched.
   - Calling `Categorias.objects.create(nombre='Categoria Extra')` after `seed_categorias_productos` succeeds without key collision.

### Step 5: Complete M1 Carry-Forwards in `.env.example` & Document Pending `git rm --cached`
1. In `.env.example` (around lines 7–9 and end of file):
   - Add `POSTGRES_DB=amazoniaviva`, `POSTGRES_USER=postgres`, `POSTGRES_PASSWORD=` (plus comment noting `DATABASE_URL` host `db` in Docker Compose).
   - Add `BACKUP_RETENTION_DAYS=14` and `BACKUP_INTERVAL_SECONDS=86400`.
   - Add `RECORRIDOS_ZONA_HORARIA=America/Bogota` and `RECORRIDOS_DISTANCIA_MAXIMA_M=3000`.
   - Add optional DB tuning comments (`DB_CONN_MAX_AGE=60`, `DB_CONNECT_TIMEOUT=10`, `DB_STATEMENT_TIMEOUT_MS=30000`, `DB_LOCK_TIMEOUT_MS=10000`) and commented frontend build-time `VITE_API_URL` / `VITE_*` reference.
2. In `worker_m6a` handoff (and `M7` pre-commit checklist): explicitly flag the 19 pre-existing `.git/index` entries (`db.sqlite3`, `amazoniaviva/__pycache__/*.pyc`, deleted test scripts & `scratch/`) that require running `git rm --cached ... && git add -u` outside the read-only `.git` sandbox before committing.

---

## 5. Verification Method

1. **Git state & branch protection**:
   ```bash
   git branch --show-current   # must be docs/mej-005-pagos
   git rev-parse main          # must equal 8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7
   ```
2. **Versionamiento & Python AST**:
   ```bash
   python scripts/versionamiento.py check
   python -m unittest discover -s tests -p 'test_versionamiento.py'
   python -c "import ast, pathlib; [ast.parse(p.read_text(encoding='utf-8')) for p in pathlib.Path('.').rglob('*.py') if '.agents' not in p.parts]"
   ```
3. **YAML & Docker / Nginx validation (in CI or host with Docker/Nginx/Node/Django)**:
   ```bash
   python -c "import yaml; yaml.safe_load(open('.github/workflows/deploy.yml'))"
   docker build -f frontend_project/Dockerfile --build-arg VITE_API_URL=https://api.adsoproject.dev/ frontend_project
   docker run --rm --entrypoint nginx <built_image> -t
   ```
4. **Django checks & seed tests (in CI or virtualenv)**:
   ```bash
   python manage.py check
   python manage.py makemigrations --check --dry-run
   python manage.py test autenticacion --noinput
   DEBUG=false SECRET_KEY='ci-only-placeholder-key-with-more-than-fifty-characters-for-tests' python manage.py check --deploy --tag security --fail-level WARNING
   ```
5. **Host pre-commit index cleanup (outside read-only `.git` sandbox)**:
   ```bash
   git rm --cached db.sqlite3 amazoniaviva/__pycache__/__init__.cpython-312.pyc amazoniaviva/__pycache__/urls.cpython-312.pyc amazoniaviva/__pycache__/wsgi.cpython-312.pyc
   git add -u
   git ls-files db.sqlite3 create_test_users.py create_test_products.py update_test_products.py enrich_extra_attributes.py temp_views_0891f6b.py scratch autenticacion/management/commands/reservar_hoy.py 'amazoniaviva/__pycache__/*.pyc'
   # Expected output: empty
   ```
6. **Invalidation conditions**: Any failure in `nginx -t`, `docker build` (`npm ci` / `setcap` / `USER nginx` on port 80), `deploy.yml` YAML parsing, `seed_categorias_productos` tests, or mismatch of `main` SHA invalidates readiness.
