# Hard Handoff — `explorer_m6b_3` (`M6b_p1_frontend`, Wave 3 Step a)

**Core Summary**: Verified line-by-line implementation plan for `worker_m6b` covering: (1) silent error swallowing & missing loading/error UI in `experiencias-dashboard.vue`, `GestionReservas.vue`, `productos.vue`, `paquetes.vue` (+ `composables/gestion-tours/paquetes.js`), and `MisExperiencias.vue`; (2) `P1-10` / `P1-02` accessibility gaps (clickable `<div>`/`<li>`/`<h3>` elements, hover-only `opacity-0` actions, missing `aria-label`/dialog attributes, `<html lang="es">`); (3) removal of simulated ETA (`mis-productos.vue`) and invented static metrics (`home.vue`, plus copy accuracy in `detalle-paquete.vue`, `VentasProveedor.vue`, `catalogo.vue`); and (4) all 5 M3–M5 frontend carry-forwards (`pago.vue`, `liquidacion.vue`, `detalle-paquete.vue`, `carrito.vue`/`useCarrito.js`, `signup.vue`). All recommendations respect strict `M6b` file ownership (`frontend_project/src/**`, `frontend_project/index.html`, `frontend_project/vite.config.js`, `frontend_project/public/**`).

---

## 1. Observation

### 1.1 Silent Error Swallowing & Missing Loading/Error UI
1. **`frontend_project/src/views/experiencias-dashboard.vue`**:
   - `line 7`: `const isLoading = ref(true);` is updated in `fetchData` (`lines 21, 29`), **but `isLoading` is never referenced in `<template>` (`lines 116-415`)**.
   - `lines 26-28`: `catch (error) { console.error('Error fetching dashboard data:', error); }` swallows load errors; `registro.value` stays `[]`, rendering `"No se encontraron tours con los filtros aplicados"` (`line 205`) / `"No se encontraron resultados..."` (`line 309`).
   - `lines 35-37`: `g.tour.toLowerCase()` and `t.nombre.toLowerCase()` lack null-safety if fields are empty.
   - `lines 96-98`: `handleFileUpload` `catch (error)` only calls `console.error('Error uploading evidence:', error);` — upload failures give zero feedback to the agency.
2. **`frontend_project/src/components/perfil/GestionReservas.vue`**:
   - `lines 571-572`: `const loading = ref(false)` and `const error = ref(null)` are declared and updated in `fetchGestionReservas` (`lines 708-722`), **but neither `loading` nor `error` is rendered anywhere in `<template>` (`lines 1-560`)**. Also `fetchGestionReservas` (`line 709`) does not reset `error.value = null` before retrying.
   - `lines 147-151` and `line 349`: empty states use light-theme classes (`border-slate-100 bg-slate-50/20 text-slate-700 text-slate-400` / `bg-slate-50 border-slate-200`) on the dark `#050a09` background.
   - `lines 737, 768-770, 807-808, 829-831, 858-861`: action failures use blocking `alert(...)` without extracting `err.response?.data?.error` or `err.response?.data?.detail`.
3. **`frontend_project/src/views/productos.vue`**:
   - `lines 52-59`: `fetchProductos` has no `isLoading` or `errorCarga` state; `catch (error)` (`lines 56-58`) only logs `console.error('Error cargando productos:', error);`. On failure, `listadoProductos.value` stays empty (or stale from the previous tab), showing `"Sin productos en este catálogo"` and `"🌱 Inventario saludable"` (`line 226`).
   - `lines 41-42`: `p.nombre.toLowerCase()` and `p.sku.toLowerCase()` lack null-guards (`p.sku` could be null).
4. **`frontend_project/src/views/paquetes.vue` & `frontend_project/src/composables/gestion-tours/paquetes.js`**:
   - `paquetes.js:3-10`: `paquetes()` catches errors with `console.error(...)` and returns `undefined` instead of rethrowing.
   - `paquetes.vue:92-94, 109-112`: `paquetesTraidos.value = await paquetes()` has no `try/catch`, no `isLoadingPaquetes`, and no `errorPaquetes`. If `GET api/pack/` fails, `paquetesTraidos.value` becomes `undefined` (`tours.vue:18` treats `!props.datos` as `[]`, showing `"Inventario Vacío"`).
   - `paquetes.vue:98, 104, 167`: `errorActividades` is only passed to `<Formulario :error-datos="errorActividades" />` and is not shown on the main view.
5. **`frontend_project/src/views/MisExperiencias.vue`**:
   - `lines 18-28`: `isLoading` is rendered (`lines 135-137`), **but `catch (error)` (`lines 23-25`) only logs `console.error`**. On load failure, `experiencias.value` stays `[]`, displaying `"Aún no tienes experiencias registradas"` (`line 184`).
   - `lines 37-52`: `submitRating` `catch (error)` (`lines 47-49`) only logs `console.error`; modal stays open with zero error message.
   - `lines 82-85`: `downloadPack` uses blocking `alert(...)` instead of `useNotificacion()`.
6. **Related silent catches verified in adjacent views**:
   - `frontend_project/src/views/feedback-experiencia.vue:24-26, 39-41, 56-58`: no `isLoading` or error banners for `fetchData`, `submitRating`, or `downloadImage`.
   - `frontend_project/src/views/gestion-reservas-view.vue:16-18`: `fetchPerfil` swallows errors silently (`console.error`).
   - `frontend_project/src/views/perfil-empresa.vue:366-368, 414`: `errorMsg` is set on save error (`line 414`) and `fetchPerfil` swallows error (`line 367`), and `errorMsg` is not rendered in `<template>` (`lines 147-159`).

