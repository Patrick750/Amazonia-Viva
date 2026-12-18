# Independent Review & Adversarial Challenge Report — `reviewer_m4_1` (`M4_liquidacion_catalogo_carrito` Backend)

- **Reviewer**: `reviewer_m4_1` (`teamwork_reviewer`, roles: `reviewer`, `critic`)
- **Milestone**: `M4_liquidacion_catalogo_carrito` (Focus 1: Backend `P0-06` & `P0-07`)
- **Reviewed Files**: `autenticacion/vistas_liquidacion.py`, `autenticacion/schemas.py`, `autenticacion/serializers.py`, `autenticacion/views.py`, `autenticacion/tests.py`
- **Protected Branch (`main`)**: `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (untouched)

**Verdict**: **APPROVE**

*(Note: No integrity violations detected. All P0-06 and P0-07 backend specifications and test cases are accurately implemented and aligned with existing tests and frontend contracts. Two minor non-blocking adversarial hardening notes are documented below, and Django runtime test execution remains pending CI/Docker because Django is not installed in the sandbox host Python.)*

---

## 1. Observation

### 1.1 Verification Commands Executed (Direct Output)
1. `git rev-parse main`:
   - Exited `0`: `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`
2. `python3 scripts/versionamiento.py check`:
   - Exited `0`: `Versión consistente: 5.28.1`
3. `python3 -m unittest discover -s tests -v`:
   - Exited `0`: `Ran 22 tests in 5.610s` — `OK`
4. Python `ast.parse` across `amazoniaviva/` and `autenticacion/`:
   - Exited `0`: `AST OK: 72`
5. `python3 manage.py check`:
   - Failed with `ModuleNotFoundError: No module named 'django'` (host `/usr/bin/python3` lacks Django and project dependencies; `pytest` also absent).

### 1.2 `P0-06` Observations (`autenticacion/vistas_liquidacion.py`, `autenticacion/schemas.py`)
1. **State constants & movement classification (`vistas_liquidacion.py:47-57, 127-130, 269-286`)**:
   - `ESTADOS_DISPONIBLES = ["Entregado", "Realizado", "Completado"]` excludes `"Llegó"`.
   - `ESTADOS_PENDIENTES` (`48-56`) includes `"Llegó"`, `"Confirmado"`, `"Enviado"`, `"En Tránsito"`, `"Pendiente de Empaque"`, `"Procesando"`, `"Pendiente"`.
   - `ESTADOS_REEMBOLSO = ["Cancelado", "Reembolsado", "Devuelto", "Rechazado", "Reembolso"]` includes `"Reembolso"` (matching `wompi.py:177` for packages on `VOIDED`).
   - `_get_estados_por_tipo` (`269-276`) and `_tipo_movimiento` (`279-286`) map identically across the three constants.
2. **`_calcular_saldos` (`vistas_liquidacion.py:83-160`)**:
   - Computes `retiros_pagados` (`SolicitudRetiro.objects.filter(usuario=user, estado='Pagado').aggregate(total=Sum('monto'))['total'] or Decimal('0')`).
   - Empty branch (`93-112`) returns all keys including `"saldo_comprometido": Decimal('0')`, `"saldo_por_recuperar": Decimal('0')`, `"retiros_realizados": retiros_pagados`, and full `desglose_comision` (`porcentaje`, `descripcion`, `sobre_completado`, `sobre_pendiente`, `total`).
   - Normal branch (`142-160`) preserves `Decimal` types on `saldo_total`, `saldo_comprometido`, `saldo_por_recuperar`, `saldo_disponible`, `saldo_pendiente`, `retiros_realizados` (matching `tests.py:330,336,347,372`).
3. **Payout methods & `'pse'` (`vistas_liquidacion.py:163-171, 320, 406-412`)**:
   - `_get_metodos_default()` returns only `transferencia_bancaria`, `nequi`, `daviplata` (`'pse'` removed).
   - `_tiempo_estimado()` maps only those three methods (`'pse'` removed).
4. **Withdrawal serializer, view & schema (`vistas_liquidacion.py:318-403`, `schemas.py:37-44`)**:
   - `SolicitudRetiroSerializer.datos_bancarios` (`321-324`): `DictField(child=serializers.CharField(max_length=150, allow_blank=True), allow_empty=False)`.
   - `SolicitudRetiroSerializer.validate` (`326-338`): strips all values `{k: str(v).strip() ...}`, enforces `['cuenta', 'titular', 'numero']` (+ `['banco', 'tipo_cuenta']` for `transferencia_bancaria`), validates 10-digit `cuenta` for wallets, and `tipo_cuenta in ['ahorros', 'corriente']` for bank transfer.
   - `SolicitarRetiroView` (`341-381`): no `CredentialsThrottle` (preserving `SecurityTests.test_invalid_withdrawals` at `tests.py:349-361` which issues 9 rapid POSTs), preserves `ALLOW_WITHDRAWALS` 503 guard, `select_for_update()` lock on `Usuario`, persists stripped values, formats `fecha_solicitud` with `timezone.localtime(...)`, and returns `'estimado': _tiempo_estimado(solicitud.metodo)`.
   - `RetiroRespuestaSerializer` (`schemas.py:44`): includes `estimado = serializers.CharField(required=False)`.
   - `RetirosView.get` (`388-403`): formats `fecha` with `timezone.localtime(r.fecha_solicitud).isoformat()`.
5. **Pagination, ISO dates, company name, Bogota TZ, PDF XML & CSV/XLS safety (`vistas_liquidacion.py:60-63, 174-266, 415-625`)**:
   - `MovimientosView.get` (`419-439`) validates integer `page >= 1` and `1 <= page_size <= 100` (raising `ValidationError` -> HTTP 400 on invalid values) and calls `_parse_fechas_filtro(request)` (`174-188`, `date.fromisoformat` + `fecha_desde <= fecha_hasta` check, also called in `ExportarMovimientosView.get` at `448`).
   - `_build_movimientos` (`196-197, 231, 248`) guards `page`/`page_size` with `max(1, int(...))`, orders `res_items.order_by('id')`, and uses `timezone.localtime(v.fecha).isoformat()`.
   - `ExportarMovimientosView.get` (`472-476`) uses `getattr(empresa, 'nombre_empresa', None)` (fixing the `nombre_proveedor` bug).
   - Export filenames and report timestamp (`513, 572, 586, 622`) use `timezone.localtime().strftime(...)`.
   - `_exportar_pdf` (`585, 593`) wraps `nombre_empresa` and `m["concepto"]` with `xml.sax.saxutils.escape(str(...))`.
   - `_safe_cell` (`60-63`) prefixes `'` on strings whose `.lstrip()` starts with `('=', '+', '-', '@', '\t', '\r')`, applied to CSV (`495-499`) and XLS (`526, 544-548`).

