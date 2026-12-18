# Review & Adversarial Handoff Report — `reviewer_m1_1` (`M1_infra_secrets`)

**Handoff Type:** Hard  
**Verdict:** **`APPROVE`** *(code, configuration, working-tree cleanup, and documentation pass; `.git/index` untracking/staging and live Django/Docker runtime checks carry explicit sandbox caveats below)*

---

## Review Summary

**Verdict**: **APPROVE**  
**Overall Risk Assessment**: **LOW** (once pending `git rm --cached` and CI/staging runtime checks execute outside the sandbox)

No integrity violations, hardcoded test outputs, dummy implementations, or weakened security defaults were detected. Repository files were not modified during this review, and `main` remains untouched at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`.

---

## 1. Observation

### Git state & `main` reference
- `git rev-parse main` -> `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (exit `0`).
- `git branch --show-current` -> `docs/mej-005-pagos`.
- `git status --short` shows:
  - Modified (`M`): `.dockerignore`, `.gitignore`, `amazoniaviva/Dockerfile`, `amazoniaviva/settings.py`, `autenticacion/tests.py`, `docker-compose.yml`, `documentacion/seguridad-implementada.md`.
  - Unstaged deletions (`D`): `autenticacion/management/commands/reservar_hoy.py`, `create_test_products.py`, `create_test_users.py`, `enrich_extra_attributes.py`, `temp_views_0891f6b.py`, `update_test_products.py`, and all 9 files under `scratch/`.
  - Untracked (`??`): `documentacion/rotacion-y-purga-secretos.md` (and `.agents/`).
- `git ls-files db.sqlite3 create_test_users.py create_test_products.py update_test_products.py enrich_extra_attributes.py temp_views_0891f6b.py scratch autenticacion/management/commands/reservar_hoy.py 'amazoniaviva/__pycache__/*.pyc'` still outputs 19 tracked paths in `.git/index` (`amazoniaviva/__pycache__/*.pyc` [3], `db.sqlite3`, 6 root/command scripts, and 9 `scratch/*` files) because `.git` is read-only inside the sandbox (`worker_m1_infra/handoff.md` lines 12–13; `worker_m1_cleanup/handoff.md` line 108).

### Inspection of Focus Area 1 — `amazoniaviva/settings.py`
- `INSTALLED_APPS` (lines 67–81): `'django.contrib.staticfiles'` (line 74) precedes `'cloudinary_storage'` (line 75) and `'cloudinary'` (line 76).
- `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, `CLOUDINARY_API_SECRET` extracted via `config(..., default='')` (lines 82–84); `_CLOUDINARY_CONFIGURED = all([...])` (line 85).
- `CLOUDINARY_STORAGE` dict added (lines 94–98).
- `STORAGES` configured (lines 100–111):
  - `'default'`: `'cloudinary_storage.storage.MediaCloudinaryStorage'` when `_CLOUDINARY_CONFIGURED` else `'django.core.files.storage.FileSystemStorage'`.
  - `'staticfiles'`: `'whitenoise.storage.CompressedManifestStaticFilesStorage'`.
- `DEFAULT_FILE_STORAGE` and `STATICFILES_STORAGE` removed (`grep` across `autenticacion/` and `amazoniaviva/` confirms zero remaining occurrences).
- `STATIC_URL = '/static/'` (line 240), `STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')` (line 241).
- Security defaults preserved:
  - `DEBUG = config('DEBUG', default=False, cast=bool)` (line 40)
  - `if not SECRET_KEY or (not DEBUG and len(SECRET_KEY) < 50): raise ValueError(...)` (lines 41–42)
  - `CHECKOUT_MODE = config('CHECKOUT_MODE', default='disabled')` (lines 43–45)
  - `ALLOW_WITHDRAWALS = config('ALLOW_WITHDRAWALS', default=False, cast=bool)` (line 46)
  - `CORS_ALLOW_ALL_ORIGINS = False` (line 124), `SECURE_SSL_REDIRECT = not DEBUG` (line 138), `SESSION_COOKIE_SECURE = not DEBUG` (line 139), `CSRF_COOKIE_SECURE = not DEBUG` (line 140), `SECURE_HSTS_SECONDS = 31536000 if not DEBUG else 0` (line 141), `SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')` (line 144).