### 1.2 Accessibility (`P1-10` / `P1-02`)
Verified directly in templates:
- **`frontend_project/index.html:2`**: `<html lang="">` (empty language attribute).
- **`experiencias-dashboard.vue`**:
  - `line 295`: Desktop table action buttons (`Ver Detalles`, `Subir fotos`) are inside `opacity-0 group-hover:opacity-100`, invisible to keyboard-only and touch users at `md+`.
  - `line 243` (mobile details eye icon), `line 335` (modal close `×`), `lines 246, 296, 300, 331, 388`: missing `type="button"` and `aria-label` on icon-only buttons (`243, 335`).
  - `lines 319-322`: modal lacks `role="dialog" aria-modal="true" aria-labelledby="modal-experiencia-titulo"` and `@keydown.esc="mostrarModalTuristas = false"`.
- **`GestionReservas.vue`**:
  - `lines 87-91` (Nivel 1 package cards `@click="selectPackage(grupo)"`) and `lines 156-160` (Nivel 2 date cards `@click="selectDate(fechaObj)"`): clickable `<div>` elements without `role="button"`, `tabindex="0"`, keyboard Enter/Space handlers, or focus ring.
  - `lines 455, 504`: confirmation modals lack `role="dialog" aria-modal="true"` and Escape handlers.
- **`productos.vue`**:
  - `line 229`: `<li v-for="prod in productosAlertaStock" ... @click="verDetallesProducto(prod)">` — clickable `<li>` with no keyboard support/button element.
- **`frontend_project/src/components/gestion-productos/tabla-productos.vue`**:
  - `lines 79, 84, 153`: clickable `<div>` thumbnail (`line 79`) and clickable `<h3>` titles (`lines 84, 153`) calling `emit('verDetalles', prod)` without button semantics or keyboard support.
  - `line 183`: desktop action buttons use `opacity-40 group-hover:opacity-100` without `group-focus-within:opacity-100`; icon-only buttons (`lines 184, 187`) lack `type="button"` and `aria-label`.
- **`frontend_project/src/components/gestion-catalogo/tours.vue`**:
  - `lines 114, 123, 204`: clickable `<div>` thumbnail (`line 114`) and clickable `<h3>` titles (`lines 123, 204`) calling `emit('verDetalles', tour)` without button semantics or keyboard support; icon-only buttons (`lines 265, 268`) lack `type="button"` and `aria-label`.
- **`MisExperiencias.vue`**:
  - `lines 171-173`: `<div v-if="searchDate" @click="searchDate = ''">` — clickable `<div>` clear button.
  - `line 241`: download evidence button uses `opacity-0 group-hover/pic:opacity-100` (invisible on touch/keyboard) and lacks `type="button"` and `aria-label`.
  - `lines 279-282, 289`: rating modal lacks `role="dialog" aria-modal="true"` + Escape handler; star buttons (`line 289`) lack `type="button"` and `:aria-label`.
- **`carrito.vue`**:
  - `lines 239-260`: `<label>` wraps `<button @click="toggleTodos">` (invalid HTML nesting).
  - `lines 299, 444`: custom checkbox buttons lack `type="button"`, `role="checkbox"`, `:aria-checked`, and `:aria-label`.
  - `lines 366-374, 476-484`: delete buttons use `opacity-0 group-hover:opacity-100` (invisible on touch/keyboard) and lack `type="button"` and `aria-label`.
  - `lines 379, 386, 489, 496`: `-`/`+` quantity buttons lack `type="button"` and `aria-label`.
- **`favoritos.vue`**:
  - `lines 213-221, 297-305`: delete buttons use `opacity-0 group-hover:opacity-100` and lack `type="button"` and `aria-label`.
- **`feedback-experiencia.vue`**:
  - `lines 114, 117`: carousel prev/next buttons use `opacity-0 group-hover:opacity-100`, missing `type="button"` and `aria-label`.
  - `lines 123-126`: clickable `<div>` carousel dots.
  - `line 145`: star buttons lack `type="button"` and `:aria-label`.
- **`home.vue`**:
  - `lines 288-293`: clickable `<div>` experience cards (`@click="router.push('/catalogo/tours')"`) without link/button keyboard support; `line 321` uses `opacity-0 group-hover:opacity-100`.
- **`header.vue`**:
  - `lines 144, 160` (cart/favorites buttons), `line 180` (dropdown trigger), `line 281` (mobile hamburger): missing `type="button"`, `aria-label` (on `144, 160, 281`), and `aria-haspopup`/`aria-expanded` (`180, 281`).
- **Modals & carousels**:
  - `detalle-paquete.vue:386-401`, `detalle-producto.vue:193-208`, `detalles-producto.vue:139-144, 165`, `detalles-tour.vue:140-156, 184`: `opacity-0 group-hover:opacity-100` carousel arrows and icon-only close buttons without `type="button"` / `aria-label`.

### 1.3 Simulated & Static Claims Across `frontend_project/src/**`
Full `rg` scan across `frontend_project/src/` found:
- **`frontend_project/src/views/mis-productos.vue`** (consumes backend `STATE_TIMELINE` simulation from `autenticacion/views.py:2501-2541`):
  - `lines 395-404`: renders simulated ETA banner: `Llegará a <strong>{{ order.proximo_estado }}</strong> en aprox. <strong class="eta-time">{{ formatHours(order.horas_para_proximo) }}</strong>`.
  - `lines 13, 38-44, 210-217`: `now`, `ticker` (`setInterval`), and `formatHours` exist exclusively for that simulated ETA; `lines 905-919, 1312, 1343` are `.mp-eta` / `.eta-time` CSS.
  - `lines 237, 333`: claim `"Seguimiento en tiempo real de tus pedidos"` / `"con seguimiento en tiempo real"`.
