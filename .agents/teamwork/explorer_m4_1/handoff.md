# Investigation Handoff Report — `P0-06` (Liquidación & Retiros)

- **Agent**: `explorer_m4_1` (`teamwork_explorer`)
- **Milestone**: `M4_liquidacion_catalogo_carrito`
- **Target**: `P0-06` (`autenticacion/vistas_liquidacion.py`, `autenticacion/schemas.py`, `autenticacion/tests.py`, `frontend_project/src/views/liquidacion.vue`)
- **Core Summary**: Verified **10 backend defects** (`vistas_liquidacion.py`, `schemas.py`) and **9 frontend defects** (`liquidacion.vue`) breaking withdrawal creation (100x decimal bug + missing required fields + DRF error extraction + blank `DictField` keys), corrupting available balance and movement classification (`'Llegó'` premature release, `'Reembolso'` omitted in `_tipo_movimiento`), exposing `'pse'` despite serializer rejection, crashing with HTTP 500 on pagination/dates/PDF XML/wrong attribute `nombre_proveedor`, and formatting timestamps in UTC/browser-local instead of `America/Bogota`. No modifications were made to source files or `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`).

---

## 1. Observation

### 1.1 Backend (`autenticacion/vistas_liquidacion.py`, `autenticacion/schemas.py`, `autenticacion/models.py`, `autenticacion/urls.py`, `autenticacion/tests.py`)

1. **Balance state classification (`autenticacion/vistas_liquidacion.py:76-97`)**:
   - Line 77: `estados_disponibles = ["Entregado", "Llegó", "Realizado", "Completado"]`
   - Line 78: `estados_pendientes = ["Confirmado", "Enviado", "En Tránsito", "Pendiente de Empaque", "Procesando", "Pendiente"]`
   - Confirmed in `autenticacion/operaciones_pedidos.py:28-30`:
     `transiciones = {'Pendiente de Empaque': {'Enviado', 'Cancelado', 'Rechazado'}, 'Enviado': {'En Tránsito'}, 'En Tránsito': {'Llegó'}, 'Llegó': {'Entregado'}, 'Entregado': {'Devuelto'}}`
   - Confirmed in `autenticacion/models.py:499-514`:
     - `ESTADO_PRODUCTO_CHOICES`: `'Pendiente de Empaque'`, `'Enviado'`, `'Cancelado'`, `'Reembolsado'`, `'En Tránsito'`, `'Llegó'`, `'Entregado'`, `'Devuelto'`.
     - `ESTADO_PAQUETE_CHOICES`: `'Confirmado'`, `'Cancelado'`, `'Rechazado'`, `'Reembolso'`.
   - Confirmed in `autenticacion/views.py:1735` & `autenticacion/vistas_experiencias.py:38,247`: tour details transition `'Confirmado' -> 'Realizado'`.
   - Confirmed in `autenticacion/compras.py:189`: pending orders start at `'Pendiente de Pago'`, and `qs_items` at `vistas_liquidacion.py:81,152,154` filters `venta__estado_pago='Pagado'`.
   - **Finding**: `'Llegó'` is prematurely included in `estados_disponibles` and is **absent** from `estados_pendientes`. Removing `'Llegó'` from `estados_disponibles` without adding it to `estados_pendientes` would cause items in `'Llegó'` to vanish from both `saldo_disponible` and `saldo_pendiente`.

