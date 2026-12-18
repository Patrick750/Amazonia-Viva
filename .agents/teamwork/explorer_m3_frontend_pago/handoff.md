# Handoff Report — `explorer_m3_frontend_pago` (`M3_checkout_wompi_tz` Focus 3)

**Summary**: `pago.vue` currently drops the collected shipping object (`envio`) when calling `POST /api/venta/procesar/`, destroys the local cart and `sessionStorage` immediately on `'Pendiente'` orders, renders the green `"Pedido registrado"` modal for `'Fallido'` and all other non-paid states, omits retry UUID rotation and bounded Wompi return polling, has three unguarded `JSON.parse()` calls, and coexists with UTC/local-timezone date calculations in `carrito.vue`, `detalle-paquete.vue`, `mis-reservas.vue`, and `mis-productos.vue` that conflict with `America/Bogota` (`UTC-5`). Below is the verified evidence chain, backend contract alignment, and exact frontend implementation design for `M3_checkout_wompi_tz`.

---

## 1. Observation

### 1.1 `P0-01` — Shipping Address (`envio`) in `pago.vue` vs Backend
- `frontend_project/src/views/pago.vue:33-36`: `requiereEnvio` is `true` iff `productosSeleccionados.value.length > 0` (cart contains physical products; tours-only orders have `requiereEnvio === false`).
- `frontend_project/src/views/pago.vue:45-56`:
  ```js
  const savedEnvio = sessionStorage.getItem('checkout_envio');
  const envio = ref(savedEnvio ? JSON.parse(savedEnvio) : {
      nombre: '',
      telefono: '',
      direccion: '',
      apto: '',
      ciudad: ''
  });
  watch(envio, value => sessionStorage.setItem('checkout_envio', JSON.stringify(value)), { deep: true });
  ```
- `frontend_project/src/views/pago.vue:101-109`: `esEnvioValido` returns `true` when `!requiereEnvio.value`; otherwise checks `nombre.trim().length >= 3`, `telefono.trim().length >= 7`, `direccion.trim().length >= 5`, `ciudad !== ''`. `apto` is optional (`pago.vue:352`).
- `frontend_project/src/views/pago.vue:323-333`: `envio.ciudad` `<select>` options are `''`, `'Bogotá'`, `'Medellín'`, `'Cali'`, `'Barranquilla'`, `'Cartagena'`, `'Leticia'`, `'Otra'` (`Otra ciudad/municipio`).
- `frontend_project/src/views/pago.vue:164-175`: `finalizarProcesoDePago()` constructs:
  ```js
  const payload = {
      clave_operacion: obtenerClaveOperacion(),
      novedades_turistas: JSON.parse(sessionStorage.getItem('checkout_viajeros') || '[]'),
      items: itemsSeleccionados.value.map(i => ({
          id: i.id, tipo: i.tipo, cantidad: i.cantidad, fecha_reserva: i.fecha_reserva
      }))
  };
  const { data } = await axios.post('api/venta/procesar/', payload);
  ```
  `envio` is **never included** in `payload`.
- `frontend_project/src/views/pago.vue:88-90`: `huellaPedido` hashes only `{ items, novedades }` and omits `envio`.
- Backend alignment checked:
  - `autenticacion/schemas.py:12-16`: `CompraSerializer` currently accepts only `clave_operacion`, `items`, `novedades_turistas` (no `envio`).
  - `autenticacion/models.py:466-492`: `Venta` has no shipping columns yet (`M3` backend/schema scope adds `envio_nombre`, `envio_telefono`, `envio_direccion`, `envio_apto`, `envio_ciudad` per `PROJECT.md:52,56`).
  - `autenticacion/compras.py:59-66`: Computes `huella = hashlib.sha256(json.dumps([normalizados, novedades], sort_keys=True).encode()).hexdigest()` and raises `400` (`'Esta clave ya se usó con otra compra.'`) if `clave_operacion` is reused with a different `huella_operacion`.

### 1.2 `P0-02` — Wompi Lifecycle, Cart Preservation, Modal States, Safety & Guards
- **Destructive premature cart clearing (`pago.vue:178-191`)**:
  - On `POST api/venta/procesar/` response (`status 201`/`200`), `finalizarProcesoDePago()` unconditionally runs:
    - `actualizarStockLocal(itemsSeleccionados.value)` (`179`)
    - `itemsCarrito.value = itemsCarrito.value.filter(i => !i.seleccionado)` (`183`) — which via `useCarrito.js:34-36` immediately overwrites `localStorage[getStorageKey()]`
    - `sessionStorage.removeItem(...)` for `checkout_operacion`, `checkout_viajeros`, `checkout_envio`, `checkout_metodo`, `checkout_forms_pago` (`184-188`)
    - `mostrarModalExito.value = true` (`191`)
  - Meanwhile on backend (`autenticacion/compras.py:95-112`), `procesar_compra` sets `estado_pago='Pendiente'` (when `CHECKOUT_MODE='pending'`) or `'Simulado'` (when `CHECKOUT_MODE='demo'`) and currently deletes `Items` in DB at line `110-111` even for `'Pendiente'` (scheduled to be preserved until `'Pagado'`/`'Simulado'` in `M3`, per `PROJECT.md:57`).
