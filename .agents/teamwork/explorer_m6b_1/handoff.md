# Hard Handoff — `explorer_m6b_1` (`M6b_p1_frontend`, Wave 3 Step a)

**Resumen ejecutivo**: Se inspeccionaron los 91 archivos bajo `frontend_project/src/`, el inventario completo de 36 rutas en `frontend_project/src/router/index.js` y todas las referencias de navegación internas. Se verificaron 4 enlaces internos rotos (`/configuraciones`, `/auth/register`, `/mis-reservas`, `/panel/perfil-empresa`) más una ruta `/panel` que renderiza `<RouterView />` en blanco (`components/paneles.vue:7`), la ausencia de ruta `404` catch-all y conflictos en `App.vue:9` / `router.beforeEach` para `/auth/*` inexistentes, la falta de `meta.roles` en `/panel/compras`, `/panel/mis-productos` y otras 5 rutas `/panel/*`, y la redirección a `'/'` sin `?redirect=` ni manejo seguro en `login.vue:88`. Todas las correcciones propuestas respetan estrictamente la propiedad de archivos de `M6b` (`frontend_project/src/**`).

---

## 1. Observation

### 1.1 Inventario completo de rutas en `frontend_project/src/router/index.js` (líneas 28–223)

| Líneas | `path` | `name` | Componente | `meta` actual | Guard ad-hoc en `beforeEach` |
|---|---|---|---|---|---|
| 28–32 | `/` | `home` | `home` | — | `publicPaths` (L236) |
| 33–37 | `/auth/signup` | `auth_signup` | `signup` | — | `publicPaths` (L238), redirige si autenticado (L258) |
| 38–42 | `/auth/login` | `auth_login` | `login` | — | `publicPaths` (L237), redirige si autenticado (L258) |
| 43–47 | `/auth/verificar-email` | `auth_verificar_email` | `verificar-email.vue` | — | `publicPaths` (L239) |
| 48–52 | `/auth/recuperar-password` | `auth_recuperar_password` | `recuperar-password.vue` | — | `publicPaths` (L240) |
| 53–57 | `/auth/restablecer-password` | `auth_restablecer_password` | `restablecer-password.vue` | — | `publicPaths` (L241) |
| 58–62 | `/terminos` | `terminos` | `terminos.vue` | — | `publicPaths` (L244) |
| 63–67 | `/privacidad` | `privacidad` | `privacidad.vue` | — | `publicPaths` (L245) |
| 68–72 | `/panel` | `panel` | `paneles` (`<RouterView />` sin hijos) | **sin `meta`** | L278: `rolLower === 'turista'` → `'/'` |
| 73–77 | `/panel/dashboard` | `dashboard` | `dashboard` | **sin `meta`** | L278: `rolLower === 'turista'` → `'/'` |
| 78–82 | `/panel/gestion-paquetes` | `gestionpaqutes` | `paquetes` | **sin `meta`** | L284: `rolLower !== 'agencia'` → `'/'` |
| 83–87 | `/panel/recorridos` | `recorridos_agencia` | `recorridos-agencia.vue` | **sin `meta`** | L284: `rolLower !== 'agencia'` → `'/'` |
| 88–92 | `/panel/mi-recorrido` | `mi_recorrido` | `mi-recorrido.vue` | **sin `meta`** | L288: `rolLower !== 'turista'` → `'/'` |
| 93–97 | `/estandar-paquetes` | `estandar_paquetes` | `estandar-paquetes.vue` | — | `publicPaths` (L243) |
| 98–103 | `/panel/productos` | `productos` | `productos` | `{ requiresAuth: true, roles: ['proveedor'] }` | L292 redundante |
| 104–107 | `/catalogo` | — | `redirect: '/catalogo/tours'` | — | `publicPaths` (L242) |
| 108–112 | `/catalogo/tours` | `catalogo_tours` | `catalogo` | — | `startsWith('/catalogo/')` (L247) |
| 113–117 | `/catalogo/productos` | `catalogo_productos` | `catalogo` | — | `startsWith('/catalogo/')` (L247) |
| 118–122 | `/catalogo/tour/:id` | `detalle_tour` | `DetallePaquete` | — | `startsWith('/catalogo/')` (L247) |
| 123–127 | `/catalogo/producto/:id` | `detalle_producto` | `DetalleProducto` | — | `startsWith('/catalogo/')` (L247) |
| 128–133 | `/mis-favoritos` | `mis_favoritos` | `MisFavoritos` | `{ requiresAuth: true }` (sin `roles`) | — |
| 134–139 | `/carrito` | `carrito` | `Carrito` | `{ requiresAuth: true, roles: ['turista', 'agencia'] }` | — |
| 140–145 | `/checkout/viajeros` | `checkout_viajeros` | `CheckoutViajeros` | `{ requiresAuth: true, roles: ['turista', 'agencia'] }` | — |
| 146–151 | `/pago` | `pago` | `Pago` | `{ requiresAuth: true, roles: ['turista', 'agencia'] }` | — |
| 152–157 | `/perfil` | `perfil_empresa` | `perfil-empresa.vue` | `{ requiresAuth: true, roles: ['agencia', 'proveedor'] }` | — |
| 158–162 | `/perfil/:id` | `perfil_publico` | `perfil-publico.vue` | — | `to.name === 'perfil_publico'` (L247) |
| 163–168 | `/mi-perfil` | `mi_perfil` | `perfil-turista.vue` | `{ requiresAuth: true, roles: ['turista'] }` | — |
| 169–174 | `/panel/reservas` | `mis_reservas` | `MisReservas` | `{ requiresAuth: true, roles: ['turista'] }` | — |
| 175–180 | `/panel/gestion-reservas` | `gestion_reservas` | `GestionReservasView` | `{ requiresAuth: true, roles: ['agencia', 'proveedor'] }` | L296 redundante |
| 181–186 | `/panel/experiencias` | `experiencias_dashboard` | `ExperienciasDashboard` | `{ requiresAuth: true, roles: ['agencia'] }` | — |
| 187–192 | `/feedback-experiencia/:id` | `feedback_experiencia` | `FeedbackExperiencia` | `{ requiresAuth: true, roles: ['turista'] }` | — |
| 193–198 | `/panel/mis-experiencias` | `mis_experiencias` | `MisExperiencias` | `{ requiresAuth: true, roles: ['turista'] }` | — |
| 199–204 | `/panel/compras` | `mis_compras_agencia` | `MisProductosTurista` | `{ requiresAuth: true }` (**falta `roles`**) | — |
| 205–210 | `/panel/mis-productos` | `mis_productos_turista` | `MisProductosTurista` | `{ requiresAuth: true }` (**falta `roles`**) | — |
| 211–216 | `/panel/gestion-ventas` | `gestion_ventas` | `VentasProveedor` | `{ requiresAuth: true, roles: ['proveedor'] }` | — |
| 217–222 | `/panel/liquidacion` | `liquidacion` | `Liquidacion` | `{ requiresAuth: true, roles: ['agencia', 'proveedor'] }` | — |
| *(ausente)* | `/:pathMatch(.*)*` | — | — | — | No existe ruta 404 catch-all |

