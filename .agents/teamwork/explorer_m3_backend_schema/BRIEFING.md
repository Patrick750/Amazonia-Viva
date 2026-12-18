# BRIEFING — 2026-12-01T17:22:00Z

## Mission
Investigate and design the exact implementation strategy for M3 Focus 1: `Venta` shipping address persistence + Migration `0021` (`P0-01`) and backend cart preservation & Wompi retry/confirm (`P0-02`), plus tests.

## 🔒 My Identity
- Archetype: `teamwork_explorer`
- Roles: `explorer_m3_backend_schema`
- Working directory: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m3_backend_schema/`
- Original parent: `21bf12be-0ab1-413a-9894-5cc4215bee35`
- Milestone: `M3_checkout_wompi_tz`

## 🔒 Key Constraints
- Read-only investigation — do NOT modify any project source files.
- Do NOT touch `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`).
- Write `progress.md`, `BRIEFING.md`, `DISPATCH.md`, and `handoff.md` inside `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m3_backend_schema/`.

## Current Parent
- Conversation ID: `21bf12be-0ab1-413a-9894-5cc4215bee35`
- Updated: `2026-12-01T17:22:00Z`

## Investigation State
- **Explored paths**:
  - `.agents/teamwork/ORIGINAL_REQUEST.md`
  - `.agents/teamwork/orchestrator_remediation_gen3/PROJECT.md`
  - `.agents/teamwork/orchestrator_gen2/INFORME_DIAGNOSTICO.md`
  - `autenticacion/models.py`, `migrations/0015_*.py`, `migrations/0020_*.py`, `schemas.py`, `compras.py`, `wompi.py`, `vistas_pagos.py`, `views.py`, `vistas_reportes.py`, `operaciones_pedidos.py`, `management/commands/expirar_pedidos.py`, `tests.py`, `amazoniaviva/settings.py`
  - `frontend_project/src/views/pago.vue`, `frontend_project/src/views/mis-productos.vue`, `frontend_project/src/components/perfil/VentasProveedor.vue`, `frontend_project/src/composables/useCarrito.js`
- **Key findings**:
  - `Venta` lacks shipping fields (`envio_nombre`, `envio_telefono`, `envio_direccion`, `envio_apto`, `envio_ciudad`); `CompraSerializer` and `procesar_compra` discard `envio`; `GestionLogisticaProveedorAPIView`, `ExportarDespachoProveedorAPIView`, `ExportarVentasGlobalesMensualAPIView`, and `MisProductosTuristaView` do not expose shipping fields.
  - `procesar_compra` deletes `Items` immediately at `compras.py:110-111` even when `estado_pago == 'Pendiente'`; `wompi.py:148-155` does not clear `Items` on `APPROVED`; `procesar_compra` does not release expired `Pendiente` orders of the user nor guard against duplicate active `Pendiente` orders or `Fallido` `clave_operacion` retries.
  - Two existing tests in `autenticacion/tests.py` (`test_unexpected_failure_rolls_back_and_hides_details` at line 205 patching `Items.objects.filter`, and `test_partial_cart_preserved` at line 224 asserting immediate cart deletion in `pending` mode) plus `payload()` helper (line 41 without `envio`) require coordinated updates.
- **Unexplored areas**: None within M3 Focus 1 scope (frontend fixes belong to M3 Focus 2 / M4).

## Key Decisions Made
- Use `CharField(..., blank=True, default='')` for the 5 `Venta` shipping fields in migration `0021_venta_envio_campos.py` so existing rows and tour-only rows migrate cleanly without null/empty ambiguity.
- Include normalized `envio` in `huella_operacion` in `compras.py` and validate shipping fields whenever `items` contain any `producto`.
- Preserve `Items` while `estado_pago == 'Pendiente'`; introduce `limpiar_carrito_por_venta(venta)` called immediately in `compras.py` only when `demo` (`Simulado`), and in `wompi.py` inside `transaction.atomic()` when `APPROVED` confirms within `vence_en`.
- In `procesar_compra`, first liberate expired (`vence_en <= now`) `Pendiente` orders of `user`, reject `Fallido` `clave_operacion` retries with `400`, and reject duplicate active `Pendiente` orders with the same `huella_operacion` and a different `clave_operacion` with `400` + `venta_id` (preserving `test_tour_fee_and_pending_capacity` while preventing duplicates).

## Artifact Index
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m3_backend_schema/DISPATCH.md` — Dispatch log
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m3_backend_schema/BRIEFING.md` — Situational awareness
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m3_backend_schema/progress.md` — Liveness heartbeat
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m3_backend_schema/handoff.md` — Final 5-component analysis & design report
