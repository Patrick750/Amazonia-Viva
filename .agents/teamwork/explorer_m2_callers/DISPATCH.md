## 2026-11-21T21:07:11Z
sender=38cc2f6a-fd61-4a9e-a073-3e60cf1511a0
You are `explorer_m2_callers` (`teamwork_explorer`). Read `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/ORIGINAL_REQUEST.md` first before starting work.

## Your Identity & Workspace
- Working directory: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m2_callers/`
- Parent orchestrator ID: `38cc2f6a-fd61-4a9e-a073-3e60cf1511a0`
- Milestone: `M2_data_detalles_venta` (`P0-08`)
- Read-only exploration ONLY (do NOT modify any repository source code).

## Reference Files
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen2/PROJECT.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_backend_gen2_r3/backend_data_report.md`
- All Python files under `/home/patrick/Documentos/Proyectos/Amazonia-Viva/autenticacion/`

## Tasks
1. Search ALL files in `autenticacion/` (and `amazoniaviva/`) for every reference to `Detalles_Venta` and every read/write of `.producto`, `.paquete`, `producto_id`, `paquete_id`, `Detalles_Venta.objects.create(...)`, `Detalles_Venta(...)`, `filter(producto=...)`, `filter(paquete=...)`, `values(...)`, `select_related(...)`.
   - Specifically inspect `compras.py`, `operaciones_pedidos.py`, `wompi.py`, `vistas_liquidacion.py`, `vistas_reportes.py`, `vistas_experiencias.py`, `views.py`, `serializers.py`, `retiros.py`, `management/commands/`, `tests.py`.
   - Identify EVERY place where an integer ID is passed or compared (e.g., `producto=prod.id` vs `producto=prod` / `producto_id=prod.id`, or `if detalle.producto:` / `Productos.objects.get(id=detalle.producto)` -> which will break if `detalle.producto` becomes a `Productos` instance instead of an `int`!!). Produce a complete line-by-line mapping table!
2. Inspect `ExportarDespachoProveedorAPIView` in `autenticacion/vistas_reportes.py` (around lines 110-430) in full detail:
   - Identify why `FieldError` occurs (`producto__proveedor_id`, `select_related('producto', ...)`, etc.).
   - Check how ReportLab `Paragraph(...)` formats user-controlled strings (XML `<` `&` `>` escape via `xml.sax.saxutils.escape`).
   - Check what happens for product details where `producto` was deleted (`SET_NULL` if used) or null.
3. Recommend an exact, backwards-safe fix strategy for the Worker.

Write your structured findings to `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m2_callers/handoff.md` and notify `38cc2f6a-fd61-4a9e-a073-3e60cf1511a0` via `send_message`.
