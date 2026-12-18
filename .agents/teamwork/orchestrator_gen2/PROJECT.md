# Project Diagnostic Plan: Amazonia-Viva (Production Readiness Audit)

## Objetivo
Evaluar integralmente si el repositorio `Amazonia-Viva` está listo para operar en producción general con clientes reales, mediante inspección de solo diagnóstico (sin modificar archivos del proyecto) combinada con la ejecución real de todas las pruebas, comprobaciones y compilaciones locales disponibles.

## Áreas de Inspección (Rúbrica)
1. **Lógica de negocio / Servidor (Backend Django + DRF)**: `autenticacion/`, configuración raíz, modelos, serializers, vistas, permisos, validaciones, manejo de errores, integraciones externas, concurrencia/transacciones.
2. **Interfaz de usuario (Frontend Vue 3 + Vite)**: `frontend_project/`, rutas, vistas, componentes, stores, manejo de sesión/tokens, validaciones, estados de carga/error, accesibilidad, variables `VITE_*`, bundle de producción.
3. **Datos y migraciones**: Esquema de BD, consistencia de migraciones, comandos de administración/seeds (idempotencia, ausencia de datos demo en producción), configuración PostgreSQL, integridad referencial, respaldos.
4. **Seguridad y manejo de secretos**: Configuración Django de producción (`DEBUG`, `SECRET_KEY`, `ALLOWED_HOSTS`, HTTPS/HSTS, cookies, CORS/CSRF), autenticación/autorización/IDOR, rate limiting, exposición de secretos en repo/`.env.example`, dependencias.
5. **Flujos principales de usuario**: Trazabilidad punta a punta (registro/login/recuperación, catálogo/paquetes/reservas/pagos/contacto o los módulos reales del negocio), consistencia UI ↔ API ↔ BD, flujos de error y recuperación.
6. **Pruebas automatizadas y compilaciones locales**: Ejecución real de `manage.py check`, `makemigrations --check --dry-run`, `manage.py test`, `versionamiento.py check`, `check --deploy --tag security`, `frontend_project` build/tests/lint, más evaluación crítica de cobertura y calidad de las pruebas existentes.
7. **Documentación operativa y despliegue**: `documentacion/`, `AGENTS.md`, `.github/workflows/deploy.yml`, Docker/Compose, nginx/reverse proxy, `VERSION`, scripts operativos, healthchecks, observabilidad/logs, runbooks.

## Frentes de Trabajo (Fases)
| Frente | Tipo | Directorio | Alcance | Estado |
|--------|------|------------|---------|--------|
| F1-Backend | `teamwork_explorer` | `explorer_backend_gen2_r3/` | Lógica de negocio, servidor Django/DRF, datos y migraciones | DONE (`7f5fae5d-d85f-4aaf-93f1-e88d19e7c0e5`) |
| F1-Frontend | `teamwork_explorer` | `explorer_frontend_gen2_r2/` | UI Vue 3, cliente API, rutas, estados de error, flujos UI | DONE (`a8cf0a8b-764b-4e37-a99d-82caeb65159c`) |
| F1-OpsSec | `teamwork_explorer` | `explorer_ops_sec_gen2/` | Seguridad, secretos, despliegue CI/CD, Docker, documentación operativa | DONE (`7c37f51c-8833-4af9-8720-dfe598424294`) |
| F1-Flows | `teamwork_spec_miner` | `spec_miner_flows_gen2/` | Inventario de requerimientos/flujos documentados vs implementados | DONE (`84ab8424-9624-4271-9aea-1ad9283a9428`) |
| F1-Checks | `teamwork_challenger` | `challenger_checks_gen2/` | Ejecución real de controles, tests, security check y builds + análisis de cobertura | DONE (`dc1d4299-ecab-47e9-9b30-716cbb56bfa7`) |
| F2-Audit | `teamwork_auditor` | `auditor_integrity_gen2/` | Auditoría forense de autenticidad (sin stubs/mocks en prod) y limpieza de `git status` | DONE (`2293cef7-67b8-4597-9a78-e6eb39819be3`) |
| F2-Review | `teamwork_reviewer` | `reviewer_verdict_gen2/` | Revisión adversaria de evidencia, severidades, rúbrica y veredicto final | DONE (`cfa04e5d-95bb-45be-bf93-801e23ed8119`) |

## Criterio de Integridad
- Ningún archivo fuera de `.agents/teamwork/` puede ser creado, editado ni eliminado.
- Toda afirmación debe citar ruta exacta, símbolo/configuración observada o salida verbatim de comando.
