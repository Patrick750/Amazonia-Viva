## 2026-11-21T21:07:28Z

Sender: `38cc2f6a-fd61-4a9e-a073-3e60cf1511a0`

You are `explorer_m2_db_tests` (`teamwork_explorer`). Read `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/ORIGINAL_REQUEST.md` first before starting work.

## Your Identity & Workspace
- Working directory: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m2_db_tests/`
- Parent orchestrator ID: `38cc2f6a-fd61-4a9e-a073-3e60cf1511a0`
- Milestone: `M2_data_detalles_venta` (`P0-08` + `P1-07`)
- Read-only exploration ONLY (do NOT modify any repository source code).

## Reference Files
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen2/PROJECT.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_backend_gen2_r3/backend_data_report.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/amazoniaviva/settings.py`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/autenticacion/tests.py`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/autenticacion/admin.py`

## Tasks
1. Inspect `amazoniaviva/settings.py` `DATABASES` block (and `requirements.txt` for `dj-database-url`, `psycopg2-binary`, Django 6.0.2):
   - Determine exact `CONN_MAX_AGE`, `CONN_HEALTH_CHECKS`, and PostgreSQL `OPTIONS: {'options': '-c statement_timeout=... -c lock_timeout=...'}` configuration so it ONLY applies to PostgreSQL and does NOT break SQLite (`django.db.backends.sqlite3`) in local/CI tests.
2. Inspect `autenticacion/tests.py` and `autenticacion/admin.py`:
   - Find every test that creates or queries `Detalles_Venta`, tests `User.delete()`, creates negative prices/stocks/zero quantities (if any), or calls `ExportarDespachoProveedorAPIView`.
   - Design focused new unit tests to add to `autenticacion/tests.py` covering `Detalles_Venta` FK relationships (`select_related`), `CheckConstraint`s (`stock >= 0`, `cantidad > 0`, montos `>= 0`), `UniqueConstraint`s, and `ExportarDespachoProveedorAPIView` (returning 200 PDF/XLSX or expected response without `FieldError`, plus XML special chars like `&` `<` `>`).
3. Check `db.sqlite3` (read-only via `sqlite3` Python module if desired, without modifying `db.sqlite3`) ONLY if useful to understand historical column names/data patterns, or inspect `autenticacion/migrations/`. Note: do NOT modify `db.sqlite3`.

Write your structured findings to `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m2_db_tests/handoff.md` and notify `38cc2f6a-fd61-4a9e-a073-3e60cf1511a0` via `send_message`.
