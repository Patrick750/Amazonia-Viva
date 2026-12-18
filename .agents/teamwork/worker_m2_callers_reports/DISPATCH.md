## 2026-11-21T21:56:42Z

You are `worker_m2_callers_reports` (`teamwork_worker`). Read `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/ORIGINAL_REQUEST.md` first before starting work.

## Identity & Workspace
- Working directory: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/worker_m2_callers_reports/`
- Parent orchestrator ID: `38cc2f6a-fd61-4a9e-a073-3e60cf1511a0`
- Milestone: `M2_data_detalles_venta` (`P0-08`) — **Part B: `Detalles_Venta` Callers & `vistas_reportes.py`**
- CRITICAL GIT CONSTRAINT: NEVER touch, checkout, merge, rebase, reset, or rewrite history on `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`). Work on `docs/mej-005-pagos` only.

## Exclusive File Ownership (Do NOT edit `models.py`, `migrations/`, `settings.py`, or `tests.py`)
1. `autenticacion/compras.py`
2. `autenticacion/operaciones_pedidos.py`
3. `autenticacion/wompi.py` (ONLY `Detalles_Venta.producto`/`.paquete` `_id` reads — do NOT implement M3 `VOIDED` stock restore yet)
4. `autenticacion/views.py` (ONLY `Detalles_Venta` `__gt=0` / `.producto` / `.paquete` `_id` reads + `FavoritoView` defensive XOR/duplicate check if needed; keep raw SQL subqueries `dv.producto`/`dv.paquete` AS-IS matching `db_column='producto'`/`'paquete'`; do NOT implement M3 `Pagado` filters or M5 changes)
5. `autenticacion/vistas_experiencias.py`
6. `autenticacion/vistas_reportes.py`
7. `autenticacion/management/commands/auditar_operaciones.py`
8. `autenticacion/management/commands/seed_ventas.py`
9. `autenticacion/management/commands/seed_compras_agencias.py`

## Tasks
0. First run `git diff --stat` to confirm whether prior errored workers left any partial edits in your owned files.
1. Update ALL `Detalles_Venta` ORM writes (`0`-sentinels -> `None` + model instance), `__gt=0` lookups (`__isnull=False`), and `int`-expecting attribute reads (`.producto` -> `.producto_id`, `.paquete` -> `.paquete_id`, `select_related`, safe `.filter(pk=...).first()`) across `compras.py`, `operaciones_pedidos.py`, `wompi.py`, `views.py`, `vistas_experiencias.py`, `vistas_reportes.py:269`, `auditar_operaciones.py`, `seed_ventas.py`, `seed_compras_agencias.py`.
2. In `autenticacion/views.py`, check `FavoritoView` (`870-900`) so sending both `producto` & `paquetes`, neither, or duplicate favorites returns clean HTTP 400/200 instead of 500 `IntegrityError`.
3. In `autenticacion/vistas_reportes.py`:
   - Harden `ExportarDespachoProveedorAPIView.post`: validate `detalles_ids` (list of positive ints -> 400 if invalid), validate `fecha` (`date.fromisoformat`) & `mes` (`1 <= m <= 12` -> 400 if invalid), `turista.numero_identidad or 'N/A'`, defensive `det.producto.nombre if det.producto else ...`, sanitize `Content-Disposition` filename.
   - Harden `ExportarManifiestoBase._export_pdf` (`lines 415-416, 425, 430`): escape `tour_name`, `fecha`, `row['nombre']`, `row['estado']` via `xml.sax.saxutils.escape(str(...))`.
   - Fix `ExportarVentasGlobalesMensualAPIView:269` (`det.producto_id`).
4. Verify with `ast.parse` on edited `.py` files, `grep` confirming zero remaining `producto__gt=0` / `paquete__gt=0` / `pk=.*det.*\.producto\b`, `python3 scripts/versionamiento.py check`, and `git rev-parse main` == `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`.
