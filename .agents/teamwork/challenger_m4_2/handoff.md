# Empirical Challenge Report — `challenger_m4_2` (`M4_liquidacion_catalogo_carrito` Focus 2)

- **Challenger**: `challenger_m4_2` (`teamwork_challenger` — critic + specialist)
- **Milestone**: `M4_liquidacion_catalogo_carrito` (`P0-06` & `P0-07` Frontend & Backend Contract Parity)
- **Branch**: `docs/mej-005-pagos` (`main` untouched at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`)
- **Verdict**: **`CONFIRM`**

---

## 1. Observation

### 1.1 Constraints & Host Runtime Availability
- `git rev-parse main` → `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (exact match; `main` untouched).
- `git branch --show-current` → `docs/mej-005-pagos`.
- `which node npm` → `which: no node in (...)`, `which: no npm in (...)` (Node.js/npm not installed on host).
- `python3 manage.py shell ...` → `ModuleNotFoundError: No module named 'django'` (no local virtualenv / Django runtime installed on host).
- `git ls-files --others --exclude-standard | grep -v '^\.agents/'` → confirmed zero untracked test/scratch files created by this challenger.

### 1.2 Empirical SFC, JS & HTML Structural Balance (9/9 Files PASS)
Executed an inline Python parser validating `<script>`/`<template>`/`<style>` tag counts, HTML container tag pairing (excluding void/SVG self-closing tags and quoted attributes), and JS `{}`/`()`/`[]`/string/template-literal(`${...}`)/regex-literal balance across all 9 files under challenge:
- `frontend_project/src/views/liquidacion.vue`: `script=OK, template=OK (templates=3, styles=1)`
- `frontend_project/src/composables/useCatalogo.js`: `js=OK`
- `frontend_project/src/views/detalle-paquete.vue`: `script=OK, template=OK (templates=3, styles=1)`
- `frontend_project/src/views/detalle-producto.vue`: `script=OK, template=OK (templates=3, styles=1)`
- `frontend_project/src/composables/useCarrito.js`: `js=OK`
- `frontend_project/src/views/carrito.vue`: `script=OK, template=OK (templates=1, styles=1)`
- `frontend_project/src/views/login.vue`: `script=OK, template=OK (templates=1, styles=1)`
- `frontend_project/src/views/signup.vue`: `script=OK, template=OK (templates=1, styles=1)`
- `frontend_project/src/api/axios.js`: `js=OK`

### 1.3 `liquidacion.vue` vs `vistas_liquidacion.py` (`P0-06`)
- **Regex check (`\bpse\b`, case-insensitive)** on `frontend_project/src/views/liquidacion.vue`: `[]` (`0` matches).
- **Decimal & currency logic (`lines 44–50, 75–87, 232–245, 278–282, 958–966`)**:
  - `COP` uses `minimumFractionDigits: 0, maximumFractionDigits: 2`.
  - Empirical simulation of `parseMontoRaw` + `confirmarRetiro` 2-decimal & balance validation:
    - `'19.99'` → valid (`'19.99'`, float diff `2.27e-13`)
    - `'10000.50'` → valid (`'10000.50'`, float diff `0.0`)
    - `'10.123'` → rejected (`'El monto solo puede tener hasta 2 decimales.'`, float diff `0.30`)
    - `'1.234.567,89'` → valid (`'1234567.89'`, float diff `1.49e-08`)
    - `'1,234,567.89'` & `'1.234.567'` → rejected as invalid (`NaN`, not silently multiplied 100x)
    - `'0'`, `'-10'`, `''` → rejected (`'Ingresa un monto válido.'`)
    - `'100.01'` vs `100.0` → rejected (`'El monto supera tu saldo disponible.'`)
    - IEEE-754 sweep across `900` values from `1.00` to `100,000,000.99` COP plus `999,999,999.99`, `1,000,000,001.01`, `9,999,999,999.99` → `0` false rejections (`failures=0`).
- **Payload & response parity against `autenticacion/vistas_liquidacion.py`**:
  - `transferencia_bancaria` (`liquidacion.vue:258–263`) sends `{ banco, cuenta, tipo_cuenta, titular, numero }`; `SolicitudRetiroSerializer` (`vistas_liquidacion.py:328–336`) requires `['cuenta', 'titular', 'numero', 'banco', 'tipo_cuenta']` and `tipo_cuenta in ['ahorros', 'corriente']`.
  - `nequi` / `daviplata` (`liquidacion.vue:265–274`) validate `/^\d{10}$/.test(cuenta)` and send `{ cuenta, titular, numero }`; `SolicitudRetiroSerializer` (`vistas_liquidacion.py:328–334`) requires `['cuenta', 'titular', 'numero']` and `cuenta.isdigit() and len(cuenta) == 10`.
  - TZ & export: `formatFecha` delegates to `formatearFechaHoraColombia` (`line 52`), export download filenames use `hoyEnColombia()` (`line 331`), `saldos.retiros_realizados ?? 0` (`line 508`), `retiroExito.estimado || '3-5 días hábiles'` (`line 945`), `estadoRetiroClase(r.estado)` (`lines 364–372, 810–812, 861–863`), `paginasVisibles` 5-page window (`lines 89–102`), click/Escape accessible export menu & `onUnmounted`/`abrirRetiro`/`cerrarRetiro` `retiroTimer` cleanup (`lines 160–208, 575–618`).

### 1.4 `useCatalogo.js`, `detalle-paquete.vue`, `detalle-producto.vue` (`P0-07` Part A)
- **`useCatalogo.js`**:
  - `itemsCarrito` destructured from `useCarrito()` (`line 22`).
  - `totalTours` and `totalPaginasTours` defined in module singleton scope (`lines 17–18`).
  - `agregarAlCarrito` is `async` (`lines 112–195`): when `token` exists, awaits `axios.post('api/carrito/', data)` with `cantidad: nuevaCantidad` (and `fecha_reserva` for `paquete`) **before** mutating `itemsCarrito`; updates `existente` in place (`lines 129–136`, avoiding duplicate `PATCH`), or calls `agregarItem` once (`lines 138–151`); catches rejection, surfaces DRF `error`/`detail` via `mostrarNotificacion(msg, 'error')`, and returns `false` with zero local mutation. Matches `CarritoView.post` (`views.py:960–996`) and `CarritoItemSerializer` (`serializers.py:729–739`).
- **`detalle-paquete.vue` & `detalle-producto.vue`**:
  - `detalle-paquete.vue`: imports `{ hoyEnColombia, sumarDiasISO }` (`line 7`); `fechaMinima = hoy + 7d` (`line 41`), `fechaFijaVencida` (`lines 43–47`), `fechaFlexibleInvalida` (`lines 48–50`), `errorCupos` (`line 38`); flexible `<input type="date" v-model="fechaElegida" :min="fechaMinima" />` (`lines 726–732`); `handleAccion('carrito')` (`lines 243–288`) guards expiration, flexible date, loading/error cupos, and `cuposDisponibles <= 0`, forwarding `fecha_reserva` and `stock`.
  - `detalle-producto.vue`: `handleAccion('carrito')` (`lines 61–76`) guards `producto.value.stock <= 0`, awaits `agregarAlCarrito(...)`, and forwards `stock: producto.value.stock`.
  - **M5 cancellation copy preserved verbatim**:
    - `detalle-paquete.vue:788`: `Cancelación gratuita (24h)` → `True`
    - `carrito.vue:621`: `Cancelación flexible hasta 24h antes` → `True`

### 1.5 `useCarrito.js`, `carrito.vue`, `login.vue`, `signup.vue`, `axios.js` & Callers (`P0-07` Part B)
- **Email isolation & 401 cleanup**:
  - `login.vue:29–30` and `signup.vue:176–177` normalize and save `email` (`(response.data.usuario?.email || formulario.value.email || '').trim().toLowerCase()`); confirmed `SerializersLogin.validate` (`autenticacion/serializers.py:125`) returns `data['usuario']['email']`.
  - `axios.js:42` clears `['token', 'refresh_token', 'rol', 'email', 'nombre', 'apellido', 'nombre_usuario', 'nombre_empresa', 'nombre_agencia', 'foto_url']` on 401 refresh failure.
  - `useCarrito.js:11–14` normalizes `email` in `getStorageKey()`.
- **`useCarrito.js` hydration & guards**:
  - Empirical simulation of `cargarDesdeBackend` (`lines 68–106`): preserves `seleccionado` via `prevSeleccion` map (`${tipo}:${id}`), preserves `stock === 0` (not coerced to `null`), keeps `stock === null` when absent, sets `disponible`, and falls back `fecha_reserva` to `fecha_realizacion` only when `tipo_paquete === 'fijo'`. Matches `CarritoItemDetailSerializer` (`serializers.py:741–818`).
  - Empirical simulation of `actualizarCantidad` (`lines 182–203`): `NaN` → `1`, `Infinity` → `1`, `-10` → `1`, `99` capped at `stock=5` → `5`, `stock=0` allows decrement from `3` → `2`, `stock=null` uncapped, and `.catch` rolls back `item.cantidad = anterior`.
- **`carrito.vue` & caller compatibility**:
  - `onMounted` awaits `cargarDesdeBackend()` (`lines 27–31`).
  - Empirical simulation of `irAPago()` (`lines 85–154`) across 9 adversarial cases: `fijo` tour 2 days ahead is allowed (not blocked by `+7` rule), `fijo` yesterday is blocked, `flexible` 6 days ahead is blocked, `flexible` 7 days ahead is allowed, `stock=null` is not coerced by `null >= 0` (`typeof ... === 'number'` & `!== null` verified in `cuposDisponiblesTour` and template lines `388, 391, 403, 498, 501, 513`), and `productosSeleccionados` blocks `disponible === false`, `stock <= 0`, and `cantidad > stock`.
  - Strict composable export-symbol parity verified across all callers: `header.vue` (`useCarrito`), `pago.vue` (`useCarrito`, `useCatalogo`), `catalogo.vue` (`useCatalogo`), `checkout-viajeros.vue` (`useCarrito`), `home.vue` (`useCatalogo`), `carrito.vue`, `detalle-paquete.vue`, `detalle-producto.vue` — `0` missing exports.

---

## 2. Logic Chain

1. Static SFC/JS/HTML parsing across all 9 modified frontend files found 0 syntax, tag-pairing, bracket, string, template-literal, or regex-literal imbalances.
2. Empirical Python simulations of `parseMontoRaw` (including a 900-value IEEE-754 float64 sweep up to 100M COP + boundary values up to `9999999999.99`), `fechaColombia` UTC-5 / leap-year / year-rollover transitions, `cargarDesdeBackend` hydration, `actualizarCantidad` numeric/stock guards, and `carrito.vue:irAPago()` validation produced zero reproducible bugs or contract mismatches against `vistas_liquidacion.py`, `serializers.py`, `views.py`, and `compras.py`.
3. Cross-file export-symbol verification confirmed full compatibility with `header.vue`, `pago.vue`, `catalogo.vue`, `checkout-viajeros.vue`, and `home.vue`.
4. Both M5-reserved cancellation policy strings remain intact, zero `\bpse\b` tokens exist in `liquidacion.vue`, `main` remains untouched at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`, and zero repository files were modified during this challenge.

---

## 3. Caveats

1. **No Node.js/npm or Django runtime on host**: `node`, `npm`, `django`, and `pytest` are not installed in this environment, so `cd frontend_project && npm ci && npm run build`, Django serializer/view execution tests, and live browser E2E tests could not execute locally and must run in CI/staging.
2. **Confirmed non-blocking minor observations** (matching `reviewer_m4_2` caveats, none break M4 contracts):
   - `detalle-paquete.vue:248–265`: `errorCupos` is checked inside `if (esFlexible.value)`, not for `fijo` tours; if `api/cupos/` transiently fails on a `fijo` tour, backend `CarritoView.post` still enforces `calcular_cupos_disponibles`.
   - `liquidacion.vue:225`: `montoParsed` computed ref is unused (`confirmarRetiro` calls `parseMontoRaw` directly).
   - `liquidacion.vue:237`: theoretical IEEE-754 note — `Math.abs(monto * 100 - Math.round(monto * 100)) > 1e-6` passed all tested values up to `9,999,999,999.99`, though at extreme arbitrary floats around `~1e11` cents (`> 1B COP`), float64 ULP reaches ~`1.5e-5`; not an issue for realistic COP withdrawals.

---

## 4. Conclusion

**Verdict**: **`CONFIRM`**

All empirical structural checks, adversarial logic simulations, backend contract parity checks, caller compatibility checks, M5 cancellation copy preservation checks, and git branch/SHA invariants pass across all 9 M4 frontend files (`liquidacion.vue`, `useCatalogo.js`, `detalle-paquete.vue`, `detalle-producto.vue`, `useCarrito.js`, `carrito.vue`, `login.vue`, `signup.vue`, `axios.js`).

---

## 5. Verification Method

Re-run the host checks and, in an environment with Node.js/npm & Django installed, run the runtime build and test suite:
```bash
git rev-parse main            # expected: 8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7
git branch --show-current     # expected: docs/mej-005-pagos
grep -rn "\bpse\b" frontend_project/src/views/liquidacion.vue   # expected: no matches
grep -n "Cancelación" frontend_project/src/views/detalle-paquete.vue frontend_project/src/views/carrito.vue
cd frontend_project && npm ci && npm run build
python manage.py test autenticacion --noinput
```
**Invalidation conditions**:
- Any `vite build` or Vue SFC compilation error across the 9 modified files.
- Any failure in `autenticacion` tests or live E2E mismatch on `api/liquidacion/*`, `api/carrito/*`, `api/cupos/*`, or `api/login/`.
- Any change to `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`) or premature edit to M5 cancellation copy.
