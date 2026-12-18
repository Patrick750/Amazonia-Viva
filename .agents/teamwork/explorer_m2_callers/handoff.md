# Handoff Report: `explorer_m2_callers` — `M2_data_detalles_venta` (`P0-08`)

**Core Summary**: Converting `Detalles_Venta.producto` and `Detalles_Venta.paquete` from `IntegerField(null=False)` (`0` sentinel) to nullable `ForeignKey(..., on_delete=models.SET_NULL, null=True, blank=True)` impacts **every layer** of `autenticacion/`: **7 raw SQL queries** in `views.py` (`dv.paquete` / `dv.producto` renamed to `paquete_id` / `producto_id`), **8 `objects.create()` calls** passing `0`/`.pk`, **6 `__gt=0` ORM filters**, **20+ attribute reads** expecting an `int` (which crash with `TypeError`, mismatch `dict` keys, fail JSON serialization, or emit N+1 queries once the attribute returns a model instance), and `ExportarDespachoProveedorAPIView` + `ExportarManifiestoBase._export_pdf` (currently guaranteed HTTP 500 via `FieldError` and unescaped ReportLab XML). `amazoniaviva/` has zero references to `Detalles_Venta`.

---

## 1. Observation

### 1.1 Current Model & Environment
- `autenticacion/models.py:435-459`:
  ```python
  venta = models.ForeignKey(Venta, on_delete=models.CASCADE, related_name='detalles_venta')
  producto = models.IntegerField(null=False, blank=False)
  paquete = models.IntegerField(null=False, blank=False)
  cantidad = models.IntegerField(null=False, blank=False)
  precio_unitario = models.DecimalField(max_digits=12, decimal_places=2, null=False, blank=False)
  estado = models.CharField(max_length=40, default='Pendiente de Empaque', verbose_name="Estado del Item")
  ```
- `requirements.txt:9`: `Django==6.0.2` (so `models.CheckConstraint` uses `condition=`, not removed `check=`).
- `grep` across `amazoniaviva/` (`settings.py`, `urls.py`, `wsgi.py`, `asgi.py`, `__init__.py`) and `scripts/`/`tests/` returned **zero** references to `Detalles_Venta` or `autenticacion_detalles_venta`.
- `autenticacion/management/commands/reservar_hoy.py` no longer exists in `autenticacion/management/commands/` (already removed in `M1`).

---

### 1.2 Complete Line-by-Line Mapping Table of `Detalles_Venta` References in `autenticacion/`

Legend for **Impact on FK migration**:
- **`BREAKS_RAW_SQL`**: Column renamed from `producto`/`paquete` to `producto_id`/`paquete_id` by Django FK; SQL raises `ProgrammingError`/`OperationalError`.
- **`BREAKS_WRITE`**: Passing `0` or `int` PK to `Detalles_Venta.objects.create(...)` raises `ValueError: Cannot assign "...": must be a "..." instance`.
- **`BREAKS_LOOKUP`**: `producto__gt=0` / `paquete__gt=0` raises `FieldError` (or assumes non-null sentinel `0`).
- **`BREAKS_READ_ATTR`**: Reads `det.producto` / `det.paquete` assuming `int` (e.g. `pk=det.producto`, `pk__in=[d.producto]`, `dict.get(det.producto)`, `> 0`, JSON serialization, `== int`). Crashes with `TypeError` or silently mismatches/skips + triggers N+1 queries.
- **`PERF_N_PLUS_1`**: Truthiness / `values('paquete')` / `order_by` that works or triggers N+1 queries if not using `*_id` or `select_related`.
- **`SAFE_AS_IS`**: ORM `filter(fk=int_id)` / `filter(fk__in=int_ids)` / `filter(detalle_venta__fk=int_id)` — Django ORM resolves integer PKs against FKs automatically (though `fk_id` / `select_related` can be cleaner).

