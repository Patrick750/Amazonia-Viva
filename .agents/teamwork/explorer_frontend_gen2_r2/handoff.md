# Handoff Report — `explorer_frontend_gen2_r2` (Hard Handoff)

> **Artefacto principal**: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_frontend_gen2_r2/frontend_flows_report.md`  
> **Bitácora de avance**: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_frontend_gen2_r2/progress.md`

---

## 1. Observation

Inspección estática completa (solo lectura) de `frontend_project/` y contraste de contratos contra `amazoniaviva/` y `autenticacion/`:

1. **Checkout, envíos y Wompi (`frontend_project/src/views/pago.vue`, `autenticacion/schemas.py`, `autenticacion/compras.py`, `amazoniaviva/settings.py`)**:
   - `pago.vue:293-359` solicita y valida formulario `envio` (`nombre`, `telefono`, `direccion`, `apto`, `ciudad`) cuando hay productos físicos (`requiereEnvio`), pero `finalizarProcesoDePago()` (`pago.vue:164-175`) envía únicamente `{ clave_operacion, novedades_turistas, items }` a `POST api/venta/procesar/`.
   - Confirmado en `CompraSerializer` (`autenticacion/schemas.py:12-16`) y `procesar_compra()` (`autenticacion/compras.py:36-98`) que el backend no recibe ni guarda dirección de envío en `Venta`.
   - `procesar_compra()` (`compras.py:110-111`) borra los `Items` del carrito en DB al crear el pedido (incluso `Pendiente`), y `pago.vue:183-188` limpia `itemsCarrito` y `sessionStorage` inmediatamente tras crear el pedido.
   - Al consultar estado tras retorno Wompi, `pago.vue:59-77, 597-624` abre `mostrarModalExito` incluso cuando `estado_pago === 'Fallido'`, mostrando `"Pedido registrado"` con ícono verde; `errorPago` (`línea 364`) queda detrás del modal `z-[100]`, y los botones de cancelar/consultar no tienen estado `loading`.
   - `amazoniaviva/settings.py:43-47` fija por defecto `CHECKOUT_MODE='disabled'` (HTTP `503` en `views.py:1599`) y `ALLOW_WITHDRAWALS=False` (HTTP `503` en `vistas_liquidacion.py:290`).

2. **Dashboard KPIs y datos ficticios (`frontend_project/src/components/dashboard.vue`, `autenticacion/views.py`)**:
   - `dashboard.vue:51-182` define `roleConfigs` con cifras demo (`"$45.680.000"`, `"156"`, `"$28.340.000"`, `"234"`, etc.). En `fetchDashboardStats()` (`193-236`), el `catch` (`203-204`) solo hace `console.error`, la coincidencia depende de `rk.title === kpi.title` (`221`), y `userRole` no normaliza mayúsculas cayendo en `roleConfigs['proveedor']` (`216`).
   - `DashboardKPIsView` (`autenticacion/views.py:1035-1040`) devuelve `403` para roles fuera de `agencia`/`proveedor`.

3. **Autenticación, carrito aislado y retiros (`login.vue`, `signup.vue`, `useCarrito.js`, `liquidacion.vue`)**:
   - `login.vue` no tiene recuperación de contraseña ni `amazoniaviva/urls.py` / `autenticacion/urls.py` tienen endpoint de *password reset* (`confirmar-password/` en `urls.py:65` solo valida contraseña en sesión; `verificaremail/` en `views.py:86` solo consulta unicidad).
   - `signup.vue` no solicita aceptación de Términos/Política de Privacidad ni verifica email por token.
   - Ni `login.vue:27-35` ni `signup.vue:174-182` guardan `email` en `localStorage`, provocando que `useCarrito.js:12` (`localStorage.getItem('email')`) use siempre `carrito_amazonia_invitado`.
   - `liquidacion.vue:119-122, 748` parsea `input type="number"` con `String(retiroMonto.value).replace(/\./g, '').replace(',', '.')`, enviando `1000050` cuando el usuario digita `10000.50` hacia `SolicitarRetiroSerializer` (`vistas_liquidacion.py:267`).

4. **Consistencia legal/comercial y enlaces (`footer.vue`, `detalle-paquete.vue`, `carrito.vue`, `mis-reservas.vue`)**:
   - `footer.vue:17-82` tiene `Términos y Condiciones` y `Política de Privacidad` en `href="#"`, `RNT No. 12345` placeholder, redes/destinos/info en `href="#"` y WhatsApp 24/7 sin número ni enlace.
   - `detalle-paquete.vue:696` y `carrito.vue:572` prometen cancelación gratuita/flexible 24h antes, contradiciendo la escala de penalidades de `pago.vue:535-548` y `mis-reservas.vue:570-575`.

