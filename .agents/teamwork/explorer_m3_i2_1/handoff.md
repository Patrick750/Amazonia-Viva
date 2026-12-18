# Handoff Report — `explorer_m3_i2_1` (M3 Iteration 2 Investigation)

**Core Summary**: Confirmed that `test_partial_cart_preserved` (`autenticacion/tests.py:235-245`) deterministically fails (`400 != 201`) on line `243` because `procesar_compra` (`autenticacion/compras.py:128-138`) rejects the second checkout with `pendiente_igual` before evaluating `CHECKOUT_MODE='demo'` (`compras.py:167`). A full audit of all 11 test classes in `autenticacion/tests.py` confirms **no other test fails** due to `pendiente_igual`, `envio` requirements, `TIME_ZONE='America/Bogota'`, or `venta__estado_pago='Pagado'` filtering; the clean fix is to cancel the pending order via `POST /api/venta/{venta_id}/cancelar/` between the `pending` assertion and the `demo` sub-step.

---

## 1. Observation

### 1.1 Exact Collision in `test_partial_cart_preserved`
- **`autenticacion/tests.py:41-55`** (`payload`):
  ```python
  def payload(producto, **kwargs):
      data = {
          'clave_operacion': str(uuid4()),
          'total': 1,
          'items': [{'tipo': 'producto', 'id': producto.pk, 'cantidad': 1, 'precio': 1}],
          'envio': {
              'nombre': 'Turista Prueba',
              'telefono': '3001234567',
              'direccion': 'Calle 10 # 20-30',
              'apto': '',
              'ciudad': 'Leticia',
          },
      }
      data.update(kwargs)
      return data
  ```
- **`autenticacion/tests.py:58-60, 66-67`** (`SecurityTests`):
  - Decorated with `@override_settings(..., CHECKOUT_MODE='pending', ...)`.
  - `self.post_compra(data=None)` executes `self.client.post('/api/venta/procesar/', data or payload(self.producto), format='json')`.
- **`autenticacion/tests.py:235-245`** (`test_partial_cart_preserved`):
  ```python
  235:     def test_partial_cart_preserved(self):
  236:         carrito = Carrito.objects.create(usuario=self.turista, status=True)
  237:         selected = Items.objects.create(carrito=carrito, producto=self.producto, precio=1)
  238:         remaining = Items.objects.create(carrito=carrito, paquetes=self.paquete, precio=1)
  239:         self.assertEqual(self.post_compra().status_code, 201)
  240:         self.assertTrue(Items.objects.filter(pk=selected.pk).exists())
  241:         self.assertTrue(Items.objects.filter(pk=remaining.pk).exists())
  242:         with override_settings(CHECKOUT_MODE='demo'):
  243:             self.assertEqual(self.post_compra().status_code, 201)
  244:         self.assertFalse(Items.objects.filter(pk=selected.pk).exists())
  245:         self.assertTrue(Items.objects.filter(pk=remaining.pk).exists())
  ```
- **`autenticacion/compras.py:111-138, 167-196`** (`procesar_compra`):
  - `111`: `huella = hashlib.sha256(json.dumps([normalizados, novedades, envio], sort_keys=True).encode()).hexdigest()`
  - `121-127`: Checks `existente = Venta.objects.filter(usuario=user, clave_operacion=clave).first()`.
  - `128-138`:
    ```python
    128:     pendiente_igual = Venta.objects.filter(
    129:         usuario=user,
    130:         estado_pago='Pendiente',
    131:         huella_operacion=huella,
    132:         vence_en__gt=ahora,
    133:     ).first()
    134:     if pendiente_igual:
    135:         raise ValidationError({
    136:             'error': 'Ya tienes un pedido pendiente de pago para esta compra. Complétalo o cancélalo para reintentar.',
    137:             'venta_id': pendiente_igual.pk,
    138:         })
    ```
  - `167`: `demo = settings.CHECKOUT_MODE == 'demo'` (evaluated *after* the `pendiente_igual` guard).
  - `194-195`: `if demo: limpiar_carrito_por_venta(venta)` (only removes/decrements `Items` matching `venta.detalles_venta` when `demo` is `True`).
