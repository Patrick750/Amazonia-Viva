# Handoff Report: `challenger_m2_1_r2` (`M2_data_detalles_venta`)

**Verdict: `CONFIRM`**

## 1. Observation

All 5 empirical verification tasks were executed directly against the repository at `/home/patrick/Documentos/Proyectos/Amazonia-Viva` without modifying any project source code:

1. **Git, Versioning, Unit Tests & Repo-Wide Syntax (Task 1)**
   - `git rev-parse main`: `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (untouched).
   - `git branch --show-current`: `docs/mej-005-pagos`.
   - `python3 scripts/versionamiento.py check`: exited 0 (`Versión consistente: 5.28.1`).
   - `python3 -m unittest discover -s tests -p 'test_versionamiento.py' -v`: exited 0 (`Ran 22 tests in 3.236s — OK`).
   - Repo-wide `ast.parse` across all 75 `.py` files (excluding `.git`, `node_modules`, `.venv`, `venv`): `syntax_errors=0`.

2. **AST & Structural Parity: `autenticacion/models.py` vs `autenticacion/migrations/0020_detalles_venta_fk_constraints_indices.py` (Task 2)**
   - `0020` `dependencies`: `[('autenticacion', '0019_ubicacion_compartida')]`.
   - `CheckConstraint`s: 15 in `models.py`, 15 in `0020`, exact 1:1 AST parity on `(model, name, condition)`. Zero `check=` kwargs anywhere in either file (all use Django 6.0 `condition=`).
   - `UniqueConstraint`s: 10 total in `models.py` (3 added in `0020`: `favorito_unico_usuario_producto`, `favorito_unico_usuario_paquete`, `exp_calificacion_unica_detalle` with exact `(model, name, fields, condition)` parity; 7 preexisting from earlier migrations).
   - `Index`es: 11 in `models.py`, 11 in `0020`, exact 1:1 AST parity on `(model, name, fields)`.
   - `on_delete=PROTECT` `ForeignKey`s: 7 `AlterField` operations in `0020` (`detalles_venta.producto`, `detalles_venta.paquete`, `paqueteturistico.agencia`, `productos.categorias`, `productos.proveedor`, `solicitudretiro.usuario`, `venta.usuario`) matching `models.py` attributes (`on_delete=models.PROTECT`, `related_name`, `verbose_name`, `null`, `blank`, `db_column`). Specifically:
     - `Detalles_Venta.producto`: `ForeignKey('Productos', on_delete=models.PROTECT, null=True, blank=True, db_column='producto', related_name='detalles_venta')`
     - `Detalles_Venta.paquete`: `ForeignKey('PaqueteTuristico', on_delete=models.PROTECT, null=True, blank=True, db_column='paquete', related_name='detalles_venta')`
   - Identifier lengths: all 29 constraint/index names in `0020` are `<= 63` characters (`long_identifiers: []`) and have zero name collisions with migrations `0001`–`0019`.

3. **Empirical Edge-Case Testing of `DATABASES` Conditional Logic (`amazoniaviva/settings.py:184-199`) (Task 3)**
   - Extracted the exact `if _default_db.get('ENGINE') in ...` + `DATABASES = {'default': _default_db}` AST statements from `amazoniaviva/settings.py` and executed against 5 edge cases:
     - SQLite `sqlite:///:memory:` (`{'ENGINE': 'django.db.backends.sqlite3', 'NAME': ':memory:'}`) → output unchanged (`{'ENGINE': 'django.db.backends.sqlite3', 'NAME': ':memory:'}`), zero `CONN_MAX_AGE`, `CONN_HEALTH_CHECKS`, or `OPTIONS`.
     - SQLite file (`{'ENGINE': 'django.db.backends.sqlite3', 'NAME': 'db.sqlite3'}`) → untouched.
     - PostgreSQL without query options → `CONN_MAX_AGE=60`, `CONN_HEALTH_CHECKS=True`, `OPTIONS={'connect_timeout': 10, 'options': '-c statement_timeout=30000 -c lock_timeout=10000'}`.
     - PostgreSQL with `OPTIONS={'sslmode': 'require', 'options': '-c search_path=public'}` → preserves `sslmode: 'require'`, adds `connect_timeout: 10`, merges `options` into `'-c search_path=public -c statement_timeout=30000 -c lock_timeout=10000'`.
     - `django.db.backends.postgresql_psycopg2` with `OPTIONS={'connect_timeout': 3, 'sslmode': 'verify-full'}` and env overrides → `setdefault` preserves explicit `connect_timeout: 3` while applying `DB_CONN_MAX_AGE`, `DB_STATEMENT_TIMEOUT_MS`, and `DB_LOCK_TIMEOUT_MS`.