2. **Refund & movement state mapping (`autenticacion/vistas_liquidacion.py:218-235` vs `autenticacion/wompi.py:174-177`)**:
   - `wompi.py:174,177` (M3 fix): on `VOIDED`, product details get `detalle.estado = 'Reembolsado'` and package details get `detalle.estado = 'Reembolso'`.
   - `vistas_liquidacion.py:218-225` (`_get_estados_por_tipo`):
     - `ingreso`: `["Entregado", "Llegó", "Realizado", "Completado"]` (includes `"Llegó"`).
     - `reembolso`: `["Cancelado", "Reembolsado", "Devuelto", "Rechazado", "Reembolso"]`.
     - `pendiente`: `["Confirmado", "Enviado", "En Tránsito", "Pendiente de Empaque", "Procesando", "Pendiente"]` (missing `"Llegó"`).
   - `vistas_liquidacion.py:227-234` (`_tipo_movimiento`):
     - `ingreso = ["Completado", "Confirmado", "Realizado", "Enviado", "Entregado", "Llegó"]` (classifies `"Confirmado"`, `"Enviado"`, `"Llegó"` as `"ingreso"`, contradicting `_get_estados_por_tipo("pendiente")`!).
     - `reembolso = ["Cancelado", "Reembolsado", "Devuelto", "Rechazado"]` (**omits `"Reembolso"`**, so package refunds fall through to `return "pendiente"`!).

3. **Payout methods & `'pse'` (`autenticacion/vistas_liquidacion.py:128-138, 268, 331-338`)**:
   - `_get_metodos_default()` (`128-138`) returns `{"id": "pse", "nombre": "PSE", ...}` and `_tiempo_estimado()` (`331-338`) includes `"pse": "1-2 días hábiles"`.
   - `SolicitudRetiroSerializer.metodo` (`268`) only allows `choices=['transferencia_bancaria', 'nequi', 'daviplata']`.

4. **Missing response keys & `DictField` blank rejection (`autenticacion/vistas_liquidacion.py:68-125, 266-308`, `autenticacion/schemas.py:37-43`)**:
   - `_calcular_saldos()` (`108-125`) does NOT return `"retiros_realizados"` (referenced at `liquidacion.vue:336`). Moreover, its early-return empty branch (`68-74`) omits `"saldo_comprometido"`, `"saldo_por_recuperar"`, `"retiros_realizados"`, and omits `porcentaje`, `descripcion`, `total` inside `desglose_comision`. Note `tests.py:330,336,347` asserts `_calcular_saldos(...)['saldo_disponible'] == Decimal('42.23')` / `Decimal('92.23')`, so `saldo_disponible` (and related `Decimal` balance fields) must remain `Decimal` in `_calcular_saldos`.
   - `SolicitarRetiroView.post()` (`306-308`) does NOT call `_tiempo_estimado(solicitud.metodo)` and omits `'estimado'` from the JSON response (referenced at `liquidacion.vue:733`). `RetiroRespuestaSerializer` (`autenticacion/schemas.py:37-43`) also lacks `estimado`.
   - `SolicitudRetiroSerializer.datos_bancarios` (`269`) is `serializers.DictField(child=serializers.CharField(max_length=150), allow_empty=False)`. In DRF, `CharField` defaults to `allow_blank=False`, so any extra blank key (such as `'banco': ''` sent by a Nequi/Daviplata form) triggers an immediate blank-field `ValidationError` before `validate()`. Also `validate()` (`278`) checks `datos['cuenta'].isdigit()` without `.strip()`.

5. **Company display name (`autenticacion/vistas_liquidacion.py:383-390`, `autenticacion/models.py:27,46`)**:
   - Line 389: `nombre_empresa = getattr(empresa, 'nombre_proveedor', 'Proveedor Sin Nombre')`.
   - `Proveedor` (`models.py:45-46`) defines `nombre_empresa`, NOT `nombre_proveedor`.

6. **Pagination & date filter bounds (`autenticacion/vistas_liquidacion.py:141-175, 345-360`)**:
   - Lines 346-347: `page = int(request.query_params.get("page", 1))` and `page_size = int(request.query_params.get("page_size", 15))` have zero error/bounds checking:
     - Non-integer -> `ValueError` (HTTP 500).
     - `page <= 0` -> negative slice `qs_ventas[offset: offset + page_size]` -> Django `AssertionError` (HTTP 500).
     - `page_size == 0` -> `ZeroDivisionError` at line 173 (HTTP 500).
     - `page_size < 0` or huge `page_size` -> negative slice or memory exhaustion.
   - Lines 160-163: `qs_ventas.filter(fecha__date__gte=filtro_fecha_desde)` without `date.fromisoformat` validation raises `django.core.exceptions.ValidationError` (unhandled by DRF -> HTTP 500) on malformed dates.
   - Line 192: `res_items.first().estado` lacks deterministic ordering.

