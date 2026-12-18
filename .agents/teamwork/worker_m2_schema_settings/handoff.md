# Handoff Report: `worker_m2_schema_settings` (`M2_data_detalles_venta` Part A)

## 1. Observation

### Initial State (`git diff --stat` & Branch Check)
- Active branch: `docs/mej-005-pagos`.
- Protected branch `main` verified at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` before and after all edits (untouched).
- Initial `git diff` showed:
  - `autenticacion/models.py`: a prior errored worker had partially applied M2 edits only to `PaqueteTuristico` (`agencia` `on_delete=models.PROTECT`, 2 `CheckConstraint`s, 1 `Index`) and `Productos` (`categorias`/`proveedor` `on_delete=models.PROTECT`, 2 `CheckConstraint`s, 1 `Index`), leaving `Items`, `Favoritos`, `Venta`, `Detalles_Venta`, `ReservaFecha`, `ExperienciaCalificacion`, and `SolicitudRetiro` unmodified.
  - `amazoniaviva/settings.py`: M1 `STORAGES` changes only; `DATABASES` block (`lines 171-180`) unmodified.
  - `autenticacion/tests.py`: M1 removal of `ReservarHoyCommandTests` only; `lines 58, 435, 949, 1190` still passed `0` to `Detalles_Venta.objects.create(...)`.
  - `autenticacion/migrations/`: ended at `0019_ubicacion_compartida.py`; no `0020_*` existed.

### Implemented Changes (Exclusive File Ownership)
1. **`autenticacion/models.py`**:
   - Reconciled existing partial edits on `PaqueteTuristico` and `Productos`.
   - `Items` (`Meta.constraints`): added `items_cantidad_positiva` (`Q(cantidad__gt=0)`), `items_precio_no_negativo` (`Q(precio__gte=0)`), and `items_producto_o_paquete_exclusivo`.
   - `Favoritos` (`Meta.constraints`): added partial `UniqueConstraint`s `favorito_unico_usuario_producto` (`condition=Q(producto__isnull=False)`) and `favorito_unico_usuario_paquete` (`condition=Q(paquetes__isnull=False)`), plus `favorito_producto_o_paquete_exclusivo`.
   - `Venta`: updated `usuario` to `on_delete=models.PROTECT`; preserved `venta_operacion_unica`, added `venta_total_no_negativo` (`Q(total__gte=0)`), and added indexes `idx_venta_estado_pago_vence`, `idx_venta_usuario_fecha`, `idx_venta_estado_pago`.
   - `Detalles_Venta`: converted `producto` and `paquete` to `models.ForeignKey(..., on_delete=models.PROTECT, null=True, blank=True, db_column='producto'/'paquete', related_name='detalles_venta')`; added `Meta.constraints` (`detalles_venta_cantidad_positiva`, `detalles_venta_precio_no_negativo`, `detalles_venta_un_solo_tipo` with `~(Q(producto__isnull=False) & Q(paquete__isnull=False))`) and `Meta.indexes` (`idx_detalles_venta_estado`, `idx_detalles_prod_estado`, `idx_detalles_paq_estado`).
   - `ReservaFecha`: added `reservafecha_cantidad_positiva` (`Q(cantidad__gt=0)`) and index `idx_reservafecha_paq_fecha`.
   - `ExperienciaCalificacion`: kept `detalle_venta = models.ForeignKey(..., related_name='calificacion')` and added `UniqueConstraint(fields=['detalle_venta'], name='exp_calificacion_unica_detalle')` + `exp_calificacion_puntuacion_1_5`.
   - `SolicitudRetiro`: updated `usuario` to `on_delete=models.PROTECT`; added `solicitud_retiro_monto_positivo` (`Q(monto__gt=0)`) and indexes `idx_retiro_usuario_estado`, `idx_retiro_fecha`.
   - All `CheckConstraint`s use Django 6.0.2 `condition=` syntax (zero `check=` kwargs) and all names are `<= 63` characters.

2. **`autenticacion/migrations/0020_detalles_venta_fk_constraints_indices.py`**:
   - Created with `dependencies = [('autenticacion', '0019_ubicacion_compartida')]`.
   - Executes in 6 ordered phases:
     - Phase 1: `AlterField` on `detalles_venta.producto` and `detalles_venta.paquete` to `IntegerField(blank=True, null=True)`.
     - Phase 2: `RunPython(limpiar_datos_previos, revertir_nulos_detalles)` converting `<= 0` and orphaned IDs in `Detalles_Venta` to `NULL`, cleaning invalid `Items`, normalizing/deduplicating `Favoritos`, and deduplicating `ExperienciaCalificacion` (with reversible `NULL -> 0` mapping on `Detalles_Venta`).
     - Phase 3: `AlterField` converting `detalles_venta.producto` and `detalles_venta.paquete` to `ForeignKey` with `db_column='producto'`/`'paquete'`, `null=True, blank=True`, `on_delete=PROTECT`, `related_name='detalles_venta'`.
     - Phase 4: `AlterField` `on_delete=PROTECT` on `venta.usuario`, `solicitudretiro.usuario`, `paqueteturistico.agencia`, `productos.categorias`, `productos.proveedor`.
     - Phase 5: 11 `AddIndex` operations matching `models.py`.
     - Phase 6: 18 `AddConstraint` operations (15 `CheckConstraint`s + 3 `UniqueConstraint`s) matching `models.py`.

3. **`amazoniaviva/settings.py`** (`DATABASES` block only, lines 171-196):
   - Builds `_default_db` via `dj_database_url.parse(config('DATABASE_URL'))` or PostgreSQL env fallback.
   - Only when `_default_db.get('ENGINE')` is `django.db.backends.postgresql` or `django.db.backends.postgresql_psycopg2`, applies `CONN_MAX_AGE` (`DB_CONN_MAX_AGE`, default `60`), `CONN_HEALTH_CHECKS = True`, and merges `connect_timeout` (`DB_CONNECT_TIMEOUT`, default `10`) + `-c statement_timeout=... -c lock_timeout=...` (`DB_STATEMENT_TIMEOUT_MS=30000`, `DB_LOCK_TIMEOUT_MS=10000`) into any existing `OPTIONS` (`sslmode`, etc.). SQLite remains untouched.

4. **`autenticacion/tests.py`**:
   - Imported `IntegrityError, transaction`, `ProtectedError`, `Favoritos`, `ExperienciaCalificacion`.
   - Updated the 4 `Detalles_Venta.objects.create(...)` sites (`SecurityTests.paid_detail`, `ConcurrencyTests.test_two_withdrawals_cannot_overcommit_balance`, `RecorridosGpsTests.reserva`, `GrupoRecorridoTests.reservar`) to pass model instances and `None` instead of `0`.
   - Added `DataIntegrityAndReportsTests(TestCase)` with 5 test methods:
     - `test_detalles_venta_foreign_keys_select_related_and_un_solo_tipo` (`assertNumQueries(1)` + `IntegrityError` when both FKs are set)
     - `test_check_constraints_reject_negative_or_invalid_values` (every `assertRaises(IntegrityError)` wrapped in `with transaction.atomic():`)
     - `test_unique_constraints_favoritos_y_calificacion` (partial unique constraints + XOR + `ExperienciaCalificacion` uniqueness)
     - `test_on_delete_protect_preserves_financial_and_catalog_history` (`ProtectedError` on `turista`, `proveedor`, `agencia`, `producto`, `paquete`)
     - `test_exportar_despacho_proveedor_xls_pdf_csv_y_escape_xml` (`POST /api/proveedor/gestion-logistica/exportar/` in `XLS`, `PDF`, `CSV` using `detalles_ids`, `paquete_id`+`mes`, `paquete_id`+`fecha`, with `& < >` characters in both product and buyer agency names).

### Verification Results Observed
- `ast.parse` on all 4 owned `.py` files + CheckConstraint `condition=` & `<= 63`-char name verification: **PASS**.
- AST parity check between `autenticacion/models.py` and `0020_detalles_venta_fk_constraints_indices.py`: **PASS** (`15 CheckConstraints, 3 new UniqueConstraints, 11 Indexes`).
- `python3 scripts/versionamiento.py check`: **PASS** (`Versión consistente: 5.28.1`).
- `python3 -m unittest discover -s tests -p 'test_versionamiento.py'`: **PASS** (`Ran 22 tests in 2.685s — OK`).
- `git rev-parse main`: `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (unchanged); `git rev-parse --abbrev-ref HEAD`: `docs/mej-005-pagos`.
- `python3 manage.py check`: **FAIL (environment)** — `ModuleNotFoundError: No module named 'django'` in `/usr/bin/python3` (`Python 3.14.9`).

