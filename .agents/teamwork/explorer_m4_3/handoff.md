# Handoff Report — `explorer_m4_3` (`M4_liquidacion_catalogo_carrito` / `P0-07` Part B)

**Core Summary:** `P0-07` Part B stems from five interacting defects across auth storage, cart hydration, and cart validation: (1) `login.vue` and `signup.vue` never persist `email` in `localStorage` (and `axios.js` fails to clear it on 401), forcing `useCarrito.js` onto `carrito_amazonia_invitado` across accounts; (2) `useCarrito.js` drops `stock` when hydrating from `GET /api/carrito/`, while `CarritoItemDetailSerializer.get_stock` returns total `capacidad` instead of remaining `cupos_disponibles` for packages and omits `disponible`; (3) `CarritoView.post`/`patch` omit package cupos checks and reject `flexible` tours with `fecha_reserva: null`; (4) `carrito.vue:75-79` enforces the `+7 días` rule on `fijo` tours as well as `flexible`, suffers from `null >= 0` coercion on cupos errors, and skips `productosSeleccionados` stock validation in `irAPago()`; and (5) `useCarrito.agregarItem` + `useCatalogo.agregarAlCarrito` overwrite `cantidad` back to `1` on duplicate adds and do not cap against `stock`.

---

## 1. Observation

### 1.1 Per-User Cart Isolation & `localStorage` (`useCarrito.js`, `login.vue`, `signup.vue`, `header.vue`, `axios.js`)
- `frontend_project/src/composables/useCarrito.js:11-14`:
  ```js
  const getStorageKey = () => {
      const email = localStorage.getItem('email');
      return email ? `carrito_amazonia_${email}` : 'carrito_amazonia_invitado';
  };
  ```
- `autenticacion/serializers.py:119-127` (`SerializersLogin.validate`): backend already returns `'email': self.user.email` inside `response.data['usuario']`.
- `frontend_project/src/views/login.vue:27-36`: persists `token`, `refresh_token`, `nombre`, `apellido`, `nombre_usuario`, `nombre_empresa`, `nombre_agencia`, `rol` — **omits `email`**, then calls `window.location.assign('/')`.
- `frontend_project/src/views/signup.vue:174-182` (`iniciarSesion`): identical — persists the same 8 keys from `api/login/` and **omits `email`**, then line 211 calls `window.location.assign('/')`.
- `frontend_project/src/components/header.vue:55-80`:
  - `onMounted` (`55-62`) calls `cargarDesdeBackend()` when `token` is truthy.
  - `cerrarSesion` (`69-80`) runs `localStorage.clear()`, `resetearCarrito()`, and `window.location.href = '/'`.
- `frontend_project/src/api/axios.js:42-43`: on 401 refresh failure, removes **only** `['token', 'refresh_token', 'rol']` before redirecting to `/auth/login` — leaves `email` (and profile keys) in `localStorage`.

### 1.2 Backend Cart APIs & Serializers (`autenticacion/views.py`, `autenticacion/serializers.py`, `autenticacion/compras.py`)
- `autenticacion/serializers.py:741-803` (`CarritoItemDetailSerializer`):
  - `Meta.fields` (`799-802`): `['id', 'tipo', 'item_id', 'nombre', 'precio', 'imagen', 'subtitulo', 'fecha_reserva', 'tipo_paquete', 'fecha_realizacion', 'stock', 'cantidad']`.
  - `get_stock` (`791-795`):
    ```python
    def get_stock(self, obj):
        if obj.paquetes: return obj.paquetes.capacidad
        if obj.producto: return obj.producto.stock
        return 0
    ```
    Returns static `capacidad` for packages instead of `calcular_cupos_disponibles(obj.paquetes, obj.fecha_reserva or obj.paquetes.fecha_realizacion)` (`serializers.py:12-36`), and does not expose `disponible`/`activo`.