7. **PDF XML escaping & Excel/CSV formula safety (`autenticacion/vistas_liquidacion.py:405-417, 432-453, 484-495`)**:
   - Line 485: `Paragraph(f"<b>Empresa:</b> {nombre_empresa}", styles['Normal'])` and line 493: `Paragraph(m["concepto"], styles['Normal'])` do NOT escape XML entities (`&`, `<`, `>`), causing ReportLab to crash with HTTP 500 if `nombre_empresa` / `nombre_agencia` contains `&` or `<`.
   - Line 432: `ws['A1'] = f"Reporte de Movimientos - {nombre_empresa}"` and CSV/XLS string cells lack formula-injection neutralization (`=`, `+`, `-`, `@`, `\t`, `\r`).

8. **Timezone `America/Bogota` (`autenticacion/vistas_liquidacion.py:197, 308, 323, 419, 450, 472, 486, 493, 522`)**:
   - `settings.py:243,253` has `TIME_ZONE = 'America/Bogota'`, `USE_TZ = True`.
   - Lines 419, 472, 486, 522 call `timezone.now().strftime(...)` (formats **UTC** instead of Colombia time!).
   - Line 197 (`_build_movimientos`): `"fecha": v.fecha.isoformat()` returns UTC (`+00:00`). Then lines 450 (`_exportar_xls`) and 493 (`_exportar_pdf`) slice `m["fecha"][:10]`, which shifts purchases made between 19:00 and 23:59 COT to the **next calendar day** (e.g., `2026-10-31 21:00 COT` -> `2026-11-01`). Lines 308 and 323 also serialize UTC `isoformat()`. Using `timezone.localtime(...)` fixes both timestamps and `[:10]` date slicing.

9. **Flags, throttling, locks, URLs & models**:
   - `ALLOW_WITHDRAWALS` (`vistas_liquidacion.py:290-291`) returns HTTP 503 `'Los retiros están suspendidos.'` when `False` (tested in `tests.py:363-366`).
   - `SolicitarRetiroView` (`295-299`) locks `Usuario.objects.select_for_update().get(pk=request.user.pk)` inside `transaction.atomic()` (tested in `tests.py:600-608`).
   - Do **not** add `CredentialsThrottle` (`5/min`) to `SolicitarRetiroView` because `tests.py:352-360` makes 9 rapid sequential POST requests in `test_invalid_withdrawals`.
   - `autenticacion/urls.py:106-110` already routes all 5 endpoints matching frontend paths.
   - `autenticacion/models.py:596-632` (`SolicitudRetiro`, `CambioEstadoRetiro`) already has `PROTECT`, `CheckConstraint(monto__gt=0)`, and indexes; no migration needed in M4 (migrations `0022+` belong to M5 per `PROJECT.md:12,53`).

---

### 1.2 Frontend (`frontend_project/src/views/liquidacion.vue` & `frontend_project/src/utils/fechaColombia.js`)

1. **100x decimal bug (`liquidacion.vue:119-122, 137, 746-753`)**:
   - `<input v-model="retiroMonto" type="number" ... />` (`746-753`, missing `step="0.01"`) yields `.`-decimal strings like `"10000.50"`, then `montoParsed` (`120`) runs `String(retiroMonto.value).replace(/\./g, '').replace(',', '.')`, sending `1000050` (100x)!
