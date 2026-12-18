# Informe Diagnóstico de Frontend y Flujos de Usuario — Amazonia Viva (`frontend_project/`)

> **Alcance**: Inspección estática integral de solo lectura para evaluar preparación de lanzamiento público con clientes reales.  
> **Metodología**: Revisión por lotes con persistencia incremental, contrastando código fuente, configuración PWA/Nginx/Vite, UX/UI, manejo de estado/errores/seguridad y contratos API contra `autenticacion/`.  
> **Severidades**: `BLOQUEADOR CRÍTICO` | `ALTO` | `MEDIO` | `BAJO` | `OK`.

---

## Resumen Ejecutivo

### Veredicto de Lanzamiento Público: **NO APTO (NO-GO)** hasta resolver los bloqueadores críticos

El frontend (`frontend_project/`) cuenta con una base funcional amplia (catálogo turístico y de tienda, checkout Wompi, gestión de reservas/ventas, liquidación/billetera y un subsistema PWA/GPS offline de recorridos bien diseñado), **pero presenta fallos críticos en flujo de compra, consistencia de contratos API, datos ficticios visibles y cumplimiento legal/operativo que impiden un lanzamiento seguro con clientes reales**.

### Resumen por Severidad (por Lotes 1–5)

| Lote | Bloqueador Crítico | Alto | Medio | Bajo | OK |
|---|---:|---:|---:|---:|---:|
| 1. Config, Build, Docker/Nginx y PWA | 0 | 3 | 2 | 1 | 1 |
| 2. Router, Auth, HTTP y Layout | 2 | 4 | 1 | 0 | 1 |
| 3. Flujos de Cliente y Compra | 3 | 5 | 2 | 1 | 1 |
| 4. Auth, Agencia, Proveedor, Guía y Perfiles | 2 | 5 | 3 | 0 | 1 |
| 5. Contratos API, Seguridad Transversal y Offline/GPS | 3 | 5 | 2 | 1 | 1 |

*(Nota: algunos hallazgos de Lote 5 confirman en backend la causa raíz de fallos detectados en Lotes 2–4).*

### Top Bloqueadores Críticos para Salida a Producción

1. **Dirección de envío capturada pero descartada (`pago.vue` ↔ `CompraSerializer`/`compras.py`)**: Para productos físicos se exige formulario de envío al comprador, pero `POST api/venta/procesar/` ni recibe ni persiste dirección de envío. Los proveedores no reciben destino de despacho.
2. **Flujo de pago Wompi y destrucción prematura del carrito (`pago.vue` + `compras.py`)**: El carrito se borra en BD y cliente apenas se genera el pedido `Pendiente`; al retornar de Wompi con `estado_pago === 'Fallido'`, el modal muestra `"Pedido registrado"` con ícono verde de éxito y oculta errores detrás del overlay `z-[100]`. Además, `CHECKOUT_MODE='disabled'` y `ALLOW_WITHDRAWALS=False` por defecto en `settings.py` bloquean compras y retiros si no se configuran explícitamente.
3. **KPIs financieros ficticios visibles en el dashboard (`dashboard.vue` vs `DashboardKPIsView`)**: Cifras hardcodeadas (`"$45.680.000"`, `"$28.340.000"`, etc.) permanecen en pantalla ante errores silenciosos de red, roles no mapeados o desajuste de títulos.
4. **Inconsistencia legal/comercial y enlaces legales muertos (`footer.vue`, `detalle-paquete.vue`, `carrito.vue`, `pago.vue`, `mis-reservas.vue`, `signup.vue`)**:
   - `Términos y Condiciones` y `Política de Privacidad` apuntan a `href="#"` y figura `RNT No. 12345` placeholder.
   - `signup.vue` no solicita aceptación de términos ni política de tratamiento de datos (Ley 1581) ni verifica correo.
   - Ficha/carrito prometen `"Cancelación gratuita (24h)"`, mientras pago/reservas aplican penalidades del 20%/60%/100%.
5. **Aislamiento de carrito por usuario roto y ausencia de recuperación de contraseña (`login.vue`, `signup.vue`, `useCarrito.js`, `autenticacion/urls.py`)**: Ningún flujo guarda `email` en `localStorage`, haciendo que todos los usuarios compartan `carrito_amazonia_invitado`. Tampoco existe endpoint ni pantalla de recuperación de contraseña.
6. **Corrupción 100x en retiros con punto decimal (`liquidacion.vue:120` → `SolicitarRetiroView`)**: `.replace(/\./g, '')` sobre `input type="number"` convierte `10000.50` en `1000050` antes de enviarlo al servidor.