- `autenticacion/views.py:942-998` (`CarritoView`):
  - `get` (`945-958`): returns `CarritoItemDetailSerializer(items, many=True).data` for `Carrito(usuario=request.user, status=True)`.
  - `post` (`960-983`):
    - Products (`969-973`): validates `disponible=True`, `tipo_catalogo`, and `cantidad > obj.stock`.
    - Packages (`974-978`): checks `hasattr(request.user, 'turista')`, `activo=True`, calls `fecha = fecha_item(obj, request.data.get('fecha_reserva'))` (which raises 400 when `fecha_reserva` is `None` on `flexible` packages, `compras.py:21-27`), and **never checks `calcular_cupos_disponibles(obj, fecha) < cantidad`**.
    - Persistence (`980-982`): `Items.objects.update_or_create(..., defaults={'cantidad': cantidad, 'precio': obj.precio, 'fecha_reserva': fecha})` — defaults `cantidad` to `1` if omitted.
  - `patch` (`985-997`):
    - Checks `item.producto_id and item.cantidad > item.producto.stock` (`991`) — does not check `item.producto.disponible`.
    - Validates `fecha_item` when `'fecha_reserva' in request.data` (`993-994`), but **never checks `calcular_cupos_disponibles` or `item.paquetes.activo`** when `cantidad` or `fecha_reserva` is updated on a package.
- `autenticacion/compras.py:21-32` (`fecha_item`):
  - `fijo`: requires `fecha >= timezone.localdate()` and `fecha == paquete.fecha_realizacion`.
  - `flexible`: requires `fecha >= timezone.localdate() + timedelta(days=7)`.

### 1.3 Frontend Hydration, Sync & `carrito.vue` (`useCarrito.js`, `carrito.vue`, `useCatalogo.js`, `detalle-paquete.vue`, `detalle-producto.vue`)
- `frontend_project/src/composables/useCarrito.js`:
  - `cargarDesdeBackend` (`68-95`): maps `res.data` into `{ id, db_id, tipo, nombre, precio, imagen, subtitulo, cantidad, seleccionado: true, fecha_reserva, tipo_paquete, fecha_realizacion, uuid }` — **completely omits `stock`** (and always resets `seleccionado: true`).
  - `agregarItem` (`102-123`): if `yaExiste`, increments `yaExiste.cantidad = (yaExiste.cantidad || 1) + 1` **without checking `stock`**, and fires `PATCH` if `yaExiste.db_id` exists; meanwhile `useCatalogo.js:128-143` unconditionally fires `POST api/carrito/` without `cantidad`, which resets DB `cantidad` back to `1` via `update_or_create`!
  - `actualizarCantidad` (`141-153`): `const val = Math.max(1, Number(nuevaCantidad));` — does not guard against `NaN` (`Math.max(1, NaN)` is `NaN`), does not check `item.stock`, and does not revert on `PATCH` failure.
  - `actualizarFecha` (`155-166`): sends `PATCH { fecha_reserva: nuevaFecha }` even when `nuevaFecha` is `''`, triggering HTTP 400.
- `frontend_project/src/views/carrito.vue`:
  - Line 22: `const fechaMinima = computed(() => sumarDiasISO(hoyEnColombia(), 7));` (used as `:min="fechaMinima"` inside `v-if="item.tipo_paquete === 'flexible'"` on line 286).
  - Lines 35-38: `obtenerCuposDisponibles` (`useCatalogo.js:154-163`) catches errors and returns `null`, causing `res.cupos_disponibles` (`carrito.vue:36`) to throw and set `cuposStatus.value[item.uuid] = { cupos: null, cargando: false }`.
  - Lines 72-79 (`irAPago`): loops over **all** `toursSeleccionados.value` and rejects any `tour.fecha_reserva < minFecha` (`hoy + 7 días`) — **improperly blocking `fijo` tours** scheduled `< 7` days from today.
  - Lines 81-93 (`irAPago`): only checks `cuposStatus.value[tour.uuid]` (which is only populated if the user manually edited the flexible date input in the current session); **never checks `tour.stock` (for `fijo` or pre-hydrated tours) and never checks `productosSeleccionados` against `stock`**.
  - Lines 336, 339, 348 (tour `+` button & warning): checks `cuposStatus[item.uuid] && item.cantidad >= cuposStatus[item.uuid].cupos`. When `cupos` is `null` (loading or error), JS coerces `1 >= null` -> `true` (disables `+` and displays `"Excede cupos (máx: )"`).
  - Lines 446, 449, 458 (product `+` button & warning): compares `item.cantidad` to `item.stock`, which is `undefined` both after `cargarDesdeBackend()` and after `detalle-producto.vue:62-70` (`stock` never passed).
  - No `onMounted` refresh: navigating via SPA router from `/catalogo` to `/carrito` relies on stale `localStorage` / initial `header.vue` load rather than refreshing `stock` / `cupos` from `GET /api/carrito/`.
