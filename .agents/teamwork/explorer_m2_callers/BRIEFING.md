# BRIEFING — 2026-11-21T21:15:00Z

## Mission
Complete read-only investigation of all callers and usages of `Detalles_Venta` (especially `.producto`, `.paquete`, `producto_id`, `paquete_id`) across `autenticacion/` and `amazoniaviva/`, plus full inspection of `ExportarDespachoProveedorAPIView` in `autenticacion/vistas_reportes.py`, to produce a backwards-safe migration & fix strategy for `M2_data_detalles_venta` (`P0-08`).

## 🔒 My Identity
- Archetype: teamwork_explorer
- Roles: explorer_m2_callers (Investigation + Synthesis)
- Working directory: /home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m2_callers/
- Original parent: 38cc2f6a-fd61-4a9e-a073-3e60cf1511a0
- Milestone: M2_data_detalles_venta (P0-08)

## 🔒 Key Constraints
- Read-only investigation — do NOT modify any repository source code.
- Write only to `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m2_callers/`.
- Notify parent `38cc2f6a-fd61-4a9e-a073-3e60cf1511a0` via `send_message` when done.

## Current Parent
- Conversation ID: 38cc2f6a-fd61-4a9e-a073-3e60cf1511a0
- Updated: 2026-11-21T21:07:11Z

## Investigation State
- **Explored paths**:
  - `.agents/teamwork/ORIGINAL_REQUEST.md`, `.agents/teamwork/orchestrator_remediation_gen2/PROJECT.md`, `.agents/teamwork/explorer_backend_gen2_r3/backend_data_report.md`
  - `autenticacion/models.py`, `autenticacion/compras.py`, `autenticacion/operaciones_pedidos.py`, `autenticacion/wompi.py`, `autenticacion/retiros.py`, `autenticacion/schemas.py`, `autenticacion/admin.py`, `autenticacion/urls.py`
  - `autenticacion/views.py`, `autenticacion/views_productos.py`, `autenticacion/vistas_reportes.py`, `autenticacion/vistas_liquidacion.py`, `autenticacion/vistas_experiencias.py`, `autenticacion/vistas_recorridos.py`, `autenticacion/vistas_pagos.py`
  - `autenticacion/serializers.py`, `autenticacion/serializers_productos.py`, `autenticacion/tests.py`
  - `autenticacion/management/commands/` (`auditar_operaciones.py`, `seed_ventas.py`, `seed_compras_agencias.py`, `expirar_pedidos.py`, `setup_demo.py`, `cambiar_estado_retiro.py`)
  - `autenticacion/migrations/0001_initial.py`, `0007_detalles_venta_estado.py`, `0018_recorridos_gps.py`
  - `amazoniaviva/settings.py`, `requirements.txt`
- **Key findings**:
  - Found 7 raw SQL queries in `views.py` (`dv.paquete`, `dv.producto`) that will crash on FK column rename (`paquete_id`, `producto_id`).
  - Found 8 `Detalles_Venta.objects.create(...)` calls passing `0` / `.pk` integers.
  - Found 6 `producto__gt=0` / `paquete__gt=0` ORM filters that fail or rely on integer semantics.
  - Found 20+ attribute reads of `det.producto` / `det.paquete` assuming `int` (`pk=det.producto`, `pk__in=[d.producto]`, `prod_map.get(det.producto)`, `> 0`, dict keys, JSON serialization) that will crash (`TypeError`) or mismatch keys/trigger N+1 queries once converted to `ForeignKey`.
  - Confirmed `ExportarDespachoProveedorAPIView` crashes with `FieldError` (`producto__proveedor_id`, `select_related(..., 'producto')`), and `ExportarManifiestoBase._export_pdf` interpolates unescaped user strings into `Paragraph(...)`.
  - Designed 3-step zero-data-loss migration (`IntegerField(null=True)` -> `RunPython` cleanup `<=0` and orphan IDs to `None` -> `AlterField` to `ForeignKey(SET_NULL, null=True, blank=True)`).
- **Unexplored areas**: None within `autenticacion/` and `amazoniaviva/` for `Detalles_Venta`.

## Key Decisions Made
- Recommend `on_delete=models.SET_NULL, null=True, blank=True` on `Detalles_Venta.producto` and `Detalles_Venta.paquete` with mutual-exclusivity CheckConstraint `~(Q(producto__isnull=False) & Q(paquete__isnull=False))` (not strict XOR so `SET_NULL` never violates the constraint).
- Recommend updating the 7 raw SQL subqueries in `views.py` to `dv.paquete_id` / `dv.producto_id` rather than masking FK columns via `db_column`.

## Artifact Index
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m2_callers/DISPATCH.md` — Dispatch log
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m2_callers/BRIEFING.md` — Working memory
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m2_callers/handoff.md` — Final 5-component handoff report
