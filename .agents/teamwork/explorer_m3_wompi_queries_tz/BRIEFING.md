# BRIEFING — 2026-12-01T17:26:00Z

## Mission
Investigate and design the exact implementation strategy for P0-03 (`Pagado` query filters), P0-04 (Wompi `VOIDED` stock restoration & detail statuses), P0-05 (`America/Bogota` timezone unification), and corresponding tests in `autenticacion/tests.py`.

## 🔒 My Identity
- Archetype: explorer (`teamwork_explorer`)
- Roles: investigation, synthesis
- Working directory: /home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m3_wompi_queries_tz/
- Original parent: 21bf12be-0ab1-413a-9894-5cc4215bee35
- Milestone: M3_checkout_wompi_tz (Focus 2)

## 🔒 Key Constraints
- Read-only investigation — do NOT modify any project source files
- Do NOT touch `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`)
- Write only to `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m3_wompi_queries_tz/`
- Deliver comprehensive file-and-line-referenced `handoff.md` and notify `21bf12be-0ab1-413a-9894-5cc4215bee35`

## Current Parent
- Conversation ID: 21bf12be-0ab1-413a-9894-5cc4215bee35
- Updated: 2026-12-01T17:26:00Z

## Investigation State
- **Explored paths**:
  - `amazoniaviva/settings.py`
  - `autenticacion/models.py`, `compras.py`, `wompi.py`, `operaciones_pedidos.py`, `retiros.py`, `throttles.py`
  - `autenticacion/views.py`, `vistas_reportes.py`, `vistas_experiencias.py`, `vistas_recorridos.py`, `vistas_liquidacion.py`, `vistas_pagos.py`, `views_productos.py`
  - `autenticacion/serializers.py`, `serializers_productos.py`, `schemas.py`, `urls.py`, `tests.py`
  - `autenticacion/management/commands/expirar_pedidos.py`, `auditar_operaciones.py`, `seed_ventas.py`
  - `frontend_project/src/views/pago.vue`, `mis-reservas.vue`, `mis-productos.vue`, `components/perfil/GestionReservas.vue`, `VentasProveedor.vue`
  - `documentacion/seguridad-implementada.md`, `INFORME_DIAGNOSTICO.md`, `backend_data_report.md`
- **Key findings**:
  - `P0-03`: `Venta.estado_pago` choices are `Pendiente`, `Pagado`, `Simulado`, `Fallido`, `Reembolsado`, `Revision` (no `Expirado`; expired orders become `Fallido` + `Cancelado`). `demo` mode (`compras.py:98`) and Wompi sandbox (`wompi.py:149`) set `'Simulado'`, NOT `'Pagado'`. Operational views, KPIs, reports, experiencias, recorridos, and catalog counters leak `Pendiente`/`Fallido` (and legacy `Confirmado` + `Pendiente` rows).
  - `P0-04`: `wompi.py:164-169` handles `VOIDED` on `Pagado`/`Simulado` by deleting `ReservaFecha` and updating all details to `'Reembolsado'`, without restoring `Productos.stock` and using wrong state for packages (`'Reembolso'` per `models.py:508`). Must guard against double-restoration for already `'Cancelado'`/`'Rechazado'`/`'Entregado'`/`'Reembolsado'` items and lock `Detalles_Venta`/`Productos`/`PaqueteTuristico` in deterministic order matching `compras.py`/`operaciones_pedidos.py`.
  - `P0-05`: `settings.py:243` has `TIME_ZONE = 'UTC'`. Multiple callers use `timezone.now().date()`, `date.today()`, `.fecha.date()`, or `timezone.now().strftime()` which remain UTC even after `TIME_ZONE='America/Bogota'`; also `wompi.py:43` (`replace('+00:00', 'Z')`) breaks if `vence_en` comes back from Postgres with `-05:00` offset unless converted via `.astimezone(dt_timezone.utc)`.
- **Unexplored areas**: None within M3 Focus 2 scope.

## Key Decisions Made
- Recommend strict `venta__estado_pago='Pagado'` for KPIs, reports, manifests, and liquidations, and document explicit handling of `'Reembolsado'` (visible in `Anulados` tabs) and `'Simulado'` (Sandbox E2E vs production isolation).
- Recommend restoring `Productos.stock` on `VOIDED` only when `det.estado == 'Pendiente de Empaque'` (not shipped/delivered/already cancelled), setting `'Reembolso'` for packages and `'Reembolsado'` for products.

## Artifact Index
- `.agents/teamwork/explorer_m3_wompi_queries_tz/DISPATCH.md` — dispatch log
- `.agents/teamwork/explorer_m3_wompi_queries_tz/progress.md` — liveness heartbeat
- `.agents/teamwork/explorer_m3_wompi_queries_tz/BRIEFING.md` — situational memory
- `.agents/teamwork/explorer_m3_wompi_queries_tz/handoff.md` — final report
