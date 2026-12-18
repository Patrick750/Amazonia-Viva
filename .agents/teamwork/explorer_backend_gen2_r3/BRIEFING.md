# BRIEFING — 2026-11-20T21:00:00Z

## Mission
Diagnóstico de solo lectura de las áreas 1) Lógica de negocio y servidor (`amazoniaviva/`, `autenticacion/`) y 2) Datos y migraciones (`models.py`, `migrations/*`, `management/commands/*`, scripts raíz, configuración PostgreSQL) frente a preparación para producción con clientes reales.

## 🔒 My Identity
- Archetype: teamwork_explorer
- Roles: Backend & Data/Migrations Diagnostic Explorer
- Working directory: /home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_backend_gen2_r3/
- Original parent: 509db7a7-5519-4301-9675-9a63372e476d
- Milestone: Production Readiness Diagnostic (Gen2 R3)

## 🔒 Key Constraints
- Read-only investigation — do NOT modify, create, or delete any repository files outside `.agents/teamwork/explorer_backend_gen2_r3/`
- Write `backend_data_report.md` INCREMENTALLY after each analyzed block, updating `progress.md` at each step
- Do NOT re-run `manage.py`/`npm` checks (handled by `challenger_checks_gen2`); focus 100% on deep code, business logic, data, and migrations inspection

## Current Parent
- Conversation ID: 509db7a7-5519-4301-9675-9a63372e476d
- Updated: 2026-11-20T21:00:00Z

## Investigation State
- **Explored paths**: `amazoniaviva/{settings.py,urls.py,wsgi.py,asgi.py,Dockerfile}`, `docker-compose.yml`, `.env.example`, `.dockerignore`, `requirements.txt`, `build.sh`, `.github/workflows/deploy.yml`, `autenticacion/{models.py,urls.py,throttles.py,permissions.py,compras.py,operaciones_pedidos.py,retiros.py,wompi.py,vistas_pagos.py,vistas_liquidacion.py,views.py,views_productos.py,vistas_experiencias.py,vistas_recorridos.py,vistas_reportes.py,serializers.py,serializers_productos.py,schemas.py,estandar_turistico.py,catalogo_dificultades.py,admin.py,forms.py,fixtures/datos_gobierno.json}`, `autenticacion/migrations/0001..0019`, `autenticacion/management/commands/*`, raíz (`create_test_*.py`, `update_test_products.py`, `enrich_extra_attributes.py`, `temp_views_0891f6b.py`).
- **Key findings**: 8 bloqueadores críticos y múltiples hallazgos altos/medios documentados en `backend_data_report.md`. Ambas áreas (Lógica de negocio/servidor y Datos/migraciones) dictaminadas como **NO LISTAS para producción con clientes reales**.
- **Unexplored areas**: `autenticacion/tests.py` (no inspeccionado en detalle por estar fuera de alcance de pruebas automatizadas / manejado por otro explorer) y proxy inverso externo fuera del repositorio.

## Key Decisions Made
- Completados los 6 bloques de análisis incrementalmente con citas exactas de archivo y línea.
- Verificada la ausencia de modificaciones al repositorio fuera de la carpeta asignada.

## Artifact Index
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_backend_gen2_r3/BRIEFING.md` — Memoria de trabajo
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_backend_gen2_r3/progress.md` — Heartbeat de progreso
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_backend_gen2_r3/backend_data_report.md` — Informe diagnóstico completo por bloques
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_backend_gen2_r3/handoff.md` — Reporte estructurado de cierre (5 componentes)