- **`frontend_project/src/views/home.vue`**:
  - `lines 94-99` & `247-264`: static invented stats bar (`'120+'` Experiencias únicas, `'4,800+'` Viajeros satisfechos, `'38'` Comunidades aliadas, `'98%'` Recomendación).
  - `line 489`: `"Más de 120 experiencias únicas en la selva amazónica..."`.
- **`frontend_project/src/views/detalle-paquete.vue:799`**: `"Confirmación instantánea"` (checkout confirmation is asynchronous via Wompi webhook/polling).
- **`frontend_project/src/components/perfil/VentasProveedor.vue:496`**: `"Monitorea y gestiona el ciclo completo de tus pedidos en tiempo real"`.
- **`frontend_project/src/views/catalogo.vue:528`**: `"Actualizando en tiempo real"` next to a pulsing green dot.
- **Verified clean / already remediated**: `dashboard.vue` (`roleMetadata` has no demo numbers), `InformacionAvanzada.vue` (honest manual review copy), `footer.vue` (dynamic `useConfigLegal`, real `/terminos` and `/privacidad` links, no `RNT No. 12345`).

### 1.4 M3–M5 Frontend Carry-Forwards
1. **`pago.vue` shipping `maxlength` (`lines 676-733`) vs `Venta` model (`autenticacion/models.py:519-523`) & `EnvioCompraSerializer` (`autenticacion/schemas.py:12-17`)**:
   - `envio_nombre` (`models.py:519`, `schemas.py:13`): `max_length=150` — `pago.vue:676` (`v-model="envio.nombre"`) has no `maxlength`.
   - `envio_telefono` (`models.py:520`, `schemas.py:14`): `max_length=30` — `pago.vue:686` (`v-model="envio.telefono"`) has no `maxlength`.
   - `envio_direccion` (`models.py:521`, `schemas.py:15`): `max_length=255` — `pago.vue:719` (`v-model="envio.direccion"`) has no `maxlength`.
   - `envio_apto` (`models.py:522`, `schemas.py:16`): `max_length=120` — `pago.vue:729` (`v-model="envio.apto"`) has no `maxlength`.
   - `envio_ciudad` (`models.py:523`, `schemas.py:17`): `max_length=100` — `pago.vue:697` is a `<select>` with fixed city options (max 12 chars), so no `maxlength` attribute applies.
2. **`liquidacion.vue:225` & `liquidacion.vue:1016`**:
   - `lines 225-228`: `const montoParsed = computed(...)` is unused anywhere in `liquidacion.vue` (`confirmarRetiro` at `line 232` calls `parseMontoRaw(retiroMonto.value)` directly).
   - `line 1016`: `placeholder="Celular de 10 dígitos (ej. 3001234567)"` — verified benign Colombian cell phone example (only flagged in M5 grep because `12345` is a substring of `3001234567`; not a dummy RNT).
3. **`detalle-paquete.vue:248-265`**:
   - `consultarCupos(tour.value.fecha_realizacion)` is called on mount for `fijo` tours (`lines 131-133`), which sets `cargandoCupos` and `errorCupos`.
   - However, in `handleAccion` (`lines 248-265`), `if (cargandoCupos.value)` (`257-260`) and `if (errorCupos.value)` (`261-264`) are nested **inside** `if (esFlexible.value)`. For a `fijo` tour, if `consultarCupos` is still loading or failed (`errorCupos` non-empty, `cuposDisponibles === null`), `handleAccion` bypasses both checks and `cuposDisponibles !== null` (`line 267`) and submits to `POST api/carrito/`.
4. **`carrito.vue:44-60` & `useCarrito.js:205-220`**:
   - `useCarrito.js:205-220`: `actualizarFecha` mutates `item.fecha_reserva = nuevaFecha || null`, fires `axios.patch(...)` without returning the Promise, and on `.catch()` silently rolls back `item.fecha_reserva = anterior`.
   - `carrito.vue:43-61`: `manejarCambioFecha` calls `actualizarFecha(item.uuid, nuevaFecha)` synchronously without awaiting, then queries `obtenerCuposDisponibles(item.id, nuevaFecha)` and stores `cuposStatus.value[item.uuid]` for `nuevaFecha`. If the `PATCH` rejects and rolls back `item.fecha_reserva`, `cuposStatus[item.uuid]` retains the rejected date's quota and the user receives no error message.
5. **`signup.vue:288-320, 445, 454-464`**:
   - `line 445` (`#tourist-phone`): lacks `maxlength="20"` (`Turista.numero_telefonico` `max_length=20` in `models.py:94`), `:aria-invalid="Boolean(MensajeErrorTelefono)"`, `:aria-describedby`, and inline `<small v-if="MensajeErrorTelefono" id="tourist-phone-error" class="field-error">{{ MensajeErrorTelefono }}</small>`. (Also `#organization-phone` at `line 470` lacks `maxlength="20"` matching `Agencia`/`Proveedor.numero_telefonico` `max_length=20` at `models.py:50,79`.)
   - `lines 454-464` (`#agency-name` / `#company-name`): lacks `maxlength="50"` matching `Agencia.nombre_agencia` (`models.py:47`) and `Proveedor.nombre_empresa` (`models.py:70`).
   - `lines 288-320` (`registrarCuenta` `catch`): does not inspect `data?.nombre_agencia?.[0]` or `data?.nombre_empresa?.[0]` when setting `MensejeErrorUsername` or `errorGeneral`.

---

## 2. Logic Chain

