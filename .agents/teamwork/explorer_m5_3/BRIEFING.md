# BRIEFING — 2026-12-08T17:40:57Z

## Mission
Investigate `P0-10` (configurable corporate/RNT metadata, `/terminos` & `/privacidad` pages + signup checkbox + footer links, and unified cancellation policy across backend & frontend) on branch `docs/mej-005-pagos`, and design a complete remediation specification for `M5_auth_legal_mocks`.

## 🔒 My Identity
- Archetype: teamwork_explorer
- Roles: investigation, synthesis
- Working directory: /home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m5_3/
- Original parent: 34e6718c-050d-421c-bc0d-56c8b2a6d225
- Milestone: M5_auth_legal_mocks

## 🔒 Key Constraints
- Read-only investigation — do NOT modify any repository files
- Do NOT touch or alter branch `main`
- Write outputs only inside `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m5_3/`
- Send final summary + handoff.md path to `34e6718c-050d-421c-bc0d-56c8b2a6d225`

## Current Parent
- Conversation ID: 34e6718c-050d-421c-bc0d-56c8b2a6d225
- Updated: 2026-12-08T17:40:57Z

## Investigation State
- **Explored paths**: `ORIGINAL_REQUEST.md`, `PROJECT.md`, `INFORME_DIAGNOSTICO.md`, `review_verdict_report.md`, `.env.example`, `amazoniaviva/settings.py`, `amazoniaviva/urls.py`, `docker-compose.yml`, `.github/workflows/deploy.yml`, `autenticacion/models.py`, `autenticacion/serializers.py`, `autenticacion/views.py`, `autenticacion/operaciones_pedidos.py`, `autenticacion/compras.py`, `autenticacion/vistas_pagos.py`, `autenticacion/wompi.py`, `autenticacion/vistas_liquidacion.py`, `autenticacion/vistas_reportes.py`, `autenticacion/urls.py`, `autenticacion/tests.py`, `frontend_project/package.json`, `frontend_project/Dockerfile`, `frontend_project/src/App.vue`, `frontend_project/src/router/index.js`, `frontend_project/src/components/footer.vue`, `frontend_project/src/views/signup.vue`, `frontend_project/src/views/pago.vue`, `frontend_project/src/views/detalle-paquete.vue`, `frontend_project/src/views/detalle-producto.vue`, `frontend_project/src/views/carrito.vue`, `frontend_project/src/views/mis-reservas.vue`, `frontend_project/src/views/mis-productos.vue`, `frontend_project/src/views/checkout-viajeros.vue`, `frontend_project/src/views/estandar-paquetes.vue`, `frontend_project/src/components/perfil/GestionReservas.vue`, `frontend_project/src/components/perfil/VentasProveedor.vue`, `frontend_project/src/utils/fechaColombia.js`.
- **Key findings**:
  1. `footer.vue` has `RNT No. 12345`, `info@amazoniaviva.com`, `WhatsApp Emergencias 24/7`, and dead `#` links for T&C/Privacy. PDFs (`vistas_liquidacion.py`, `vistas_reportes.py`) do not hardcode fake RNT/NIT. Runtime `GET /api/config/legal/` + `useConfigLegal.js` avoids Vite build-time baking limits.
  2. `router/index.js:210` `publicPaths` must include `/terminos` and `/privacidad` or anonymous users get redirected to `/`. `autenticacion/tests.py:137-142` calls `POST /api/signup/turista/` without `acepta_terminos` (only signup test in `tests.py`), so enforcing `acepta_terminos` in serializers requires updating `tests.py:137` + adding negative tests.
  3. 5 conflicting cancellation copies exist across `detalle-paquete.vue:788` (24h), `carrito.vue:621` (24h), `pago.vue:907-927` (gap days 3-6 & 30), `mis-reservas.vue:163-170,568,593` (day 30 mismatch + `<3d` vs `<7d` + `>=8` cupos guard), and `GestionReservas.vue:413` (`REEMBOLSO 100%` for all). Meanwhile `cancelar_tour` allows `dias >= 0` (`tests.py:2175-2177` asserts same-day cancel works) and returns reconciliation-required message.
- **Unexplored areas**: None within `P0-10` scope; runtime Django/Vite checks remain gated on CI/host runtimes.

## Key Decisions Made
- Recommend `GET /api/config/legal/` + `useConfigLegal.js` (runtime-configurable from `.env` with `VITE_*` fallback and honest omission when RNT/NIT/phone/email are blank).
- Recommend single `0022_*` migration combining `P0-09` fields and `Usuario.terminos_aceptados_en`.
- Define gapless 4-tier cancellation policy (`>=30: 100%`, `15-29: 80%`, `7-14: 40%`, `0-6: 0%`) while preserving same-day cancellation + cupo release (`dias >= 0`) so `test_bogota_night_boundary_across_package_checkout_and_cancel` remains green.

## Artifact Index
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m5_3/DISPATCH.md` — Received dispatch log
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m5_3/BRIEFING.md` — Working memory
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m5_3/progress.md` — Liveness heartbeat
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m5_3/handoff.md` — Complete `P0-10` remediation specification