### Inspection of Focus Area 2 — `amazoniaviva/Dockerfile` & `docker-compose.yml`
- `amazoniaviva/Dockerfile`:
  - `apt-get install -y --no-install-recommends libpq-dev` (line 8).
  - Non-root user/group `appuser` created, `/app/staticfiles` created and `chown -R appuser:appuser /app` executed (lines 14–17), `COPY --chown=appuser:appuser . .` (line 19), `USER appuser` (line 21).
  - `RUN SECRET_KEY=collectstatic-build-only-placeholder-key-0123456789abcdef python manage.py collectstatic --noinput` (lines 23–24; 57-char ephemeral build-only value, no `ENV SECRET_KEY` or `ENV DEBUG` baked).
  - `HEALTHCHECK` (lines 28–29): probes `http://127.0.0.1:8000/admin/login/` with `'Host': host` resolved from `ALLOWED_HOSTS` (skipping `*`, prefixing `health.` for leading-dot wildcards) and `'X-Forwarded-Proto': 'https'`, asserting `resp.status == 200`.
  - `CMD` (line 31): `gunicorn --bind 0.0.0.0:8000 --workers 3 --timeout 120 --max-requests 1000 --max-requests-jitter 100 --access-logfile - --error-logfile - amazoniaviva.wsgi:application`.
- `docker-compose.yml`:
  - `db` service (lines 168–193): host port `5433:5432` removed; attached solely to `amazoniaviva-network` (`internal: true`, lines 196–198); `healthcheck` via `pg_isready`.
  - `backend` service (lines 31–66): aligned `healthcheck`, `depends_on: db: condition: service_healthy`, attached to `amazoniaviva-network` and `proxy-network`.
  - `scheduler` service (lines 69–110): 1-minute `python manage.py expirar_pedidos` loop, `/tmp/scheduler.heartbeat` `healthcheck`, `no-new-privileges:true`, `cap_drop: [ALL]`, `amazoniaviva-network` only.
  - `backup` service (lines 113–165): `postgres:15-alpine`, daily `pg_dump -Fc -Z 6` via atomic `.tmp` -> `mv` to `postgres_backups:/backups`, retention pruning via `BACKUP_RETENTION_DAYS`, `no-new-privileges:true`, `amazoniaviva-network` only.

### Inspection of Focus Area 3 — `.gitignore`, `.dockerignore`, `autenticacion/tests.py`, `amazon_logo.png`, Docs
- `.gitignore` (lines 1–35): ignores `db.sqlite3`, `*.sqlite3*`, `*.py[cod]`, `*$py.class`, `__pycache__/`, `scratch/`, `temp_views_*.py`, `output.txt`, `backups/`, `*.dump`, `*.sql`, `*replacements*.txt`, `*.pem`, `*.key`, `staticfiles/`.
- `.dockerignore` (lines 1–36): excludes `.git`, `.github`, `.vscode`, `.ecc`, `.agents`, `.env`, `.env.*` (`!.env.example`), `*.py[cod]`, `**/__pycache__`, `*.sqlite3*`, `scratch`, `temp_views_*.py`, `create_test_*.py`, `update_test_*.py`, `enrich_extra_attributes.py`, `autenticacion/management/commands/reservar_hoy.py`, `setup_dev.bat`, `backups`, `*.dump`, `*.sql`, `*replacements*.txt`, `*.pem`, `*.key`, `staticfiles`, `documentacion`, `tests`, `frontend_project/dist`, `frontend_project/.vscode`.
- `frontend_project/src/assets/public/amazon_logo.png`: verified on disk (`1,081,112` bytes), referenced by `autenticacion/vistas_reportes.py:314,396`, and NOT matched by any `.dockerignore` rule.
- `db.sqlite3`: verified preserved on disk (`1,056,768` bytes) for local development.
- `autenticacion/tests.py`: `git diff` confirms only `ReservarHoyCommandTests` (lines 1362–1385) and unused imports `from io import StringIO` and `from django.core.management.base import CommandError` were removed; `from django.core.management import call_command` remains at line 8 and is actively used at lines 697, 742, 814, 836, 880, 893, 896, 897. `grep` confirms zero remaining occurrences of `StringIO`, `CommandError`, `reservar_hoy`, or `ReservarHoy` in `autenticacion/tests.py`.
- `documentacion/rotacion-y-purga-secretos.md` & `documentacion/seguridad-implementada.md`: document external rotation first, historical range (`e99c488..250952e`, `fce7974`, `amazoniaviva/__pycache__/settings.cpython-312.pyc`, `db.sqlite3`, test scripts) without exposing any real secret values, and `--mirror` `git-filter-repo` procedure while explicitly forbidding `main` history rewrites prior to post-wave maintenance window.