## 2. Logic Chain
1. `Detalles_Venta` previously used `IntegerField` columns literally named `producto` and `paquete` with `0` sentinels. Converting to nullable `ForeignKey(..., db_column='producto'/'paquete', on_delete=models.PROTECT)` in 3 phases (nullable `IntegerField` -> `RunPython` cleanup -> `ForeignKey`) avoids `IntegrityError` during FK validation, preserves raw SQL column names in `views.py`, enables `select_related` in `ExportarDespachoProveedorAPIView`, and allows clean reversal via `revertir_nulos_detalles`.
2. Using `~(Q(producto__isnull=False) & Q(paquete__isnull=False))` for `detalles_venta_un_solo_tipo` prevents invalid dual-reference rows while avoiding migration `0020` failure if a legacy DB has orphaned IDs nulled by Phase 2.
3. Partial `UniqueConstraint`s on `Favoritos` solve SQL's `NULL != NULL` semantics on both PostgreSQL and SQLite. Keeping `ExperienciaCalificacion.detalle_venta` as `ForeignKey(..., related_name='calificacion')` with `UniqueConstraint` preserves `.calificacion.first()` callers.
4. Guarding `CONN_MAX_AGE`, `CONN_HEALTH_CHECKS`, and PostgreSQL `OPTIONS` behind `ENGINE in {'django.db.backends.postgresql', 'django.db.backends.postgresql_psycopg2'}` prevents `TypeError` on SQLite runs while merging existing query-string options (e.g., `sslmode`).
5. Wrapping every `assertRaises(IntegrityError)` in `with transaction.atomic():` prevents PostgreSQL `InFailedSqlTransaction` errors in `TestCase`.

