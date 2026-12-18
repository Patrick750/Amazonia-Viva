## 2026-12-12T15:49:04Z
Sender: `7594137b-3df0-40ab-96aa-751992e2bddc`
Milestone: `M7_validation_certification` (Iteration 1, Step a — Oleada 1 AC1–AC3 & Git/Infra/Data Parity Audit).

Scope:
1. AC1 (Git, Secrets & Test Scripts): `git rev-parse main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`), `git branch --show-current` (`docs/mej-005-pagos`), `git status --short`, `git ls-files` checks for `db.sqlite3`, `create_test_users.py`, `create_test_products.py`, `reservar_hoy.py`, `__pycache__`, `scratch/`; verify `.gitignore`, `.dockerignore`, and rotation/purge operational guide in `documentacion/` for commits `fce7974` and `e99c488` without rewriting `main`.
2. AC2 (Settings `STORAGES`, Backend `Dockerfile`, `docker-compose.yml`).
3. AC3 (`Detalles_Venta` Migrations, Constraints & `ExportarDespachoProveedorAPIView`).
4. Recommend concrete certification documentation deliverables for `worker_m7` regarding AC1–AC3 and pre-launch host `git rm --cached` + `pg_dump`/`pg_restore` drill steps.
