# Hard Handoff — `reviewer_m6b_1` (`M6b_p1_frontend`, Wave 3 Step c)

## Review Summary

**Verdict**: **APPROVE**

`worker_m6b` implemented all Wave 3 Frontend P1 tasks (`explorer_m6b_1`, `explorer_m6b_2`, `explorer_m6b_3`) and M3–M5 carry-forwards strictly within `M6b`-owned paths (`frontend_project/index.html` and `frontend_project/src/**`), with `main` untouched (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`) and active branch `docs/mej-005-pagos`. No integrity violations, dummy implementations, or fabricated outputs were detected (`worker_m6b` accurately disclosed the absence of `node`/`npm` on the host). Three Minor non-blocking observations and the Node/Vite CI build caveat are documented below.

---

## 1. Observation

### 1.1 Git Baseline, Ownership & Local Checks (Directly Executed)
- `git rev-parse main` → `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`
- `git branch --show-current` → `docs/mej-005-pagos`
- `which node npm python3` → `no node`, `no npm`, `/usr/bin/python3`
- `python3 scripts/versionamiento.py check` → `Versión consistente: 5.28.1` (exit `0`)
- `python3 -m unittest discover -s tests -v` → `Ran 22 tests in 17.384s` (`OK`, exit `0`)
- Python static validation across all 48 `.vue`/`.js` files modified or created under `frontend_project/` (`HTMLParser` template tag balance, `<template>`/`<script>` block matching, `<button>`-in-`<label>` check, and `@/` + relative import resolution across all of `frontend_project/src/`) → `Import errors: []`, `Balance errors: []`, `Nesting errors: []`.
- `grep -rnE` for removed/broken strings (`proximo_estado`, `horas_para_proximo`, `formatHours`, `montoParsed`, `.mp-eta`, `.eta-time`, `120+`, `4,800+`, `Confirmación instantánea`, `en tiempo real`, `perfil.informacion_contacto.(facebook|instagram|whatsapp)`, `/configuraciones`, `/auth/register`, `/panel/perfil-empresa`) → zero matches in active UI code (only JS comments in `formulario.vue:146`, `header.vue:18`, `perfil-empresa.vue:406`, `perfil-turista.vue:223`, and real GPS tracking copy in `mis-reservas.vue:432`).
- `grep -rnE` for `/mis-reservas` in `frontend_project/src/` → zero template/router-link hits; only `router/index.js:16` import alias and `views/mis-reservas.vue:99,140` API endpoints (`api/mis-reservas/`).

### 1.2 Router, 404, Broken Links & Open-Redirect Security
- `frontend_project/src/utils/safeRedirect.js:1-30`: exports `obtenerRedirectSeguro(rawRedirect, fallback = '/')`; handles arrays (`rawRedirect[0]`), non-strings, whitespace, control characters & backslashes (`/[\x00-\x1f\x7f\\]/`), encoded slash/backslash prefix (`/^\/(%2f|%5c)/i`), protocol-relative (`//`), non-slash schemes (`https://`, `javascript:`), `new URL(trimmed, window.location.origin)` origin check, and `/auth/` loop prevention (`destino.startsWith('/auth/')`).
- `frontend_project/src/views/NotFound.vue:16-54`: root `<section>` (no nested `<main>` inside `App.vue:16`), `Volver atrás` button (`type="button"`), `<router-link to="/">`, `<router-link to="/catalogo/tours">`.
- `frontend_project/src/App.vue:9`: `const esRutaAutenticacion = computed(() => route.path.startsWith('/auth/') && route.name !== 'not_found');`.
- `frontend_project/src/router/index.js`:
  - Unused `paneles` import removed; `/panel` redirects to `/panel/dashboard` (`L69-71`).
  - `meta.roles` defined on `/panel/dashboard` (`['agencia', 'proveedor']`, `L76`), `/panel/gestion-paquetes` (`['agencia']`, `L82`), `/panel/recorridos` (`['agencia']`, `L88`), `/panel/mi-recorrido` (`['turista']`, `L94`), `/mis-favoritos` (`['turista', 'agencia']`, `L135`), `/panel/compras` (`['agencia']`, `L206`), `/panel/mis-productos` (`['turista']`, `L212`).
  - Catch-all `/:pathMatch(.*)*` (`name: 'not_found'`, `L227-230`), included in `isPublic` (`L258`).
  - Unauthenticated protected navigation preserves `query: { redirect: to.fullPath }` (`L263-266`); authenticated `/auth/login` uses `obtenerRedirectSeguro(to.query.redirect, '/')` (`L272-277`).
- `frontend_project/src/views/login.vue:92-93`, `frontend_project/src/api/axios.js:43-47`, `frontend_project/src/views/detalle-paquete.vue:239`, `frontend_project/src/views/detalle-producto.vue:57`: all preserve `?redirect=` and `login.vue` sanitizes via `obtenerRedirectSeguro`.
- Broken links fixed: `/configuraciones` removed from `header.vue`, `/auth/register` -> `/auth/signup` (`home.vue:503`), `/mis-reservas` -> `/panel/reservas` (`feedback-experiencia.vue:96`), `/panel/perfil-empresa` -> `/perfil` (`VentasProveedor.vue:83`).

### 1.3 `VistaPerfilPublico.vue`, `VentasProveedor.vue`, `GestionReservas.vue`, `catalogo.vue`, `useCatalogo.js` & M6a Parity
- `VistaPerfilPublico.vue`:
  - `watch(() => [props.perfil?.id, props.rolLabel], () => { cargarCatalogoPublico() }, { immediate: true })` (`L120-124`) with `!props.perfil?.id` guard (`L49-55`).
  - Agency `api/catalogo/tours/` handles paginated `{ results, total_pages }` up to 10 pages (`L64-88`); provider `api/catalogo/productos/` handles `{ results }` or flat array (`L90-101`).
  - `sanitizarUrlHttps` (`L126-137`), digit-only `whatsappUrl` (`L143-149`), `telefonoHref` (`L150-155`), and `rel="noopener noreferrer"` on all `target="_blank"` anchors (`L247-291`, `L498-507`).
  - `Contactar` modal (`L296-303`, `L473-537`) with `role="dialog" aria-modal="true" @keydown.esc`; `Filtros Avanzados` panel (`L364-414`); `cargando` skeleton and `catalogError` retry (`L436-453`).
- `VentasProveedor.vue` & `GestionReservas.vue` vs `autenticacion/operaciones_pedidos.py:97-99` & `autenticacion/views.py:2546-2671`:
  - `operaciones_pedidos.py:97-99` allows: `'Pendiente de Empaque': {'Enviado', 'Cancelado', 'Rechazado'}`, `'Enviado': {'En Tránsito'}`, `'En Tránsito': {'Llegó'}`, `'Llegó': {'Entregado'}`, `'Entregado': {'Devuelto'}`.
  - `VentasProveedor.vue`: `TAB_STATE_MAP` (`L45-50`) maps `'Llegó'` under `encamino` and `'Cancelado', 'Rechazado', 'Devuelto', 'Reembolsado'` under `anulados`; `BADGE_MAP` (`L59-70`) includes `'Llegó'` (`.badge-llegó` at `L1574`) and `'Rechazado'`; `NEXT_STATE_MAP` (`L72-77`) strictly models `Pendiente de Empaque -> Enviado -> En Tránsito -> Llegó -> Entregado`; `'Devuelto'` is gated behind explicit `"Registrar Devolución"` on `order.estado === 'Entregado'` with `window.confirm` (`L280-283, L867-870`); `monto_total` (`L178,181,697,758,827`), `sortKey === 'cupos'` (`L693`), `order.envio` (`L740-743, L809-815`), `errorMsg` retry (`L510-513`), `leerErrorBlob` (`L264-276`), and `useNotificacion()` are present.
  - `GestionReservas.vue`: `tabStateMap` (`L679-684`) includes `'Llegó'` and `'Rechazado'`; provider buttons (`L334-376`) send `'Enviado'`, `'Rechazado'` (`anular/`), `'En Tránsito'`, `'Llegó'`, `'Entregado'`, `'Devuelto'`; displays `turista.envio` (`L318-320`), `loading`/`error` states (`L50-60`), dark-glass empty states (`L163, L393`), keyboard card activation (`L100-104, L173-177`), dialog A11y (`L501-505, L559-563`), and Blob JSON error parsing (`L829-837`).
- `useCatalogo.js` & `catalogo.vue` vs `autenticacion/views.py:1004-1128, 1193-1277`:
  - `CatalogoTours.get` returns `{ count, page, page_size, total_pages, results }` with `categoria_paquete_id` (`views.py:1066`); `CatalogoProductos.get` returns `[...]`.
  - `useCatalogo.js` forwards `page`, `page_size`, `tipo`, `agencia_id` in `cargarTours` (`L26-54`), adds `cargarTodosTours` (`L56-91`), and normalizes `res.data?.results` vs array in `cargarProductos` (`L93-113`).
  - `catalogo.vue` matches `t.categoria_paquete_id ?? t.categoria_paquete` (`L200, L205`), handles `usaFiltroClienteTours` + `sincronizarTours()` + `ITEMS_POR_PAGINA` slicing (`L39-103`), renders `errorActual` retry banner (`L614-624`), and removes guest empty-state suppression (`L627`).

### 1.4 Error Surfacing, A11y (`P1-10`/`P1-02`), Simulated Claims & Carry-Forwards
- `frontend_project/index.html:2`: `<html lang="es">`.
- Error surfacing & loading states verified in `experiencias-dashboard.vue:216-226,377-379`, `productos.vue:217-227,245-253`, `paquetes.js:3-11` + `paquetes.vue:99-118,178-193` (and `recorridos-agencia.vue:354` `.catch(() => null)` verified safe), `MisExperiencias.vue:150-155,337-339`, `feedback-experiencia.vue:101-111,197-199`, `gestion-reservas-view.vue:42-49`, `perfil-empresa.vue:158-160,371`.
- Accessibility verified in `header.vue`, `home.vue`, `detalle-paquete.vue`, `detalle-producto.vue`, `tabla-productos.vue`, `detalles-producto.vue`, `tours.vue`, `detalles-tour.vue`, `favoritos.vue`, `carrito.vue` (lines `248-273` no `<button>` in `<label>`, `role="checkbox"`, `aria-checked`, `aria-label`, `focus-visible:opacity-100`), `MisExperiencias.vue`, `feedback-experiencia.vue`, `productos.vue`, `experiencias-dashboard.vue`, `VistaPerfilPublico.vue`, `GestionReservas.vue`.
- Simulated/invented claims removed: `mis-productos.vue` ETA block (`proximo_estado`, `horas_para_proximo`, `formatHours`, `ticker`, `.mp-eta`) removed and copy updated (`L223, L319`); `home.vue` `stats` (`120+`, `4,800+`, `38`, `98%`) replaced by `pilares` (`L94-99`); `detalle-paquete.vue:803`, `VentasProveedor.vue:523`, `catalogo.vue:596` updated.
- M3–M5 carry-forwards verified: `pago.vue:676,686,719,729` (`maxlength="150"/"30"/"255"/"120"`), `liquidacion.vue` (`montoParsed` removed), `detalle-paquete.vue:258-265` (`cargandoCupos`/`errorCupos` hoisted outside `esFlexible`), `useCarrito.js:205-229` + `carrito.vue:43-70` (async `actualizarFecha` rollback `{ ok, error, fechaActual }` synced to `cuposStatus`), `signup.vue:295-321,457-495` (`#tourist-phone` inline error + `maxlength="20"`, `#agency-name`/`#company-name` `maxlength="50"`, `nombre_agencia`/`nombre_empresa` error extraction).

---

## 2. Logic Chain

1. **Open-Redirect & Router Security**: `safeRedirect.js` rejects every non-origin-relative target (`https://evil.com`, `//evil.com`, `/\evil.com`, `/%2fevil.com`, `javascript:alert(1)`), control characters, and `/auth/*` loops before `window.location.assign(destino)` in `login.vue:93`. `router/index.js` enforces `meta.roles` across all `/panel/*` routes while keeping `not_found` publicly accessible and preserving Header/Footer in `App.vue:9`.
2. **Backend Contract Parity (`M6a` ↔ `M6b`)**: Direct comparison against `autenticacion/operaciones_pedidos.py:97-99` and `autenticacion/views.py:1004-1277, 2546-2846` confirms `VentasProveedor.vue` and `GestionReservas.vue` only emit transitions permitted by `cambiar_producto`, read `monto_total` (provider) vs `precio_total` (buyer in `mis-productos.vue:437`), display `envio`, and `catalogo.vue`/`useCatalogo.js`/`VistaPerfilPublico.vue` handle `CatalogoTours`'s `{ results, categoria_paquete_id }` shape and `CatalogoProductos`'s array/future-paginated shape.
3. **Static & Test Verification**: All 48 modified/created frontend files pass Python `HTMLParser` tag balance, `<button>`-in-`<label>` nesting, and import resolution checks; `versionamiento.py check` and 22 repository tests pass; `main` remains at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`.

---

## 3. Findings (Adversarial Stress-Test)

### [Minor] Finding 1 — Case-Sensitive `/auth/` Check on Redirect & Login Guard
- **What**: `safeRedirect.js:24` checks `destino.startsWith('/auth/')` and `router/index.js:272` checks `['/auth/login', '/auth/signup'].includes(to.path)` without `.toLowerCase()`.
- **Where**: `frontend_project/src/utils/safeRedirect.js:24`, `frontend_project/src/router/index.js:272`.
- **Why**: Does **not** allow an open redirect (URL still stays on `window.location.origin`), but a crafted uppercase `?redirect=/Auth/login` on an already-authenticated session would render the login view instead of redirecting to `'/'`.
- **Suggestion**: Non-blocking; can normalize with `.toLowerCase()` in a future cleanup.

### [Minor] Finding 2 — `rechazarPedidoProveedor` in `GestionReservas.vue` Does Not Clear `selectedDateGroup` at Level 3
- **What**: In `GestionReservas.vue:933-945`, `rechazarPedidoProveedor` calls `await fetchGestionReservas()` without removing the rejected order from `selectedDateGroup.value.turistas` or returning to Level 1/2 (unlike `confirmarAnulacion` at `L862-875`).
- **Where**: `frontend_project/src/components/perfil/GestionReservas.vue:933-945`.
- **Why**: `gestion-reservas-view.vue:52-55` routes providers to `VentasProveedor.vue` (not `GestionReservas.vue`), so live provider traffic is unaffected, though the legacy provider path in `GestionReservas.vue` would keep the stale card visible at Level 3 until navigating back.
- **Suggestion**: Non-blocking; prune `selectedDateGroup.value.turistas` or call `backToLevel(1)` if `GestionReservas.vue` is ever re-enabled for providers.

### [Minor] Finding 3 — Pre-existing Nested `<main>` in `VistaPerfilPublico.vue` & Missing `alt` on Mobile Card Thumb in `VentasProveedor.vue`
- **What**: `VistaPerfilPublico.vue:435` retains a pre-existing `<main>` inside `App.vue:16`'s `<main>`, and `VentasProveedor.vue:792` omits `:alt="order.producto_nombre"` on the mobile card thumbnail (desktop row `L728` has it).
- **Where**: `frontend_project/src/components/perfil/VistaPerfilPublico.vue:435`, `frontend_project/src/components/perfil/VentasProveedor.vue:792`.
- **Why**: Low accessibility impact, pre-existing outside the core P1 defects.
- **Suggestion**: Non-blocking; change `<main>` at `VistaPerfilPublico.vue:435` to `<section>` and add `:alt` in a future polish pass.

---

## 4. Caveats

- **Node.js / Vite runtime unavailable on host**: `which node npm` confirmed neither `node` nor `npm` is installed in this host environment, so `npm ci && npm run build` and browser/Playwright runtime execution could not be run locally and must be executed in CI / `M7_validation_certification` on a Node-equipped runner before release.
- **Uncalled `M6b` carry-over**: None — all items across `explorer_m6b_1`, `explorer_m6b_2`, and `explorer_m6b_3` were verified against actual file contents.

---

## 5. Conclusion

**Verdict: `APPROVE`**. All `M6b_p1_frontend` deliverables (`explorer_m6b_1`, `explorer_m6b_2`, `explorer_m6b_3`, and M3–M5 carry-forwards) are accurately implemented, aligned with `M6a` backend contracts, free of integrity/security regressions, and confined to `M6b`-owned files with `main` untouched. Proceed to `M7_validation_certification` (including `npm ci && npm run build` in a Node-equipped environment).

---

## 6. Verification Method

1. **Git & Version Integrity**:
   ```bash
   git rev-parse main        # Expect: 8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7
   git branch --show-current # Expect: docs/mej-005-pagos
   python3 scripts/versionamiento.py check
   python3 -m unittest discover -s tests -v
   ```
2. **Frontend Production Build (must run in Node-equipped CI / staging host)**:
   ```bash
   cd /home/patrick/Documentos/Proyectos/Amazonia-Viva/frontend_project
   npm ci
   npm run build
   ```
3. **Invalidation Conditions**:
   - Any failure in `npm ci && npm run build` (Vite/Rollup syntax, CSS, or import error).
   - Any modification to `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`).
   - Any backend contract drift in `M6a` altering `CatalogoTours`, `CatalogoProductos`, `GestionLogisticaProveedorAPIView`, or `operaciones_pedidos.py` state transitions.
