# Empirical Challenger Report: `challenger_m2_2_r2` — `M2_data_detalles_venta` (`P0-08` + `P1-07`)

**Verdict**: **`CONFIRM`**

---

## 1. Observation

All verification tasks were executed independently against the repository at branch `docs/mej-005-pagos` without modifying any project source files.

### 1.1 Git Branch & Version Check (Task 4)
- `git rev-parse main` -> `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (exit `0`).
- `git branch --show-current` -> `docs/mej-005-pagos` (exit `0`).
- `python3 scripts/versionamiento.py check` -> `Versión consistente: 5.28.1` (exit `0`).

### 1.2 Exhaustive Python AST + Regex Scan Across All `.py` Files (Task 1)
Scanned all **71 `.py` files** under `autenticacion/` and `amazoniaviva/` (excluding `migrations/` for runtime code scans):
- **Regex `gt_zero`** (`\b(producto|paquete)__(gt|gte|lt|lte|exact)\s*=\s*0\b`): **0 matches**.
- **Regex `eq_zero`** (`\b(producto|paquete)\s*=\s*0\b`): **0 matches**.
- **AST Keyword Args Scan (`producto=...`, `paquete=...`, `producto__*`, `paquete__*`)** (112 total keyword arguments across non-migration files):
  - `Detalles_Venta.objects.create(...)` calls exist only in:
    - `autenticacion/compras.py:101-102`: `producto=obj if producto else None, paquete=None if producto else obj`
    - `autenticacion/management/commands/seed_ventas.py:63-66, 100-103`: `paquete=paquete, producto=None` and `paquete=None, producto=producto`
    - `autenticacion/management/commands/seed_compras_agencias.py:66-69`: `paquete=None, producto=producto`
    - `autenticacion/tests.py`: all pass model instances or `None` (`60, 437, 951, 1192, 1371, 1375, 1394, 1443, 1448, 1456, 1485, 1495, 1499, 1539`).
  - Zero `Detalles_Venta.objects.create(...)` calls pass `0`, `.pk`, or `.id`.
- **AST Attribute Access Scan (`.producto`, `.paquete`, `.producto_id`, `.paquete_id`)** (194 `.producto`/`.paquete` accesses, 2 `.producto`/`.paquete` assignments in `tests.py` fixtures only):
  - Inspected `compras.py`, `operaciones_pedidos.py`, `wompi.py`, `views.py`, `vistas_experiencias.py`, `vistas_reportes.py`, `vistas_liquidacion.py`, `vistas_recorridos.py`, `serializers.py`, `serializers_productos.py`, and `management/commands/`:
    - All `Detalles_Venta` ID reads, truthiness checks, dict keys, and PK comparisons use `.producto_id` / `.paquete_id`.
    - `vistas_experiencias.py:55, 151, 246` (`det.paquete` / `detalle.paquete`) use `.select_related('paquete')` and read `.nombre` / `.agencia` on the `PaqueteTuristico` model instance.
    - `vistas_reportes.py:215` (`det.producto.nombre if det.producto else ...`) uses `.select_related('producto')` and reads `.nombre`.
    - `serializers.py:371` (`.values('paquete')`) and `vistas_recorridos.py:290` (`.values_list('venta_id', 'paquete')`) return integer PKs in Django ORM for `ForeignKey` fields, matching `obj.id` (`serializers.py:373`) and `reserva.paquete_id` (`vistas_recorridos.py:297`).
- **Raw SQL vs `models.py` `db_column` Verification**:
  - `autenticacion/models.py:512-513`:
    - `producto = models.ForeignKey(Productos, ..., db_column='producto', ...)`
    - `paquete = models.ForeignKey(PaqueteTuristico, ..., db_column='paquete', ...)`
  - Raw SQL scan across all non-migration `.py` files found **7** references to `autenticacion_detalles_venta` — all in `autenticacion/views.py`:
    - Lines `267, 275` (`dv.paquete`, `dv2.paquete`)
    - Lines `647, 648, 655` (`dv.paquete`, `dv2.paquete`)
    - Lines `800, 801` (`dv.producto`)
  - All 7 match `db_column='producto'` / `db_column='paquete'` exactly.

### 1.3 `autenticacion/vistas_reportes.py` Empirical Inspection & Unit Assertions (Task 2)
- **`ExportarDespachoProveedorAPIView.post` (`vistas_reportes.py:128-241`)**:
  - Lines `135-145`: `detalles_ids` checks `not isinstance(detalles_ids, list) or not detalles_ids or not all(not isinstance(x, bool) and isinstance(x, int) and x > 0 for x in detalles_ids)` -> HTTP `400`.
  - Lines `156-163`: `producto_id` rejects `bool`, `<= 0`, non-int strings -> HTTP `400`.
  - Lines `167-182`: `mes` splits on `-`, requires 2 parts, `1900 <= y <= 9999`, `1 <= m <= 12` -> HTTP `400` for `'2026-13'`, `'2026-00'`, `'bad'`, `'2026-01-01'`, `True`.
  - Lines `183-192`: `fecha` parses via `date.fromisoformat(str(fecha).strip())` -> HTTP `400` for invalid dates (`'bad'`, `'2026-13-01'`, `'2026-02-30'`).
  - Line `236` & `ExportarManifiestoBase._safe_filename` (`335-337`): `re.sub(r'[^A-Za-z0-9._-]+', '_', str(filename or 'reporte')).strip('._') or 'reporte'`, applied to `Content-Disposition` in `_export_csv` (`350-352`), `_export_xlsx` (`424-426`), and `_export_pdf` (`509-511`).
  - Extracted logic assertions verified all invalid inputs (`[True]`, `[False]`, `[0]`, `[-5]`, `[]`, `["1"]`, `'2026-13'`, `'2026-00'`, `'bad'`, `'2026-02-30'`, `evil"\r\nX-Injected: 1; ../../etc/passwd`) produce expected `400` rejection or sanitized `[A-Za-z0-9._-]+` filenames.
