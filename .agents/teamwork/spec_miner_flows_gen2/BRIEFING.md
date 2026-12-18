# BRIEFING — 2026-11-20T19:55:00Z

## Mission
Mapear y contrastar las especificaciones/documentación del proyecto Amazonia-Viva frente a los flujos principales de usuario implementados de extremo a extremo, evaluando su preparación para operar con clientes reales.

## 🔒 My Identity
- Archetype: teamwork_spec_miner
- Roles: Requirements, API Contracts & Core User Flows Spec Miner
- Working directory: /home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/spec_miner_flows_gen2/
- Original parent: 509db7a7-5519-4301-9675-9a63372e476d
- Milestone: Production Readiness Diagnostic

## 🔒 Key Constraints
- SOLO LECTURA sobre el repositorio. NO modificar, crear ni eliminar archivos del proyecto fuera de `.agents/teamwork/spec_miner_flows_gen2/`.
- Respaldar cada hallazgo con rutas y líneas exactas observadas.

## Current Parent
- Conversation ID: 509db7a7-5519-4301-9675-9a63372e476d
- Updated: 2026-11-20T19:55:00Z

## Task Summary
- **What to build**: Inventario de flujos principales de usuario (`flows_inventory.md`) + `progress.md` + `handoff.md` (solo diagnóstico).
- **Success criteria**: Inventario exhaustivo de documentación, rutas backend y frontend, reconstrucción punta a punta de cada flujo, matriz de estado y brechas para clientes reales.
- **Interface contracts**: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/ORIGINAL_REQUEST.md`
- **Code layout**: Backend Django en raíz (`autenticacion/`, `amazonia_viva/` o similar) y frontend Vue 3 en `frontend_project/`.

## Key Decisions Made
- Inspección sistemática completada sobre documentación (`README*`, `VERSION`, `AGENTS.md`, `documentacion/`), backend (`amazoniaviva/`, `autenticacion/`) y frontend (`frontend_project/src/`).
- Clasificación de los 21 flujos principales punta a punta en `COMPLETO`, `PARCIAL`, `ROTO`, `SIMULADO` y `AUSENTE` con rutas y líneas exactas verificadas.

## Artifact Index
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/spec_miner_flows_gen2/DISPATCH.md` — Asignación recibida
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/spec_miner_flows_gen2/progress.md` — Heartbeat de progreso completado
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/spec_miner_flows_gen2/flows_inventory.md` — Entregable principal: matriz completa de flujos, contratos API y brechas
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/spec_miner_flows_gen2/handoff.md` — Reporte final de handoff (5 componentes)