- **Backend Wompi endpoints & states observed**:
  - `POST /api/venta/procesar/` (`autenticacion/views.py:1625-1651`, `schemas.py:18-25`): returns `{ exito, checkout_url, venta_id, total, moneda, estado_pago, mensaje }`, where `estado_pago` is `'Pendiente'` or `'Simulado'`. May return `503` with `{ error: '...' }` (`views.py:1633`) or `{ detail: '...' }` (`WompiUnavailable`, `wompi.py:17-19`), or `400` with `{ error: '...' }` or DRF field dict.
  - `autenticacion/wompi.py:38-51`: `checkout_url(venta)` returns `https://checkout.wompi.co/p/?...` with `redirect-url = WOMPI_REDIRECT_URL + '?venta_id=' + venta.pk`, or `None` if `venta.estado_pago != 'Pendiente'` or `venta.vence_en <= timezone.now()`.
  - `GET /api/venta/<pk>/estado/` (`autenticacion/vistas_pagos.py:26-35`): returns `{ venta_id, total, moneda, estado, estado_pago, checkout_url, ambiente_pago }`. Does NOT query Wompi directly — relies on `POST /api/pagos/wompi/webhook/` (`wompi.py:105-174`).
  - `POST /api/venta/<pk>/cancelar/` (`autenticacion/vistas_pagos.py:38-49`): calls `liberar_pedido(venta.pk)` (`compras.py:116-133`), which restores `Productos.stock`, deletes `ReservaFecha`, sets `Detalles_Venta.estado='Cancelado'`, `Venta.estado='Cancelado'`, `Venta.estado_pago='Fallido'`. Allowed when `estado_pago in ('Pendiente', 'Fallido')`.
  - All `Venta.estado_pago` values (`autenticacion/models.py:471`): `'Pendiente'`, `'Pagado'`, `'Simulado'`, `'Fallido'`, `'Reembolsado'`, `'Revision'`. (Note: there is no `'Expirado'` enum value in `Venta.estado_pago`; `expirar_pedidos.py:11-12` calls `liberar_pedido()` which sets `estado_pago = 'Fallido'`).
  - Wompi webhook transitions (`autenticacion/wompi.py:135-170`):
    - `APPROVED` (prod, on time) -> `Pagado`
    - `APPROVED` (test/sandbox, on time) -> `Simulado`
    - `APPROVED` (late after `vence_en` or after `Fallido`) -> `Revision`
    - `DECLINED` | `ERROR` | `VOIDED` while `Pendiente` -> `liberar_pedido()` -> `Fallido`
    - `VOIDED` while `Pagado` | `Simulado` -> `Reembolsado`
- **Broken modal & invisible error UX (`pago.vue:59-86, 364, 596-624`)**:
  - `consultarPedido()` (`59-77`) sets `resultadoPedido.value = { ...data, mensaje: mensajes[data.estado_pago] }` and unconditionally sets `mostrarModalExito.value = true` (`73`), even when `data.estado_pago === 'Fallido'` (or `'Pendiente'`, `'Revision'`, `'Reembolsado'`).
  - Template lines `597-624` render a green pulsing checkmark (`bg-emerald-500/20`, `text-emerald-400`) and `<h3>Pedido registrado</h3>` regardless of `estado_pago`.
  - `errorPago` (`364`) is rendered inside `<section>` in the main page, underneath the `fixed inset-0 z-[100]` modal (`597`), making errors from `consultarPedido()` or `cancelarPedidoPendiente()` invisible while the modal is open.
  - Line `621` has typo `"Volver al Incio"`.
- **Retry trap with `clave_operacion`**:
  - `pago.vue:91-98` reuses `sessionStorage.getItem('checkout_operacion').clave` while `huellaPedido` matches. If an order transitions to `'Fallido'` (via Wompi decline, expiration, or user cancel), `compras.py:62-66` returns that existing `'Fallido'` `Venta` (with `checkout_url: null`) if the same `clave_operacion` is sent again!
