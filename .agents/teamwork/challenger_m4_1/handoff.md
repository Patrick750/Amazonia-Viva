# Empirical Challenger Handoff Report — `challenger_m4_1` (`M4_liquidacion_catalogo_carrito` Backend)

- **Role**: `challenger_m4_1` (`teamwork_challenger` — `critic`, `specialist`)
- **Milestone**: `M4_liquidacion_catalogo_carrito` (`P0-06` & `P0-07` Backend)
- **Branch**: `docs/mej-005-pagos`
- **Protected Branch (`main`)**: `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (verified untouched)
- **Verdict**: **`CONFIRM`**

---

## 1. Observation

### 1.1 Repository Baseline & Static Checks (Direct Execution)
1. `git branch --show-current`:
   - `docs/mej-005-pagos`
2. `git rev-parse main`:
   - `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`
3. `python3 scripts/versionamiento.py check`:
   - Exited `0`: `Versión consistente: 5.28.1`
4. `python3 -m unittest discover -s tests -v`:
   - Exited `0`: `Ran 22 tests in 2.652s` — `OK`
5. Python `ast.parse` across `amazoniaviva/` and `autenticacion/`:
   - Exited `0`: `AST OK: 72`
6. `python3 manage.py check`:
   - Failed with `ModuleNotFoundError: No module named 'django'` (host `/usr/bin/python3` has no `pip` or Django environment; `requirements.txt` dependencies absent).

### 1.2 Empirical Simulation Harness Execution (`/tmp/challenger_m4_1/`)
Because Django is not installed on the host, 4 standalone AST-extracting empirical verification harnesses were written in `/tmp/challenger_m4_1/` (`test_liquidacion_harness.py`, `test_saldos_movimientos_harness.py`, `test_carrito_p007_harness.py`, `test_tests_cross_check.py`) that compile and execute the exact implemented functions, classes, and state constants from `autenticacion/` against in-memory Django/DRF/ZoneInfo(`America/Bogota`) stubs.

Command run:
`python3 -m unittest discover -s /tmp/challenger_m4_1 -v`
Result:
`Ran 15 tests in 0.113s — OK`

Directly observed empirical results:
1. **`autenticacion/vistas_liquidacion.py` & `autenticacion/schemas.py` (`P0-06`)**:
   - **State classification (`vistas_liquidacion.py:47-57, 269-286`)**: Verified against all `ESTADO_PRODUCTO_CHOICES` and `ESTADO_PAQUETE_CHOICES` extracted from `autenticacion/models.py:499-514`. `ESTADOS_DISPONIBLES` (`["Entregado", "Realizado", "Completado"]`) excludes `'Llegó'`; `ESTADOS_PENDIENTES` includes `'Llegó'`; `ESTADOS_REEMBOLSO` includes `'Reembolso'` and `'Reembolsado'`. All three sets are pairwise disjoint, cover 100% of model choices, and `_get_estados_por_tipo` / `_tipo_movimiento` agree identically on every state.
   - **`_calcular_saldos` (`vistas_liquidacion.py:83-160`)**: Empty-items branch preserves all keys (`saldo_total`, `saldo_comprometido`, `saldo_por_recuperar`, `saldo_disponible`, `saldo_pendiente`, `retiros_realizados` as `Decimal`, plus full `desglose_comision`). In normal branch simulation, `'Llegó'` (`100.25`) goes to `saldo_pendiente` (`92.23`), `'Entregado'` (`200.00`) yields `184.00` net minus `50.00` paid withdrawal = `134.00` `saldo_disponible`, `retiros_realizados == Decimal('50.00')`, and `'Reembolso'` + `'Pendiente'` ventas contribute `0`.
   - **`_safe_cell` (`vistas_liquidacion.py:60-63`)**: Neutralized all 10 adversarial formula payloads (`=`, `+`, `-`, `@`, `\t=`, `\r=`, `'  =1+1'`, `' \t\r\n+cmd'`, `'   -123'`, `'\t@foo'`) while leaving normal strings, empty string, `None`, `float`, and `Decimal` intact.
   - **`'pse'` removal & `RetiroRespuestaSerializer` (`vistas_liquidacion.py:163-171, 406-412`, `schemas.py:44`)**: `'pse'` is completely absent from `_get_metodos_default`, `_tiempo_estimado`, and all AST string constants in `vistas_liquidacion.py`; `RetiroRespuestaSerializer` defines `estimado = serializers.CharField(required=False)`.
   - **`SolicitudRetiroSerializer.validate` (`vistas_liquidacion.py:318-338`)**: Strips whitespace, accepts blank extra keys like `banco: ''` on wallets, rejects missing required fields (`cuenta`, `titular`, `numero` + `banco`, `tipo_cuenta` for `transferencia_bancaria`), rejects invalid 10-digit wallet phones (`300123`, `30012345678`, `300123456a`, `'          '`, `''`), rejects invalid `tipo_cuenta`, and leaves `SolicitarRetiroView` free of `CredentialsThrottle` (preserving `SecurityTests.test_invalid_withdrawals`).
   - **Pagination, ISO dates, TZ, XML escape, `nombre_empresa` (`vistas_liquidacion.py:174-266, 419-625`)**: `MovimientosView.get` raised `ValidationError` on `page=0`, `page=-1`, `page='abc'`, `page=''`, `page_size=0`, `page_size=-5`, `page_size=101`, `page_size='xyz'`, and accepted `page=999, page_size=100`; `_parse_fechas_filtro` rejected `'invalida'`, `'2026-02-30'`, and `fecha_desde > fecha_hasta`; `2026-11-01T02:00:00Z` converted to `2026-10-31T21:00:00-05:00` via `America/Bogota`; `ExportarMovimientosView` uses `nombre_empresa` (zero `nombre_proveedor` references), `timezone.localtime`, and `xml.sax.saxutils.escape` for both `nombre_empresa` and `m["concepto"]`.

2. **`autenticacion/serializers.py`, `autenticacion/views.py`, `autenticacion/compras.py` (`P0-07`)**:
   - **`CarritoItemDetailSerializer` (`serializers.py:791-819`)**: `Meta.fields` includes `'disponible'`. `get_stock` computes remaining `calcular_cupos_disponibles` (`4 - 2 = 2` on `fijo` with `ReservaFecha`, `3` on `flexible` with `None`), and `get_disponible` returns `False` for expired `fijo`, inactive `flexible`, or `producto.disponible=False`.
   - **`CarritoView.post` & `patch` (`views.py:960-1028`)**: Allows `fecha_reserva=None`/blank on `flexible` while enforcing `cantidad <= obj.capacidad`; enforces `fecha_item` (`>= hoy + 7d`) and `calcular_cupos_disponibles` when date is provided or package is `fijo`; rejects non-turista (`403`) on package `post`; deactivates expired `fijo` (`activo=False`) and raises `Http404` on `post`; enforces `producto.disponible`, `producto.stock`, `paquetes.activo`, non-expired `fijo`, and `calcular_cupos_disponibles` on `patch`, while allowing clearing `fecha_reserva` to `None` on `flexible`.
   - **`DetalleTourPublico.get` (`views.py:1049-1060`)**: Deactivates expired `fijo` (`activo=False`, `update_fields=['activo']`) and raises `Http404`.
   - **`autenticacion/compras.py` (`lines 21-33, 85-198`)**: Confirmed untouched by M4; `fecha_item` still strictly rejects `None`, `""`, and `< hoy + 7d` for flexible packages, and `procesar_compra` still calls `fecha_item(obj, it['fecha_reserva'])` and `calcular_cupos_disponibles(obj, fecha) < cantidad` unconditionally.

3. **`autenticacion/tests.py` (`LiquidacionP006Tests`, `CarritoPaquetesTests`)**:
   - Cross-checked all 12 new test methods against `urls.py`, `models.py`, `retiros.py`, `views.py`, `vistas_liquidacion.py`, and `serializers.py`:
     - All URLs (`/api/liquidacion/saldos/`, `/api/liquidacion/movimientos/`, `/api/liquidacion/solicitar-retiro/`, `/api/liquidacion/exportar/`, `/api/carrito/`, `/api/carrito/<int:pk>/`, `/api/catalogo/tours/<int:pk>/`) match `autenticacion/urls.py`.
     - All model fields (`Proveedor.nombre_empresa`, `PaqueteTuristico.tipo_paquete/fecha_realizacion/capacidad/activo`, `Items.fecha_reserva`, `SolicitudRetiro.monto/cuenta/numero_documento`) match `autenticacion/models.py`.
     - `cambiar_estado` sequence `'Pendiente' -> 'Procesando' -> 'Pagado'` matches `autenticacion/retiros.py:13`.
     - Commission math (`100.25 * 0.08 = 8.02` -> `92.23`, `20000.00 * 0.92 = 18400.00`), `update_or_create` status codes (`201` on create, `200` on update), and XLS cell coordinates (`ws['A1']`, `ws['B3']` = row 3 col 2) align with `ExportarMovimientosView._exportar_xls` and `CarritoView.post`.

---

## 2. Logic Chain

1. All 10 `P0-06` and `P0-07` backend changes claimed by `worker_m4_backend` and verified by `reviewer_m4_1` were independently extracted via Python `ast` and executed against deterministic and adversarial inputs in `/tmp/challenger_m4_1/` (15/15 empirical tests passing).
2. No contract breakage, state inconsistency, regression in `autenticacion/compras.py` checkout strictness, or test-fixture mismatch was found across `vistas_liquidacion.py`, `schemas.py`, `serializers.py`, `views.py`, or `tests.py`.
3. Non-blocking findings check (Task 3):
   - **`SolicitudRetiroSerializer` max length vs `SolicitudRetiro` DB fields (`vistas_liquidacion.py:322` vs `models.py:600-604`)**: Empirically confirmed in `test_saldos_movimientos_harness.py` that `DictField` permits child strings up to `max_length=150` while `SolicitudRetiro.numero_documento` and `tipo_cuenta` are `CharField(max_length=50)` and `banco`/`cuenta` are `CharField(max_length=100)`. This `max_length=150` was pre-existing before M4, does not break any M4 `P0-06`/`P0-07` contract or test, and belongs to `M6a_p1_backend_ops` (which already tracks M1–M4 minor carry-forwards in `PROJECT.md:30`).
   - **Unicode digits in wallet `cuenta.isdigit()` (`vistas_liquidacion.py:333`)**: Empirically confirmed `'٣٠٠١٢٣٤٥٦٧'.isdigit()` returns `True`. Non-blocking for M4; adding `.isascii()` is minor hardening for `M6a_p1_backend_ops`.

---

## 3. Caveats

- **Django runtime absent on host**: `/usr/bin/python3` lacks `django`, `rest_framework`, `openpyxl`, and `reportlab`. Therefore, the live Django ORM, PostgreSQL query translations (such as `fecha__date__gte` under `TIME_ZONE='America/Bogota'`), and binary PDF/XLSX rendering inside `LiquidacionP006Tests`, `CarritoPaquetesTests`, `SecurityTests`, and `ConcurrencyTests` could not be executed locally and remain contingent on CI / Docker validation.
- Standalone simulation harnesses reside outside the repo in `/tmp/challenger_m4_1/`; zero repository source files were modified.

---

## 4. Conclusion

**Verdict: `CONFIRM`**

The M4 (`P0-06` and `P0-07`) backend implementation across `autenticacion/vistas_liquidacion.py`, `autenticacion/schemas.py`, `autenticacion/serializers.py`, `autenticacion/views.py`, and `autenticacion/tests.py` passes all host-runnable repo checks and all 15 empirical adversarial simulation tests. The two minor hardening observations (`SolicitudRetiroSerializer` length bounds vs DB columns and `.isascii()` on wallet digits) do not affect M4 correctness and belong to `M6a_p1_backend_ops`.

---

## 5. Verification Method

Run in the repository root (and CI/Docker with `requirements.txt` installed):
```bash
git branch --show-current  # docs/mej-005-pagos
git rev-parse main         # must equal 8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7
python3 scripts/versionamiento.py check
python3 -m unittest discover -s tests -v
python3 -m unittest discover -s /tmp/challenger_m4_1 -v
# In Django runtime (CI / Docker):
python3 manage.py check
python3 manage.py makemigrations --check --dry-run
python3 manage.py test autenticacion.tests.LiquidacionP006Tests autenticacion.tests.CarritoPaquetesTests autenticacion.tests.SecurityTests autenticacion.tests.ConcurrencyTests --noinput
python3 manage.py test autenticacion --noinput
```

**Invalidation conditions**:
- Any failure in `LiquidacionP006Tests`, `CarritoPaquetesTests`, `SecurityTests`, `ConcurrencyTests`, `manage.py check`, or `makemigrations --check --dry-run` in the Django runtime.
- Any modification to `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`).