4. **AST Verification of `autenticacion/tests.py` (Task 4)**
   - In `DataIntegrityAndReportsTests`: 20 `self.assertRaises(IntegrityError)` blocks found (lines 1393, 1400, 1405, 1416, 1421, 1428, 1430, 1432, 1434, 1437, 1442, 1447, 1453, 1461, 1465, 1475, 1477, 1479, 1481, 1490); **all 20** are wrapped in `transaction.atomic()` (`unwrapped_integrity: []`).
   - Across the entire `autenticacion/tests.py`: 14 `Detalles_Venta.objects.create(...)` calls found; **0** pass `0` for `producto` or `paquete` (`bad_dv_calls: []`).

5. **Runtime Environment Check (Task 5)**
   - `python3 manage.py check` exited with `ModuleNotFoundError: No module named 'django'` / `ImportError: Couldn't import Django` (`which python3` → `/usr/bin/python3`; no virtualenv or `django` package installed in host environment).

## 2. Logic Chain

1. Every verifiable static, structural, AST, and isolated-runtime claim in `worker_m2_schema_settings/handoff.md` was reproduced directly via Python AST inspection and execution of the extracted `DATABASES` block (Observations 1–4).
2. No discrepancies, `check=` Django 6.0 regressions, >63-char identifiers, migration collisions, missing `transaction.atomic()` wrappers, or `0`-sentinel `Detalles_Venta` test calls exist in the inspected files (Observations 2, 4).
3. The worker's inability to run `python3 manage.py check` is confirmed to be an honest host environment constraint (`django` absent from `/usr/bin/python3`, Observation 5).

## 3. Caveats

- Because `/usr/bin/python3` lacks `django` and `requirements.txt` packages (`dj_database_url`, `reportlab`, `openpyxl`, `psycopg2`), live Django execution (`manage.py check`, `makemigrations --check --dry-run`, `sqlmigrate autenticacion 0020`, `migrate` forward/reverse/forward, and `manage.py test autenticacion --noinput`) could not be run in this shell and remains required in Docker/CI.
- `DataIntegrityAndReportsTests.test_exportar_despacho_proveedor_xls_pdf_csv_y_escape_xml` depends on `autenticacion/vistas_reportes.py` (owned by `worker_m2_callers_reports`) at runtime.

## 4. Conclusion

**`CONFIRM`** — All M2 schema, migration `0020`, `DATABASES` configuration, `tests.py` integrity/test-fixture updates, versioning, and branch-protection invariants verified cleanly with zero bugs found in empirical static and isolated-logic checks.

## 5. Verification Method

Re-run the commands from Observations 1–5 in this repo; once inside the project's Docker/CI Python environment with `requirements.txt` installed, also execute:
```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py sqlmigrate autenticacion 0020
python manage.py migrate
python manage.py migrate autenticacion 0019
python manage.py migrate
python manage.py test autenticacion --noinput
```
**Invalidation conditions**: Any failure in the above commands, any non-empty `makemigrations --check --dry-run` output, or any deviation of `git rev-parse main` from `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`.
