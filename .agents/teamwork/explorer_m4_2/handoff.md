# Handoff Report — `explorer_m4_2` (`M4_liquidacion_catalogo_carrito` / `P0-07` Part A)

**Core Summary:** `P0-07` Part A is caused by three interacting defects: (1) `useCatalogo.js:20,135` omits `itemsCarrito` from `useCarrito()` destructuring (`ReferenceError`), omits `cantidad`/`stock`, and swallows server errors while displaying success; (2) `detalle-paquete.vue` defines `fechaElegida` and `consultarCupos` in script but lacks a flexible date picker in template and hardcodes `fecha_reserva: null`; and (3) `CarritoView.post` (`autenticacion/views.py:978`) rejects `fecha_reserva: null` on `flexible` packages with HTTP 400 and skips package capacity checks (`calcular_cupos_disponibles`). Disjoint frontend and backend change specs and test cases are provided below.

---

## 1. Observation

### 1.1 `frontend_project/src/composables/useCatalogo.js`
- **Line 20**: `const { agregarItem } = useCarrito();` — `itemsCarrito` is exported by `useCarrito()` (`useCarrito.js:190`) but NOT destructured here.
- **Lines 22-23**: `totalTours` and `totalPaginasTours` are instantiated per-call inside `export function useCatalogo()`, unlike the module-level singleton refs (`tours`, `productos`, `categoriasTours`, etc.) at lines 7-16.
- **Lines 112-147 (`agregarAlCarrito`)**:
  - Synchronous function (`const agregarAlCarrito = (id, precio, tipo = 'paquete', extra = {}) => { ... return true; }`), even though `detalle-paquete.vue:231` awaits it (`await agregarAlCarrito(...)`).
  - Line 114 calls `agregarItem(...)` locally *before* checking server validation and does NOT forward `extra.stock`.
  - Lines 129-131 construct `data`:
    - `tipo === 'producto'` → `{ producto: id, precio }` (omits `cantidad`)
    - `tipo === 'paquete'` → `{ paquetes: id, precio, fecha_reserva: extra.fecha_reserva || null }` (omits `cantidad`)
  - Line 135: `const itemLocal = itemsCarrito.value.find(i => i.id === id && i.tipo === tipo);` throws `ReferenceError: itemsCarrito is not defined` inside `.then()`, which is caught at line 139 (`console.error(...)`), so `db_id` is never assigned and server HTTP 4xx/5xx rejections are never surfaced to the user.
  - Line 145 unconditionally executes `mostrarNotificacion('¡Agregado al carrito!', 'exito');` and returns `true` even when `POST api/carrito/` rejects.
  - When an item already exists in `itemsCarrito` with `db_id`, calling `agregarItem` (`useCarrito.js:108-116`) increments `yaExiste.cantidad` and fires `PATCH api/carrito/${yaExiste.db_id}/` while `useCatalogo.js:133` simultaneously fires `POST api/carrito/` without `cantidad` (which overwrites `cantidad=1` on the server via `update_or_create`).
- **Callers verified via `grep`**:
  - `catalogo.vue:21`: destructures `{ tours, productos, categoriasTours, cargandoTours, cargandoProductos, cargarTours, cargarProductos, cargarCategorias, totalTours, totalPaginasTours }`.
  - `home.vue:8`: destructures `{ tours, cargandoTours, cargarTours, categoriasTours, cargarCategorias }`.
  - `pago.vue:23`: destructures `{ actualizarStockLocal }`.
  - `carrito.vue:19`: destructures `{ obtenerCuposDisponibles }` (`carrito.vue:35-36` expects `{ cupos_disponibles }` or catch on `null`).
  - `detalle-paquete.vue:22`: destructures `{ obtenerTourPorId, toggleFavorito, agregarAlCarrito }`.
  - `detalle-producto.vue:9`: destructures `{ obtenerProductoPorId, toggleFavorito, agregarAlCarrito }`.

