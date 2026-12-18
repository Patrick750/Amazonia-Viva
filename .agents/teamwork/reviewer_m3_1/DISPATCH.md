## 2026-12-04T23:25:52Z
sender=21bf12be-0ab1-413a-9894-5cc4215bee35
You are `reviewer_m3_1` (`teamwork_reviewer`).
Your working directory is: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/reviewer_m3_1/`
Write your `progress.md` and final `handoff.md` inside your working directory.

TASK (M3 Review Focus 1 — Schema `0021`, Checkout/Cart, Wompi Lifecycle & Tests):
Independently review and adversarially challenge:
1. `autenticacion/models.py` (`Venta` `envio_*` fields, `PaqueteTuristico.save` `localdate()`) <-> `autenticacion/migrations/0021_venta_envio_campos.py` (dependency `0020_detalles_venta_fk_constraints_indices`, exact field parity).
2. `autenticacion/schemas.py` (`EnvioCompraSerializer`, `CompraSerializer`).
3. `autenticacion/compras.py` (`normalizar_envio`, `huella` including `envio`, auto-release of expired `Pendiente` orders, `Fallido` retry rejection, duplicate active `Pendiente` order rejection with `venta_id`, `limpiar_carrito_por_venta` called only in `demo`, lock ordering vs `liberar_pedido`).
4. `autenticacion/wompi.py` (`checkout_url` UTC `Z` conversion under `America/Bogota`, `APPROVED` `limpiar_carrito_por_venta` + deterministic `order_by('pk')`, `VOIDED` stock restoration ONLY when `detalle.estado == 'Pendiente de Empaque'`, `'Reembolsado'` for products vs `'Reembolso'` for packages, `ReservaFecha` deletion, idempotency).
5. `autenticacion/vistas_pagos.py` & `autenticacion/urls.py` (`PedidoPendienteActivoView` `GET /api/venta/pendiente/`), `amazoniaviva/settings.py` (`TIME_ZONE = 'America/Bogota'`), `autenticacion/management/commands/expirar_pedidos.py`.
6. `autenticacion/tests.py` (updated `payload()`, `test_unexpected_failure_rolls_back_and_hides_details`, `test_partial_cart_preserved`, and new `P0-01`/`P0-02`/`P0-04`/`P0-05` tests).
7. Run `ast.parse`, `python3 scripts/versionamiento.py check`, `python3 -m unittest discover -s tests -v`, `git rev-parse main`, and check if `django` is present.
