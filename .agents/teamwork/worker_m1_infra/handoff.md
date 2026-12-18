# Handoff Report — `worker_m1_infra` (`M1_infra_secrets`)

**Handoff Type:** Partial (Items 2–7 completed and verified within local runtime constraints; Item 1 `git rm` / `git rm --cached` blocked by sandbox read-only `.git` filesystem and interactive `BypassSandbox` timeout)

---

## 1. Observation

### Git state & `P0-11` untracking attempt
- `git branch --show-current`: `docs/mej-005-pagos`
- `git rev-parse main`: `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (exit `0`, untouched)
- Sandboxed `git rm --cached db.sqlite3 && ...` exited with code `128`:
  `fatal: No se pudo crear '/home/patrick/Documentos/Proyectos/Amazonia-Viva/.git/index.lock': Sistema de ficheros de sólo lectura`
- Retrying with `BypassSandbox: true` timed out after 60s waiting for interactive user approval. Per tool constraints, no circumvention was attempted.
- `git ls-files db.sqlite3 create_test_users.py create_test_products.py update_test_products.py enrich_extra_attributes.py temp_views_0891f6b.py scratch autenticacion/management/commands/reservar_hoy.py 'amazoniaviva/__pycache__/*.pyc'` still outputs all 19 tracked paths:
  - `amazoniaviva/__pycache__/__init__.cpython-312.pyc`
  - `amazoniaviva/__pycache__/urls.cpython-312.pyc`
  - `amazoniaviva/__pycache__/wsgi.cpython-312.pyc`
  - `autenticacion/management/commands/reservar_hoy.py`
  - `create_test_products.py`
  - `create_test_users.py`
  - `db.sqlite3`
  - `enrich_extra_attributes.py`
  - `scratch/extract_changelog.py`, `scratch/refactor_views.py`, `scratch/test_axios.js`, `scratch/test_upload.py`, `scratch/test_zip.py`, `scratch/ux-form-audit/before-desktop.png`, `scratch/ux-form-audit/before-mobile.png`, `scratch/ux-form-audit/before-report.json`, `scratch/ux-form-audit/before-tablet.png`
  - `temp_views_0891f6b.py`
  - `update_test_products.py`

### Files modified / created (working tree, uncommitted)
- `autenticacion/tests.py`:
  - Removed unused `from io import StringIO` (was line 2) and `from django.core.management.base import CommandError` (was line 10), keeping `from django.core.management import call_command` (used in lines 697–897).
  - Removed `class ReservarHoyCommandTests(TestCase):` (was lines 1362–1385).
- `.gitignore`:
  - Added `*.py[cod]`, `*$py.class`, `*.sqlite3`, `*.sqlite3-journal`, `*.sqlite3-wal`, `*.sqlite3-shm`, `scratch/`, `temp_views_*.py`, `output.txt`, `backups/`, `*.dump`, `*.sql`, `*replacements*.txt`, `*.pem`, `*.key`, `.pytest_cache/`, `.coverage`, `htmlcov/`, `staticfiles/`, and normalized `__pycache__/`.
- `.dockerignore`:
  - Hardened exclusions (`.github`, `.vscode`, `.ecc`, `.agents`, `env`, `*.py[cod]`, `*.sqlite3-*`, `create_test_*.py`, `update_test_*.py`, `enrich_extra_attributes.py`, `autenticacion/management/commands/reservar_hoy.py`, `setup_dev.bat`, `backups`, `*.dump`, `*.sql`, `*replacements*.txt`, `*.pem`, `*.key`, `staticfiles`, `documentacion`, `tests`, `frontend_project/.vscode`).
  - Confirmed `frontend_project/src/assets/public/amazon_logo.png` exists (`1,081,112` bytes, referenced by `autenticacion/vistas_reportes.py:314,396`) and is **not** excluded by `.dockerignore`.
- `documentacion/rotacion-y-purga-secretos.md` (new):
  - Documented golden rule (rotate externally before purge), explicit warning not to rewrite history or alter `main` until maintenance window after all waves are validated, historical exposure inventory (`e99c488..250952e`, `fce7974`, `amazoniaviva/__pycache__/settings.cpython-312.pyc`, `db.sqlite3`, test scripts — zero real secrets included), per-service external rotation procedures (Cloudinary, PostgreSQL, SMTP, `SECRET_KEY`/JWT/sessions, VPS/SSH/GitHub Secrets/Docker Hub/Wompi), and safe `--mirror` `git-filter-repo` procedure (`--replace-text` + `--invert-paths` + `shred -u`).
- `documentacion/seguridad-implementada.md`:
  - Updated `Contención` row (line 9), `Pruebas y límites conocidos` (`db.sqlite3` note at line 98), and `Historial y credenciales externas` (lines 114–119) with cross-links to `rotacion-y-purga-secretos.md`.
- `amazoniaviva/settings.py`:
  - Reordered `'django.contrib.staticfiles'` before `'cloudinary_storage'` in `INSTALLED_APPS` (lines 74–75).
  - Extracted `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, `CLOUDINARY_API_SECRET`, `_CLOUDINARY_CONFIGURED`, added `CLOUDINARY_STORAGE`, and replaced `DEFAULT_FILE_STORAGE` + `STATICFILES_STORAGE` with Django 6 `STORAGES` (`default`: `MediaCloudinaryStorage` if `_CLOUDINARY_CONFIGURED` else `FileSystemStorage`; `staticfiles`: `whitenoise.storage.CompressedManifestStaticFilesStorage`).
  - Updated `STATIC_URL = '/static/'` (line 240).
