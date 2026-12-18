## 2026-12-01T17:38:15Z

You are `worker_m3_backend` (`teamwork_worker`).
Your working directory is: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/worker_m3_backend/`
Write your `progress.md` and final `handoff.md` inside your working directory.

DO NOT CHEAT. All implementations must be genuine. DO NOT hardcode test results, create dummy/facade implementations, or circumvent the intended task. A teamwork_auditor will independently verify your work. Integrity violations WILL be detected and your work WILL be rejected.

CRITICAL RULES:
1. Read `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/ORIGINAL_REQUEST.md` before starting work.
2. Read `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen3/PROJECT.md`, `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m3_backend_schema/handoff.md`, and `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m3_wompi_queries_tz/handoff.md`.
3. CRITICAL GIT CONSTRAINT: Do NOT touch, checkout, merge, rebase, reset, or modify the `main` branch (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`). Work only on the active branch (`docs/mej-005-pagos`).
4. EXCLUSIVE FILE OWNERSHIP (DO NOT touch `frontend_project/**` — owned by `worker_m3_frontend`):
   You own ONLY:
   - `amazoniaviva/settings.py`
   - `autenticacion/models.py`
   - `autenticacion/migrations/0021_venta_envio_campos.py`
   - `autenticacion/schemas.py`
   - `autenticacion/compras.py`
   - `autenticacion/wompi.py`
   - `autenticacion/views.py`
   - `autenticacion/vistas_pagos.py`
   - `autenticacion/urls.py`
   - `autenticacion/vistas_reportes.py`
   - `autenticacion/vistas_experiencias.py`
   - `autenticacion/vistas_recorridos.py`
   - `autenticacion/serializers.py`
   - `autenticacion/serializers_productos.py`
   - `autenticacion/management/commands/expirar_pedidos.py`, `seed_paquetes.py`, `seed_ventas.py`
   - `autenticacion/tests.py`

TASK (`M3_checkout_wompi_tz` — Backend `P0-01`, `P0-02`, `P0-03` queries, `P0-04`, `P0-05`):
Implement per the two M3 backend Explorer blueprints with these exact consolidated decisions:
1. `P0-01` (`Venta` Shipping Persistence & Exposure)
2. `P0-02` (Backend Cart Preservation & Wompi Retry/Recovery)
3. `P0-03` (Strict `venta__estado_pago='Pagado'` Operational Queries & KPIs)
4. `P0-04` (Wompi `VOIDED` Stock Restoration & Detail Statuses)
5. `P0-05` (`TIME_ZONE = 'America/Bogota'`)
6. Tests (`autenticacion/tests.py`)
