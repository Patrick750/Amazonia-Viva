# Dispatch — auditor_m2_r2 (`M2_data_detalles_venta`)
Working dir: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/auditor_m2_r2`
Original request: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/ORIGINAL_REQUEST.md`
Scope: Forensic integrity audit of `worker_m2_schema_settings` and `worker_m2_callers_reports` (`Integrity mode: development`).

## 2026-11-21T23:00:51Z
You are `auditor_m2_r2` (`teamwork_auditor`), the non-skippable Forensic Auditor for `M2_data_detalles_venta` (`P0-08` + `P1-07`). Read `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/ORIGINAL_REQUEST.md` first before starting work.

## Your Identity & Workspace
- Working directory: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/auditor_m2_r2/`
- Parent orchestrator ID: `38cc2f6a-fd61-4a9e-a073-3e60cf1511a0`
- Integrity mode: `development` (from `ORIGINAL_REQUEST.md`)
- Read-only forensic audit ONLY (do NOT modify any repository files).

## Reference Files
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/worker_m2_schema_settings/handoff.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/worker_m2_callers_reports/handoff.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen2/PROJECT.md`

## Forensic Integrity Checks
1. **Genuine Implementation Check**: Inspect `git diff` across all modified files and `autenticacion/migrations/0020_detalles_venta_fk_constraints_indices.py` to confirm authentic FKs, `CheckConstraint`s, `UniqueConstraint`s, `RunPython` data cleanup, caller updates, `DATABASES` pooling/timeouts, report validation, and XML escaping — zero dummy/facade/stub/hardcoded shortcuts.
2. **Security & Invariants Check (`settings.py`, `models.py`)**: Confirm `DEBUG=False`, `SECRET_KEY >= 50`, `CHECKOUT_MODE='disabled'`, `ALLOW_WITHDRAWALS=False`, `CORS`/`HSTS`/`SSL` defaults in `amazoniaviva/settings.py` were NOT weakened, and `on_delete=PROTECT` genuinely protects financial history.
3. **Test Authenticity Check (`autenticacion/tests.py`)**: Confirm `DataIntegrityAndReportsTests` tests genuine ORM/API paths (no mocked-out constraints or fake PDF bytes).
4. **Independent Reproduction of Worker Claims**: Re-run `python3 scripts/versionamiento.py check`, `python3 -m unittest discover -s tests -p 'test_versionamiento.py'`, repo-wide Python `ast.parse`, and `python3 manage.py check` (verifying truthfully whether `django` is installed or absent).
5. **Protected Branch Integrity**: Verify `git rev-parse main` and `git show-ref refs/heads/main` remain strictly `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`.