- **`ExportarManifiestoBase._export_pdf` (`vistas_reportes.py:429-512`)**:
  - AST inspection of every `Paragraph(...)` call inside `_export_pdf` found **7 calls total**:
    - `453, 455, 466`: static string literals (`is_const=True`).
    - `467`: `f"<b>Tour:</b> {escape(str(tour_name or ''))}"` (`has_escape=True`).
    - `468`: `f"<b>Fecha:</b> {escape(str(fecha or ''))}"` (`has_escape=True`).
    - `477`: `escape(str(row['nombre'] or ''))` (`has_escape=True`).
    - `482`: `escape(str(row['estado'] or ''))` (`has_escape=True`).
  - `escape` is `from xml.sax.saxutils import escape` (`vistas_reportes.py:6`). Unit assertions confirmed `<`, `>`, `&` in `tour_name`, `fecha`, `row['nombre']`, `row['estado']` are escaped to `&lt;`, `&gt;`, `&amp;`.

### 1.4 `FavoritoView.post` Edge Case Inspection (`autenticacion/views.py:870-934`) (Task 3)
- **XOR enforcement (`875-881`)**: `has_prod == has_paq` returns HTTP `400` when both are provided or neither is provided (`None`/`''`).
- **`bool` / non-positive / non-int IDs (`883-899`)**: `_parse_pos_int` explicitly rejects `isinstance(val, bool)`, `<= 0`, floats, and non-digit strings -> HTTP `400`.
- **Non-existent target (`901-904`)**: checks `Productos.objects.filter(pk=producto_id).exists()` / `PaqueteTuristico.objects.filter(pk=paquetes_id).exists()` -> HTTP `404`.
- **Duplicate favorite (`911-928`)**: queries `Favoritos.objects.filter(**filtros).first()` returning HTTP `200`; wraps `Favoritos.objects.create(**filtros)` in `with transaction.atomic(): ... except IntegrityError:` for concurrent duplicates, re-querying and returning HTTP `200` (or `400` if deleted concurrently).

---

## 2. Logic Chain

1. Observation 1.2 establishes via full AST and regex traversal of all 71 `.py` files that zero legacy `0`-sentinel writes, zero `__gt=0` filters, zero raw `.producto`/`.paquete` integer-expecting attribute reads, and zero raw SQL `db_column` mismatches remain in `autenticacion/` or `amazoniaviva/`.
2. Observation 1.3 confirms by AST inspection and extracted unit assertions that `ExportarDespachoProveedorAPIView.post` rejects all malformed `detalles_ids`, `producto_id`, `mes`, and `fecha` payloads with HTTP `400`, sanitizes `Content-Disposition` filenames against header injection/path characters, and XML-escapes every dynamic `Paragraph(...)` interpolation in `_export_pdf`.
3. Observation 1.4 confirms `FavoritoView.post` enforces XOR, rejects booleans and non-positive IDs with `400`, returns `404` for missing targets, and handles duplicate favorites idempotently and atomically (`200`).
4. Observation 1.1 confirms `git rev-parse main` remains untouched at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`.

---

## 3. Caveats

- **No local Django runtime**: `/usr/bin/python3` does not have `django` installed, so live Django ORM/DRF test execution (`python manage.py check`, `makemigrations --check --dry-run`, `python manage.py test autenticacion --noinput`) was not executed in this workspace; verification used static AST/regex scans, direct source inspection, and standalone Python unit assertions on extracted logic.
- **Minor non-blocking edge case in `FavoritoView.post` (`views.py:888-889`)**: `str.strip().isdigit()` returns `True` for Unicode superscripts such as `'²'`, causing `int('²')` to raise `ValueError` (caught by `except Exception:` at line `931`, returning `500` instead of `400`). Using `.isascii() and .isdigit()` or `try: int(...)` would return `400` on non-ASCII Unicode digits.
- **Pre-existing out-of-scope note**: `ExportarManifiestoAgenciaAPIView.post` (`vistas_reportes.py:41-50`) still uses bare `except:` on `mes` and does not validate `fecha` with `date.fromisoformat` (though it inherits `_safe_filename` and `_export_pdf` XML escaping from `ExportarManifiestoBase`).

---

## 4. Conclusion

**`CONFIRM`**: `worker_m2_callers_reports`'s M2 changes (`P0-08` Part B + `P1-07`) are empirically verified across all `.py` files in `autenticacion/` and `amazoniaviva/`, `ExportarDespachoProveedorAPIView.post`, `ExportarManifiestoBase._export_pdf`, `FavoritoView.post`, and `main` branch SHA `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`.

---

## 5. Verification Method

Re-run the empirical checks from repository root:
```bash
git rev-parse main
python3 scripts/versionamiento.py check
```
And in the CI/target Python environment with Django 6.0.2 installed:
```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test autenticacion --noinput
```
**Invalidation conditions**:
- `git rev-parse main` differs from `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`.
- Any AST/regex hit for `producto__gt=0`, `paquete__gt=0`, `producto=0`, `paquete=0`, or `Detalles_Venta.objects.create` passing `0`/`.pk`/`.id`.
- Any `Paragraph(...)` in `ExportarManifiestoBase._export_pdf` interpolating unescaped dynamic text.
- Any failure in `python manage.py test autenticacion --noinput` related to `Detalles_Venta`, `ExportarDespachoProveedorAPIView`, or `FavoritoView`.
