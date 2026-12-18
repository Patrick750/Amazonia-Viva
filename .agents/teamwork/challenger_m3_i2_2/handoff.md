# Handoff Report — `challenger_m3_i2_2` (`M3_checkout_wompi_tz` Iteration 2)

**Verdict**: **CONFIRM**

---

## 1. Observation

### 1.1 Operational & Repository Checks (Executed Directly)
- **`python3 scripts/versionamiento.py check`**:
  - Exit `0`: `Versión consistente: 5.28.1`.
- **`python3 -m unittest discover -s tests -v`**:
  - Exit `0`: `Ran 22 tests in 6.065s` — `OK`.
- **`git rev-parse main` & `git rev-parse --abbrev-ref HEAD`**:
  - `main`: `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (untouched).
  - `HEAD`: `docs/mej-005-pagos`.
- **Runtime availability check (`which python3 node npm`)**:
  - `/usr/bin/python3` (`Python 3.14.9`) present; `node` and `npm` absent in PATH (`/usr/bin/node`, `/usr/bin/npm` not installed).
- **Full Python AST check (`amazoniaviva/**/*.py` + `autenticacion/**/*.py`)**:
  - All `72` Python files parsed cleanly with `ast.parse`.

### 1.2 Backend `Pagado` Filtering & `America/Bogota` TZ Checks
Executed AST + regex inspection across:
- `autenticacion/views.py`
- `autenticacion/vistas_reportes.py`
- `autenticacion/vistas_experiencias.py`
- `autenticacion/vistas_recorridos.py`
- `autenticacion/serializers.py`
- `autenticacion/serializers_productos.py`

Observed results:
1. **`Pagado` filtering across listings, exports, KPIs, ratings, and experience endpoints**:
   - `autenticacion/views.py`:
     - `PaquetesTuristicos` (`268`), `CatalogoTours` (`649-650`), `CatalogoProductos` (`802-803`), `DashboardKPIsView._get_agencia_kpis` (`1087, 1104-1108, 1188`), `DashboardKPIsView._get_proveedor_kpis` (`1229, 1252-1256`), `MisReservasView` (`1671-1675`), `GestionLogisticaAgenciaAPIView` (`1860-1870, 2010-2014`), `GestionLogisticaProveedorAPIView` (`2066-2069`), `MisProductosTuristaView` (`2266-2271`): all filter `venta__estado_pago='Pagado'` (or SQL `v.estado_pago = 'Pagado'`).
     - Secondary queries in `MisReservasView` (`1696`, `1702`, `1802`) and `GestionLogisticaAgenciaAPIView` (`2017`) operate strictly on IDs/objects already filtered by `venta__estado_pago='Pagado'`.
     - `GestionAnularSalidaAgenciaAPIView` (`2384-2390`) filters `Detalles_Venta` by `estado='Confirmado'` and delegates to `cancelar_tour` (`operaciones_pedidos.py:58`), which rejects any `estado_pago not in ('Pagado', 'Simulado')`.
     - Capacity hold queries (`PaquetesTuristicos:273`, `CatalogoTours:655`, `calcular_cupos_disponibles` in `serializers.py:29-35`, `SerializersPaquetes.get_cupos_disponibles` in `serializers.py:394-397`) intentionally include `venta__estado__in=['Completado', 'Pendiente']` so active 30-minute pending checkouts reserve capacity until confirmed or released to `Cancelado`/`Fallido`.
   - `autenticacion/vistas_reportes.py`:
     - `ExportarManifiestoAgenciaAPIView` (`41-64`), `ExportarDespachoProveedorAPIView` (`161-220`), `ExportarVentasGlobalesMensualAPIView` (`313-322`): all filter `venta__estado_pago='Pagado'`.
   - `autenticacion/vistas_experiencias.py`:
     - `ExperienciasDashboardView` (`30-46`), `DetalleFeedbackView` (`149-174`, `203-220`), `MisExperienciasTuristaView` (`238-256`): all filter `venta__estado_pago='Pagado'`. Secondary `ReservaFecha` lookups (`36, 51, 245, 265`) and `ExperienciaCalificacion.objects.update_or_create` (`183`) operate strictly on the `Pagado`-filtered `Detalles_Venta`.
   - `autenticacion/vistas_recorridos.py`:
     - `reserva_habilitada` (`107-114`) and `RecorridosHabilitadosTuristaView` (`289-300`) both require `venta__estado='Completado', venta__estado_pago='Pagado', estado='Confirmado'` before matching `ReservaFecha` for `hoy`.
   - `autenticacion/serializers.py` & `autenticacion/serializers_productos.py`:
     - `SerializersPaquetes.get_reservas_totales` (`372`), `SerializerCatalogoTour.get_reservas_totales` (`441`) & `get_num_calificaciones` (`461-464`), `SerializerCatalogoProducto.get_ventas_totales` (`513`) & `get_num_calificaciones` (`533-536`), `SerializerDetalleProducto.get_ventas_totales` (`583`) & `get_num_calificaciones` (`591-594`), `SerializerDetalleTour.get_reservas_totales` (`816`), `ProductoSerializer.get_ventas_totales` (`serializers_productos.py:54`) & `get_num_calificaciones` (`serializers_productos.py:62-65`): all filter `venta__estado_pago='Pagado'`.
2. **`America/Bogota` timezone handling**:
   - `amazoniaviva/settings.py:243,246,253`: `TIME_ZONE = 'America/Bogota'`, `RECORRIDOS_ZONA_HORARIA = config('RECORRIDOS_ZONA_HORARIA', default='America/Bogota')`, `USE_TZ = True`.
   - `autenticacion/vistas_recorridos.py:40`: `fecha_de_hoy()` uses `timezone.now().astimezone(ZoneInfo(settings.RECORRIDOS_ZONA_HORARIA)).date()`.
   - Regex/AST scan across all 6 target files plus `compras.py`, `operaciones_pedidos.py`, `wompi.py`, `vistas_pagos.py`, and `models.py` found zero occurrences of `date.today()`, `datetime.today()`, `datetime.now()`, `datetime.utcnow()`, or `timezone.now().date()`. All date/local time computations use `fecha_de_hoy()`, `timezone.localdate(...)`, or `timezone.localtime(...)`.

### 1.3 Frontend `pago.vue` & `fechaColombia.js` Verification
1. **SFC & JS/CSS Structural Balance**:
   - `pago.vue` has `1` `<script setup>`, `1` `<style scoped>`, and `7/7` `<template>`/`</template>` tags (`1` outer + `6` inner).
   - `html.parser.HTMLParser` verified `232` tags in `pago.vue` `<template>` with `0` unclosed or mismatched tags.
   - Custom JS/CSS lexer verified balanced `{ }`, `( )`, `[ ]`, quotes (`'`, `"`, `` ` ``), template expressions `${...}`, regex literals, and comments in `pago.vue <script setup>`, `pago.vue <style scoped>`, and `frontend_project/src/utils/fechaColombia.js`.