1. **Silent error swallowing (`1.1`)**: Because `fetchData` (`experiencias-dashboard.vue`), `fetchGestionReservas` (`GestionReservas.vue` lacking template bindings), `fetchProductos` (`productos.vue`), `paquetes` (`paquetes.js`/`paquetes.vue`), and `fetchData`/`submitRating` (`MisExperiencias.vue`) log to `console.error` without rendering error/loading states (and `paquetes.js` returns `undefined`), API failures look indistinguishable from empty data or silent no-ops. Adding reactive `isLoading` + `error` states, Retry buttons, and `useNotificacion()` toasts resolves all 5 views without backend edits.
2. **Accessibility (`1.2`)**: Keyboard and touch users cannot activate clickable `<div>`/`<li>`/`<h3>` elements (no focusability or Enter/Space activation), cannot see or reach `opacity-0 group-hover:opacity-100` controls, and lack accessible names on icon-only buttons and dialog semantics on modals. Converting click targets to `<button type="button">` (or adding `role="button"`/`tabindex="0"`/`@keydown.enter`/`@keydown.space`), replacing hover-only `opacity-0` with visible or `sm:opacity-0 sm:group-hover:opacity-100 focus-visible:opacity-100`, adding `aria-label` + `role="dialog" aria-modal="true"` + `@keydown.esc`, and setting `<html lang="es">` resolves `P1-10`/`P1-02` A11y issues.
3. **Simulated & static claims (`1.3`)**: Since `autenticacion/views.py` is outside `M6b` ownership, removing the simulated ETA block and `formatHours`/`ticker` in `mis-productos.vue` eliminates client-side display of simulated `STATE_TIMELINE` ETAs regardless of backend payload. Replacing invented static metrics in `home.vue` with qualitative platform pillars and tightening overclaiming copy in `home.vue`, `mis-productos.vue`, `detalle-paquete.vue`, `VentasProveedor.vue`, and `catalogo.vue` removes all unverified claims.
4. **M3–M5 carry-forwards (`1.4`)**: Adding `maxlength` matching `Venta` and `Agencia`/`Proveedor`/`Turista` model caps prevents avoidable 400 truncation/validation errors; removing unused `montoParsed` eliminates dead code; hoisting `cargandoCupos`/`errorCupos` checks outside `if (esFlexible.value)` prevents `fijo` tours from bypassing failed quota checks; awaiting `actualizarFecha` with rollback status sync keeps `cuposStatus` consistent with `item.fecha_reserva`; and adding inline phone error binding + `nombre_agencia`/`nombre_empresa` error extraction completes `signup.vue` validation UX.

---

## 3. Concrete Implementation Plan for `worker_m6b`

> **Ownership guard**: Only edit files under `frontend_project/src/**` and `frontend_project/index.html`.
> **Coordination with `M6b_2`**: `explorer_m6b_2` owns tab/state-transition logic in `VentasProveedor.vue` (`TAB_STATE_MAP`, `NEXT_STATE_MAP`) and `GestionReservas.vue:309-333, 615-619`. Do not alter those state maps while applying the edits below.

### Edit Group A — Silent Error Swallowing & User Feedback

1. **`frontend_project/src/views/experiencias-dashboard.vue`**:
   - Import `useNotificacion` from `@/composables/useNotificacion` (`const { mostrarNotificacion } = useNotificacion()`).
   - Add `const errorCarga = ref('');` and `const errorSubida = ref('');` next to `isLoading` (`lines 7-9`).
   - In `fetchData` (`lines 20-31`): set `errorCarga.value = '';` before `axios.get`; assign `metrics.value = data?.metrics || { total: 0, completadas: 0, pendientes: 0 };` and `registro.value = Array.isArray(data?.registro) ? data.registro : [];`; in `catch (error)`: set `errorCarga.value = error.response?.data?.error || error.response?.data?.detail || 'No pudimos cargar tus experiencias. Intenta nuevamente.';`.
   - In `filteredRegistro` (`lines 35-37`): guard `(g.tour || '').toLowerCase()` and `(t.nombre || '').toLowerCase()`.
   - In `handleFileUpload` (`lines 56-108`): reset `errorSubida.value = '';` before upload; after `await fetchData()` (`line 90`), call `mostrarNotificacion('Evidencias subidas correctamente.', 'exito')`; in `catch (error)` (`lines 96-98`): extract `const msg = error.response?.data?.error || error.response?.data?.detail || error.response?.data?.imagenes?.[0] || 'No se pudo subir la evidencia fotográfica.';`, set `errorSubida.value = msg;`, and call `mostrarNotificacion(msg, 'error')`.
   - In `<template>` (`lines 152-315`): wrap mobile cards (`line 203`) and desktop table (`line 255`) with:
     - `v-if="isLoading"` skeleton/spinner block (`px-8 py-16 text-center`),
     - `v-else-if="errorCarga"` error banner (`role="alert"`) with a `<button type="button" @click="fetchData">Reintentar</button>`,
     - `v-else` existing mobile + desktop views.
   - Inside modal (`line 340` or `369`): render `<div v-if="errorSubida" role="alert" ...>{{ errorSubida }}</div>`.

2. **`frontend_project/src/components/perfil/GestionReservas.vue`**:
   - Import `useNotificacion` from `@/composables/useNotificacion` (`const { mostrarNotificacion } = useNotificacion()`).
   - In `fetchGestionReservas` (`lines 708-722`): set `error.value = null;` at start (`line 709`); in `catch (err)` (`lines 716-719`): set `error.value = err.response?.data?.error || err.response?.data?.detail || 'Fallo de conexión con el servidor.';`.
   - In `<template>` inside `<div class="max-w-[1400px] mx-auto p-8 pt-10">` (`line 48`): add loading state (`v-if="loading"`) and error banner (`v-else-if="error"`, `role="alert"`) with `<button type="button" @click="fetchGestionReservas">Reintentar</button>`, and gate the sections (`line 51`) with `v-else-if="currentTab !== 'cancelaciones'"` and `v-else-if="currentTab === 'cancelaciones'"`.
   - Replace light-theme empty states at `lines 147-151` and `line 349` with dark glass classes (`glass-card border-dashed border-white/10 text-white/70` and `text-white/40`).
   - Replace `alert(...)` calls in `ejecutarDescarga` (`lines 737, 769`), `confirmarAnulacion` (`line 808`), `confirmarAnularSalida` (`line 831`), and `actualizarEstadoPedido` (`line 860`) with `mostrarNotificacion(err?.response?.data?.error || err?.response?.data?.detail || '<fallback>', 'error')` (and `mostrarNotificacion(..., 'warning')` at `line 737`; add success notifications `'Reserva anulada.'`, `'Salida rechazada.'`, `'Estado actualizado.'`).