### 1.2 Enlaces internos rotos o huérfanos verificados en `frontend_project/src/`

Escaneo completo (`grep -rnE "(router-link|RouterLink|router\.push|router\.replace|\$router\.|href=|window\.location|to=['\":])" frontend_project/src/` y rutas en objetos JS):

1. **`frontend_project/src/components/header.vue:245-249`**:
   ```html
   <router-link to="/configuraciones" @click="menuAbierto = false"
     class="flex items-center gap-3 px-4 py-2.5 text-sm text-slate-300 hover:text-white hover:bg-white/8 transition-colors">
     ...
     Configuraciones
   </router-link>
   ```
   No existe ruta `/configuraciones`. Justo encima (`header.vue:237-243`) ya existe `Mi Perfil` con `:to="rol === 'turista' ? '/mi-perfil' : '/perfil'"`. Además `perfil-turista.vue:59` titula su vista `"Configuración de cuenta"` y `perfil-empresa.vue:67-166` agrupa `"Info Básica"` e `"Info Avanzada"`.
2. **`frontend_project/src/views/home.vue:499`**:
   ```html
   <router-link to="/auth/register" class="px-10 py-5 bg-white/10 ...">
   ```
   No existe `/auth/register`; la ruta real es `/auth/signup` (`router/index.js:34`).