| File | Line(s) | Function / Class | Current Code (Verbatim / Summary) | Impact | Required Change |
|---|---|---|---|---|---|
| `autenticacion/compras.py` | 101-103 | `procesar_compra` | `Detalles_Venta.objects.create(venta=venta, producto=obj.pk if producto else 0, paquete=0 if producto else obj.pk, ...)` | **`BREAKS_WRITE`** | Use `producto=obj if producto else None, paquete=None if producto else obj` |
| `autenticacion/compras.py` | 120 | `liberar_pedido` | `for det in venta.detalles_venta.order_by('producto', 'paquete'):` | `SAFE_AS_IS` | Optionally `.order_by('producto_id', 'paquete_id')` |
| `autenticacion/compras.py` | 121-126 | `liberar_pedido` | `if det.producto: producto = Productos.objects.select_for_update().get(pk=det.producto)` / `elif det.paquete: PaqueteTuristico.objects.select_for_update().get(pk=det.paquete)` | **`BREAKS_READ_ATTR`** | Use `if det.producto_id: producto = Productos.objects.select_for_update().filter(pk=det.producto_id).first()` and `elif det.paquete_id: PaqueteTuristico.objects.select_for_update().filter(pk=det.paquete_id).first()` (also prevents `DoesNotExist` if deleted) |
| `autenticacion/operaciones_pedidos.py` | 11-12 | `cambiar_producto` | `inicial = get_object_or_404(Detalles_Venta, pk=detalle_id, producto__gt=0)`<br>`prod = get_object_or_404(Productos, pk=inicial.producto)` | **`BREAKS_LOOKUP`** + **`BREAKS_READ_ATTR`** | `producto__isnull=False` and `pk=inicial.producto_id` |
| `autenticacion/operaciones_pedidos.py` | 18-19 | `cambiar_producto` | `detalle = Detalles_Venta.objects.select_for_update().get(pk=detalle_id)`<br>`prod = Productos.objects.select_for_update().get(pk=detalle.producto)` | **`BREAKS_READ_ATTR`** | `pk=detalle.producto_id` (and guard if `detalle.producto_id is None`) |
| `autenticacion/operaciones_pedidos.py` | 44-45 | `cancelar_tour` | `inicial = get_object_or_404(Detalles_Venta, pk=detalle_id, paquete__gt=0)`<br>`paquete = get_object_or_404(PaqueteTuristico, pk=inicial.paquete)` | **`BREAKS_LOOKUP`** + **`BREAKS_READ_ATTR`** | `paquete__isnull=False` and `pk=inicial.paquete_id` |
| `autenticacion/wompi.py` | 124-125 | `procesar_evento` | `Productos.objects.filter(pk__in=[d.producto for d in detalles])`<br>`PaqueteTuristico.objects.filter(pk__in=[d.paquete for d in detalles])` | **`BREAKS_READ_ATTR`** | `[d.producto_id for d in detalles if d.producto_id]` and `[d.paquete_id for d in detalles if d.paquete_id]` |
| `autenticacion/wompi.py` | 153 | `procesar_evento` | `detalle.estado = 'Pendiente de Empaque' if detalle.producto else 'Confirmado'` | **`PERF_N_PLUS_1`** (and `SET_NULL` hazard) | Use `if detalle.producto_id else 'Confirmado'` |
| `autenticacion/wompi.py` | 167 | `procesar_evento` | `venta.detalles_venta.update(estado='Reembolsado')` | `SAFE_AS_IS` | (Note: `P0-04` in `M3` will handle package `'Reembolso'` vs product `'Reembolsado'` + stock restore) |
| `autenticacion/views.py` | 266-267, 274-275 | `PaquetesTuristicos.get` | Raw SQL: `WHERE dv.paquete = p.id` and `WHERE dv2.paquete = p.id AND dv2.estado IN ('Cancelado', 'Rechazado')` | **`BREAKS_RAW_SQL`** | Update to `dv.paquete_id = p.id` and `dv2.paquete_id = p.id` |
| `autenticacion/views.py` | 647-648, 655 | `CatalogoTours.get` | Raw SQL: `WHERE dv.paquete = p.id` (x2) and `WHERE dv2.paquete = p.id` | **`BREAKS_RAW_SQL`** | Update to `dv.paquete_id = p.id` and `dv2.paquete_id = p.id` |
| `autenticacion/views.py` | 800-801 | `CatalogoProductos.get` | Raw SQL: `WHERE dv.producto = p.id` (x2) | **`BREAKS_RAW_SQL`** | Update to `dv.producto_id = p.id` |
| `autenticacion/views.py` | 1052, 1068-1071, 1151 | `DashboardKPIsView._get_agencia_kpis` | `Detalles_Venta.objects.filter(paquete__in=paquetes_ids)` and `ExperienciaCalificacion.objects.filter(detalle_venta__paquete__in=paquetes_ids, ...)` | `SAFE_AS_IS` | Works with FK (optionally `paquete_id__in`) |
| `autenticacion/views.py` | 1192, 1214-1217, 1221 | `DashboardKPIsView._get_proveedor_kpis` | `Detalles_Venta.objects.filter(producto__in=productos_ids)`, `detalle_venta__producto__in=productos_ids`, `Venta.objects.filter(detalles_venta__producto__in=productos_ids, ...)` | `SAFE_AS_IS` | Works with FK (optionally `producto_id__in`) |
| `autenticacion/views.py` | 1635-1638 | `MisReservasView.get` | `Detalles_Venta.objects.filter(venta__usuario=request.user, paquete__gt=0).select_related('venta')` | **`BREAKS_LOOKUP`** | Change `paquete__gt=0` to `paquete__isnull=False` |
| `autenticacion/views.py` | 1643, 1683 | `MisReservasView.get` | `paquete_ids = list(set(d.paquete for d in detalles if d.paquete))`<br>`paquete = paquetes_map.get(detalle.paquete)` | **`BREAKS_READ_ATTR`** | Use `d.paquete_id` at 1643 and `detalle.paquete_id` at 1683 |
| `autenticacion/views.py` | 1823-1825 | `GestionLogisticaAgenciaAPIView.get` | `detalles_qs = Detalles_Venta.objects.filter(paquete__in=...)`<br>`detalles_dict[(det.venta_id, det.paquete)] = det` | **`BREAKS_READ_ATTR`** | Line 1825: use `det.paquete_id` (line 1835 looks up `(res.venta.id, res.paquete.id)` which is `int`!) |
| `autenticacion/views.py` | 1967-1970 | `GestionLogisticaAgenciaAPIView.get` | `detalles_cancelados = Detalles_Venta.objects.filter(paquete__in=..., estado='Cancelado').select_related('venta')`<br>`p_info = next((p for p in paquetes_list if p['id'] == dc.paquete), None)`<br>`ReservaFecha.objects.filter(venta=dc.venta, paquete__id=dc.paquete).first()` | **`BREAKS_READ_ATTR`** | Line 1969: `dc.paquete_id`; Line 1970: `paquete_id=dc.paquete_id` |
| `autenticacion/views.py` | 2019, 2039 | `GestionLogisticaProveedorAPIView.get` | `ventas_prod = Detalles_Venta.objects.filter(producto__in=...).select_related('venta', 'venta__usuario')`<br>`prod_id = vp.producto` | **`BREAKS_READ_ATTR`** | Line 2039: `prod_id = vp.producto_id` (otherwise `p.id == prod_id` at 2040 is always False and skips all orders!) |
| `autenticacion/views.py` | 2210-2214 | `MisProductosTuristaView.get` | `.filter(venta__usuario=user, producto__gt=0)` | **`BREAKS_LOOKUP`** | Change `producto__gt=0` to `producto__isnull=False` |
| `autenticacion/views.py` | 2219, 2241-2242, 2255 | `MisProductosTuristaView.get` | `prod_ids = list(set(d.producto for d in detalles if d.producto))`<br>`prod = prods_map.get(det.producto)`<br>`portada = img_map.get(det.producto, None)`<br>`'producto_id': det.producto` | **`BREAKS_READ_ATTR`** | Use `d.producto_id` at 2219 and `det.producto_id` at 2241, 2242, 2255 |
| `autenticacion/views.py` | 2321 | `GestionAnularSalidaAgenciaAPIView.post` | `Detalles_Venta.objects.filter(venta_id__in=ventas, paquete=paquete.pk, estado='Confirmado')` | `SAFE_AS_IS` | Works with FK |
| `autenticacion/vistas_experiencias.py` | 30-38 | `ExperienciasDashboardView.get` | `pendientes_actualizar = Detalles_Venta.objects.filter(paquete__in=mis_paquetes_ids, estado='Confirmado')`<br>`res_up = ReservaFecha.objects.filter(venta=det_up.venta, paquete_id=det_up.paquete).first()` | **`BREAKS_READ_ATTR`** | Line 35: `paquete_id=det_up.paquete_id` |
| `autenticacion/vistas_experiencias.py` | 41-59 | `ExperienciasDashboardView.get` | `res = ReservaFecha.objects.filter(venta=det.venta, paquete_id=det.paquete).first()`<br>`key = (det.paquete, fecha_key)`<br>`paquete_obj = PaqueteTuristico.objects.filter(id=det.paquete).first()`<br>`'id': f"{det.paquete}-{fecha_key}"`, `'tour_id': det.paquete` | **`BREAKS_READ_ATTR`** | Add `'paquete'` to `.select_related('venta', 'venta__usuario', 'paquete')`; use `det.paquete_id` at 49, 53, 57, 58, and `paquete_obj = det.paquete` at 55 |
| `autenticacion/vistas_experiencias.py` | 120-121 | `SubirEvidenciaView.post` | `detalle = get_object_or_404(Detalles_Venta, pk=pk)`<br>`PaqueteTuristico.objects.filter(pk=detalle.paquete, agencia_id=request.user.pk).exists()` | **`BREAKS_READ_ATTR`** | `pk=detalle.paquete_id` (and guard `not detalle.paquete_id`) |
| `autenticacion/vistas_experiencias.py` | 147, 151 | `DetalleFeedbackView.get` | `detalle = get_object_or_404(Detalles_Venta, pk=pk, venta__usuario=request.user)`<br>`paquete_obj = PaqueteTuristico.objects.filter(id=detalle.paquete).first()` | **`BREAKS_READ_ATTR`** | `paquete_obj = detalle.paquete` (or `id=detalle.paquete_id` if `detalle.paquete_id`) |
| `autenticacion/vistas_experiencias.py` | 178-181 | `DetalleFeedbackView.post` | `if detalle.paquete and detalle.paquete > 0: self._update_package_rating(detalle.paquete)`<br>`if detalle.producto and detalle.producto > 0: self._update_product_rating(detalle.producto)` | **`BREAKS_READ_ATTR`** | `if detalle.paquete_id: self._update_package_rating(detalle.paquete_id)` and `if detalle.producto_id: self._update_product_rating(detalle.producto_id)` |
| `autenticacion/vistas_experiencias.py` | 191-193, 204-206 | `_update_package_rating`, `_update_product_rating` | `ExperienciaCalificacion.objects.filter(detalle_venta__paquete=paquete_id)` / `detalle_venta__producto=producto_id` | `SAFE_AS_IS` | Works when passed `int` ID |
| `autenticacion/vistas_experiencias.py` | 225-234 | `MisExperienciasTuristaView.get` | `paquete__gt=0` (227)<br>`res_up = ReservaFecha.objects.filter(venta=det_up.venta, paquete_id=det_up.paquete).first()` (231) | **`BREAKS_LOOKUP`** + **`BREAKS_READ_ATTR`** | `paquete__isnull=False` (227) and `paquete_id=det_up.paquete_id` (231) |
| `autenticacion/vistas_experiencias.py` | 237-250 | `MisExperienciasTuristaView.get` | `paquete__gt=0` (239)<br>`paquete_obj = PaqueteTuristico.objects.filter(id=det.paquete).first()` (246)<br>`reserva = ReservaFecha.objects.filter(venta=det.venta, paquete_id=det.paquete).first()` (250) | **`BREAKS_LOOKUP`** + **`BREAKS_READ_ATTR`** | `paquete__isnull=False` (239), `.select_related('venta', 'paquete', 'paquete__agencia')` + `paquete_obj = det.paquete` (246), `paquete_id=det.paquete_id` (250) |
| `autenticacion/vistas_experiencias.py` | 286-287 | `DescargarEvidenciasZipView.get` | `PaqueteTuristico.objects.filter(pk=detalle.paquete, agencia_id=request.user.pk).exists()` | **`BREAKS_READ_ATTR`** | `detalle.paquete_id and PaqueteTuristico.objects.filter(pk=detalle.paquete_id, agencia_id=request.user.pk).exists()` |
| `autenticacion/vistas_liquidacion.py` | 81-85, 152-154 | `_calcular_saldos`, `_build_movimientos` | `qs_items.filter(paquete__in=item_ids)` / `qs_items.filter(producto__in=item_ids)` | `SAFE_AS_IS` | Works with FK |
| `autenticacion/vistas_recorridos.py` | 107-110 | `reserva_habilitada` | `Detalles_Venta.objects.filter(..., paquete=paquete_id, ...).values_list('venta_id', flat=True)` | `SAFE_AS_IS` | Works with FK |
| `autenticacion/vistas_recorridos.py` | 288-291 | `RecorridosHabilitadosTuristaView.get` | `.values_list('venta_id', 'paquete')` | `SAFE_AS_IS` | Works with FK (returns `(venta_id, paquete_id)` ints); cleaner with `paquete__isnull=False` and `'paquete_id'` |
| `autenticacion/vistas_reportes.py` | 90 | `ExportarManifiestoAgenciaAPIView.post` | `res.venta.detalles_venta.filter(paquete=paquete.id).first()` | `SAFE_AS_IS` | Works with FK |
| `autenticacion/vistas_reportes.py` | 134, 146, 151, 175 | `ExportarDespachoProveedorAPIView.post` | `filter(..., producto__proveedor_id=request.user.pk).select_related('venta', 'venta__usuario', 'producto')`, `filter(producto=producto_id, ...).select_related(..., 'producto')`, `det.producto.nombre` | **Currently `FieldError` (500)** -> **Fixed by FK** | Works once FK is added + add input validation & `SET_NULL` fallback (see §1.3) |
| `autenticacion/vistas_reportes.py` | 231-235, 269 | `ExportarVentasGlobalesMensualAPIView.post` | `Detalles_Venta.objects.filter(producto__in=mis_productos_ids, ...)` (231)<br>`'item': prod_map.get(det.producto, f'Prod#{det.producto}')` (269) | **`BREAKS_READ_ATTR`** | Line 269: `prod_map.get(det.producto_id, f'Prod#{det.producto_id}')` |
| `autenticacion/serializers.py` | 24-27 | `calcular_cupos_disponibles` | `Detalles_Venta.objects.filter(paquete=paquete.id, estado__in=['Cancelado', 'Rechazado']).values_list('venta_id', flat=True)` | `SAFE_AS_IS` | Works with FK |
| `autenticacion/serializers.py` | 371-372 | `SerializersPaquetes.get_reservas_totales` | `Detalles_Venta.objects.filter(paquete__in=paquete_ids).values('paquete').annotate(total=Sum('cantidad'))` -> `v['paquete']` | `SAFE_AS_IS` | Django `.values('paquete')` returns `int` ID; optionally use `'paquete_id'` for clarity |
| `autenticacion/serializers.py` | 382-386, 435, 452, 500, 517, 563, 568, 789 | `SerializersPaquetes`, `SerializerCatalogo*`, `SerializerDetalle*` | `Detalles_Venta.objects.filter(paquete=obj.id)` / `filter(producto=obj.id)` / `ExperienciaCalificacion.objects.filter(detalle_venta__paquete=obj.id)` / `detalle_venta__producto=obj.id` | `SAFE_AS_IS` | Works with FK |
| `autenticacion/serializers_productos.py` | 53, 58 | `ProductoSerializer` | `Detalles_Venta.objects.filter(producto=obj.id)` and `ExperienciaCalificacion.objects.filter(detalle_venta__producto=obj.id)` | `SAFE_AS_IS` | Works with FK |
| `autenticacion/management/commands/auditar_operaciones.py` | 16 | `Command.handle` | `tours = sum((d.precio_unitario * d.cantidad for d in detalles if d.paquete), Decimal('0'))` | **`PERF_N_PLUS_1`** | Use `if d.paquete_id` (avoids N+1 `PaqueteTuristico` queries) |
| `autenticacion/management/commands/seed_ventas.py` | 63-70, 100-107 | `Command.handle` | `Detalles_Venta.objects.create(..., paquete=paquete.id, producto=0, ...)` and `paquete=0, producto=producto.id` | **`BREAKS_WRITE`** | Use `paquete=paquete, producto=None` and `paquete=None, producto=producto` |
| `autenticacion/management/commands/seed_compras_agencias.py` | 66-73 | `Command.handle` | `Detalles_Venta.objects.create(..., paquete=0, producto=producto.id, ...)` | **`BREAKS_WRITE`** | Use `paquete=None, producto=producto` |
| `autenticacion/tests.py` | 58, 435, 949, 1190 | `paid_detail`, `test_two_withdrawals...`, `reserva`, `reservar` | `Detalles_Venta.objects.create(..., producto=self.producto.pk, paquete=0)` / `producto=0, paquete=self.paquete.pk` | **`BREAKS_WRITE`** | Pass `producto=self.producto, paquete=None` and `producto=None, paquete=self.paquete` (or `paquete=paquete`) |
| `autenticacion/tests.py` | 1140 | `test_reserva_de_hoy_no_pasa_a_realizado...` | `Detalles_Venta.objects.get(paquete=self.paquete.pk).estado` | `SAFE_AS_IS` | Works with FK |