2. **Missing & misbound payout method fields (`liquidacion.vue:27, 109, 136-140, 785-803`)**:
   - `transferencia_bancaria` (`785-796`) includes `banco`, `cuenta`, `tipo_cuenta`, `titular`, **omits `numero`** (titular document number required by `vistas_liquidacion.py:273`).
   - `nequi` / `daviplata` (`799-802`) renders only one input bound to `retiroDatos.numero` (`placeholder="+57 300 000 0000"`), **omitting `cuenta` (10-digit cellphone) and `titular`** and sending phone in `numero`.
   - Line 139 sends the entire `retiroDatos.value` object including blank `banco: ''` for Nequi/Daviplata.
   - `confirmarRetiro` (`124-134`) performs no validation on `banco`, `cuenta`, `tipo_cuenta`, `titular`, `numero`, 10-digit cellphone format, `<= 2` decimals, or `montoParsed <= saldo_disponible`.
3. **Response keys & error handling (`liquidacion.vue:53, 74, 86, 148, 182, 336, 733`)**:
   - Line 336 reads `saldos.retiros_realizados` (previously omitted by backend).
   - Line 733 reads `retiroExito.estimado` (previously omitted by backend).
   - Line 148 reads `e.response?.data?.error` only — misses DRF dict/list validation errors like `{'datos_bancarios': ['...']}` or `{'monto': ['...']}` or `{'error': ['...']}`.
   - Lines 74, 86, 182 silence errors (`console.error` only) with no UI error feedback.
4. **Withdrawals history status & `'pse'` fallback (`liquidacion.vue:213, 600-659, 612, 647, 775`)**:
   - `RetirosView` returns `r.estado`, but neither the mobile card (`600-626`) nor desktop table (`629-659`) renders `r.estado`.
   - Lines `213, 612, 647, 775` reference `metodoIconos.pse` as fallback (`metodoIconos.pse` must be removed; fallback to `metodoIconos.transferencia_bancaria`).
5. **Timezone `America/Bogota` (`liquidacion.vue:40-43, 178`)**:
   - `formatFecha` (`40-43`) uses `new Intl.DateTimeFormat('es-CO', ...)` without `timeZone: 'America/Bogota'`, instead of importing `formatearFechaHoraColombia` from `@/utils/fechaColombia`.
   - Line 178 uses `new Date().toISOString().slice(0, 10)` (UTC date) instead of `hoyEnColombia()`.
6. **Currency formatting & pagination/UX (`liquidacion.vue:37-38, 142-146, 413, 565`)**:
   - `COP` (`37-38`) sets `maximumFractionDigits: 0`, rounding fractional centavos like `92.23` to `$92` while backend operates to 2 decimals.
   - Line 565 `v-for="p in Math.min(paginacion.total_pages, 5)"` prevents navigating to pages `> 5`.
   - Line 413 export dropdown is hover-only (`sm:group-hover/export:visible`), inaccessible by keyboard.
   - Line 142-146 waits 3.5s before calling `cargarSaldos()` and `cargarRetiros()`, and doesn't clear the timer if closed early.

---

## 2. Logic Chain

1. Every withdrawal submitted from `liquidacion.vue` fails with HTTP 400 (Obs 1.2.2) because `transferencia_bancaria` omits `numero`, `nequi`/`daviplata` omit `cuenta` & `titular` and put the phone into `numero`, and `retiroDatos` sends empty `banco: ''` to a DRF `DictField` where `allow_blank=False` (Obs 1.1.4). Even if fields were filled, any decimal `.50` is multiplied by 100x by `.replace(/\./g, '')` (Obs 1.2.1), and DRF field errors are swallowed into a generic message (Obs 1.2.3).
2. On the backend, sellers can prematurely withdraw funds for products in `'Llegó'` before customer delivery `'Entregado'`, while `'Llegó'` is absent from `estados_pendientes` (Obs 1.1.1). Package `VOIDED` refunds (`'Reembolso'`) are misclassified as `'pendiente'` in `_tipo_movimiento`, and `'Confirmado'`/`'Enviado'` are inconsistently classified between `_get_estados_por_tipo` and `_tipo_movimiento` (Obs 1.1.2).
3. Listing `'pse'` in `_get_metodos_default()` exposes a selectable UI button that `SolicitudRetiroSerializer` rejects with 400 (Obs 1.1.3).
4. Missing `retiros_realizados` and `estimado` keys leave the "Dinero Retirado" card and modal "Tiempo estimado" empty (Obs 1.1.4, 1.2.3).
5. Unvalidated pagination/date params, unescaped PDF `Paragraph` XML (`nombre_empresa` via wrong attribute `nombre_proveedor`), and UTC `strftime` / `[:10]` slicing cause HTTP 500 crashes and off-by-one-day dates in Colombia evening hours (Obs 1.1.5–1.1.8, 1.2.5).

