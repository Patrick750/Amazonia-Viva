# Hard Handoff Report — `reviewer_m6a_2` (`M6a_p1_backend_ops` Ops, CI, Seed, Env & Docs Review)

- **Handoff Type**: Hard
- **Milestone**: `M6a_p1_backend_ops` (Wave 3, Step c — Ops, Nginx, Dockerfile, CI, Seeds, Env & Docs Review)
- **Active Branch**: `docs/mej-005-pagos`
- **Protected Branch (`main`)**: `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (untouched)
- **Repository Mutated**: No (read-only review; only `.agents/teamwork/reviewer_m6a_2/*` written)

## Review Summary

**Verdict**: **APPROVE**

All scoped `M6a_p1_backend_ops` Ops, Nginx, Frontend Dockerfile, Deploy CI, Catalog Seed, `.env.example`, and Documentation deliverables implemented by `worker_m6a` satisfy the requirements in `ORIGINAL_REQUEST.md`, `PROJECT.md`, `explorer_m6a_2/handoff.md`, and `explorer_m6a_3/handoff.md`. Zero integrity violations, zero ownership boundary breaches, and zero critical/major blockers were found. Two minor non-blocking caveats (one `sed` substitution ordering quirk in `frontend_project/Dockerfile:40` and CSP `connect-src` pinning to `https://api.adsoproject.dev` in `frontend_project/nginx.conf`) plus the expected runtime checks deferred to CI/host (`docker`, `nginx`, `node`, `django`, `yaml`) are documented below.

---

## 1. Observation

### 1.1 Local Checks & Git Integrity (Executed Directly)
- `git branch --show-current` → `docs/mej-005-pagos` (exit `0`)
- `git rev-parse main` → `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (exit `0`, untouched)
- `python3 scripts/versionamiento.py check` → `Versión consistente: 5.28.1` (exit `0`)
- `python3 -m unittest discover -s tests -v` → `Ran 22 tests in 13.649s — OK` (exit `0`)
- Python AST check across all 80 non-scratch `.py` files → `AST_OK: 80` (exit `0`)
- `git diff -- VERSION CHANGELOG.md frontend_project/package.json frontend_project/package-lock.json` → empty (exit `0`)
- `README.md:3` → `Versión: **5.28.1**` (preserved verbatim)
- Available runtimes check: `docker`, `nginx`, `node`, `npm`, `yamllint`, and Python modules `yaml`, `django`, `PIL`, `openpyxl` are absent in this host container.

### 1.2 `frontend_project/nginx.conf` (Lines 1–116)
- `frontend_project/nginx.conf:1`: `include /etc/nginx/mime.types;`
- `frontend_project/nginx.conf:4-10`: `listen 80;`, `server_name _;`, `server_tokens off;`, `client_max_body_size 25m;`, `root /usr/share/nginx/html;`, `index index.html index.htm;`
- `frontend_project/nginx.conf:12-25`: `gzip on;`, `gzip_vary on;`, `gzip_proxied any;`, `gzip_comp_level 5;`, `gzip_min_length 256;`, `gzip_types` covering text/JS/JSON/manifest/XML/SVG (omits `text/html`, avoiding Nginx duplicate-type warnings).
- `frontend_project/nginx.conf:27-32`: Server-level `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy "geolocation=(self), camera=(), microphone=(), payment=(self)"`, `Cross-Origin-Opener-Policy "same-origin"`, and `Content-Security-Policy` allowing `'self'`, `'unsafe-inline'` + `https://fonts.googleapis.com` (`style-src`), `https://fonts.gstatic.com` + `data:` (`font-src`), `data: blob: https:` (`img-src`), `https://api.adsoproject.dev https://nominatim.openstreetmap.org https://tile.openstreetmap.org https://*.tile.openstreetmap.org` (`connect-src`), `worker-src 'self'`, `manifest-src 'self'`, `object-src 'none'`, `form-action 'self' https://checkout.wompi.co`, `frame-ancestors 'none'`.
- `frontend_project/nginx.conf:34-38`: `location = /healthz` (`access_log off; default_type text/plain; return 200 "ok\n";`).
- `frontend_project/nginx.conf:40-43`: `location ~ /\.(?!well-known)` (`deny all; return 404;`).
- `frontend_project/nginx.conf:45-109`: Verified via Python check across all 9 `location` blocks that every block defining `add_header` (`/index.html`, `/sw.js`, `/manifest.webmanifest`, `/assets/`, `/icons/`, `/`) repeats all 6 security headers verbatim alongside `Cache-Control` (`no-cache, no-store, must-revalidate` for `/index.html`, `/sw.js`, `/manifest.webmanifest`; `public, max-age=31536000, immutable` for `/assets/`; `public, max-age=604800` for `/icons/`; `no-cache` for `/`), and balanced braces (`{` == `}`).
- `frontend_project/nginx.conf:111-114`: `error_page 500 502 503 504 /50x.html;` with `location = /50x.html { internal; }`.

### 1.3 `frontend_project/Dockerfile` (Lines 1–53)
- `frontend_project/Dockerfile:1,5-6`: `FROM node:22-slim AS builder` (matches `frontend_project/package.json:29` `>=22.12.0`), `COPY package.json package-lock.json ./`, `RUN npm ci`.
- `frontend_project/Dockerfile:8-33`: Declares all 11 `VITE_*` `ARG`s and `ENV`s before `COPY . .` and `RUN npm run build`. Verified 1:1 parity via Python scan of `import.meta.env.VITE_*` across `frontend_project/src/`: `VITE_API_URL`, `VITE_CORPORATE_CITY`, `VITE_CORPORATE_LEGAL_NAME`, `VITE_CORPORATE_NIT`, `VITE_CORPORATE_RNT`, `VITE_PRIVACY_EMAIL`, `VITE_SOCIAL_FACEBOOK`, `VITE_SOCIAL_INSTAGRAM`, `VITE_SOCIAL_YOUTUBE`, `VITE_SUPPORT_EMAIL`, `VITE_SUPPORT_PHONE`.
- `frontend_project/Dockerfile:35-52`: `FROM nginx:alpine`, installs `libcap`, runs `setcap 'cap_net_bind_service=+ep' /usr/sbin/nginx`, removes `^user ` directive, rewrites pid path to `/tmp/nginx.pid`, runs `chown -R nginx:nginx /var/cache/nginx /var/log/nginx /etc/nginx/conf.d /usr/share/nginx/html`, copies build artifacts and `nginx.conf` owned by `nginx:nginx`, switches to `USER nginx`, `EXPOSE 80` (matching `docker-compose.yml:15-25`), and defines `HEALTHCHECK` on `http://127.0.0.1:80/healthz`.

### 1.4 `.github/workflows/deploy.yml` (Lines 1–202)
- `deploy.yml:4-9,74-80,164-170`: Removed `codex/mej-003-estandar-paquetes` from both triggers and branch allowlists; deploys strictly from `main` (`workflow_run` on `Version Bump on Merge` `branches: [main]` or `workflow_dispatch` gated to `main`).
- `deploy.yml:15-18`: `concurrency: { group: deployment-main, cancel-in-progress: false, queue: max }` (verified valid GitHub Actions syntax when `cancel-in-progress: false`).
- `deploy.yml:52,84,87,97,111,116,122,132,154`: All 7 unique GitHub Actions (9 `uses:` lines) verified via web search to be pinned to real commit SHAs:
  - `actions/download-artifact@6b208ae046db98c579e843aa6e9af5b4efb0430a` (`v4.1.7`)
  - `actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683` (`v4.2.2`)
  - `actions/setup-python@0b93645e9fea7318ecaed2b359559ac225c90a2b` (`v5.3.0`)
  - `actions/setup-node@39370e3970a6d050c480ffad4ff0ed4d3fdee5af` (`v4.1.0`)
  - `docker/login-action@9780b0c442fcf11175811f0cfba87053b4f53bcb` (`v3.3.0`)
  - `docker/build-push-action@ca87b5914be1b8c5f89c51c4e1c94d0c91899144` (`v6.15.0`)
  - `appleboy/ssh-action@0ff4204d59e8e51228ff73bce53f80d53301dee2` (`v1.2.5`)
- `deploy.yml:127-151`: Tags backend and frontend with `:latest` and `:sha-${{ needs.verify.outputs.release_sha }}`, passes all 11 `VITE_*` `build-args` using newline-delimited YAML block scalar (`|` preserves commas such as `Leticia, Amazonas - Colombia`).
- `deploy.yml:173-201`: Runs `docker compose pull`, `docker compose up -d --wait db backup`, atomic `pg_dump -Fc -Z 6` via `.tmp` + `test -s` + `mv` to `/backups/pre_deploy_${TS}_${RELEASE_SHA:0:7}.dump`, `migrate --noinput`, `test -f /app/staticfiles/staticfiles.json`, all 5 catalog seeds (`seed_groups`, `seed_actividades`, `seed_estandar_paquetes`, `seed_categorias_paquetes`, `seed_categorias_productos`), `docker compose up -d --wait --no-build --remove-orphans`, post-deploy `check --deploy --tag security --fail-level WARNING`, `/healthz` wget check, and `docker image prune -f`.

### 1.5 `autenticacion/management/commands/seed_categorias_productos.py` & Tests
- `seed_categorias_productos.py:10-52`: Decorated with `@transaction.atomic`, destructive `.filter(id__gt=16).delete()` removed, 16 categories (IDs `1..16`, all names `<= 30` chars matching `Categorias.nombre` `max_length=30`) synced via `update_or_create(id=cat_id, ...)`, followed by `connection.ops.sequence_reset_sql(no_style(), [Categorias])`.
- `autenticacion/tests.py:3568-3600`: `SeedCategoriasProductosTests` (`TransactionTestCase`, `reset_sequences = True`) verifies double-run idempotency (`count == 16`), preservation of custom `Categorias(id=25)` linked to `Productos`, and subsequent `Categorias.objects.create(...)` generating `pk > 16`.
- `autenticacion/tests.py:1198-1621`: Verified `@override_settings(DEBUG=True, SECURE_SSL_REDIRECT=False, PASSWORD_HASHERS=[...])` added on `SeedActividadesTests`, `RecorridosGpsTests`, `GrupoRecorridoTests`, `ImagenesPerfilTests`, `dt_timezone.utc` used on lines `1458, 1491`, and `_png_bytes()` used in `ImagenesPerfilTests.imagen()`.

### 1.6 `.env.example`, Docs & Ownership Boundaries
- `.env.example:1-68`: Verified against all `config(...)` calls in `amazoniaviva/settings.py` and `${VAR}` interpolations in `docker-compose.yml` — zero missing environment variables (`TRUSTED_PROXY_COUNT`, `POSTGRES_*`, `DB_*`, `BACKUP_*`, `RECORRIDOS_*`, `@db:5432` note, `# VITE_API_URL` all present).
- `README.md:1-108`: Preserves line 3 `Versión: **5.28.1**`; updates stack (`VPS`, `Docker Compose`, `America/Bogota`, `npm ci`, `npm run build`), 5 catalog seeds, and links `despliegue-y-operacion.md`, `seguridad-implementada.md`, and `rotacion-y-purga-secretos.md`.
- `documentacion/seguridad-implementada.md:1-126`: Updated to `5.28.1`, `envio` + preserved `Pendiente` cart, 5-business-day return window, `'Llegó'` excluded from withdrawable balance, `VOIDED` stock/cupos restoration + `'Reembolso'`/`'Reembolsado'`, proxy-aware throttles, and explicit `git rm --cached` pre-push verification command.
- `documentacion/instructivo-versionamiento.md:34,212`: Updated from `codex/mej-004-auth-ux` to `main` (`workflow_run` + `workflow_dispatch`).
- `documentacion/despliegue-y-operacion.md:1-154`: Complete operational runbook covering Git hygiene, TLS reverse proxy headers, internal PostgreSQL, `America/Bogota`, catalog seeds, `scheduler` heartbeat, `pg_dump` + isolated `pg_restore` drill, SMTP/legal/cancellation config, mandatory 5-scenario Wompi Sandbox E2E gate before enabling `CHECKOUT_MODE=pending`/`ALLOW_WITHDRAWALS=true`, and rollback.
- Ownership: Zero edits by `worker_m6a` to `frontend_project/src/**`, `frontend_project/index.html`, `frontend_project/vite.config.js`, `frontend_project/public/**`, `VERSION`, `CHANGELOG.md`, `frontend_project/package.json`, or `frontend_project/package-lock.json`.

---

## 2. Logic Chain

1. From Observations `1.2` and `1.3`, `nginx.conf` preserves all 6 security headers inside every `location` block that uses `add_header` (avoiding Nginx's server-header drop behavior), sets `geolocation=(self)` for `MEJ-001`, configures a CSP compatible with Vite, Leaflet/OSM, Nominatim, Google Fonts, Cloudinary/Unsplash, and Wompi checkout, and runs under non-root `USER nginx` on port `80` via `cap_net_bind_service=+ep` and `/tmp/nginx.pid` without breaking `docker-compose.yml` healthchecks.
2. From Observation `1.4`, `.github/workflows/deploy.yml` enforces `main`-only deployment, eliminates mutable action tag drift with 7 verified commit SHAs, passes all 11 `VITE_*` build-args, guarantees an atomic `pg_dump` backup prior to `migrate --noinput`, verifies `/app/staticfiles/staticfiles.json`, seeds all 5 catalogs idempotently, and deploys pulled images with `--no-build --remove-orphans`.
3. From Observation `1.5`, removing `.filter(id__gt=16).delete()` and adding `@transaction.atomic` + `sequence_reset_sql` in `seed_categorias_productos.py` prevents `ProtectedError`, preserves operator-created categories, and avoids PostgreSQL PK collisions, backed by `SeedCategoriasProductosTests`.
4. From Observations `1.1` and `1.6`, `.env.example`, `README.md`, and `documentacion/*` are internally consistent with `settings.py`, `docker-compose.yml`, and `versionamiento.py check` (`5.28.1`), while `main` remains untouched.

---

## 3. Adversarial Findings & Challenges

**Overall Risk Assessment**: **LOW** (no blocking defects; two minor non-blocking items and runtime verification gates).

### [Minor] Finding 1 — `sed` PID Substitution Ordering in `frontend_project/Dockerfile`
- **Assumption challenged**: `sed -i 's|/run/nginx.pid|/tmp/nginx.pid|g; s|/var/run/nginx.pid|/tmp/nginx.pid|g' /etc/nginx/nginx.conf` (`frontend_project/Dockerfile:40`) rewrites either `/run/nginx.pid` or `/var/run/nginx.pid` to `/tmp/nginx.pid`.
- **Attack / failure scenario**: Because `/var/run/nginx.pid` contains `/run/nginx.pid` as a suffix, if a base `nginx:alpine` image uses `/var/run/nginx.pid`, the first `s|/run/nginx.pid|...|` expression matches inside `/var/run/nginx.pid` and produces `/var/tmp/nginx.pid` instead of `/tmp/nginx.pid` (and the second `s|/var/run/nginx.pid|...|` never matches). Current `nginx:alpine` uses `/run/nginx.pid`, and `/var/tmp` is sticky world-writable (`1777`), so this is non-blocking, but swapping the two patterns so `/var/run/nginx.pid` comes first is strictly cleaner.

### [Minor] Finding 2 — Hardcoded API Origin in `nginx.conf` CSP `connect-src` vs Parameterized `VITE_API_URL`
- **Assumption challenged**: `frontend_project/Dockerfile:8` and `.github/workflows/deploy.yml:138` parameterize `VITE_API_URL` via `vars.VITE_API_URL`, implying operators could build the frontend pointing at a different API domain.
- **Attack / failure scenario**: `frontend_project/nginx.conf:32,51,62,73,84,95,106` hardcodes `https://api.adsoproject.dev` in `connect-src`. If `vars.VITE_API_URL` is changed to another origin (e.g., a staging domain `https://staging-api.example.com`) without updating `nginx.conf`, browsers will block API XHR requests under CSP. Non-blocking for the configured production origin `https://api.adsoproject.dev`, and noted for staging customization.

### [Low / Operational Note] Finding 3 — Pre-Existing `.git/index` Entries & Unpinned Sibling Workflows
- `git ls-files` still lists the 19 pre-existing M1 entries (`db.sqlite3`, `amazoniaviva/__pycache__/*.pyc`, deleted test scripts, `scratch/`) because `.git` is mounted read-only in the agent sandbox. `documentacion/despliegue-y-operacion.md:11-22` and `documentacion/seguridad-implementada.md:9` properly document running `git rm --cached` + `git add -u` on the host before committing/pushing.
- Sibling workflows `.github/workflows/version-on-merge.yml` and `.github/workflows/pr-lint.yml` still use `@v4`/`@v5` tags (outside `M6a` `deploy.yml` scope).
- `docker-compose.yml:8,36,74` hardcodes `patrick190/amazoniaviva_*`, requiring `secrets.DOCKER_USERNAME` to equal `patrick190`.

---

## 4. Caveats

1. **Absent Local Runtimes**: `docker`, `nginx`, `node`/`npm`, `PyYAML` (`yaml`), `django`, `Pillow`, and `openpyxl` are not installed in this container. Consequently, `yaml.safe_load('.github/workflows/deploy.yml')`, `docker build` + `nginx -t` + `docker-entrypoint.sh` runtime under `USER nginx`, and `python manage.py test autenticacion --noinput` (`SeedCategoriasProductosTests` & `DEBUG=false` suite) could not be executed locally and remain gated for CI / host certification (`M7_validation_certification`).
2. **Read-Only `.git` Sandbox**: Host pre-commit cleanup (`git rm --cached ...`) must be executed outside the sandbox prior to pushing.

---

## 5. Conclusion

**Verdict: APPROVE**. `worker_m6a`'s Ops, Nginx, Frontend Dockerfile, Deploy CI, `seed_categorias_productos.py`, `.env.example`, `README.md`, and `documentacion/*` changes are verified, consistent with `M6a` ownership boundaries, and free of critical/major defects or integrity violations. Proceed to `M7_validation_certification` / CI runtime verification.

---

## 6. Verification Method

Run locally (already verified green here) and in CI / host runtime with Docker, Node, Django, and PyYAML installed:

```bash
# 1. Branch & main integrity (verified locally)
git branch --show-current                                  # docs/mej-005-pagos
git rev-parse main                                         # 8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7

# 2. Versioning & Python AST (verified locally)
python3 scripts/versionamiento.py check                    # Versión consistente: 5.28.1
python3 -m unittest discover -s tests -v                   # 22 tests OK
python3 -B -c "import ast, pathlib; files = sorted(p for p in pathlib.Path('.').rglob('*.py') if not any(x in p.parts for x in ('.git','.agents','venv','.venv','scratch')) and 'temp_views_' not in p.name); [ast.parse(p.read_text(encoding='utf-8'), filename=str(p)) for p in files]; print(f'AST_OK: {len(files)}')"

# 3. Pending CI / host runtime verification (M7)
python3 -c "import yaml; yaml.safe_load(open('.github/workflows/deploy.yml'))"
docker build -f frontend_project/Dockerfile --build-arg VITE_API_URL=https://api.adsoproject.dev/ -t amazonia-frontend-test frontend_project
docker run --rm --entrypoint nginx amazonia-frontend-test -t
docker run -d --rm --name fe-smoke -p 18080:80 amazonia-frontend-test && curl -fsS http://127.0.0.1:18080/healthz && docker stop fe-smoke
DEBUG=false python manage.py test autenticacion --noinput
```

**Invalidation Conditions**:
- `git rev-parse main` != `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`
- Failure of `yaml.safe_load`, `docker build`, `nginx -t`, `docker run` startup as `USER nginx`, or `SeedCategoriasProductosTests` under PostgreSQL / `DEBUG=false`.