### Fallos Altos Prioritarios Adicionales
- **Enlaces internos rotos + sin página 404**: `/configuraciones` (`header.vue:245`), `/auth/register` (`home.vue:499`), `/mis-reservas` (`feedback-experiencia.vue:79`), `/panel/perfil-empresa` (`VentasProveedor.vue:83`).
- **Perfil público de agencias roto (`VistaPerfilPublico.vue:62-63` ↔ `CatalogoTours`)**: `res.data.map(...)` falla con `TypeError` porque `api/catalogo/tours/` retorna paginación `{ results }`.
- **Race condition en `refresh_token` (`axios.js` ↔ `SIMPLE_JWT`)**: Rotación + blacklist activa cada 15 min expulsa al usuario ante peticiones 401 concurrentes.
- **Carrito & Catálogo**: `ReferenceError` silencioso por `itemsCarrito` en `useCatalogo.js:135`; `item.stock` omitido en `useCarrito.js:75-89`; filtrado en cliente sobre una sola página de 20 tours; `DetalleFeedbackView` con `IsTurista` rechaza con `403` a agencias que compran productos.
- **Build/Nginx/Docker**: `"vite": "beta"` + `npm install` sin `ARG VITE_API_URL` en `Dockerfile`, y `nginx.conf` sin headers de seguridad ni `no-cache` para `index.html`/`sw.js`.

---

## Lote 1: Configuración, Build, Docker/Nginx y PWA

### Inventario revisado
- `frontend_project/package.json`, `frontend_project/package-lock.json`
- `frontend_project/vite.config.js`
- `frontend_project/index.html`
- `frontend_project/Dockerfile`
- `frontend_project/nginx.conf`
- `frontend_project/public/sw.js`
- `frontend_project/public/manifest.webmanifest`
- `.env.example`, `docker-compose.yml`, `.github/workflows/deploy.yml`

### Hallazgos

| Severidad | Archivo y línea | Hallazgo y Evidencia |
|---|---|---|
| **ALTO** | `frontend_project/package.json:25`, `frontend_project/Dockerfile:6` | **Dependencia `vite: "beta"` + `npm install` en Docker**: `package.json:25` especifica `"vite": "beta"`. Aunque `package-lock.json:3530` resuelve actualmente a `7.3.1`, `Dockerfile:6` ejecuta `RUN npm install` en vez de `RUN npm ci`, lo que en builds de contenedor puede actualizar paquetes o instalar una versión beta distinta de la validada en CI (`.github/workflows/deploy.yml:106` sí usa `npm ci`). |
| **ALTO** | `frontend_project/src/api/axios.js:3`, `frontend_project/Dockerfile:8-9`, `.env.example` | **URL de API acoplada en build sin `ARG` ni documentación**: `axios.js:3` usa `import.meta.env.VITE_API_URL \|\| 'https://api.adsoproject.dev/'`. No existe `.env.example` en `frontend_project/` ni variable `VITE_API_URL` en `.env.example` raíz, y `Dockerfile` no declara `ARG VITE_API_URL` / `ENV VITE_API_URL` antes de `RUN npm run build`. Cualquier build en Docker queda rígidamente apuntando a `https://api.adsoproject.dev/`. |
| **ALTO** | `frontend_project/nginx.conf:1-23` | **Nginx sin cabeceras de seguridad ni política de caché para SPA/PWA**: `nginx.conf` carece de `Content-Security-Policy`, `X-Frame-Options`, `X-Content-Type-Options`, `Referrer-Policy` y `gzip`. Críticamente, no desactiva caché (`Cache-Control: no-cache`) para `/index.html` ni `/sw.js`, lo que en PWA puede dejar a usuarios reales atrapados en versiones obsoletas del Service Worker o con referencias a hashes de `/assets/` ya eliminados tras un deploy. |
| **MEDIO** | `frontend_project/public/sw.js:5,16-18,64-73` | **Riesgos en Service Worker**: (1) En `install` (`sw.js:16-18`), `(await cache.match('/')).text()` asume que `cache.addAll(['/', ...])` siempre entrega respuesta válida y parsea scripts con regex `/(?:src\|href)="(\/assets\/[^"]+)"/g`; si falla, `install` aborta silenciosamente por el `waitUntil` rechazado. (2) `VERSION = 'v1'` (`sw.js:5`) requiere incremento manual en cada release o los usuarios offline recibirán assets cacheados inconsistentes. |
| **MEDIO** | `frontend_project/vite.config.js:13` | **`vueDevTools()` registrado sin condición de entorno**: `plugins: [vue(), vueDevTools(), tailwindcss()]` no está condicionado a `mode === 'development'`. Aunque el plugin suele no emitir en build de producción, debe restringirse explícitamente. |
| **BAJO** | `frontend_project/index.html:2` | **Atributo `lang` vacío**: `<html lang="">` cuando `manifest.webmanifest:5` define `"lang": "es"`. Afecta accesibilidad (lectores de pantalla), traducción automática del navegador y SEO. |
| **OK** | `frontend_project/public/manifest.webmanifest:1-20` | Manifiesto PWA bien estructurado (`start_url`, `scope`, `display: standalone`, iconos `any` y `maskable`, `lang: es`). |

---

## Lote 2: Router, Auth, Cliente HTTP y Layout Principal

### Inventario revisado
- `frontend_project/src/main.js`
- `frontend_project/src/App.vue`
- `frontend_project/src/router/index.js`
- `frontend_project/src/api/axios.js`
- `frontend_project/src/config/mapa.js`, `frontend_project/src/config/navigation.js`
- `frontend_project/src/components/header.vue`, `frontend_project/src/components/footer.vue`
- `frontend_project/src/components/dashboard.vue`, `frontend_project/src/components/paneles.vue`
- `frontend_project/src/components/notificacion.vue`, `frontend_project/src/components/instalar-app.vue`