---

## 3. Caveats

1. **Lazy `'Confirmado' -> 'Realizado'` transition**: `_calcular_saldos` reads `Detalles_Venta.estado` directly (read-only). Tour details stay `'Confirmado'` until `MisReservasView`, `ExperienciasDashboardView`, or `MisExperienciasTuristaView` is visited after `ReservaFecha.fecha < hoy`, or until a scheduler updates them. Leaving `_calcular_saldos` side-effect-free avoids mutating DB rows inside a `GET` endpoint.
2. **Host environment**: `django`, `node`/`npm`, and `docker` are not installed on this sandbox host (`INFORME_DIAGNOSTICO.md:45`), so runtime test execution must run in CI / Docker / target dev environment.
3. **`P0-07` out of scope for this report**: Per dispatch, this investigation scopes strictly to `P0-06` (`vistas_liquidacion.py`, `schemas.py`, `tests.py`, `liquidacion.vue`).

---

## 4. Conclusion — Disjoint File-by-File Change Specifications & Test Cases

### Track A — Backend Worker (`autenticacion/vistas_liquidacion.py`, `autenticacion/schemas.py`, `autenticacion/tests.py`)

#### File 1: `autenticacion/vistas_liquidacion.py`
1. **Shared status constants** (top of module):
   - `ESTADOS_DISPONIBLES = ["Entregado", "Realizado", "Completado"]` *(excludes `"Llegó"`)*
   - `ESTADOS_PENDIENTES = ["Confirmado", "Enviado", "En Tránsito", "Llegó", "Pendiente de Empaque", "Procesando", "Pendiente"]` *(includes `"Llegó"`)*
   - `ESTADOS_REEMBOLSO = ["Cancelado", "Reembolsado", "Devuelto", "Rechazado", "Reembolso"]` *(includes `"Reembolso"`)*
   - `RETIRO_METODOS = (...)`: remove `"pse"` from `_get_metodos_default()` (`128-138`) and `_tiempo_estimado()` (`331-338`).
2. **`_calcular_saldos(user)` (`63-125`)**:
   - Add `retiros_pagados = SolicitudRetiro.objects.filter(usuario=user, estado='Pagado').aggregate(total=Sum('monto'))['total'] or Decimal('0')` (or if `not empresa or not item_ids`, still return `retiros_realizados: Decimal('0')`, `saldo_comprometido: Decimal('0')`, `saldo_por_recuperar: Decimal('0')` and full `desglose_comision` keys `{porcentaje, descripcion, sobre_completado, sobre_pendiente, total}`).
   - Keep `saldo_total`, `saldo_comprometido`, `saldo_por_recuperar`, `saldo_disponible`, `saldo_pendiente` as `Decimal` (preserves `tests.py:330,336,347`!). Return `"retiros_realizados": retiros_pagados` (as `Decimal`, DRF serializes cleanly to decimal string/number, and `Decimal('0') == 0`).
   - Use `ESTADOS_DISPONIBLES` and `ESTADOS_PENDIENTES` in lines 93-96.
3. **`_get_estados_por_tipo` & `_tipo_movimiento` (`218-235`)**:
   - `_get_estados_por_tipo`: `"ingreso"` -> `ESTADOS_DISPONIBLES`, `"reembolso"` -> `ESTADOS_REEMBOLSO`, `"pendiente"` -> `ESTADOS_PENDIENTES`.
   - `_tipo_movimiento(estado)`: if `estado in ESTADOS_DISPONIBLES` -> `"ingreso"`; if `estado in ESTADOS_REEMBOLSO` -> `"reembolso"`; if `estado in ESTADOS_PENDIENTES` -> `"pendiente"`; default `"pendiente"`.