5. **Contratos API, router, HTTP y vistas clave**:
   - `router/index.js:25-198` carece de ruta 404 catch-all (`/:pathMatch(.*)*`), redirige no autenticados a `'/'` (`216`) y deja sin `meta.roles` a `/panel/compras` y `/panel/mis-productos` (`175-185`).
   - Enlaces rotos a rutas inexistentes: `/configuraciones` (`header.vue:245`), `/auth/register` (`home.vue:499`), `/mis-reservas` (`feedback-experiencia.vue:79`), `/panel/perfil-empresa` (`VentasProveedor.vue:83`).
   - `VistaPerfilPublico.vue:62-63` llama `res.data.map(...)` sobre `api/catalogo/tours/?agencia_id=...`, pero `CatalogoTours.get()` (`autenticacion/views.py:696-702`) retorna `{ count, page, page_size, total_pages, results }`.
   - `axios.js:4-5, 14-44` no fija `timeout`, limpia solo 3 claves de `localStorage` en fallo de refresh, y carece de cola/mutex frente a `ROTATE_REFRESH_TOKENS=True` + `BLACKLIST_AFTER_ROTATION=True` (`amazoniaviva/settings.py:169-172`).
   - `useCatalogo.js:135` referencia `itemsCarrito.value.find(...)` sin destructurar `itemsCarrito` de `useCarrito()`.
   - `useCarrito.js:75-89` omite `stock` aunque `CarritoItemDetailSerializer` (`autenticacion/serializers.py:765-775`) sí lo envía (`item.stock === undefined` en `carrito.vue`).
   - `catalogo.vue:130-172` filtra/ordena en memoria solo la página de 20 ítems devuelta por `api/catalogo/tours/?page=p`.
   - `mis-productos.vue:159` llama `POST /api/experiencias/${orderId}/feedback/`, cuyo backend (`DetalleFeedbackView`, `vistas_experiencias.py:144`) exige `IsTurista` mientras `agencia` sí puede comprar productos (`IsComprador`).
   - `InformacionAvanzada.vue:12, 202` dice `Verificador RUES / RNT (Simulación)` (respaldado por fixture mock `datos_gobierno.json` en `views.py:1537`) y calcula expiración a 30 días.
   - `Dockerfile:6` usa `npm install` con `"vite": "beta"` (`package.json:25`), sin `ARG VITE_API_URL`, y `nginx.conf` carece de cabeceras de seguridad, `gzip` y `no-cache` para `index.html`/`sw.js`.
   - Barrido transversal: `v-html` solo usa SVGs constantes del cliente (no hay XSS ahí; sí hay `:href` sin validar esquema en `VistaPerfilPublico.vue:162, 169`), 21 `alert()`/`confirm()`, CDNs externos (`unpkg.com`, `transparenttextures.com`, `via.placeholder.com`), código muerto de plantilla Vite (`HelloWorld.vue`, `TheWelcome.vue`, `WelcomeItem.vue`, `icons/*`) y un subsistema PWA/GPS offline (`useInstalarPwa.js`, `composables/recorridos/*`) bien implementado.

---

## 2. Logic Chain

1. **Por qué es bloqueante en compras reales**: Si un cliente compra un producto físico en `pago.vue`, la UI valida obligatoriamente su dirección de envío (`293-359`), pero ni el payload del frontend (`164-175`) ni `CompraSerializer`/`procesar_compra` (`schemas.py:12-16`, `compras.py:36-98`) la transmiten o guardan; por tanto la orden queda pagada sin dirección de entrega. Simultáneamente, si el pago Wompi falla o se abandona, `compras.py:110-111` + `pago.vue:183-188` ya vaciaron el carrito y `pago.vue:59-77, 597-624` presenta un modal verde de `"Pedido registrado"` ante `estado_pago === 'Fallido'`.
2. **Por qué afecta finanzas e integridad de datos**: En `liquidacion.vue:120`, el parseo pensado para separador de miles en un `<input type="number">` elimina el punto decimal estándar de JavaScript/HTML5 y multiplica retiros decimales por 100 antes de validarlos en `SolicitarRetiroSerializer`. En `dashboard.vue:51-182, 203-235`, cualquier error de red o fallo de matching muestra cifras monetarias ficticias a empresas reales.
3. **Por qué rompe navegación, sesión y confianza**: Sin ruta 404 en `router/index.js`, los 4 enlaces internos rotos (`header.vue`, `home.vue`, `feedback-experiencia.vue`, `VentasProveedor.vue`) dejan pantallas en blanco; sin `email` guardado en login/signup, usuarios en el mismo dispositivo comparten carrito local; sin recuperación de contraseña ni T&C/Privacidad válidos (solo `href="#"` y `RNT No. 12345`), los usuarios quedan bloqueados ante olvido de clave y expuestos a contradicciones legales en cancelaciones.
4. **Por qué falla el perfil público y refresco JWT**: El contraste directo con backend demuestra incompatibilidad de esquema (`CatalogoTours` paginado vs `.map()` en `VistaPerfilPublico.vue`), permiso `IsTurista` vs `IsComprador` en calificación de productos (`mis-productos.vue` vs `DetalleFeedbackView`), omisión de `stock` en `useCarrito.js`, y colisión concurrente contra `BLACKLIST_AFTER_ROTATION=True` en `axios.js`.

