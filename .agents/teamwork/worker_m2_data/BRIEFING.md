# BRIEFING — 2026-11-21T21:19:00Z

## Mission
Implement Milestone `M2_data_detalles_venta` (`P0-08` + `P1-07`): migrate `Detalles_Venta.producto`/`paquete` to nullable `ForeignKey` (`db_column='producto'`/`'paquete'`, `on_delete=PROTECT`), add DB constraints/indexes/safe `on_delete` policies and `0020` migration, update all callers + `vistas_reportes.py` + `settings.py` `DATABASES` pooling/timeouts + `tests.py`, and verify all runnable checks.

## 🔒 My Identity
- Archetype: teamwork_worker
- Roles: implementer, qa, specialist
- Working directory: /home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/worker_m2_data/
- Original parent: 38cc2f6a-fd61-4a9e-a073-3e60cf1511a0
- Milestone: M2_data_detalles_venta

## 🔒 Key Constraints
- NEVER touch, checkout, merge, rebase, reset, or rewrite history on `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`). Work on `docs/mej-005-pagos` only.
- Stay strictly within M2 scope (no M3 `Pagado` filters, `Venta` shipping, `VOIDED` stock restore, `TIME_ZONE`, nor M4/M5 changes).
- Django 6.0.2 syntax: `CheckConstraint(condition=..., name=...)` (not `check=`).
- Wrap every `assertRaises(IntegrityError)` in `with transaction.atomic():`.
- Genuine implementations only; honest reporting of any unavailable runtimes.

## Current Parent
- Conversation ID: 38cc2f6a-fd61-4a9e-a073-3e60cf1511a0
- Updated: 2026-11-21T21:19:00Z

## Task Summary
- **What to build**: `models.py` FKs/constraints/indexes/`on_delete`, `0020` 3-phase migration, caller updates across `autenticacion/`, `vistas_reportes.py` validation & XML escaping, `settings.py` PostgreSQL `DATABASES` pooling/timeouts, `tests.py` fixes & `DataIntegrityAndReportsTests`.
- **Success criteria**: Consistent `models.py` <-> `0020`, zero `producto__gt=0` / `paquete__gt=0` / `0`-sentinel writes / broken `.producto`/`.paquete` reads, AST/versioning/grep checks pass, `main` unchanged.
- **Interface contracts**: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen2/PROJECT.md`
- **Code layout**: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen2/PROJECT.md`

## Key Decisions Made
- Preserve physical column names `producto` and `paquete` via `db_column='producto'`/`'paquete'` so the 7 raw SQL queries in `views.py` keep working seamlessly (verified against codebase).
- Use `on_delete=models.PROTECT` on `Detalles_Venta.producto`/`.paquete`, `Venta.usuario`, `SolicitudRetiro.usuario`, `PaqueteTuristico.agencia`, `Productos.categorias`, `Productos.proveedor`.

## Change Tracker
- **Files modified**: None yet
- **Build status**: Not run yet
- **Pending issues**: Inspect all target files before editing

## Quality Status
- **Build/test result**: Not run yet
- **Lint status**: Not checked yet
- **Tests added/modified**: Pending

## Loaded Skills
- None (no external skill paths dispatched)

## Artifact Index
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/worker_m2_data/DISPATCH.md` — Dispatch log
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/worker_m2_data/progress.md` — Liveness heartbeat
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/worker_m2_data/handoff.md` — Final 5-component handoff report