- **Unsafe `JSON.parse()` calls in `pago.vue`**:
  - `pago.vue:46`: `savedEnvio ? JSON.parse(savedEnvio) : { ... }` (top-level `<script setup>`, crashes entire view on corrupt `sessionStorage.checkout_envio` or throws `TypeError` on `.trim()` at line `105` if keys are missing).
  - `pago.vue:93`: `actual ? JSON.parse(actual) : null` in `obtenerClaveOperacion()`.
  - `pago.vue:166`: `JSON.parse(sessionStorage.getItem('checkout_viajeros') || '[]')` in `finalizarProcesoDePago()`.
  - (Contrast: `checkout-viajeros.vue:53-62` and `useCarrito.js:21-24` already wrap `JSON.parse` in `try/catch`).
- **Missing double-submit / concurrency guards in `pago.vue`**:
  - `aceptarTerminosYProceder()` (`148-156`) and button `@click="aceptarTerminosYProceder"` (`587`) have no `:disabled="cargandoPago"` or `if (cargandoPago.value) return;` guard.
  - `consultarPedido()` (`59-77`) and `cancelarPedidoPendiente()` (`78-85`) have no in-flight flags (`consultandoPedido` / `cancelandoPedido`) and their buttons (`617-618`) lack `:disabled`.
  - `finalizarProcesoDePago()` (`195`) only reads `error.response?.data?.error`, missing DRF `detail` (`503` `WompiUnavailable`) or nested serializer errors (`{ envio: { ... } }`).
- **Router / Auth interaction on Wompi return (`router/index.js:121-126, 206-265`; `api/axios.js:14-45`; `header.vue:55-59`)**:
  - `/pago` requires auth (`roles: ['turista', 'agencia']`).
  - `axios.js:14-44` transparently refreshes expired 15-min access JWTs via single-flight `api/token/refresh/` on 401.
  - `header.vue:58` calls `cargarDesdeBackend()` (`GET api/carrito/`) on mount, which keeps `useCarrito.itemsCarrito` synchronized with DB `Items`.

### 1.3 `P0-05` — Frontend Date & Timezone Assumptions around Checkout / Orders
- `amazoniaviva/settings.py:243,246`: Backend currently has `TIME_ZONE = 'UTC'` (changing to `'America/Bogota'` in `M3`), while `RECORRIDOS_ZONA_HORARIA` is `'America/Bogota'`.
- `frontend_project/src/composables/recorridos/almacenOffline.js:14`: Already defines the canonical Colombia date helper:
  ```js
  export const hoyEnColombia = () => new Date().toLocaleDateString('en-CA', { timeZone: 'America/Bogota' })
  ```
- **Observed frontend TZ mismatches**:
  1. `frontend_project/src/views/carrito.vue:21-25`:
     `d.setDate(d.getDate() + 8); return d.toISOString().split('T')[0];` — uses `.toISOString()` (UTC!), shifting forward by 1 day at 19:00–23:59 COT, AND uses `+8` instead of backend's `>= today + 7` (`autenticacion/compras.py:30`).
  2. `frontend_project/src/views/carrito.vue:76-85`:
     `hoyReferencia = new Date(); hoyReferencia.setDate(hoyReferencia.getDate() + 7); hoyReferencia.setHours(0, 0, 0, 0);` — uses device-local timezone instead of `America/Bogota` (and applies `+7` even to `fijo` tours, tracked in `P0-07`/`M4`).
  3. `frontend_project/src/views/detalle-paquete.vue:38`:
     `const hoy = new Date().toISOString().split('T')[0];` — UTC date instead of `America/Bogota`.
  4. `frontend_project/src/views/mis-reservas.vue:29`:
     `const fechaLocalHoy = () => new Date().toLocaleDateString('en-CA');` — device-local TZ despite `hoyEnColombia` already being imported on line `5` of the same file.
  5. `frontend_project/src/views/mis-reservas.vue:92-98`:
     `diasHastaActividad()` uses device-local `new Date()` (`setHours(0,0,0,0)`) instead of `hoyEnColombia()`, which can disagree by 1 day with backend cancellation checks (`operaciones_pedidos.py:61` / `timezone.localdate()`) if the traveler's device is outside UTC-5.
  6. `frontend_project/src/views/mis-productos.vue:207-213`:
     `formatDate(iso)` calls `new Date(iso).toLocaleDateString('es-CO', { year: 'numeric', month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' })` without `timeZone: 'America/Bogota'`.
  7. `frontend_project/src/components/perfil/VentasProveedor.vue:129, 168-175, 358` & `autenticacion/views.py:2086`:
     Backend `GestionLogisticaProveedorAPIView` sends `str(vp.venta.fecha.date())` (currently UTC date unless backend uses `timezone.localdate(vp.venta.fecha)`), while `VentasProveedor.vue:358` formats `'YYYY-MM-DD'` with `timeZone: 'UTC'`.
  8. `frontend_project/src/views/pago.vue`: Does not currently parse or shift dates (`fecha_reserva` is passed through as `'YYYY-MM-DD'` string at lines `89, 115, 171`). If `vence_en` is rendered in the pending modal, it must use `timeZone: 'America/Bogota'` or epoch-ms diff (`Date.parse(vence_en) - Date.now()`).

