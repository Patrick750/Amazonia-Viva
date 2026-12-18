# Independent Review & Adversarial Report — `reviewer_m4_2` (`M4_liquidacion_catalogo_carrito` Focus 2)

- **Reviewer**: `reviewer_m4_2` (`teamwork_reviewer` — reviewer + critic)
- **Milestone**: `M4_liquidacion_catalogo_carrito` (Focus 2: Frontend `P0-06` & `P0-07` + Backend Contract Parity)
- **Branch**: `docs/mej-005-pagos` (`main` untouched at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`)
- **Verdict**: **APPROVE**

---

## 1. Observation

### 1.1 `liquidacion.vue` (`P0-06`)
Inspected `frontend_project/src/views/liquidacion.vue` (`1–1159`) alongside `frontend_project/src/utils/fechaColombia.js` (`1–53`) and `autenticacion/vistas_liquidacion.py` (`1–600`):
- **Decimal & currency fixes**:
  - `COP` (`lines 44–50`) formats `Number(v) || 0` with `minimumFractionDigits: 0, maximumFractionDigits: 2`.
  - `parseMontoRaw` (`lines 75–87`) preserves `.` as decimal separator unless both `,` and `.` appear (`raw.replace(/\./g, '').replace(',', '.')`), converts `,`-only to `.`, and validates `/^\d+(\.\d+)?$/`.
  - Input (`lines 958–966`) sets `type="number" step="0.01" min="0.01" :max="saldos?.saldo_disponible"`.
  - `confirmarRetiro` (`lines 232–245`) rejects `<= 0`, `> 2` decimals (`Math.abs(monto * 100 - Math.round(monto * 100)) > 1e-6`), and `monto > Number(saldos.value?.saldo_disponible || 0)`, and sends `monto: monto.toFixed(2)` (`line 279`) matching `SolicitudRetiroSerializer.monto`.
- **Colombia TZ**:
  - Imports `{ formatearFechaHoraColombia, hoyEnColombia }` (`line 4`), delegates `formatFecha` (`line 52`) to `formatearFechaHoraColombia(iso)`, and uses `hoyEnColombia()` (`line 331`) in export download filenames.
- **Withdrawal methods & zero `pse`**:
  - `transferencia_bancaria` (`lines 258–263, 999–1011`) collects, trims, validates, and sends `{ banco, cuenta, tipo_cuenta, titular, numero }`.
  - `nequi` / `daviplata` (`lines 264–274, 1014–1019`) collect, trim, validate (`/^\d{10}$/.test(cuenta)`, non-empty `titular` & `numero`), and send `{ cuenta, titular, numero }` with no blank unrelated keys.
  - `SolicitudRetiroSerializer` (`vistas_liquidacion.py:318–338`) matches both shapes identically.
  - `pse` grep/regex across `liquidacion.vue` returned `[]` (`0` matches); `metodoIconos` (`lines 382–386`) only contains `transferencia_bancaria`, `nequi`, `daviplata` and falls back to `metodoIconos.transferencia_bancaria` (`lines 818, 854, 989`).
- **Response parity, errors, badges, pagination, export & timers**:
  - `saldos.retiros_realizados ?? 0` + `En proceso` delta (`lines 508–514`) matches `_calcular_saldos` (`vistas_liquidacion.py:100, 148`).
  - `retiroExito.estimado || '3-5 días hábiles'` (`line 945`) matches `SolicitarRetiroView.post` (`vistas_liquidacion.py:378`).
  - `extraerError` (`lines 54–73`) extracts DRF strings, `error` (string/array), `detail`, `datos_bancarios`, `monto`, `metodo`, `non_field_errors`, and fallback first-key errors; `errorSaldos`, `errorMovs`, `errorRetiros`, and `errorExport` are rendered in UI (`lines 452–458, 622–627, 636–641, 793–798`).
  - `r.estado` badges rendered with `estadoRetiroClase` (`lines 364–372`) in both mobile (`lines 810–812`) and desktop (`lines 861–863`) views.
  - `paginasVisibles` (`lines 89–102, 761`) implements a 5-page sliding window centered on `paginacion.page`.
  - Export menu (`lines 160–171, 297–303, 575–618`) is click/keyboard-accessible (`type="button"`, `aria-expanded`, `aria-haspopup="menu"`, `role="menu"`/`menuitem`, click-outside & `Escape` listeners removed in `onUnmounted`).
  - `cargarSaldos()` and `cargarRetiros()` execute immediately on 201 (`lines 284–285`), and `retiroTimer` is cleared in `abrirRetiro()`, `cerrarRetiro()`, and `onUnmounted()` (`lines 182–185, 192–195, 205–208`).

### 1.2 `useCatalogo.js`, `detalle-paquete.vue`, `detalle-producto.vue` (`P0-07` Part A)
Inspected `useCatalogo.js` (`1–241`), `detalle-paquete.vue` (`1–923`), `detalle-producto.vue` (`1–462`), `views.py` (`711–745, 942–1060`), and `compras.py` (`15–32`):
- **`useCatalogo.js`**:
  - Line 22: `const { itemsCarrito, agregarItem } = useCarrito();` (`itemsCarrito` destructured).
  - Lines 17–18: `totalTours` and `totalPaginasTours` moved to module singleton scope.
  - `agregarAlCarrito` (`lines 112–195`) is `async` and returns `Promise<boolean>`.
  - Authenticated branch (`lines 117–165`): awaits `POST api/carrito/` with `cantidad: nuevaCantidad` (and `fecha_reserva` for `paquete`) **before** mutating `itemsCarrito`; updates existing item in place (`lines 129–136`, avoiding duplicate `PATCH`), or calls `agregarItem` once (`lines 138–151`); catches errors, surfaces DRF messages via `mostrarNotificacion(msg, 'error')`, and returns `false`.
  - Guest branch (`lines 167–194`): enforces `extra.stock` / `existente.stock` limit before calling `agregarItem` and forwards `stock: extra.stock ?? null`.
- **`detalle-paquete.vue`**:
  - Imports `{ hoyEnColombia, sumarDiasISO }` (`line 7`); defines `fechaMinima` (`hoy + 7d`, `line 41`), `esFlexible`, `fechaFijaVencida`, `fechaFlexibleInvalida`, `errorCupos` (`lines 38–50`).
  - `watch(fechaElegida)` (`lines 68–80`) skips `api/cupos/` when empty or `< fechaMinima` on flexible tours.
  - `handleAccion('carrito')` (`lines 243–288`) guards `fechaFijaVencida`, `esFlexible` (`!fechaElegida`, `< fechaMinima`, `cargandoCupos`, `errorCupos`), and `cuposDisponibles <= 0`; sets `fechaParaCarrito = tour.tipo_paquete === 'fijo' ? tour.fecha_realizacion : fechaElegida.value`; passes `stock: cuposDisponibles.value ?? tour.value.capacidad ?? null`.
  - Template (`lines 715–752`) renders the flexible `<input type="date" v-model="fechaElegida" :min="fechaMinima" />`, validation warning, and cupos badges; button `:disabled="sinCupos || cargandoCupos || fechaFijaVencida || fechaFlexibleInvalida"` (`line 758`).
  - Cancellation copy at `line 788` (pre-edit `697`) remains verbatim: `<span class="font-medium">Cancelación gratuita (24h)</span>`.
- **`detalle-producto.vue`**:
  - `handleAccion('carrito')` (`lines 61–76`) guards `if (producto.value.stock <= 0)`, `await`s `agregarAlCarrito(...)`, and forwards `stock: producto.value.stock`.

### 1.3 `useCarrito.js`, `carrito.vue`, `login.vue`, `signup.vue`, `axios.js` (`P0-07` Part B)
Inspected `login.vue` (`1–158`), `signup.vue` (`1–486`), `axios.js` (`1–48`), `useCarrito.js` (`1–269`), `carrito.vue` (`1–646`), and `serializers.py` (`729–819`):
- **`login.vue` (`lines 29–30`), `signup.vue` (`lines 176–177`), `axios.js` (`line 42`), `useCarrito.js` (`lines 11–14`)**:
  - `login.vue` and `signup.vue` persist `email` normalized (`.trim().toLowerCase()`) from `response.data.usuario?.email || formulario.value.email`.
  - `axios.js` clears `['token', 'refresh_token', 'rol', 'email', 'nombre', 'apellido', 'nombre_usuario', 'nombre_empresa', 'nombre_agencia', 'foto_url']` on 401 refresh failure.
  - `useCarrito.js:getStorageKey()` reads `(localStorage.getItem('email') || '').trim().toLowerCase()`.
- **`useCarrito.js`**:
  - `cargarDesdeBackend` (`lines 68–106`) preserves `seleccionado` via `prevSeleccion` map (`${tipo}:${id}`), hydrates numeric `stock`, `disponible` (default `true`), and `fecha_reserva` (falling back to `fecha_realizacion` when `tipo_paquete === 'fijo'`). Matches `CarritoItemDetailSerializer` (`serializers.py:791–818`).
  - `agregarItem` (`lines 113–164`), `actualizarCantidad` (`lines 182–203`), and `actualizarFecha` (`lines 205–220`) enforce `stock` limits, guard against `NaN`/`Infinity` (`Number.isFinite(parsed) ? Math.max(1, Math.trunc(parsed)) : 1`), skip empty `PATCH` on `actualizarFecha`, and revert state on `PATCH` error.
- **`carrito.vue`**:
  - `onMounted` (`lines 27–31`) calls `await cargarDesdeBackend()` when `token` exists.
  - `fechaEfectivaTour` (`lines 33–36`) and `toursSeleccionadosSinFecha` (`lines 73–75`) prevent `fijo` tours from being treated as missing a date.
  - `irAPago()` (`lines 85–154`) applies `fecha < minFecha` (`+7 días`) **strictly** to `tour.tipo_paquete === 'flexible'`, checks `!fecha || fecha < hoy` for `fijo`, validates `disponible === false` and `cuposDisponiblesTour(tour)` for tours, and validates `disponible === false`, `stock <= 0`, and `cantidad > stock` for `productosSeleccionados`.
  - `cuposDisponiblesTour` (`lines 38–41`) and template checks (`lines 388, 391, 403–404, 498, 501, 513–514`) use `typeof ... === 'number'` / `!== null`, eliminating `null >= 0` coercion.
  - Cancellation copy at `line 621` (pre-edit `566`) remains verbatim: `<span class="text-xs">Cancelación flexible hasta 24h antes</span>`.

### 1.4 Verification Checks Executed
- `git rev-parse main` → `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (untouched).
- `git branch --show-current` → `docs/mej-005-pagos`.
- `which node npm` → `no node`, `no npm` (Node.js/npm runtime not installed on this host).
- `python3` SFC/JS/HTML structural balance script on all 9 files → **9/9 PASS** (`<script>`, `<template>`, `<style>`, JS `{}`/`()`/`[]`/strings/template-literals/regex literals, and template HTML tag pairing).
- `pse` regex check in `liquidacion.vue` → `[]` (0 hits).
- Cancellation copy check in `detalle-paquete.vue` & `carrito.vue` → both `True` (untouched).
- Caller `grep` across `frontend_project/src/` (`header.vue`, `pago.vue`, `catalogo.vue`, `checkout-viajeros.vue`, `home.vue`) → all call sites compatible.

---

## 2. Logic Chain

1. All `P0-06` and `P0-07` frontend fixes match the backend serializers, views, and validation rules verified in `vistas_liquidacion.py`, `serializers.py`, `views.py`, and `compras.py`.
2. Adversarial stress-testing across edge cases — floating-point decimal amounts (`19.99`, `10.123`), `Decimal`-string `saldo_disponible`, duplicate-item `POST` vs `PATCH` ordering, `stock === 0` decrement in `actualizarCantidad`, manual keyboard typing of `< min` dates in `carrito.vue`, `null` cupos coercion, and 401 session cleanup — confirmed no blocking logic flaws or integrity violations.
3. Both M5-reserved cancellation policy strings remain untouched, and `main` remains at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`.
4. The only unexecuted check is the Vite build (`npm ci && npm run build`), due solely to `node`/`npm` not being installed in this sandbox host.

---

## 3. Caveats

1. **Runtime build not executed locally**: `node` and `npm` are absent on this sandbox host, so Vite compilation (`cd frontend_project && npm ci && npm run build`) and live browser E2E testing must run in CI or an environment with Node.js installed before release sign-off.
2. **Non-blocking minor observations (for awareness, not blocking M4)**:
   - `detalle-paquete.vue:248-265`: `if (errorCupos.value)` is checked inside `if (esFlexible.value)`; for a `fijo` tour where `api/cupos/` failed transiently, `handleAccion` proceeds to `POST api/carrito/`, where backend `CarritoView.post` still enforces `calcular_cupos_disponibles`.
   - `carrito.vue:44-60`: when a user selects a date on a flexible tour whose `PATCH` fails (e.g. insufficient cupos for current `cantidad`), `useCarrito.actualizarFecha` rolls back `item.fecha_reserva`, while `cuposStatus[item.uuid]` retains the queried date's `cupos` count until another date is selected; `irAPago()` and backend validation still prevent invalid checkout.
   - `liquidacion.vue:225`: `montoParsed` computed is unused in script/template (`confirmarRetiro` calls `parseMontoRaw` directly); harmless dead computed ref.

---

## 4. Conclusion

**Verdict**: **APPROVE**

All 9 M4 frontend files (`liquidacion.vue`, `useCatalogo.js`, `detalle-paquete.vue`, `detalle-producto.vue`, `useCarrito.js`, `carrito.vue`, `login.vue`, `signup.vue`, `axios.js`) accurately implement `P0-06` and `P0-07`, maintain strict contract parity with the M4 backend, preserve M5 cancellation copy, pass SFC/JS structural verification, and leave `main` untouched (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`). Proceed to M4 gate / Vite build verification in CI.

---

## 5. Verification Method

Run in an environment with Node.js/npm installed:
```bash
cd frontend_project && npm ci && npm run build
```
Confirm repository state and invariants:
```bash
git rev-parse main   # must remain 8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7
grep -rn "\bpse\b" frontend_project/src/views/liquidacion.vue   # expected: no matches
grep -n "Cancelación" frontend_project/src/views/detalle-paquete.vue frontend_project/src/views/carrito.vue
```
**Invalidation conditions**:
- Any `vite build` syntax/template/import failure across the 9 modified files.
- Any modification to `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`) or premature change to M5 cancellation copy.
