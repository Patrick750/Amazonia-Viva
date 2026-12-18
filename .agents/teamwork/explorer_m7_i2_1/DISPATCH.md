## 2026-12-12T16:02:06Z
Sender: `7594137b-3df0-40ab-96aa-751992e2bddc`
Role: `explorer_m7_i2_1` (`teamwork_explorer`) — Milestone `M7_validation_certification` (Iteration 2, Step a — Activation Sequence & `.env` / Settings Parity Explorer).

Task:
Verify every environment key and activation step in `documentacion/certificacion-produccion.md` (especially Section 5.1, lines `170-200`, and Compuerta 2, lines `140-155`) against `.env.example`, `amazoniaviva/settings.py`, `autenticacion/wompi.py`, `autenticacion/compras.py`, `autenticacion/vistas_pagos.py`, `frontend_project/Dockerfile`, `.github/workflows/deploy.yml`, `docker-compose.yml`, and `documentacion/seguridad-implementada.md`:
1. Confirm `PAYMENT_PROVIDER=wompi` omission in Section 5.1 (`.env.example:58`, `settings.py:68`, `compras.py:184`, `wompi.py:25`, `vistas_pagos.py:46,60`) and specify exact placement in Section 5.1 (plus rollback reset of `PAYMENT_PROVIDER=none` or keeping `CHECKOUT_MODE=disabled` in Section 5.2).
2. Verify `VITE_*` build-time ARGs (`frontend_project/Dockerfile:8-30`, `.github/workflows/deploy.yml:138-148`) vs backend runtime `.env` `CORPORATE_*` (`settings.py:56-62`) for Compuerta 2 (`certificacion-produccion.md:149`).
3. Verify `reviewer_m7_2`'s minor note on `PostgreSQL 15` (`docker-compose.yml`) / `Node 22` (`frontend_project/Dockerfile`) vs CI `PostgreSQL 16` / `Node 24` (`deploy.yml`) at `certificacion-produccion.md:107`, plus `.env` / `proxy-network` / `set -a; . ./.env; set +a` prerequisites for deferred Compose/psql drill commands.
4. Recommend exact edits for `worker_m7_i2` in `documentacion/certificacion-produccion.md`.