4. **`_build_movimientos` (`141-215`) & `MovimientosView` (`341-360`)**:
   - Parse `page` and `page_size` in `MovimientosView.get` inside `try/except (ValueError, TypeError)`: reject non-integers, `page < 1`, `page_size < 1`, or `page_size > 100` with DRF `ValidationError({'error': 'Parámetros de paginación inválidos.'})` (HTTP 400).
   - Validate `fecha_desde` and `fecha_hasta` with `date.fromisoformat(...)` (and `fecha_desde <= fecha_hasta` if both present); raise `ValidationError({'error': 'Formato de fecha inválido (YYYY-MM-DD).'})` (HTTP 400) on invalid input (apply same date validation in `ExportarMovimientosView.get`).
   - In `_build_movimientos`, defensively guard `page = max(1, int(page))` and `page_size = max(1, int(page_size))`; when `page > total_pages`, `ventas_page` slice naturally yields `[]` (HTTP 200, `movimientos: []`, `pagination` valid). Use `res_items.order_by('id').first().estado`.
   - Use `timezone.localtime(v.fecha).isoformat()` at line 197 (so `m["fecha"][:10]` in XLS/PDF uses `America/Bogota` calendar date!).
5. **`SolicitudRetiroSerializer` & `SolicitarRetiroView` & `RetirosView` (`266-330`)**:
   - `datos_bancarios = serializers.DictField(child=serializers.CharField(max_length=150, allow_blank=True), allow_empty=False)` (`269`).
   - In `validate()`: strip values (`str(datos.get(k, '')).strip()`), verify `requeridos = ['cuenta', 'titular', 'numero']` (+ `['banco', 'tipo_cuenta']` if `'transferencia_bancaria'`), verify `cuenta.isdigit() and len(cuenta) == 10` for `nequi`/`daviplata` using stripped `cuenta`, and `tipo_cuenta in ['ahorros', 'corriente']` for `transferencia_bancaria`.
   - In `SolicitarRetiroView.post`: persist stripped values into `SolicitudRetiro`; use `timezone.localtime(solicitud.fecha_solicitud).isoformat()`; include `'estimado': _tiempo_estimado(solicitud.metodo)` in the 201 response.
   - In `RetirosView.get`: use `timezone.localtime(r.fecha_solicitud).isoformat()`.
6. **`ExportarMovimientosView` (`363-526`)**:
   - Line 386-389: fix `getattr(empresa, 'nombre_agencia', None) or request.user.first_name or request.user.username or 'Agencia Sin Nombre'` and `getattr(empresa, 'nombre_empresa', None) or request.user.first_name or request.user.username or 'Proveedor Sin Nombre'` (fixes `nombre_proveedor` bug).
   - Import `from datetime import date` and `from xml.sax.saxutils import escape`.
   - Lines 419, 472, 486, 522: replace `timezone.now().strftime(...)` with `timezone.localtime().strftime(...)`.
   - Lines 485, 493 (and all dynamic strings in `Paragraph(...)` in `_exportar_pdf`): wrap with `escape(str(...))`.
   - Add small `_safe_cell(val)` helper for CSV/XLS string cells (prefixes `'` if `isinstance(val, str)` and `val.lstrip().startswith(('=', '+', '-', '@', '\t', '\r'))`) and apply to `nombre_empresa`, `concepto`, `estado`, `referencia`.

#### File 2: `autenticacion/schemas.py`
- Update `RetiroRespuestaSerializer` (`37-43`): add `estimado = serializers.CharField(required=False)`.

