# Handoff Report: `reviewer_m2_2_r3` — M2 Focus 2 (`P0-08` Part B Callers & `P1-07` `vistas_reportes.py`)

**Verdict**: **APPROVE**

---

## 1. Observation

### 1.1 Git & Environment Checks
- `git rev-parse main`: `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (untouched).
- `git branch --show-current`: `docs/mej-005-pagos`.
- `python3 scripts/versionamiento.py check`: `Versión consistente: 5.28.1` (exit 0).
- `python3 -m unittest discover -s tests -v`: `Ran 22 tests in 5.681s` — `OK` (exit 0).
- `ast.parse` across all 12 relevant `.py` files (`compras.py`, `operaciones_pedidos.py`, `wompi.py`, `views.py`, `vistas_experiencias.py`, `vistas_reportes.py`, `auditar_operaciones.py`, `seed_ventas.py`, `seed_compras_agencias.py`, `models.py`, `tests.py`, `migrations/0020_detalles_venta_fk_constraints_indices.py`): `AST_OK: 12` (exit 0).
- Host `/usr/bin/python3` does not have `django` installed (`which python3` -> `/usr/bin/python3`, no virtualenv/pytest/django-admin found); live Django checks (`manage.py check`, `makemigrations --check --dry-run`, `manage.py test autenticacion --noinput`) could not run on this host.

### 1.2 Contract Cross-Check (`models.py` & `0020` & `tests.py`)
- `autenticacion/models.py:512-513` and `autenticacion/migrations/0020_detalles_venta_fk_constraints_indices.py:118-137` define:
  - `producto = models.ForeignKey(Productos, on_delete=models.PROTECT, null=True, blank=True, db_column='producto', related_name='detalles_venta')`
  - `paquete = models.ForeignKey(PaqueteTuristico, on_delete=models.PROTECT, null=True, blank=True, db_column='paquete', related_name='detalles_venta')`
- Because `db_column='producto'` and `db_column='paquete'` preserve the legacy DB column names, all 7 raw SQL subqueries in `autenticacion/views.py:267, 275, 647, 648, 655, 800, 801` (`dv.paquete`, `dv2.paquete`, `dv.producto`) remain SQL-compatible as-is.
- `autenticacion/tests.py:1518-1576` (`DataIntegrityAndReportsTests.test_exportar_despacho_proveedor_xls_pdf_csv_y_escape_xml`) exercises `POST /api/proveedor/gestion-logistica/exportar/` with `detalles_ids`, `paquete_id` + `mes`, `paquete_id` + `fecha` across `XLS`, `PDF`, and `CSV` using product/agency names containing `&`, `<`, and `>`. All request/response expectations align with `autenticacion/vistas_reportes.py:121-246` and `332-512`.

### 1.3 File-by-File Verification
1. **`autenticacion/compras.py`**:
   - `procesar_compra` (`101-103`): creates `Detalles_Venta` with `producto=obj if producto else None, paquete=None if producto else obj`.
   - `liberar_pedido` (`120-128`): orders by `('producto_id', 'paquete_id')`, checks `det.producto_id` / `det.paquete_id`, uses `.select_for_update().filter(pk=...).first()` guarded by `if producto:`.
2. **`autenticacion/operaciones_pedidos.py`**:
   - `cambiar_producto` (`11-12, 18-23`): filters `producto__isnull=False`, passes `pk=inicial.producto_id`, guards `if not detalle.producto_id`, and fetches `Productos.objects.select_for_update().filter(pk=detalle.producto_id).first()` raising `ValidationError` if missing.
   - `cancelar_tour` (`48-49`): filters `paquete__isnull=False`, passes `pk=inicial.paquete_id`, passes `paquete` instance to `ReservaFecha.objects.filter(venta=detalle.venta, paquete=paquete)`.
3. **`autenticacion/wompi.py`**:
   - `procesar_evento` (`124-125, 153`): builds owner PK lists via `[d.producto_id for d in detalles if d.producto_id]` / `[d.paquete_id for d in detalles if d.paquete_id]` and checks `if detalle.producto_id`. Line `167` (`VOIDED`) intentionally preserved for M3 (`P0-04`).
4. **`autenticacion/views.py`**:
   - Raw SQL (`267, 275, 647, 648, 655, 800, 801`): `dv.paquete`, `dv2.paquete`, `dv.producto` verified against `db_column`.
   - `FavoritoView.post` (`870-933`): enforces strict XOR between `producto` and `paquetes` (`400`), rejects bools/non-ints/`<=0` (`400`), checks target existence (`404`), and creates inside `with transaction.atomic():` catching `IntegrityError` to return the existing record with `200`.
   - `MisReservasView.get` (`1670, 1676, 1716`), `GestionLogisticaAgenciaAPIView.get` (`1858, 2002-2003`), `GestionLogisticaProveedorAPIView.get` (`2072`), and `MisProductosTuristaView.get` (`2244, 2252, 2274-2275, 2288`) all migrated from `__gt=0`/raw attribute reads to `__isnull=False` and `*_id`.
5. **`autenticacion/vistas_experiencias.py`**:
   - `ExperienciasDashboardView.get` (`35, 44, 49, 53, 55, 57-58`): adds `'paquete'` to `select_related`, uses `det.paquete_id` for `ReservaFecha` lookups/dict keys/IDs and `det.paquete` for `.nombre`.
   - `SubirEvidenciaView.post` (`121`): guards `not detalle.paquete_id` and queries `pk=detalle.paquete_id`.
   - `DetalleFeedbackView.get`/`post` (`147, 151, 178-181`): `.select_related('paquete')`, `detalle.paquete`, and `detalle.paquete_id` / `detalle.producto_id`.
   - `MisExperienciasTuristaView.get` (`227, 231, 239-241, 246, 250`) and `DescargarEvidenciasZipView.get` (`287`): migrated cleanly.
6. **`autenticacion/vistas_reportes.py`**:
   - `ExportarDespachoProveedorAPIView.post` (`135-240`): validates `detalles_ids` (non-empty list of positive non-bool `int`s -> 400), `producto_id` (positive int -> 400), `mes` (`1900 <= y <= 9999`, `1 <= m <= 12` -> 400), `fecha` (`date.fromisoformat` -> 400); filters `producto=producto`; adds `or 'N/A'` on `turista.numero_identidad` (`212`); handles `det.producto` safely (`215`); sanitizes `filename` (`236`).
   - `ExportarVentasGlobalesMensualAPIView.post` (`263-271, 304, 315`): validates `1900 <= y <= 9999` and `1 <= m <= 12`, adds `or 'N/A'` fallback, uses `prod_map.get(det.producto_id, f'Prod#{det.producto_id}')`.
   - `ExportarManifiestoBase` (`335-512`): `_safe_filename` strips unsafe characters/quotes/newlines in CSV/XLSX/PDF `Content-Disposition`; `_export_pdf` wraps `tour_name`, `fecha`, `row['nombre']`, and `row['estado']` in `xml.sax.saxutils.escape(str(... or ''))`.
7. **`autenticacion/management/commands/`**:
   - `auditar_operaciones.py:16` (`if d.paquete_id`), `seed_ventas.py:65-66, 101-102` (`paquete=paquete, producto=None` / `paquete=None, producto=producto`), `seed_compras_agencias.py:68-69` (`paquete=None, producto=producto`).
8. **Remaining `autenticacion/` Callers Sweep**:
   - Checked `serializers.py`, `serializers_productos.py`, `vistas_recorridos.py`, `vistas_liquidacion.py`, `admin.py`, `views_productos.py`, `vistas_pagos.py`, `retiros.py`, and `expirar_pedidos.py`.
   - `grep` for `producto__gt=0`, `paquete__gt=0`, `== 0`/`!= 0` on `producto`/`paquete`, `pk=*.producto`, `pk=*.paquete` returned zero matches across all non-migration files.
   - `serializers.py:371-372` (`.values('paquete')`) and `vistas_recorridos.py:290` (`.values_list('venta_id', 'paquete')`) return raw integer FK IDs in Django ORM, compatible with `int` keys/tuples.

---

## 2. Quality Findings & Challenge Summary

**Overall Risk Assessment**: **LOW** (no integrity violations, no blockers).

### Verified Claims
- All 9 file change summaries in `worker_m2_callers_reports/handoff.md` -> verified directly via `view_file` and `git diff HEAD` -> **PASS**.
- `ast.parse` on edited files -> verified (`AST_OK: 12`) -> **PASS**.
- Zero remaining `__gt=0` / `0`-sentinel / raw `pk=det.producto` patterns in `autenticacion/` -> verified via regex `grep` -> **PASS**.
- `_safe_filename` & `xml.sax.saxutils.escape` edge cases (`&`, `<`, `>`, `None`, `""`, `"..."`, `\r\n"`) -> verified in Python -> **PASS**.
- `python3 scripts/versionamiento.py check` & `git rev-parse main` -> verified -> **PASS**.