---

### 1.3 Detailed Inspection of `ExportarDespachoProveedorAPIView` & `ExportarManifiestoBase` (`autenticacion/vistas_reportes.py:119-460`)

1. **Why `FieldError` occurs today**:
   - `vistas_reportes.py:134`: `Detalles_Venta.objects.filter(id__in=detalles_ids, producto__proveedor_id=request.user.pk).select_related('venta', 'venta__usuario', 'producto')`
   - `vistas_reportes.py:146`: `Detalles_Venta.objects.filter(producto=producto_id, venta__fecha__year=y, venta__fecha__month=m).select_related('venta', 'venta__usuario', 'producto')`
   - `vistas_reportes.py:151`: `Detalles_Venta.objects.filter(producto=producto_id, venta__fecha__date=fecha).select_related('venta', 'venta__usuario', 'producto')`
   - Because `Detalles_Venta.producto` is an `IntegerField` (`models.py:454`), both `producto__proveedor_id` (relation traversal) and `.select_related(..., 'producto')` raise `django.core.exceptions.FieldError` (HTTP 500) on **every** request (regardless of `detalles_ids`, `mes`, or `fecha`).
2. **Additional runtime hazards in `ExportarDespachoProveedorAPIView`**:
   - **Input validation**:
     - `detalles_ids` (`line 133-134`): not validated as a list of positive ints (passing a string/dict/invalid element causes `ValueError`/`TypeError` -> HTTP 500).
     - `fecha` (`line 151`): passed raw to `venta__fecha__date=fecha`; invalid string (e.g., `'bad'`) raises `django.core.exceptions.ValidationError` -> HTTP 500 (same bug at `ExportarManifiestoAgenciaAPIView:47`).
     - `mes` (`line 145`): `y, m = map(int, mes.split('-'))` with bare `except:` doesn't validate `1 <= m <= 12`.
     - `filename` (`line 196`): `f"Despacho_{producto.nombre.replace(' ', '_')}_{periodo_label}"` does not sanitize quotes/newlines/special characters for `Content-Disposition`.
     - `turista.numero_identidad` (`line 172`): lacks `or 'N/A'` fallback (unlike `agencia.nit or 'N/A'` at line 167).
   - **Deleted / null `producto` (`SET_NULL`)**:
     - Line 175: `item_nombre = det.producto.nombre if hasattr(det, 'producto') and det.producto else (producto.nombre if producto else 'Varios Productos')`.
     - Under `IntegerField`, if `FieldError` had not already fired, `hasattr(det, 'producto') and det.producto` was truthy (`int`), so `det.producto.nombre` would crash with `AttributeError: 'int' object has no attribute 'nombre'`.
     - Under `ForeignKey(on_delete=models.SET_NULL, null=True, blank=True)`:
       - In the `detalles_ids` branch (`producto__proveedor_id=request.user.pk`), rows with `producto_id IS NULL` are automatically excluded by the `INNER JOIN` on `producto`, preventing null-dereference and cross-tenant exposure.
       - In the `mes`/`fecha` branches, `producto = get_object_or_404(Productos, pk=producto_id, proveedor_id=request.user.pk)` guarantees `producto` exists, and `det.producto` is that `Productos` instance; `det.producto.nombre if det.producto else (producto.nombre if producto else 'Producto eliminado')` handles `None` safely without `AttributeError`.
       - In `ExportarVentasGlobalesMensualAPIView` (`line 228-269`), `producto__in=mis_productos_ids` only matches existing products of that provider, and `prod_map.get(det.producto_id, f'Prod#{det.producto_id}')` handles missing entries safely once fixed to `det.producto_id`.