3. **`frontend_project/src/views/productos.vue`**:
   - Add `const isLoading = ref(true);` and `const errorCarga = ref('');` near `line 34`.
   - In `listadoFiltrado` (`lines 41-42`): use `(p.nombre || '').toLowerCase().includes(q) || (p.sku || '').toLowerCase().includes(q)`.
   - In `fetchProductos` (`lines 52-59`): set `isLoading.value = true; errorCarga.value = '';`; set `listadoProductos.value = Array.isArray(response.data) ? response.data : [];`; in `catch (error)`: set `errorCarga.value = error.response?.data?.error || error.response?.data?.detail || 'No pudimos cargar tus productos. Intenta nuevamente.';`; in `finally`: `isLoading.value = false;`.
   - In `<main>` (`lines 210-217`): add `v-if="isLoading"` loading skeleton, `v-else-if="errorCarga"` error banner (`role="alert"`) with `<button type="button" @click="fetchProductos">Reintentar</button>`, and `v-else` `<TablaProductos ... />`.
   - In `<aside>` (`line 225`): gate empty stock-alert message so it shows `"Cargando..."` when `isLoading`, error notice when `errorCarga`, and `"🌱 Inventario saludable"` only when `!isLoading && !errorCarga && productosAlertaStock.length === 0`.

4. **`frontend_project/src/composables/gestion-tours/paquetes.js` & `frontend_project/src/views/paquetes.vue`**:
   - **`paquetes.js:3-10`**: rethrow the caught error (`throw error;`) just like `eliminarPaquete` (`line 18`) already does. (Verified safe: `recorridos-agencia.vue:354` already chains `.catch(() => null)`).
   - **`paquetes.vue`**:
     - Import `useNotificacion` (`const { mostrarNotificacion } = useNotificacion()`).
     - Add `const isLoadingPaquetes = ref(true);` and `const errorPaquetes = ref('');`.
     - Extract `const cargarPaquetes = async () => { isLoadingPaquetes.value = true; errorPaquetes.value = ''; try { const data = await paquetes(); paquetesTraidos.value = Array.isArray(data) ? data : []; } catch (error) { paquetesTraidos.value = []; errorPaquetes.value = error.response?.data?.error || error.response?.data?.detail || 'No pudimos cargar tus tours. Intenta nuevamente.'; } finally { isLoadingPaquetes.value = false; } };`.
     - Call `await cargarPaquetes()` in `onMounted` (`lines 110-112`) and in `onCargaMasivaExitosa` (`lines 92-94`, showing `mostrarNotificacion` if refresh fails).
     - Render `v-if="errorActividades"` warning banner and `v-if="isLoadingPaquetes"` / `v-else-if="errorPaquetes"` (with `Reintentar` button calling `cargarPaquetes`) above `<Tours>` (`lines 156-161`).

5. **`frontend_project/src/views/MisExperiencias.vue`**:
   - Import `useNotificacion` from `@/composables/useNotificacion` (`const { mostrarNotificacion } = useNotificacion()`).
   - Add `const errorCarga = ref('');` (`line 6`) and `const ratingError = ref('');` (`line 13`).
   - In `fetchData` (`lines 18-28`): reset `errorCarga.value = '';`; set `experiencias.value = Array.isArray(data) ? data : [];`; in `catch (error)`: set `errorCarga.value = error.response?.data?.error || error.response?.data?.detail || 'No se pudieron cargar tus experiencias. Intenta nuevamente.';`.
   - In `openRating` (`line 30`): reset `ratingError.value = '';`.
   - In `submitRating` (`lines 37-52`): reset `ratingError.value = '';`; on success call `mostrarNotificacion('Calificación guardada correctamente.', 'exito')`; in `catch (error)`: set `ratingError.value = error.response?.data?.error || error.response?.data?.detail || 'No se pudo guardar tu calificación. Inténtalo de nuevo.';`.
   - In `downloadPack` (`lines 82-85`): replace `alert(...)` with `mostrarNotificacion('Hubo un error al generar el archivo ZIP. Inténtalo de nuevo.', 'error')`.
   - In `<template>`:
     - After `v-if="isLoading"` (`line 137`), add `v-else-if="errorCarga"` error banner (`role="alert"`) with `<button type="button" @click="fetchData">Reintentar</button>` before `v-else` (`line 140`).
     - Inside rating modal (`before line 305`): render `<p v-if="ratingError" role="alert" class="text-sm text-rose-400 bg-rose-500/10 border border-rose-500/20 rounded-xl px-4 py-3">{{ ratingError }}</p>`.

6. **Adjacent low-risk error-surfacing fixes (`feedback-experiencia.vue`, `gestion-reservas-view.vue`, `perfil-empresa.vue`)**:
   - `feedback-experiencia.vue`: add `isLoading`, `errorCarga`, `errorRating`, and `useNotificacion()` for `fetchData`, `submitRating`, `downloadImage` (`lines 9-59`, render loading/error states in template).
   - `gestion-reservas-view.vue:12-21`: add `errorPerfil = ref('')` and display retry banner if `api/perfil/` fails (`lines 16-18`).
   - `perfil-empresa.vue`: render `<p v-if="errorMsg" role="alert" class="text-red-600 text-xs font-bold">{{ errorMsg }}</p>` near `line 158`, and surface `fetchPerfil` load errors (`line 367`).