2. **Wompi URL Guard (`esUrlWompiSegura`, `pago.vue:41-42`, `377-382`)**:
   - `typeof url === 'string' && /^https:\/\/checkout\.wompi\.co\//i.test(url.trim())` accepts `https://checkout.wompi.co/p/...` and blocks `http://`, subdomain lookalikes (`https://checkout.wompi.co.evil.com/...`), `javascript:`, and embedded URLs.
3. **Safe JSON Parsing (`safeJsonParse`, `pago.vue:31-39`)**:
   - Sole `JSON.parse` call in `pago.vue` is wrapped in `try/catch` inside `safeJsonParse`; `checkout_envio` (`84-85`) and `checkout_viajeros` (`110-111`) additionally validate object/array types before reading fields.
4. **`requiereEnvio` / `envioNormalizado` Parity (`pago.vue` vs `schemas.py` & `compras.py`)**:
   - `pago.vue:73-75` (`requiereEnvio` iff `productosSeleccionados.value.length > 0`) matches `compras.py:106` (`has_productos = any(it['tipo'] == 'producto' ...)`).
   - `pago.vue:98-107, 510` omits `envio` when `!requiereEnvio.value` (matching `CompraSerializer.envio = EnvioCompraSerializer(required=False, allow_null=True)` in `schemas.py:24`) and sends trimmed `{nombre, telefono, direccion, apto, ciudad}` when required.
   - Validation min-lengths match identically across `pago.vue:438-441`, `schemas.py:13-17`, and `compras.py:56-60`: `nombre >= 3`, `telefono >= 7`, `direccion >= 5`, `ciudad >= 2`, `apto` optional (`allow_blank=True, allow_null=True`).