### 1.2 `frontend_project/src/views/detalle-paquete.vue` & `detalle-producto.vue`
- **`detalle-paquete.vue:35-68`**:
  - Imports `hoyEnColombia` (`line 7`) from `@/utils/fechaColombia` (which also exports `sumarDiasISO`).
  - Declares `fechaElegida = ref('')`, `cuposDisponibles = ref(null)`, `cargandoCupos = ref(false)`, `watch(fechaElegida, ...)`, `sinCupos`, `pocoCupos`, and `formatFechaLarga`.
  - `consultarCupos` (`lines 41-53`) sets `cuposDisponibles.value = null` silently in `catch (e)`.
  - **No `fechaMinima` (`+7` days) computed** is defined, and `watch(fechaElegida)` calls `api/cupos/${tour.value.id}/?fecha=${nuevaFecha}` even if `nuevaFecha` is invalid (`< hoy + 7d`).
- **`detalle-paquete.vue:109-111`**:
  - On mount, calls `consultarCupos(tour.value.fecha_realizacion)` only when `tour.value?.tipo_paquete === 'fijo' && tour.value?.fecha_realizacion`.
- **`detalle-paquete.vue:221-243` (`handleAccion('carrito', event)`)**:
  - Line 223 checks `if (cuposDisponibles.value !== null && cuposDisponibles.value <= 0)`.
  - Lines 227-229: `const fechaParaCarrito = tour.value.tipo_paquete === 'fijo' ? tour.value.fecha_realizacion : null;` — never uses `fechaElegida.value`!
  - Does not pass `stock` in `extra` (`lines 235-242`).
  - Does not check the return value of `await agregarAlCarrito(...)`.
- **`detalle-paquete.vue:635-688` (template)**:
  - Lines 638-662 render the date + cupos box ONLY for `v-if="tour.tipo_paquete === 'fijo'"`. There is **no `v-else-if="tour.tipo_paquete === 'flexible'"` date selector** in the template.
  - Lines 664-687 place the "Agregar al carrito" and "Añadir a favoritos" buttons inside `div.mb-5` directly after the `v-if` block without vertical spacing (`space-y-3`).
- **`detalle-producto.vue:61-71`**:
  - Calls `agregarAlCarrito(...)` without `await` and without `stock: producto.value.stock` in `extra`.
- **Cancellation policy copy (DO NOT MODIFY in M4 — recorded for `M5_auth_legal_mocks`)**:
  - `frontend_project/src/views/detalle-paquete.vue:697`: `<span class="font-medium">Cancelación gratuita (24h)</span>`
  - `frontend_project/src/views/carrito.vue:566`: `<span class="text-xs">Cancelación flexible hasta 24h antes</span>`

### 1.3 Backend (`autenticacion/models.py`, `compras.py`, `serializers.py`, `views.py`)
- **`autenticacion/models.py`**:
  - `PaqueteTuristico` (`lines 241-370`): `fecha_realizacion = models.DateField(null=True, blank=True)`, `tipo_paquete` (`'fijo'`/`'flexible'`, default `'flexible'`). `save()` sets `'fijo'` if `fecha_realizacion` is truthy (and deactivates if `< timezone.localdate()`), else `'flexible'`.
  - `Items` (`lines 419-439`): `fecha_reserva = models.DateField(null=True, blank=True)`.
- **`autenticacion/compras.py`**:
  - `fecha_item(paquete, raw)` (`lines 21-32`):
    - Uses `date.fromisoformat(raw) if raw else paquete.fecha_realizacion`.
    - Raises `ValidationError({'error': 'Se requiere una fecha futura válida.'})` if `not fecha or fecha < timezone.localdate()`.
    - For `fijo`: requires `fecha == paquete.fecha_realizacion`.
    - For `flexible`: requires `fecha >= timezone.localdate() + timedelta(days=7)`.
  - `procesar_compra` (`lines 140-165`): calls `fecha = fecha_item(obj, it['fecha_reserva'])` and checks `calcular_cupos_disponibles(obj, fecha) < cantidad`.
