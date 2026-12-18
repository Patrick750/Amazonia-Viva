# Handoff Report: `worker_m2_callers_reports` — `M2_data_detalles_venta` (`P0-08` Part B)

## 1. Observation

All 9 owned files under `autenticacion/` were inspected, updated for `Detalles_Venta` nullable `ForeignKey` semantics (with `db_column='producto'` / `db_column='paquete'`), and verified without touching `models.py`, `migrations/`, `settings.py`, `tests.py`, or the `main` branch.

### 1.1 Changes Applied per Owned File
1. `autenticacion/compras.py`:
   - `101-102` (`procesar_compra`): Replaced `producto=obj.pk if producto else 0, paquete=0 if producto else obj.pk` with `producto=obj if producto else None, paquete=None if producto else obj`.
   - `119-126` (`liberar_pedido`): Replaced `.order_by('producto', 'paquete')` with `.order_by('producto_id', 'paquete_id')`, switched `det.producto`/`det.paquete` checks to `det.producto_id`/`det.paquete_id`, and replaced `.get(pk=...)` with `.filter(pk=...).first()` (guarded with `if producto:`).
2. `autenticacion/operaciones_pedidos.py`:
   - `11-12` (`cambiar_producto`): Replaced `producto__gt=0` with `producto__isnull=False` and `pk=inicial.producto` with `pk=inicial.producto_id`.
   - `18-23` (`cambiar_producto`): Added guard `if not detalle.producto_id:` and switched to `Productos.objects.select_for_update().filter(pk=detalle.producto_id).first()` raising `ValidationError` if missing.
   - `46-47` (`cancelar_tour`): Replaced `paquete__gt=0` with `paquete__isnull=False` and `pk=inicial.paquete` with `pk=inicial.paquete_id`.
3. `autenticacion/wompi.py`:
   - `124-125` (`procesar_evento`): Replaced `[d.producto for d in detalles]` / `[d.paquete for d in detalles]` with `[d.producto_id for d in detalles if d.producto_id]` / `[d.paquete_id for d in detalles if d.paquete_id]`.
   - `153` (`procesar_evento`): Replaced `if detalle.producto` with `if detalle.producto_id`. Left `167` (`VOIDED`) untouched per M3 boundary.
4. `autenticacion/views.py`:
   - Raw SQL subqueries at `267, 275, 647, 648, 655, 800, 801` verified and kept AS-IS (`dv.paquete`, `dv2.paquete`, `dv.producto`) matching `db_column='producto'` / `db_column='paquete'`.
   - `870-926` (`FavoritoView.post`): Enforced XOR between `producto` and `paquetes` (`400` if both or neither), parsed positive integer IDs (`400` if bool/non-int/`<=0`), verified target existence (`404` if missing instead of `500 IntegrityError`), and wrapped `Favoritos.objects.create` in `with transaction.atomic(): ... except IntegrityError:` returning `200` on concurrent duplicate.
   - `1670, 1676, 1716` (`MisReservasView.get`): Replaced `paquete__gt=0` with `paquete__isnull=False`, `d.paquete` with `d.paquete_id`, and `detalle.paquete` with `detalle.paquete_id`.
   - `1858` (`GestionLogisticaAgenciaAPIView.get`): Replaced `detalles_dict[(det.venta_id, det.paquete)]` with `detalles_dict[(det.venta_id, det.paquete_id)]`.
   - `2002-2003` (`GestionLogisticaAgenciaAPIView.get`): Replaced `dc.paquete` with `dc.paquete_id` and `paquete__id=dc.paquete` with `paquete_id=dc.paquete_id`.
   - `2072` (`GestionLogisticaProveedorAPIView.get`): Replaced `vp.producto` with `vp.producto_id`.
   - `2244, 2251, 2272, 2273, 2285` (`MisProductosTuristaView.get`): Replaced `producto__gt=0` with `producto__isnull=False`, and `d.producto`/`det.producto` with `d.producto_id`/`det.producto_id`.
