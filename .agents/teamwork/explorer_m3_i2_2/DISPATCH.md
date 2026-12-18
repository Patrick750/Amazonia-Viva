# DISPATCH — explorer_m3_i2_2
Assigned by: `orchestrator_remediation_gen4` (`65858150-bd1e-4e85-9765-4f878f0d54b9`)
Milestone: `M3_checkout_wompi_tz` (Iteration 2, Step a)
Focus: `autenticacion/schemas.py:16`, `autenticacion/compras.py:115-165`, `autenticacion/wompi.py`, `autenticacion/vistas_pagos.py`

## 2026-12-04T23:32:31Z
Investigate the minor findings in `reviewer_m3_1/handoff.md` and verify M3 checkout/Wompi backend edge cases:
1. Check `autenticacion/schemas.py` (`EnvioCompraSerializer`, `CompraSerializer`) — specifically `apto` `allow_null=True` parity with `normalizar_envio` and any other schema fields used in M3.
2. Check `autenticacion/compras.py` (`vencidas` query at lines 114-121, `.order_by('pk')`, lock ordering across `liberar_pedido` and item locking). Assess whether adding `.order_by('pk')` (and/or any safe adjustment) is clean and regression-free.
3. Check `autenticacion/wompi.py`, `autenticacion/vistas_pagos.py`, `autenticacion/urls.py`, `autenticacion/models.py`, `autenticacion/migrations/0021_venta_envio_campos.py`, and `autenticacion/management/commands/expirar_pedidos.py` to confirm zero remaining defects for `P0-01`, `P0-02`, `P0-04`, `P0-05`.