- **`autenticacion/vistas_pagos.py:64-75` & `autenticacion/urls.py:28`** (`CancelarPedidoPendienteView`):
  - Endpoint `POST /api/venta/<int:pk>/cancelar/` (`IsComprador`) acquires user and `Venta` locks and calls `liberar_pedido(venta.pk)`.
  - `liberar_pedido` (`autenticacion/compras.py:199-217`) restores `Productos.stock`, deletes `ReservaFecha`, marks `Detalles_Venta.estado = 'Cancelado'`, and sets `Venta.estado = 'Cancelado', Venta.estado_pago = 'Fallido'`, without modifying `Carrito` or `Items`.

### 1.2 Full Audit of All 11 Test Classes in `autenticacion/tests.py` (Lines 1–2221)

| Test Class | Lines | `pendiente_igual` | `envio` Requirement | `TIME_ZONE='America/Bogota'` | `Pagado` Filtering | Verdict |
|---|---|---|---|---|---|---|
| `SecurityTests` | 58–539 | **FAIL** at `235-245` (`test_partial_cart_preserved`). See §1.1. Note on `258-263` (`test_tour_fee_and_pending_capacity`): line `262` expects `400` on duplicate `self.tour_payload(cantidad=2)` — now triggered by `pendiente_igual` (`128-138`) before `calcular_cupos_disponibles` (`157`), still returns `400` and `ReservaFecha.count()==1`. All other tests (`224-233`, `288-292`, `477-510`, etc.) avoid collision (same `clave_operacion` hits `existente`, `Fallido` excluded, or expired `vence_en` auto-released). | `payload()` (`46-52`) supplies valid `envio`. `test_product_purchase_requires_valid_shipping_and_persists_envio` (`394-457`) tests missing/invalid/valid `envio`. `test_tour_only_purchase_does_not_require_shipping` (`459-469`) pops `envio`. | `265-276` use `timezone.localdate()` matching `compras.py:26,30` & `models.py:363`. | `paid_detail()` (`69-71`) & `394-457` set `estado_pago='Pagado'`; `171-180` & `294-301` assert `_calcular_saldos == 0` for `Pendiente`/`Simulado`. | **1 FAIL** (`235-245`), rest PASS |
| `ConcurrencyTests` | 541–629 | `567-575` & `587-593` use two buyers (`turista`, `otro`); `578-584` reuses identical `clave_operacion` so thread 2 hits `existente` (`121-127`), not `pendiente_igual`. | `payload(self.producto)` includes valid `envio`; `590` is tour-only. | `590` uses `timezone.localdate()`. | `597` creates `estado_pago='Pagado'`. | **PASS** |
| `WompiTests` | 631–971 | `setUp` (`641`) creates `self.venta` (`Pendiente`). `826-831` fails at `verificar_configuracion()` (`views.py:1639`) before `procesar_compra`. `878-916` sends `mix_payload` (different `huella`). `918-960` cancels & voids `self.venta` (`Reembolsado`) before line `935` posts `payload(self.producto)` again. | `payload(self.producto)` includes valid `envio`. | `962-970` verifies `expiration-time` ends with `Z` and not `-05:00` under Bogota TZ. | `755-765`, `918-960` check `_calcular_saldos == 0` after `VOIDED`/`Reembolsado`. | **PASS** |
| `EstandarPaquetesTests` | 973–1175 | N/A (no checkout) | N/A | `vigente_hasta='2027-12-31'`. | N/A | **PASS** |
| `SeedActividadesTests` | 1178–1211 | N/A | N/A | N/A | N/A | **PASS** |
| `RecorridosGpsTests` | 1214–1469 | N/A (direct `Venta.objects.create`) | N/A | `1429-1443` & `1465-1468` explicitly test `03:00 UTC == 22:00 COT` via `fecha_de_hoy()` (`America/Bogota`). | `reserva()` (`1250`) sets `estado_pago='Pagado'`; `1406` tests `estado_venta='Pendiente'` still returns `403` (`vistas_recorridos.py:108-109` checks both). | **PASS** |
| `GrupoRecorridoTests` | 1472–1567 | N/A | N/A | Uses `fecha_de_hoy()` (`America/Bogota`). (Minor pre-existing timing note: `1525` patches `+ 6 min` on `vistas_recorridos.timezone.now`, safe except in the 6-min window before midnight COT.) | `reservar()` (`1491`) sets `estado='Completado', estado_pago='Pagado'`. | **PASS** |
| `ImagenesPerfilTests` | 1569–1660 | N/A | N/A | N/A | N/A | **PASS** |
| `DataIntegrityAndReportsTests` | 1662–1875 | N/A | N/A | `1846-1847` use `timezone.localtime`/`localdate` matching `TIME_ZONE='America/Bogota'` ORM `__year`/`__month`/`__date` lookups in `vistas_reportes.py:198-216`. | `1670, 1784, 1794, 1837` all set `estado_pago='Pagado'`. | **PASS** |
| `OperationalPaymentFilterTests` | 1878–2116 | N/A (direct `Venta.objects.create`) | `1896-1899` set `envio_*`. | `1887` uses `fecha_de_hoy()`; `1978` & `2053` use `timezone.localtime()`. | Explicitly validates `Pagado` vs `Pendiente`/`Fallido`/`Simulado`/`Reembolsado`/legacy across `DashboardKPIsView`, `MisReservasView`, `MisProductosTuristaView`, `GestionLogistica*`, `Exportar*`, `ExperienciasDashboardView`, `MisExperienciasTuristaView`, `DetalleFeedbackView`, `Recorridos*`, and catalog counters (`CatalogoTours`, `CatalogoProductos`, `SerializerDetalleTour`, `SerializerDetalleProducto`). | **PASS** |
| `TimezoneBogotaTests` | 2118–2219 | `2160` (`fijo.pk`, marked `Pagado`) vs `2177` (fails at `fecha_item`) vs `2181` (`self.paquete.pk`): distinct items and `2160` is `Pagado`, so no `pendiente_igual` collision. | Tour-only checkouts (`2160`, `2177`, `2181`): `has_productos=False`, `envio` not required. | Directly verifies `TIME_ZONE=='America/Bogota'`, `2026-10-29 03:00 UTC == 2026-10-28 COT` across `PaqueteTuristico.save`, `CatalogoTours`, `procesar_compra`, `cancelar_tour`, and `2026-11-01 02:00 UTC == 2026-10-31 COT` across `MisReservasView`, `GestionLogisticaProveedorAPIView`, and `DashboardKPIsView`. | `2165, 2191` set `estado_pago='Pagado'`. | **PASS** |