---

### Edit Group B — Accessibility (`P1-10` / `P1-02`)

1. **`frontend_project/index.html:2`**: Change `<html lang="">` → `<html lang="es">`.
2. **`experiencias-dashboard.vue`**:
   - `line 295`: Remove `opacity-0 translate-x-2` from action container (`flex justify-end gap-3`) so desktop `Ver Detalles` and `Subir fotos` buttons are always visible to keyboard and touch users.
   - `lines 243, 246, 296, 300, 331, 335, 388`: Add `type="button"`. Add `aria-label="Ver detalles de la experiencia"` on `line 243` and `aria-label="Cerrar modal"` on `line 335`.
   - `line 319`: Add `role="dialog" aria-modal="true" aria-labelledby="modal-experiencia-titulo" tabindex="-1" @keydown.esc="mostrarModalTuristas = false"`; add `id="modal-experiencia-titulo"` on `<h3>` (`line 327`).
3. **`GestionReservas.vue`**:
   - `lines 87-91` (Nivel 1 package card) & `lines 156-160` (Nivel 2 date card): add `role="button" tabindex="0" @keydown.enter.prevent="selectPackage(grupo)" @keydown.space.prevent="selectPackage(grupo)"` (and `selectDate(fechaObj)` at `156`), `cursor-pointer`, and `focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#00f5d4]`.
   - `lines 455, 504`: add `role="dialog" aria-modal="true"` and `@keydown.esc` handlers (`closeCancelModal`, `closeCancelSalidaModal`).
4. **`productos.vue`**:
   - `line 229`: Replace `@click` on `<li>` with an inner `<button type="button" @click="verDetallesProducto(prod)" class="w-full text-left p-4 bg-rose-500/10 hover:bg-rose-500/20 rounded-xl border border-rose-500/20 flex justify-between items-start gap-4 transition-all cursor-pointer group/item focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-rose-400">` (move padding/border/bg from `<li>` to `<button>`).
5. **`frontend_project/src/components/gestion-productos/tabla-productos.vue`**:
   - `line 79`: Change `<div ... @click="emit('verDetalles', prod)">` to `<button type="button" :aria-label="\`Ver detalles de ${prod.nombre}\`" ... @click="emit('verDetalles', prod)">`.
   - `lines 84, 153`: Wrap `{{ prod.nombre }}` inside `<button type="button" @click="emit('verDetalles', prod)" class="text-left hover:text-emerald-400 transition-colors focus-visible:outline-none focus-visible:underline">...</button>` instead of `@click` directly on `<h3>`.
   - `line 183`: Change `opacity-40 group-hover:opacity-100` to `opacity-70 group-hover:opacity-100 group-focus-within:opacity-100`; add `type="button"` and `aria-label="Editar producto"` / `aria-label="Eliminar producto"` on `lines 184, 187`.
6. **`frontend_project/src/components/gestion-catalogo/tours.vue`**:
   - `line 114`: Convert clickable thumbnail `<div>` to `<button type="button" :aria-label="\`Ver detalles de ${tour.nombre}\`" @click="emit('verDetalles', tour)">`.
   - `lines 123, 204`: Wrap `{{ tour.nombre }}` in `<button type="button" @click="emit('verDetalles', tour)" class="text-left ...">` instead of `@click` on `<h3>`.
   - `lines 265, 268`: Add `type="button"`, `aria-label="Editar tour"` (`265`) and `aria-label="Eliminar tour"` (`268`).
7. **`MisExperiencias.vue`**:
   - `lines 171-173`: Change `<div v-if="searchDate" @click="searchDate = ''">` to `<button v-if="searchDate" type="button" @click="searchDate = ''" aria-label="Limpiar filtro de fecha" class="cursor-pointer text-white/40 hover:text-white transition-colors ml-2 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-emerald-400 rounded">`.
   - `line 241`: Change `opacity-0 group-hover/pic:opacity-100` to `sm:opacity-0 sm:group-hover/pic:opacity-100 focus-visible:opacity-100` and add `type="button" aria-label="Descargar foto de evidencia"`.
   - `lines 279-282`: Add `role="dialog" aria-modal="true" aria-labelledby="rating-modal-title" @keydown.esc="showRatingModal = false"` (`id="rating-modal-title"` on `<h3>` at `line 283`); add `type="button"` and `:aria-label="\`Calificar con ${i} ${i === 1 ? 'estrella' : 'estrellas'}\`"` on `line 289`; add `type="button"` on `lines 306, 309`.
8. **`carrito.vue`**:
   - `lines 239-260`: Replace `<label>` wrapping `<button>` with `<div class="flex items-center gap-3 select-none">` + `<button type="button" role="checkbox" :aria-checked="todoSeleccionado" aria-label="Seleccionar todos los ítems" ...>` + clickable `<span @click="toggleTodos" ...>` (no invalid `<button>` inside `<label>`).
   - `lines 299, 444`: Add `type="button" role="checkbox" :aria-checked="item.seleccionado" :aria-label="\`Seleccionar ${item.nombre}\`"`.
   - `lines 366-374, 476-484`: Change `opacity-0 group-hover:opacity-100` to `sm:opacity-0 sm:group-hover:opacity-100 focus-visible:opacity-100` and add `type="button" aria-label="Eliminar del carrito"`.
   - `lines 379, 386, 489, 496`: Add `type="button"` and `aria-label="Disminuir cantidad"` / `aria-label="Aumentar cantidad"`.