- `amazoniaviva/Dockerfile`:
  - Added `--no-install-recommends` on `apt-get install`.
  - Created non-root system user/group `appuser` (`groupadd`/`useradd`), created `/app/staticfiles`, copied code with `COPY --chown=appuser:appuser . .`, switched to `USER appuser`.
  - Added `RUN SECRET_KEY=collectstatic-build-only-placeholder-key-0123456789abcdef python manage.py collectstatic --noinput` (single-`RUN` ephemeral var, no `ENV SECRET_KEY` or `ENV DEBUG`).
  - Added `HEALTHCHECK` using stdlib `urllib.request` against `http://127.0.0.1:8000/admin/login/` with `X-Forwarded-Proto: https` and `Host` resolved from `ALLOWED_HOSTS`.
  - Configured Gunicorn `CMD` with `--workers 3 --timeout 120 --max-requests 1000 --max-requests-jitter 100 --access-logfile - --error-logfile -`.
- `docker-compose.yml`:
  - Removed `ports: ["5433:5432"]` from `db`.
  - Isolated `db`, `scheduler`, and `backup` exclusively on `amazoniaviva-network` (`driver: bridge`, `internal: true`); kept `proxy-network` (`external: true`) on `frontend` and `backend` (`backend` attached to both networks).
  - Added `db` `healthcheck` (`pg_isready -h 127.0.0.1`), `frontend` `healthcheck` (`wget -q -O /dev/null http://127.0.0.1:80/`), `backend` `healthcheck` aligned with `amazoniaviva/Dockerfile` (`/admin/login/` with `X-Forwarded-Proto: https` and `Host` from `ALLOWED_HOSTS`), and `depends_on: condition: service_healthy`.
  - Added `scheduler` service (`patrick190/amazoniaviva_backend:latest`, 1-minute `expirar_pedidos` loop, inherited non-root user, `/tmp/scheduler.heartbeat` `healthcheck` override, `cap_drop: [ALL]`, `no-new-privileges:true`).
  - Added `backup` service (`postgres:15-alpine`, daily `pg_dump -Fc -Z 6` to `postgres_backups:/backups` with `BACKUP_RETENTION_DAYS` retention, `no-new-privileges:true`).

### Verification commands executed and exact outputs
1. `git rev-parse main` -> `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (exit `0`).
2. `python3 scripts/versionamiento.py check` -> `Versión consistente: 5.28.1` (exit `0`).
3. `python3 -m unittest discover -s tests -p 'test_versionamiento.py'` -> `Ran 22 tests in 3.187s` / `OK` (exit `0`).
4. Python AST parse check over 84 repo `.py` files:
   - `Checked 84 .py files; errors=1`
   - `ERROR: temp_views_0891f6b.py: UnicodeDecodeError: 'utf-8' codec can't decode byte 0xff in position 0: invalid start byte` (remaining 83 `.py` files, including `amazoniaviva/settings.py` and `autenticacion/tests.py`, parsed cleanly with zero syntax errors).
5. `HEALTHCHECK` host-resolver Python snippet AST & unit assertions (`localhost,127.0.0.1,api.adsoproject.dev`, `api.adsoproject.dev`, `.adsoproject.dev`, `*`, `''`) -> `HEALTHCHECK host resolver assertions passed!` (exit `0`).
6. `python3 manage.py check` -> exit `1`:
   `ModuleNotFoundError: No module named 'django'` / `ImportError: Couldn't import Django...`
7. `docker compose config` -> exit `127`:
   `bash: línea 21: docker: orden no encontrada`
8. `python3 -c "import yaml; ..."` -> `ModuleNotFoundError: No module named 'yaml'`

---

## 2. Logic Chain