3. **ReportLab `Paragraph(...)` XML injection / 500 crash (`vistas_reportes.py:377-460`)**:
   - `_export_pdf` interpolates unescaped user-controlled strings directly into ReportLab XML `Paragraph(...)`:
     - Line 415: `Paragraph(f"<b>Tour:</b> {tour_name}", styles['Normal'])` — `tour_name` is `paquete.nombre` or `producto.nombre`!
     - Line 416: `Paragraph(f"<b>Fecha:</b> {fecha}", styles['Normal'])` — `fecha` comes from `request.data` (`fecha` or `mes`)!
     - Line 425: `Paragraph(row['nombre'], style_cell)` — `row['nombre']` comes from `agencia.nombre_agencia`, `usr.first_name`/`last_name`/`username`, or `novedades_turistas`!
     - Line 430: `Paragraph(row['estado'], style_cell)` — `row['estado']` should also be escaped defensively.
   - Any `&`, `<`, or `>` in a product name (e.g. `"Cacao & Café"`), agency name, or customer name causes ReportLab's XML parser (`paraparser`) to crash with HTTP 500. Wrapping every interpolated value in `xml.sax.saxutils.escape(str(val or ''))` eliminates this crash.

---

## 2. Logic Chain

1. **Why raw SQL in `views.py` breaks if not updated**: Django names a `ForeignKey` field `foo`'s DB column `foo_id`, whereas an `IntegerField` named `foo` has DB column `foo`. Replacing `IntegerField` with `ForeignKey` renames `autenticacion_detalles_venta.producto` -> `producto_id` and `paquete` -> `paquete_id`. The 7 raw SQL subqueries in `views.py:266,267,274,275,647,648,655,800,801` reference `dv.paquete` / `dv2.paquete` / `dv.producto`, so they must be updated to `dv.paquete_id` / `dv2.paquete_id` / `dv.producto_id`.
2. **Why a naive `makemigrations` fails on populated DBs**: Existing rows store `0` as the "not applicable" sentinel (from `compras.py:101-102`, `seed_ventas.py`, `seed_compras_agencias.py`), and production DBs may contain historical orphan IDs pointing to deleted products/packages. Adding a `FOREIGN KEY` constraint directly onto a column containing `0` or orphan PKs fails in PostgreSQL with `IntegrityError` (`insert or update on table ... violates foreign key constraint`). Therefore `0020` must convert `IntegerField` to `IntegerField(null=True)` first, run a reversible `RunPython` step converting `<= 0` and non-existent IDs to `None`, and only then `AlterField` to `ForeignKey`.
3. **Why `on_delete=models.SET_NULL, null=True, blank=True` and non-strict XOR `CheckConstraint`**:
   - A `Detalles_Venta` row represents either a product OR a package, never both, so both FKs must be nullable.
   - Using `SET_NULL` preserves historical financial/accounting rows (`Venta`, `Detalles_Venta`, `SolicitudRetiro` balances) if a product/package is ever hard-deleted, rather than cascadingly destroying financial ledger records.
   - Because `SET_NULL` can leave both `producto_id` and `paquete_id` as `NULL` after a delete, a DB `CheckConstraint` must enforce mutual exclusivity `~(Q(producto__isnull=False) & Q(paquete__isnull=False))` (at most one set), rather than strict XOR (exactly one set), which would raise `IntegrityError` on `SET_NULL`.