3. **`frontend_project/src/views/feedback-experiencia.vue:79`**:
   ```html
   <router-link to="/mis-reservas" class="inline-flex items-center gap-2 ...">
   ```
   No existe `/mis-reservas`; la ruta real es `/panel/reservas` (`router/index.js:170`).
4. **`frontend_project/src/components/perfil/VentasProveedor.vue:83`**:
   ```js
   const NAV_ITEMS = [
     { label: 'Dashboard',     to: '/panel/dashboard',        icon: 'grid'  },
     { label: 'Ver Ventas',    to: '/panel/gestion-reservas', icon: 'chart' },
     { label: 'Mis Productos', to: '/panel/productos',        icon: 'box'   },
     { label: 'Mi Perfil',     to: '/panel/perfil-empresa',   icon: 'user'  }
   ]
   ```
   No existe `/panel/perfil-empresa`; la ruta real es `/perfil` (`router/index.js:153`).
5. **`frontend_project/src/router/index.js:68-72` + `frontend_project/src/components/paneles.vue:6-8`**:
   `paneles.vue` solo contiene `<RouterView />` y la ruta `/panel` en `router/index.js:69-72` no define `children` ni `redirect`, por lo que navegar a `/panel` renderiza pantalla en blanco.
6. Todos los demás enlaces internos revisados (`config/navigation.js:3-26`, `components/dashboard.vue:67,78,94,110,529-555`, `components/footer.vue:36-50,83-84`, `views/pago.vue:574-578,899-901`, `views/mis-reservas.vue:213,219,433,504`, `views/mi-recorrido.vue:331`, `views/MisExperiencias.vue:123,187`, `views/experiencias-dashboard.vue:121`, `views/liquidacion.vue:408`, `views/paquetes.vue:122,132,137`, `views/productos.vue:153`, `views/recorridos-agencia.vue:387`, `views/perfil-publico.vue:78`, `views/signup.vue:331,364,372,569,571,585`, `views/login.vue:109,158,194`, `views/verificar-email.vue:94,117`, `views/recuperar-password.vue:41,53,95`, `views/restablecer-password.vue:68,83,92,102`, `views/carrito.vue:149,152,224,526,623`, `views/checkout-viajeros.vue:46,77,131,170,481,562,564`, `views/favoritos.vue:48,50,184,270`, `views/detalle-paquete.vue:239,433,598,790,820`, `views/detalle-producto.vue:57,240,429`) apuntan a rutas existentes.

### 1.3 Observaciones sobre Layout 404, Roles y `?redirect=`

- **`frontend_project/src/App.vue:8-20`**:
  - Línea 9: `const esRutaAutenticacion = computed(() => route.path.startsWith('/auth/'));`
  - Línea 14 y 19: `<Header v-if="!esRutaAutenticacion">` y `<Footer v-if="!esRutaAutenticacion" />`
  - Línea 16–18: `<main class="flex-grow"><RouterView /></main>`
- **`frontend_project/src/router/index.js:231-301`**:
  - Línea 247: `const isPublic = publicPaths.includes(to.path) || to.path.startsWith('/catalogo/') || to.name === 'perfil_publico'`
  - Línea 250–255: si `!token || !rol` y `!isPublic`, ejecuta `return next('/')` sin enviar `?redirect=`.
  - Línea 258–260: si autenticado visita `/auth/login` o `/auth/signup`, ejecuta `return next('/')`.
  - Línea 267–272: evalúa `to.meta.roles` insensible a mayúsculas.
- **Permisos y contratos de `/panel/compras` y `/panel/mis-productos`**:
  - `autenticacion/views.py:2493-2494`: `MisProductosTuristaView` usa `permission_classes = [IsComprador]` (`turista` y `agencia`; excluye `proveedor`).
  - `frontend_project/src/config/navigation.js:8,13`: `turista` enlaza `/panel/mis-productos`; `agencia` enlaza `/panel/compras`.
  - `frontend_project/src/views/pago.vue:577`: `const irAProductos = () => navegarDesdeModal(rolUsuario === 'agencia' ? '/panel/compras' : '/panel/mis-productos');`
  - `frontend_project/src/views/mis-productos.vue:236`: muestra título `'Mis Compras'` para agencia/proveedor y `'Mis Productos'` para turista.
