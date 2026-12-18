# Hard Handoff Report — `explorer_m6a_i3_3` (`M6a_p1_backend_ops` Iteration 3 Cross-Module Sanity, Import/Contract & Readiness Audit)

- **Type**: Hard Handoff
- **Milestone**: `M6a_p1_backend_ops` (Iteration 3, Step a — Cross-Module Sanity, Import/Contract & Readiness Audit)
- **Timestamp (UTC)**: `2026-12-12T15:33:30Z`
- **Active Branch**: `docs/mej-005-pagos`
- **Protected Branch (`main`)**: `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (verified untouched)

---

## Executive Summary

Cross-module AST import/symbol/circularity inspection, linear migration-to-model schema parity replay (`0001..0023` vs `autenticacion/models.py`), and `M6a` readiness/contract verification across backend, Docker, Nginx, and GitHub Actions CI confirm **zero remaining backend/ops defects besides the single deterministic test/throttle issue flagged by Iteration 2 reviews (`autenticacion/tests.py:4009-4010` vs `autenticacion/throttles.py:61` on `REMOTE_ADDR='203.0.113.5'`)**.

---

## 1. Observation

### 1.1 Verification Commands & Verbatim Outputs

1. **Git branch & protected `main` verification**:
   - `git rev-parse main` → `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (exit `0`)
   - `git branch --show-current` → `docs/mej-005-pagos` (exit `0`)

2. **AST parse across all non-scratch `.py` files**:
   - `python3 -B -c "import ast, pathlib; ..."` → `AST_OK: 80` (exit `0`)

3. **AST import, dependency, internal symbol, circularity, and scope audit (`autenticacion/*.py`, `amazoniaviva/*.py`, `autenticacion/management/commands/*.py`, `autenticacion/migrations/*.py`)**:
   - `FILES_SCANNED: 50` (module/command files) + `MIGRATIONS_AST_OK: 25` (`__init__.py` + `0001..0023`)
   - `MISSING_DEPS: 0` (all third-party imports resolve against stdlib + `requirements.txt` 40 packages)
   - `MISSING_INTERNAL_MODS: 0`
   - `MISSING_INTERNAL_SYMS: 0`
   - `TOP_LEVEL_CYCLES: 0`
   - `ALL_LEVEL_CYCLES: 0` (no module-level or function-level circular imports)
   - Scope/undefined-name check across 75 files + expanded star-imports in `autenticacion/serializers.py` (`.models`) and `autenticacion/views.py` (`.serializers`, `.models`): `0` undefined names (`autenticacion/serializers.py UNDEFINED: []`, `autenticacion/views.py UNDEFINED: []`; single initial flag on `autenticacion/management/commands/seed_paquetes.py:130` verified by `view_file` to be a multi-clause set comprehension `{codigo for base in TOURS_DATA for codigo in base["modalidades"]}`).
   - URL symbol verification:
     - `amazoniaviva/urls.py`: `1` internal import (`autenticacion.throttles.AdminLoginThrottle`) verified.
     - `autenticacion/urls.py`: `62` explicit internal imports + `URLS_ATTR_CHECKED: 17, MISSING: []` (`views.*`, `vistas_liquidacion.*`, `vistas_reportes.*`) verified.
   - Unused imports check: `27` total across `autenticacion/`, of which only `2` new unused symbols were added in `autenticacion/tests.py` since `5a6ba92` (`signing` at line `16`, `connection` at line `18`); `Proveedor` in `autenticacion/views_productos.py:11` was pre-existing on the line edited to import `Categorias`. Zero unreferenced/dead symbols or typos in `worker_m6a` / `worker_m6a_i2` runtime modules (`throttles.py`, `uploads.py`, `views.py`, `views_productos.py`, `compras.py`, `vistas_experiencias.py`, `vistas_liquidacion.py`, `vistas_pagos.py`, `vistas_reportes.py`, `schemas.py`, `auth_emails.py`, `amazoniaviva/settings.py`, `amazoniaviva/urls.py`).

