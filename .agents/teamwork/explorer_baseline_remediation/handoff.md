# Handoff Report — `explorer_baseline_remediation`

**Summary**: Completed read-only baseline audit on branch `docs/mej-005-pagos` (`5a6ba920cc6c105ab5851c0b534e17f3736f7ae8`) with `main` untouched at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (`v5.28.1`). Identified tracked database/test/scratch artifacts, `reservar_hoy.py` test coupling, container/nginx/CI hardening gaps, and local runtime constraints (`python3` 3.14.9 stdlib only; no `django`, `pip`, `node`, `npm`, `docker`, `psql`).

Full details are in `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_baseline_remediation/baseline_report.md`.

---

## 1. Observation

- **Git state**:
  - `git rev-parse --abbrev-ref HEAD` -> `docs/mej-005-pagos`
  - `git rev-parse HEAD` -> `5a6ba920cc6c105ab5851c0b534e17f3736f7ae8`
  - `git rev-parse main` -> `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (`tag: v5.28.1`)
  - `git status --short` -> `?? .agents/`
  - `git diff --name-status main..HEAD` -> `M documentacion/plan-mejoras-sistema.md`
  - `ls -1 autenticacion/migrations/ | sort` -> latest is `0019_ubicacion_compartida.py`.
- **Tracked artifacts via `git ls-files`**:
  - `db.sqlite3` (1.1 MB), `create_test_users.py`, `create_test_products.py`, `update_test_products.py`, `enrich_extra_attributes.py`, `autenticacion/management/commands/reservar_hoy.py`, `temp_views_0891f6b.py` (172 KB), 9 files under `scratch/` (`extract_changelog.py`, `refactor_views.py`, `test_axios.js`, `test_upload.py`, `test_zip.py`, `ux-form-audit/*`), `autenticacion/tests.py`, `tests/test_versionamiento.py`.
- **`reservar_hoy.py` & `autenticacion/tests.py`**:
  - `autenticacion/management/commands/reservar_hoy.py:12-14` has hardcoded `CORREOS = ['karolquesada76@gmail.com', 'ortizpatrick750@gmail.com']`, `PAQUETE = 'Caminata Ancestral Tikuna - Amazonia E'`, `AGENCIA = 'amazoniaexpeditions@test.com'`, and `_crear_reserva` (`lines 83-94`) writes `Venta(estado_pago='Simulado')`.
  - `autenticacion/tests.py:1362-1384` (`ReservarHoyCommandTests`) calls `call_command('reservar_hoy', ...)` in 3 tests.
  - `grep` confirmed no other code/CI/doc references to `reservar_hoy` or the root test/temp scripts.
- **Ignore & Container & CI files**:
  - `.gitignore:1-14` ignores `db.sqlite3` (yet tracked in Git) and does not ignore `scratch/`, `temp_views_*.py`, or test scripts.
  - `.dockerignore:1-14` excludes `*.sqlite3`, `scratch`, `temp_views_*.py`, but NOT `create_test_*.py`, `update_test_products.py`, `enrich_extra_attributes.py`, or `reservar_hoy.py` (nor `.agents`).
  - `amazoniaviva/Dockerfile:1-17` uses `python:3.12-slim`, `COPY . .`, `CMD ["gunicorn", "--bind", "0.0.0.0:8000", "amazoniaviva.wsgi:application"]`; lacks `collectstatic`, `--workers`, `--timeout`, non-root `USER`, `HEALTHCHECK`.
  - `docker-compose.yml:1-94` exposes `5433:5432` on `db` (line 53), lacks `HEALTHCHECK` on `db`/`backend`, lacks `pg_dump` backup service and 1-minute `expirar_pedidos` scheduler/cron.
  - `frontend_project/Dockerfile:6` runs `npm install` instead of `npm ci`.
  - `frontend_project/nginx.conf:1-23` provides minimal SPA routing with no security headers, `server_tokens off`, gzip, or asset cache headers.
  - `.github/workflows/deploy.yml:6-8,79` still includes `codex/mej-003-estandar-paquetes` alongside `main` (`workflow_run`).
- **Runtimes & Version check**:
  - `which python python3 node npm docker psql uv pip`: only `/usr/bin/python` and `/usr/bin/python3` (`3.14.9`) exist; `python3 -m django --version` -> `No module named django`; no venvs found.
  - `python3 scripts/versionamiento.py check` -> exit 0 (`Versión consistente: 5.28.1`).

## 2. Logic Chain

1. Because `db.sqlite3` was committed before/regardless of `.gitignore:8`, Git continues tracking it; `git rm` (or `git rm --cached`) is required to stop tracking it.
2. Because `create_test_users.py`, `create_test_products.py`, `update_test_products.py`, `enrich_extra_attributes.py`, and `autenticacion/management/commands/reservar_hoy.py` are tracked and not listed in `.dockerignore`, `amazoniaviva/Dockerfile:14` (`COPY . .`) packages all of them into the production backend image.
3. Because `autenticacion/tests.py:1362-1384` directly invokes `call_command('reservar_hoy', ...)`, deleting/untracking `reservar_hoy.py` without updating `autenticacion/tests.py` will cause `manage.py test autenticacion` to fail with `CommandError: Unknown command: 'reservar_hoy'`.
4. Because local Python `3.14.9` lacks `django` and `pip`/`uv`/`node`/`npm`/`docker`/`psql` are absent from PATH, Django tests, migrations check, deploy security check, and Vite builds cannot execute directly in this workspace without installing/activating a toolchain or running via GitHub Actions CI.

## 3. Caveats

- This investigation was strictly read-only and did not inspect `amazoniaviva/settings.py`, `autenticacion/models.py`, or frontend `src/` files (outside scope of this baseline task).
- `tests/test_versionamiento.py` was listed via `git ls-files` but not executed directly (only `scripts/versionamiento.py check` was executed as requested).
- No modification was made to any repository file or to `main`.

## 4. Conclusion

Baseline is verified and ready to guide Wave 1–3 remediation on branch `docs/mej-005-pagos` (`5a6ba920cc6c105ab5851c0b534e17f3736f7ae8`) while leaving `main` untouched at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`:
1. Untrack/remove `db.sqlite3`, `create_test_users.py`, `create_test_products.py`, `update_test_products.py`, `enrich_extra_attributes.py`, `temp_views_0891f6b.py`, `scratch/`, and handle `autenticacion/management/commands/reservar_hoy.py` together with `ReservarHoyCommandTests` (`autenticacion/tests.py:1362-1384`).
2. Update `.dockerignore` (exclude test/seed/dev/`.agents` files), `amazoniaviva/Dockerfile`, `docker-compose.yml`, `frontend_project/Dockerfile`, `frontend_project/nginx.conf`, and `.github/workflows/deploy.yml`.
3. Account for the lack of local Django/Node/Docker runtimes when planning validation steps.

## 5. Verification Method

Run the following read-only commands from `/home/patrick/Documentos/Proyectos/Amazonia-Viva`:
- `git rev-parse --abbrev-ref HEAD && git rev-parse HEAD && git rev-parse main`
- `git ls-files '*db.sqlite3*' '*test*' 'create_*' 'update_*' 'enrich_*' 'autenticacion/management/commands/reservar_hoy.py' '*temp_views_*' 'scratch/*'`
- `ls -1 autenticacion/migrations/ | sort | tail -n 5`
- `python3 scripts/versionamiento.py check`
- Inspect `baseline_report.md` at `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_baseline_remediation/baseline_report.md`.