### 1.3 `P0-07` Observations (`autenticacion/serializers.py`, `autenticacion/views.py`)
1. **`CarritoItemDetailSerializer` (`serializers.py:791-819`)**:
   - `get_stock` (`794-800`): for `obj.paquetes`, computes `fecha_ref = obj.fecha_reserva or obj.paquetes.fecha_realizacion` and returns `calcular_cupos_disponibles(obj.paquetes, fecha_ref)`; for `obj.producto`, returns `obj.producto.stock`.
   - `get_disponible` (`802-811`): checks `obj.paquetes.activo` and non-expired `fecha_realizacion >= timezone.localdate()` for `fijo` packages, or `bool(obj.producto.disponible)` for products.
   - `'disponible'` is included in `Meta.fields` (`817`).
2. **`CarritoView.post` & `patch` (`views.py:960-1028`, `compras.py` untouched)**:
   - `post` (`976-995`): checks `hasattr(request.user, 'turista')` (403 otherwise), deactivates expired `fijo` packages (`activo=False`) and raises `Http404`, permits `fecha_reserva=None`/blank on `flexible` packages while validating `cantidad <= obj.capacidad`, otherwise runs strict `fecha_item(obj, raw_fecha)` + `calcular_cupos_disponibles(obj, fecha) < cantidad`.
   - `patch` (`998-1028`): validates `item.producto.disponible` & `stock`, allows clearing `fecha_reserva` to `None` on `flexible` packages when `None`/blank or validates `fecha_item`, verifies `item.paquetes.activo` and non-expired `fijo`, and validates `calcular_cupos_disponibles(item.paquetes, fecha_ref) >= item.cantidad`.
   - `autenticacion/compras.py` (`fecha_item`, `procesar_compra`) was not modified.
