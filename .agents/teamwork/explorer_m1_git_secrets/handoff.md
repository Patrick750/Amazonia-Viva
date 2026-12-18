# Handoff Report — `explorer_m1_git_secrets` (`M1_infra_secrets` / `P0-11`)

## 1. Observation

1. **Git tracking (`git ls-files`) & filesystem**:
   - `db.sqlite3` (`1,056,768` bytes, 37 tables: `autenticacion_usuario`: 91, `autenticacion_venta`: 396, `autenticacion_paqueteturistico`: 455, `autenticacion_productos`: 20, `autenticacion_retiro`: 1) is tracked in Git despite `db.sqlite3` appearing at `.gitignore:8` and `*.sqlite3` at `.dockerignore:9`.
   - Root test/temp scripts tracked in Git: `create_test_users.py` (hardcoded password `"pac131pap"` at lines 41, 66), `create_test_products.py` (`proveer@gmail.com` at line 12, `"pac131pap"` at line 25), `update_test_products.py` (`proveer@gmail.com` at line 12, dummy Cloudinary ID at line 69), `enrich_extra_attributes.py` (`proveer@gmail.com` at line 32), `temp_views_0891f6b.py` (`176,046` bytes, UTF-16LE dump of `views.py` at `0891f6b`).
   - `scratch/` contains 9 tracked files: `scratch/extract_changelog.py`, `scratch/refactor_views.py`, `scratch/test_axios.js`, `scratch/test_upload.py`, `scratch/test_zip.py`, `scratch/ux-form-audit/{before-desktop.png,before-mobile.png,before-report.json,before-tablet.png}`.
   - `autenticacion/management/commands/reservar_hoy.py` (95 lines) is tracked in Git, lacks `DEBUG`/`CHECKOUT_MODE` guards (unlike `setup_demo.py`, `enrich_data.py`, `seed_users.py`, `seed_products.py`, `seed_paquetes.py`, `seed_ventas.py`, `seed_compras_agencias.py`), and hardcodes personal emails at line 12.
   - Bonus hygiene finding: `amazoniaviva/__pycache__/__init__.cpython-312.pyc`, `urls.cpython-312.pyc`, and `wsgi.cpython-312.pyc` remain tracked in Git (`git ls-files`).
2. **Test references (`autenticacion/tests.py`)**:
   - `git grep -n -E '(call_command|StringIO|CommandError)' autenticacion/tests.py` shows `StringIO` is only used at lines `2` and `1368`, `CommandError` is only used at lines `10` and `1382`, and `ReservarHoyCommandTests` occupies lines `1362–1385`. `call_command` (line 9) is still used at lines `699, 744, 816, 838, 882, 895, 898, 899`.
3. **Runtime dependency on `frontend_project/`**:
   - `git grep` found `autenticacion/vistas_reportes.py:314,396` reading `os.path.join(settings.BASE_DIR, 'frontend_project', 'src', 'assets', 'public', 'amazon_logo.png')`.
4. **Ignore files & docs**:
   - `.gitignore` (14 lines) misses `*.sqlite3*`, `*.py[cod]`, `scratch/`, `temp_views_*.py`, `output.txt`, backup/purge patterns (`*.dump`, `*.sql`, `backups/`, `*replacements*.txt`, `*.pem`, `*.key`), and cache/static dirs.
   - `.dockerignore` (14 lines) misses `.agents`, `.ecc`, `.github`, `.vscode`, `env`, `*.sqlite3-*`, `*.py[cod]`, `create_test_*.py`, `update_test_*.py`, `enrich_extra_attributes.py`, `setup_dev.bat`, backup/purge patterns, `staticfiles`, `documentacion`, `tests`.
   - `documentacion/seguridad-implementada.md:9,98,114-119` and `documentacion/plan-seguridad.md:13-16` already reference `fce7974` and `e99c488`, Cloudinary/SECRET_KEY rotation, and `git-filter-repo`, but lack a dedicated operational runbook.