---

## 2. Logic Chain

1. In `test_partial_cart_preserved` (`tests.py:239`), `self.post_compra()` creates a `Pendiente` `Venta` (`V1`) for `self.turista` with `huella_operacion = H` and `vence_en > ahora`, preserving `selected` and `remaining` in `Carrito`.
2. On line `243`, `self.post_compra()` generates a **new** `clave_operacion` (`uuid4()`) with the **exact same** `(items, novedades, envio)` payload (`huella = H`) for the **same** `self.turista` while `V1` is still `Pendiente` and unexpired.
3. Because `procesar_compra` evaluates `pendiente_igual` (`compras.py:128-138`) *before* `demo = settings.CHECKOUT_MODE == 'demo'` (`compras.py:167`), `V1` matches `pendiente_igual` and raises `ValidationError` (HTTP `400`), failing `assertEqual(..., 201)` at `tests.py:243`.
4. Across all other 10 test classes and remaining methods in `SecurityTests`, every multi-checkout sequence either uses a distinct user, reuses the same `clave_operacion` (hitting `existente` at `121-127`), changes the item set (`huella` differs), or transitions the first order out of `Pendiente` (`Fallido`/`Pagado`/`Reembolsado`) before the second checkout. All `Pagado` filters, `envio` validations, and `America/Bogota` timezone boundaries align with their views/serializers.
5. Therefore, the root cause is isolated solely to `test_partial_cart_preserved` (`tests.py:235-245`), and the fix must not weaken `pendiente_igual` in `compras.py`. Cancelling `V1` via `POST /api/venta/{venta_id}/cancelar/` before the `demo` sub-step transitions `V1` to `estado_pago='Fallido'` and restores `stock`, leaving both `selected` and `remaining` in `self.turista`'s cart so `demo` mode can authentically run `limpiar_carrito_por_venta` on the same buyer and cart.

---

## 3. Caveats