- **Post-login en `frontend_project/src/views/login.vue:88`** y **sesión expirada en `frontend_project/src/api/axios.js:43`**:
  - `login.vue:88`: ejecuta `window.location.assign('/')`. Usa recarga completa porque `header.vue:14-16` lee `localStorage.getItem('rol')` y `localStorage.getItem('token')` una sola vez en setup (sin estado reactivo compartido).
  - `login.vue` actualmente no importa `useRoute`.
  - `axios.js:43`: `window.location.href = '/auth/login';` cuando falla el refresh token.
  - `detalle-paquete.vue:239` y `detalle-producto.vue:57` tienen `const route = useRoute()` ya definido (L20 y L7) y ejecutan `router.push('/auth/login');`.

---

## 2. Logic Chain

1. **Enlaces rotos**:
   - A partir de §1.2.1–§1.2.5, los 4 enlaces reportados y `/panel` fallarían al hacer clic o caerían en la nueva vista 404 una vez registrada.
   - En `header.vue:245-249`, `Mi Perfil` (`header.vue:237-243`) ya lleva a `/mi-perfil` o `/perfil`; redirigir `Configuraciones` al mismo destino duplicaría el enlace en el mismo dropdown, por lo que eliminar el ítem muerto (o apuntarlo explícitamente si se desea mantener el ítem visual) es preferible antes que crear una ruta `/configuraciones` ficticia.
   - En `home.vue:499`, `feedback-experiencia.vue:79` y `VentasProveedor.vue:83`, basta corregir los `to` a `/auth/signup`, `/panel/reservas` y `/perfil`.
   - En `router/index.js:68-72`, cambiar `/panel` a `{ path: '/panel', redirect: '/panel/dashboard' }` (y retirar el import sin uso `paneles` en línea 4) evita la pantalla vacía de `paneles.vue:7`.

2. **Ruta 404 catch-all y compatibilidad con `App.vue`**:
   - Si no se añade `to.name === 'not_found'` a `isPublic` en `router/index.js:247`, cualquier visitante anónimo que abra `/ruta-inexistente` sería interceptado por `if (!isPublic)` en línea 251 y enviado a `/auth/login` en lugar de ver la página 404.
   - Si no se ajusta `App.vue:9`, una ruta inválida bajo el prefijo `/auth/*` (p. ej. `/auth/invalido`) cumpliría `route.path.startsWith('/auth/')`, ocultando `<Header>` y `<Footer>` mientras renderiza `NotFound.vue`. Excluir `route.name !== 'not_found'` en `App.vue:9` garantiza header y footer consistentes en todo 404.
   - En `NotFound.vue`, dado que `App.vue:16` ya envuelve `<RouterView />` en `<main class="flex-grow">`, el componente debe usar `<section>` como raíz (sin `<main>` anidado) y estilo oscuro `bg-[#0a1a0f]` coherente con `terminos.vue`/`home.vue`.

3. **`meta.roles` en `/panel/*`**:
   - Dado que `navigation.js:8,13` y `pago.vue:577` separan `/panel/compras` para `agencia` y `/panel/mis-productos` para `turista`, y `MisProductosTuristaView` (`autenticacion/views.py:2494`) usa `IsComprador` (excluyendo `proveedor`), asignar `roles: ['agencia']` a `/panel/compras` y `roles: ['turista']` a `/panel/mis-productos` impide el acceso de `proveedor` y mantiene cada rol en su ruta correspondiente.
   - Mover los checks de rol ad-hoc de `router/index.js:278-298` a `meta: { requiresAuth: true, roles: [...] }` en `/panel/dashboard`, `/panel/gestion-paquetes`, `/panel/recorridos` y `/panel/mi-recorrido` unifica toda la autorización de rutas en el bloque `to.meta.roles` (L267-272).