## 3. Caveats
1. **No Django runtime in host Python**: `/usr/bin/python3` lacks `django` and project dependencies (`dj_database_url`, `reportlab`, `openpyxl`, `psycopg2`), so `manage.py check`, `makemigrations --check --dry-run`, `migrate`, and `manage.py test autenticacion` could not be executed in this container/host shell and must be run in the project's Docker/CI Python environment once `worker_m2_callers_reports` finishes as well.
2. **Co-dependency with `worker_m2_callers_reports`**: `DataIntegrityAndReportsTests.test_exportar_despacho_proveedor_xls_pdf_csv_y_escape_xml` exercises ReportLab PDF generation with `& < >` characters, which relies on XML escaping in `autenticacion/vistas_reportes.py` implemented by `worker_m2_callers_reports`.

## 4. Conclusion
All 4 owned files (`autenticacion/models.py`, `autenticacion/migrations/0020_detalles_venta_fk_constraints_indices.py`, `amazoniaviva/settings.py`, `autenticacion/tests.py`) are implemented per `explorer_m2_models/handoff.md` §4.1–4.2 and `explorer_m2_db_tests/handoff.md` §2.1–2.3, statically verified for syntax, Django 6.0 `CheckConstraint(condition=...)` compliance, and 1:1 schema/migration parity, with `main` untouched.

## 5. Verification Method
Run in a Python environment with `requirements.txt` installed (SQLite and PostgreSQL):
```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py sqlmigrate autenticacion 0020
python manage.py migrate
python manage.py migrate autenticacion 0019
python manage.py migrate
python manage.py test autenticacion --noinput
python3 scripts/versionamiento.py check
python3 -m unittest discover -s tests -p 'test_versionamiento.py'
git rev-parse main  # must equal 8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7
```
**Invalidation conditions**: Non-empty output from `makemigrations --check --dry-run`, any `FieldError`/`IntegrityError`/`ProtectedError` failure in `DataIntegrityAndReportsTests` or existing suites, `TypeError` when loading settings with `DATABASE_URL=sqlite:///:memory:`, or any change to `git rev-parse main`.
