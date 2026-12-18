# BRIEFING — 2026-11-20T20:18:00Z

## Mission
Realizar una inspección diagnóstica de solo lectura sobre Seguridad/Secretos, Despliegue/Infraestructura/Operación y Documentación operativa/Versionamiento de Amazonia Viva para dictaminar preparación para producción con clientes reales.

## 🔒 My Identity
- Archetype: teamwork_explorer
- Roles: investigation, synthesis
- Working directory: /home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_ops_sec_gen2/
- Original parent: 509db7a7-5519-4301-9675-9a63372e476d
- Milestone: Production Readiness Diagnostic

## 🔒 Key Constraints
- Read-only investigation — do NOT implement or modify any project files outside `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_ops_sec_gen2/`
- Provide exact file paths, line numbers, configurations, and command outputs as evidence
- Classify findings with severities (`BLOQUEADOR CRÍTICO`, `ALTO`, `MEDIO`, `BAJO`, `OK`)

## Current Parent
- Conversation ID: 509db7a7-5519-4301-9675-9a63372e476d
- Updated: 2026-11-20T20:18:00Z

## Investigation State
- **Explored paths**: `amazoniaviva/settings.py`, `urls.py`, `wsgi.py`, `asgi.py`, `Dockerfile`; `docker-compose.yml`, `.env.example`, `.gitignore`, `.dockerignore`, `build.sh`, `requirements.txt`; `.github/workflows/*.yml`; `autenticacion/*.py`, `fixtures/datos_gobierno.json`, `management/commands/*.py`; `frontend_project/Dockerfile`, `nginx.conf`, `vite.config.js`, `package.json`, `src/api/axios.js`, `src/router/index.js`, `src/views/{login,signup,pago,perfil-empresa}.vue`, `public/sw.js`; `documentacion/*`, `README.md`, `VERSION`, `scripts/versionamiento.py`, `correcciones.md`, `create_test_users.py`.
- **Key findings**: 7 BLOQUEADORES CRÍTICOS (historial Git `fce7974`/`e99c488` + `db.sqlite3` trackeado; sin verificación email ni password reset; `DEFAULT_FILE_STORAGE`/`STATICFILES_STORAGE` obsoletos en Django 6; falta `collectstatic`; Postgres expuesto `5433:5432` y en `proxy-network` sin backups; sin scheduler para `expirar_pedidos`) + 5 ALTO + 4 MEDIO + 2 BAJO. `versionamiento.py check` y 22 tests pasan; `manage.py check` / `npm` / `docker` no ejecutables en este sandbox por ausencia de binarios/dependencias.
- **Unexplored areas**: Configuración externa real del VPS (proxy inverso, cron, `.env` real, credenciales externas).

## Key Decisions Made
- Emitido veredicto **NO LISTO** para producción general con clientes reales desde el ámbito Seguridad/Infraestructura/Operación/Docs.
- Generados `ops_sec_report.md` y `handoff.md` en el directorio exclusivo del agente sin alterar archivos del repositorio.

## Artifact Index
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_ops_sec_gen2/DISPATCH.md` — Dispatch assignment log
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_ops_sec_gen2/progress.md` — Liveness heartbeat and checklist
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_ops_sec_gen2/ops_sec_report.md` — Detailed point-by-point diagnostic report
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_ops_sec_gen2/handoff.md` — Final 5-component handoff report
