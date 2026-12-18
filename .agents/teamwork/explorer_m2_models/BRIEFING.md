# BRIEFING — 2026-11-21T21:16:00Z

## Mission
Design exact `autenticacion/models.py` schema changes and `autenticacion/migrations/0020_*.py` operations for Milestone `M2_data_detalles_venta` (`P0-08` + `P1-07`), including `Detalles_Venta` ForeignKeys, safe SQLite/PostgreSQL data backfill/cleanup, Django 6.0.2 `CheckConstraint`/`UniqueConstraint`/`Index` definitions, and safe `on_delete` policies.

## 🔒 My Identity
- Archetype: explorer (`teamwork_explorer`)
- Roles: investigation, synthesis
- Working directory: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m2_models/`
- Original parent: `38cc2f6a-fd61-4a9e-a073-3e60cf1511a0`
- Milestone: `M2_data_detalles_venta` (`P0-08` + `P1-07`)

## 🔒 Key Constraints
- Read-only investigation ONLY — do NOT modify any repository source code.
- Only write reports/metadata inside `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m2_models/`.
- Do NOT touch or alter git branch `main`.

## Current Parent
- Conversation ID: `38cc2f6a-fd61-4a9e-a073-3e60cf1511a0`
- Updated: `2026-11-21T21:16:00Z`

## Investigation State
- **Explored paths**:
  - `ORIGINAL_REQUEST.md`, `PROJECT.md`, `backend_data_report.md`, `requirements.txt`
  - `autenticacion/models.py`, `autenticacion/migrations/0001..0019`
  - `autenticacion/compras.py`, `autenticacion/wompi.py`, `autenticacion/operaciones_pedidos.py`, `autenticacion/retiros.py`
  - `autenticacion/views.py`, `autenticacion/views_productos.py`, `autenticacion/vistas_experiencias.py`, `autenticacion/vistas_liquidacion.py`, `autenticacion/vistas_pagos.py`, `autenticacion/vistas_recorridos.py`, `autenticacion/vistas_reportes.py`
  - `autenticacion/serializers.py`, `autenticacion/serializers_productos.py`, `autenticacion/tests.py`, `autenticacion/management/commands/*.py`, `amazoniaviva/settings.py`
- **Key findings**:
  - DB columns for `Detalles_Venta.producto` & `.paquete` are literally `producto` and `paquete` (`IntegerField`), referenced directly by 7 raw SQL queries in `views.py`. Using `db_column='producto'` and `db_column='paquete'` preserves raw SQL compatibility while enabling full ORM FK & `select_related`.
  - 13 Python files pass `0` or int PKs or use `producto__gt=0`/`paquete__gt=0`/`.producto > 0` or dict lookups with `det.producto`; all call sites catalogued.
  - Django 6.0.2 removed `CheckConstraint(check=...)`; must use `condition=models.Q(...)`.
  - `Favoritos` needs two partial `UniqueConstraint`s (`condition=Q(producto__isnull=False)` & `condition=Q(paquetes__isnull=False)`) because SQL `NULL != NULL`.
  - `ExperienciaCalificacion.detalle_venta` should stay `ForeignKey` with `UniqueConstraint(fields=['detalle_venta'])` (not `OneToOneField`) so `.calificacion.first()` callers do not break.
  - `Venta.usuario` & `SolicitudRetiro.usuario` should change from `CASCADE` to `PROTECT` to match `EventoPago.venta`/`CambioEstadoRetiro.solicitud`. `Detalles_Venta.producto`/`paquete` should use `on_delete=models.PROTECT, null=True, blank=True`.
- **Unexplored areas**: None within M2 models/migrations scope (note: local python env lacks `django` installed; verified syntax via Django 6.0 docs and repo migrations `0018`/`0019`).

## Key Decisions Made
- Recommend `db_column='producto'` and `db_column='paquete'` on `Detalles_Venta` ForeignKeys to preserve raw SQL queries in `views.py` and avoid column renames.
- Recommend 3-step `0020` migration: nullable `IntegerField` -> `RunPython` cleanup/deduplication -> `ForeignKey` + `on_delete=PROTECT` + `AddIndex` + `AddConstraint`.
- Recommend `~(Q(producto__isnull=False) & Q(paquete__isnull=False))` on `Detalles_Venta` so any historically orphaned row cleaned to `(NULL, NULL)` does not fail migration `0020`.

## Artifact Index
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m2_models/DISPATCH.md` — Dispatch log
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m2_models/BRIEFING.md` — Working memory
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m2_models/handoff.md` — Complete 5-component investigation & design report
