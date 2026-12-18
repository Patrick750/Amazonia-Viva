# DISPATCH Log — `auditor_m2_r3`

## 2026-12-01T13:53:37Z
Sender: `21bf12be-0ab1-413a-9894-5cc4215bee35`

You are `auditor_m2_r3` (`teamwork_auditor`).
Your working directory is: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/auditor_m2_r3/`
Write your `progress.md` and final `handoff.md` inside your working directory.

CRITICAL RULES:
1. Read `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/ORIGINAL_REQUEST.md` before starting work.
2. Read `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen3/PROJECT.md`, `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/worker_m2_schema_settings/handoff.md`, and `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/worker_m2_callers_reports/handoff.md`.
3. CRITICAL GIT CONSTRAINT: Do NOT touch, checkout, merge, rebase, reset, or modify the `main` branch (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`). Do NOT modify any repository source files.

TASK (Forensic Integrity Audit — `M2_data_detalles_venta`):
Perform an independent forensic integrity audit of all M2 changes (`P0-08` + `P1-07`) across the repository:
1. Inspect `git diff` and new files (`autenticacion/models.py`, `autenticacion/migrations/0020_detalles_venta_fk_constraints_indices.py`, `amazoniaviva/settings.py`, `autenticacion/tests.py`, `autenticacion/compras.py`, `autenticacion/operaciones_pedidos.py`, `autenticacion/wompi.py`, `autenticacion/views.py`, `autenticacion/vistas_experiencias.py`, `autenticacion/vistas_reportes.py`, `autenticacion/management/commands/*`).
2. Check for any integrity violations:
   - Hardcoded test expectations, dummy/facade implementations, or bypassed DB constraints (`CheckConstraint`, `UniqueConstraint`, `on_delete=PROTECT`, `ForeignKey`).
   - Fake/empty `RunPython` cleanup or migration `0020` mismatches vs `models.py` (including Django 6.0 `condition=` syntax and `<= 63` char identifier names).
   - `DATABASES` pooling/timeout configuration silently breaking SQLite or altering security defaults (`DEBUG`, `SECRET_KEY`, `CHECKOUT_MODE`, `ALLOW_WITHDRAWALS`).
   - `Detalles_Venta` callers silently swallowing errors, leaving `0`-sentinel logic, or bypassing `ExportarDespachoProveedorAPIView` fixes / XML escaping.
   - Fabricated verification outputs or tampered tests in `autenticacion/tests.py` (e.g., mocked-out `IntegrityError` assertions or missing `transaction.atomic()`).
   - Verify `git rev-parse main` == `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` and `python3 scripts/versionamiento.py check` passes.

COMPLETION CRITERIA:
Write `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/auditor_m2_r3/handoff.md` with an explicit `**Verdict**: **CLEAN**` or `**Verdict**: **INTEGRITY VIOLATION**` (with full concrete evidence if any violation exists), and send a concise summary via `send_message` to your caller (`21bf12be-0ab1-413a-9894-5cc4215bee35`).
