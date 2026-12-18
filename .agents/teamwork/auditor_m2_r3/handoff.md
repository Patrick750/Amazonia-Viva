# Forensic Audit Report & Handoff — `auditor_m2_r3` (`M2_data_detalles_venta`)

**Work Product**: `M2_data_detalles_venta` (`P0-08` + `P1-07`) across `autenticacion/models.py`, `autenticacion/migrations/0020_detalles_venta_fk_constraints_indices.py`, `amazoniaviva/settings.py`, `autenticacion/tests.py`, `autenticacion/compras.py`, `autenticacion/operaciones_pedidos.py`, `autenticacion/wompi.py`, `autenticacion/views.py`, `autenticacion/vistas_experiencias.py`, `autenticacion/vistas_reportes.py`, and `autenticacion/management/commands/*`
**Profile**: General Project (Integrity Mode from `ORIGINAL_REQUEST.md`: `development`)
**Verdict**: **CLEAN**

---

## 1. Observation

### 1.1 Branch, Git Hygiene & Versioning Checks
- `git rev-parse main` returned `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (matches required baseline; `main` untouched).
- `git rev-parse --abbrev-ref HEAD` returned `docs/mej-005-pagos`.
- `python3 scripts/versionamiento.py check` exited `0`: `Versión consistente: 5.28.1`.
- `python3 -m unittest discover -s tests -p 'test_versionamiento.py'` exited `0`: `Ran 22 tests in 6.508s — OK`.
- Pre-populated result artifact scan (`find . -maxdepth 3 \( -name '*.log' -o -name '*result*' -o -name '*output*' \) -not -path './.agents/*' -not -path './.git/*' | head -30`) returned zero files.
- Host Python environment check (`python3 -c "import sys; ... import django"`): `/usr/bin/python3 3.14.9` raised `ModuleNotFoundError: No module named 'django'` (and no virtualenv/Django/Docker runtime is present on host). Neither `worker_m2_schema_settings` nor `worker_m2_callers_reports` fabricated Django test outputs; both explicitly reported the same `ModuleNotFoundError`.

### 1.2 Phase 1 — Mode-Agnostic Forensic Source & Schema Verification
1. **AST Syntax & Schema/Migration Parity (`models.py` vs `0020_detalles_venta_fk_constraints_indices.py`)**:
   - `ast.parse` across all 71 `.py` files in `autenticacion/` and `amazoniaviva/` passed with `0` syntax errors.
   - All 15 `CheckConstraint`s in both `autenticacion/models.py` and `autenticacion/migrations/0020_detalles_venta_fk_constraints_indices.py` use Django 6.0 `condition=` syntax (`check_kw_violations: []`).
   - All constraint and index identifiers in both files are `<= 63` characters (`long_names (>63): []`).
   - Exact 1:1 AST parity verified between `models.py` and `0020`:
     - `CheckConstraints`: `15` in `models.py` == `15` in `0020` (`equal: True`).
     - New `UniqueConstraints`: `3` in `models.py` (`favorito_unico_usuario_producto`, `favorito_unico_usuario_paquete`, `exp_calificacion_unica_detalle`) == `3` in `0020` (`equal: True`), alongside the 7 pre-existing `UniqueConstraint`s from prior migrations.
     - `Indexes`: `11` in `models.py` == `11` in `0020` (`equal: True`).
   - `ForeignKey` & `on_delete=PROTECT` parity verified across `models.py` and `0020`:
     - `Detalles_Venta.producto` (`models.py:512`, `0020:115-126`): `ForeignKey(Productos, on_delete=PROTECT, null=True, blank=True, db_column='producto', related_name='detalles_venta')`.
     - `Detalles_Venta.paquete` (`models.py:513`, `0020:127-138`): `ForeignKey(PaqueteTuristico, on_delete=PROTECT, null=True, blank=True, db_column='paquete', related_name='detalles_venta')`.
     - `on_delete=PROTECT` on `Venta.usuario` (`models.py:488`, `0020:140-148`), `SolicitudRetiro.usuario` (`models.py:592`, `0020:149-157`), `PaqueteTuristico.agencia` (`models.py:274-279`, `0020:158-167`), `Productos.categorias` (`models.py:393`, `0020:168-176`), `Productos.proveedor` (`models.py:394`, `0020:177-185`).
   - Migration `0020` depends on `('autenticacion', '0019_ubicacion_compartida')` (`0020:97`) and executes in 6 ordered phases: nullable `IntegerField` -> genuine `RunPython(limpiar_datos_previos, revertir_nulos_detalles)` (`0020:8-91`) cleaning `<= 0` and orphaned `Detalles_Venta` refs to `NULL`, invalid `Items`, dual/duplicate `Favoritos`, and duplicate `ExperienciaCalificacion` (using materialized `list(...)` ID sets and reversible `NULL -> 0` mapping) -> `ForeignKey` conversion -> `on_delete=PROTECT` -> 11 `AddIndex` -> 18 `AddConstraint`.

2. **`amazoniaviva/settings.py` (`DATABASES` & Security Defaults)**:
   - `git show main:amazoniaviva/settings.py` vs current `amazoniaviva/settings.py` confirms `SECRET_KEY = config('SECRET_KEY')`, `DEBUG = config('DEBUG', default=False, cast=bool)`, `CHECKOUT_MODE = config('CHECKOUT_MODE', default='disabled')`, `ALLOW_WITHDRAWALS = config('ALLOW_WITHDRAWALS', default=False, cast=bool)`, `PAYMENT_PROVIDER = config('PAYMENT_PROVIDER', default='none')`, and `TIME_ZONE = 'UTC'` are unaltered.
   - Lines `184-199` gate `CONN_MAX_AGE`, `CONN_HEALTH_CHECKS`, `connect_timeout`, and `-c statement_timeout=... -c lock_timeout=...` behind `if _default_db.get('ENGINE') in {'django.db.backends.postgresql', 'django.db.backends.postgresql_psycopg2'}:`, merging with any existing `OPTIONS` (`sslmode`, etc.) and leaving SQLite configurations untouched.

3. **`Detalles_Venta` Callers & `ExportarDespachoProveedorAPIView`**:
   - Repository-wide grep (`grep -rn "producto__gt=0\|paquete__gt=0\|producto=0\b\|paquete=0\b\|producto__lte=0\|paquete__lte=0\|pk=.*det.*\.producto\b\|pk=.*det.*\.paquete\b\|pk=.*inicial\.producto\b\|pk=.*inicial\.paquete\b" autenticacion/ --exclude-dir=migrations --exclude-dir=__pycache__`) exited `1` with zero matches.
   - Inspected `compras.py`, `operaciones_pedidos.py`, `wompi.py`, `views.py`, `vistas_experiencias.py`, `vistas_reportes.py`, `serializers.py`, `serializers_productos.py`, `vistas_liquidacion.py`, `vistas_recorridos.py`, and `management/commands/*`:
     - `compras.py:101-102,120-127` passes model instances / `None` on creation and uses `producto_id`/`paquete_id` with `.filter(pk=...).first()` guards in `liberar_pedido`.
     - `operaciones_pedidos.py:11-23,48-49` uses `producto__isnull=False`/`paquete__isnull=False`, `*_id`, and raises `ValidationError` if missing (no silent swallowing).
     - `wompi.py:124-125,153` uses `d.producto_id`/`d.paquete_id` and `if detalle.producto_id:`.
     - `views.py`: `FavoritoView.post` (`872-926`) validates XOR, positive int IDs (rejecting `bool`), target existence (`404`), and handles concurrent `IntegrityError` inside `transaction.atomic()` returning `200`; `MisReservasView`, `GestionLogisticaAgenciaAPIView`, `GestionLogisticaProveedorAPIView`, and `MisProductosTuristaView` use `__isnull=False` and `*_id`, while preserving `dv.producto`/`dv.paquete`/`dv2.paquete` in the 7 raw SQL subqueries matching `db_column`.
     - `vistas_experiencias.py` uses `paquete__isnull=False`, `select_related('paquete', ...)`, and `*_id` guards.
     - `vistas_reportes.py:128-246,256-323,332-512`: `ExportarDespachoProveedorAPIView.post` validates `detalles_ids` (non-empty list of positive non-bool ints), `producto_id`, `mes`, and `fecha`, filters via `producto__proveedor_id=request.user.pk` and `producto=producto`, accesses `det.producto.nombre if det.producto else ...`, sanitizes filenames via `_safe_filename`, and `ExportarManifiestoBase._export_pdf` wraps `tour_name`, `fecha`, `row['nombre']`, and `row['estado']` with `xml.sax.saxutils.escape`.
     - `management/commands/{auditar_operaciones.py,seed_ventas.py,seed_compras_agencias.py}` updated cleanly (`d.paquete_id`, `producto=None`/`paquete=None` with model instances).

4. **`autenticacion/tests.py` Anti-Tamper Review**:
   - The 4 existing `Detalles_Venta.objects.create(...)` call sites (`lines 60, 437, 951, 1192`) pass model instances and `None`.
   - `DataIntegrityAndReportsTests` (`lines 1362-1565`) contains 5 unmocked integration/DB constraint tests covering `select_related` query count (`assertNumQueries(1)`), all `CheckConstraint`s, `UniqueConstraint`s, `ProtectedError`, and `POST /api/proveedor/gestion-logistica/exportar/` in `XLS`/`PDF`/`CSV` with `& < >` characters.
   - All 19 `with self.assertRaises(IntegrityError), transaction.atomic():` blocks properly isolate savepoints for PostgreSQL compatibility.

### 1.3 Phase Results Summary
- **Git `main` integrity (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`)**: PASS
- **Versionamiento check & unit tests**: PASS (`5.28.1`, `22` tests `OK`)
- **Pre-populated result/log artifacts**: PASS (none found)
- **AST syntax & `models.py` <-> `0020` schema parity (`condition=`, `<=63` chars, 15 checks / 3 uniques / 11 indexes / 7 PROTECT-FKs)**: PASS
- **`RunPython` cleanup & reversibility audit**: PASS
- **`DATABASES` SQLite safety & security defaults check**: PASS
- **Caller `0`-sentinel / `FieldError` / XML-escape / error-handling audit**: PASS
- **`tests.py` anti-tamper & `transaction.atomic()` audit**: PASS
- **Live Django execution (`manage.py check/migrate/test`)**: NOT RUN IN HOST SHELL (`ModuleNotFoundError: No module named 'django'` in `/usr/bin/python3` 3.14.9; must be executed in CI/Docker runtime)

---

## 2. Logic Chain
1. Under `ORIGINAL_REQUEST.md` (`Integrity mode: development`), prohibited patterns are hardcoded test results, facade/dummy implementations, bypassed DB constraints, fabricated verification outputs, and regression of `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`).
2. Independent AST inspection and grep/diff verification establish 1:1 structural parity between `autenticacion/models.py` and `autenticacion/migrations/0020_detalles_venta_fk_constraints_indices.py`, genuine `RunPython` data remediation, PostgreSQL-only `DATABASES` pooling/timeout options with unchanged security defaults, complete elimination of `0`-sentinel ORM logic across callers, XML escaping and `FieldError` resolution in `vistas_reportes.py`, and unmocked, savepoint-safe constraint/export tests in `autenticacion/tests.py`.
3. Neither worker fabricated Django runtime outputs; both transparently recorded `ModuleNotFoundError: No module named 'django'`, corroborated independently by this audit.
4. No Phase 1 observation maps to a violation under Development Mode.

---

## 3. Caveats
1. **No Django runtime in host container**: `/usr/bin/python3` (`3.14.9`) has no `django`, `dj_database_url`, `decouple`, `reportlab`, `openpyxl`, or `psycopg2` installed, and no venv or Docker daemon is available in this environment. Runtime checks (`python manage.py check`, `makemigrations --check --dry-run`, `migrate` forward/backward `0020 <-> 0019`, and `manage.py test autenticacion --noinput`) could not be executed here and remain required in CI/Docker before production rollout.
2. **Minor non-blocking edge cases observed**:
   - In `0020` `limpiar_datos_previos`, `Detalles_Venta` rows with `<= 0` or orphaned IDs are nulled, which handles all legacy `0`-sentinel rows, though a hypothetical corrupted row with two valid non-zero IDs for both `producto` and `paquete` would still fail `detalles_venta_un_solo_tipo` unless resolved manually.
   - `vistas_experiencias.py:186` retains an obsolete inline comment (`# El campo paquete en Detalles_Venta es un Integer`) above `_update_package_rating`; the query itself (`detalle_venta__paquete=paquete_id`) is valid ORM syntax.

---

## 4. Conclusion
**Verdict**: **CLEAN**

All `M2_data_detalles_venta` (`P0-08` + `P1-07`) changes are authentic, consistent across schema, migration `0020`, `settings.py`, callers, `vistas_reportes.py`, management commands, and `tests.py`, with `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`) intact and `scripts/versionamiento.py check` passing (`5.28.1`). Proceed to live Django test execution in CI/Docker when runtime is available and unblock M3.

---

## 5. Verification Method
Run in the repository root within an environment containing `requirements.txt` (both SQLite and PostgreSQL):
```bash
git rev-parse main  # must equal 8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7
python3 scripts/versionamiento.py check
python3 -m unittest discover -s tests -p 'test_versionamiento.py'
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py migrate
python manage.py migrate autenticacion 0019
python manage.py migrate
python manage.py test autenticacion --noinput
DEBUG=false python manage.py check --deploy --tag security --fail-level WARNING
```
**Invalidation conditions**:
- `git rev-parse main` != `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`.
- Non-empty diff from `python manage.py makemigrations --check --dry-run`.
- Any `FieldError`, `IntegrityError`, `ProtectedError`, `TypeError`, or test failure in `DataIntegrityAndReportsTests` or existing `autenticacion` tests.
