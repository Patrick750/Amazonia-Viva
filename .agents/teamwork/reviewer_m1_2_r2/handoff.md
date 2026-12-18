# Handoff Report — `reviewer_m1_2_r2` (`M1_infra_secrets`)

**Handoff Type:** Hard  
**Verdict:** **APPROVE** *(with explicit operational caveats: `git rm --cached` outside sandbox before commit, plus Docker/Django runtime execution in CI/staging)*  
**Overall Risk Assessment:** LOW–MEDIUM (due solely to sandbox unavailability of `docker`/`django`/`pyyaml` for live runtime execution; static, shell, AST, versioning, and security review passed)

---

## 1. Observation

### 1.1 Git State, `main` Integrity, and Working-Tree Cleanup (`P0-11`)
- `git rev-parse main` -> `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (exact match, untouched).
- `git branch --show-current` -> `docs/mej-005-pagos`.
- Working-tree absence check across all 7 obsolete paths:
  - `ABSENT: create_test_users.py`
  - `ABSENT: create_test_products.py`
  - `ABSENT: update_test_products.py`
  - `ABSENT: enrich_extra_attributes.py`
  - `ABSENT: temp_views_0891f6b.py`
  - `ABSENT: autenticacion/management/commands/reservar_hoy.py`
  - `ABSENT: scratch`
- `db.sqlite3` preserved locally on disk (`-rw-r--r-- 1 patrick patrick 1056768 nov 10 13:31 db.sqlite3`).
- `git status --short` shows `D` for the 7 deleted paths (plus `scratch/*`), `M` for `.dockerignore`, `.gitignore`, `amazoniaviva/Dockerfile`, `amazoniaviva/settings.py`, `autenticacion/tests.py`, `docker-compose.yml`, `documentacion/seguridad-implementada.md`, and `?? documentacion/rotacion-y-purga-secretos.md`.
- `git ls-files` for `db.sqlite3`, `amazoniaviva/__pycache__/*.pyc`, and the 7 deleted paths still returns 19 entries in `.git/index` because the sandbox mounts `.git` read-only (`index.lock` cannot be created), as documented in `worker_m1_infra/handoff.md` and `worker_m1_cleanup/handoff.md`.
- `ls -la frontend_project/src/assets/public/amazon_logo.png` confirmed present (`1081112` bytes) and not excluded by `.dockerignore`.
- `git diff autenticacion/tests.py` confirmed only `ReservarHoyCommandTests` and unused `StringIO` / `CommandError` imports were removed.

### 1.2 `docker-compose.yml` & `.github/workflows/deploy.yml` Inspection (`P0-12`, `P0-03`)
Inspected `/home/patrick/Documentos/Proyectos/Amazonia-Viva/docker-compose.yml` (lines 1–204), `/home/patrick/Documentos/Proyectos/Amazonia-Viva/amazoniaviva/Dockerfile` (lines 1–31), `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.github/workflows/deploy.yml` (lines 1–171), `/home/patrick/Documentos/Proyectos/Amazonia-Viva/frontend_project/nginx.conf`, and `/home/patrick/Documentos/Proyectos/Amazonia-Viva/autenticacion/compras.py`:
- **Port `5433:5432` removed:** `db` service (lines 168–194) has no `ports:` directive.
- **Network isolation:** `amazoniaviva-network` is defined with `driver: bridge` and `internal: true` (lines 196–198). `db`, `scheduler`, and `backup` attach exclusively to `amazoniaviva-network`; `frontend` attaches only to `proxy-network`; `backend` attaches to `amazoniaviva-network` and `proxy-network`.
- **`expirar_pedidos` DB-only scope:** `autenticacion/compras.py:115–133` (`liberar_pedido`) performs only PostgreSQL ORM updates (`Venta`, `Detalles_Venta`, `Productos`, `PaqueteTuristico`, `ReservaFecha`) with zero outbound HTTP/SMTP calls, confirming `scheduler` works on `internal: true` network.
- **`HEALTHCHECK` on all 5 services:**
  - `frontend` (lines 20–25): `wget -q -O /dev/null http://127.0.0.1:80/ || exit 1` (compatible with `nginx:alpine` BusyBox `wget` and `frontend_project/nginx.conf` listening on port 80).
  - `backend` (lines 50–62): Python `urllib.request` probe against `http://127.0.0.1:8000/admin/login/` with `X-Forwarded-Proto: https` and `Host` derived from `ALLOWED_HOSTS` (matches `amazoniaviva/Dockerfile:28–29` and `settings.py:59,138,144`).
  - `scheduler` (lines 92–97): overrides Dockerfile's Gunicorn HTTP `HEALTHCHECK` with `find /tmp/scheduler.heartbeat -mmin -3 | grep -q .`.
  - `backup` (lines 149–154): `pg_isready -h db -p 5432 -U "$$POSTGRES_USER" -d "$$POSTGRES_DB" && [ -d /backups ]`.
  - `db` (lines 180–185): `pg_isready -h 127.0.0.1 -U "$$POSTGRES_USER" -d "$$POSTGRES_DB"`.
- **`depends_on: condition: service_healthy`:** `frontend` waits on `backend` (`service_healthy`); `backend`, `scheduler`, and `backup` wait on `db` (`service_healthy`).
- **Scheduler loop & `$$` escaping:** `scheduler` (lines 75–86) uses `trap 'exit 0' TERM INT`, runs `python manage.py expirar_pedidos` every 60s (`sleep 60 & wait $$!`), escapes `$$(date ...)` and `$$!`, runs as non-root `USER appuser` inherited from `amazoniaviva/Dockerfile:21`, and enforces `no-new-privileges:true` and `cap_drop: [ALL]`.
- **Backup service & retention:** `backup` (lines 113–165) uses `postgres:15-alpine`, mounts `postgres_backups:/backups`, runs atomic `pg_dump -h db -p 5432 -U "$$POSTGRES_USER" -d "$$POSTGRES_DB" -Fc -Z 6 -f "$$TMP"` -> `mv "$$TMP" "$$TARGET"`, prunes via `find /backups -type f -name 'amazoniaviva_*.dump' -mtime +"$${RETENTION_DAYS}" -delete` (default `14` days, `86400`s interval), and sets `no-new-privileges:true`.
- **`.github/workflows/deploy.yml` compatibility:** All 5 services specify `image:` (`docker compose pull` at line 162 succeeds); `docker compose run --rm backend python manage.py migrate --noinput` (line 164) respects `depends_on: db: service_healthy`; `docker compose up -d --build` (line 168) uses hardened `.dockerignore` and `amazoniaviva/Dockerfile`; `docker compose exec -T backend python manage.py check --deploy --tag security --fail-level WARNING` (line 169) runs as `appuser`.

### 1.3 Secrets Rotation & Purge Documentation (`P0-11`)
Inspected `/home/patrick/Documentos/Proyectos/Amazonia-Viva/documentacion/rotacion-y-purga-secretos.md` (lines 1–163) and `/home/patrick/Documentos/Proyectos/Amazonia-Viva/documentacion/seguridad-implementada.md` (lines 1–144):
- **Zero leaked secrets:** Verified manually and via `grep -rnE` against actual values seen in `git show e99c488:amazoniaviva/settings.py` and `git show fce7974:amazoniaviva/settings.py` -> `CLEAN: no leaked historical secrets found`. `rotacion-y-purga-secretos.md:112–116` uses placeholders (`<VALOR_*_HISTORICO>`).
- **Complete external rotation steps:** Covers Cloudinary (`3.1`), PostgreSQL (`3.2`), SMTP (`3.3`), `SECRET_KEY`/JWT/sessions + `invalidar_sesiones` (`3.4`), and VPS/SSH/GitHub Secrets/Docker Hub/Wompi (`3.5`).
- **`git-filter-repo` purge steps:** Covers `--mirror` + `git bundle` backup, external `/tmp/secret-replacements.txt` with `umask 077`, `--replace-text` for `e99c488..250952e` (including `fce7974`), `--force --invert-paths` for `db.sqlite3`, `--path-glob '*.pyc'` (explicitly noting `--replace-text` cannot scrub binary `.pyc` constants), and all 7 obsolete paths, followed by `shred -u` and `git log --all` verification.
- **`main` preservation warning:** Prominent warning at lines 5–6 and line 93 of `rotacion-y-purga-secretos.md` and line 118 of `seguridad-implementada.md` forbidding history rewrites or modifying `main` until maintenance window after all waves are validated.

### 1.4 Verification Commands Executed
1. `git rev-parse main` -> `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (exit `0`).
2. `python3 scripts/versionamiento.py check` -> `Versión consistente: 5.28.1` (exit `0`).
3. `python3 -m unittest discover -s tests -p 'test_versionamiento.py'` -> `Ran 22 tests in 5.708s` / `OK` (exit `0`).
4. Repo-wide Python AST check (`74` remaining `.py` files, excluding `.git`, `node_modules`, `.agents`) -> `OK: 74 .py files` (exit `0`).
5. `HEALTHCHECK` host-resolver unit assertions -> `HEALTHCHECK resolver assertions passed` (exit `0`).
6. POSIX `sh -n` syntax check on `scheduler` and `backup` `command:` blocks (after simulating Compose `$$` -> `$` unescaping) -> `scheduler exit: 0`, `backup exit: 0`, `All POSIX sh syntax checks passed` (exit `0`).
7. Secret-leak scan across `documentacion/`, `amazoniaviva/settings.py`, `amazoniaviva/Dockerfile`, `docker-compose.yml`, `.env.example`, `.gitignore`, `.dockerignore` -> `CLEAN: no leaked historical secrets found` (exit `0`).

---

## 2. Logic Chain

1. All 7 obsolete paths are confirmed absent from disk, `db.sqlite3` is preserved locally, and `main` remains untouched at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`, proving `worker_m1_cleanup` completed the working-tree cleanup safely within sandbox constraints.
2. Static inspection, `HEALTHCHECK` resolver assertions, and POSIX `sh -n` validation confirm `docker-compose.yml` removes host port `5433`, isolates `db`/`scheduler`/`backup` on an `internal: true` network, enforces non-root execution on `backend`/`scheduler`, overrides `scheduler`'s inherited Gunicorn healthcheck, configures `pg_dump` backups with retention, and aligns with `.github/workflows/deploy.yml`.
3. Cross-checking `e99c488` and `fce7974` against `rotacion-y-purga-secretos.md` and `seguridad-implementada.md` confirms every exposed credential type and binary artifact (`*.pyc`, `db.sqlite3`) is covered by the rotation/purge plan with zero real secret values leaked and explicit protection of `main` until the maintenance window.

---

## 3. Quality Review & Adversarial Findings (Non-Blocking Minor / Caveats)

### Minor Findings (Non-Blocking)
1. **`.env.example` omits Compose `POSTGRES_*` and `BACKUP_*` variables** (`docker-compose.yml:124–125,173–175`, `.env.example`): `db` interpolates `${POSTGRES_DB}`, `${POSTGRES_USER}`, `${POSTGRES_PASSWORD}` from `.env` (pre-existing behavior), and `backup` accepts optional `BACKUP_RETENTION_DAYS` / `BACKUP_INTERVAL_SECONDS`. Fresh environments bootstrapped solely from `.env.example` will need those variables added manually.
2. **Healthcheck semantics on `scheduler` and `backup`** (`docker-compose.yml:82–83,93,150`):
   - `scheduler` executes `touch /tmp/scheduler.heartbeat` even when `expirar_pedidos` exits non-zero (caught by `|| echo ...`). This avoids container crash-loops on transient DB hiccups, but persistent `expirar_pedidos` errors will appear only in stderr logs rather than marking the container `unhealthy`.
   - `backup` healthcheck checks `pg_isready` + `[ -d /backups ]` rather than recent `.dump` file freshness, so repeated `pg_dump` failures will log to stderr without failing the healthcheck.
3. **`backup` container user** (`docker-compose.yml:113–165`): `backup` runs as `postgres:15-alpine`'s default user (`root`) with `security_opt: [no-new-privileges:true]` (without `cap_drop: ALL`), which is pragmatic for writing to a root-owned named volume `/backups` but less restricted than `scheduler`.
4. **Docs phrasing ahead of outside-sandbox `git rm --cached`** (`documentacion/seguridad-implementada.md:9,98`): States `db.sqlite3` and the test scripts are already removed from Git tracking; this becomes strictly true once the orchestrator/user runs the pending `git rm --cached` commands outside the read-only `.git` sandbox.

### Coverage Gaps / Caveats
- **Outside-sandbox Git index cleanup pending:** `git rm --cached db.sqlite3` and `git rm --cached amazoniaviva/__pycache__/*.pyc` (plus staging the 7 `D` working-tree deletions) could not run inside the sandbox and must be executed before committing.
- **No `docker` or `django` runtime in sandbox:** `docker compose config -q`, `docker build -f amazoniaviva/Dockerfile .`, `manage.py check`, `check --deploy --tag security`, and `python manage.py test autenticacion --noinput` remain unverified at runtime in this environment.

---

## 4. Conclusion

**Verdict: APPROVE.**  
The `M1_infra_secrets` deliverables from `worker_m1_infra` and `worker_m1_cleanup` satisfy all review criteria for `docker-compose.yml` hardening/healthchecks/scheduler/backups, `deploy.yml` compatibility, zero-leak rotation and `git-filter-repo` purge documentation, working-tree removal of the 7 obsolete paths, and strict preservation of `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`). No repository files were modified during this review.

---

## 5. Verification Method

1. Re-run working-tree, `main` ref, versioning, AST, and POSIX shell checks:
   ```bash
   git rev-parse main
   for p in create_test_users.py create_test_products.py update_test_products.py enrich_extra_attributes.py temp_views_0891f6b.py autenticacion/management/commands/reservar_hoy.py scratch; do test ! -e "$p" && echo "ABSENT: $p"; done
   python3 scripts/versionamiento.py check
   python3 -m unittest discover -s tests -p 'test_versionamiento.py'
   ```
2. Outside the sandbox (before committing `M1_infra_secrets`), complete the `.git/index` untrack step and verify `git ls-files` returns empty:
   ```bash
   git rm --cached db.sqlite3 amazoniaviva/__pycache__/__init__.cpython-312.pyc amazoniaviva/__pycache__/urls.cpython-312.pyc amazoniaviva/__pycache__/wsgi.cpython-312.pyc
   git ls-files db.sqlite3 create_test_users.py create_test_products.py update_test_products.py enrich_extra_attributes.py temp_views_0891f6b.py scratch autenticacion/management/commands/reservar_hoy.py 'amazoniaviva/__pycache__/*.pyc'
   ```
3. In CI or an environment with Docker and project Python dependencies installed:
   ```bash
   docker compose config -q
   docker build -f amazoniaviva/Dockerfile .
   python3 manage.py check
   DEBUG=false SECRET_KEY='test-key-at-least-fifty-characters-long-for-deploy-check' python3 manage.py check --deploy --tag security --fail-level WARNING
   python3 manage.py test autenticacion --noinput
   ```
4. **Invalidation conditions:** Any failure in `docker compose config -q`, `collectstatic` during `docker build`, `check --deploy --tag security`, or `scheduler`/`backup` container startup would invalidate runtime readiness and require follow-up fixes.