5. `autenticacion/vistas_experiencias.py`:
   - `35, 44, 49, 53, 55, 57-58` (`ExperienciasDashboardView.get`): Added `'paquete'` to `select_related`, switched `det_up.paquete`/`det.paquete` ID reads to `*_id`, and used `paquete_obj = det.paquete`.
   - `121` (`SubirEvidenciaView.post`): Guarded `not detalle.paquete_id` and passed `pk=detalle.paquete_id`.
   - `146, 150` (`DetalleFeedbackView.get`): Added `.select_related('paquete')` on `Detalles_Venta` and used `paquete_obj = detalle.paquete`.
   - `176-179` (`DetalleFeedbackView.post`): Replaced `if detalle.paquete and detalle.paquete > 0:` / `if detalle.producto and detalle.producto > 0:` with `if detalle.paquete_id:` / `if detalle.producto_id:` passing `*_id` to `_update_*_rating`.
   - `227, 231, 239-241, 246, 250` (`MisExperienciasTuristaView.get`): Replaced `paquete__gt=0` with `paquete__isnull=False`, added `'paquete', 'paquete__agencia'` to `select_related`, used `paquete_obj = det.paquete`, and switched `det_up.paquete`/`det.paquete` to `*_id`.
   - `284` (`DescargarEvidenciasZipView.get`): Guarded `detalle.paquete_id` and passed `pk=detalle.paquete_id`.
6. `autenticacion/vistas_reportes.py`:
   - `4, 6`: Imported `re` and `from xml.sax.saxutils import escape`.
   - `135-217` (`ExportarDespachoProveedorAPIView.post`):
     - Validated `detalles_ids` when `detalles_ids is not None` as non-empty `list` of positive `int`s (non-`bool`), returning HTTP 400 otherwise.
     - Validated `producto_id` as positive `int` (400 if invalid), `mes` (`1 <= m <= 12`, `1900 <= y <= 9999`, 400 if invalid), and `fecha` via `date.fromisoformat` (400 if invalid); passed `producto=producto` to `Detalles_Venta.objects.filter`.
     - Added `or 'N/A'` fallback on `usr.turista.numero_identidad` (`188`).
     - Replaced `hasattr(det, 'producto') and det.producto` with `det.producto.nombre if det.producto else (producto.nombre if producto else 'Varios Productos')` (`191`).
     - Sanitized `filename` (`re.sub(r'[^A-Za-z0-9._-]+', '_', ...)`).
   - `236-323` (`ExportarVentasGlobalesMensualAPIView.post`): Validated `1 <= m <= 12`, added `or 'N/A'` fallback on `turista.numero_identidad`, and fixed `prod_map.get(det.producto_id, f'Prod#{det.producto_id}')` (`315`).
   - `332-509` (`ExportarManifiestoBase`): Added `_safe_filename` applied in `_export_csv`, `_export_xlsx`, and `_export_pdf`; wrapped `tour_name`, `fecha`, `row['nombre']`, and `row['estado']` in `escape(str(... or ''))` in `_export_pdf` (`467-468, 477, 482`).
7. `autenticacion/management/commands/auditar_operaciones.py`:
   - `16`: Replaced `if d.paquete` with `if d.paquete_id`.
8. `autenticacion/management/commands/seed_ventas.py`:
   - `65-66, 101-102`: Replaced `paquete=paquete.id, producto=0` and `paquete=0, producto=producto.id` with `paquete=paquete, producto=None` and `paquete=None, producto=producto`.
9. `autenticacion/management/commands/seed_compras_agencias.py`:
   - `68-69`: Replaced `paquete=0, producto=producto.id` with `paquete=None, producto=producto`.

