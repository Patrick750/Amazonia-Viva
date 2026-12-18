# BRIEFING — 2026-12-10T20:23:00Z

## Mission
Implement Wave 3 `M6a_p1_backend_ops` remediation across backend security/uploads/endpoints/carry-forwards, Nginx/Dockerfile/CI/seeds/`.env.example`, `DEBUG=false` tests + new tests, and documentation/runbooks on branch `docs/mej-005-pagos`.

## 🔒 My Identity
- Archetype: teamwork_worker
- Roles: implementer, qa, specialist
- Working directory: /home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/worker_m6a/
- Original parent: fd72f5ff-7c2b-4d12-acd9-76736ddae49b
- Milestone: M6a_p1_backend_ops

## 🔒 Key Constraints
- DO NOT touch, checkout, merge, rebase, reset, or alter `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`). Active branch must remain `docs/mej-005-pagos`.
- EXCLUSIVE WRITE OWNERSHIP: `autenticacion/**`, `amazoniaviva/**`, `frontend_project/Dockerfile`, `frontend_project/nginx.conf`, `.github/**`, `README.md`, `.env.example`, `documentacion/**`, `scripts/**`, `tests/**`.
- NEVER modify `frontend_project/src/**`, `frontend_project/index.html`, `frontend_project/vite.config.js`, `frontend_project/public/**` (owned by `worker_m6b`), nor `VERSION`, `CHANGELOG.md`, `frontend_project/package.json`, `frontend_project/package-lock.json`, or `README.md` line 3 (`Versión: **5.28.1**`).
- Preserve `CatalogoProductos` returning a `list` and `CatalogoTours` returning `{ count, page, page_size, total_pages, results }`.
- Never cheat or fabricate test/validation outputs; write metadata `.md` files only in `.agents/teamwork/`.

## Current Parent
- Conversation ID: fd72f5ff-7c2b-4d12-acd9-76736ddae49b
- Updated: 2026-12-10T20:23:00Z

## Task Summary
- **What to build**: Complete M6a backend security, ops/CI, tests, and documentation remediation.
- **Success criteria**: All M6a targets implemented cleanly, AST/versioning/unittest checks pass, `main` SHA untouched, strict M6a file ownership, complete Hard Handoff.
- **Interface contracts**: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen6/PROJECT.md`
- **Code layout**: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen6/PROJECT.md`

## Key Decisions Made
- Added `autenticacion/uploads.py` centralizing image magic-byte/Pillow/pixel-limit checks and OOXML `.xlsx` zip-bomb checks.
- Added `Detalles_Venta.entregado_en` + migration `0023_detalles_venta_entregado_en.py` enforcing the 5-business-day postventa return window.
- Added `TRUSTED_PROXY_COUNT` right-most `X-Forwarded-For` extraction + `TokenRefreshThrottle` + `AdminLoginThrottle` (`POST /admin/login/` only, leaving `GET /admin/login/` unthrottled for `HEALTHCHECK`).
- Preserved Nginx port 80 with `libcap` `cap_net_bind_service=+ep` and `USER nginx` in `frontend_project/Dockerfile` so `docker-compose.yml` stays compatible.
- Pinned all 7 GitHub Actions by SHA in `.github/workflows/deploy.yml`, restricted deploy to `main`, added pre-migrate `pg_dump` backup, all 5 catalog seeds, and `--no-build --remove-orphans`.

## Change Tracker
- **Files modified/created**: `autenticacion/uploads.py`, `autenticacion/models.py`, `autenticacion/migrations/0023_detalles_venta_entregado_en.py`, `autenticacion/operaciones_pedidos.py`, `autenticacion/serializers.py`, `autenticacion/serializers_productos.py`, `autenticacion/vistas_experiencias.py`, `autenticacion/views_productos.py`, `autenticacion/views.py`, `autenticacion/vistas_reportes.py`, `autenticacion/vistas_liquidacion.py`, `autenticacion/throttles.py`, `autenticacion/urls.py`, `amazoniaviva/settings.py`, `amazoniaviva/urls.py`, `autenticacion/management/commands/seed_categorias_productos.py`, `autenticacion/tests.py`, `frontend_project/nginx.conf`, `frontend_project/Dockerfile`, `.github/workflows/deploy.yml`, `.env.example`, `README.md`, `documentacion/seguridad-implementada.md`, `documentacion/instructivo-versionamiento.md`, `documentacion/despliegue-y-operacion.md`.
- **Build status**: `versionamiento.py check` PASS (`5.28.1`), `tests/test_versionamiento.py` PASS (`22/22`), Python AST PASS (`80/80`). Django/Docker/Node absent in sandbox (documented for CI).
- **Pending issues**: Run Django `manage.py check`, `makemigrations --check`, `check --deploy --tag security`, `test autenticacion`, `docker build`, and host `git rm --cached` in CI / host.

## Quality Status
- **Build/test result**: Sandbox checks PASS (`versionamiento.py check`, `22/22` unittest, `80/80` AST). Runtime Django/Nginx/Docker checks pending CI/host.
- **Lint status**: Clean AST across all 80 Python files.
- **Tests added/modified**: Fixed `DEBUG=false` decorators + `dt_timezone.utc` + PNG bytes in `ImagenesPerfilTests`; added 6 test classes (`ExpirarPedidosCommandTests`, `SeedCategoriasProductosTests`, `DetalleFeedbackHardeningTests`, `UploadZipAndExcelValidationTests`, `EndpointValidationAndCarryForwardTests`, `DeploySecuritySettingsTests`).

## Artifact Index
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/worker_m6a/DISPATCH.md` — recorded dispatch
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/worker_m6a/progress.md` — liveness heartbeat
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/worker_m6a/handoff.md` — final Hard Handoff report