4. **Migration Dependency Graph & Schema Parity (`autenticacion/migrations/0001..0023` vs `autenticacion/models.py`)**:
   - `Migration files count: 24` (`0001_initial` .. `0023_detalles_venta_entregado_en`)
   - `Migration heads: ['0023_detalles_venta_entregado_en']`
   - Historical `0006`..`0008` split (`0006_turista_foto_portada` and `0006_items_fecha_reserva_and_more` -> `0007` -> `0008`) cleanly merges at `0009_merge_0006_turista_foto_portada_0008_items_cantidad`.
   - `Non-linear after 0009: []` (`0009` -> `0010` -> ... -> `0023` form a strict single-parent chain).
   - Full AST operation replay (`CreateModel`, `DeleteModel`, `AddField`, `RemoveField`, `AlterField`, `RenameField`, `AddConstraint`, `RemoveConstraint`, `AddIndex`, `RemoveIndex`, `AlterUniqueTogether`, including `CreateModel(options={'constraints': ...})`) vs `autenticacion/models.py`:
     - `Migrated models: 32 Code models: 32`
     - `Only in migrations: set()`
     - `Only in models.py: set()`
     - `TOTAL_SCHEMA_DIFFS: 0` (models, fields, constraints, indexes, and `unique_together` match 100%).
     - Field type & option parity (`max_length`, `null`, `blank`, `unique`, `max_digits`, `decimal_places`): `0` real diffs (only implicit `CloudinaryField` default `max_length=255` in migrations vs omitted in `models.py`).
     - Directly verified `0020_detalles_venta_fk_constraints_indices.py`, `0021_venta_envio_campos.py`, `0022_usuario_verificacion_terminos_docs.py` (sets `UsuarioManager()` and runs idempotent `marcar_usuarios_existentes_verificados` with `RunPython.noop` reverse), and `0023_detalles_venta_entregado_en.py` (`Detalles_Venta.entregado_en`, matching `autenticacion/models.py:550`).

5. **Versioning, Unit Tests & YAML Parsing**:
   - `python3 scripts/versionamiento.py check` → `Versión consistente: 5.28.1` (exit `0`)
   - `python3 -m unittest discover -s tests -v` → `Ran 22 tests in 3.024s` / `OK` (exit `0`)
   - `README.md:3` → `Versión: **5.28.1**`; `VERSION` → `5.28.1`
   - `yaml.safe_load` on `.github/workflows/deploy.yml` & `docker-compose.yml` → `DEPLOY_JOBS: ['verify', 'build-and-deploy']`, `COMPOSE_SERVICES: ['frontend', 'backend', 'scheduler', 'backup', 'db']` (exit `0`).

6. **Cross-Module Ops/CI/Env/Docker/Nginx Contract Checks**:
   - `SETTINGS_ENV_VARS_COUNT: 50` (`amazoniaviva/settings.py`) vs `.env.example`: `MISSING_IN_ENV_EXAMPLE: ['PASSWORD_CORREO']` (legacy fallback at `settings.py:30` for `EMAIL_HOST_PASSWORD` at `.env.example:35`; retirement documented in `documentacion/despliegue-y-operacion.md:61`).
   - `VITE_*` build args across `frontend_project/Dockerfile:8-30`, `.github/workflows/deploy.yml:138-148`, and `frontend_project/src/**`: `11` args, `DF_ARGS_MINUS_DF_ENVS: []`, `YML_ARGS_MINUS_DF_ARGS: []`, `DF_ARGS_MINUS_YML_ARGS: []`, `SRC_VITES_MINUS_DF_ARGS: []`.
   - Management commands invoked in `.github/workflows/deploy.yml:191-195` (`seed_groups`, `seed_actividades`, `seed_estandar_paquetes`, `seed_categorias_paquetes`, `seed_categorias_productos`) and `docker-compose.yml:82` (`expirar_pedidos`): `MISSING_MGMT_CMDS: []`.
   - Healthchecks & network isolation: `NGINX_HAS_HEALTHZ: True`, `FE_DF_HEALTHCHECK_HEALTHZ: True`, `COMPOSE_FE_HEALTHCHECK_ROOT: True`, `BACKEND_DF_PORT_8000: True`, `COMPOSE_BACKEND_PORT_8000: True`, `COMPOSE_DB_NO_HOST_PORTS: True`.
   - Git tracking / `.dockerignore` hygiene (AC1):
     - `create_test_users.py`, `create_test_products.py`, `update_test_products.py`, `enrich_extra_attributes.py`, `autenticacion/management/commands/reservar_hoy.py` are staged as deleted (`D`) in working tree and excluded in `.dockerignore:17-23`.
     - `db.sqlite3` and 3 `amazoniaviva/__pycache__/*.pyc` files (`__init__.cpython-312.pyc`, `urls.cpython-312.pyc`, `wsgi.cpython-312.pyc`) are ignored in `.gitignore:10` / `.dockerignore:14-15` and still present in the git index (`git ls-files`), with exact host cleanup commands (`git rm --cached ...`) documented in `documentacion/despliegue-y-operacion.md:13-22`.

7. **Confirmed Active Defect (`autenticacion/tests.py:4009-4010` vs `autenticacion/throttles.py:61`)**:
   - `python3 -c "import ipaddress; ..."` output:
     `[('203.0.113.5', True, False, False), ('198.51.100.20', True, False, False), ('8.8.8.8', False, False, True), ('172.18.0.10', True, False, False), ('::1', True, True, False), ('::ffff:8.8.8.8', False, False, True)]`
   - Because `'203.0.113.5'` (RFC 5737 `TEST-NET-3`) has `is_private=True`, `autenticacion/throttles.py:61` (`remote_ip.is_private or remote_ip.is_loopback`) enters the trusted-proxy XFF extraction branch and returns `'1.2.3.4'` instead of `'203.0.113.5'`, causing `autenticacion/tests.py:4010` to fail deterministically in Python 3.12+.
   - No other `203.0.113.*` or `is_private`-dependent `REMOTE_ADDR` assertion exists in `autenticacion/tests.py`.

