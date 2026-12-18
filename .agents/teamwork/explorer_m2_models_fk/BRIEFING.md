# BRIEFING — 2026-11-21T21:01:58Z

## Mission
Investigate `M2_data_detalles_venta` (`P0-08` & `P1-07`): map every reference to `Detalles_Venta` and its `producto`/`paquete` fields across all Python files, analyze `on_delete` contradictions and constraints, and produce exact line-by-line before/after mappings in `analysis.md` and `handoff.md`.

## 🔒 My Identity
- Archetype: teamwork_explorer
- Roles: investigation, synthesis
- Working directory: /home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m2_models_fk/
- Original parent: 308a5c8f-25c8-4389-b0ed-b3354831c667
- Milestone: M2_data_detalles_venta

## 🔒 Key Constraints
- Read-only investigation — do NOT modify any repository files and NEVER touch `main`.
- Only write reports/briefing/progress/handoff inside `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m2_models_fk/`.

## Current Parent
- Conversation ID: 308a5c8f-25c8-4389-b0ed-b3354831c667
- Updated: 2026-11-21T21:01:58Z

## Investigation State
- **Explored paths**: `autenticacion/models.py` (lines 1-612), `ORIGINAL_REQUEST.md`, `PROJECT.md`
- **Key findings**: `Detalles_Venta.producto` (line 454) and `.paquete` (line 455) are `IntegerField(null=False, blank=False)`. `Venta.usuario` (line 430) and `SolicitudRetiro.usuario` (line 506) use `CASCADE` while `EventoPago.venta` (line 538) and `CambioEstadoRetiro.solicitud` (line 530) use `PROTECT`. `PaqueteTuristico.agencia` (line 276) and `Productos.proveedor` (line 387) use `CASCADE`.
- **Unexplored areas**: All Python files in `autenticacion/`, `autenticacion/management/commands/`, `amazoniaviva/`, `scripts/`, `tests/`, and existing `autenticacion/migrations/` for references to `Detalles_Venta`, `producto`, `paquete`, `Favoritos`, `ExperienciaCalificacion`, `Productos.stock`, `ExportarDespachoProveedorAPIView`, and `on_delete` impacts.

## Key Decisions Made
- Starting full codebase grep for all `Detalles_Venta`, `producto`, `paquete`, and related model references.

## Artifact Index
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m2_models_fk/DISPATCH.md` — Dispatch log
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m2_models_fk/BRIEFING.md` — Situational awareness