- **`autenticacion/serializers.py`**:
  - `calcular_cupos_disponibles(paquete, fecha=None)` (`lines 12-36`): uses `paquete.fecha_realizacion` if `fijo` and `not fecha`; returns `paquete.capacidad` if `flexible` and `not fecha`; otherwise subtracts `ReservaFecha` quantities (for `venta__estado__in=['Completado', 'Pendiente']`, excluding cancelled/rejected/refunded `Detalles_Venta`).
  - `SerializersPaquetes` (`lines 362-425`) & `SerializerDetalleTour` (`lines 805-837`) & `SerializerCatalogoTour` (`lines 428-483`): all return `fecha_realizacion`, `tipo_paquete`, `cupos_disponibles` (and `SerializerDetalleTour` returns `capacidad` as well).
  - `CarritoItemSerializer` (`lines 729-739`): marks `fecha_reserva` as `{'required': False, 'allow_null': True}`.
  - `CarritoItemDetailSerializer` (`lines 741-802`): returns `fecha_reserva`, `tipo_paquete`, `fecha_realizacion`, `stock` (`paquetes.capacidad` or `producto.stock`), `cantidad`.
- **`autenticacion/views.py`**:
  - `PaquetesTuristicos` (`lines 236-349`, agency dashboard) and `CatalogoTours` (`lines 587-708`, public list): both return `fecha_realizacion`, `tipo_paquete`, `cupos_disponibles`. `CatalogoTours:600-604` auto-deactivates expired `fijo` packages (`fecha_realizacion__lt=tz.localdate()`).
  - `CuposDisponiblesView` (`lines 711-745`, `GET /api/cupos/<pk>/?fecha=YYYY-MM-DD`): validates ISO date (returns 400 on bad format) and calls `calcular_cupos_disponibles(paquete, fecha)`. Note: does not filter `activo=True` on `PaqueteTuristico` (`line 722`), and `DetalleTourPublico` (`line 1023`) does not filter out expired `fijo` packages (`fecha_realizacion__lt=tz.localdate()`) if `CatalogoTours` hasn't run yet.
  - `CarritoView.post` (`lines 960-983`):
    - Line 978: `fecha = fecha_item(obj, request.data.get('fecha_reserva'))` — **unconditionally rejects `fecha_reserva: null` (or omitted) on `flexible` packages with HTTP 400**, even though `Items.fecha_reserva` is `null=True, blank=True` and `carrito.vue:277-309` explicitly supports choosing the date later in the cart.
    - Lines 975-978: checks `cantidad > obj.stock` for `producto` (`line 972`), **but never checks `calcular_cupos_disponibles(obj, fecha) < cantidad` (or `cantidad > obj.capacidad`) for `paquete`**!
  - `CarritoView.patch` (`lines 985-997`):
    - Line 994: calls `fecha_item(item.paquetes, request.data['fecha_reserva'])` unconditionally (rejects clearing `fecha_reserva` to `None`/`""` on flexible packages), and does **not** validate `calcular_cupos_disponibles` when `cantidad` or `fecha_reserva` is updated for a package.

---

## 2. Logic Chain

1. **Why cart additions fail for authenticated users (`useCatalogo.js`)**:
   - From Obs 1.1 (`useCatalogo.js:20,135`), `itemsCarrito` is not destructured from `useCarrito()`. Any authenticated `agregarAlCarrito()` call succeeds or fails on `POST api/carrito/`, then immediately throws `ReferenceError` inside `.then()`, jumping to `.catch()`, leaving `db_id` unset, and still displaying `'¡Agregado al carrito!'` because `mostrarNotificacion` runs synchronously outside the promise chain.
   - From Obs 1.1 (`useCatalogo.js:114,129-131` vs `useCarrito.js:108-116`), when adding an existing item a second time, `useCatalogo.js` triggers `agregarItem()` (firing `PATCH` with `cantidad: 2`) AND `POST api/carrito/` without `cantidad` (resetting DB `cantidad` back to `1`). Making `agregarAlCarrito` `async`, awaiting `POST api/carrito/` with `cantidad: nuevaCantidad` before mutating local state (updating existing item fields directly when `existente` is present, or calling `agregarItem` once when new), and surfacing errors eliminates both the `ReferenceError`, the optimistic false-positive, and the `POST`/`PATCH` race.