5. **Cart Preservation vs Cleanup**:
   - `limpiarCompraConfirmada` (`pago.vue:237-257`) is called exclusively on `estado === 'Pagado' || estado === 'Simulado'` at lines `292` and `521`.
   - On `Pendiente` (`299-310`, `523-529`), `Fallido` (`293-295`, `530-536`), and `cancelarPedidoPendiente` (`340-363`), `itemsCarrito.value`, `checkout_viajeros`, and `checkout_envio` are preserved; only `checkout_operacion` / `checkout_pending_venta` are cleared on `Fallido`/cancellation.
6. **HTTP `400` `venta_id` Pending Recovery (`pago.vue:544-557`)**:
   - Extracts `error?.response?.data?.venta_id` (handling both scalar and array), skips `venta_id` in `extraerMensajeError` (`pago.vue:58`), persists `checkout_pending_venta`, invokes `await consultarPedido({ ventaIdOverride: ventaIdPendiente, iniciarPolling: false })`, and sets `modalError.value` afterwards — matching `compras.py:135-139`.
7. **`fechaColombia.js`**:
   - Defines `ZONA_HORARIA_COLOMBIA = 'America/Bogota'`, `hoyEnColombia()`, `sumarDiasISO()`, `diasDesdeHoyColombia()`, and `formatearFechaHoraColombia()`, all pinned to `America/Bogota` / UTC calendar math without local browser TZ drift.

---

## 2. Logic Chain

1. All six requested backend modules (`views.py`, `vistas_reportes.py`, `vistas_experiencias.py`, `vistas_recorridos.py`, `serializers.py`, `serializers_productos.py`) enforce `Pagado` payment filtering on all user-facing listings, exports, KPIs, and ratings, and compute local dates/times consistently under `America/Bogota` (`TIME_ZONE` + `USE_TZ = True` + `fecha_de_hoy`/`localdate`/`localtime`).
2. `pago.vue` and `fechaColombia.js` pass structural SFC/HTML/JS/CSS balance checks and satisfy all M3 frontend contracts (`esUrlWompiSegura`, `safeJsonParse`, `requiereEnvio`/`envioNormalizado` parity with `schemas.py` & `compras.py`, cart preservation on `Pendiente`/`Fallido` vs cleanup only on `Pagado`/`Simulado`, and HTTP `400` `venta_id` pending recovery).
3. Repository operational checks (`versionamiento.py check`, `tests/` 22 unit tests, 72-file AST parse) pass, and `main` remains untouched at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`.

---

## 3. Caveats

1. **No Django or Node/Vite Runtime in Host Sandbox**: `django`, `node`, and `npm` are not installed in this environment, so live Django `manage.py check` / `manage.py test autenticacion` and `npm ci && npm run build` could not be executed locally and must run in CI/Docker.
2. **Non-blocking Defensive Note (`fechaColombia.js:18-19`)**: `sumarDiasISO("--", 1)` passes `partes.some(Number.isNaN)` because `Number("") === 0`; all callers pass `hoyEnColombia()` or ISO `YYYY-MM-DD` date values, so this does not break M3 flows.

---

## 4. Conclusion

**Verdict**: **CONFIRM**

M3 Iteration 2 operational and frontend contracts are empirically verified across the six backend modules, `schemas.py`/`compras.py`, `pago.vue`, `fechaColombia.js`, and repository checks, with `main` untouched (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`). Live Django test execution and Vite production build remain gated on CI/Docker where Django and Node runtimes exist.

---

## 5. Verification Method

Run in repository root:
```bash
python3 scripts/versionamiento.py check
python3 -m unittest discover -s tests -v
git rev-parse main  # must equal 8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7
```
And in CI/Docker with Django + Node runtimes:
```bash
python3 manage.py check
python3 manage.py makemigrations --check --dry-run
python3 manage.py test autenticacion --noinput
cd frontend_project && npm ci && npm run build
```
**Invalidation conditions**:
- Any Django test in `autenticacion` or Vite `npm run build` fails.
- Any query in `views.py`, `vistas_reportes.py`, `vistas_experiencias.py`, `vistas_recorridos.py`, `serializers.py`, or `serializers_productos.py` exposes `Pendiente`/`Fallido`/`Simulado` rows where `Pagado` is required.
- `git rev-parse main` differs from `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`.
