# BRIEFING — 2026-12-10T20:08:00Z

## Mission
Produce a complete, line-numbered, read-only investigation and implementation plan for `worker_m6a` (`M6a_p1_backend_ops`) covering `DEBUG=false` compatibility in tests/settings, test coverage gaps (including M2-M5 carry-forwards), and documentation/runbooks/versioning.

## 🔒 My Identity
- Archetype: `teamwork_explorer`
- Roles: explorer, synthesizer
- Working directory: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m6a_3/`
- Original parent: `fd72f5ff-7c2b-4d12-acd9-76736ddae49b`
- Milestone: `M6a_p1_backend_ops` (Wave 3, Step a)

## 🔒 Key Constraints
- Read-only investigation — do NOT modify any repository source files.
- DO NOT touch, checkout, merge, rebase, reset, or alter `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`). Active branch must remain `docs/mej-005-pagos`.
- `M6a` strict file ownership: `autenticacion/**`, `amazoniaviva/**`, `frontend_project/Dockerfile`, `frontend_project/nginx.conf`, `.github/**`, `README.md`, `.env.example`, `documentacion/**`, `scripts/**`, `tests/**`.
- Keep `versionamiento.py check` green (`5.28.1`).

## Current Parent
- Conversation ID: `fd72f5ff-7c2b-4d12-acd9-76736ddae49b`
- Updated: `2026-12-10T20:08:00Z`

## Investigation State
- **Explored paths**: `amazoniaviva/settings.py`, `autenticacion/tests.py`, `autenticacion/views.py`, `autenticacion/views_productos.py`, `autenticacion/vistas_experiencias.py`, `autenticacion/vistas_reportes.py`, `autenticacion/vistas_liquidacion.py`, `autenticacion/operaciones_pedidos.py`, `autenticacion/management/commands/expirar_pedidos.py`, `autenticacion/management/commands/seed_categorias_productos.py`, `autenticacion/models.py`, `autenticacion/urls.py`, `README.md`, `.env.example`, `documentacion/*`, `scripts/versionamiento.py`, `tests/test_versionamiento.py`, `docker-compose.yml`, `amazoniaviva/Dockerfile`, `.github/workflows/deploy.yml`, `CHANGELOG.md`.
- **Key findings**:
  1. `DEBUG=false`: `RecorridosGpsTests` (L1224, 27 tests), `GrupoRecorridoTests` (L1482, 10 tests), `ImagenesPerfilTests` (L1579, 9 tests) lack `@override_settings(DEBUG=True, SECURE_SSL_REDIRECT=False, ...)`, failing with 301 when `DEBUG=false`; `tests.py:1444,1477` use `timezone.UTC` (removed in Django 5+/6.0) instead of `dt_timezone.utc`; `settings.py:149-158` defaults `CORS_ALLOWED_ORIGINS`/`CSRF_TRUSTED_ORIGINS` to `http://localhost*` even when `DEBUG=False`.
  2. Test gaps & M2-M5 carry-forwards: `expirar_pedidos` has 0 tests; `ImagenesPerfilTests.imagen()` sends `b'x'*100` which will break once P1-03 magic-byte validation lands; `FavoritoView`, `ExportarDespachoProveedorAPIView`, `ExportarManifiestoAgenciaAPIView`, `SolicitudRetiroSerializer`, `VerificarEmail`, `ConfirmarPasswordView`, `DashboardKPIsView`, `DetalleFeedbackView`, and upload/ZIP/Excel validation need explicit hardening + tests.
  3. Docs/Versioning: `versionamiento.py check` (`5.28.1`) and `22/22` tests in `tests/test_versionamiento.py` pass; `README.md` still cites Render/Neon & `npm install`; `.env.example` omits `POSTGRES_*`, `BACKUP_*`, `RECORRIDOS_*`; `documentacion/seguridad-implementada.md` has stale `VOIDED` stock note & old test counts; `documentacion/instructivo-versionamiento.md` cites temp branch `codex/mej-004-auth-ux`; dedicated VPS/Docker/Wompi/Backup/Restore/Legal/Secret-purge runbook needed.
- **Unexplored areas**: Live `manage.py` & `npm` runtime execution (absent in host sandbox; deferred to CI/Docker).

## Key Decisions Made
- Deliver complete line-numbered edit plan in `handoff.md` for `worker_m6a`.

## Artifact Index
- `.agents/teamwork/explorer_m6a_3/DISPATCH.md` — Dispatch log
- `.agents/teamwork/explorer_m6a_3/BRIEFING.md` — Situational awareness
- `.agents/teamwork/explorer_m6a_3/progress.md` — Liveness heartbeat
- `.agents/teamwork/explorer_m6a_3/handoff.md` — Final Hard Handoff report