4. **`?redirect=` y prevención de Open Redirects**:
   - En `router/index.js:250-255`, redirigir a `{ path: '/auth/login', query: { redirect: to.fullPath } }` cuando `!isPublic && (!token || !rol)` (y después de permitir `to.name === 'not_found'`) preserva la ruta destino y sus parámetros.
   - En `login.vue:88`, mantener `window.location.assign(destino)` es necesario para que `header.vue` re-lea `token` y `rol` de `localStorage`. Para evitar *open redirects* (`https://evil.com`, `//evil.com`, `/\evil.com`, `javascript:...`, arrays `?redirect=/a&redirect=...`, caracteres de control, bucles `/auth/*`), se requiere un helper `obtenerRedirectSeguro(rawRedirect, fallback = '/')` que valide: tipo string, sin `\`, sin caracteres de control, inicia con `/` y no `//`, `new URL(trimmed, window.location.origin).origin === window.location.origin`, `pathname` no empieza con `//` ni `/auth/`.
   - Adicionalmente, pasar `query: { redirect: route.fullPath }` en `detalle-paquete.vue:239`, `detalle-producto.vue:57` y `?redirect=...` en `axios.js:43` completa la experiencia end-to-end.

---

## 3. Caveats

- **Sin runtime JS/Vite en el host**: Como se documentó en `INFORME_DIAGNOSTICO.md`, `node`/`npm` no están instalados en este entorno sandbox, por lo que `npm run build` deberá ser verificado por `worker_m6b` / `M7` en un entorno con Node.js.
- **`/mis-favoritos` (`router/index.js:129-133`)**: Actualmente tiene `meta: { requiresAuth: true }` sin `roles`. El backend `FavoritoView` (`autenticacion/views.py:1080`) usa `IsAuthenticated` (permite cualquier rol), mientras que `header.vue:161`, `detalle-paquete.vue:221` y `detalle-producto.vue:39` solo habilitan favoritos para `turista` y `agencia`. Se deja como mejora opcional agregar `roles: ['turista', 'agencia']` a `/mis-favoritos` para alinearlo con el header.
- **`header.vue:245-249` (`Configuraciones`)**: Se proponen dos opciones equivalentes (eliminar el ítem redundante o apuntar `:to="rol === 'turista' ? '/mi-perfil' : '/perfil'"`); no se recomienda crear una ruta `/configuraciones` vacía.
- **`HelloWorld.vue` / `TheWelcome.vue`**: Contienen `href` externos de plantilla Vite, pero no están importados ni enrutados en la aplicación (fuera de alcance / P3).

---

## 4. Conclusion — Plan Exacto para `worker_m6b`

### Paso 1: Corregir enlaces internos rotos
1. **`frontend_project/src/components/header.vue:245-249`**:
   - **Recomendado**: Eliminar el `<router-link to="/configuraciones" ...>` (L245–249), ya que `Mi Perfil` en L237–243 ya dirige a `/mi-perfil` (turista) o `/perfil` (agencia/proveedor).
   - *(Alternativa si se desea conservar el ítem en el menú)*: Reemplazar `to="/configuraciones"` en L245 por `:to="rol === 'turista' ? '/mi-perfil' : '/perfil'"`.
2. **`frontend_project/src/views/home.vue:499`**:
   - Cambiar `to="/auth/register"` → `to="/auth/signup"`.
3. **`frontend_project/src/views/feedback-experiencia.vue:79`**:
   - Cambiar `to="/mis-reservas"` → `to="/panel/reservas"`.
4. **`frontend_project/src/components/perfil/VentasProveedor.vue:83`**:
   - Cambiar `to: '/panel/perfil-empresa'` → `to: '/perfil'`.

### Paso 2: Crear `frontend_project/src/views/NotFound.vue` y ajustar `App.vue`
1. **Crear `frontend_project/src/views/NotFound.vue`**:
   - Usar `<section class="min-h-[calc(100vh-140px)] bg-[#0a1a0f] text-white flex items-center justify-center px-6 py-20">` (sin `<main>` anidado, pues `App.vue:16` ya provee `<main>`).
   - Mostrar código `404`, título claro (`"Página no encontrada"`), descripción breve, botón `Volver atrás` (`router.back()` si `window.history.length > 1`, sino `router.push('/')`), `<router-link to="/">Volver al inicio</router-link>` y `<router-link to="/catalogo/tours">Explorar tours</router-link>` con clases accesibles (`min-h-11`, `focus-visible:ring-2`).
2. **`frontend_project/src/App.vue:9`**:
   - Cambiar:
     ```js
     const esRutaAutenticacion = computed(() => route.path.startsWith('/auth/'));
     ```
     por:
     ```js
     const esRutaAutenticacion = computed(() => route.path.startsWith('/auth/') && route.name !== 'not_found');
     ```
   - Esto asegura que una URL inválida como `/auth/register` o `/auth/cualquier-cosa` muestre `<Header />` y `<Footer />` junto a `NotFound.vue`.