### Independent Verification Commands Executed
1. `git rev-parse main && git branch --show-current && git status --short` -> `main` == `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`, branch `docs/mej-005-pagos` (exit `0`).
2. `python3 scripts/versionamiento.py check` -> `Versión consistente: 5.28.1` (exit `0`).
3. `python3 -m unittest discover -s tests -p 'test_versionamiento.py'` -> `Ran 22 tests in 5.958s` / `OK` (exit `0`).
4. AST parse of all 74 remaining `.py` files (excluding `.git`, `node_modules`, `.agents`) -> `OK: 74 files` (exit `0`).
5. `HEALTHCHECK` host-resolver Python assertion suite (6 edge cases including leading-dot wildcard `.adsoproject.dev`, `*`, empty string, whitespace) -> `host resolver OK` (exit `0`).
6. Cross-repo `grep` for `DEFAULT_FILE_STORAGE`, `STATICFILES_STORAGE`, `reservar_hoy`, `create_test_`, `update_test_`, `enrich_extra_attributes`, `temp_views_` -> zero code/test references remain (only `.dockerignore`, `.gitignore`, `CHANGELOG.md`, and security docs).

---

## 2. Logic Chain

1. **Django 6 `STORAGES` & `collectstatic` compatibility:** In Django, `get_commands()` iterates `reversed(apps.get_app_configs())` so earlier apps in `INSTALLED_APPS` override later ones. Placing `'django.contrib.staticfiles'` before `'cloudinary_storage'` ensures Django's built-in `collectstatic` runs instead of `django-cloudinary-storage==0.3.0`'s overridden `collectstatic` (which reads the removed `settings.STATICFILES_STORAGE`), while defining `CLOUDINARY_STORAGE` and gating `MediaCloudinaryStorage` on `_CLOUDINARY_CONFIGURED` allows `collectstatic` and CI runs without Cloudinary credentials to fall back cleanly to `FileSystemStorage`.
2. **Docker build & runtime health:** Creating `appuser`, setting `/app/staticfiles` ownership before `USER appuser`, and passing an inline 57-char `SECRET_KEY` solely to the `collectstatic` `RUN` layer satisfies `settings.py`'s production key check without leaking secrets into `ENV`. At runtime, `collectstatic`'s manifest populates `/app/staticfiles` for `CompressedManifestStaticFilesStorage`, and sending `X-Forwarded-Proto: https` + `ALLOWED_HOSTS`-derived `Host` to `/admin/login/` satisfies `SECURE_SSL_REDIRECT = not DEBUG` and `CommonMiddleware` host validation, yielding HTTP `200`.
3. **Docker context & test suite integrity:** `.dockerignore` excludes all test/scratch artifacts and `.env` while keeping `frontend_project/src/assets/public/amazon_logo.png` available for `autenticacion/vistas_reportes.py`. Removing `ReservarHoyCommandTests` and its two exclusive imports leaves `call_command` intact for the remaining 8 seed-command calls in `autenticacion/tests.py`.
4. **Non-blocking observations (adversarial review):**
   - *(Low/Minor)* In `docker-compose.yml:82-83`, `scheduler` runs `python manage.py expirar_pedidos || echo ...` followed unconditionally by `touch /tmp/scheduler.heartbeat`. Thus, if `expirar_pedidos` fails on every iteration (e.g., DB permissions or migration mismatch), the error logs to `stderr` while the container still reports `healthy`. Switching `;` to `&&` (optional follow-up) would surface persistent failures via healthcheck.
   - *(Caveat/Pending outside sandbox)* `.git/index` could not be mutated in the sandbox (`read-only .git`), so the 19 paths remain in `git ls-files` until `git rm --cached` / `git add -u` runs outside the sandbox before committing. Also `documentacion/seguridad-implementada.md:9` assumes those `git rm --cached` commands are executed before the commit is finalized.