9. **`favoritos.vue`**:
   - `lines 213-221, 297-305`: Change `opacity-0 group-hover:opacity-100` to `sm:opacity-0 sm:group-hover:opacity-100 focus-visible:opacity-100`, add `type="button"` and `:aria-label="\`Eliminar ${item.nombre} de favoritos\`"`.
10. **`feedback-experiencia.vue`**:
    - `lines 114, 117`: Change `opacity-0 group-hover:opacity-100` to `sm:opacity-0 sm:group-hover:opacity-100 focus-visible:opacity-100`, add `type="button"` and `aria-label="Imagen anterior"` / `"Siguiente imagen"`.
    - `lines 123-126`: Replace clickable `<div>` pagination dots with `<button type="button" :aria-label="\`Ir a imagen ${index + 1}\`" ...>`.
    - `line 145`: Add `type="button"` and `:aria-label="\`Calificar con ${star} ${star === 1 ? 'estrella' : 'estrellas'}\`"`.
11. **`home.vue`**:
    - `lines 288-293`: Add `role="link" tabindex="0" @keydown.enter.prevent="router.push('/catalogo/tours')" @keydown.space.prevent="router.push('/catalogo/tours')"` and `focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-emerald-400`; at `line 321` add `group-focus-visible:opacity-100 group-focus-visible:translate-y-0`.
12. **`header.vue`**:
    - `line 144`: Add `type="button" aria-label="Ir al carrito"`.
    - `line 160`: Add `type="button" aria-label="Ir a mis favoritos"`.
    - `line 180`: Add `type="button" aria-haspopup="menu" :aria-expanded="menuAbierto" aria-label="Menú de usuario"`.
    - `line 281`: Add `type="button" :aria-expanded="mobileAbierto" :aria-label="mobileAbierto ? 'Cerrar menú' : 'Abrir menú'"`.
13. **Carousel/modal buttons in detail components**:
    - `detalle-paquete.vue:386-401`, `detalle-producto.vue:193-208`, `gestion-productos/detalles-producto.vue:139-144`: change `opacity-0 group-hover...:opacity-100` to `sm:opacity-0 sm:group-hover...:opacity-100 focus-visible:opacity-100` and add `type="button"` + `aria-label="Imagen anterior"` / `"Imagen siguiente"`.
    - `detalles-producto.vue:165` & `detalles-tour.vue:184`: add `type="button" aria-label="Cerrar detalle"`.

---

### Edit Group C — Simulated & Static Claims Removal

1. **`frontend_project/src/views/mis-productos.vue`**:
   - Remove simulated ETA block (`lines 395-404`, which renders `order.proximo_estado` and `order.horas_para_proximo` from backend `STATE_TIMELINE`).
   - Remove unused `now` (`line 13`), `ticker` (`lines 38-44`), `formatHours` (`lines 210-217`), and unused `.mp-eta` / `.eta-time` styles (`lines 905-919, 1312, 1343`).
   - Replace `"Seguimiento en tiempo real de tus pedidos"` (`line 237`) → `"Estado y seguimiento de tus pedidos"`.
   - Replace `"Cuando compres productos, aparecerán aquí con seguimiento en tiempo real."` (`line 333`) → `"Cuando compres productos, aparecerán aquí para consultar su estado."`.
2. **`frontend_project/src/views/home.vue`**:
   - `lines 94-99` & `247-264`: Replace the invented `stats` array (`'120+'`, `'4,800+'`, `'38'`, `'98%'`) with factual platform pillars (no fabricated figures), e.g.:
     ```js
     const pilares = [
       { titulo: 'Operadores Locales', detalle: 'Agencias y proveedores registrados', icon: '...' },
       { titulo: 'Pago Seguro', detalle: 'Checkout respaldado por Wompi', icon: '...' },
       { titulo: '1% Aporte Ecológico', detalle: 'Conservación en cada expedición', icon: '...' },
       { titulo: 'Rutas GPS', detalle: 'Seguimiento en campo por guías', icon: '...' },
     ];
     ```
     Update the stats bar template (`lines 254-262`) to render `pilar.titulo` and `pilar.detalle`.
   - `line 489`: Change `"Más de 120 experiencias únicas en la selva amazónica. Reserva con una comunidad local y vive algo que nunca olvidarás."` → `"Experiencias auténticas en la selva amazónica. Reserva con operadores locales y vive algo que nunca olvidarás."`.
3. **`frontend_project/src/views/detalle-paquete.vue:799`**:
   - Change `"Confirmación instantánea"` → `"Confirmación sujeta a pago verificado"`.
4. **`frontend_project/src/components/perfil/VentasProveedor.vue:496`**:
   - Change `"Monitorea y gestiona el ciclo completo de tus pedidos en tiempo real"` → `"Monitorea y gestiona el ciclo completo de tus pedidos"`.
5. **`frontend_project/src/views/catalogo.vue:528`**:
   - Change `"Actualizando en tiempo real"` → `"Catálogo actualizado"` (or `"Catálogo en línea"`).

---

### Edit Group D — M3–M5 Frontend Carry-Forwards

1. **`frontend_project/src/views/pago.vue` (`lines 676-733`)**:
   - `line 676` (`envio.nombre`): add `maxlength="150"`.
   - `line 686` (`envio.telefono`): add `maxlength="30"`.
   - `line 719` (`envio.direccion`): add `maxlength="255"`.
   - `line 729` (`envio.apto`): add `maxlength="120"`.
   - (`envio.ciudad` at `line 697` is a `<select>` whose options are well under `Venta.envio_ciudad` `max_length=100`.)
2. **`frontend_project/src/views/liquidacion.vue`**:
   - `lines 225-228`: Remove dead computed property `montoParsed`.
   - `line 1016`: Confirmed `placeholder="Celular de 10 dígitos (ej. 3001234567)"` is a valid sample phone placeholder, **no functional bug** (no edit required; optionally change `3001234567` if wishing to avoid substring `12345` regex hits).