4. **Why `*_id` must replace `.producto`/`.paquete` at all ID-expecting read sites**: Once `Detalles_Venta.producto` is a `ForeignKey`, `det.producto` returns a `Productos` instance (or `None`) and triggers a lazy `SELECT` if not `select_related`, whereas `det.producto_id` returns the raw `int` (or `None`) with zero extra queries. Every site passing `det.producto` to `pk=`, `pk__in=`, `paquete_id=`, `dict.get()`, `== int`, `> 0`, or JSON responses breaks unless switched to `*_id` (or `select_related` + model instance where attributes like `.nombre` are needed).

---

## 3. Caveats

- **Execution environment**: System `/usr/bin/python3` in this container does not have `django` installed (`ModuleNotFoundError: No module named 'django'`), so live `makemigrations --check` / `manage.py test` could not be executed by this explorer; all findings are verified by static inspection of the complete `autenticacion/` and `amazoniaviva/` Python trees.
- **Scope boundary (`M2` vs `M3`/`M4`)**:
  - `ExportarManifiestoBase._export_pdf` is shared with `ExportarManifiestoAgenciaAPIView` and `ExportarVentasGlobalesMensualAPIView`, so escaping XML in `_export_pdf` fixes all three report exports. Note that `vistas_liquidacion.py:485,493` (`_exportar_pdf`) has a separate ReportLab unescaped `Paragraph` call tracked under `M4` (`P0-06`).
  - `vistas_reportes.py:42,47` (`ExportarManifiestoAgenciaAPIView`) and `views.py:1635,1823,2210` do not yet filter `venta__estado_pago='Pagado'` — that is explicitly scoped to `M3` (`P0-03` queries) per `PROJECT.md`.
  - `wompi.py:167` (`VOIDED` stock restore + `'Reembolso'` for packages) is explicitly scoped to `M3` (`P0-04`).