---

## 3. Caveats

- **Sandbox `.git/index` read-only limitation:** `git rm --cached db.sqlite3`, `git rm --cached amazoniaviva/__pycache__/*.pyc`, and staging the working-tree `D` deletions could not be executed in the sandbox. Until executed outside the sandbox prior to committing, `git ls-files` continues to list the 19 paths.
- **Runtime dependencies unavailable in sandbox:** `django`, `pyyaml`, and `docker` are not installed in this environment (`which docker` -> none; `manage.py check` -> `No module named 'django'`). Django management/deploy/test checks and Docker Compose/image build checks were verified statically and via AST/unit assertions here, and must be confirmed in CI or a host with Python requirements and Docker installed.

---

## 4. Conclusion

**Verdict: `APPROVE`.** All `M1_infra_secrets` (`P0-11`, `P0-12`, `P0-03` infra) code, configuration, exclusion rules, test cleanup, and documentation in the working tree on `docs/mej-005-pagos` are verified sound, `main` is untouched (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`), and no defects or security regressions were found. Before committing `M1_infra_secrets`, the orchestrator/user must execute the pending `.git/index` untracking/staging commands outside the sandbox and run the Django/Docker verification commands in a full environment.

---

## 5. Verification Method

1. **Outside the sandbox (pre-commit Git index completion & verification):**
   ```bash
   git rev-parse main  # Must equal 8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7
   git rm --cached db.sqlite3
   git rm --cached amazoniaviva/__pycache__/__init__.cpython-312.pyc amazoniaviva/__pycache__/urls.cpython-312.pyc amazoniaviva/__pycache__/wsgi.cpython-312.pyc
   git add -u create_test_users.py create_test_products.py update_test_products.py enrich_extra_attributes.py temp_views_0891f6b.py autenticacion/management/commands/reservar_hoy.py scratch
   git ls-files db.sqlite3 create_test_users.py create_test_products.py update_test_products.py enrich_extra_attributes.py temp_views_0891f6b.py scratch autenticacion/management/commands/reservar_hoy.py 'amazoniaviva/__pycache__/*.pyc'  # Must return empty
   ```
2. **Local/CI Python & versioning checks:**
   ```bash
   python3 scripts/versionamiento.py check
   python3 -m unittest discover -s tests -p 'test_versionamiento.py'
   python manage.py check
   python manage.py makemigrations --check --dry-run
   DEBUG=false SECRET_KEY='ci-only-placeholder-key-with-more-than-fifty-characters-for-tests' python manage.py check --deploy --tag security --fail-level WARNING
   python manage.py test autenticacion --noinput
   ```
3. **Docker Compose & image build verification:**
   ```bash
   docker compose config -q
   docker build -f amazoniaviva/Dockerfile -t amazoniaviva-backend:verify .
   docker run --rm --entrypoint ls amazoniaviva-backend:verify -l /app/frontend_project/src/assets/public/amazon_logo.png /app/staticfiles
   ```
   **Invalidation conditions:** Any failure in `collectstatic`, `check --deploy --tag security`, `autenticacion` tests, missing `amazon_logo.png` inside the image, non-empty `git ls-files` after step 1, or any change to `git rev-parse main`.