### Hallazgos

| Severidad | Archivo y línea | Hallazgo y Evidencia |
|---|---|---|
| **BLOQUEADOR CRÍTICO** | `frontend_project/src/components/dashboard.vue:51-182, 203-204, 215-235` | **KPIs financieros hardcodeados de demostración visibles en producción**: `roleConfigs` define cifras ficticias (`"$45.680.000"`, `"156"`, `"4.8 ★"`, `"$28.340.000"`, `"234"`, etc.). Si `GET api/dashboard/stats/` falla (`catch` en línea 203 solo hace `console.error` sin estado de error en UI) o si un título retornado por el backend no coincide literalmente con `rk.title === kpi.title` (línea 221), **el dashboard muestra ingresos y métricas falsas** a agencias y proveedores reales. Además, línea 216 cae en fallback `roleConfigs['proveedor']` ante cualquier rol no mapeado o con capitalización distinta (`userRole` no aplica `.toLowerCase()`). |
| **BLOQUEADOR CRÍTICO** | `frontend_project/src/components/footer.vue:17-82` | **Textos legales muertos (`href="#"`) y registro RNT placeholder en sitio público**: En `footer.vue:77-78`, `Términos y Condiciones` y `Política de Privacidad` apuntan a `href="#"`. En línea 81 figura `RNT No. 12345` (número ficticio placeholder). Además, todos los enlaces de redes sociales (`17, 21, 25`), destinos (`36-39`), información (`47-50`) son `href="#"` muertos y `WhatsApp Emergencias 24/7` (línea 60) no es clicable ni muestra número. |
| **ALTO** | `frontend_project/src/router/index.js:25-198` | **Ausencia total de ruta 404 / catch-all (`/:pathMatch(.*)*`)**: Cualquier URL inválida renderiza el header y footer con `<RouterView />` completamente vacío (página en blanco). |
| **ALTO** | `frontend_project/src/components/header.vue:245` | **Enlace roto `/configuraciones` en el menú de usuario**: El dropdown del perfil enlaza a `<router-link to="/configuraciones">Configuraciones</router-link>`, ruta que **no existe** en `src/router/index.js`. Al hacer clic, cualquier usuario autenticado aterriza en pantalla en blanco. |
| **ALTO** | `frontend_project/src/api/axios.js:4-5, 25-29, 42-43` | **Problemas en cliente HTTP y manejo de sesión**: (1) No configura `timeout` en `clienteAxios`/`tokenClient`, dejando peticiones colgadas indefinidamente en redes amazónicas inestables. (2) Al fallar refresh (`línea 42-43`), solo elimina `['token', 'refresh_token', 'rol']` (dejando en `localStorage` `nombre`, `nombre_agencia`, `foto_url`, `usuario_id`, etc.) y ejecuta `window.location.href = '/auth/login'` perdiendo estado SPA. (3) En línea 27, guarda `localStorage.setItem('refresh_token', data.refresh)` sin verificar que `data.refresh` exista (si no hay rotación, guardaría `"undefined"`). |
| **ALTO** | `frontend_project/src/router/index.js:44-67, 175-185, 206-265` | **Debilidades en router guard y control de roles**: (1) Cuando un no autenticado accede a ruta protegida, `beforeEach` redirige a `'/'` (`línea 216`) en vez de `/auth/login?redirect=...`, rompiendo enlaces directos o retornos tras expiración de sesión. (2) Las rutas `/panel/compras` y `/panel/mis-productos` (líneas 175-185) no definen `meta.roles`, permitiendo acceso a proveedores. (3) `/panel` y `/panel/dashboard` solo bloquean `turista` (línea 243), sin verificar lista explícita de roles permitidos. (4) Los datos de `header.vue` (`rolRaw`, `token`, líneas 14-16) no son reactivos si se cambia de sesión sin recarga total de página. |
| **MEDIO** | `frontend_project/src/components/dashboard.vue:423, 444, 449, 99, 118` | (1) Selector de años hardcodeado `[2024, 2025, 2026]` (obsoleto desde 2027). (2) Uso de `v-html` en iconos SVG (`444, 449`, actualmente datos locales pero patrón riesgoso). (3) KPIs de proveedor (`99, 118`) enlazan a `/panel/gestion-reservas` mientras la navegación del proveedor usa `/panel/gestion-ventas`. (4) Animación `requestAnimationFrame` continua (`líneas 27-42`) siguiendo el cursor en todo el dashboard. |
| **OK** | `frontend_project/src/components/notificacion.vue`, `frontend_project/src/components/instalar-app.vue` | Buen soporte de accesibilidad (`role="status"/"alert"`, `aria-modal`, foco en modal, tecla `Escape`, `Teleport to="body"`). |

---

## Lote 3: Flujos de Cliente (Catálogo, Carrito, Checkout, Pago y Post-compra)