2. **Why flexible package cart flow is broken (`detalle-paquete.vue` + `CarritoView`)**:
   - From Obs 1.2 (`detalle-paquete.vue:227-229,638-662`), `detalle-paquete.vue` has no date picker UI for `flexible` packages and always passes `fecha_reserva: null`.
   - From Obs 1.3 (`views.py:978` + `compras.py:21-32`), `CarritoView.post` delegates directly to `fecha_item()`, which is designed for final checkout (`procesar_compra`) and requires a non-null date `>= today + 7d`. Thus `POST /api/carrito/` returns HTTP 400 (`'Se requiere una fecha futura válida.'`), which `useCatalogo.js` currently hides.
   - Restoring the `flexible` date picker in `detalle-paquete.vue` (using `fechaMinima = sumarDiasISO(hoyEnColombia(), 7)` and live `consultarCupos`) lets users select and validate their date and capacity directly on the detail page. Simultaneously, allowing `fecha_reserva: null` in `CarritoView.post`/`patch` for `flexible` packages (while keeping `fecha_item()` strict whenever a date IS provided, for all `fijo` packages, and at `procesar_compra`) aligns the API contract with `Items.fecha_reserva (null=True)` and `carrito.vue`'s deferred date selector.

3. **Why capacity & stock checks must match across UI and `CarritoView`**:
   - From Obs 1.2 (`detalle-paquete.vue:235-242`, `detalle-producto.vue:66-70`) and Obs 1.1 (`useCatalogo.js:114`), omitting `stock` leaves `item.stock` undefined in localStorage until `cargarDesdeBackend()` runs, breaking `carrito.vue:336,446` quantity limits.
   - From Obs 1.3 (`views.py:975-997`), `CarritoView.post` and `patch` enforce `obj.stock` for products but skip `calcular_cupos_disponibles` / `obj.capacidad` for packages, allowing cart quantities that exceed tour capacity.

---

## 3. Caveats

1. **No runtime execution in this environment**: As documented in `INFORME_DIAGNOSTICO.md`, local `django`/`node`/`npm` binaries/dependencies are absent in this host, so all observations are from static code inspection; verification commands below must run in the worker's CI/dev environment.
2. **Disjoint ownership boundary with `explorer_m4_1` / `useCarrito.js` / `carrito.vue`**:
   - `useCarrito.js`, `carrito.vue`, `login.vue`, `signup.vue` (and `liquidacion.vue` / `vistas_liquidacion.py`) are owned by the sibling M4 scope. Our specs for `useCatalogo.js` are designed to work cleanly with the existing `useCarrito.js` API (`itemsCarrito`, `agregarItem`) without requiring signature changes to `agregarItem`.
   - Note that `useCatalogo.js` passes `stock` into `agregarItem(...)`; the `useCarrito.js` worker should ensure `cargarDesdeBackend()` (`useCarrito.js:75-89`) also maps `stock: item.stock` (which `CarritoItemDetailSerializer` already returns at `serializers.py:791-801`).
3. **`P1-02` (`catalogo.vue` client filtering) and `P2` (`via.placeholder.com`) are out of scope**: `catalogo.vue:130-172` client-side filtering belongs to `M6b_p1_frontend`; cancellation copy (`detalle-paquete.vue:697`, `carrito.vue:566`) belongs to `M5_auth_legal_mocks`.
4. **Expired `fijo` packages on direct detail access**: `DetalleTourPublico` (`views.py:1023`) does not filter `fecha_realizacion__lt=tz.localdate()`. Spec includes a small safe guard in `DetalleTourPublico` (or `detalle-paquete.vue` UI disable) — noting it in backend spec below so direct URL visits to expired fixed tours behave consistently with `CatalogoTours`.

---

## 4. Conclusion — Exact Disjoint File-by-File Change Specifications & Test Cases

### Ownership Split (Disjoint Files)
- **M4 Backend Worker**:
  - `autenticacion/views.py` (`CarritoView`, `DetalleTourPublico`)
  - `autenticacion/tests.py` (new/updated cart & flexible/fixed package tests)
  - *(No changes needed in `autenticacion/compras.py`, `autenticacion/models.py`, or `autenticacion/serializers.py` — `fecha_item` in `compras.py` must remain strict for checkout, `Items.fecha_reserva` is already `null=True`, and `SerializerDetalleTour`/`CarritoItemDetailSerializer` already expose `tipo_paquete`, `fecha_realizacion`, `cupos_disponibles`, and `stock`.)*