---

## 2. Logic Chain

1. **Shipping payload drop (`P0-01`)**: `pago.vue:33-56,101-109,293-359` enforces and stores `envio` in `sessionStorage`, but `finalizarProcesoDePago()` (`164-175`) omits `envio` from the `POST api/venta/procesar/` body. Adding `envio` conditionally (`requiereEnvio.value ? normalizedEnvio : undefined`) aligns frontend with `M3` backend `CompraSerializer`. Because `compras.py:59-66` validates `huella_operacion` against `clave_operacion`, `huellaPedido` (`pago.vue:88-90`) must also include `normalizedEnvio` when `requiereEnvio.value` is true so changing a shipping address generates a new `clave_operacion` UUID instead of colliding with `400`.
2. **Cart loss on non-confirmed Wompi flows (`P0-02`)**: `pago.vue:183-188` deletes `itemsCarrito` and `checkout_*` `sessionStorage` immediately after `POST api/venta/procesar/` returns `201`, even when `estado_pago === 'Pendiente'`. Since real/sandbox Wompi confirmation happens asynchronously via webhook (`wompi.py:135-170`) while the user leaves for `checkout.wompi.co` and returns to `/pago?venta_id=<pk>`, clearing cart/forms before `Pagado`/`Simulado` destroys the user's cart and traveler/shipping data on `DECLINED`/`ERROR`/`VOIDED`/abandonment/expiration. Preserving `itemsCarrito` and `checkout_viajeros`/`checkout_envio` while `Pendiente` (and only clearing them upon observing `Pagado` or `Simulado`), paired with `M3` backend preserving DB `Items` until `Pagado`/`Simulado`, enables safe retry.
3. **Retry UUID collision on `Fallido` (`P0-02`)**: `compras.py:62-66` returns an existing `Venta` if `clave_operacion` matches, and `wompi.py:40` returns `checkout_url = None` if `venta.estado_pago != 'Pendiente'`. Therefore, when an order transitions to `'Fallido'` (either returned on `/pago?venta_id=...`, cancelled via `cancelarPedidoPendiente()`, or returned as `'Fallido'` from an expired `POST api/venta/procesar/`), `pago.vue` must clear `checkout_operacion` so the next click generates a new `clave_operacion` UUID.
4. **Misleading green modal & hidden errors (`P0-02`)**: `pago.vue:73,597-624` binds all `consultarPedido()` results to `mostrarModalExito` with a green checkmark and `"Pedido registrado"`, and renders `errorPago` (`364`) behind the `z-[100]` modal. Replacing `mostrarModalExito` with a status-driven modal state (`'Pagado' | 'Simulado' | 'Pendiente' | 'Fallido' | 'Revision' | 'Reembolsado'`) and rendering modal errors inside the dialog eliminates false success states and ensures actionable retry/cancel controls.
5. **Webhook vs browser-redirect race (`P0-02`)**: Because `EstadoPedidoView` (`vistas_pagos.py:30-35`) reads DB state without calling Wompi synchronously, returning from Wompi (`/pago?venta_id=<pk>&id=<tx_id>`) may initially see `'Pendiente'` for a few seconds until the webhook completes. Bounded polling (e.g. every `3000ms`, max `12` attempts = `36s`, stopped on terminal state or unmount, plus manual `"Consultar estado ahora"` button) resolves this smoothly without hanging or breaking on transient network errors.
6. **Date/timezone divergence (`P0-05`)**: Using `new Date().toISOString().split('T')[0]` (`carrito.vue:24`, `detalle-paquete.vue:38`) or browser-local `new Date()` (`carrito.vue:76-78`, `mis-reservas.vue:29,94-95`) shifts dates at 19:00–23:59 COT or in non-COT user devices relative to backend `TIME_ZONE = 'America/Bogota'`. Centralizing a shared Colombia date helper (building on `hoyEnColombia()` in `almacenOffline.js:14`) aligns frontend min-dates, cancellation tier previews, and timestamps with the backend.

---

## 3. Caveats

