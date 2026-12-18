# BRIEFING — 2026-11-21T21:43:18Z

## Mission
Implement Milestone M2 (`M2_data_detalles_venta`: `P0-08` + `P1-07`) on branch `docs/mej-005-pagos`: convert `Detalles_Venta.producto`/`paquete` to nullable `ForeignKey(..., db_column=..., on_delete=models.PROTECT)`, add DB indexes/`CheckConstraint`s/`UniqueConstraint`s/`on_delete=PROTECT` policies with 3-phase migration `0020_detalles_venta_fk_constraints_indices.py`, update all callers + `FavoritoView`, harden `vistas_reportes.py`, add PostgreSQL-only `DATABASES` pooling/timeouts in `settings.py`, and update/expand `autenticacion/tests.py`.

## 🔒 My Identity
- Archetype: teamwork_worker
- Roles: implementer, qa, specialist
- Working directory: /home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/worker_m2_data_r2/
- Original parent: 38cc2f6a-fd61-4a9e-a073-3e60cf1511a0
- Milestone: M2_data_detalles_venta

## 🔒 Key Constraints
- NEVER touch, checkout, merge, rebase, reset, or rewrite history on `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`). Work on `docs/mej-005-pagos` only.
- Stay strictly within M2 scope (no M3 `Pagado` filters, `Venta` shipping, `VOIDED` stock restore, `TIME_ZONE`, or M4/M5 features).
- Django 6.0.2 syntax: `CheckConstraint(condition=..., name=...)` (NOT `check=`).
- Wrap every `assertRaises(IntegrityError)` in `with transaction.atomic():` for PostgreSQL CI compatibility.
- Report exact command outputs honestly without fabricating passes.

## Current Parent
- Conversation ID: 38cc2f6a-fd61-4a9e-a073-3e60cf1511a0
- Updated: 2026-11-21T21:43:18Z

## Task Summary
- **What to build**: M2 data integrity, `Detalles_Venta` FK conversion, 0020 migration, caller updates, `vistas_reportes.py` hardening + XML escaping, `settings.py` PostgreSQL pooling/timeouts, and `tests.py` updates/additions.
- **Success criteria**: Consistent `models.py` vs `0001..0020`, zero remaining `producto__gt=0`/`paquete__gt=0`/`0` sentinel callers, `DataIntegrityAndReportsTests` covering all constraints & reports, runnable checks pass, `main` unchanged.
- **Interface contracts**: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen2/PROJECT.md`
- **Code layout**: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen2/PROJECT.md`

## Key Decisions Made
- Initialized from explorer handoffs and dispatch instructions; awaiting direct inspection of all source files.

## Artifact Index
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/worker_m2_data_r2/DISPATCH.md` — Dispatch record
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/worker_m2_data_r2/progress.md` — Heartbeat and step checklist
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/worker_m2_data_r2/handoff.md` — Final handoff report (pending)

## Change Tracker
- **Files modified**: None yet
- **Build status**: Not run yet
- **Pending issues**: Inspect source files and execute M2 edits

## Quality Status
- **Build/test result**: Pending
- **Lint status**: Pending
- **Tests added/modified**: Pending