---

## 2. Logic Chain

1. From Observations 1.1(2)–(3), all 50 backend/management Python modules and 25 migration files parse cleanly, resolve 100% of external imports against stdlib + `requirements.txt`, resolve 100% of internal module/symbol/URL imports, and exhibit zero circular imports or undefined names.
2. From Observation 1.1(4), `autenticacion/migrations/0001..0023` form a single-head (`0023_detalles_venta_entregado_en`) linear chain from `0009` onward with exact 32-model/field/constraint/index parity against `autenticacion/models.py`, indicating `makemigrations --check --dry-run` has no structural schema drift to detect.
3. From Observations 1.1(1), (5), and (6), `M6a` satisfies R1/R3 & AC1–AC9 across versioning (`5.28.1`), unit tests (`22/22`), YAML validity, env/build-arg/command/healthcheck/port contracts, and `main` preservation (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`), with the host-side `git rm --cached db.sqlite3 amazoniaviva/__pycache__/*.pyc` step already tracked in `documentacion/despliegue-y-operacion.md:13-22` and `M7_validation_certification`.
4. From Observation 1.1(7), the only remaining backend/ops defect blocking CI (`python manage.py test autenticacion --noinput`) is `autenticacion/tests.py:4009-4010` using `'203.0.113.5'` as a public IP against `autenticacion/throttles.py:61`.

---

## 3. Caveats

- **Absent Django / DRF / OpenPyXL / Docker / Nginx Runtimes in Host Sandbox**: `django`, `rest_framework`, `openpyxl`, `docker`, and `nginx` are not installed on this host, so runtime checks (`manage.py check`, `manage.py makemigrations --check --dry-run`, `DEBUG=false manage.py check --deploy --tag security --fail-level WARNING`, `manage.py test autenticacion --noinput`, and container builds) could not be executed locally and remain gated on CI / `M7_validation_certification`.
- **Minor Informational Notes (Non-Blocking)**:
  - `autenticacion/tests.py:16,18` has 2 unused imports (`signing`, `connection`) alongside 25 pre-existing unused imports in `autenticacion/`.
  - `db.sqlite3` and 3 `amazoniaviva/__pycache__/*.pyc` files remain in the git index (`git ls-files`) until the host commit step executes `git rm --cached` per `documentacion/despliegue-y-operacion.md:13-22`.

---

## 4. Conclusion

**Confirmed: No other backend or ops defect remains besides the `autenticacion/throttles.py:61` / `autenticacion/tests.py:4009-4010` (`203.0.113.5` `is_private=True`) issue.**

Once Iteration 3 updates `autenticacion/tests.py:4009-4010` to use a genuinely globally-routable IP (e.g., `'8.8.8.8'`) — and optionally tightens `autenticacion/throttles.py:61` to explicit private/loopback/link-local/ULA proxy networks — `M6a_p1_backend_ops` is cross-module consistent and ready for CI/Docker verification in `M7_validation_certification`.

---

## 5. Verification Method

Re-run the local verification suite after the Iteration 3 fix:
```bash
git rev-parse main                                  # expect: 8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7
git branch --show-current                           # expect: docs/mej-005-pagos
python3 scripts/versionamiento.py check             # expect: Versión consistente: 5.28.1
python3 -m unittest discover -s tests -v            # expect: Ran 22 tests ... OK
python3 -B -c "import ast, pathlib; files = sorted(p for p in pathlib.Path('.').rglob('*.py') if not any(x in p.parts for x in ('.git','.agents','venv','.venv','scratch')) and 'temp_views_' not in p.name); [ast.parse(p.read_text(encoding='utf-8'), filename=str(p)) for p in files]; print(f'AST_OK: {len(files)}')"
python3 -c "import yaml; yaml.safe_load(open('.github/workflows/deploy.yml')); yaml.safe_load(open('docker-compose.yml'))"
python3 -c "import ipaddress; ip=ipaddress.ip_address('8.8.8.8'); assert not ip.is_private and not ip.is_loopback and ip.is_global"
```
And in CI / Docker runtime (`python:3.12` + PostgreSQL):
```bash
python manage.py check
python manage.py makemigrations --check --dry-run
DEBUG=false python manage.py check --deploy --tag security --fail-level WARNING
python manage.py test autenticacion --noinput
```
**Invalidation conditions**: Any failure in `EndpointValidationAndCarryForwardTests.test_credentials_throttle_trusted_proxy_ip_extraction`, any unexpected `makemigrations --check --dry-run` diff, any `check --deploy` warning/error, or `git rev-parse main != 8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`.