- **M4 Frontend Worker (`P0-07` Part A)**:
  - `frontend_project/src/composables/useCatalogo.js`
  - `frontend_project/src/views/detalle-paquete.vue`
  - `frontend_project/src/views/detalle-producto.vue`

---

### 4.1 Backend Change Specifications (`autenticacion/views.py`)

#### File: `autenticacion/views.py`
1. **`CarritoView.post` (lines 960-983)**:
   - Import `calcular_cupos_disponibles` from `.serializers`.
   - When `paquete_id` is provided:
     - `raw_fecha = request.data.get('fecha_reserva')`
     - If `obj.tipo_paquete == 'flexible'` and (`raw_fecha is None` or `str(raw_fecha).strip() == ''`):
       - Set `fecha = None` (allow deferred date selection in `carrito.vue`; `procesar_compra` still enforces `fecha_item` at checkout).
       - Validate `if cantidad > obj.capacidad: raise ValidationError({'error': 'Cupos insuficientes.'})`.
     - Else (`obj.tipo_paquete == 'fijo'` or `raw_fecha` is non-empty):
       - `fecha = fecha_item(obj, raw_fecha)` (enforces `>= timezone.localdate()`, exact `fecha_realizacion` for `fijo`, `>= timezone.localdate() + timedelta(days=7)` for `flexible`).
       - Validate `if calcular_cupos_disponibles(obj, fecha) < cantidad: raise ValidationError({'error': 'Cupos insuficientes.'})`.
2. **`CarritoView.patch` (lines 985-997)**:
   - Import `calcular_cupos_disponibles` from `.serializers`.
   - When `'fecha_reserva' in request.data and item.paquetes_id`:
     - `raw_fecha = request.data['fecha_reserva']`
     - If `item.paquetes.tipo_paquete == 'flexible'` and (`raw_fecha is None` or `str(raw_fecha).strip() == ''`):
       - `item.fecha_reserva = None`
     - Else:
       - `item.fecha_reserva = fecha_item(item.paquetes, raw_fecha)`
   - After updating `cantidad` / `fecha_reserva`, if `item.paquetes_id`:
     - `fecha_check = item.fecha_reserva or (item.paquetes.fecha_realizacion if item.paquetes.tipo_paquete == 'fijo' else None)`
     - If `fecha_check`:
       - `if calcular_cupos_disponibles(item.paquetes, fecha_check) < item.cantidad: raise ValidationError({'error': 'Cupos insuficientes.'})`
     - Else (`flexible` without `fecha_reserva`):
       - `if item.cantidad > item.paquetes.capacidad: raise ValidationError({'error': 'Cupos insuficientes.'})`
3. **`DetalleTourPublico.get` (lines 1018-1025)**:
   - Before `get_object_or_404`, or via query check: if `tour.tipo_paquete == 'fijo' and tour.fecha_realizacion and tour.fecha_realizacion < timezone.localdate()`, deactivate (`tour.activo = False; tour.save(update_fields=['activo'])`) and return 404 (`{'detail': 'Not found.'}` / `Http404`), keeping `DetalleTourPublico` consistent with `CatalogoTours:600-604`. *(Ensure `timezone` is imported in `views.py` or use `from django.utils import timezone as tz`.)*

---

### 4.2 Frontend Change Specifications (`useCatalogo.js`, `detalle-paquete.vue`, `detalle-producto.vue`)

#### File: `frontend_project/src/composables/useCatalogo.js`
1. **Line 20**: Destructure `itemsCarrito` from `useCarrito()`:
   ```js
   const { itemsCarrito, agregarItem } = useCarrito();
   ```