3. **`DetalleTourPublico.get` (`views.py:1049-1060`)**:
   - Deactivates (`activo=False`) and raises `Http404` when `tour.tipo_paquete == 'fijo'` and `tour.fecha_realizacion < timezone.localdate()`, consistent with `CatalogoTours` (`600-604`).

### 1.4 Tests Observations (`autenticacion/tests.py:2225-2678`)
1. **`LiquidacionP006Tests` (`2225-2440`, 6 tests)**:
   - Uses `fixtures()`, `Decimal`, `dt_timezone`, `_calcular_saldos`, `cambiar_estado`.
   - Commission math verified: `100.25 * 0.08 = 8.02`, net `92.23`; `20000.00 * 0.92 = 18400.00` (sufficient for `10000.50` + `100.00`).
   - `cambiar_estado` transitions `'Pendiente' -> 'Procesando' -> 'Pagado'` match `retiros.py:13`.
   - XLS cell assertion `ws['B3'].value == '2026-10-31'` matches row 1 title, row 2 headers, row 3 first data row (`B` = `fecha[:10]`).
2. **`CarritoPaquetesTests` (`2442-2678`, 6 tests)**:
   - `test_carrito_post_flexible_allows_null_fecha_and_validates_7_days_when_provided` accurately expects `201` on first POST and `200` on third POST (`update_or_create` updating the existing `(carrito, paquetes)` item).
   - `test_carrito_post_and_patch_enforce_package_capacity`, `test_carrito_post_fixed_package_requires_exact_valid_date_and_only_turista`, `test_patch_carrito_validates_package_cupos_and_product_availability`, and `test_post_carrito_fijo_rejects_excess_cupos_and_updates_existing_item` align accurately with `PaqueteTuristico`, `Items`, `ReservaFecha`, `CarritoView`, and `DetalleTourPublico`.

---

## 2. Logic Chain

1. From Obs 1.2.1–1.2.5, all 10 `P0-06` backend defects identified by `explorer_m4_1` are resolved: `'Llegó'` no longer leaks into `saldo_disponible` and remains in `saldo_pendiente`; `'Reembolso'` and `'Reembolsado'` classify identically in `_calcular_saldos`, `_get_estados_por_tipo`, and `_tipo_movimiento`; `'pse'` is removed from methods and estimates; `Decimal` types and `SecurityTests` compatibility are preserved while adding `retiros_realizados` and `estimado`; `SolicitudRetiroSerializer` accepts blank extra wallet keys and strips inputs; pagination/dates return 400 instead of 500; `nombre_empresa`, Bogota `localtime`, PDF XML escaping, and CSV/XLS `_safe_cell` formula protection are all in place.
2. From Obs 1.3.1–1.3.3, all `P0-07` backend defects identified by `explorer_m4_2` and `explorer_m4_3` are resolved: `CarritoItemDetailSerializer` hydrates dynamic remaining `cupos_disponibles` and `disponible`; `CarritoView.post`/`patch` support deferred `fecha_reserva=None` for `flexible` tours while enforcing capacity/stock/availability and keeping `compras.py` strict at checkout; `DetalleTourPublico.get` expires past `fijo` tours consistently with `CatalogoTours`.
3. From Obs 1.4.1–1.4.2, tracing every line of `LiquidacionP006Tests` and `CarritoPaquetesTests` against `models.py`, `retiros.py`, `serializers.py`, `views.py`, `vistas_liquidacion.py`, and `urls.py` confirms accurate setup fixtures, exact `Decimal` arithmetic, valid state transitions, and accurate status-code expectations (`201` vs `200` on `update_or_create`).
4. Cross-checking `liquidacion.vue` and `useCatalogo.js` confirms full API contract compatibility between backend and frontend.

