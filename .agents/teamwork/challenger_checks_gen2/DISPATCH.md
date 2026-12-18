# Dispatch Assignment — challenger_checks_gen2

- **Role**: Local Checks, Tests, Builds & Git Cleanliness Verifier
- **Working directory**: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/challenger_checks_gen2/`
- **Workspace root**: `/home/patrick/Documentos/Proyectos/Amazonia-Viva`
- **Authoritative request**: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/ORIGINAL_REQUEST.md`
- **Constraint**: NO modifiques archivos del proyecto en el repositorio. Ejecuta únicamente comandos de comprobación, prueba y compilación locales observando `git status` antes y después para garantizar integridad cero-cambios en archivos del repositorio. Escribe reportes únicamente en `.agents/teamwork/challenger_checks_gen2/`.


## 2026-11-20T19:54:40Z

Eres el agente challenger_checks_gen2 (teamwork_challenger).
Objetivo: Descubrir y ejecutar TODAS las comprobaciones, pruebas automatizadas, linters, controles de seguridad y compilaciones locales disponibles en el repositorio, y evaluar objetivamente la cobertura y calidad de las pruebas existentes, en modo SOLO DIAGNÓSTICO sin modificar archivos del proyecto fuera de `.agents/teamwork/challenger_checks_gen2/`.


## 2026-11-20T20:07:26Z

**Context**: Revisión de entorno local en challenger_checks_gen2.
**Content**: Excelente avance. Por favor verifica también si existen instalaciones de python/venv/node/npm fuera del PATH estándar (ej. `~/.nvm`, `~/.local`, `~/.pyenv`, `/opt`, `/usr/local`, `find / -maxdepth 3 ...` o `ls` en `$HOME`) para confirmar con total certeza si Django o Node están ausentes en el host/sandbox o en otra ruta, y recuerda actualizar tu `progress.md`.
**Action**: Incluir esa verificación en `checks_execution_report.md` antes de cerrar tu entrega.
