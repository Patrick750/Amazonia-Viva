# Handoff Report — `explorer_m6b_2` (`M6b_p1_frontend`, Wave 3 Step a)

- **Milestone**: `M6b_p1_frontend` (Wave 3, Step a)
- **Active Branch Verified**: `docs/mej-005-pagos` (`main` untouched at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`)
- **Target Audience**: `worker_m6b` (strict `M6b` file ownership: `frontend_project/src/**`, `frontend_project/index.html`, `frontend_project/vite.config.js`, `frontend_project/public/**` — **zero backend edits**)
- **Scope**:
  1. `frontend_project/src/components/perfil/VistaPerfilPublico.vue`
  2. `frontend_project/src/components/perfil/VentasProveedor.vue` + `frontend_project/src/components/perfil/GestionReservas.vue` (provider order state transitions)
  3. `frontend_project/src/views/catalogo.vue` + `frontend_project/src/composables/useCatalogo.js`

---

## 1. Observation

### 1.1 Backend Contracts (Live Code — Read-Only Reference)

| Endpoint (`autenticacion/urls.py`) | View / Function | Accepted Query / Body Params | Exact Response Shape & Rules |
|---|---|---|---|
| `GET api/catalogo/tours/` (`urls.py:56`) | `CatalogoTours.get` (`views.py:805-925`) | `agencia_id`, `tipo` (`'fijo'` \| `'flexible'`), `page` (int >= 1, default `1`), `page_size` (int >= 1, default `CATALOGO_PAGE_SIZE = 20` in `settings.py:83`). **Does NOT filter/sort in SQL by `q`, `ubicacion`, `duracion`, `categoria`, `grupo`, `rating`, `precio`, or `orden`** (`ORDER BY p.id DESC` at `views.py:883`). | Paginated object: `{ count, page, page_size, total_pages, results: [...] }`. Each item contains `categoria_paquete_id` and `categoria_paquete_nombre` (`views.py:867`), **NOT** `categoria_paquete`; plus `id, nombre, descripcion, precio, duracion, ubicacion, ciudad, rating, activo, fecha_realizacion, tipo_paquete, agencia_id, nombre_agencia, proveedor_validado, documentacion_registrada, reservas_totales, num_calificaciones, nivel_riesgo, cupos_disponibles, imagen_portada`. |
| `GET api/catalogo/productos/` (`urls.py:57`) | `CatalogoProductos.get` (`views.py:994-1077`) | `tipo` (`'turistas'` \| `'agencias'`), `proveedor_id`. **Does NOT filter/sort in SQL by `q`, `categoria`, `rating`, `precio`, or `orden`**. | Currently returns a flat JSON array `[ ... ]` (`views.py:1073`). Each item contains `id, nombre, precio, stock, disponible, tipo_catalogo, rating, proveedor_id, nombre_proveedor, proveedor_validado, documentacion_registrada, nombre_categoria, ventas_totales, num_calificaciones, descripcion_corta, marca, modelo, imagen_portada`. *(Note: `M6a` / P2 may paginate `CatalogoProductos` into `{ results }` later.)* |
| `GET api/perfil/publico/<id>/` (`urls.py:71`) | `PerfilPublicoView.get` (`views.py:1636-1664`) | Optional `?tipo=agencia` \| `proveedor`. | Uses `AgenciaPerfilSerializer` (`serializers.py:969-1080`, adds `es_agencia: True`) or `ProveedorPerfilSerializer` (`serializers.py:1083-1153`, adds `es_proveedor: True`). Both expose `informacion_contacto` JSONField (`serializers.py:1071,1145`) **without URL scheme validation** (`perfil-empresa.vue:315-339` stores keys `instagram`, `facebook`, `whatsapp`, `tiktok`, `web`). |
| `GET api/proveedor/gestion-logistica/` (`urls.py:87`) | `GestionLogisticaProveedorAPIView.get` (`views.py:2326-2446`) | None | Returns `{ paquetes, reservasAgrupadas, rechazadosAgrupados, cancelaciones }`. Line `2380`: `is_rejected_p = (vp.estado in ['Cancelado', 'Rechazado', 'Reembolsado', 'Devuelto'])`. Active orders (`Pendiente de Empaque`, `Enviado`, `En Tránsito`, `Llegó`, `Entregado`) go to `reservasAgrupadas`; rejected/returned/refunded go to `rechazadosAgrupados`. Each order item (`turista_data`, `views.py:2408-2428`) includes `monto_total` (not `precio_total`), `cupos`, `id_detalle`, `id_transaccion`, `estado`, `producto_nombre`, `nombre`, `identificacion`, `contacto`, `tipo_usuario`, and `envio: { nombre, telefono, direccion, apto, ciudad }`. |
| `POST api/proveedor/gestion-logistica/actualizar-estado/` (`urls.py:89`) | `GestionActualizarEstadoPedidoAPIView.post` (`views.py:2480-2490`) → `cambiar_producto(..., proveedor=True)` (`operaciones_pedidos.py:64-96`) | `{ id_detalle, estado }` | Valid transitions (`operaciones_pedidos.py:84-88`): `'Pendiente de Empaque': {'Enviado', 'Cancelado', 'Rechazado'}`, `'Enviado': {'En Tránsito'}`, `'En Tránsito': {'Llegó'}`, `'Llegó': {'Entregado'}`, `'Entregado': {'Devuelto'}`. Any other transition raises HTTP 400 `ValidationError('Transición de pedido inválida.')`. |
| `POST api/proveedor/gestion-logistica/anular/` (`urls.py:88`) | `GestionAnularReservaProveedorAPIView.post` (`views.py:2467-2477`) → `cambiar_producto(..., 'Rechazado', proveedor=True)` | `{ id_detalle }` | Transitions `'Pendiente de Empaque'` → **`'Rechazado'`** and restores `prod.stock += detalle.cantidad` (`operaciones_pedidos.py:91-93`). |
| `POST api/proveedor/gestion-logistica/exportar/` (`urls.py:90`) | `ExportarDespachoProveedorAPIView.post` (`vistas_reportes.py:135-282`) | `{ detalles_ids: [...], formato }` | Excludes `['Cancelado', 'Rechazado', 'Reembolso', 'Reembolsado', 'Devuelto']` (`vistas_reportes.py:166`); returns HTTP 404 JSON if empty. |

---

### 1.2 Frontend Observations — `VistaPerfilPublico.vue` (`frontend_project/src/components/perfil/VistaPerfilPublico.vue`)

1. **Paginated `CatalogoTours` crash (lines 61–67)**:
   ```js
   const res = await clienteAxios.get(`api/catalogo/tours/?agencia_id=${props.perfil.id}`)
   dataFetch = res.data.map(p => ({ ... }))
   ```
   `CatalogoTours.get` returns `{ count, page, page_size, total_pages, results }`. Calling `res.data.map(...)` throws `TypeError: res.data.map is not a function`, caught at line 83, forcing `items.value = []` (`"Catálogo vacío"`) for all agency profiles.
2. **`onMounted`-only fetch & missing `perfil.id` guard (lines 54–88)**:
   - Only runs once on mount; if `props.perfil.id` updates (e.g., `perfil-publico.vue:57` `watch(() => route.params.id, cargarPerfil)` or `perfil-empresa.vue` async `api/perfil/` hydration), items are not reloaded or could call `?agencia_id=undefined` (500 SQL error in Postgres).
   - `cargando` (`line 41`) is never rendered in `<template>` (lines 271–286), causing `"Catálogo vacío"` to flash during fetch and after errors (no `error` UI state).
   - Also only fetches default page 1 (20 items) without handling `total_pages > 1` or defensive `res.data?.results` for `CatalogoProductos` (lines 68–75).
3. **XSS & unsafe `target="_blank"` on social links (lines 160–182)**:
   - Lines 161–167 (`facebook`) and 168–174 (`instagram`): bind `:href="perfil.informacion_contacto.facebook"` and `:href="perfil.informacion_contacto.instagram"` raw from JSONField with no `https://` validation (`javascript:alert(1)` or `data:text/html,...` executes on click) and without `rel="noopener noreferrer"`.
   - Lines 175–181 (`whatsapp`): binds `:href="'https://wa.me/' + perfil.informacion_contacto.whatsapp"` without stripping non-digits or `rel="noopener noreferrer"`.
   - `tiktok` and `web` keys stored by `perfil-empresa.vue:331-338` are ignored.
4. **Broken button/action handlers (lines 186–188, 248–250)**:
   - Line 186: `<button v-if="!esPropietario && (rolLabel || '').toLowerCase() !== 'turista'" ...>Contactar</button>` has **no `@click` handler** and no `type="button"`.
   - Line 248: `<button class="w-10 h-10 rounded-full ...">` (`<!-- Botón Filtros Avanzados -->`) has **no `@click` handler**, no `type="button"`, and no `aria-label` or filter panel.
   - Lines 43–50: `formatearMoneda` is unused dead code.
   - Line 281: `:key="item.id"` is not prefixed with `item.tipo`.

---

### 1.3 Frontend Observations — `VentasProveedor.vue` & `GestionReservas.vue`

#### `frontend_project/src/components/perfil/VentasProveedor.vue`
1. **Hidden states `'Llegó'`, `'Rechazado'`, `'Devuelto'`, `'Reembolsado'` in `TAB_STATE_MAP` (lines 42–47)**:
   ```js
   const TAB_STATE_MAP = {
     pendientes: ['Pendiente de Empaque', 'Confirmado'],
     encamino:   ['Enviado', 'En Tránsito'],
     entregados: ['Entregado'],
     anulados:   ['Cancelado'] // Antes: ['Devuelto', 'Cancelado', 'Reembolsado']
   }
   ```
   - `'Llegó'` is absent from all tabs -> orders transitioned from `'En Tránsito'` -> `'Llegó'` vanish completely from the UI!
   - `'Rechazado'` (set by `anularPedido()` via `POST /api/proveedor/gestion-logistica/anular/` at line 281), `'Devuelto'`, and `'Reembolsado'` are absent from `anulados` -> rejected/returned/refunded orders vanish completely from the UI!
   - `BADGE_MAP` (lines 56–66) is missing `'Rechazado'` (falls back to neutral grey).
2. **Invalid state transitions in `NEXT_STATE_MAP` (lines 68–77)**:
   ```js
   const NEXT_STATE_MAP = {
     'Pendiente de Empaque': 'Enviado',
     'Confirmado':           'Enviado',      // Invalid in cambiar_producto (operaciones_pedidos.py:84)
     'Enviado':              'En Tránsito',
     'En Tránsito':          'Llegó',
     'Llegó':                'Entregado',
     'Entregado':            'Devuelto',     // Dangerous as primary "Avanzar" button (line 798)
     'Devuelto':             'Reembolsado',  // INVALID: Devuelto is terminal (400)
     'Cancelado':            'Reembolsado'   // INVALID: Cancelado is terminal (400)
   }
   ```
   - `'Devuelto' -> 'Reembolsado'` and `'Cancelado' -> 'Reembolsado'` do not exist in `operaciones_pedidos.py:84-88`; clicking them triggers HTTP 400.
   - `'Entregado' -> 'Devuelto'` in `NEXT_STATE_MAP` exposes `"Avanzar"` (`line 798`) on delivered mobile cards to accidentally mark a delivered order as returned!
3. **Broken link, silent errors, and data-field bugs**:
   - Line 83: `{ label: 'Mi Perfil', to: '/panel/perfil-empresa', icon: 'user' }` -> `/panel/perfil-empresa` does not exist in `router/index.js` (real route is `/perfil` at `router/index.js:153`).
   - Lines 177, 180: `fMinVal` / `fMaxVal` filter by `o.precio_total`, whereas `GestionLogisticaProveedorAPIView` (`views.py:2422`) returns `monto_total` (`precio_total` is always `undefined`).
   - Line 662: `:class="{ '--active': sortKey === 'cupos', '--asc': sortAsc && sortKey === 'nombre' }"` checks `sortKey === 'nombre'` instead of `'cupos'`.
   - Lines 94–104: `fetchData` silences network/API errors (`console.error` only, no UI error state).
   - Lines 272–274, 284–286, 307–309, 334–337: use native `alert()` / `confirm()` and ignore backend `err.response?.data?.error` (note: blob error responses on lines 304/326 require parsing `Blob.text()` to read JSON `{ error }`).
   - `order.envio` returned by `GestionLogisticaProveedorAPIView` (`views.py:2413-2419`) is never displayed in table rows or mobile cards.

#### `frontend_project/src/components/perfil/GestionReservas.vue`
1. **Invalid provider transition at lines 321–326**:
   ```html
   <button v-if="turista.estado === 'En Tránsito'"
     @click.stop="actualizarEstadoPedido(turista, 'Entregado')" ...>
     Entregar
   </button>
   ```
   - Sends `'Entregado'` directly from `'En Tránsito'`, skipping `'Llegó'`. `operaciones_pedidos.py:85-86` strictly requires `'En Tránsito' -> 'Llegó' -> 'Entregado'`, so line 322 **always fails with HTTP 400**.
   - There is **no button for `turista.estado === 'Llegó'` -> `'Entregado'`**.
   - Line 309 checks `turista.estado === 'Confirmado'` (invalid in `cambiar_producto`), and there is no provider `"Rechazar"` button (`anular/`) for `'Pendiente de Empaque'`.
2. **Missing `'Llegó'` and `'Rechazado'` in `tabStateMap` (lines 614–619)**:
   - Line 616: `encamino: ['Enviado', 'En Tránsito']` omits `'Llegó'`.
   - Line 618: `anulados: ['Devuelto', 'Cancelado', 'Reembolsado']` omits `'Rechazado'`.
   - Note: `gestion-reservas-view.vue:39-47` routes `proveedor` to `VentasProveedor`, but `GestionReservas.vue` still carries provider logic (`userRole === 'proveedor'`) and must remain consistent.

---

### 1.4 Frontend Observations — `catalogo.vue` & `useCatalogo.js`

#### `frontend_project/src/composables/useCatalogo.js`
1. **`cargarTours` (lines 24–43)**:
   - Only accepts `(page = 1)` and sends `{ params: { page } }`. Does not forward `tipo`, `agencia_id`, or `page_size` to `CatalogoTours.get` (`views.py:814-847`), and provides no helper to load all pages when client-side search/filter/sort is active (`CatalogoTours` does not filter/sort by `q`, `ubicacion`, `duracion`, `categoria`, `grupo`, `rating`, `orden` on the server).
2. **`cargarProductos` (lines 45–57)**:
   - Assigns `productos.value = res.data` directly without checking `Array.isArray(res.data?.results)`. If `CatalogoProductos` is paginated by `M6a`, `catalogo.vue:123,175` crashes.
   - `errorTours` and `errorProductos` (`lines 15–16`) exist but are ignored by `catalogo.vue`.

#### `frontend_project/src/views/catalogo.vue`
1. **Broken category & group filter field name (lines 156–163, 485–487)**:
   - Line 157: `t.categoria_paquete == filtroCategoria.value`
   - Line 162: `idsEnGrupo.includes(t.categoria_paquete)`
   - **Live backend `CatalogoTours.get` (`views.py:867`) returns `categoria_paquete_id`, NOT `categoria_paquete`!** Every tour has `t.categoria_paquete === undefined`, so **100% of group and subcategory filters return 0 tours**.
   - Additionally, `route.query.cat` initializes `filtroCategoria` as a string (line 83), while `cat.id` in `categoriasTours` is a number, breaking strict `===` at lines 485 & 487.
2. **Broken pagination vs. client-side filtering/sorting (lines 26–53, 65–70, 130–172, 305, 521)**:
   - `cargarTours()` fetches only page 1 (20 items). `toursFiltrados` filters/sorts only those 20 items, `toursMostrados` returns `toursFiltrados` without slicing, and `totalPaginas` returns backend `totalPaginasTours` (unfiltered total pages).
   - Search/filter/sort on page 1 misses all tours on pages 2+, `totalPaginas` stays wrong for filtered subsets, changing `filtroTipo` does not send `?tipo=` to `CatalogoTours`, line 305 displays `tours.length` (20) instead of `totalTours`, and line 521 displays `itemsActuales.length` (20) instead of `totalTours` when unfiltered.
3. **Null-safety, sort coercion, empty state & tab isolation**:
   - Lines 135 & 182: template literals `` `${t.nombre} ... ${t.ciudad}` `` coerce `null` fields to `"null"`.
   - Lines 167–170 & 189–192: `a.precio - b.precio` / `b.rating - a.rating` fail on `null` or non-numeric strings without `Number(... || 0)`.
   - Line 176–177: `rol` comparison is case-sensitive (`rol === 'agencia'`) instead of `(rol || '').toLowerCase()`.
   - Line 439: redundant `@click="filtroTipo = filtroTipo === '' ? '' : ''"`.
   - Line 546: `v-else-if="itemsActuales.length === 0 && !(!rol && tabActivo === 'productos')"` hides the empty state completely for unauthenticated users on `/catalogo/productos` when 0 products match!
   - `errorTours` / `errorProductos` are not destructured or rendered.

---

## 2. Logic Chain

1. **Why `VistaPerfilPublico.vue` fails for agencies and poses XSS/UX risks**:
   - Observation 1.1 (`views.py:919-925`) shows `CatalogoTours` returns `{ results: [...] }`, whereas Observation 1.2.1 (`VistaPerfilPublico.vue:62-63`) calls `res.data.map(...)`. Normalizing `results` vs array and loading via `watch` on `props.perfil?.id` + `props.rolLabel` resolves the crash and loading-race bug.
   - Observation 1.1 (`serializers.py:1071,1145`) + `perfil-empresa.vue:315-339` show `informacion_contacto` accepts arbitrary strings. Observation 1.2.3 shows raw `:href` binding, enabling `javascript:`/`data:` XSS. Enforcing strict `new URL(...)` `https:` protocol validation (plus digit-only `wa.me/` sanitization and `rel="noopener noreferrer"`) eliminates the XSS vector on the frontend without touching backend files.
   - Observation 1.2.4 shows `Contactar` (line 186) and `Filtros Avanzados` (line 248) lack `@click` handlers, and `cargando` (line 41) is unrendered. Wiring interactive handlers and loading/error states makes the component fully functional.

2. **Why `VentasProveedor.vue` and `GestionReservas.vue` lose orders and fail with HTTP 400**:
   - Observation 1.1 (`operaciones_pedidos.py:84-93` + `views.py:2380,2476`) proves `'Llegó'` is a mandatory intermediate state between `'En Tránsito'` and `'Entregado'`, and provider rejection produces `'Rechazado'`.
   - Observation 1.3 (`VentasProveedor.vue:42-47,68-77`) omits `'Llegó'` and `'Rechazado'`/`'Devuelto'`/`'Reembolsado'` from `TAB_STATE_MAP` and puts impossible transitions (`'Devuelto' -> 'Reembolsado'`, `'Cancelado' -> 'Reembolsado'`, `'Confirmado' -> 'Enviado'`) in `NEXT_STATE_MAP`.
   - Observation 1.3 (`GestionReservas.vue:321-326,614-619`) skips `'Llegó'` altogether (`'En Tránsito' -> 'Entregado'`) and omits `'Llegó'`/`'Rechazado'` from `tabStateMap`.
   - Aligning both components' tab maps and transition buttons strictly to `operaciones_pedidos.py:84-88`, fixing `/panel/perfil-empresa` -> `/perfil`, `monto_total` filter, sort icon key, and displaying `order.envio` aligns the entire provider workflow with backend reality.

3. **Why `catalogo.vue` & `useCatalogo.js` fail on groups/subcategories and multi-page catalogs**:
   - Observation 1.1 (`views.py:814-885, 994-1030`) shows live `CatalogoTours` only filters SQL by `agencia_id`, `tipo`, `page`, `page_size`, and returns `categoria_paquete_id` (not `categoria_paquete`).
   - Because `M6b` cannot edit backend files, `useCatalogo.js` + `catalogo.vue` must: (a) read `categoria_paquete_id ?? categoria_paquete` for group/subcategory filters; (b) pass `tipo` (`fijo`/`flexible` for tours; `turistas`/`agencias` for products when logged in as such) to the backend; (c) use server pagination (`page`, `page_size`) when unfiltered, and automatically load all pages (`cargarTodosTours`) + slice client-side by `ITEMS_POR_PAGINA` when client-only filters/search/sort are active; (d) guard `cargarProductos` against `{ results }` pagination; and (e) render `errorTours`/`errorProductos` and guest empty states properly.

---

## 3. Caveats

1. **Parallel `M6a` backend changes**: `M6a_p1_backend_ops` is executing in parallel (`PROJECT.md:43`). If `M6a` adds server-side pagination to `CatalogoProductos` or caps `page_size` in `CatalogoTours` (e.g., max 100), the recommended defensive handling in `useCatalogo.js` (`Array.isArray(res.data?.results)` + multi-page loop in `cargarTodosTours`) handles both current and `M6a`-updated responses without breaking.
2. **Backend filter limitation**: Live `CatalogoTours` and `CatalogoProductos` do not accept `q`, `ubicacion`, `duracion`, `categoria`, `rating`, or `orden` in SQL. Therefore, full-dataset client filtering via `cargarTodosTours` is necessary under `M6b`'s frontend-only boundary; for very large catalogs (>500 tours), server-side search/sort in a future backend release would be preferable.
3. **Runtime environment**: Local sandbox lacks `node`, `npm`, `django`, and `docker`, so line-level behavior was verified statically by cross-reading frontend and backend source files + `autenticacion/tests.py` (no live browser execution here).
4. **Other carry-forward `M6b` files**: Files outside this step's 3-target scope (`header.vue`, `home.vue`, `feedback-experiencia.vue`, `router/index.js`, `pago.vue`, `liquidacion.vue`, `detalle-paquete.vue`, `carrito.vue`, `experiencias-dashboard.vue`, `productos.vue`, `paquetes.vue`, `MisExperiencias.vue`) were NOT part of `explorer_m6b_2`'s scope.

---

## 4. Conclusion — Implementation Plan for `worker_m6b`

All recommended edits below are strictly within `M6b`-owned frontend files.

### 4.1 `frontend_project/src/components/perfil/VistaPerfilPublico.vue`

1. **Watch + paginated/defensive catalog fetch + loading/error state (lines 35–88)**:
   - Add `const catalogError = ref('')` and `const mostrarFiltrosAvanzados = ref(false)`, `const ordenCatalogo = ref('')`, `const filtroTipoTour = ref('')`, `const modalContactoAbierto = ref(false)`.
   - Extract `cargarCatalogoPublico` from `onMounted` and trigger it via `watch(() => [props.perfil?.id, props.rolLabel], () => cargarCatalogoPublico(), { immediate: true })`.
   - Guard `if (!props.perfil?.id) { items.value = []; cargando.value = false; return }`.
   - For `rol === 'agencia'`: fetch `api/catalogo/tours/` with `{ params: { agencia_id: props.perfil.id, page: 1, page_size: 100 } }`, normalize `const firstList = Array.isArray(res.data?.results) ? res.data.results : (Array.isArray(res.data) ? res.data : [])`, and if `res.data?.total_pages > 1`, fetch pages `2..Math.min(res.data.total_pages, 10)` and append. Map with `tipo: 'tour'`, `categoria_unificada: p.categoria_paquete_nombre || p.categoria_nombre || 'Tours Selváticos'`.
   - For `rol === 'proveedor'`: fetch `api/catalogo/productos/` with `{ params: { proveedor_id: props.perfil.id } }`, normalize `Array.isArray(res.data?.results) ? res.data.results : (Array.isArray(res.data) ? res.data : [])`, map with `tipo: 'producto'`, `categoria_unificada: p.nombre_categoria || 'Equipamiento'`.
   - In `catch (err)`: set `catalogError.value = 'No se pudo cargar el catálogo en este momento.'` and reset `items.value = []`.
2. **Strict `https://` social link sanitization (lines 118–121, 159–182)**:
   - Add helper in `<script setup>`:
     ```js
     const sanitizarUrlHttps = (raw) => {
       if (typeof raw !== 'string') return null
       const trimmed = raw.trim()
       if (!trimmed || trimmed.startsWith('//')) return null
       const candidato = /^[a-zA-Z][a-zA-Z0-9+.-]*:/.test(trimmed) ? trimmed : `https://${trimmed}`
       try {
         const u = new URL(candidato)
         return u.protocol === 'https:' ? u.href : null
       } catch {
         return null
       }
     }
     ```
   - Add computed properties:
     - `facebookUrl`: `sanitizarUrlHttps(props.perfil?.informacion_contacto?.facebook)`
     - `instagramUrl`: `sanitizarUrlHttps(props.perfil?.informacion_contacto?.instagram)`
     - `tiktokUrl`: `sanitizarUrlHttps(props.perfil?.informacion_contacto?.tiktok)`
     - `webUrl`: `sanitizarUrlHttps(props.perfil?.informacion_contacto?.web)`
     - `whatsappUrl`: strip `\D` from `props.perfil?.informacion_contacto?.whatsapp`, return `https://wa.me/${digits}` only if `digits.length >= 7 && digits.length <= 15`, else `null`.
   - Update lines 160–182 to bind `v-if="facebookUrl" :href="facebookUrl"`, `v-if="instagramUrl" :href="instagramUrl"`, `v-if="whatsappUrl" :href="whatsappUrl"` (and optionally `tiktokUrl` / `webUrl`), all with `target="_blank" rel="noopener noreferrer"`.
3. **Wire broken `Contactar` and `Filtros Avanzados` buttons (lines 90–102, 186–188, 248–251)**:
   - Line 186 (`Contactar`): add `type="button" @click="modalContactoAbierto = true"` (when `!esPropietario && (rolLabel || '').toLowerCase() !== 'turista'`), and add a clean accessible `<Teleport to="body">` modal (closed via button or `Escape`) displaying sanitized WhatsApp link (`whatsappUrl`), sanitized phone (`tel:` stripping `[^\d+]`), `mailto:` email, and horario de atención (or fallback message if none).
   - Line 248 (`Filtros Avanzados`): add `type="button" aria-label="Filtros avanzados" :aria-expanded="mostrarFiltrosAvanzados" @click="mostrarFiltrosAvanzados = !mostrarFiltrosAvanzados"`, plus a collapsible panel below line 251 with sort selector (`Relevancia`, `Precio: menor a mayor`, `Precio: mayor a menor`, `Mejor calificados`), tour type filter (`Todos`, `Fijo`, `Flexible` when `rol === 'agencia'`), and a `"Limpiar"` button. Apply `filtroTipoTour` and `ordenCatalogo` inside `itemsFiltrados` (`lines 90–102`) using `Number(a.precio || 0)`.
4. **Render `cargando` and `catalogError` states (lines 271–286)**:
   - Replace line 272 `v-if="itemsFiltrados.length === 0"` with `v-if="cargando"` (skeleton grid), `v-else-if="catalogError"` (error message + retry button calling `cargarCatalogoPublico`), `v-else-if="itemsFiltrados.length === 0"`, `v-else` (grid with `:key="`${item.tipo}-${item.id}`"`).
   - Remove unused `formatearMoneda` (lines 43–50).

---

### 4.2 `frontend_project/src/components/perfil/VentasProveedor.vue` & `GestionReservas.vue`

#### `VentasProveedor.vue`
1. **Fix `TAB_STATE_MAP`, `TABS`, `BADGE_MAP`, and `NEXT_STATE_MAP` (lines 42–77)**:
   - Lines 42–47:
     ```js
     const TAB_STATE_MAP = {
       pendientes: ['Pendiente de Empaque'],
       encamino:   ['Enviado', 'En Tránsito', 'Llegó'],
       entregados: ['Entregado'],
       anulados:   ['Cancelado', 'Rechazado', 'Devuelto', 'Reembolsado']
     }
     ```
     *(Update `TABS` label at line 53 to `'Anulados / Rechazados'` or `'Anulados'` and line 51 to `'En Camino / Llegó'` or `'En Camino'` for clarity.)*
   - Lines 56–66 (`BADGE_MAP`): add:
     `'Rechazado': { text: 'Rechazado', cls: 'badge-error', dot: '#f87171' },`
   - Lines 68–77 (`NEXT_STATE_MAP` — strictly aligned to forward transitions in `operaciones_pedidos.py:84-88`):
     ```js
     const NEXT_STATE_MAP = {
       'Pendiente de Empaque': 'Enviado',
       'Enviado':              'En Tránsito',
       'En Tránsito':          'Llegó',
       'Llegó':                'Entregado',
     }
     ```
     *(Remove `'Confirmado'`, `'Entregado' -> 'Devuelto'`, `'Devuelto' -> 'Reembolsado'`, and `'Cancelado' -> 'Reembolsado'` from `NEXT_STATE_MAP` so neither mobile `"Avanzar"` button at line 798 nor dropdown `"Avanzar a ..."` at line 821 ever sends an invalid HTTP 400 transition or accidentally triggers `'Devuelto'`.)*
   - In the dropdown menu (lines 820–831): optionally keep an explicit `"Registrar Devolución"` button **only** when `order.estado === 'Entregado'` (with confirmation before calling `actualizarEstado(order, 'Devuelto')`, which `operaciones_pedidos.py:86` permits), separate from `getNext()`. Keep `"Anular Pedido"` (`anularPedido`, calling `POST /api/proveedor/gestion-logistica/anular/` → `'Rechazado'`) gated on `order.estado === 'Pendiente de Empaque'` (line 825).
2. **Fix broken sidebar link (line 83)**:
   - Change `to: '/panel/perfil-empresa'` → `to: '/perfil'` (matches `router/index.js:153`).
3. **Fix filter/sort bugs & error surfacing**:
   - Lines 177 & 180: replace `o.precio_total` with `o.monto_total` (`Number(o.monto_total || 0)`).
   - Line 662: fix `sortKey === 'nombre'` → `sortKey === 'cupos'`.
   - Line 129: remove unused `const date = new Date(o.fecha_pedido)`.
   - Lines 94–104: add `errorMsg = ref('')` + visible error banner with retry button in template when `fetchData()` fails.
   - Lines 263–287: extract backend error message (`e.response?.data?.error || ...`) and replace `alert()` / `confirm()` with `useNotificacion()` + a clean inline/modal confirmation (or at minimum surface `e.response?.data?.error`), and for blob endpoints (`lines 306–309, 333–337`) parse `err.response?.data` Blob via `await err.response.data.text()` before `JSON.parse` to show the actual backend error message.
   - Display `order.envio` (`ciudad`, `direccion`, `apto`, `telefono`, `nombre`) in desktop table (`lines 706–709`) and mobile cards (`lines 769–792`) so providers see the shipping destination returned by `GestionLogisticaProveedorAPIView` (`views.py:2413-2419`).

#### `GestionReservas.vue`
1. **Fix provider order state transition buttons (lines 308–333)**:
   - Remove `|| turista.estado === 'Confirmado'` from line 309 (`'Confirmado'` is not a valid state in `cambiar_producto`).
   - Change line 321–326:
     - When `turista.estado === 'En Tránsito'`: button MUST send `'Llegó'` (label `'Marcar Llegó'`), NOT `'Entregado'`!
     - Add button when `turista.estado === 'Llegó'`: call `actualizarEstadoPedido(turista, 'Entregado')` (label `'Entregar'`).
   - Optional: add `"Rechazar"` button when `turista.estado === 'Pendiente de Empaque'` calling `POST /api/proveedor/gestion-logistica/anular/`.
2. **Fix provider `tabStateMap` (lines 614–619)**:
   - Line 615: `pendientes: ['Pendiente de Empaque']` (or keep `'Confirmado'` only for display).
   - Line 616: `encamino: ['Enviado', 'En Tránsito', 'Llegó']` (adds `'Llegó'`).
   - Line 618: `anulados: ['Devuelto', 'Cancelado', 'Reembolsado', 'Rechazado']` (adds `'Rechazado'`).
3. **Surface backend error in `actualizarEstadoPedido` (line 860)**:
   - Use `err.response?.data?.error || 'Error al actualizar el estado del pedido.'` and render `loading`/`error` (`lines 571-572`) in the template (`GestionReservas.vue`).

---

### 4.3 `frontend_project/src/composables/useCatalogo.js` & `frontend_project/src/views/catalogo.vue`

#### `useCatalogo.js`
1. **Update `cargarTours` & add `cargarTodosTours` (lines 24–43)**:
   - Make `cargarTours(opciones = 1)` accept either a page number (preserving `home.vue:37` compatibility) or `{ page = 1, page_size, tipo, agencia_id }`. Pass non-empty params `{ page, ...(page_size ? { page_size } : {}), ...(tipo ? { tipo } : {}), ...(agencia_id ? { agencia_id } : {}) }` to `GET api/catalogo/tours/`.
   - Add `cargarTodosTours = async ({ tipo = null, agencia_id = null } = {}) => { ... }`:
     - Request `page: 1, page_size: 100` (+ `tipo` / `agencia_id` if provided).
     - Loop `for (let p = 2; p <= Math.min(totalPages, 20); p++)` if `res.data.total_pages > 1` and concatenate `results`.
     - Populate `tours.value`, `totalTours.value = count ?? all.length`, and `totalPaginasTours.value = res.data.total_pages ?? 1`.
2. **Normalize `cargarProductos` pagination & forward `tipo` (lines 45–57)**:
   - Add `totalProductos = ref(0)` and `totalPaginasProductos = ref(1)` (exported in `return { ... }`).
   - Normalize `res.data`: if `Array.isArray(res.data?.results)` use `res.data.results`, else `Array.isArray(res.data) ? res.data : []`.

#### `catalogo.vue`
1. **Fix `categoria_paquete_id` field mismatch & query param type (lines 83, 156–163, 485–487)**:
   - Line 83: parse `route.query.cat`: `const filtroCategoria = ref(route.query.cat ? (Number(route.query.cat) || route.query.cat) : '');`.
   - Lines 156–163:
     ```js
     if (filtroCategoria.value) {
       lista = lista.filter(t => String(t.categoria_paquete_id ?? t.categoria_paquete ?? '') === String(filtroCategoria.value));
     } else if (grupoSeleccionado.value) {
       const idsEnGrupo = categoriasTours.value
         .filter(c => c.grupo === grupoSeleccionado.value)
         .map(c => Number(c.id));
       lista = lista.filter(t => idsEnGrupo.includes(Number(t.categoria_paquete_id ?? t.categoria_paquete)));
     }
     ```
2. **Align pagination & server `tipo` filtering with live backend (lines 16–53, 65–70, 212–239, 305, 521)**:
   - Destructure `errorTours`, `errorProductos`, `cargarTodosTours` from `useCatalogo()`.
   - Define `usaFiltroClienteTours = computed(() => Boolean(busqueda.value.trim() || orden.value || filtroUbicacion.value.trim() || filtroDuracion.value || filtroCategoria.value || grupoSeleccionado.value || categoriaActiva.value || filtroRating.value > 0))`.
   - Create `sincronizarTours()` helper:
     - If `usaFiltroClienteTours.value`, call `cargarTodosTours({ tipo: filtroTipo.value || null })`.
     - Else, call `cargarTours({ page: paginaActual.value, page_size: ITEMS_POR_PAGINA, tipo: filtroTipo.value || null })`.
   - In `onMounted`: call `sincronizarTours()`, `cargarProductos((rol || '').toLowerCase() === 'agencia' ? 'agencias' : ((rol || '').toLowerCase() === 'turista' ? 'turistas' : null))`, `cargarCategorias()`.
   - Update `toursMostrados`:
     - If `usaFiltroClienteTours.value`: slice `toursFiltrados.value` by `(paginaActual.value - 1) * ITEMS_POR_PAGINA`..`+ ITEMS_POR_PAGINA`.
     - Else: return `toursFiltrados.value` (already server-paginated for `paginaActual`).
   - Update `totalPaginas`:
     - When `tabActivo === 'tours'`: return `usaFiltroClienteTours.value ? Math.max(1, Math.ceil(toursFiltrados.value.length / ITEMS_POR_PAGINA)) : Math.max(1, totalPaginasTours.value)`.
     - When `tabActivo === 'productos'`: return `Math.max(1, Math.ceil(productosFiltrados.value.length / ITEMS_POR_PAGINA))`.
   - Update `cambiarPagina(p)`:
     - Only call `cargarTours(...)` when `tabActivo.value === 'tours' && !usaFiltroClienteTours.value`.
   - Watch `[filtroTipo, usaFiltroClienteTours]` (and `tabActivo === 'tours'`) to call `sincronizarTours()`.
   - Line 305 (Tours tab badge): show `totalTours` (when `!usaFiltroClienteTours` or unfiltered) or `toursFiltrados.length`, instead of `tours.length` (capped at 20).
   - Line 521 (Result counter): show `tabActivo === 'tours' ? (usaFiltroClienteTours ? toursFiltrados.length : totalTours) : productosFiltrados.length`.
3. **Fix null-safety, sort coercion, guest empty state & error UI (lines 121–125, 135, 167–194, 439, 546)**:
   - Lines 135 & 182: replace template interpolation with `[...].filter(Boolean).join(' ').toLowerCase()`.
   - Lines 167–170 & 189–192: coerce with `Number(a.precio || 0)` and `Number(b.rating || 0)`.
   - Lines 176–177 & 121–125: use `(rol || '').toLowerCase()` consistently (and filter `categoriasProductosRel` by role).
   - Line 439: simplify `@click="filtroTipo = ''"`.
   - Line 546: remove `&& !(!rol && tabActivo === 'productos')` so unauthenticated users see the empty state when 0 products match.
   - Add an error banner block between `v-if="cargando"` (line 533) and `v-else-if` empty state (line 546) when `(tabActivo === 'tours' ? errorTours : errorProductos)` is set, with a `"Reintentar"` button.

---

## 5. Verification Method

1. **Frontend build & bundle check (must run after `worker_m6b` edits)**:
   ```bash
   cd /home/patrick/Documentos/Proyectos/Amazonia-Viva/frontend_project
   npm ci
   npm run build
   ```
   Expected: exit code `0`, zero Vite/Rollup syntax or import resolution errors.
2. **Static contract checks (runnable anywhere)**:
   - Verify no raw unvalidated `:href="perfil.informacion_contacto..."` remains in `VistaPerfilPublico.vue` and `rel="noopener noreferrer"` is present on all `target="_blank"` anchors.
   - Verify `VistaPerfilPublico.vue` handles `res.data?.results` for `CatalogoTours`.
   - Verify `VentasProveedor.vue` and `GestionReservas.vue` contain `'Llegó'` and `'Rechazado'` in tab maps and match `operaciones_pedidos.py:84-88` transitions (`Pendiente de Empaque -> Enviado -> En Tránsito -> Llegó -> Entregado`).
   - Verify `VentasProveedor.vue` no longer references `/panel/perfil-empresa` or `precio_total`.
   - Verify `catalogo.vue` uses `categoria_paquete_id` (with `categoria_paquete` fallback) and `useCatalogo.js` forwards `tipo` / `page` / `page_size` and normalizes `results`.
   - Verify `git rev-parse main` remains `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` and no files outside `M6b` ownership were touched.
3. **Functional E2E checks (staging/local with Django + Vite)**:
   - Open `/perfil/<agencia_id>?tipo=agencia`: verify tours load (no `res.data.map` crash), `Contactar` opens contact modal, `Filtros` button toggles filters, and a malicious `javascript:alert(1)` social link is suppressed.
   - As `proveedor` on `/panel/gestion-reservas` (and `/panel/gestion-ventas`): advance a paid order step-by-step `Pendiente de Empaque -> Enviado -> En Tránsito -> Llegó -> Entregado` across tabs without disappearing or HTTP 400; reject a `'Pendiente de Empaque'` order and verify it appears under `Anulados` with `'Rechazado'` badge.
   - On `/catalogo/tours` with >20 tours: test group/subcategory filter (`categoria_paquete_id`), search `q`, sort `precio_asc`, and pagination across pages; test `/catalogo/productos` logged out with non-matching search to confirm empty state renders.
4. **Invalidation conditions**:
   - Any backend change by `M6a` that alters `CatalogoTours`/`CatalogoProductos` response keys or `operaciones_pedidos.py` transition rules requires re-verifying the corresponding contract row in Section 1.1.
