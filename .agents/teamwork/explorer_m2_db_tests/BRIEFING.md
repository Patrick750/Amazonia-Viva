# BRIEFING — 2026-11-21T21:15:00Z

## Mission
Investigate DB pool/timeout settings in `amazoniaviva/settings.py`, audit `autenticacion/tests.py` and `autenticacion/admin.py` for `Detalles_Venta` / constraints / `ExportarDespachoProveedorAPIView`, and design focused unit tests for Milestone M2 (`P0-08` + `P1-07`).

## 🔒 My Identity
- Archetype: teamwork_explorer
- Roles: investigation, synthesis
- Working directory: /home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m2_db_tests/
- Original parent: 38cc2f6a-fd61-4a9e-a073-3e60cf1511a0
- Milestone: M2_data_detalles_venta (P0-08 + P1-07)

## 🔒 Key Constraints
- Read-only investigation — do NOT modify any repository source code or `db.sqlite3`
- Only write reports/metadata in `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m2_db_tests/`

## Current Parent
- Conversation ID: 38cc2f6a-fd61-4a9e-a073-3e60cf1511a0
- Updated: 2026-11-21T21:15:00Z

## Investigation State
- **Explored paths**:
  - `amazoniaviva/settings.py`, `requirements.txt`, `.env.example`, `.github/workflows/deploy.yml`, `amazoniaviva/Dockerfile`, `docker-compose.yml`
  - `autenticacion/tests.py`, `autenticacion/admin.py`, `autenticacion/models.py`, `autenticacion/vistas_reportes.py`, `autenticacion/urls.py`, `autenticacion/compras.py`, `autenticacion/wompi.py`, `autenticacion/serializers.py`, `autenticacion/views.py`, `autenticacion/views_productos.py`, `autenticacion/vistas_experiencias.py`, `autenticacion/vistas_liquidacion.py`, `autenticacion/migrations/*`
  - `db.sqlite3` (read-only URI inspection)
- **Key findings**:
  - `settings.py:171-180` needs engine-conditional pooling (`CONN_MAX_AGE=60`, `CONN_HEALTH_CHECKS=True`) and `OPTIONS` (`connect_timeout`, `statement_timeout`, `lock_timeout`) applied only when `ENGINE` starts with `django.db.backends.postgresql`, preserving SQLite test compatibility.
  - `tests.py` has 4 direct `Detalles_Venta.objects.create(..., producto=..., paquete=0)` / `producto=0` calls (`lines 58, 435, 949, 1190`) that will break on FK migration unless updated to `None`; zero `User.delete()` tests; zero DB-level `CheckConstraint`/`UniqueConstraint` tests; only a 403 `GET` test for `ExportarDespachoProveedorAPIView` (`line 70`).
  - `db.sqlite3` has 774 `Detalles_Venta` rows with 0 orphans, 0 negative/zero constraint violations, and 0 duplicate `Favoritos`/`ExperienciaCalificacion`.
- **Unexplored areas**: None within M2 scope (note: local Python env lacks Django installed, so runtime test execution must occur in Docker/CI or venv).

## Key Decisions Made
- Completed read-only audit and synthesized test designs and settings configuration into `handoff.md`.

## Artifact Index
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m2_db_tests/DISPATCH.md` — Dispatch log
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m2_db_tests/BRIEFING.md` — Persistent working memory
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m2_db_tests/handoff.md` — 5-Component Handoff Report for M2
