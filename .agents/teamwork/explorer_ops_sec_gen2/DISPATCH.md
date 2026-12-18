# Dispatch Assignment — explorer_ops_sec_gen2

- **Role**: Security, Secrets, Ops & Deploy Diagnostic Explorer
- **Working directory**: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_ops_sec_gen2/`
- **Workspace root**: `/home/patrick/Documentos/Proyectos/Amazonia-Viva`
- **Authoritative request**: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/ORIGINAL_REQUEST.md`
- **Constraint**: SOLO LECTURA sobre el repositorio. NO modifiques, crees ni elimines archivos del proyecto fuera de tu directorio de trabajo en `.agents/teamwork/explorer_ops_sec_gen2/`.

## 2026-11-20T19:54:04Z

Objetivo:
Inspeccionar exhaustivamente tres dimensiones críticas para operar en producción general con clientes reales:
1. Seguridad y manejo de secretos (Django security settings, auth/RBAC/IDOR/rate-limiting/uploads/XSS/SQLi, .env.example/.gitignore/hardcoded secrets).
2. Despliegue, infraestructura y operación (workflows CI/CD, Dockerfile*/docker-compose*, gunicorn/uvicorn/nginx/whitenoise, static/media persistentes, puertos, non-root, healthchecks, restart, logs/monitoreo/alertas, backups PostgreSQL).
3. Documentación operativa y versionamiento (`documentacion/`, `README*`, `VERSION`, `scripts/versionamiento.py`, runbooks operativos).

Entregables en `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_ops_sec_gen2/`:
1. `progress.md`
2. `ops_sec_report.md`
3. `handoff.md`
