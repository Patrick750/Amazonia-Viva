# BRIEFING — 2026-11-21T21:56:37Z

## Mission
Implement `M2_data_detalles_venta` Part A: convert `Detalles_Venta.producto`/`.paquete` to FKs, add DB constraints/indexes/`on_delete=PROTECT`, author migration `0020`, configure `DATABASES` pooling/timeouts, and update/add integrity & report tests.

## 🔒 My Identity
- Archetype: teamwork_worker
- Roles: implementer, qa, specialist
- Working directory: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/worker_m2_schema_settings/`
- Original parent: `38cc2f6a-fd61-4a9e-a073-3e60cf1511a0`
- Milestone: `M2_data_detalles_venta`

## 🔒 Key Constraints
- NEVER touch, checkout, merge, rebase, reset, or rewrite history on `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`). Work on `docs/mej-005-pagos` only.
- Exclusive File Ownership (only edit these 4 files):
  1. `autenticacion/models.py`
  2. `autenticacion/migrations/0020_detalles_venta_fk_constraints_indices.py`
  3. `amazoniaviva/settings.py` (`DATABASES` block only)
  4. `autenticacion/tests.py`
- Django 6.0.2 syntax: `CheckConstraint(condition=..., name=...)` (NOT `check=`).
- Wrap all `assertRaises(IntegrityError)` in `with transaction.atomic():`.

## Current Parent
- Conversation ID: `38cc2f6a-fd61-4a9e-a073-3e60cf1511a0`
- Updated: 2026-11-21T21:56:37Z

## Task Summary
- **What to build**: Models FKs/constraints/indexes/PROTECT, migration `0020`, `DATABASES` PostgreSQL pooling/timeouts, updated & new unit tests.
- **Success criteria**: Consistent `models.py` + `0020`, safe `DATABASES` for both PostgreSQL and SQLite, `ast.parse` passes, `versionamiento.py check` and `test_versionamiento.py` pass, `main` untouched.
- **Interface contracts**: `.agents/teamwork/orchestrator_remediation_gen2/PROJECT.md`
- **Code layout**: `.agents/teamwork/orchestrator_remediation_gen2/PROJECT.md`

## Key Decisions Made
- Prior errored worker left partial `models.py` changes on `PaqueteTuristico` and `Productos` (will reconcile and complete remaining models).
- `Detalles_Venta` uses `~(Q(producto__isnull=False) & Q(paquete__isnull=False))` (`detalles_venta_un_solo_tipo`) per `explorer_m2_models` §4.1 to avoid crashing `0020` on legacy orphaned rows.

## Change Tracker
- **Files modified**:
  - `autenticacion/models.py` — Reconciled `PaqueteTuristico`/`Productos` and added FKs on `Detalles_Venta`, `on_delete=PROTECT`, 15 `CheckConstraint`s, 3 new `UniqueConstraint`s, 11 `Index`es.
  - `autenticacion/migrations/0020_detalles_venta_fk_constraints_indices.py` — Created 3-phase migration (`0019` -> `0020`).
  - `amazoniaviva/settings.py` — Updated `DATABASES` block with PostgreSQL-only pooling and timeouts.
  - `autenticacion/tests.py` — Updated 4 `Detalles_Venta.objects.create` calls (`0` -> `None`/instance) and added `DataIntegrityAndReportsTests`.
- **Build status**: `ast.parse` PASS, AST parity PASS, `versionamiento.py check` PASS (`5.28.1`), `test_versionamiento.py` PASS (22/22); `python3 manage.py check` blocked by missing `django` in host `/usr/bin/python3`.
- **Pending issues**: Execute Django `check`, `makemigrations --check --dry-run`, `migrate`, and `test autenticacion` in a Python environment with project dependencies installed (Docker/CI).

## Quality Status
- **Build/test result**: `ast.parse` PASS on all 4 files; `test_versionamiento.py` 22/22 OK; `manage.py check` failed (`ModuleNotFoundError: No module named 'django'`).
- **Lint status**: Checked Django 6.0 `condition=` syntax and `<= 63` char identifier length via AST.
- **Tests added/modified**: Updated 4 `Detalles_Venta.objects.create` sites; added `DataIntegrityAndReportsTests` (5 test methods).

## Loaded Skills
- None

## Artifact Index
- `.agents/teamwork/explorer_m2_models/handoff.md` — Models & migration 0020 design
- `.agents/teamwork/explorer_m2_db_tests/handoff.md` — `DATABASES` & tests design
- `.agents/teamwork/orchestrator_remediation_gen2/PROJECT.md` — Project contracts & milestones
- `.agents/teamwork/worker_m2_schema_settings/handoff.md` — Final 5-component handoff report