### Inventario revisado
- `frontend_project/src/views/home.vue`, `catalogo.vue`, `detalle-paquete.vue`, `detalle-producto.vue`, `estandar-paquetes.vue`
- `frontend_project/src/components/catalogo/tarjeta-tour.vue`, `tarjeta-producto.vue`
- `frontend_project/src/composables/useCatalogo.js`, `useCarrito.js`, `useUserStats.js`, `useNotificacion.js`
- `frontend_project/src/views/favoritos.vue`, `carrito.vue`, `checkout-viajeros.vue`, `pago.vue`
- `frontend_project/src/views/mis-reservas.vue`, `mis-productos.vue`, `MisExperiencias.vue`, `feedback-experiencia.vue`

### Hallazgos

| Severidad | Archivo y línea | Hallazgo y Evidencia |
|---|---|---|
| **BLOQUEADOR CRÍTICO** | `frontend_project/src/views/pago.vue:164-175, 293-359` | **Dirección de envío recopilada pero descartada en el payload de pago**: Cuando el carrito incluye productos físicos (`requiereEnvio === true`), `pago.vue:293-359` exige y valida `envio` (`nombre`, `telefono`, `direccion`, `apto`, `ciudad`), pero `finalizarProcesoDePago()` (`pago.vue:164-175`) solo envía `{ clave_operacion, novedades_turistas, items }` a `POST api/venta/procesar/`, **omitiendo por completo los datos de envío** (además se verificará el contrato en Lote 5). |
| **BLOQUEADOR CRÍTICO** | `frontend_project/src/views/pago.vue:59-86, 175-192, 597-624` | **Flujo de retorno/estado Wompi defectuoso y borrado prematuro del carrito**: (1) `finalizarProcesoDePago()` (`183-188`) elimina los ítems del carrito local y borra `sessionStorage` inmediatamente al crear el pedido, incluso cuando `estado_pago === 'Pendiente'` (Wompi aún no pagado) y sin esperar confirmación; si el usuario abandona o falla el pago en Wompi, pierde su carrito. (2) Al volver de Wompi a `/pago?venta_id=...`, `consultarPedido()` (`59-77`) abre `mostrarModalExito` incluso si `estado_pago === 'Fallido'`, mostrando el título **"Pedido registrado"** con un **ícono verde de check exitoso** (`604-611`). (3) `errorPago` se renderiza en línea `364` detrás del modal `z-[100]`; si `cancelarPedidoPendiente()` (`78-85`) falla, el usuario no ve el error. (4) Los botones `Cancelar pedido pendiente` y `Consultar estado del pago` (`617-618`) no tienen estado de carga ni prevención de doble clic. |
| **BLOQUEADOR CRÍTICO** | `frontend_project/src/views/detalle-paquete.vue:696`, `carrito.vue:572`, `pago.vue:535-548`, `mis-reservas.vue:570-575` | **Contradicción legal/comercial en políticas de cancelación**: `detalle-paquete.vue:696` promete `"Cancelación gratuita (24h)"` y `carrito.vue:572` promete `"Cancelación flexible hasta 24h antes"`, mientras que el modal de términos en `pago.vue:535-548` y `mis-reservas.vue:570-575` aplica penalidades (`29-15 días: 80%`, `14-7 días: 40%`, `<3 días: sin reembolso`, dejando incluso un hueco documental entre días 3 y 6). |
| **ALTO** | `frontend_project/src/views/home.vue:499`, `feedback-experiencia.vue:79` | **Enlaces internos rotos a rutas inexistentes**: `home.vue:499` enlaza a `<router-link to="/auth/register">` (la ruta real es `/auth/signup`) y `feedback-experiencia.vue:79` enlaza a `<router-link to="/mis-reservas">` (la ruta real es `/panel/reservas`). Al no existir ruta 404, ambos conducen a pantalla en blanco. |
| **ALTO** | `frontend_project/src/composables/useCatalogo.js:18-20, 135` | **`ReferenceError` silencioso al sincronizar carrito con backend**: `useCatalogo.js:135` intenta ejecutar `itemsCarrito.value.find(...)` para guardar `itemLocal.db_id`, pero `itemsCarrito` **no fue destructurado** de `useCarrito()` en la línea 20. El `.then()` siempre lanza `ReferenceError`, cae al `.catch()` (`línea 139`) y nunca asocia el `db_id` del servidor, impidiendo eliminar/editar en backend ítems recién añadidos sin recargar. |
| **ALTO** | `frontend_project/src/composables/useCarrito.js:75-89`, `useCatalogo.js:114-124`, `carrito.vue:342,357-358,452,464-466` | **Validación de stock rota en carrito (`item.stock` es `undefined`)**: Ni `cargarDesdeBackend()` ni `agregarAlCarrito()` guardan la propiedad `stock` en los ítems del carrito. `carrito.vue` evalúa `item.cantidad >= item.stock` (`undefined`), permitiendo incrementar cantidades arbitrariamente sin tope en UI y mostrando `"máx: undefined"` si se activara la alerta. |
| **ALTO** | `frontend_project/src/views/catalogo.vue:46-53, 130-172, 212`, `useCatalogo.js:22-23` | **Paginación vs. filtrado en cliente roto**: `useCatalogo.js:29` solicita `api/catalogo/tours/?page=p`, pero `catalogo.vue:130-172` filtra y ordena en memoria únicamente los ítems de la página actual. Si hay >20 tours, buscar o filtrar en página 1 oculta los resultados de páginas siguientes; además `totalTours`/`totalPaginasTours` en `useCatalogo.js:22-23` no son singletons. |
| **ALTO** | `frontend_project/src/views/pago.vue:46, 410-416` | **Crash potencial por `JSON.parse` sin `try/catch` y estado vacío ambiguo**: `pago.vue:46` parsea `sessionStorage.getItem('checkout_envio')` sin `try/catch`. Además, si se accede a `/pago?venta_id=...` tras recargar o sin ítems en carrito, líneas `410-416` muestran `"Cargando carrito... O no hay items"`. |
| **MEDIO** | `frontend_project/src/views/home.vue:94-99, 489`, `detalle-paquete.vue:14-16, 333, 738` | (1) `home.vue:94-99, 489` muestra métricas estáticas hardcodeadas (`120+ experiencias`, `4,800+ viajeros`, `38 comunidades`, `98% recomendación`). (2) `detalle-paquete.vue:333` usa `via.placeholder.com` como fallback de imagen y `14-16` carga pines Leaflet desde `unpkg.com` (falla offline o si CDN cae). (3) Typo visible al usuario en `detalle-paquete.vue:738` (`"Nesesitas inciar sesion como turista"`) y `pago.vue:621` (`"Volver al Incio"`). |
| **MEDIO** | `frontend_project/src/views/mis-reservas.vue:502, 199`, `MisExperiencias.vue:18-27, 47-49, 84`, `feedback-experiencia.vue:16-44`, `mis-productos.vue:91,99,128,153,159,170` | (1) `mis-reservas.vue:502` muestra `'Sin reservas canceladas'` cuando la pestaña vacía es `'Realizado'`. (2) `MisExperiencias.vue` y `feedback-experiencia.vue` silencian errores de carga/calificación (`console.error` sin mensaje en UI) y `feedback-experiencia.vue` carece de spinner de carga. (3) Uso de `alert()`/`confirm()` nativos en `mis-reservas.vue:199`, `MisExperiencias.vue:84` y `mis-productos.vue:91,99,128,153,170`. (4) `mis-productos.vue:159` envía `id_detalle` de un producto a `POST /api/experiencias/${id}/feedback/` (a validar compatibilidad en Lote 5). |
| **BAJO** | `frontend_project/src/views/carrito.vue:193-214, 468`, `home.vue:514`, `catalogo.vue:656`, `mis-productos.vue:625` | (1) `carrito.vue:193-214` envuelve un `<button>` dentro de `<label>` (semántica HTML inválida). (2) `carrito.vue:468` tiene el comentario `<!-- Total item -->` vacío sin mostrar el subtotal de cada producto. (3) `@import url('https://fonts.googleapis.com/...')` dentro de `<style scoped>`. |
| **OK** | `frontend_project/src/views/estandar-paquetes.vue`, `checkout-viajeros.vue`, `favoritos.vue` | `estandar-paquetes.vue` maneja bien carga/error/accesibilidad; `checkout-viajeros.vue` valida viajeros con persistencia en `sessionStorage` y prevención de avance incompleto; `favoritos.vue` maneja estados de carga, vacío, error y doble clic al eliminar. |

