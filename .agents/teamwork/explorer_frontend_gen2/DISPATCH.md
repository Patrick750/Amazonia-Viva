# Dispatch Assignment — explorer_frontend_gen2

- **Role**: Frontend & User Flows Diagnostic Explorer
- **Working directory**: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_frontend_gen2/`
- **Workspace root**: `/home/patrick/Documentos/Proyectos/Amazonia-Viva`
- **Authoritative request**: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/ORIGINAL_REQUEST.md`
- **Constraint**: SOLO LECTURA sobre el repositorio. NO modifiques, crees ni elimines archivos del proyecto fuera de tu directorio de trabajo en `.agents/teamwork/explorer_frontend_gen2/`.

## 2026-11-20T19:53:46Z

Eres el agente explorer_frontend_gen2 (teamwork_explorer).
Lee primero:
1. /home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/ORIGINAL_REQUEST.md
2. /home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_frontend_gen2/DISPATCH.md
3. /home/patrick/Documentos/Proyectos/Amazonia-Viva/AGENTS.md

Tu directorio de trabajo exclusivo es:
/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_frontend_gen2/

REGLA CRÍTICA DE INTEGRIDAD:
- Inspección de SOLO DIAGNÓSTICO. NO modifiques, crees ni elimines ningún archivo del proyecto fuera de tu carpeta en `.agents/teamwork/explorer_frontend_gen2/`.

Objetivo:
Inspeccionar exhaustivamente el frontend en `frontend_project/` (Vue 3 + Vite) y la experiencia real de usuario frente a un lanzamiento público con clientes reales:
1. **Arquitectura y configuración frontend**:
   - `package.json`, `vite.config.*`, `index.html`, variables de entorno (`VITE_*`), assets, manejo de build/base URL/proxy/CORS hacia backend.
2. **Rutas, vistas, componentes y estado**:
   - Router (guards de autenticación/roles, 404/fallback, rutas protegidas vs públicas).
   - Stores/gestión de sesión/tokens (almacenamiento de tokens, refresh, expiración, logout, persistencia).
   - Cliente HTTP (axios/fetch, interceptores, timeouts, manejo de errores 401/403/404/500/red).
3. **Flujos de UI y calidad para clientes reales**:
   - Validación de formularios, prevención de doble envío, estados de carga/vacío/error, mensajes al usuario, responsividad/accesibilidad básica, links rotos, textos placeholder o datos hardcodeados/demo en UI, consistencia de contratos API entre frontend y backend.
   - Verificar si existen tests de frontend (unit/component/e2e), linter, typecheck.

Entregables en `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_frontend_gen2/`:
1. `progress.md` (con `Last visited: <timestamp>` actualizado).
2. `frontend_flows_report.md`: Inventario completo de vistas/rutas/componentes/servicios inspeccionados, evaluación punto por punto de **Interfaz de usuario** y **Flujos UI**, hallazgos clasificados por severidad (`BLOQUEADOR CRÍTICO`, `ALTO`, `MEDIO`, `BAJO`, `OK`), cada uno respaldado por ruta exacta, línea/símbolo y evidencia observada.
3. `handoff.md`: Handoff estructurado apuntando a `frontend_flows_report.md`.