- **Additional `M2` items in `PROJECT.md` outside caller scope**: `M2` also includes `CheckConstraint`s on `Productos.stock`, `Items.cantidad`, `ReservaFecha.cantidad`, monetary fields, `UniqueConstraint`s on `Favoritos` and `ExperienciaCalificacion`, `on_delete` reconciliation on `Venta`/`SolicitudRetiro`/`EventoPago`/`CambioEstadoRetiro`, DB indexes, and `DATABASES` pooling/timeouts in `settings.py`. The migration strategy below is designed to coexist cleanly in `0020_*` alongside those schema additions.

---

## 4. Conclusion — Exact Backwards-Safe Fix Strategy for the Worker

### Step 1: Update `Detalles_Venta` in `autenticacion/models.py`
Replace lines 454-455 with:
```python
    producto = models.ForeignKey(
        Productos,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='detalles_venta',
    )
    paquete = models.ForeignKey(
        PaqueteTuristico,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='detalles_venta',
    )
```
Add `Meta` on `Detalles_Venta` with:
- Indexes on `estado`, `['producto', 'estado']`, `['paquete', 'estado']` (single-column FK indexes on `producto_id` and `paquete_id` are created automatically).
- `CheckConstraint` (using Django 6.0 `condition=`):
  - `models.CheckConstraint(condition=models.Q(cantidad__gt=0), name='detalle_venta_cantidad_positiva')`
  - `models.CheckConstraint(condition=models.Q(precio_unitario__gte=0), name='detalle_venta_precio_no_negativo')`
  - `models.CheckConstraint(condition=~(models.Q(producto__isnull=False) & models.Q(paquete__isnull=False)), name='detalle_venta_solo_un_tipo_item')`

