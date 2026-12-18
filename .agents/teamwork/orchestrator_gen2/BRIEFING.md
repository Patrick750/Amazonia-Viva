# BRIEFING — 2026-11-20T19:55:15Z

## Mission
Realizar una inspección diagnóstica integral (de solo lectura sobre el repositorio) de Amazonia-Viva para evaluar y dictaminar si está listo para operar en producción general con clientes reales, respaldada por revisión completa de código/configuración y ejecución real de pruebas y compilaciones locales.

## 🔒 My Identity
- Archetype: teamwork_orchestrator
- Roles: orchestrator, user_liaison, human_reporter, successor
- Level: Project Orchestrator (gen2)
- Working directory: /home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_gen2/
- Original parent: Sentinel
- Original parent conversation ID: 29af81de-faf5-4328-ae04-6b6767d4c5df

## 🔒 My Workflow
- **Pattern**: Project Diagnostic Audit (read-only repository inspection, multi-agent exploration + execution + forensic audit + independent review)
- **Scope document**: /home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_gen2/PROJECT.md
1. **Decompose**: Dividir por capas/áreas del repositorio: (A) Backend, lógica de negocio y datos/migraciones; (B) Frontend y flujos de usuario; (C) Seguridad, secretos, despliegue y documentación operativa; (D) Inventario de flujos y contratos vs implementación; (E) Ejecución real de comprobaciones, pruebas y compilaciones locales.
2. **Dispatch & Execute**:
   - Fase 1: Despacho paralelo de 3 `teamwork_explorer`, 1 `teamwork_spec_miner` y 1 `teamwork_challenger`.
   - Fase 2: Despacho de `teamwork_auditor` (integridad y ausencia de cambios en el repo) y `teamwork_reviewer` (revisión adversaria de hallazgos, rúbrica y veredicto).
   - Fase 3: Síntesis final en `INFORME_DIAGNOSTICO.md`, `handoff.md` y reporte al Sentinel (`29af81de-faf5-4328-ae04-6b6767d4c5df`).
3. **On failure**: Retry -> Replace -> Skip (non-auditor only) -> Redistribute -> Redesign. (`teamwork_auditor` es no saltable).
4. **Succession**: Auto-sucesión si spawn_count >= 16 y sin subagentes pendientes.
- **Work items**:
  1. Phase 1: Backend & Data/Migrations Exploration [done]
  2. Phase 1: Frontend & User Flows Exploration [done]
  3. Phase 1: Security, Secrets, Ops & Deploy Exploration [done]
  4. Phase 1: Spec/Flows Mining & Contract Consistency [done]
  5. Phase 1: Local Checks, Tests & Builds Execution [done]
  6. Phase 2: Forensic Integrity & Clean-Repo Audit [done]
  7. Phase 2: Adversarial Production-Readiness Review [done]
  8. Phase 3: Diagnostic Report Synthesis & Handoff [done]
- **Current phase**: 3 (Complete)
- **Current focus**: Delivered INFORME_DIAGNOSTICO.md and handoff.md to Sentinel

## 🔒 Key Constraints
- Solo diagnóstico: PROHIBIDO modificar, crear o eliminar archivos del proyecto fuera de `.agents/teamwork/`.
- Nunca ejecutar builds/tests o explorar código directamente como orquestador: delegar todo a subagentes.
- Nunca reutilizar un subagente después de que entregue su handoff.
- Todos los hallazgos y el veredicto deben estar respaldados por rutas exactas, configuraciones observadas o salidas reales de comandos.
- Pasar siempre la ruta de `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/ORIGINAL_REQUEST.md` a cada subagente.

## Current Parent
- Conversation ID: 29af81de-faf5-4328-ae04-6b6767d4c5df
- Updated: 2026-11-20T19:47:30Z

## Key Decisions Made
- Reinicio limpio en `orchestrator_gen2/` con subdirectorios `_gen2` para evitar colisiones con la ejecución previa interrumpida por error transitorio de DNS.
- Se divide la Fase 1 en 5 frentes paralelos para cubrir todas las áreas exigidas en R1 y todos los controles locales exigidos en R1/AC2.
- Fase 1 completada al 100%; se avanza a Fase 2 con `teamwork_auditor` y `teamwork_reviewer` para validar evidencia, detectar falsos positivos/duplicados y confirmar limpieza del repositorio.
- Fase 2 aprobada (`CLEAN` + `APPROVE`); informe final consolidado en `INFORME_DIAGNOSTICO.md`.

## Team Roster
| Agent | Type | Work Item | Status | Conv ID |
|-------|------|-----------|--------|---------|
| explorer_backend_gen2 | teamwork_explorer | Backend, lógica de negocio y datos/migraciones | failed (DNS error, replaced) | 8cf67a61-4253-4125-910f-9e811b177c11 |
| explorer_backend_gen2_r2 | teamwork_explorer | Backend, lógica de negocio y datos/migraciones (reemplazo) | failed (DNS error, replaced) | a83857ad-11ca-4b34-a8f7-9ad889b9d039 |
| explorer_backend_gen2_r3 | teamwork_explorer | Backend, lógica de negocio y datos/migraciones (r3) | completed | 7f5fae5d-d85f-4aaf-93f1-e88d19e7c0e5 |
| explorer_frontend_gen2 | teamwork_explorer | Frontend Vue 3, UI y flujos cliente | failed (401 auth error, replaced) | 16c44bf9-4ce9-4a7a-b059-aafdbb8a3d06 |
| explorer_frontend_gen2_r2 | teamwork_explorer | Frontend Vue 3, UI y flujos cliente (r2) | completed | a8cf0a8b-764b-4e37-a99d-82caeb65159c |
| explorer_ops_sec_gen2 | teamwork_explorer | Seguridad, secretos, despliegue y docs | completed | 7c37f51c-8833-4af9-8720-dfe598424294 |
| spec_miner_flows_gen2 | teamwork_spec_miner | Inventario de requerimientos y flujos E2E | completed | 84ab8424-9624-4271-9aea-1ad9283a9428 |
| challenger_checks_gen2 | teamwork_challenger | Ejecución de checks, tests, builds y cobertura | completed | dc1d4299-ecab-47e9-9b30-716cbb56bfa7 |
| auditor_integrity_gen2 | teamwork_auditor | Auditoría forense de autenticidad y limpieza repo | completed | 2293cef7-67b8-4597-9a78-e6eb39819be3 |
| reviewer_verdict_gen2 | teamwork_reviewer | Revisión adversaria de evidencia, rúbrica y veredicto | completed | cfa04e5d-95bb-45be-bf93-801e23ed8119 |

## Succession Status
- Succession required: no
- Spawn count: 10 / 16
- Pending subagents: none
- Predecessor: ce0a39a3-306b-49df-925c-1001c2cfa102 (terminated on transient DNS error)
- Successor: not yet spawned

## Active Timers
- Heartbeat cron: cancelled (`task-25`)
- Safety timer: none (completed/cancelled)
- On succession: kill all timers before spawning successor
- On context truncation: handle timers as step 4 of the State Recovery section of your prompt says

## Artifact Index
- /home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/ORIGINAL_REQUEST.md — Solicitud original inmutable
- /home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_gen2/DISPATCH.md — Registro de asignación recibida
- /home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_gen2/PROJECT.md — Plan de inspección diagnóstica
- /home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_gen2/GATE_STATUS.md — Veredictos de gate
- /home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_gen2/INFORME_DIAGNOSTICO.md — Informe diagnóstico integral final
- /home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_gen2/handoff.md — Handoff final al Sentinel
- /home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_gen2/progress.md — Bitácora de progreso y liveness
