# BRIEFING — 2026-12-08T12:48:00-05:00

## Mission
Implement all Backend changes for `M5_auth_legal_mocks` (`P0-09` and `P0-10`) on branch `docs/mej-005-pagos` without modifying `frontend_project/` or `main`.

## 🔒 My Identity
- Archetype: teamwork_worker
- Roles: implementer, qa, specialist
- Working directory: /home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/worker_m5_backend/
- Original parent: 34e6718c-050d-421c-bc0d-56c8b2a6d225
- Milestone: M5_auth_legal_mocks

## 🔒 Key Constraints
- Exclusive ownership: `amazoniaviva/settings.py`, `.env.example`, `autenticacion/models.py`, `autenticacion/migrations/0022_usuario_verificacion_terminos_docs.py`, `autenticacion/admin.py`, `autenticacion/auth_emails.py`, `autenticacion/operaciones_pedidos.py`, `autenticacion/throttles.py`, `autenticacion/serializers.py`, `autenticacion/views.py`, `autenticacion/urls.py`, `autenticacion/tests.py`, delete `autenticacion/fixtures/datos_gobierno.json`.
- Do NOT touch `frontend_project/**` or `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`).
- Genuine implementations only, no hardcoded/fake outputs.

## Current Parent
- Conversation ID: 34e6718c-050d-421c-bc0d-56c8b2a6d225
- Updated: 2026-12-08T12:48:00-05:00

## Task Summary
- **What to build**: Email verification & password reset flow (`P0-09`), mock removal (`VerificarCredenciales` + `datos_gobierno.json`), `documentos_verificados_admin` Option B + NIT/RUT/RNT format validation, `GET /api/config/legal/`, `acepta_terminos` validation & `terminos_aceptados_en`, unified cancellation policy (`calcular_politica_cancelacion_tour`), and full automated tests.
- **Success criteria**: Specs in `explorer_m5_1/handoff.md`, `explorer_m5_2/handoff.md`, `explorer_m5_3/handoff.md` satisfied, AST & available checks pass.
- **Interface contracts**: `.agents/teamwork/orchestrator_remediation_gen5/PROJECT.md`

## Key Decisions Made
- Checked `0001_initial.py`: `Agencia`, `Proveedor`, `Turista` inherit `UserManager` with `use_in_migrations=True`, so `0022` will include `AlterModelManagers` for `usuario`, `agencia`, `proveedor`, `turista` plus `idx_usuario_email_verificado` `AddIndex` to keep `makemigrations --check --dry-run` clean.
- Verified `import time` and `import os` in `autenticacion/views.py` are used exclusively by `VerificarCredenciales` and can be safely removed.
- Sandbox lacks `django`/`node`/`docker`; Python 3.14.9 is available for AST/syntax checks and `tests/test_versionamiento.py` + `scripts/versionamiento.py check`.

## Change Tracker
- **Files modified**: (pending)
- **Build status**: Not yet run
- **Pending issues**: Implement all backend M5 changes and tests.

## Quality Status
- **Build/test result**: Pending
- **Lint status**: Pending
- **Tests added/modified**: Pending

## Artifact Index
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/worker_m5_backend/DISPATCH.md` — Assignment dispatch
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/worker_m5_backend/BRIEFING.md` — Working memory
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/worker_m5_backend/progress.md` — Liveness heartbeat