1. **Host Sandbox Lacks Django**: Static analysis and full code-path trace were completed across `autenticacion/tests.py` and all referenced backend modules, while live `python manage.py test autenticacion --noinput` execution still requires CI/Docker with Django + PostgreSQL installed.
2. **Observation on `test_tour_fee_and_pending_capacity` (`tests.py:258-263`)**: Line `262` currently receives `400` from `pendiente_igual` (`compras.py:128-138`) before reaching `calcular_cupos_disponibles` (`compras.py:157`). The test still passes (`400` and `ReservaFecha.count() == 1`), and multi-user tour capacity enforcement (`calcular_cupos_disponibles`) is already covered by `ConcurrencyTests.test_two_reservations_cannot_exceed_capacity` (`tests.py:587-593`).

---

## 4. Conclusion

Only `test_partial_cart_preserved` (`autenticacion/tests.py:235-245`) collides with M3's `pendiente_igual` guard; all other tests in `autenticacion/tests.py` are compatible with `pendiente_igual`, `envio`, `TIME_ZONE='America/Bogota'`, and `Pagado` filtering.

### Exact, Clean Fix Strategy for `autenticacion/tests.py:235-245`

**Before (`autenticacion/tests.py:235-245`)**:
```python
    def test_partial_cart_preserved(self):
        carrito = Carrito.objects.create(usuario=self.turista, status=True)
        selected = Items.objects.create(carrito=carrito, producto=self.producto, precio=1)
        remaining = Items.objects.create(carrito=carrito, paquetes=self.paquete, precio=1)
        self.assertEqual(self.post_compra().status_code, 201)
        self.assertTrue(Items.objects.filter(pk=selected.pk).exists())
        self.assertTrue(Items.objects.filter(pk=remaining.pk).exists())
        with override_settings(CHECKOUT_MODE='demo'):
            self.assertEqual(self.post_compra().status_code, 201)
        self.assertFalse(Items.objects.filter(pk=selected.pk).exists())
        self.assertTrue(Items.objects.filter(pk=remaining.pk).exists())
```

**After (recommended)**:
```python
    def test_partial_cart_preserved(self):
        carrito = Carrito.objects.create(usuario=self.turista, status=True)
        selected = Items.objects.create(carrito=carrito, producto=self.producto, precio=1)
        remaining = Items.objects.create(carrito=carrito, paquetes=self.paquete, precio=1)
        pending_resp = self.post_compra()
        self.assertEqual(pending_resp.status_code, 201)
        self.assertTrue(Items.objects.filter(pk=selected.pk).exists())
        self.assertTrue(Items.objects.filter(pk=remaining.pk).exists())
        self.assertEqual(self.client.post(f"/api/venta/{pending_resp.data['venta_id']}/cancelar/").status_code, 200)
        self.assertTrue(Items.objects.filter(pk=selected.pk).exists())
        self.assertTrue(Items.objects.filter(pk=remaining.pk).exists())
        with override_settings(CHECKOUT_MODE='demo'):
            self.assertEqual(self.post_compra().status_code, 201)
        self.assertFalse(Items.objects.filter(pk=selected.pk).exists())
        self.assertTrue(Items.objects.filter(pk=remaining.pk).exists())
```

**Why this is the cleanest non-cheating fix**:
- Keeps `pendiente_igual` (`compras.py:128-138`) completely intact across all `CHECKOUT_MODE` values.
- Tests the exact same buyer (`self.turista`) and exact same `Carrito` through:
  1. `pending` checkout (`201`) → both `selected` and `remaining` preserved;
  2. Explicit pending-order cancellation (`POST /api/venta/{venta_id}/cancelar/` → `200`, `estado_pago='Fallido'`, stock restored to `3`) → both `selected` and `remaining` still preserved;
  3. `demo` checkout (`201`) → `limpiar_carrito_por_venta` deletes only `selected` and preserves `remaining`.

---

## 5. Verification Method

1. After applying the edit to `autenticacion/tests.py:235-245`, inspect `git diff -- autenticacion/tests.py` to confirm only `test_partial_cart_preserved` was modified and `autenticacion/compras.py` was not weakened.
2. Run in a Django + PostgreSQL environment:
   ```bash
   python3 scripts/versionamiento.py check
   python3 -m unittest discover -s tests -v
   python3 manage.py check
   python3 manage.py makemigrations --check --dry-run
   python3 manage.py test autenticacion --noinput
   git rev-parse main  # must equal 8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7
   ```
3. **Invalidation conditions**:
   - `test_partial_cart_preserved` or any other test in `autenticacion` fails.
   - `git rev-parse main` differs from `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`.