1. **No local runtime execution**: Per `INFORME_DIAGNOSTICO.md` Section 3.1, `node`/`npm`, `django`, and `docker` are not installed in this sandbox; all findings are from static source inspection (`view_file`, `grep`).
2. **Backend `M3` alignment assumptions**:
   - Assumes `M3` backend (`CompraSerializer` + `compras.py` + `Venta`) accepts `envio: { nombre, telefono, direccion, apto, ciudad }` as optional when cart has only `paquete` items and required when cart has any `producto` item, and accepts `'Otra'` (or any non-empty city string `2..100` chars) for `envio.ciudad` (matching `<option value="Otra">` in `pago.vue:332`). If backend requires a real city name when `'Otra'` is selected, `pago.vue` should add a conditional text input `ciudadOtra`.
   - Assumes `M3` backend (`compras.py` + `wompi.py`) preserves DB `Items` while `estado_pago == 'Pendiente'` and deletes purchased `Items` upon `Pagado`/`Simulado` confirmation (per `PROJECT.md:57`). Even if backend fails to preserve DB `Items`, keeping `localStorage` intact in `pago.vue` helps, though `header.vue:58` (`cargarDesdeBackend()`) on Wompi return reload would overwrite `itemsCarrito` with DB `Items` — hence backend + frontend preservation MUST ship together in `M3`.
   - Assumes `M3` backend updates `compras.py:59` `huella` to include normalized `envio` (or keeps `envio` outside `huella`; note that if backend does NOT include `envio` in `huella`, changing `envio` while keeping `clave_operacion` would return the old `Venta` with the old shipping address! Including `envio` in both backend `huella` and frontend `huellaPedido` is strictly safer).
3. **Scope boundary with `M4` and `M6b`**:
   - `useCatalogo.js:135` (`ReferenceError: itemsCarrito`), `useCarrito.js` `stock` hydration + `email` key in `login.vue`/`signup.vue`, and `carrito.vue` `+7` days only for `flexible` (`P0-07`) belong to `M4`. In `M3`, `carrito.vue` timezone fix (`P0-05`) should avoid breaking `M4`'s planned `flexible`-only change (easy to keep cleanly separated).
   - `axios.js:42-43` redirect to `/auth/login` without `?redirect=` and missing `data.refresh` guard are tracked in `P1-01`/`P2` (`M6b`).
4. **Wompi redirect query params**: Wompi appends `?id=<tx_id>&env=<test|prod>` to `WOMPI_REDIRECT_URL`. Since `wompi.py:46` appends `?venta_id=<pk>`, the return URL will look like `/pago?venta_id=123&id=1234-5678&env=prod`. `pago.vue` should read `route.query.venta_id` (and may detect `Boolean(route.query.id)` as an indicator that the user just returned from Wompi to trigger automatic bounded polling when `estado_pago === 'Pendiente'`).

---

## 4. Conclusion

### 4.1 Exact Frontend Implementation Strategy for `M3_checkout_wompi_tz`

#### A. Safe Storage & Normalization Helpers (`frontend_project/src/views/pago.vue`)
1. Add `safeJsonParse(raw, fallback)`:
   ```js
   const safeJsonParse = (raw, fallback) => {
     if (!raw) return fallback;
     try {
       const parsed = JSON.parse(raw);
       return parsed ?? fallback;
     } catch {
       return fallback;
     }
   };
   ```
2. Replace `pago.vue:45-52` with defensive merge + string coercion:
   ```js
   const DEFAULT_ENVIO = { nombre: '', telefono: '', direccion: '', apto: '', ciudad: '' };
   const rawEnvio = safeJsonParse(sessionStorage.getItem('checkout_envio'), {});
   const envio = ref({
     nombre: String(rawEnvio?.nombre ?? ''),
     telefono: String(rawEnvio?.telefono ?? ''),
     direccion: String(rawEnvio?.direccion ?? ''),
     apto: String(rawEnvio?.apto ?? ''),
     ciudad: String(rawEnvio?.ciudad ?? ''),
   });
   ```
3. Add `normalizarEnvio()` for both `huellaPedido` and `POST` payload:
   ```js
   const envioNormalizado = computed(() => {
     if (!requiereEnvio.value) return null;
     return {
       nombre: envio.value.nombre.trim(),
       telefono: envio.value.telefono.trim(),
       direccion: envio.value.direccion.trim(),
       apto: envio.value.apto.trim(),
       ciudad: envio.value.ciudad.trim(),
     };
   });
   ```