### Minor Findings (Non-Blocking)
1. **[Minor] Stale comment in `autenticacion/vistas_experiencias.py:186`**
   - What: `# El campo paquete en Detalles_Venta es un Integer` remains inside `_update_package_rating`.
   - Suggestion: Remove or update comment in a future cleanup pass.
2. **[Minor] Missing PostgreSQL int32/int64 upper bound on `FavoritoView.post` (`autenticacion/views.py:883-891`) and float truncation in `ExportarDespachoProveedorAPIView.post` (`autenticacion/vistas_reportes.py:159`)**
   - What: Passing an oversized integer like `10**25` to `FavoritoView.post` (`Productos.objects.filter(pk=producto_id).exists()`) can raise PostgreSQL `DataError` (500); passing JSON float `1.5` as `paquete_id` to `ExportarDespachoProveedorAPIView.post` silently truncates via `int(1.5) == 1`.
   - Suggestion: Optional future hardening (`parsed <= 2147483647` / reject `isinstance(val, float)`).
3. **[Out-of-Scope Observation] `ExportarManifiestoAgenciaAPIView.post` (`autenticacion/vistas_reportes.py:39-50`)**
   - Already noted in `worker_m2_callers_reports/handoff.md` Caveats: `paquete_id`/`fecha`/`mes` validation on the agency export endpoint was outside M2's scope (though it inherits `_safe_filename` and `_export_pdf` XML escaping).

