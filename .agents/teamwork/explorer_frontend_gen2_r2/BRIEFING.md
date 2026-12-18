# BRIEFING — 2026-11-20T20:41:00Z

## Mission
Inspección diagnóstica integral (solo lectura) de `frontend_project/` para dictaminar preparación para lanzamiento público con clientes reales.

## 🔒 My Identity
- Archetype: explorer_frontend_gen2_r2 (teamwork_explorer)
- Roles: Investigation, Synthesis
- Working directory: /home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_frontend_gen2_r2/
- Original parent: 509db7a7-5519-4301-9675-9a63372e476d
- Milestone: Frontend & User Flows Audit

## 🔒 Key Constraints
- SOLO DIAGNÓSTICO. NO modificar, crear ni eliminar archivos fuera de `.agents/teamwork/explorer_frontend_gen2_r2/`.
- Escribir y ampliar `frontend_flows_report.md` de forma incremental tras cada grupo de archivos revisado.
- Actualizar `progress.md` en cada paso con `Last visited: <timestamp>`.
- No intentar correr `npm` (verificado por `challenger_checks_gen2` que no hay `node`/`npm` local).

## Current Parent
- Conversation ID: 509db7a7-5519-4301-9675-9a63372e476d
- Updated: 2026-11-20T20:41:00Z

## Investigation State
- **Explored paths**: 100% de `frontend_project/` (config/Docker/Nginx/PWA, router/axios/layout, todas las vistas y componentes de cliente, agencia, proveedor, guía y perfiles, todos los composables incluyendo `recorridos/*`) + contraste de contratos en `amazoniaviva/settings.py`, `amazoniaviva/urls.py` y `autenticacion/{urls,views,serializers,serializers_productos,schemas,compras,operaciones_pedidos,vistas_pagos,vistas_liquidacion,vistas_experiencias,views_productos}.py`.
- **Key findings**: Veredicto NO-GO para lanzamiento público por bloqueadores críticos: dirección de envío descartada en `pago.vue`↔`CompraSerializer`, borrado prematuro de carrito + modal de éxito erróneo para pagos fallidos Wompi, KPIs demo hardcodeados en `dashboard.vue`, enlaces legales muertos/RNT placeholder en `footer.vue`, contradicción de políticas de cancelación, falta de recuperación de contraseña/T&C en auth y aislamiento de carrito roto (`email` no guardado en `localStorage`), corrupción 100x en retiros (`liquidacion.vue:120`), perfil público de agencias roto (`VistaPerfilPublico.vue:62-63` vs `CatalogoTours`), y race condition en `refresh_token` (`axios.js` vs `ROTATE_REFRESH_TOKENS=True`).
- **Unexplored areas**: Ejecución en runtime/navegador (no hay `node`/`npm` en el entorno local) y pruebas E2E con Wompi Sandbox.

## Key Decisions Made
- Estructurar inspección en 5 lotes con persistencia incremental tras cada lote.
- Emitir dictamen **NO APTO (NO-GO)** para lanzamiento público hasta corregir los bloqueadores críticos documentados en `frontend_flows_report.md`.

## Artifact Index
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_frontend_gen2_r2/progress.md` — Liveness heartbeat y avance por lotes
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_frontend_gen2_r2/frontend_flows_report.md` — Informe técnico detallado incremental
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_frontend_gen2_r2/handoff.md` — Reporte final 5-componentes