---

## 3. Caveats

1. **Django Runtime Absent on Host**: `django` and its third-party packages (`drf`, `openpyxl`, `reportlab`, etc.) are not installed in `/usr/bin/python3` on this sandbox host (`ModuleNotFoundError: No module named 'django'`). Consequently, `manage.py check`, `manage.py makemigrations --check --dry-run`, and `manage.py test autenticacion` could not be executed locally and must run in CI / Docker / target venv.
2. **Adversarial Non-Blocking Findings (Minor Hardening)**:
   - **[Minor] `SolicitudRetiroSerializer` max lengths vs DB `SolicitudRetiro` (`vistas_liquidacion.py:321-338` vs `models.py:600-604`)**: `DictField` allows child strings up to `max_length=150`, whereas `SolicitudRetiro.numero_documento` and `tipo_cuenta` are `CharField(max_length=50)` and `banco`/`cuenta` are `CharField(max_length=100)`. An adversarial API payload sending a 60-char `numero` or 120-char `banco`/`cuenta` passes serializer validation and triggers a PostgreSQL `DataError` (HTTP 500) on `SolicitudRetiro.objects.create(...)`. *(Pre-existing `max_length=150`; non-blocking for M4, recommended to cap `len(datos['numero']) <= 50` and `len(banco/cuenta) <= 100` in `validate()` in M6a.)*
   - **[Minor] Wallet phone check Unicode digits (`vistas_liquidacion.py:333`)**: `datos['cuenta'].isdigit()` accepts non-ASCII Unicode digits (e.g., `'٣٠٠١٢٣٤٥٦٧'`). Adding `datos['cuenta'].isascii()` would harden this further.

---

## 4. Conclusion

**Verdict**: **APPROVE**

- **Summary**: M4 Backend changes (`P0-06` and `P0-07`) across `autenticacion/vistas_liquidacion.py`, `autenticacion/schemas.py`, `autenticacion/serializers.py`, `autenticacion/views.py`, and `autenticacion/tests.py` are complete, consistent with existing tests and frontend contracts, free of integrity violations, and pass all host-runnable static and unit checks (`versionamiento.py check`, `tests` unittest suite, AST parse across 72 backend files, `main` unchanged at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`).
- **Actionable Follow-up**: Execute the Django runtime test suite below in CI/Docker before final milestone gate closure, and optionally include the `SolicitudRetiroSerializer` DB length bounds in `M6a_p1_backend_ops`.

---

## 5. Verification Method

Run the following commands in an environment with project dependencies (`requirements.txt`) installed:
```bash
python3 manage.py check
python3 manage.py makemigrations --check --dry-run
python3 manage.py test autenticacion.tests.SecurityTests autenticacion.tests.ConcurrencyTests autenticacion.tests.LiquidacionP006Tests autenticacion.tests.CarritoPaquetesTests --noinput
python3 manage.py test autenticacion --noinput
python3 scripts/versionamiento.py check
python3 -m unittest discover -s tests -v
git rev-parse main  # must equal 8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7
```
**Files inspected**:
- `autenticacion/vistas_liquidacion.py`
- `autenticacion/schemas.py`
- `autenticacion/serializers.py`
- `autenticacion/views.py`
- `autenticacion/tests.py`
- `autenticacion/compras.py`, `autenticacion/models.py`, `autenticacion/retiros.py`, `autenticacion/urls.py`, `autenticacion/wompi.py`, `autenticacion/operaciones_pedidos.py`

**Invalidation conditions**:
- Any failure in `LiquidacionP006Tests`, `CarritoPaquetesTests`, `SecurityTests`, `ConcurrencyTests`, or `makemigrations --check --dry-run`.
- Any mutation to `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`).