### Paso 3: Crear helper `frontend_project/src/utils/safeRedirect.js`
Crear un módulo utilitario puro y reutilizable:
```js
export function obtenerRedirectSeguro(rawRedirect, fallback = '/') {
  const valor = Array.isArray(rawRedirect) ? rawRedirect[0] : rawRedirect
  if (typeof valor !== 'string') return fallback

  const trimmed = valor.trim()
  if (!trimmed) return fallback

  // Bloquear caracteres de control, backslashes y codificaciones evasivas de slash/backslash
  if (/[\x00-\x1f\x7f\\]/.test(trimmed) || /^\/(%2f|%5c)/i.test(trimmed)) {
    return fallback
  }

  // Solo rutas relativas que inicien con un único '/'
  if (!trimmed.startsWith('/') || trimmed.startsWith('//')) {
    return fallback
  }

  try {
    const parsed = new URL(trimmed, window.location.origin)
    if (parsed.origin !== window.location.origin) return fallback

    const destino = `${parsed.pathname}${parsed.search}${parsed.hash}`
    if (!destino.startsWith('/') || destino.startsWith('//')) return fallback
    if (destino.startsWith('/auth/')) return fallback

    return destino
  } catch {
    return fallback
  }
}
```

### Paso 4: Actualizar `frontend_project/src/router/index.js`
1. **Importaciones (línea 4 y nueva línea)**:
   - Eliminar `import paneles from '@/components/paneles.vue'` (L4) si `/panel` pasa a ser `redirect: '/panel/dashboard'`.
   - Importar `obtenerRedirectSeguro` desde `@/utils/safeRedirect` (o usar lazy import para `NotFound.vue`).
2. **Completar `meta` en rutas `/panel/*` y añadir ruta 404 al final de `routes` (líneas 68–223)**:
   - L68–72 (`/panel`): cambiar a `{ path: '/panel', redirect: '/panel/dashboard' }`.
   - L73–77 (`/panel/dashboard`): agregar `meta: { requiresAuth: true, roles: ['agencia', 'proveedor'] }`.
   - L78–82 (`/panel/gestion-paquetes`): agregar `meta: { requiresAuth: true, roles: ['agencia'] }`.
   - L83–87 (`/panel/recorridos`): agregar `meta: { requiresAuth: true, roles: ['agencia'] }`.
   - L88–92 (`/panel/mi-recorrido`): agregar `meta: { requiresAuth: true, roles: ['turista'] }`.
   - L128–133 (`/mis-favoritos`, opcional recomendado): agregar `roles: ['turista', 'agencia']`.
   - L199–204 (`/panel/compras`): cambiar `meta: { requiresAuth: true }` → `meta: { requiresAuth: true, roles: ['agencia'] }`.
   - L205–210 (`/panel/mis-productos`): cambiar `meta: { requiresAuth: true }` → `meta: { requiresAuth: true, roles: ['turista'] }`.
   - Al final de `routes` (después de L222): agregar:
     ```js
     {
       path: '/:pathMatch(.*)*',
       name: 'not_found',
       component: () => import('@/views/NotFound.vue'),
     },
     ```
3. **Actualizar `router.beforeEach` (líneas 231–301)**:
   - Permitir `to.name === 'not_found'` para usuarios autenticados y anónimos (agregar `|| to.name === 'not_found'` en `isPublic` en L247, o `if (to.name === 'not_found') return next()` al inicio del guard).
   - En L250–255 (usuario no autenticado en ruta protegida):
     ```js
     if (!token || !rol) {
       if (!isPublic) {
         return next({
           path: '/auth/login',
           query: { redirect: to.fullPath },
         })
       }
       return next()
     }
     ```
   - En L258–260 (usuario ya autenticado que visita `/auth/login` o `/auth/signup`):
     ```js
     if (['/auth/login', '/auth/signup'].includes(to.path)) {
       const destino = to.path === '/auth/login'
         ? obtenerRedirectSeguro(to.query.redirect, '/')
         : '/'
       return next(destino)
     }
     ```
   - En L263–273 (`meta.requiresAuth` + `meta.roles`): conservar validación `allowedRoles.includes(rol.toLowerCase())` redirigiendo a `'/'` cuando el rol no está autorizado.
   - Eliminar las comprobaciones manuales redundantes de L275–298 (`/panel`, `/panel/dashboard`, `/panel/gestion-paquetes`, `/panel/recorridos`, `/panel/mi-recorrido`, `/panel/productos`, `/panel/gestion-reservas`), pues todas quedan cubiertas por `to.meta.roles`.