1. Because `.git` is mounted read-only inside the execution sandbox (`index.lock` error, exit `128`) and unsandboxed execution timed out awaiting interactive approval, Item 1 (`git rm` / `git rm --cached`) could not mutate `.git/index` or remove `temp_views_0891f6b.py` / `reservar_hoy.py` / `scratch/`.
2. That directly explains why `git ls-files` still lists the 19 artifacts and why the repo-wide AST scan still sees `temp_views_0891f6b.py` (UTF-16LE) on disk, while all 83 UTF-8 `.py` files (including modified `amazoniaviva/settings.py` and `autenticacion/tests.py`) pass `ast.parse`.
3. Reordering `django.contrib.staticfiles` before `cloudinary_storage` in `amazoniaviva/settings.py` prevents `django-cloudinary-storage==0.3.0`'s `collectstatic` override from reading the removed `STATICFILES_STORAGE` attribute when `STORAGES` is adopted; gating `MediaCloudinaryStorage` on `_CLOUDINARY_CONFIGURED` prevents `ImproperlyConfigured` during CI/Docker build when Cloudinary env vars are absent.
4. Matching `/admin/login/` with `X-Forwarded-Proto: https` and an `ALLOWED_HOSTS`-derived `Host` header in both `amazoniaviva/Dockerfile` and `docker-compose.yml` satisfies Django's `SECURE_SSL_REDIRECT = not DEBUG` and `ALLOWED_HOSTS` checks without adding new endpoints or hitting write-on-GET views.
5. Overriding `HEALTHCHECK` in `docker-compose.yml` for `scheduler` avoids inheriting Gunicorn's HTTP probe from `patrick190/amazoniaviva_backend:latest`, while isolating `db`, `scheduler`, and `backup` on `amazoniaviva-network` (`internal: true`) closes host port `5433` and removes `db` from `proxy-network`.

---

## 3. Caveats

- **Item 1 (`git rm` / `git rm --cached`) is NOT yet executed in `.git/index`** due to sandbox `.git/index.lock` read-only constraint and `BypassSandbox` timeout.
- **Runtime Django and Docker validations did not execute** because neither `django`, `pyyaml`, nor `docker` is installed in this environment (`python3 manage.py check` exit `1`; `docker compose config` exit `127`). Full verification of `STORAGES`, `collectstatic`, `makemigrations --check`, `check --deploy --tag security`, `autenticacion` tests, `docker compose config`, and `docker build` must run in CI or an environment with project Python/Docker dependencies installed.

---

## 4. Conclusion

Items 2–7 of `M1_infra_secrets` are implemented in the working tree on `docs/mej-005-pagos`, `main` remains untouched at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`, and zero commits were created. Item 1 (`git rm` / `git rm --cached`) requires execution outside the sandbox by the orchestrator or user before staging/committing or validating `git ls-files` and `temp_views_0891f6b.py` removal.

---

## 5. Verification Method

1. Run the pending `P0-11` Git cleanup commands outside the sandbox:
   ```bash
   git rm --cached db.sqlite3
   git rm --cached amazoniaviva/__pycache__/__init__.cpython-312.pyc amazoniaviva/__pycache__/urls.cpython-312.pyc amazoniaviva/__pycache__/wsgi.cpython-312.pyc
   git rm create_test_users.py create_test_products.py update_test_products.py enrich_extra_attributes.py temp_views_0891f6b.py autenticacion/management/commands/reservar_hoy.py
   git rm -r scratch
   ```
2. Verify `git rev-parse main` equals `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` and `git ls-files db.sqlite3 create_test_users.py create_test_products.py update_test_products.py enrich_extra_attributes.py temp_views_0891f6b.py scratch autenticacion/management/commands/reservar_hoy.py 'amazoniaviva/__pycache__/*.pyc'` returns empty.
3. Re-run the AST check across all `.py` files (confirming 0 errors once `temp_views_0891f6b.py` is removed).
4. In an environment with Python requirements and Docker installed:
   - `python3 scripts/versionamiento.py check`
   - `python3 -m unittest discover -s tests -p 'test_versionamiento.py'`
   - `python3 manage.py check`
   - `DEBUG=false SECRET_KEY='test-key-at-least-fifty-characters-long-for-deploy-check' python3 manage.py check --deploy --tag security --fail-level WARNING`
   - `python3 manage.py test autenticacion --noinput`
   - `docker compose config -q`
   - `docker build -f amazoniaviva/Dockerfile .` and confirm `frontend_project/src/assets/public/amazon_logo.png` is present inside the image (`ls -l /app/frontend_project/src/assets/public/amazon_logo.png`).