---

## Lote 4: Flujos Auth, Agencia, Proveedor, Guía y Perfiles

### Inventario revisado
- `frontend_project/src/views/login.vue`, `signup.vue`, `src/components/auth/AuthLayout.vue`
- `frontend_project/src/views/experiencias-dashboard.vue`, `liquidacion.vue`, `gestion-reservas-view.vue`
- `frontend_project/src/views/paquetes.vue`, `productos.vue`, `mi-recorrido.vue`, `recorridos-agencia.vue`
- `frontend_project/src/views/perfil-empresa.vue`, `perfil-publico.vue`, `perfil-turista.vue`
- `frontend_project/src/components/perfil/*` (`GestionReservas.vue`, `VentasProveedor.vue`, `InformacionAvanzada.vue`, `MiCatalogo.vue`, `MenuLateralPerfil.vue`, `VistaPerfilPublico.vue`, `ControlesImagen.vue`, `VisorImagen.vue`)
- `frontend_project/src/components/gestion-catalogo/*`, `frontend_project/src/components/gestion-productos/*`
- `frontend_project/src/composables/gestion-tours/*`, `useImagenPerfil.js`, `recorridos/useGrupo.js`

### Hallazgos

| Severidad | Archivo y línea | Hallazgo y Evidencia |
|---|---|---|
| **BLOQUEADOR CRÍTICO** | `frontend_project/src/views/login.vue`, `signup.vue` | **Brechas críticas de autenticación para clientes reales**: (1) **`login.vue`** no ofrece flujo de recuperación de contraseña ("¿Olvidaste tu contraseña?"), aunque `axios.js:17` menciona `confirmar-password`. (2) **`signup.vue`** no solicita aceptación de Términos y Condiciones / Política de Privacidad (tratamiento de datos personales / Ley 1581) ni realiza verificación de correo electrónico. (3) Ni `login.vue:27-35` ni `signup.vue:174-182` guardan `email` ni `foto_url` en `localStorage`; como `useCarrito.js:12` usa `localStorage.getItem('email')` para aislar carritos por cuenta, **todos los usuarios autenticados comparten la clave `carrito_amazonia_invitado`** en el mismo navegador. |
| **BLOQUEADOR CRÍTICO** | `frontend_project/src/views/liquidacion.vue:119-122, 748` | **Corrupción de monto al solicitar retiro con punto decimal**: El input `retiroMonto` (`línea 748`) es `type="number"`, pero `montoParsed` (`línea 120`) ejecuta `String(retiroMonto.value).replace(/\./g, '').replace(',', '.')`. Si un usuario ingresa `10000.50`, el `.replace(/\./g, '')` elimina el punto decimal y envía **`1000050`** (100x el monto ingresado). |
| **ALTO** | `frontend_project/src/components/perfil/VentasProveedor.vue:83` | **Enlace roto en menú lateral del proveedor**: `NAV_ITEMS` enlaza `"Mi Perfil"` a `to: '/panel/perfil-empresa'`, ruta inexistente en `src/router/index.js` (la ruta real es `/perfil`). Al hacer clic, el proveedor cae en pantalla en blanco. |
| **ALTO** | `frontend_project/src/components/perfil/VistaPerfilPublico.vue:61-67, 162, 169, 176, 186, 242` | **Múltiples fallos en perfil público**: (1) `línea 62-63` llama `api/catalogo/tours/?agencia_id=...` y ejecuta `res.data.map(...)` directamente; si la API devuelve paginación `{ results: [...] }` (como en `useCatalogo.js:30`), lanza `TypeError` y muestra `"Catálogo vacío"` (a confirmar en Lote 5). (2) Botón `Contactar` (`línea 186`) y botón de filtros (`línea 242`) no tienen ningún `@click`/manejador. (3) Enlaces de Facebook/Instagram (`líneas 162, 169`) se inyectan directo en `:href` sin validar esquema `https://` (`javascript:` XSS potencial). |
| **ALTO** | `frontend_project/src/components/perfil/InformacionAvanzada.vue:12, 196-203`, `perfil-empresa.vue:34`, `perfil-turista.vue:29` | **Verificación legal simulada / badges engañosos**: `InformacionAvanzada.vue:12` muestra explícitamente `"Verificador RUES / RNT (Simulación)"` en producción y calcula vencimiento de RNT a 30 días (`2592000000 ms`, `línea 202`) pese a etiquetarlo como renovación anual (`línea 114`). Por su parte, `perfil-empresa.vue:34` muestra `"Perfil verificado"` y `perfil-turista.vue:29` muestra `"Viajero Verificado"` de forma estática sin validar estado real. |
| **ALTO** | `frontend_project/src/views/experiencias-dashboard.vue:20-31, 56-108, 295`, `GestionReservas.vue:147-151, 686-700` | **Silenciamiento de errores y controles ocultos en táctil/teclado**: (1) `experiencias-dashboard.vue` nunca muestra `isLoading` ni errores de carga o subida (`catch` en líneas `27` y `97` solo usan `console.error`), y en escritorio los botones `Ver Detalles` / `Subir fotos` están en `opacity-0 group-hover:opacity-100` (`línea 295`). (2) `GestionReservas.vue` no renderiza `loading` ni `error` (`línea 696`) en el template, y sus estados vacíos (`147-151, 349`) usan texto/fondo claro sobre fondo oscuro `#050a09`. |
| **ALTO** | `frontend_project/src/views/productos.vue:14-31, 42, 52-59`, `paquetes.vue:109-112` | (1) `productos.vue:14-31` hardcodea `categoriasLista` (con categorías duplicadas como IDs `1`/`16` y `2`/`10`) en lugar de consultar `api/categorias-productos/` como sí hace `gestion-productos/formulario.vue:46`. (2) `productos.vue:42` hace `p.sku.toLowerCase()` sin null-check y silencia errores de carga (`línea 57`). (3) `paquetes.vue:110-112` no maneja errores ni estado de carga al pedir `paquetes()`. |
| **MEDIO** | `frontend_project/src/views/liquidacion.vue:182, 413, 565, 785-802` | (1) Paginación `v-for="p in Math.min(paginacion.total_pages, 5)"` (`línea 565`) impide acceder directamente a páginas >5. (2) No valida que `banco`, `cuenta`, `titular` o `numero` estén completos antes de enviar `solicitar-retiro/`. (3) Dropdown de exportación desktop solo por `:hover` CSS (`línea 413`), inaccesible por teclado. (4) Error al exportar (`línea 182`) solo hace `console.error`. |
| **MEDIO** | `frontend_project/src/views/perfil-empresa.vue:395`, `signup.vue:279`, `GestionReservas.vue:286, 367-491` | (1) `perfil-empresa.vue:395` asigna `errorMsg`, pero no lo renderiza en el `<template>`. (2) `signup.vue:279` permite fecha de nacimiento futura (`<input type="date">` sin `max`). (3) `GestionReservas.vue` muestra cadenas técnicas en inglés (`SECURE_REG`, `TOTAL_REFUND`, `REVERSED_FUNDS`, `CONFIRMAR_RECHAZO`). (4) Uso de `alert()`/`confirm()` nativos en `GestionReservas.vue` y `VentasProveedor.vue`. |
| **MEDIO** | `frontend_project/src/components/gestion-catalogo/carga-masiva.vue:133`, `gestion-productos/carga-masiva.vue:133`, `gestion-productos/formulario.vue:86, 232`, `gestion-catalogo/formulario.vue:14-16` | (1) Carga de textura externa desde `transparenttextures.com` y pines Leaflet desde `unpkg.com`. (2) `gestion-productos/formulario.vue:86, 119` asume que `producto.caracteristicas` es siempre array de `{ clave, valor }`. |
| **OK** | `frontend_project/src/views/mi-recorrido.vue`, `recorridos-agencia.vue`, `ControlesImagen.vue`, `VisorImagen.vue`, `MiCatalogo.vue`, `useImagenPerfil.js`, `useGrupo.js` | Excelente manejo de accesibilidad, estados offline/GPS, prevención de XSS con `textContent`, confirmaciones seguras y limpieza de recursos/listeners. |