### 1.2 Verification Outputs Observed
- `ast.parse` on all 9 edited `.py` files: `AST_OK: 9` (exit 0).
- `grep -rn "producto__gt=0\|paquete__gt=0\|pk=.*det.*\.producto\b\|pk=.*det.*\.paquete\b\|pk=.*inicial\.producto\b\|pk=.*inicial\.paquete\b" autenticacion/`: `ZERO_MATCHES` (exit 0).
- `grep -rn "dv\.producto\|dv\.paquete\|dv2\.paquete" autenticacion/views.py`: confirmed all 7 raw SQL subqueries at lines `267, 275, 647, 648, 655, 800, 801` remain intact.
- `python3 scripts/versionamiento.py check`: `Versión consistente: 5.28.1` (exit 0).
- `git rev-parse main`: `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`; `git branch --show-current`: `docs/mej-005-pagos`.

---

## 2. Logic Chain

1. Converting `Detalles_Venta.producto` and `Detalles_Venta.paquete` to nullable `ForeignKey`s makes ORM writes reject `0` sentinels and integer PKs (`ValueError`), makes `__gt=0` filters fail (`FieldError`), and turns `det.producto`/`det.paquete` into model instances (or `None`) instead of `int`s.
2. Updating all ORM `.create()` calls in `compras.py`, `seed_ventas.py`, and `seed_compras_agencias.py` to pass model instances / `None`, replacing `__gt=0` with `__isnull=False`, and switching ID-expecting reads/dict keys/comparisons to `*_id` (while using `select_related` where attributes like `.nombre` are needed) prevents `ValueError`, `FieldError`, `TypeError`, silent dict/equality misses, and N+1 queries.
3. Because `models.py` retains `db_column='producto'` and `db_column='paquete'`, keeping `dv.producto` and `dv.paquete` unchanged in the 7 raw SQL subqueries in `views.py` preserves SQL column compatibility.
4. Enforcing XOR, positive-integer parsing, target existence, and atomic `IntegrityError` handling in `FavoritoView.post` aligns API behavior with `Favoritos` DB constraints so invalid or duplicate requests return clean 400/404/200 responses rather than 500 `IntegrityError`.
5. Validating `detalles_ids`, `producto_id`, `mes`, and `fecha` in `ExportarDespachoProveedorAPIView.post`, sanitizing `Content-Disposition` filenames in `ExportarManifiestoBase`, and XML-escaping `Paragraph` text in `_export_pdf` eliminates 500 crashes from malformed parameters or `&`/`<`/`>` characters in product/user names.

---

## 3. Caveats

- System `/usr/bin/python3` in this workspace does not have `django` installed (`ModuleNotFoundError: No module named 'django'`), so live Django checks (`python manage.py check`, `makemigrations --check --dry-run`, `python manage.py test autenticacion --noinput`) could not be executed locally by this worker and must run in the project's Django 6.0.2 environment once `worker_m2_schema_settings` completes `models.py`, `0020`, `settings.py`, and `tests.py`.
- `ExportarManifiestoAgenciaAPIView.post` (`vistas_reportes.py:28-52`) still lacks `date.fromisoformat` / `1 <= m <= 12` hardening on its `fecha`/`mes` branch; `ExportarManifiestoBase._export_pdf` XML escaping and `_safe_filename` apply to it automatically.

---

## 4. Conclusion

All `M2_data_detalles_venta` Part B changes across the 9 exclusively owned files are implemented, syntactically valid, free of legacy `0`-sentinel / `__gt=0` / raw `.producto`/`.paquete` ID-read bugs, and leave `models.py`, `migrations/`, `settings.py`, `tests.py`, and `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`) untouched.

---

## 5. Verification Method

Run in the repository's Django 6.0.2 environment after `worker_m2_schema_settings` lands:
```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test autenticacion --noinput
python scripts/versionamiento.py check
git rev-parse main
```
**Invalidation conditions**:
- Any `ValueError`, `FieldError`, `TypeError`, or `AttributeError` in `compras`, `operaciones_pedidos`, `wompi`, `views`, `vistas_experiencias`, `vistas_reportes`, or management commands under `python manage.py test autenticacion --noinput`.
- Any match from `grep -rn "producto__gt=0\|paquete__gt=0\|pk=.*det.*\.producto\b\|pk=.*det.*\.paquete\b" autenticacion/`.
- `git rev-parse main` != `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`.
