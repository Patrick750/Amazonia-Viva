# BRIEFING — 2026-12-01T17:22:00Z

## Mission
Investigate and design the frontend implementation strategy for `M3_checkout_wompi_tz` (`P0-01` shipping address in `pago.vue`, `P0-02` Wompi lifecycle & failure handling, `P0-05` frontend date/timezone assumptions around checkout/Wompi) and check alignment with backend `POST /api/venta/procesar/` and Wompi return/polling endpoints.

## 🔒 My Identity
- Archetype: teamwork_explorer
- Roles: explorer, synthesizer
- Working directory: /home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m3_frontend_pago/
- Original parent: 21bf12be-0ab1-413a-9894-5cc4215bee35
- Milestone: M3_checkout_wompi_tz (Focus 3: pago.vue & Frontend Checkout / Wompi / Shipping / TZ)

## 🔒 Key Constraints
- Read-only investigation — do NOT implement or modify any project source files
- Do NOT touch `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`)
- Write only inside `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m3_frontend_pago/`

## Current Parent
- Conversation ID: 21bf12be-0ab1-413a-9894-5cc4215bee35
- Updated: 2026-12-01T17:22:00Z

## Investigation State
- **Explored paths**:
  - Frontend: `frontend_project/src/views/pago.vue`, `carrito.vue`, `checkout-viajeros.vue`, `mis-reservas.vue`, `mis-productos.vue`, `detalle-paquete.vue`, `detalle-producto.vue`, `login.vue`, `signup.vue`; `composables/useCarrito.js`, `useCatalogo.js`, `recorridos/almacenOffline.js`; `components/header.vue`, `components/perfil/VentasProveedor.vue`, `components/perfil/GestionReservas.vue`; `router/index.js`, `api/axios.js`, `App.vue`, `package.json`.
  - Backend: `autenticacion/compras.py`, `wompi.py`, `schemas.py`, `vistas_pagos.py`, `views.py`, `models.py`, `operaciones_pedidos.py`, `serializers.py`, `vistas_reportes.py`, `tests.py`, `management/commands/expirar_pedidos.py`, `amazoniaviva/settings.py`, `documentacion/seguridad-implementada.md`.
- **Key findings**:
  - `P0-01`: `pago.vue:33-56,101-109,293-359` collects & validates `envio` (`nombre, telefono, direccion, apto, ciudad`) in UI + `sessionStorage` when `requiereEnvio` is true, but `finalizarProcesoDePago()` (`164-175`) drops `envio` from `POST api/venta/procesar/` AND `huellaPedido` (`88-90`) excludes `envio` (causing idempotency collisions if backend includes `envio` in `huella`).
  - `P0-02`: `pago.vue:179-191` wipes `itemsCarrito` + `sessionStorage` immediately on `POST api/venta/procesar/` even when `estado_pago === 'Pendiente'`; `consultarPedido()` (`72-73`) always opens green `mostrarModalExito` (`597-624`) even on `Fallido`/`Reembolsado`/`Revision`/`Pendiente`; `errorPago` (`364`) is hidden behind `z-[100]` modal; 3 unsafe `JSON.parse()` calls (`46,93,166`); missing double-click guards on terms modal submit (`587`), `consultarPedido`, `cancelarPedidoPendiente`; retrying after `Fallido` requires clearing `checkout_operacion` so a fresh `clave_operacion` UUID is generated; bounded polling needed on Wompi redirect return (`?venta_id=...`) because webhook arrival can lag redirect.
  - `P0-05`: `carrito.vue:21-25,76-85`, `detalle-paquete.vue:38`, `mis-reservas.vue:29,92-98`, `mis-productos.vue:207-213` use UTC (`toISOString().split('T')[0]`) or browser-local timezone instead of `America/Bogota` (`hoyEnColombia()` in `almacenOffline.js:14`).
- **Unexplored areas**: Runtime build/tests (node/npm/django not installed in host sandbox, verified via `INFORME_DIAGNOSTICO.md`).

## Key Decisions Made
- Designed complete `pago.vue` state machine (`idle -> submitting -> pending/polling -> confirmed(Pagado|Simulado) | failed(Fallido) | review(Revision) | refunded(Reembolsado)`) preserving local cart & forms until `Pagado`/`Simulado` and rotating `clave_operacion` on `Fallido`/cancellation.
- Standardized frontend Colombia date utility (`America/Bogota`) reusing `toLocaleDateString('en-CA', { timeZone: 'America/Bogota' })` + UTC calendar arithmetic.

## Artifact Index
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m3_frontend_pago/DISPATCH.md` — Dispatch log
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m3_frontend_pago/progress.md` — Liveness heartbeat
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m3_frontend_pago/handoff.md` — Final 5-component handoff report
