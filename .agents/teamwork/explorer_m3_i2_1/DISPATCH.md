## 2026-12-04T23:32:30Z

From `65858150-bd1e-4e85-9765-4f878f0d54b9`:
Investigate the M3 Iteration 1 Gate FAIL reported by `reviewer_m3_1`:
1. Read `autenticacion/tests.py` around `test_partial_cart_preserved` (lines 1-60 and 200-560, plus lines 830-980 and 2110-2230) and `autenticacion/compras.py` (`procesar_compra`, `liberar_pedido`, `limpiar_carrito_por_venta`).
2. Verify why `test_partial_cart_preserved` collides with `pendiente_igual` (`compras.py:128-138`) on the `demo` sub-step.
3. Audit ALL other tests in `autenticacion/tests.py` (especially `SecurityTests`, `ConcurrencyTests`, `WompiTests`, `OperationalPaymentFilterTests`, `TimezoneBogotaTests`) to check if ANY other test has a similar collision with `pendiente_igual`, `envio` requirement, `TIME_ZONE='America/Bogota'`, or `Pagado` filtering!
4. Recommend the exact, clean, non-cheating fix strategy for `autenticacion/tests.py` so `test_partial_cart_preserved` tests both `pending` (cart preserved) and `demo` (only purchased item removed, `remaining` preserved) authentically.
