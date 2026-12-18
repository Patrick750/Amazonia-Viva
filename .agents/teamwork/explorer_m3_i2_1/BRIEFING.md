# BRIEFING — 2026-12-04T23:37:00Z

## Mission
Investigate the M3 Iteration 1 Gate FAIL (`test_partial_cart_preserved` collision with `pendiente_igual`), audit all tests in `autenticacion/tests.py` for collisions with `pendiente_igual`, `envio` requirements, `TIME_ZONE='America/Bogota'`, and `Pagado` filtering, and propose an exact, clean fix strategy.

## 🔒 My Identity
- Archetype: `teamwork_explorer`
- Roles: investigation, synthesis
- Working directory: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m3_i2_1/`
- Original parent: `65858150-bd1e-4e85-9765-4f878f0d54b9`
- Milestone: `M3_checkout_wompi_tz` (Iteration 2)

## 🔒 Key Constraints
- Read-only investigation — do NOT modify any source code files.
- Write only metadata files in `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m3_i2_1/`.
- Never touch or alter `main` branch.

## Current Parent
- Conversation ID: `65858150-bd1e-4e85-9765-4f878f0d54b9`
- Updated: 2026-12-04T23:37:00Z

## Investigation State
- **Explored paths**: `ORIGINAL_REQUEST.md`, `PROJECT.md`, `reviewer_m3_1/handoff.md`, `autenticacion/compras.py`, `autenticacion/tests.py` (all 2221 lines), `autenticacion/wompi.py`, `autenticacion/vistas_pagos.py`, `autenticacion/vistas_recorridos.py`, `autenticacion/vistas_reportes.py`, `autenticacion/vistas_experiencias.py`, `autenticacion/vistas_liquidacion.py`, `autenticacion/operaciones_pedidos.py`, `autenticacion/views.py`, `autenticacion/serializers.py`, `autenticacion/models.py`, `autenticacion/urls.py`, `amazoniaviva/settings.py`.
- **Key findings**:
  - Confirmed `test_partial_cart_preserved` (`tests.py:235-245`) deterministically fails (`400 != 201`) on line 243 due to `pendiente_igual` (`compras.py:128-138`) matching the active `Pendiente` order from line 239.
  - Audited all 11 test classes in `autenticacion/tests.py`: NO other test fails from `pendiente_igual`, `envio`, `TIME_ZONE='America/Bogota'`, or `Pagado` filtering. Noted 2 non-failing observations (`test_tour_fee_and_pending_capacity:262` and `test_una_posicion_antigua_deja_de_mostrarse:1525`).
  - Recommended clean fix: capture `resp_pending = self.post_compra()`, assert cart preserved, cancel the pending order via `POST /api/venta/{venta_id}/cancelar/` (preserving cart & restoring stock), then execute `with override_settings(CHECKOUT_MODE='demo'): self.post_compra()` and assert `selected` deleted and `remaining` preserved.
- **Unexplored areas**: Live Django runtime execution (Django not installed in host sandbox).

## Key Decisions Made
- Recommend cancelling the pending order via `POST /api/venta/{venta_id}/cancelar/` before the `demo` sub-step rather than changing user/quantity, because it keeps the test black-box, exercises real cancellation + cart preservation, and verifies the exact same user's cart transitions from `pending` preservation to `demo` partial cleanup.

## Artifact Index
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m3_i2_1/DISPATCH.md` — Dispatch log
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m3_i2_1/progress.md` — Liveness heartbeat
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m3_i2_1/handoff.md` — Final 5-component report