### Step 2: Author Safe Migration `0020_...` (3-Phase Data + Schema Migration)
Do **not** use a raw `AlterField(IntegerField -> ForeignKey)` directly on populated data. Order the operations on `Detalles_Venta` in `0020`:
1. `migrations.AlterField` for `producto` and `paquete` -> `models.IntegerField(null=True, blank=True)`.
2. `migrations.RunPython(limpiar_referencias_detalles_venta, revertir_referencias_detalles_venta)`:
   - Forward:
     - `Detalles_Venta.objects.filter(producto__lte=0).update(producto=None)`
     - `Detalles_Venta.objects.filter(paquete__lte=0).update(paquete=None)`
     - Null out any orphan IDs not present in `Productos.objects.values_list('id', flat=True)` / `PaqueteTuristico.objects.values_list('id', flat=True)` so PostgreSQL `ADD CONSTRAINT ... FOREIGN KEY` cannot fail on legacy orphans.
     - (If adding `cantidad > 0` / `precio_unitario >= 0` `CheckConstraint`s in the same migration, audit/sanitize or verify before adding constraints.)
   - Reverse: convert `None` back to `0` before reversing `AlterField` to `IntegerField(null=False)`.
3. `migrations.AlterField` for `producto` and `paquete` -> `models.ForeignKey(..., on_delete=models.SET_NULL, null=True, blank=True, related_name='detalles_venta')` (renames columns to `producto_id` / `paquete_id`, adds indexes + FK constraints).
4. Add `Meta.indexes` and `Meta.constraints` (`AddIndex`, `AddConstraint`).