#### File 3: `autenticacion/tests.py`
Add a dedicated `LiquidacionP006Tests(TestCase)` class covering:
1. `test_saldos_excludes_llego_and_keeps_it_in_pendiente`: product in `'Llegó'` is counted in `saldo_pendiente` (`92.23`) and `saldo_disponible == 0`; transitioning `'Llegó' -> 'Entregado'` moves `92.23` into `saldo_disponible`.
2. `test_reembolso_y_reembolsado_no_aportan_saldo_y_clasifican_como_reembolso`: package with `'Reembolso'` (`wompi.py` `VOIDED`) and product with `'Reembolsado'`/`'Devuelto'` contribute `0` to `saldo_disponible`/`saldo_pendiente`, and `/api/liquidacion/movimientos/?tipo=reembolso` returns both with `m['tipo'] == 'reembolso'`.
3. `test_metodos_retiro_excludes_pse_and_rejects_pse_post`: `GET /api/liquidacion/saldos/` returns `['transferencia_bancaria', 'nequi', 'daviplata']` without `'pse'`; `POST /api/liquidacion/solicitar-retiro/` with `metodo='pse'` returns `400`.
4. `test_retiro_decimal_y_campos_transferencia_y_billetera`:
   - Decimal withdrawal `'10000.50'` (on sufficient balance) stores `Decimal('10000.50')` (NOT `1000050`), returns `201` with `'estimado'`, and updates `retiros_realizados` after operator marks `'Pagado'`.
   - `nequi`/`daviplata` succeeds even if extra blank `'banco': ''` key is omitted or blank, fails `400` without `cuenta`/`titular`/`numero` or non-10-digit cellphone; `transferencia_bancaria` succeeds with all 5 fields and fails `400` without `numero`.
5. `test_movimientos_paginacion_bounds_y_fechas_invalidas`: `page=0`, `page=-1`, `page=abc`, `page_size=0`, `page_size=-5`, `page_size=101`, `fecha_desde=invalida` all return `400` (never `500`); `page=999` returns `200` with `movimientos: []`.
6. `test_exportar_pdf_xml_escape_nombre_empresa_y_bogota_tz`: `Proveedor` with `nombre_empresa='Artesanías & Selva <Amazonas>'` and a sale at `2026-11-01 02:00 UTC` (`2026-10-31 21:00 COT`):
   - `GET /api/liquidacion/exportar/?formato=pdf` returns `200` (`application/pdf`) without crashing on `&`/`<` and renders Bogota date `2026-10-31` in XLS/CSV/PDF, and `exportar/?formato=xls` returns `200` with `nombre_empresa` in title cell `A1`.

---

### Track B — Frontend Worker (`frontend_project/src/views/liquidacion.vue`)

1. **Timezone utilities (`liquidacion.vue:1-4, 40-43, 178`)**:
   - Import `{ formatearFechaHoraColombia, hoyEnColombia }` from `'@/utils/fechaColombia'`.
   - Replace `formatFecha` body with `return formatearFechaHoraColombia(iso);`.
   - Line 178: replace `new Date().toISOString().slice(0, 10)` with `hoyEnColombia()`.
2. **Currency formatting `COP` (`liquidacion.vue:37-38`)**:
   - Use `Number(v) || 0` and `{ style: 'currency', currency: 'COP', minimumFractionDigits: 0, maximumFractionDigits: 2 }` so decimal amounts (e.g. `10000.50`, `92.23`) are never silently rounded away.
3. **Fix 100x decimal bug & input (`liquidacion.vue:119-122, 746-753`)**:
   - On `<input v-model="retiroMonto" type="number" step="0.01" min="0.01" :max="saldos?.saldo_disponible" ... />`:
   - Parse `montoParsed` safely without deleting decimal `.`! If string contains `,` and `.` (e.g., `"10.000,50"`), normalize `raw.replace(/\./g, '').replace(',', '.')`; if string contains only `,`, replace `,` with `.`; otherwise keep `.` as decimal separator (`Number(raw)`). Validate `Number.isFinite(val) && val > 0` and `Math.round(val * 100) / 100 === val` (max 2 decimals).
   - Send `monto: montoParsed.value.toFixed(2)` (or numeric rounded to 2 decimals) in `axios.post('api/liquidacion/solicitar-retiro/', ...)`.