4. Replace `pago.vue:166` `JSON.parse(...)` with `const viajeros = safeJsonParse(sessionStorage.getItem('checkout_viajeros'), []);` (forcing `Array.isArray(viajeros) ? viajeros : []`).
5. Replace `pago.vue:91-98` `obtenerClaveOperacion()` with `safeJsonParse` + include `envioNormalizado.value` in `huellaPedido` (`pago.vue:88-90`).

#### B. `P0-01` — Shipping Payload & Error Extraction (`frontend_project/src/views/pago.vue`)
1. In `finalizarProcesoDePago()` (`pago.vue:164-174`):
   ```js
   const payload = {
     clave_operacion: obtenerClaveOperacion(),
     novedades_turistas: Array.isArray(viajeros) ? viajeros : [],
     items: itemsSeleccionados.value.map(i => ({
       id: i.id,
       tipo: i.tipo,
       cantidad: i.cantidad,
       fecha_reserva: i.fecha_reserva ?? null,
     })),
     ...(requiereEnvio.value ? { envio: envioNormalizado.value } : {}),
   };
   ```
2. Add `extraerMensajeError(error, fallback)` to parse `error.response?.data?.error`, `detail`, `mensaje`, and DRF nested field errors (e.g. `envio.telefono[0]`) so `503` (`WompiUnavailable`) and `400` validation messages surface clearly.
3. Align `envio` input validation/UX: disable shipping inputs while `cargandoPago` is true; ensure `envio.ciudad` alignment with backend (`'Otra'` accepted or add optional free-text city input if backend requires specific city name).

#### C. `P0-02` — Checkout & Wompi State Machine (`frontend_project/src/views/pago.vue`)
Replace boolean `mostrarModalExito` (`pago.vue:25, 597`) with explicit `modalEstadoAbierto` driven by `resultadoPedido.value?.estado_pago`:

| `estado_pago` | UI Theme / Icon / Title | Cart (`useCarrito`) & `sessionStorage` | `checkout_operacion` | Available Actions |
|---|---|---|---|---|
| `Pagado` | **Emerald** checkmark · `"¡Pago confirmado!"` | **Clear** purchased items (`limpiarCompraConfirmada`) + `actualizarStockLocal` + `cargarDesdeBackend()` | Clear | `"Ver mis reservas"` (if tours) / `"Ver mis productos"` (if products) / `"Volver al inicio"` |
| `Simulado` | **Teal/Cyan** badge `"Modo prueba · Sin cobro real"` · `"Pedido simulado registrado"` | **Clear** purchased items + `actualizarStockLocal` + `cargarDesdeBackend()` | Clear | Same navigation buttons |
| `Pendiente` | **Amber** clock/spinner · `"Pago pendiente de confirmación"` | **PRESERVE** `itemsCarrito`, `checkout_viajeros`, `checkout_envio`. Save `checkout_pending_venta` (`{ venta_id, items }`). | Keep while `Pendiente` (so same unsubmitted checkout is idempotent); clear if cancelled/expired | `"Continuar en Wompi"` (`v-if="esUrlWompiSegura(checkout_url)"`), `"Consultar estado ahora"`, `"Cancelar pedido pendiente"` |
| `Fallido` | **Red** alert X · `"Pago no completado"` (`"Pago fallido o pedido vencido. El inventario fue liberado y tu carrito se conservó."`) | **PRESERVE** `itemsCarrito`, `checkout_viajeros`, `checkout_envio` | **CLEAR** `checkout_operacion` & `checkout_pending_venta` so retry generates a new UUID | `"Reintentar pago"` (closes modal, clears `?venta_id` via `router.replace('/pago')`), `"Volver al carrito"` |
| `Revision` | **Amber** warning · `"Pago en revisión"` (late approval — contact support with `#venta_id`) | Clear `checkout_pending_venta` (and `cargarDesdeBackend()`) | **CLEAR** (prevent blind double charge) | `"Volver al inicio"` (do NOT offer blind retry) |
| `Reembolsado` | **Slate/Neutral** info · `"Pago anulado o reembolsado"` | Clear `checkout_pending_venta` (and `cargarDesdeBackend()`) | **CLEAR** | `"Volver al inicio"` / `"Ir al catálogo"` |

