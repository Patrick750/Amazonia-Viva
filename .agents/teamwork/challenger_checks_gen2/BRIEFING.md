# BRIEFING — 2026-11-20T20:16:00Z

## Mission
Ejecutar todas las comprobaciones, pruebas automatizadas, linters, controles de seguridad y compilaciones locales disponibles en Amazonia-Viva (solo diagnóstico, cero modificaciones al repo) y evaluar objetivamente la cobertura y calidad de las pruebas existentes.

## 🔒 My Identity
- Archetype: teamwork_challenger
- Roles: critic, specialist
- Working directory: /home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/challenger_checks_gen2/
- Original parent: 509db7a7-5519-4301-9675-9a63372e476d
- Milestone: Production Readiness Diagnostic
- Instance: 1 of 1

## 🔒 Key Constraints
- Inspección de SOLO DIAGNÓSTICO: NO modificar, crear ni eliminar archivos del proyecto fuera de `.agents/teamwork/challenger_checks_gen2/`.
- Ejecutar `git status` ANTES y DESPUÉS de los comandos para verificar integridad cero-cambios en el repositorio.
- No trusts claims without empirical execution.

## Current Parent
- Conversation ID: 509db7a7-5519-4301-9675-9a63372e476d
- Updated: 2026-11-20T20:16:00Z

## Review Scope
- **Files to review**: Todo el repositorio (scripts, configuraciones, workflows, package.json, backend Django, tests)
- **Interface contracts**: `.agents/teamwork/ORIGINAL_REQUEST.md`, `AGENTS.md`
- **Review criteria**: Verificación empírica de checks/builds/tests, limpieza git, calidad y cobertura real de pruebas frente a producción.

## Attack Surface
- **Hypotheses tested**:
  - Entorno local tiene venv/Django/Node/Docker instalados fuera de PATH -> REFUTADO (`find / -maxdepth 4`, `pacman -Q`, `$HOME` sin runtimes ni dependencias).
  - Scripts stdlib (`versionamiento.py`, `test_versionamiento.py`) pasan -> CONFIRMADO (exit 0, 22/22 tests OK).
  - Suite `autenticacion/tests.py` es segura para correr con `DEBUG=false` -> REFUTADO por inspección de código (`RecorridosGpsTests`, `GrupoRecorridoTests`, `ImagenesPerfilTests` = 46 tests sin `SECURE_SSL_REDIRECT=False`).
- **Vulnerabilities found**:
  - 26/73 rutas de `autenticacion/urls.py` sin referencia en `tests.py`; `expirar_pedidos` y 11 comandos más sin tests; 0 tests frontend; `"vite": "beta"` y `npm install` en `frontend_project/Dockerfile`; archivos residuales rastreados (`db.sqlite3`, `temp_views_0891f6b.py` en UTF-16 LE, `scratch/*`).
- **Untested angles**:
  - Ejecución real de `manage.py test` contra PostgreSQL y `vite build` (bloqueados por ausencia de dependencias/runtimes en el sandbox).

## Loaded Skills
- None specified in dispatch message.

## Key Decisions Made
- Registrar fielmente tanto los checks stdlib exitosos como los bloqueos empíricos por entorno sandbox, sin instalar paquetes ni alterar el repo.
- Complementar con análisis estático AST y mapeo exhaustivo de cobertura URL/comandos/frontend.

## Artifact Index
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/challenger_checks_gen2/DISPATCH.md` — Registro de asignación
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/challenger_checks_gen2/progress.md` — Heartbeat de progreso
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/challenger_checks_gen2/checks_execution_report.md` — Reporte completo de ejecución y evaluación de pruebas
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/challenger_checks_gen2/handoff.md` — Handoff estructurado de 5 componentes