- Verification command check: `git rev-parse main` returned `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (untouched).

---

## 2. Logic Chain

1. Because `login.vue:27-35` and `signup.vue:174-182` omit `localStorage.setItem('email', ...)` (Obs 1.1), `useCarrito.js:12` (`getStorageKey`) always evaluates `email === null` and reads/writes `'carrito_amazonia_invitado'`, causing distinct users on the same browser to share the same local cart key until `cargarDesdeBackend()` overwrites it (or leak items if `cargarDesdeBackend()` fails/lags). Additionally, because `axios.js:42` leaves `email` behind on 401 refresh failure, an expired session retains the previous user's `email` key.
2. Because `useCarrito.js:75-89` omits `stock` (Obs 1.3) and `CarritoItemDetailSerializer.get_stock` returns `capacidad` instead of `calcular_cupos_disponibles` for packages (Obs 1.2), `carrito.vue` has `item.stock === undefined` for hydrated products and overstated `capacidad` for fixed/dated packages, disabling client-side stock guards on `+` buttons and allowing checkout attempts with insufficient stock/cupos.
3. Because `carrito.vue:75-79` applies `tour.fecha_reserva < fechaMinima.value` (`+7 días`) unconditionally to all `toursSeleccionados` (Obs 1.3), whereas backend `compras.py:26-31` applies `+7 días` **only** to `flexible` tours (Obs 1.2), valid `fijo` tours departing within 0–6 days are blocked on the frontend.
4. Because `carrito.vue` uses truthiness on `cuposStatus[item.uuid]` without `typeof ... === 'number'` checks (Obs 1.3), a failed `obtenerCuposDisponibles` call (`cupos: null`) triggers JS `null -> 0` coercion (`1 >= null === true`), wrongly disabling quantity increments.
5. Because `CarritoView.post` calls `fecha_item` unconditionally on `paquete_id` and neither `post` nor `patch` validates package `calcular_cupos_disponibles` (Obs 1.2), flexible tours added without a date fail with HTTP 400 and package `PATCH` requests can exceed available cupos in DB.

---

## 3. Caveats

1. Local test/build runtimes (`django`, `node`/`npm`) remain absent in this sandbox host (as documented in `INFORME_DIAGNOSTICO.md` §3.1), so all specs below were verified by static code inspection and cross-checking against existing `autenticacion/tests.py` assertions; runtime execution must be run in the project CI/Docker/venv environment by workers/QA.
2. **Boundary with Part A (`explorer_m4_2`: `useCatalogo.js` & `detalle-paquete.vue`)**:
   - Even if Part A updates `detalle-paquete.vue` to send a date for flexible tours, `carrito.vue` intentionally allows editing flexible tour dates and holding flexible tours before picking a date; therefore updating `CarritoView.post`/`patch` to permit `fecha_reserva=None` for `flexible` packages while keeping strict `fecha_item` in `compras.py` makes both Part A strategies work cleanly.
   - `detalle-producto.vue:62-70`, `detalle-paquete.vue:231-243`, and `useCatalogo.js:112-143` interact with `useCarrito.agregarItem`. Part A / frontend workers must align so `stock` is passed in `extra` and `useCatalogo.js` does not fire a `POST` with default `cantidad: 1` after `agregarItem` already incremented an item with `db_id`.
3. **Boundary with M5**: Did NOT include email verification, password reset, T&C checkbox in `signup.vue`, or RNT changes — only `email` persistence in `localStorage` for `P0-07` cart isolation.

---

## 4. Conclusion — Exact Change Specifications & Test Cases (Disjoint Ownership)

### A. Backend Worker Ownership (`autenticacion/**`)

#### A1. `autenticacion/serializers.py` — `CarritoItemDetailSerializer` (lines 791–802)
- Update `get_stock(self, obj)`:
  - For `obj.paquetes`: compute `fecha_ref = obj.fecha_reserva or obj.paquetes.fecha_realizacion` and return `calcular_cupos_disponibles(obj.paquetes, fecha_ref)`.
  - For `obj.producto`: return `obj.producto.stock`.
  - Otherwise return `0`.
- Add `disponible = serializers.SerializerMethodField()` and `get_disponible(self, obj)`:
  - For `obj.paquetes`: return `False` if `not obj.paquetes.activo`; if `obj.paquetes.tipo_paquete == 'fijo'` and `obj.paquetes.fecha_realizacion`, return `obj.paquetes.fecha_realizacion >= timezone.localdate()`; otherwise `True`.
  - For `obj.producto`: return `bool(obj.producto.disponible)`.
  - Otherwise `False`.
- Add `'disponible'` to `CarritoItemDetailSerializer.Meta.fields`.

#### A2. `autenticacion/views.py` — `CarritoView.post` & `CarritoView.patch` (lines 960–997)
- In `CarritoView.post` (lines 974–978):
  - Import `calcular_cupos_disponibles` from `.serializers`.
  - Read `raw_fecha = request.data.get('fecha_reserva')`.
  - If `obj.tipo_paquete == 'flexible'` and `raw_fecha in (None, '')`: set `fecha = None` and validate `if cantidad > obj.capacidad: raise ValidationError({'error': 'Cupos insuficientes.'})`.
  - Otherwise (`fijo`, or `flexible` with non-empty `raw_fecha`): call `fecha = fecha_item(obj, raw_fecha)` and validate `if calcular_cupos_disponibles(obj, fecha) < cantidad: raise ValidationError({'error': 'Cupos insuficientes.'})`.
- In `CarritoView.patch` (lines 985–997):
  - Import `calcular_cupos_disponibles` from `.serializers`.
  - For `item.producto_id`: check `if not item.producto.disponible or item.cantidad > item.producto.stock: raise ValidationError({'error': 'Stock insuficiente.'})`.
  - For `'fecha_reserva' in request.data and item.paquetes_id`:
    - If `item.paquetes.tipo_paquete == 'flexible'` and `request.data['fecha_reserva'] in (None, '')`: set `item.fecha_reserva = None`.
    - Else: `item.fecha_reserva = fecha_item(item.paquetes, request.data['fecha_reserva'])`.
  - For `item.paquetes_id` (always on `patch`):
    - Check `if not item.paquetes.activo: raise ValidationError({'error': 'Paquete no disponible.'})`.
    - Compute `fecha_ref = item.fecha_reserva or (item.paquetes.fecha_realizacion if item.paquetes.tipo_paquete == 'fijo' else None)`.
    - Validate `if calcular_cupos_disponibles(item.paquetes, fecha_ref) < item.cantidad: raise ValidationError({'error': 'Cupos insuficientes.'})`.

#### A3. Backend Test Cases (`autenticacion/tests.py`)
Add tests in `SecurityTests` (or dedicated cart test class with `@override_settings(DEBUG=True, SECURE_SSL_REDIRECT=False)`):
1. `test_get_carrito_hydrates_stock_cupos_and_disponible`:
   - Create a product (`stock=4, disponible=True`), a `fijo` package (`capacidad=5`, 2 spots held via pending/paid `ReservaFecha`), and a `flexible` package (`capacidad=6`) with `fecha_reserva=None`.
   - `GET /api/carrito/` returns `stock == 4` & `disponible == True` for product, `stock == 3` & `tipo_paquete == 'fijo'` for fixed tour, and `stock == 6` & `tipo_paquete == 'flexible'` for flexible tour.
   - Mark product `disponible=False` -> `GET /api/carrito/` returns `disponible == False`.
2. `test_post_carrito_flexible_allows_null_fecha_and_validates_cupos`:
   - `POST /api/carrito/` for `flexible` package with `fecha_reserva: None` returns `201` with `fecha_reserva: None`.
   - `POST /api/carrito/` for `flexible` package with `cantidad > capacidad` returns `400`.
   - `POST /api/carrito/` for `fijo` package with `cantidad > cupos_disponibles` returns `400`.
   - `POST /api/carrito/` for `flexible` package with valid `+8 días` date succeeds (`201`), while `+3 días` date fails (`400`).
3. `test_patch_carrito_validates_package_cupos_and_product_availability`:
   - `PATCH /api/carrito/<pk>/` increasing `cantidad` above `cupos_disponibles` (or `capacidad`) returns `400`.
   - `PATCH /api/carrito/<pk>/` on an unavailable product (`disponible=False`) returns `400`.
   - `PATCH /api/carrito/<pk>/` on `flexible` package updating `fecha_reserva` to `+8 días` succeeds (`200`) and `+3 días` returns `400`.

---

### B. Frontend Worker Ownership (`frontend_project/src/**`)

#### B1. `frontend_project/src/views/login.vue` (around lines 27–35)
- Persist normalized email right after `refresh_token`:
  ```js
  const emailUsuario = (response.data.usuario?.email || formulario.value.email || '').trim().toLowerCase()
  if (emailUsuario) localStorage.setItem('email', emailUsuario)
  ```

#### B2. `frontend_project/src/views/signup.vue` (`iniciarSesion`, around lines 174–182)
- Persist normalized email right after `refresh_token`:
  ```js
  const emailUsuario = (response.data.usuario?.email || formulario.value.email || '').trim().toLowerCase()
  if (emailUsuario) localStorage.setItem('email', emailUsuario)
  ```

#### B3. `frontend_project/src/api/axios.js` (line 42)
- On 401 refresh failure, clear `'email'` and user profile keys alongside tokens so expired sessions cannot leak the previous user's cart key:
  ```js
  ['token', 'refresh_token', 'rol', 'email', 'nombre', 'apellido', 'nombre_usuario', 'nombre_empresa', 'nombre_agencia', 'foto_url'].forEach(key => localStorage.removeItem(key));
  ```

#### B4. `frontend_project/src/composables/useCarrito.js`
1. `getStorageKey()` (lines 11–14): normalize `const email = (localStorage.getItem('email') || '').trim().toLowerCase();`.
2. `cargarDesdeBackend()` (lines 68–95):
   - Snapshot existing `seleccionado` flags keyed by `${i.tipo}:${i.id}` before overwriting `itemsCarrito.value`.
   - Hydrate `stock`: `item.stock !== null && item.stock !== undefined ? Number(item.stock) : null`.
   - Hydrate `disponible`: `item.disponible !== undefined ? Boolean(item.disponible) : true`.
   - Hydrate `fecha_reserva`: `item.fecha_reserva || (item.tipo_paquete === 'fijo' ? (item.fecha_realizacion || null) : null)`.
   - Restore `seleccionado`: `prevSeleccion.has(clave) ? prevSeleccion.get(clave) : true`.
3. `agregarItem(item)` (lines 102–123):
   - Normalize incoming `stock`: `const incomingStock = item.stock !== null && item.stock !== undefined ? Number(item.stock) : null;`.
   - If `yaExiste`:
     - Update `yaExiste.stock` if `incomingStock !== null`, `yaExiste.disponible = item.disponible ?? yaExiste.disponible ?? true`, and `if (item.fecha_reserva) yaExiste.fecha_reserva = item.fecha_reserva`.
     - Check limit: `const maxStock = typeof yaExiste.stock === 'number' ? yaExiste.stock : null;`. If `maxStock !== null && (yaExiste.cantidad || 1) >= maxStock`, do **not** increment past `maxStock` (return `{ item: yaExiste, limiteAlcanzado: true }` or `false`).
     - Otherwise increment `yaExiste.cantidad = (yaExiste.cantidad || 1) + 1`, and sync via `PATCH` if `yaExiste.db_id` exists (with `onError` revert if needed, or coordinate with `useCatalogo.js` so `useCatalogo.js` does not overwrite with `POST { cantidad: 1 }`).
   - If new item:
     - If `incomingStock !== null && incomingStock <= 0`, do not add.
     - Push `{ ...item, stock: incomingStock, disponible: item.disponible ?? true, uuid: crypto.randomUUID(), cantidad: Math.max(1, Number(item.cantidad) || 1), seleccionado: true }`.
4. `actualizarCantidad(uuid, nuevaCantidad)` (lines 141–153):
   - Guard against `NaN`: `const parsed = Number(nuevaCantidad); let val = Number.isFinite(parsed) ? Math.max(1, Math.trunc(parsed)) : 1;`.
   - Enforce `stock` cap if `typeof item.stock === 'number' && item.stock > 0`: `val = Math.min(val, item.stock)`.
   - Save previous `const anterior = item.cantidad; item.cantidad = val;` and on `PATCH` failure revert `item.cantidad = anterior`.
5. `actualizarFecha(uuid, nuevaFecha)` (lines 155–166):
   - Skip `PATCH` when `nuevaFecha` is empty (`''` / `null`) unless intentionally clearing; if `item.db_id && nuevaFecha`, send `PATCH` and revert on error.
6. **Coordination with Part A (`useCatalogo.js`, `detalle-producto.vue`, `detalle-paquete.vue`)**:
   - `detalle-producto.vue:62-70` should pass `stock: producto.value.stock` in `extra`.
   - `detalle-paquete.vue:231-243` should pass `stock: cuposDisponibles.value ?? tour.value.capacidad` in `extra`.
   - `useCatalogo.js:112-143` should forward `stock: extra.stock ?? null`, check `agregarItem` result, and when `token` exists, either pass `cantidad: itemLocal.cantidad` in `POST api/carrito/` or skip `POST` when `itemLocal.db_id` is already set.

#### B5. `frontend_project/src/views/carrito.vue`
1. Import `onMounted` from `'vue'` and destructure `productosSeleccionados, cargarDesdeBackend` from `useCarrito()`.
2. On `onMounted`: if `localStorage.getItem('token')`, call `await cargarDesdeBackend()`.
3. Helper functions:
   - `fechaEfectivaTour = (tour) => tour.tipo_paquete === 'fijo' ? (tour.fecha_reserva || tour.fecha_realizacion || null) : (tour.fecha_reserva || null);`
   - `cuposDisponiblesTour = (item) => typeof cuposStatus.value[item.uuid]?.cupos === 'number' ? cuposStatus.value[item.uuid].cupos : (typeof item.stock === 'number' ? item.stock : null);`
4. Fix `manejarCambioFecha` (`26-40`):
   - Check `if (res && typeof res.cupos_disponibles === 'number')` before assigning `cuposStatus.value[item.uuid] = { cupos: res.cupos_disponibles, cargando: false };`, otherwise `{ cupos: null, cargando: false }`.
5. Fix `toursSeleccionadosSinFecha` (`52-54`): use `!fechaEfectivaTour(t)`.
6. Fix `irAPago()` (`64-102`):
   - Validate `toursSinFecha` using `!fechaEfectivaTour(t)`.
   - Compute `const hoy = hoyEnColombia(); const minFecha = fechaMinima.value;`.
   - For each `tour` in `toursSeleccionados.value`:
     - If `tour.disponible === false`: notify error `"El tour '${tour.nombre}' ya no está disponible."` and return.
     - `const fecha = fechaEfectivaTour(tour);`
     - If `tour.tipo_paquete === 'flexible'`: enforce `fecha < minFecha` (`+7 días`) -> warning `"La fecha de '${tour.nombre}' debe ser al menos 7 días a futuro."`.
     - Else (`fijo`): enforce `!fecha || fecha < hoy` -> warning `"La fecha de salida de '${tour.nombre}' no es válida o ya pasó."` (**do NOT apply `+7 días` to `fijo`**).
     - Check `const cupos = cuposDisponiblesTour(tour);` -> if `cupos !== null && (cupos <= 0 || tour.cantidad > cupos)`, notify error and return.
   - For each `prod` in `productosSeleccionados.value`:
     - If `prod.disponible === false`: notify error `"El producto '${prod.nombre}' ya no está disponible."` and return.
     - If `typeof prod.stock === 'number'`:
       - If `prod.stock <= 0`: notify error `"El producto '${prod.nombre}' está agotado."` and return.
       - If `prod.cantidad > prod.stock`: notify error `"Stock insuficiente para '${prod.nombre}'. Disponibles: ${prod.stock}, Pedidos: ${prod.cantidad}"` and return.
7. Fix template stock/cupos checks:
   - Tour `+` button (`334-345`): disable when `item.disponible === false || (cuposDisponiblesTour(item) !== null && item.cantidad >= cuposDisponiblesTour(item))` (prevents `null >= 0` coercion!).
   - Tour warning (`348-353`): show when `cuposDisponiblesTour(item) !== null && item.cantidad > cuposDisponiblesTour(item)` with `máx: {{ cuposDisponiblesTour(item) }}`.
   - Product `+` button (`444-455`) & warning (`458-460`): guard with `typeof item.stock === 'number'` and `item.disponible === false`.

#### B6. Frontend Test / Verification Scenarios
1. **Per-user cart isolation**: Login as User A -> verify `localStorage.getItem('email') === 'usera@...'` and cart key `carrito_amazonia_usera@...`; logout (`localStorage.clear()`) -> guest key `carrito_amazonia_invitado` is empty; login as User B without prior logout -> `localStorage.getItem('email')` switches to `userb@...` and `cargarDesdeBackend()` hydrates only User B's items; simulate 401 refresh failure -> `email` removed from `localStorage`.
2. **Stock hydration & limits**: `GET /api/carrito/` returns product `stock: 2` and fixed tour `stock: 1` (cupos restantes); `carrito.vue` disables `+` at `cantidad === 2` / `1`, shows warning if `cantidad > stock` (e.g. stock dropped in DB), and `irAPago()` blocks checkout for both out-of-stock products and over-capacity tours.
3. **`+7 días` rule scoped to `flexible` only**: Fixed tour with `fecha_realizacion = hoy + 2 días` passes `irAPago()` and navigates to `/checkout/viajeros`; fixed tour with `fecha_realizacion = hoy - 1 día` is blocked; flexible tour with `fecha_reserva = hoy + 5 días` is blocked while `hoy + 7 días` passes.
4. **Error resilience**: `obtenerCuposDisponibles` returning `null` does NOT disable the `+` button or print `"máx: null"`.

---

## 5. Verification Method

1. **Git safety check**:
   ```bash
   git rev-parse main   # Must remain 8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7
   ```
2. **Backend validation** (in environment with Django deps installed):
   ```bash
   python manage.py check
   python manage.py makemigrations --check --dry-run
   python manage.py test autenticacion --noinput
   python scripts/versionamiento.py check
   ```
3. **Frontend build & inspection** (in environment with Node/npm installed):
   ```bash
   cd frontend_project && npm ci && npm run build
   ```
4. **Invalidation conditions**:
   - Any backend change that removes `stock` or breaks `CarritoItemDetailSerializer` keys, or any frontend change in `useCatalogo.js` (Part A) that continues calling `POST /api/carrito/` without `cantidad` when `db_id` exists, invalidates the sync guarantees above and must be re-verified.