---

## 3. Caveats

- **Sin ejecución de build/runtime ni pruebas en navegador**: Conforme al diagnóstico previo (`challenger_checks_gen2`) y las restricciones del entorno, `node`/`npm` no están instalados localmente; por ello no se ejecutó `npm run build`, pruebas unitarias frontend ni flujos E2E en navegador/Wompi Sandbox. Todos los hallazgos están verificados mediante lectura directa del código fuente frontend y backend.
- **Configuración de entorno en despliegue**: Valores reales de `VITE_API_URL`, `CHECKOUT_MODE`, `PAYMENT_PROVIDER` y `ALLOW_WITHDRAWALS` dependen de los secretos/variables de entorno inyectados en el servidor de producción (en código y `.env.example` los defaults de checkout y retiros están deshabilitados).

---

## 4. Conclusion

**Dictamen: NO APTO para lanzamiento público con clientes reales (NO-GO).**

Antes de abrir el sitio al público es indispensable resolver al menos los **bloqueadores críticos y fallos altos de flujo**:
1. Implementar persistencia real de dirección de envío en backend (`CompraSerializer`/`Venta`) y enviarla desde `pago.vue` (o restringir venta de productos hasta implementarlo).
2. Corregir el ciclo Wompi en `pago.vue` y `compras.py`: no vaciar carrito hasta confirmación real o permitir reintento/recuperación, mostrar estado diferenciando `Pendiente`/`Fallido`/`Pagado` (nunca modal verde para `Fallido`), mostrar errores sobre el modal y bloquear doble clic.
3. Eliminar los KPIs mock de `dashboard.vue` (mostrar estados vacíos/error explícitos) y normalizar roles.
4. Corregir `retiroMonto` en `liquidacion.vue:120` para no eliminar el punto decimal en `input type="number"`.
5. Publicar páginas reales de Términos y Condiciones y Política de Privacidad, unificar la política de cancelación entre ficha/carrito/checkout/reservas, sustituir `RNT No. 12345`, agregar aceptación legal en `signup.vue` y construir flujo completo (backend + frontend) de recuperación de contraseña.
6. Corregir enlaces rotos + agregar ruta 404 en `router/index.js`, guardar `email` en `localStorage` al autenticar, corregir `res.data.results` en `VistaPerfilPublico.vue`, destructurar `itemsCarrito` en `useCatalogo.js:135`, preservar `stock` en `useCarrito.js`, añadir mutex de `refresh_token` + `timeout` en `axios.js`, y endurecer `Dockerfile`/`nginx.conf` (`npm ci`, `ARG VITE_API_URL`, cabeceras de seguridad y `no-cache` en `index.html`/`sw.js`).

El detalle línea por línea, con severidades y evidencia exacta de los 5 lotes, se encuentra en:
`/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_frontend_gen2_r2/frontend_flows_report.md`

---

## 5. Verification Method

1. **Inspección de entregables generados**:
   - Revisar `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_frontend_gen2_r2/frontend_flows_report.md` (Resumen Ejecutivo + Lotes 1–5).
   - Revisar `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_frontend_gen2_r2/progress.md`.
2. **Comprobación estática reproducible desde la raíz del repo**:
   - Enlaces rotos y `href="#"`: `grep -rnE "to=\"/(configuraciones|auth/register|mis-reservas|panel/perfil-empresa)\"|href=\"#\"" frontend_project/src/`
   - KPIs demo y parseo decimal: revisar `frontend_project/src/components/dashboard.vue:51-182` y `frontend_project/src/views/liquidacion.vue:119-122`.
   - Contrato de checkout y envío: comparar `frontend_project/src/views/pago.vue:164-192` con `autenticacion/schemas.py:12-16` y `autenticacion/compras.py:35-112`.
   - Perfil público paginado y `itemsCarrito`: comparar `frontend_project/src/components/perfil/VistaPerfilPublico.vue:62-63` con `autenticacion/views.py:696-702`, e inspeccionar `frontend_project/src/composables/useCatalogo.js:18-20, 135`.
3. **Condición de invalidación**:
   - Cualquier commit posterior que modifique `frontend_project/` o los serializers/views de `autenticacion/` invalida los puntos específicos modificados y requiere revalidar con `cd frontend_project && npm ci && npm run build` (en CI con Node) más pruebas manuales/E2E de checkout Wompi Sandbox, rotación JWT y retiros.