Key behavioral details to implement in `pago.vue`:
1. **`finalizarProcesoDePago()`**:
   - Store `const itemsComprados = itemsSeleccionados.value.map(i => ({ id: i.id, tipo: i.tipo, cantidad: i.cantidad }))` before POST.
   - On `POST api/venta/procesar/` success:
     - If `data.estado_pago === 'Simulado'` (or `'Pagado'`): call `limpiarCompraConfirmada(itemsComprados)` (updates stock, removes only those `(id, tipo)` items from `itemsCarrito.value`, calls `cargarDesdeBackend()`, clears `checkout_operacion`, `checkout_viajeros`, `checkout_envio`, `checkout_pending_venta`), open modal in `Simulado`/`Pagado` state.
     - If `data.estado_pago === 'Pendiente'`: save `sessionStorage.setItem('checkout_pending_venta', JSON.stringify({ venta_id: data.venta_id, items: itemsComprados }))`, do **NOT** touch `itemsCarrito` or `checkout_viajeros`/`checkout_envio`, open modal in `Pendiente` state.
     - If `data.estado_pago === 'Fallido'` (edge case: reused expired `clave_operacion`): clear `checkout_operacion` and `checkout_pending_venta`, keep cart/forms, open modal in `Fallido` state so user can click `"Reintentar pago"`.
2. **Return from Wompi (`onMounted`) & Bounded Polling**:
   - When `route.query.venta_id` is present: call `consultarPedido({ iniciarPolling: true })`.
   - Inside `consultarPedido()`: guard with `if (consultandoPedido.value) return;`; clear `modalError.value`; call `GET api/venta/${encodeURIComponent(ventaId)}/estado/`.
   - On terminal/confirmed states (`Pagado`, `Simulado`): stop polling, call `limpiarCompraConfirmada(pendingItems)` (reading `checkout_pending_venta` if present, plus `cargarDesdeBackend()`).
   - On `Fallido`: stop polling, clear `checkout_operacion` & `checkout_pending_venta`, preserve cart/forms, display red error modal.
   - On `Revision` / `Reembolsado`: stop polling, clear `checkout_operacion` & `checkout_pending_venta`, display respective modal.
   - On `Pendiente`: if `iniciarPolling` (e.g. returned from Wompi with `route.query.venta_id` or `route.query.id`) and attempts `< 12` (max ~36s at `3000ms` interval), schedule next poll via `setTimeout` and clean up timer in `onBeforeUnmount`.
   - On network/HTTP error during polling: increment consecutive error counter; do NOT clear cart or show fake success; show `modalError` inside the modal (`role="alert"`) and allow manual `"Consultar estado ahora"`.
3. **Cancel Pending Order (`cancelarPedidoPendiente`)**:
   - Guard with `if (cancelandoPedido.value || !resultadoPedido.value?.venta_id) return;`.
   - `POST api/venta/${encodeURIComponent(resultadoPedido.value.venta_id)}/cancelar/`, stop polling, clear `checkout_operacion` & `checkout_pending_venta`, then call `consultarPedido()` (or transition modal directly to `Fallido` with message `"Pedido cancelado; inventario y cupos liberados. Tu carrito sigue intacto."`).
   - Render `modalError` inside the modal dialog (`role="alert"`) so failures are visible above the `z-[100]` overlay.
4. **Button & Link Guards**:
   - Add `if (cargandoPago.value) return;` in `aceptarTerminosYProceder()` and `:disabled="cargandoPago"` on the terms-modal submit button (`pago.vue:587`).
   - Add `:disabled="consultandoPedido || cancelandoPedido"` on `"Consultar estado"` and `"Cancelar pedido pendiente"` buttons (`pago.vue:617-618`).
   - Validate `esUrlWompiSegura(url)` (`/^https:\/\/checkout\.wompi\.co\//i.test(url)`) before rendering `"Continuar en Wompi"`, and disable/show `"Redirigiendo a Wompi..."` on click to prevent double navigation.
   - Fix typo `"Volver al Incio"` -> `"Volver al inicio"` (`pago.vue:621`).

#### D. `P0-05` — Frontend `America/Bogota` Date Alignment
Create a small shared date utility (e.g., `frontend_project/src/utils/fechaColombia.js` or re-export from `almacenOffline.js`) and update the checkout/order views:
1. `hoyEnColombia()` -> `new Date().toLocaleDateString('en-CA', { timeZone: 'America/Bogota' })` (`YYYY-MM-DD`).
2. `sumarDiasISO(fechaIso, dias)` -> pure UTC calendar arithmetic:
   ```js
   export const sumarDiasISO = (fechaIso, dias) => {
     const [y, m, d] = fechaIso.split('-').map(Number);
     return new Date(Date.UTC(y, m - 1, d + dias)).toISOString().split('T')[0];
   };
   ```