---
## Lote 5: Validación Cruzada de Contratos API, Seguridad Transversal y Módulos PWA/GPS

### Inventario revisado
- `amazoniaviva/urls.py`, `amazoniaviva/settings.py`
- `autenticacion/urls.py`, `autenticacion/views.py`, `autenticacion/serializers.py`, `autenticacion/serializers_productos.py`
- `autenticacion/schemas.py`, `autenticacion/compras.py`, `autenticacion/operaciones_pedidos.py`
- `autenticacion/vistas_pagos.py`, `autenticacion/vistas_liquidacion.py`, `autenticacion/vistas_experiencias.py`, `autenticacion/views_productos.py`
- `frontend_project/src/composables/useInstalarPwa.js`
- `frontend_project/src/composables/recorridos/` (`almacenLocal.js`, `almacenOffline.js`, `diagnosticoUbicacion.js`, `mosaicos.js`, `sincronizacion.js`, `useGrabacion.js`, `useMiUbicacion.js`)
- Barrido global (`grep`) de llamadas `axios`/`clienteAxios`, `v-html`, `alert()`/`confirm()`, URLs externas/hardcodeadas y código muerto en `frontend_project/src/`.

### Hallazgos

| Severidad | Archivo y línea | Hallazgo y Evidencia |
|---|---|---|
| **BLOQUEADOR CRÍTICO** | `frontend_project/src/views/pago.vue:164-175, 293-359` vs `autenticacion/schemas.py:12-16`, `autenticacion/compras.py:35-112` | **Contrato de envío inexistente entre frontend y backend**: Confirmado en `CompraSerializer` (`schemas.py:12-16`) y `procesar_compra()` (`compras.py:36-98`) que el backend **solo acepta `{ clave_operacion, items, novedades_turistas }`** y no almacena dirección de envío en `Venta`. La dirección, ciudad y teléfono que `pago.vue:293-359` exige al cliente al comprar productos físicos se descartan completamente y el proveedor nunca recibe a dónde despachar. |
| **BLOQUEADOR CRÍTICO** | `frontend_project/src/views/pago.vue:183-188` vs `autenticacion/compras.py:109-111` | **Destrucción prematura del carrito en ambos lados antes de pagar en Wompi**: `procesar_compra()` (`compras.py:110-111`) elimina los `Items` del carrito en base de datos en el instante en que se crea la `Venta` (incluso con `estado_pago='Pendiente'`), y `pago.vue:183-188` borra el carrito local. Si el pago en Wompi falla o el cliente lo cancela, no recupera su carrito. |
| **BLOQUEADOR CRÍTICO** | `amazoniaviva/settings.py:43-47`, `autenticacion/views.py:1599`, `autenticacion/vistas_liquidacion.py:290` | **Flags de entorno críticos desactivados por defecto**: `CHECKOUT_MODE` por defecto es `'disabled'` (HTTP `503` en `POST api/venta/procesar/`) y `ALLOW_WITHDRAWALS` es `False` (HTTP `503` en `POST api/liquidacion/solicitar-retiro/`). Si el entorno productivo no fija explícitamente `CHECKOUT_MODE=pending`, `PAYMENT_PROVIDER=wompi` y `ALLOW_WITHDRAWALS=true`, pagos y retiros quedan bloqueados. Asimismo, `SolicitarRetiroSerializer` (`vistas_liquidacion.py:267`) espera `Decimal`, por lo que el bug de `liquidacion.vue:120` (que quita el `.` decimal en `10000.50` -> `1000050`) envía montos 100x mayores al servidor. |
| **ALTO** | `frontend_project/src/components/perfil/VistaPerfilPublico.vue:62-63` vs `autenticacion/views.py:696-702` | **Desajuste fatal de contrato en perfil público de agencias**: Confirmado que `CatalogoTours.get()` (`views.py:696-702`) retorna un objeto paginado `{ count, page, page_size, total_pages, results }`, mientras `CatalogoProductos.get()` (`views.py:847`) retorna un array plano. `VistaPerfilPublico.vue:62-63` ejecuta `res.data.map(...)` directamente sobre la respuesta de `api/catalogo/tours/?agencia_id=...`, lanzando `TypeError: res.data.map is not a function` y dejando vacío el catálogo de toda agencia vista desde `/perfil/:id`. |
| **ALTO** | `frontend_project/src/api/axios.js:14-44` vs `amazoniaviva/settings.py:168-176` | **Condición de carrera en refresh token con rotación y blacklist activas**: `settings.py:169-172` configura `ACCESS_TOKEN_LIFETIME = 15 min`, `ROTATE_REFRESH_TOKENS = True` y `BLACKLIST_AFTER_ROTATION = True`. En `axios.js:14-44` no existe mutex/cola para refrescos concurrentes: cuando vencen los 15 minutos y dos peticiones paralelas reciben `401` (por ejemplo al navegar al panel), ambas disparan `POST api/token/refresh/` con el mismo token; la primera lo rota/invalida y la segunda falla en blacklist, disparando `localStorage.removeItem(...)` y expulsando al usuario a `/auth/login`. |
| **ALTO** | `frontend_project/src/views/login.vue` vs `amazoniaviva/urls.py`, `autenticacion/urls.py` | **Sin endpoint ni UI de recuperación de contraseña / verificación de email**: Confirmado en `amazoniaviva/urls.py` y `autenticacion/urls.py` que no existe endpoint de *forgot/reset password* (`confirmar-password/` en `urls.py:65` solo valida la contraseña actual en sesión) ni flujo de verificación de correo por token (`verificaremail/` en `views.py:86` solo consulta existencia en BD). |
| **ALTO** | `frontend_project/src/composables/useCarrito.js:75-89` vs `autenticacion/serializers.py:765-775` | **Descarte del campo `stock` proveniente del backend**: Confirmado que `CarritoItemDetailSerializer` (`serializers.py:765-775`) sí envía `stock` en `GET api/carrito/` (aunque para tours retorna `capacidad` total en vez de cupos de la fecha), pero `useCarrito.js:75-89` lo omite en el `.map()`, dejando `item.stock === undefined` en `carrito.vue`. |
| **ALTO** | `frontend_project/src/views/mis-productos.vue:159` vs `autenticacion/vistas_experiencias.py:142-183` | **Permiso incompatible para agencias que califican productos**: `DetalleFeedbackView` (`vistas_experiencias.py:144`) exige `permission_classes = [IsTurista]`, mientras `MisProductosTuristaView` (`views.py:2150`) y `ProcesarPagoView` permiten compras de productos por `agencia` (`IsComprador`). Si una agencia compra insumos/productos e intenta calificarlos desde `mis-productos.vue:159`, recibe `403 Forbidden`. |
| **MEDIO** | `frontend_project/src/components/perfil/InformacionAvanzada.vue` vs `autenticacion/views.py:1516-1568` | Confirmado que `POST api/verificar-credenciales/` en backend es un mock explícito que hace `time.sleep(2)` y consulta `autenticacion/fixtures/datos_gobierno.json` (no existe integración real con RUES/RNT). |
| **MEDIO** | Barrido global `frontend_project/src/` | (1) **`v-html`** (5 usos: `dashboard.vue:444,449`, `MenuLateralPerfil.vue:61`, `VentasProveedor.vue:413`, `perfil-empresa.vue:124`): todos renderizan SVG constantes del cliente (sin riesgo XSS actual, pero patrón mejorable). (2) **`alert()`/`confirm()`** (21 ocurrencias): UX bloqueante nativa en paneles y post-compra. (3) **CDNs externos en runtime**: `unpkg.com`, `transparenttextures.com`, `via.placeholder.com` y `fonts.googleapis.com` degradan experiencia offline/campo. (4) **Limpio de URLs locales**: no hay `localhost`, `127.0.0.1` ni endpoints `http://` hardcodeados en `src/` (solo namespaces SVG). |
| **BAJO** | `frontend_project/src/components/` (`HelloWorld.vue`, `TheWelcome.vue`, `WelcomeItem.vue`, `icons/Icon*.vue`) | Código muerto de la plantilla inicial de Vite sin ninguna referencia activa desde vistas o router. |
| **OK** | `useInstalarPwa.js`, `composables/recorridos/*`, mapa general de URLs API | El subsistema offline/GPS de recorridos está sólidamente implementado (IndexedDB transaccional, sincronización idempotente con `id_cliente` UUID por lotes de 200 puntos, filtro GPS `>50m`, WakeLock, zona horaria `America/Bogota` alineada al backend y descarga limitada de mosaicos hasta 150 tiles). Las rutas `api/*` usadas por el frontend coinciden con `autenticacion/urls.py`. |

---