5. **Historical secret exposure (`git log` / `git show` redacted audit, zero values pasted)**:
   - `e99c488` (2026-02-18): hardcoded Django `SECRET_KEY` and PostgreSQL `DATABASES['default']` (`NAME`, `USER`, `PASSWORD`, `HOST`, `PORT`) in `amazoniaviva/settings.py`.
   - `787094e` / `806c737` (2026-03-17/18) and `7c12eb4` (2026-04-07): added hardcoded `CLOUDINARY_*` (`CLOUD_NAME`, `API_KEY`, `API_SECRET`) and `EMAIL_HOST_USER` in `amazoniaviva/settings.py`.
   - `fce7974` (2026-06-18): wrapped `SECRET_KEY`, `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, `CLOUDINARY_API_SECRET` in `config(..., default=...)` while retaining the hardcoded values as `default=` (until `250952e` on 2026-10-06), kept `EMAIL_HOST_USER` default, and updated `db.sqlite3`.
   - `e99c488`..`639f3cc`: committed compiled bytecode `amazoniaviva/__pycache__/settings.cpython-312.pyc` containing compiled literal constants of `settings.py`.
   - `.github/workflows/deploy.yml` uses GitHub Secrets (`VPS_HOST`, `VPS_USERNAME`, `VPS_SSH_KEY`, `DOCKER_USERNAME`, `DOCKER_PASSWORD`), with no plaintext VPS/SSH secrets in Git.
6. **Branch state**: Current branch is `docs/mej-005-pagos`; `main` was not touched. `git-filter-repo` is not installed in the current environment (`which git-filter-repo` failed).

## 2. Logic Chain

1. Because `db.sqlite3` and 3 `.pyc` files were committed before/independently of `.gitignore`, `.gitignore` does not stop Git from tracking them (`Observation 1`). Therefore `git rm --cached` is required for `db.sqlite3` (preserving local dev copy) and the 3 `.pyc` files, while `git rm` removes the obsolete test/temp/scratch files and `reservar_hoy.py`.
2. Because `ReservarHoyCommandTests` (`Observation 2`) invokes `call_command('reservar_hoy', ...)`, deleting `reservar_hoy.py` without updating `autenticacion/tests.py` breaks the test suite; removing `ReservarHoyCommandTests` and its exclusive imports (`StringIO`, `CommandError`, while keeping `call_command`) keeps `autenticacion/tests.py` clean.
3. Because `autenticacion/vistas_reportes.py` reads `frontend_project/src/assets/public/amazon_logo.png` (`Observation 3`), `.dockerignore` must exclude heavy/dev paths (`**/node_modules`, `frontend_project/dist`, `scratch`, test scripts, `.agents`, backup/replacement files, etc.) WITHOUT excluding `frontend_project/` wholesale.
4. Because `e99c488`, intermediate commits (`787094e`, `806c737`, `7c12eb4`), and `fce7974` exposed `SECRET_KEY`, `DATABASES`, `CLOUDINARY_*`, `EMAIL_HOST_USER`, `db.sqlite3`, AND binary bytecode `amazoniaviva/__pycache__/settings.cpython-312.pyc` (`Observation 5`), external rotation of all exposed/production credentials (Cloudinary, DB, SMTP, `SECRET_KEY`, VPS/SSH/GitHub Secrets) must precede a coordinated `git-filter-repo` purge that combines `--replace-text` AND `--invert-paths` (specifically including `--path db.sqlite3` and `--path-glob '*.pyc'`), executed on a fresh `--mirror` clone without altering `main` during the code remediation waves.

## 3. Caveats

- `git-filter-repo` is not installed locally in this environment; the purge procedure in `documentacion/rotacion-y-purga-secretos.md` is an operational runbook for the maintainer to execute during the coordinated maintenance window (after Wave 1–3 code changes are ready), NOT during the Worker's repo edits on `docs/mej-005-pagos`.
- Exact secret literals from `e99c488..250952e` were intentionally redacted and never recorded in `analysis.md` or `handoff.md`; the operator must populate the private `/tmp/secret-replacements.txt` locally when executing the purge.
- Other `seed_*` / `setup_demo.py` / `enrich_data.py` management commands were verified to have `DEBUG=true` and `CHECKOUT_MODE=demo` guards and were deliberately left in scope-out.

## 4. Conclusion

The Worker has a complete, copy-pasteable remediation plan in `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m1_git_secrets/analysis.md` covering:
1. Exact `git rm --cached` (`db.sqlite3`, 3 `.pyc` files) and `git rm` (`create_test_users.py`, `create_test_products.py`, `update_test_products.py`, `enrich_extra_attributes.py`, `temp_views_0891f6b.py`, `autenticacion/management/commands/reservar_hoy.py`, `scratch`) commands on `docs/mej-005-pagos`.
2. Exact edits to `autenticacion/tests.py` (lines 2, 10, 1361–1385).
3. Hardened `.gitignore` and `.dockerignore` contents preserving `frontend_project/src/assets/public/amazon_logo.png`.
4. Exact structure and operational content for `documentacion/rotacion-y-purga-secretos.md` and cross-reference updates in `documentacion/seguridad-implementada.md`, keeping `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`) untouched.

## 5. Verification Method

After the Worker applies the `P0-11` changes on `docs/mej-005-pagos`:
1. Verify untracking & deletion:
   ```bash
   git ls-files db.sqlite3 create_test_users.py create_test_products.py update_test_products.py enrich_extra_attributes.py temp_views_0891f6b.py scratch autenticacion/management/commands/reservar_hoy.py 'amazoniaviva/__pycache__/*.pyc'
   # Expected: empty output (0 files)
   ```
2. Verify `main` branch integrity:
   ```bash
   git rev-parse main
   # Expected: 8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7
   ```
3. Verify tests, Django checks, and versioning:
   ```bash
   python scripts/versionamiento.py check
   python manage.py check
   python manage.py test autenticacion --noinput
   ```
4. Verify Docker build context (if Docker daemon is available) confirms none of `db.sqlite3`, `scratch`, `.env`, `create_test_*.py`, `reservar_hoy.py`, or `.agents` are inside `/app`, while `/app/frontend_project/src/assets/public/amazon_logo.png` is present.
5. Invalidation condition: if `git ls-files` returns any removed target file, `ReservarHoyCommandTests` still exists in `autenticacion/tests.py`, `amazon_logo.png` is excluded from the backend Docker context, or any real secret literal appears in docs/reports.