3. `diasDesdeHoyColombia(fechaIso)` -> `(Date.UTC(y, m - 1, d) - Date.UTC(hy, hm - 1, hd)) / 86400000` using `hoyEnColombia()`.
4. `formatearFechaHoraColombia(iso)` -> `new Intl.DateTimeFormat('es-CO', { ..., timeZone: 'America/Bogota' }).format(new Date(iso))`.
5. **Files to update for `P0-05`**:
   - `frontend_project/src/views/carrito.vue:21-25, 76-85`: Use `sumarDiasISO(hoyEnColombia(), 7)` (matching backend `compras.py:30` `>= localdate + 7d`; note `M4` will additionally restrict `+7` to `tipo_paquete === 'flexible'`), and compare `tour.fecha_reserva < minDateStr` as `YYYY-MM-DD` strings (eliminating `new Date()` local/UTC drift).
   - `frontend_project/src/views/detalle-paquete.vue:38`: Replace `new Date().toISOString().split('T')[0]` with `hoyEnColombia()`.
   - `frontend_project/src/views/mis-reservas.vue:29, 92-98`: Replace `fechaLocalHoy()` with `hoyEnColombia()`, and `diasHastaActividad()` with `diasDesdeHoyColombia(fechaIso)`.
   - `frontend_project/src/views/mis-productos.vue:207-213`: Add `timeZone: 'America/Bogota'` to `formatDate(iso)` (and use `timeZone: 'America/Bogota'` if `pago.vue` displays `vence_en`).

---

## 5. Verification Method

1. **Frontend Build Check** (in environment with Node `>=20.19` / `>=22.12`):
   ```bash
   cd frontend_project
   npm ci
   npm run build
   ```
   Verify exit code `0` and zero Vite/Vue compilation or template syntax errors.
2. **File & Contract Verification** (inspecting modified files + backend counterpart):
   - Verify `pago.vue`:
     - `finalizarProcesoDePago` sends `envio: { nombre, telefono, direccion, apto, ciudad }` when `requiereEnvio` is true and omits it when false; `huellaPedido` includes normalized `envio`.
     - `itemsCarrito` and `checkout_viajeros`/`checkout_envio` are NOT cleared when `estado_pago === 'Pendiente'` or `'Fallido'`; only cleared on `'Pagado'` or `'Simulado'`.
     - `checkout_operacion` is cleared on `'Fallido'`, `'Revision'`, `'Reembolsado'`, or cancellation so retry generates a new `clave_operacion` UUID.
     - Status modal renders distinct visual states per `estado_pago` (never green checkmark on `'Fallido'`), displays `modalError` inside the modal, uses `safeJsonParse`, and guards all submit/poll/cancel buttons.
   - Verify `carrito.vue`, `detalle-paquete.vue`, `mis-reservas.vue`, `mis-productos.vue` have zero `new Date().toISOString().split('T')[0]` or un-zoned `fechaLocalHoy` / `diasHastaActividad` calls.
3. **Manual / E2E Browser & Wompi Sandbox Matrix** (after `M3` backend + frontend are deployed to staging):
   - **Physical product checkout (`P0-01`)**: Add `producto` -> go to `/pago` -> verify shipping form required -> submit -> verify `POST /api/venta/procesar/` payload contains `envio` and `Venta` persists `envio_*` fields.
   - **Tours-only checkout (`P0-01`)**: Add `paquete` only -> `/pago` hides shipping form -> `POST /api/venta/procesar/` succeeds without `envio`.
   - **Wompi `DECLINED` / Cancel (`P0-02`)**: With `CHECKOUT_MODE=pending` & `PAYMENT_PROVIDER=wompi` (sandbox), trigger `DECLINED` or click `"Cancelar pedido pendiente"` -> verify redirect/return shows **red error modal** (not green `"Pedido registrado"`), cart items + shipping + viajeros remain intact, clicking `"Reintentar pago"` generates a new `clave_operacion` and opens a fresh Wompi checkout URL.
   - **Wompi `APPROVED` (`P0-02`)**: Complete sandbox payment -> return to `/pago?venta_id=...&id=...` -> verify polling transitions `'Pendiente'` -> `'Simulado'` (or `'Pagado'` in prod), clears purchased items from DB + `localStorage` + `sessionStorage`.
   - **Timezone boundary (`P0-05`)**: Test at `19:05 America/Bogota` (`00:05 UTC` next day) or with browser TZ set to `Europe/London`/`UTC`: `carrito.vue` min-date and `mis-reservas.vue` `diasHastaActividad` match backend `America/Bogota` date.
4. **Invalidation Conditions**:
   - Any change to backend `CompraSerializer` shipping field names (must stay `envio.{nombre, telefono, direccion, apto, ciudad}`), `EstadoPedidoView` response keys, or `Venta.estado_pago` enum values invalidates the corresponding contract section above.
   - If `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`) is modified, that violates the critical git constraint (verified clean in this read-only exploration).