### Step 3: Update All Callers Listed in §1.2
Apply every edit in the Mapping Table (§1.2), specifically ensuring:
1. **Raw SQL (`autenticacion/views.py:266,267,274,275,647,648,655,800,801`)**: `dv.paquete` -> `dv.paquete_id`, `dv2.paquete` -> `dv2.paquete_id`, `dv.producto` -> `dv.producto_id`.
2. **Writes (`compras.py:101-102`, `seed_ventas.py:63-66,100-103`, `seed_compras_agencias.py:66-69`, `tests.py:58,435,949,1190`)**: pass model instance or `None` instead of `.pk`/`0`.
3. **ORM `__gt=0` lookups (`operaciones_pedidos.py:11,44`, `views.py:1637,2211`, `vistas_experiencias.py:227,239`)**: replace `producto__gt=0` / `paquete__gt=0` with `producto__isnull=False` / `paquete__isnull=False`.
4. **Integer-ID attribute reads**: replace `.producto` / `.paquete` with `.producto_id` / `.paquete_id` (and use `.select_related('paquete')` / `.filter(pk=...).first()` where full model objects or `SET_NULL` safety are needed) in:
   - `compras.py:121-126`
   - `operaciones_pedidos.py:12,19,45`
   - `wompi.py:124-125,153`
   - `views.py:1643,1683,1825,1969,1970,2039,2219,2241,2242,2255`
   - `vistas_experiencias.py:35,49,53,55,57,58,121,151,178-181,231,246,250,287`
   - `vistas_reportes.py:269`
   - `auditar_operaciones.py:16`

### Step 4: Fix `ExportarDespachoProveedorAPIView` & `ExportarManifiestoBase._export_pdf` (`autenticacion/vistas_reportes.py`)
1. With `Detalles_Venta.producto` as `ForeignKey`, lines 134, 146, 151 no longer raise `FieldError`.
2. Harden `ExportarDespachoProveedorAPIView.post`:
   - Validate `detalles_ids` is a `list` of positive `int`s (return HTTP 400 on invalid input).
   - Validate `fecha` with `date.fromisoformat(str(fecha))` and `mes` (`1 <= m <= 12`) returning HTTP 400 on malformed dates.
   - Use `producto=producto` (or `producto_id=producto.id`) at lines 146 & 151.
   - Line 172: `id_u = usr.turista.numero_identidad or 'N/A'`.
   - Line 175: `item_nombre = det.producto.nombre if det.producto else (producto.nombre if producto else 'Varios Productos')`.
   - Sanitize `filename` for `Content-Disposition`.
3. Harden `ExportarManifiestoBase._export_pdf` (`lines 415-416, 425, 430`):
   - Import `from xml.sax.saxutils import escape`
   - Escape `tour_name`, `fecha`, `row['nombre']`, and `row['estado']` inside `Paragraph(...)`.

---

## 5. Verification Method

After the Worker implements `M2_data_detalles_venta`:
1. **Static & migration checks** (in project Python/Django 6.0.2 environment or CI container):
   ```bash
   python manage.py check
   python manage.py makemigrations --check --dry-run
   python manage.py test autenticacion --noinput
   python scripts/versionamiento.py check
   ```
2. **Migration forward/backward + legacy-zero data test**:
   - Create a test (or `MigrationTest` / `TestCase` verifying `0019` -> `0020`) with `Detalles_Venta` rows having `producto=0, paquete=<valid_id>`, `producto=<valid_id>, paquete=0`, and an orphan ID, confirming `0020` migrates cleanly to `None` + valid FKs without `IntegrityError`.
3. **End-to-end caller & regression tests to add in `autenticacion/tests.py`**:
   - Call `GET /api/pack/`, `GET /api/catalogo/tours/`, `GET /api/catalogo/productos/` (exercises the 3 raw SQL queries in `views.py`).
   - Call `GET /api/mis-reservas/`, `GET /api/mis-productos/`, `GET /api/agencia/gestion-logistica/`, `GET /api/proveedor/gestion-logistica/`.
   - Call `GET /api/experiencias/dashboard/`, `GET /api/turista/experiencias/`, `POST /api/experiencias/<pk>/feedback/` (for both a package and a product detail!).
   - Call `POST /api/proveedor/gestion-logistica/exportar/` in all 3 modes (`detalles_ids`, `mes`, `fecha`) and formats (`CSV`, `XLS`, `PDF`) including a product/customer name containing `&`, `<`, `>` (e.g. `"Botas & Cía <VIP>"`) verifying HTTP 200 and valid PDF/XLSX/CSV output, plus `POST /api/proveedor/gestion-logistica/exportar-global/` and `SET_NULL` null-product fallback.
4. **Invalidation check**: Grep `autenticacion/` for any remaining `producto__gt=0`, `paquete__gt=0`, `dv.paquete `, `dv.producto `, or `pk=.*\.producto\b` / `pk=.*\.paquete\b` — all must return 0 matches.