### Paso 5: Preservar y validar `?redirect=` en `login.vue` y orígenes de redirección a login
1. **`frontend_project/src/views/login.vue`**:
   - Importar `useRoute` desde `'vue-router'` (L2) y `obtenerRedirectSeguro` desde `'@/utils/safeRedirect'`.
   - Instanciar `const route = useRoute()`.
   - En L88, reemplazar `window.location.assign('/')` por:
     ```js
     const destino = obtenerRedirectSeguro(route.query.redirect, '/')
     window.location.assign(destino)
     ```
2. **`frontend_project/src/views/detalle-paquete.vue:239` y `detalle-producto.vue:57`**:
   - Reemplazar `router.push('/auth/login');` por:
     ```js
     router.push({ path: '/auth/login', query: { redirect: route.fullPath } });
     ```
3. **`frontend_project/src/api/axios.js:43`**:
   - Reemplazar `window.location.href = '/auth/login';` por:
     ```js
     const rutaActual = `${window.location.pathname}${window.location.search}${window.location.hash}`;
     const redirectParam = rutaActual && !rutaActual.startsWith('/auth/')
       ? `?redirect=${encodeURIComponent(rutaActual)}`
       : '';
     window.location.href = `/auth/login${redirectParam}`;
     ```

---

## 5. Verification Method

1. **Verificación estática de enlaces rotos** (después de implementar):
   ```bash
   grep -rnE "(/configuraciones|/auth/register|/mis-reservas|/panel/perfil-empresa)" frontend_project/src/
   ```
   - Condición de éxito: salida vacía (`exit 1` de `grep`, 0 coincidencias).
2. **Verificación de `meta.roles`, ruta 404 y `App.vue`**:
   - Inspeccionar `frontend_project/src/router/index.js`: confirmar que toda ruta `/panel/*` define `meta: { requiresAuth: true, roles: [...] }`, existe `path: '/:pathMatch(.*)*', name: 'not_found'`, y `beforeEach` incluye `to.name === 'not_found'` como accesible sin sesión y redirige protegidas a `{ path: '/auth/login', query: { redirect: to.fullPath } }`.
   - Inspeccionar `frontend_project/src/App.vue:9`: confirmar `route.name !== 'not_found'`.
3. **Compilación de frontend** (en entorno con Node.js / CI):
   ```bash
   cd frontend_project && npm ci && npm run build
   ```
   - Condición de éxito: `exit 0` sin errores de resolución de imports (`NotFound.vue`, `safeRedirect.js`).
4. **Pruebas manuales / E2E sugeridas (Playwright / navegador)**:
   - Anónimo visita `/ruta-no-existe` y `/auth/no-existe` → renderiza `NotFound.vue` con `<Header>` y `<Footer>` (no redirige a `/auth/login`).
   - Anónimo visita `/carrito` → redirige a `/auth/login?redirect=%2Fcarrito`; tras login como `turista`, navega a `/carrito`.
   - Visita `/auth/login?redirect=https://evil.com`, `?redirect=//evil.com`, `?redirect=/\evil.com`, `?redirect=javascript:alert(1)` → tras login, redirige únicamente a `/`.
   - `proveedor` autenticado visita `/panel/compras` o `/panel/mis-productos` → redirigido a `/`.
   - `turista` autenticado visita `/panel/compras` o `/panel` → redirigido a `/`.
   - `agencia` autenticada visita `/panel/mis-productos` → redirigido a `/`.
   - `agencia` autenticada visita `/panel` → redirige a `/panel/dashboard`.
   - **Condición de invalidación**: si alguna ruta protegida queda sin `meta.requiresAuth`/`meta.roles`, si `beforeEach` captura `not_found` hacia `/auth/login`, o si `obtenerRedirectSeguro` acepta cualquier URL externa o protocol-relative.