### Coverage Gaps
- Live Django ORM/migration/report execution (`manage.py check`, `makemigrations --check --dry-run`, `manage.py test autenticacion --noinput`) — risk level: **medium** — must run in the Django 6.0.2 environment / CI container before closing the M2 gate.

---

## 3. Logic Chain

1. Cross-checking `models.py:512-513` and `0020:118-137` confirms `Detalles_Venta.producto` and `Detalles_Venta.paquete` are nullable `ForeignKey`s with `on_delete=models.PROTECT` and `db_column='producto'` / `'paquete'`.
2. Because `db_column` preserves the SQL column names, keeping the 7 raw SQL subqueries (`dv.paquete`, `dv2.paquete`, `dv.producto`) in `views.py` unchanged is correct and avoids breaking PostgreSQL/SQLite queries.
3. Because ORM writes no longer accept `0` or raw integer PKs on `ForeignKey` fields, updating `compras.py`, `seed_ventas.py`, and `seed_compras_agencias.py` to pass instances / `None` prevents `ValueError`, while replacing `__gt=0` with `__isnull=False` and ID reads/keys with `*_id` prevents `FieldError`, `TypeError`, and silent dict-lookup misses.
4. `FavoritoView.post` enforces the exact XOR and uniqueness invariants codified on `Favoritos` in `models.py:445-464`, using a savepoint (`transaction.atomic()`) to handle concurrent duplicate requests cleanly without poisoning outer transactions.
5. `vistas_reportes.py` validates inputs on `ExportarDespachoProveedorAPIView` and `ExportarVentasGlobalesMensualAPIView`, sanitizes `Content-Disposition` filenames, and XML-escapes all dynamic `Paragraph(...)` values in `_export_pdf`, matching `DataIntegrityAndReportsTests.test_exportar_despacho_proveedor_xls_pdf_csv_y_escape_xml`.
6. Independent checks (`ast.parse`, repo-wide regex sweep, `versionamiento.py check`, `tests/test_versionamiento.py`, helper edge-case checks, `git rev-parse main`) all pass with zero integrity issues.

---

## 4. Caveats

- System `/usr/bin/python3` lacks `django`, `openpyxl`, and `reportlab`, so runtime Django tests (`python manage.py test autenticacion --noinput`) and `manage.py check` / `makemigrations --check --dry-run` could not be executed locally by this reviewer.
- `main` branch (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`) and all repository source files were left completely untouched.

---

## 5. Conclusion

**Verdict**: **APPROVE**

`worker_m2_callers_reports`'s M2 Part B (`P0-08` callers) and `P1-07` (`vistas_reportes.py`) implementation is accurate, complete across `autenticacion/`, free of leftover `0`-sentinel/`__gt=0`/raw `.producto`/`.paquete` ID bugs, aligned with `models.py` (`db_column`, `PROTECT`, `CheckConstraint`/`UniqueConstraint`) and `tests.py`, and passes all locally runnable static and unit checks. Gate closure remains contingent on executing the Django test suite in the project's Django 6.0.2 environment.

---

## 6. Verification Method

Run in the project's Django 6.0.2 environment (or CI container) to confirm runtime execution:
```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test autenticacion --noinput
python3 scripts/versionamiento.py check
python3 -m unittest discover -s tests -v
git rev-parse main
```
**Invalidation conditions**:
- Any failure in `python manage.py test autenticacion --noinput` (especially `DataIntegrityAndReportsTests` or `SecurityTests`).
- Any `FieldError`, `ValueError`, `TypeError`, or `AttributeError` in `compras`, `operaciones_pedidos`, `wompi`, `views`, `vistas_experiencias`, `vistas_reportes`, or management commands.
- `git rev-parse main` != `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`.