4. **Fix payout method form fields & payload (`liquidacion.vue:27, 109, 124-140, 762-803`)**:
   - Add `retiroDatos.numero` input (`Número de documento (CC / NIT)`) to `transferencia_bancaria` (`785-796`).
   - Replace the single input in `nequi` / `daviplata` (`799-802`) with 3 inputs:
     - `retiroDatos.cuenta` (`Celular de 10 dígitos (ej. 3001234567)`, `maxlength="10"`, `inputmode="numeric"`)
     - `retiroDatos.titular` (`Nombre completo del titular`)
     - `retiroDatos.numero` (`Número de documento (CC / NIT)`)
   - When selecting a method (`@click="seleccionarMetodo(m.id)"`), clear method-specific `cuenta` if switching between bank and digital wallet (and default `tipo_cuenta` to `'ahorros'`).
   - Validate all required fields client-side in `confirmarRetiro()` before POST (positive amount, `<= saldo_disponible`, method selected, non-empty `titular` & `numero`, 10-digit `/^\d{10}$/` `cuenta` for Nequi/Daviplata, non-empty `banco`, `cuenta`, `tipo_cuenta` for bank transfer).
   - Build clean `datos_bancarios` payload with ONLY the keys for the selected method, `.trim()`med.
5. **Fix response keys, error surfacing, retiros status, pagination & export UX**:
   - Card `"Dinero Retirado"` (`336`): render `COP(saldos.retiros_realizados ?? 0)` and show `En proceso: {{ COP(Math.max(0, Number(saldos.saldo_comprometido || 0) - Number(saldos.retiros_realizados || 0))) }}` when `saldo_comprometido > retiros_realizados`.
   - Modal success (`733`): render `{{ retiroExito.estimado || '3-5 días hábiles' }}`.
   - Refresh `cargarSaldos()` and `cargarRetiros()` immediately on `solicitar-retiro/` 201 (and clear `setTimeout` on `cerrarRetiro()` / `onUnmounted()`).
   - Add `extraerError(e, fallback)` helper to parse DRF dict/array error responses (`error`, `detail`, `datos_bancarios`, `monto`, `metodo`) into `retiroError`.
   - Add visible error states `errorMovs`, `errorRetiros`, `errorExport` instead of `console.error` only.
   - Render `r.estado` badge in both mobile (`600-626`) and desktop (`629-659`) withdrawal history views; remove `pse` from `metodoIconos` (`213`) and fallback to `metodoIconos.transferencia_bancaria`.
   - Fix pagination (`565`) to use a sliding window of up to 5 pages centered on `paginacion.page` so pages `> 5` are directly clickable.
   - Make desktop export dropdown click/keyboard-accessible (not hover-only).

---

## 5. Verification Method

1. **Backend checks & tests** (in an environment with Python + Django dependencies installed):
   ```bash
   python manage.py check
   python manage.py makemigrations --check --dry-run
   python manage.py test autenticacion.tests.SecurityTests autenticacion.tests.ConcurrencyTests autenticacion.tests.LiquidacionP006Tests --noinput
   python manage.py test autenticacion --noinput
   python scripts/versionamiento.py check
   ```
   - **Invalidation**: Any failure in `SecurityTests.test_withdrawal_*`, `LiquidacionP006Tests`, or `makemigrations --check` (no unexpected schema drift expected in M4).
2. **Frontend build & static inspection**:
   ```bash
   cd frontend_project && npm ci && npm run build
   ```
   - Inspect `frontend_project/src/views/liquidacion.vue` to verify: zero `.replace(/\./g, '')` on numeric inputs, zero `pse` references, `fechaColombia.js` imported, all 5/3 fields bound and validated per method, and error banners rendered.
3. **Protected branch & repo cleanliness check**:
   ```bash
   git rev-parse main   # must remain 8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7
   ```