3. **`frontend_project/src/views/detalle-paquete.vue` (`lines 248-266`)**:
   - Move `if (cargandoCupos.value)` (`lines 257-260`) and `if (errorCupos.value)` (`lines 261-264`) **outside** `if (esFlexible.value)` so they execute immediately after `if (esFlexible.value) { ... }` for both `flexible` and `fijo` tours before `if (cuposDisponibles.value !== null && cuposDisponibles.value <= 0)` (`line 267`).
4. **`frontend_project/src/composables/useCarrito.js` & `frontend_project/src/views/carrito.vue`**:
   - **`useCarrito.js:205-220`**: Make `actualizarFecha` `async`:
     ```js
     const actualizarFecha = async (uuid, nuevaFecha) => {
         const item = itemsCarrito.value.find(i => i.uuid === uuid);
         if (!item) return { ok: true };
         const anterior = item.fecha_reserva;
         item.fecha_reserva = nuevaFecha || null;

         if (item.db_id && nuevaFecha) {
             try {
                 await axios.patch(`api/carrito/${item.db_id}/`, { fecha_reserva: nuevaFecha });
                 return { ok: true, fechaActual: item.fecha_reserva };
             } catch (err) {
                 console.error('Error al sincronizar fecha:', err);
                 item.fecha_reserva = anterior;
                 const msg = err.response?.data?.error || err.response?.data?.fecha_reserva?.[0] || 'No se pudo actualizar la fecha seleccionada.';
                 return { ok: false, error: msg, fechaActual: anterior };
             }
         }
         return { ok: true, fechaActual: item.fecha_reserva };
     };
     ```
   - **`carrito.vue:43-61`**: In `manejarCambioFecha`, `const sync = await actualizarFecha(item.uuid, nuevaFecha);`.
     - If `sync && !sync.ok`: call `mostrarNotificacion(sync.error, 'error')`. Let `fechaConsultar = sync.fechaActual` (the rolled-back `item.fecha_reserva`). If `!fechaConsultar`, `delete cuposStatus.value[item.uuid]; return;`; otherwise query `obtenerCuposDisponibles(item.id, fechaConsultar)` to refresh `cuposStatus.value[item.uuid]` for the rolled-back date.
5. **`frontend_project/src/views/signup.vue`**:
   - `line 445` (`#tourist-phone`): add `maxlength="20"`, `:aria-invalid="Boolean(MensajeErrorTelefono)"`, `:aria-describedby="MensajeErrorTelefono ? 'tourist-phone-error' : undefined"`, and right after the `<input>` add `<small v-if="MensajeErrorTelefono" id="tourist-phone-error" class="field-error">{{ MensajeErrorTelefono }}</small>`.
   - `lines 454-464` (`#agency-name` / `#company-name`): add `maxlength="50"`.
   - `line 470` (`#organization-phone`): add `maxlength="20"`.
   - `lines 288-320` (`registrarCuenta` `catch`): before `errorGeneral.value = ...`, add:
     ```js
     if (data?.nombre_agencia?.[0]) {
       MensejeErrorUsername.value = data.nombre_agencia[0]
     }
     if (data?.nombre_empresa?.[0]) {
       MensejeErrorUsername.value = data.nombre_empresa[0]
     }
     ```
     And include `data?.nombre_agencia?.[0] || data?.nombre_empresa?.[0]` in the `errorGeneral.value` fallback chain (`lines 307-316`).

---

## 4. Caveats
- **Backend `STATE_TIMELINE` (`autenticacion/views.py:2362, 2501-2541`)**: Still exists in backend (`M6a` ownership). `M6b` cannot edit `autenticacion/views.py`; removing `.mp-eta` and `proximo_estado`/`horas_para_proximo` usage in `mis-productos.vue` decouples the UI from those simulated ETA fields regardless of `M6a` changes.
- **Native `confirm()` dialogs**: `GestionReservas.vue:840` and `mis-productos.vue:92` use native `confirm()`. Replacing `alert()` errors with `useNotificacion()` is included; replacing `confirm()` with custom modals is optional and non-blocking for `P1-10`.
- **Node/Vite runtime**: Local sandbox lacks `node`/`npm`, so build verification must run in CI or an environment with Node installed.

---

## 5. Conclusion
All 4 investigation areas for `M6b_p1_frontend` Wave 3 Step a are fully mapped with verified file paths, line numbers, and concrete edits strictly within `M6b` ownership (`frontend_project/src/**` and `frontend_project/index.html`). No backend edits are required. Ready for immediate implementation by `worker_m6b`.

---

## 6. Verification Method
After `worker_m6b` applies these edits:
1. **Static grep checks**:
   - Confirm no swallowed load/submit catches remain in `experiencias-dashboard.vue`, `GestionReservas.vue`, `productos.vue`, `paquetes.vue`, `MisExperiencias.vue`.
   - Confirm zero occurrences of `proximo_estado`, `horas_para_proximo`, `formatHours`, `120+`, `4,800+`, `montoParsed` in `frontend_project/src/`.
   - Confirm `index.html` has `<html lang="es">`, `pago.vue` has `maxlength` `150`/`30`/`255`/`120`, and `signup.vue` has `tourist-phone-error`, `maxlength="50"`, and `nombre_agencia`/`nombre_empresa` error handling.
2. **Frontend build & version check** (where Node runtime is available):
   ```bash
   cd frontend_project && npm ci && npm run build
   python scripts/versionamiento.py check
   ```
3. **Git hygiene**:
   - Confirm `git rev-parse main` remains `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` and active branch is `docs/mej-005-pagos`.
   - Confirm all modified repo files belong to `M6b` ownership (`frontend_project/src/**`, `frontend_project/index.html`, etc.).