2. **Lines 17-24 (optional singleton cleanup)**: Move `totalTours = ref(0)` and `totalPaginasTours = ref(1)` to module scope alongside `tours`/`productos` (lines 7-16) so pagination state is shared consistently across callers.
3. **Lines 112-147 (`agregarAlCarrito`)**:
   - Make `agregarAlCarrito` `async` and return `Promise<boolean>` (`true` if added/updated, `false` if rejected).
   - Check `const existente = itemsCarrito.value.find(i => i.id === id && i.tipo === tipo);` and `const nuevaCantidad = existente ? (Number(existente.cantidad) || 1) + 1 : 1;`.
   - **When `token` is present**:
     - Build payload WITH `cantidad: nuevaCantidad` (and for `'paquete'`, `fecha_reserva: extra.fecha_reserva ?? existente?.fecha_reserva ?? null`).
     - `await axios.post('api/carrito/', data)` BEFORE mutating local `itemsCarrito`:
       - On success (`res`):
         - If `existente` exists: update `existente.cantidad = res.data?.cantidad ?? nuevaCantidad`, `if (res.data?.id) existente.db_id = res.data.id`, `if (res.data?.fecha_reserva !== undefined) existente.fecha_reserva = res.data.fecha_reserva`, `if (extra.stock !== undefined && extra.stock !== null) existente.stock = extra.stock`, `existente.precio = precio` (avoids triggering `agregarItem`'s duplicate `PATCH` call!).
         - Else (`!existente`): call `agregarItem({ id, precio, tipo, nombre: extra.nombre || 'Ítem', imagen: extra.imagen || null, subtitulo: extra.subtitulo || '', fecha_reserva: res.data?.fecha_reserva ?? extra.fecha_reserva ?? null, tipo_paquete: extra.tipo_paquete || null, fecha_realizacion: extra.fecha_realizacion || null, stock: extra.stock ?? null, db_id: res.data?.id ?? null })`.
         - Call `mostrarNotificacion('¡Agregado al carrito!', 'exito'); return true;`.
       - On error (`catch (err)`):
         - `console.error('Error al sincronizar ítem con el servidor:', err);`
         - Extract message: `const msg = err?.response?.data?.error || err?.response?.data?.detail || 'No se pudo agregar al carrito.';`
         - `mostrarNotificacion(msg, 'error'); return false;`
   - **When `token` is absent (guest)**:
     - If `extra.stock !== undefined && extra.stock !== null && nuevaCantidad > Number(extra.stock)`:
       - `mostrarNotificacion('No hay más cupos o stock disponible.', 'error'); return false;`
     - Call `agregarItem({ ... , stock: extra.stock ?? null })` (if `existente` exists and `extra.fecha_reserva` is provided, also update `existente.fecha_reserva = extra.fecha_reserva` and `if (extra.stock != null) existente.stock = extra.stock`).
     - `mostrarNotificacion('¡Agregado al carrito!', 'exito'); return true;`

#### File: `frontend_project/src/views/detalle-paquete.vue`
*(Constraint: Do NOT edit line 697 cancellation copy; reserved for M5.)*
1. **Line 7**: Import `sumarDiasISO` alongside `hoyEnColombia`:
   ```js
   import { hoyEnColombia, sumarDiasISO } from '@/utils/fechaColombia';
   ```
2. **Lines 35-62**:
   - Add `const errorCupos = ref('');` and `const fechaMinima = computed(() => sumarDiasISO(hoyEnColombia(), 7));`.
   - Add `fechaFijaVencida` and `fechaFlexibleInvalida` computeds:
     ```js
     const esFlexible = computed(() => tour.value?.tipo_paquete === 'flexible');
     const fechaFijaVencida = computed(() =>
         tour.value?.tipo_paquete === 'fijo'
         && Boolean(tour.value?.fecha_realizacion)
         && tour.value.fecha_realizacion < hoyEnColombia()
     );
     const fechaFlexibleInvalida = computed(() =>
         esFlexible.value && Boolean(fechaElegida.value) && fechaElegida.value < fechaMinima.value
     );
     ```
   - Update `consultarCupos(fecha)` (`lines 41-53`): reset `errorCupos.value = ''`, on error set `errorCupos.value = 'No se pudieron verificar los cupos.'` and `cuposDisponibles.value = null`.
   - Update `watch(fechaElegida, ...)` (`lines 55-58`):
     - If `!nuevaFecha` → `cuposDisponibles.value = null; errorCupos.value = ''; return;`
     - If `esFlexible.value && nuevaFecha < fechaMinima.value` → `cuposDisponibles.value = null; errorCupos.value = ''; return;`
     - Else → `consultarCupos(nuevaFecha);`
3. **Lines 221-243 (`handleAccion('carrito', event)`)**:
   - Guard expired fixed tour:
     ```js
     if (fechaFijaVencida.value) {
         mostrarNotificacion('La fecha de este paquete ya venció.', 'error');
         return;
     }
     ```
   - Guard flexible tour date:
     ```js
     if (esFlexible.value) {
         if (!fechaElegida.value) {
             mostrarNotificacion('Selecciona una fecha de salida (mínimo 7 días de anticipación).', 'warning');
             return;
         }
         if (fechaElegida.value < fechaMinima.value) {
             mostrarNotificacion('La fecha debe tener al menos 7 días de anticipación.', 'warning');
             return;
         }
         if (cargandoCupos.value) {
             mostrarNotificacion('Espera un momento mientras verificamos los cupos.', 'warning');
             return;
         }
         if (errorCupos.value) {
             mostrarNotificacion(errorCupos.value, 'error');
             return;
         }
     }
     ```
   - Check capacity (`cuposDisponibles.value !== null && cuposDisponibles.value <= 0`) -> error notification and return.
   - Pass chosen date and `stock`:
     ```js
     const fechaParaCarrito = tour.value.tipo_paquete === 'fijo'
         ? tour.value.fecha_realizacion
         : fechaElegida.value;

     await agregarAlCarrito(
         tour.value.id,
         tour.value.precio,
         'paquete',
         {
             nombre: tour.value.nombre,
             imagen: imagenPrincipal.value || null,
             subtitulo: `${tour.value.duracion}h · ${tour.value.ubicacion}`,
             fecha_reserva: fechaParaCarrito,
             tipo_paquete: tour.value.tipo_paquete,
             fecha_realizacion: tour.value.fecha_realizacion,
             stock: cuposDisponibles.value ?? tour.value.capacidad ?? null,
         }
     );
     ```
4. **Lines 636-688 (template)**:
   - Wrap buttons or add `space-y-4` between the date/cupos card and the buttons.
   - Directly after `<div v-if="tour.tipo_paquete === 'fijo'" ...>...</div>` (line 662), add `<div v-else-if="tour.tipo_paquete === 'flexible'" class="p-4 rounded-2xl bg-emerald-50 border-2 border-emerald-100 space-y-3">`:
     - Label/header: `"Fecha del tour (Flexible)"`
     - `<input type="date" v-model="fechaElegida" :min="fechaMinima" class="..." />`
     - Helper text: `"Disponible desde el {{ formatFechaLarga(fechaMinima) }} (mín. 7 días)"`
     - Inline warning if `fechaFlexibleInvalida`: `"Debes elegir una fecha con al menos 7 días de anticipación."`
     - Loading / error / cupos status badges (`cargandoCupos`, `errorCupos`, `sinCupos`, `pocoCupos`, `cuposDisponibles`) matching the `fijo` block.
   - Update "Agregar al carrito" button `:disabled="sinCupos || cargandoCupos || fechaFijaVencida || fechaFlexibleInvalida"` (keep clickable when `!fechaElegida` so clicking shows the warning toast).

#### File: `frontend_project/src/views/detalle-producto.vue`
1. **Lines 38, 61-75**:
   - Make `handleAccion` `async` (it already is `async` at line 38!) and `await agregarAlCarrito(...)`.
   - Guard `if (producto.value.stock <= 0) return;` and pass `stock: producto.value.stock` in `extra`:
     ```js
     await agregarAlCarrito(
         producto.value.id,
         producto.value.precio,
         'producto',
         {
             nombre: producto.value.nombre,
             imagen: imagenPrincipal.value || null,
             subtitulo: producto.value.nombre_categoria || '',
             stock: producto.value.stock,
         }
     );
     ```

---

### 4.3 Test Cases (Backend Automated + Frontend Manual/Build)

#### Backend Tests (`autenticacion/tests.py`)
Add tests to a dedicated `TestCase` (e.g., `CarritoPaquetesTests` with `@override_settings(DEBUG=True, SECURE_SSL_REDIRECT=False, PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])`):
1. `test_carrito_post_flexible_allows_null_fecha_and_validates_7_days_when_provided`:
   - `POST /api/carrito/` as `turista` with `{ paquetes: flexible.pk, cantidad: 1, fecha_reserva: null }` → **201**, `Items.fecha_reserva is None`.
   - `POST /api/carrito/` with `fecha_reserva = str(timezone.localdate() + timedelta(days=6))` → **400**.
   - `POST /api/carrito/` with `fecha_reserva = str(timezone.localdate() + timedelta(days=7))` → **201**, `Items.fecha_reserva == today + 7d`.
2. `test_carrito_post_and_patch_enforce_package_capacity`:
   - Set `flexible.capacidad = 2`. `POST /api/carrito/` with `cantidad: 3, fecha_reserva: today + 10d` → **400** (`Cupos insuficientes.`).
   - Create a confirmed `Venta` + `ReservaFecha` using 1 cupo on `today + 10d`. Now `POST /api/carrito/` with `cantidad: 2` on `today + 10d` → **400**; `cantidad: 1` → **201**; `PATCH /api/carrito/<id>/` with `cantidad: 2` → **400**.
   - Verify `PATCH /api/carrito/<id>/` with `fecha_reserva: ''` on flexible clears `fecha_reserva = None` (**200**).
3. `test_carrito_post_fixed_package_requires_exact_valid_date_and_only_turista`:
   - `fijo` package with `fecha_realizacion = today + 10d`: `POST /api/carrito/` with `fecha_reserva: None` → **201** with `fecha_reserva == today + 10d`.
   - `POST /api/carrito/` with wrong date (`today + 12d`) → **400**.
   - `POST /api/carrito/` as `agencia` → **403**.
   - Expired `fijo` package (`fecha_realizacion = today - 1d`, `activo=True` bypassed via `update()`): `GET /api/catalogo/tours/<pk>/` → **404** and `POST /api/carrito/` → **404**.

#### Frontend Verification Cases (Worker Checklist)
1. **Build**: `cd frontend_project && npm ci && npm run build` exits `0`.
2. **Authenticated Flexible Tour Add**: Open `/catalogo/paquete/<flexible_id>`, verify date input `min` equals `hoy + 7d` (America/Bogota), try clicking "Agregar al carrito" without date → warning toast, no network POST, no item added. Select `hoy + 7d`, confirm `api/cupos/<id>/?fecha=...` renders available cupos, click "Agregar al carrito" → `POST /api/carrito/` returns `201` with `cantidad: 1` and `fecha_reserva`, `itemsCarrito[0].db_id` is populated (no `ReferenceError`), clicking a second time sends `POST /api/carrito/` with `cantidad: 2` (no race).
3. **Authenticated Fixed Tour Add**: Open `/catalogo/paquete/<fijo_id>`, verify fixed date card and cupos load on mount, click "Agregar al carrito" → sends `fecha_reserva: tour.fecha_realizacion` and `stock`.
4. **Server Error Surfacing**: Simulate `400` from `POST /api/carrito/` (e.g., exceed capacity) → error toast shown, item NOT added/incremented in `itemsCarrito`.
5. **Product Add (`detalle-producto.vue`)**: Click "Agregar al carrito" → `stock` is stored on the cart item immediately.

---

## 5. Verification Method

Run these commands after implementing M4 changes:
```bash
# Backend checks & tests
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test autenticacion --noinput
python scripts/versionamiento.py check

# Frontend build
cd frontend_project && npm ci && npm run build
```
**Files to inspect**:
- `autenticacion/views.py` (`CarritoView.post`, `CarritoView.patch`, `DetalleTourPublico.get`)
- `autenticacion/tests.py` (`CarritoPaquetesTests`)
- `frontend_project/src/composables/useCatalogo.js` (line 20 `itemsCarrito`, `agregarAlCarrito`)
- `frontend_project/src/views/detalle-paquete.vue` (`fechaMinima`, flexible date picker, `handleAccion`, line 697 untouched)
- `frontend_project/src/views/detalle-producto.vue` (`stock` in `extra`, `await`)

**Invalidation conditions**:
- Any `ReferenceError: itemsCarrito is not defined` in browser console when adding to cart while logged in.
- `POST /api/carrito/` returning `400` when `fecha_reserva: null` is sent for a `flexible` package, or accepting `< today + 7d` when a date IS sent.
- `detalle-paquete.vue:697` or `carrito.vue:566` cancellation copy modified prematurely in M4 (belongs to M5).
- Any change to `main` branch (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`).
