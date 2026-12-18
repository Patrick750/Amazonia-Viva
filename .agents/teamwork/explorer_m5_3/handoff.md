# Handoff Report — `explorer_m5_3` (`P0-10`: Legal Pages, Corporate/RNT Config & Unified Cancellation Policy)

- **Branch / Base**: `docs/mej-005-pagos`
- **Protected Branch (`DO NOT TOUCH`)**: `main`
- **Milestone**: `M5_auth_legal_mocks`
- **Type**: Hard Handoff (Read-only investigation complete; zero repository files modified)
- **Summary**: Investigated all corporate metadata (`RNT No. 12345`, contact info, PDFs), legal pages/links/signup consent (`Ley 1581 de 2012`), and cancellation logic/copy across backend and frontend, and produced a complete, non-breaking remediation specification for `M5_auth_legal_mocks`.

---

## 1. Observation

### 1.1 Fake / Hardcoded Corporate Data
- `frontend_project/src/components/footer.vue:81`: Hardcodes `© 2026 Amazonia Viva. RNT No. 12345. Todos los derechos reservados.`
- `frontend_project/src/components/footer.vue:60`: Hardcodes `WhatsApp Emergencias 24/7` with no phone number or link.
- `frontend_project/src/components/footer.vue:64`: Hardcodes `info@amazoniaviva.com` (whereas `.env.example:4-6` uses `api.adsoproject.dev` / `amazoniaviva.adsoproject.dev`, and `amazoniaviva/settings.py:32` sets `DEFAULT_FROM_EMAIL = f"Amazonia Viva <{EMAIL_HOST_USER}>"`).
- `frontend_project/src/components/footer.vue:68`: Hardcodes `Leticia, Amazonas - Colombia`.
- `frontend_project/src/components/footer.vue:17,21,25,36-39,47-50`: Social links (`Instagram`, `Facebook`, `YouTube`), destinations, and info links use `href="#"`.
- `autenticacion/vistas_liquidacion.py:106,154,584`: Uses `"Amazonia Viva"` and dynamic `nombre_empresa`; does **not** hardcode `RNT No. 12345`, fake NIT, or fake email.
- `autenticacion/vistas_reportes.py:432,522,524`: Uses `"AMAZONIA VIVA"` and dynamic `tour_name` / `fecha`; does **not** hardcode `RNT No. 12345`, fake NIT, or fake email.
- `amazoniaviva/settings.py`: Lacks any `CORPORATE_*` legal configuration variables; `.env.example` lacks `CORPORATE_*` and `VITE_CORPORATE_*`.
- `frontend_project/Dockerfile:6-9`: Runs `npm run build` without passing `VITE_*` build arguments (runtime-only `.env` updates on VPS cannot update baked Vite env vars without rebuilding the frontend image).
- `autenticacion/fixtures/datos_gobierno.json:3`: Contains `"RNT": ["45678", "12345", "99999"]` (mock fixture used by `VerificarCredenciales`; covered by sibling `explorer_m5_2`).

### 1.2 Legal Pages, Router, Footer & Signup Consent (`Ley 1581 de 2012`)
- `frontend_project/src/components/footer.vue:77-78`: Both `<a href="#">Términos y Condiciones</a>` and `<a href="#">Política de Privacidad</a>` are dead `#` anchors.
- `frontend_project/src/router/index.js:27-198`: No `/terminos` or `/privacidad` routes exist.
- `frontend_project/src/router/index.js:210-211`: `publicPaths = ['/', '/auth/login', '/auth/signup', '/catalogo', '/estandar-paquetes']`. Any route not listed here (and not matching `/catalogo/` or `perfil_publico`) redirects unauthenticated users to `'/'` (`router/index.js:214-217`).
- `frontend_project/src/App.vue:9,14,19`: `<Header>` and `<Footer>` render on all routes except `['/auth/login', '/auth/signup'].includes(route.path)`.
- `frontend_project/src/views/signup.vue:18-32,113-166,413-416`: No `acepta_terminos` checkbox or validation exists; submits directly to `POST api/signup/${rol}/`.
- `autenticacion/views.py:44-83` (`RegistroAgencia`, `RegistroProveedor`, `RegistroTurista`) and `autenticacion/serializers.py:59-105` (`AgenciaSerializer`, `ProveedorSerializers`, `TuristaSerializers`): Do not accept or persist T&C/Privacy acceptance (`acepta_terminos` / timestamp).
- `autenticacion/tests.py:135-145` (`test_password_validation_and_hidden_password`): The **only** test in `autenticacion/tests.py` calling `/api/signup/*`; sends `POST /api/signup/turista/` **without** `acepta_terminos` and asserts `status_code == 201`.

### 1.3 Cancellation Rules & Copy (Backend vs. Frontend)
- **Backend — Pending orders**: `autenticacion/vistas_pagos.py:64-75` (`CancelarPedidoPendienteView`) + `autenticacion/compras.py:200-218` (`liberar_pedido`) allow buyer cancellation while `estado_pago in ('Pendiente', 'Fallido')` (pending orders expire in 30 min per `compras.py:183`), restoring `Productos.stock`, deleting `ReservaFecha`, setting `venta.estado='Cancelado'`, `venta.estado_pago='Fallido'`.
- **Backend — Confirmed tours**:
  - `autenticacion/operaciones_pedidos.py:43-66` (`cancelar_tour`) requires `venta.estado_pago in ('Pagado', 'Simulado')`, `detalle.estado == 'Confirmado'`, and `reserva.fecha >= timezone.localdate()`.
  - `autenticacion/views.py:1848-1860` (`CancelarReservaView`, `PATCH /api/mis-reservas/<pk>/cancelar/`) calls `cancelar_tour(pk, request.user)` and returns `{'exito': True, 'cupos_restaurados': True, 'mensaje': 'Reserva cancelada. La devolución monetaria requiere conciliación.'}`.
  - Note stale docstring at `autenticacion/views.py:1853-1854`: claims *"Si la fecha de actividad es 8 o más días a futuro, restaura los cupos eliminando el registro ReservaFecha correspondiente"*, which is false — `cancelar_tour` never checks 8 days and never deletes `ReservaFecha`; `calcular_cupos_disponibles` (`autenticacion/serializers.py:24-36`) restores cupos for ALL `estado='Cancelado'` rows.
  - `autenticacion/tests.py:2175-2177` (`test_bogota_night_boundary_across_package_checkout_and_cancel`) **explicitly asserts** that cancelling a same-day tour (`reserva.fecha == 2026-10-28` at `22:00 COT`, i.e., `dias == 0`) succeeds (`cancelado.estado == 'Cancelado'`).
  - `autenticacion/views.py:2045-2059` (`GestionLogisticaAgenciaAPIView`): `cancelaciones_list` sets `'monto_reembolso': float(dc.precio_unitario * dc.cantidad)` (100% of gross item amount) and `'fecha_cancelacion': str(timezone.localdate(dc.venta.fecha))` (purchase date, not cancellation date), without distinguishing `Cancelado` (tourist), `Rechazado` (agency), or `Reembolso` (Wompi `VOIDED`).
  - Agency cancellation (`GestionAnularReservaAgenciaAPIView` at `views.py:2202-2212`, `GestionAnularSalidaAgenciaAPIView` at `views.py:2403-2425`) sets `detalle.estado = 'Rechazado'`.
- **Backend — Confirmed physical products**:
  - `autenticacion/operaciones_pedidos.py:9-40` (`cambiar_producto`) allows buyer (`not proveedor`) ONLY `'Pendiente de Empaque' -> 'Cancelado'` (restoring `prod.stock += detalle.cantidad`) and `'Entregado' -> 'Devuelto'`; rejects cancelling `'Enviado'`, `'En Tránsito'`, `'Llegó'`.
  - `autenticacion/tests.py:927` (`test_voided_does_not_double_restore_cancelled_or_delivered_product`) explicitly tests `POST /api/mis-productos/cancelar/` on `'Pendiente de Empaque'` returning `200`.
  - Provider rejection (`GestionAnularReservaProveedorAPIView` at `views.py:2215-2225`) transitions `'Pendiente de Empaque' -> 'Rechazado'` and restores `prod.stock`.
  - Wompi `VOIDED` (`autenticacion/wompi.py:166-183`) restores `Productos.stock` if `'Pendiente de Empaque'`, deletes `ReservaFecha`, marks product details `'Reembolsado'` and package details `'Reembolso'`, and sets `venta.estado_pago = 'Reembolsado'`.
- **Frontend — 5 Contradictory Claims Observed**:
  1. `frontend_project/src/views/detalle-paquete.vue:788`: `"Cancelación gratuita (24h)"` (false).
  2. `frontend_project/src/views/carrito.vue:621`: `"Cancelación flexible hasta 24h antes"` (false).
  3. `frontend_project/src/views/pago.vue:907-927`: Modal shows `Más de 30 días` (100%), `29 a 15 días` (80%), `14 a 7 días` (40%), `Menos de 3 días` (No reembolso) — leaving day `30` ambiguous and days `3..6` completely undefined; omits reconciliation notice; lines `940-944` mention `"Pendiente de empaque"` and `"En tránsito"` (omitting `"Enviado"` and `"Llegó"`).
  4. `frontend_project/src/views/mis-reservas.vue:163-170,564-573,593`: `politicaCancelacion(dias)` computes `dias > 30` (100% — putting day `30` at 80%), `dias >= 15` (80%), `dias >= 7` (40%), `dias >= 0` (`Sin reembolso`, contradicting modal text `"Menos de 3 días"` on line 568); line `593` gates the *"Los cupos reservados serán liberados"* notice on `dias >= 8` even though backend releases cupos for all `dias >= 0`; omits reconciliation notice.
  5. `frontend_project/src/components/perfil/GestionReservas.vue:413,444,515`: Line `413` labels every entry in the `cancelaciones` tab as `REEMBOLSO 100%`, even tourist-initiated cancellations with <30 days notice.
  6. `frontend_project/src/views/mis-productos.vue:418`: Says `"Puedes cancelar sin costo antes del despacho"` for `'Pendiente de Empaque'`, and line `492` says `"El stock se devolverá automáticamente al inventario"` without noting refund reconciliation.
  7. `frontend_project/src/views/checkout-viajeros.vue:561`: Plain text `"Al continuar aceptas las condiciones de reserva y el manifiesto de pasajeros de Amazonia Viva."` without links to `/terminos` or `/privacidad`.

---

## 2. Logic Chain

1. **Corporate Metadata Architecture**: Because `frontend_project/Dockerfile` builds static assets at image build time without runtime `.env` injection, relying exclusively on `VITE_CORPORATE_*` forces image rebuilds whenever RNT/NIT/support email changes on the VPS. Exposing `GET /api/config/legal/` (`AllowAny`) backed by Django `settings.py` environment variables (with `VITE_CORPORATE_*` as optional initial fallback in a frontend composable `useConfigLegal.js`) guarantees runtime configurability via `.env` on the VPS while rendering honestly (omitting unconfigured `rnt`/`nit`/`telefono_soporte` instead of showing fake values like `RNT No. 12345` or `info@amazoniaviva.com`).
2. **Legal Compliance (`Ley 1581 de 2012`) & Public Routing**: Creating `/terminos` and `/privacidad` fails in practice unless `router.beforeEach` (`router/index.js:210`) includes both paths in `publicPaths`; otherwise logged-out visitors and registering users are redirected to `/`. Moreover, Ley 1581 requires verifiable prior consent (*prueba de autorización*). Capturing `acepta_terminos` in `signup.vue`, validating it in `AgenciaSerializer`/`ProveedorSerializers`/`TuristaSerializers`, and persisting `terminos_aceptados_en` on `Usuario` (in the same `M5` migration `0022_*` used for `P0-09`) establishes an auditable record. Because `autenticacion/tests.py:137-142` calls `POST /api/signup/turista/` without `acepta_terminos`, either `tests.py:137` must be updated alongside adding `acepta_terminos` tests (recommended), or the backend must clearly document its enforcement contract.
3. **Truthful Unified Cancellation Policy**: `test_bogota_night_boundary_across_package_checkout_and_cancel` (`tests.py:2175-2177`) forbids blocking same-day package cancellations (`dias == 0`), and `test_voided_does_not_double_restore_cancelled_or_delivered_product` (`tests.py:927`) relies on `'Pendiente de Empaque' -> 'Cancelado'` for products. Furthermore, Wompi/bank payouts do not auto-refund partial percentages when a tourist cancels a paid order (`CancelarReservaView` already notes reconciliation is required). Therefore, the single truthful policy is:
   - Unify the 4-tier tour refund schedule **without day gaps** (`>= 30 días: 100%`, `15–29 días: 80%`, `7–14 días: 40%`, `0–6 días / menos de 7 días: 0% Sin reembolso`), while keeping `cancelar_tour` allowed for `fecha_actividad >= hoy` (`America/Bogota`) and always restoring cupos (`dias >= 0`).
   - Encode this exact calculation in one backend helper (`calcular_politica_cancelacion_tour`) returned by `CancelarReservaView`, `MisReservasView`, and `GET /api/config/legal/`, and fix `GestionLogisticaAgenciaAPIView` so tourist cancellations are not blindly labeled `REEMBOLSO 100%`.
   - Update all 7 frontend surfaces (`detalle-paquete.vue`, `carrito.vue`, `pago.vue`, `mis-reservas.vue`, `mis-productos.vue`, `GestionReservas.vue`, `checkout-viajeros.vue`) + `/terminos` to display the exact same rules and clearly disclose manual reconciliation for monetary refunds.

---

## 3. Caveats

- **Verification environment**: Per `INFORME_DIAGNOSTICO.md`, local `django`/`node`/`docker` runtimes are not installed in this sandbox; all line numbers and contracts were verified directly in source code, and the runtime test/build validation must run in CI or an environment with Python/Django and Node.
- **Migration coordination (`0022_*`)**: `PROJECT.md` assigns `0022_*` to `M5_auth_legal_mocks`. Both `P0-09` (email verification/reset fields on `Usuario`, investigated by `explorer_m5_1`) and `P0-10` (`terminos_aceptados_en` on `Usuario`) must share a **single** migration `0022_*` when implemented to avoid conflicting `0022` migrations.
- **Sibling `M5` / `M6` boundaries**:
  - `VerificarCredenciales` mock / `datos_gobierno.json` / `dashboard.vue` demo KPIs are specified separately by `explorer_m5_2`.
  - Non-legal dead links in `header.vue`/`home.vue`/`feedback-experiencia.vue`/`VentasProveedor.vue` (`P1-01`) belong to `M6b_p1_frontend`; however, `footer.vue` legal links (`/terminos`, `/privacidad`) and unconfigured/fake social/contact placeholders in `footer.vue` are resolved in `M5`.
  - Postventa return window/approval (`Entregado -> Devuelto` in `operaciones_pedidos.py:30`, `P1-04`) belongs to `M6a_p1_backend_ops`; `M5` `/terminos` copy should accurately describe the return flow (Ley 1480 de 2011, 5 business days retracto / verification) without hardcoding unimplemented backend day-rejection guarantees.

---

## 4. Conclusion — Complete Remediation Specification for `M5_auth_legal_mocks` (`P0-10`)

### Part A: Configurable Corporate & Legal Metadata (Replace `RNT No. 12345` & Fake Contact Info)

1. **Backend settings (`amazoniaviva/settings.py`)**:
   Add configurable corporate settings (all safe defaults; **no fake RNT/NIT**):
   ```python
   CORPORATE_LEGAL_NAME = config('CORPORATE_LEGAL_NAME', default='Amazonia Viva')
   CORPORATE_NIT = config('CORPORATE_NIT', default='')
   CORPORATE_RNT = config('CORPORATE_RNT', default='')
   CORPORATE_SUPPORT_EMAIL = config('CORPORATE_SUPPORT_EMAIL', default='') or EMAIL_HOST_USER
   CORPORATE_PRIVACY_EMAIL = config('CORPORATE_PRIVACY_EMAIL', default='') or CORPORATE_SUPPORT_EMAIL
   CORPORATE_SUPPORT_PHONE = config('CORPORATE_SUPPORT_PHONE', default='')
   CORPORATE_CITY = config('CORPORATE_CITY', default='Leticia, Amazonas - Colombia')
   ```
2. **`.env.example`**:
   Append documented optional variables:
   ```ini
   CORPORATE_LEGAL_NAME=Amazonia Viva
   CORPORATE_NIT=
   CORPORATE_RNT=
   CORPORATE_SUPPORT_EMAIL=
   CORPORATE_PRIVACY_EMAIL=
   CORPORATE_SUPPORT_PHONE=
   CORPORATE_CITY=Leticia, Amazonas - Colombia
   ```
   *(Frontend optional build-time fallbacks: `VITE_CORPORATE_LEGAL_NAME`, `VITE_CORPORATE_RNT`, `VITE_CORPORATE_NIT`, `VITE_SUPPORT_EMAIL`, `VITE_PRIVACY_EMAIL`, `VITE_SUPPORT_PHONE`, `VITE_CORPORATE_CITY` — all optional because `GET /api/config/legal/` serves runtime values.)*
3. **Public Legal Config Endpoint (`GET /api/config/legal/`)**:
   - View `ConfigLegalView(APIView)` with `permission_classes = [AllowAny]` (and `authentication_classes = []` or default JWT, `AllowAny` ensures zero 401 on expired tokens for public pages).
   - Wire in `autenticacion/urls.py`: `path('config/legal/', ConfigLegalView.as_view(), name='config_legal')`.
   - Response JSON (200):
     ```json
     {
       "razon_social": "Amazonia Viva",
       "nit": "",
       "rnt": "",
       "correo_soporte": "...",
       "correo_privacidad": "...",
       "telefono_soporte": "",
       "ciudad": "Leticia, Amazonas - Colombia",
       "politica_cancelacion": {
         "tours": [
           {"min_dias": 30, "max_dias": null, "porcentaje": 100, "etiqueta": "30 o más días antes: Reembolso del 100%"},
           {"min_dias": 15, "max_dias": 29, "porcentaje": 80, "etiqueta": "15 a 29 días antes: Reembolso del 80%"},
           {"min_dias": 7, "max_dias": 14, "porcentaje": 40, "etiqueta": "7 a 14 días antes: Reembolso del 40%"},
           {"min_dias": 0, "max_dias": 6, "porcentaje": 0, "etiqueta": "Menos de 7 días (0 a 6 días): Sin reembolso"}
         ],
         "productos": {
           "cancelacion_gratuita_estado": "Pendiente de Empaque",
           "nota_en_ruta": "Una vez enviado (Enviado, En Tránsito o Llegó), espera la entrega para solicitar devolución.",
           "retracto_dias_habiles": 5
         },
         "pedidos_pendientes_minutos": 30,
         "requiere_conciliacion": true
       }
     }
     ```
4. **Frontend Composable (`frontend_project/src/composables/useConfigLegal.js`)**:
   - Module-level reactive state initialized from `import.meta.env.VITE_*` (defaulting `rnt: ''`, `nit: ''`, `telefono_soporte: ''`, `correo_soporte: ''`, `razon_social: 'Amazonia Viva'`, `ciudad: 'Leticia, Amazonas - Colombia'`).
   - Exposes `cargarConfigLegal()` with single-flight promise deduplication calling `clienteAxios.get('api/config/legal/')` (silently keeping safe defaults on network failure — never falling back to `'12345'` or `'info@amazoniaviva.com'`).
5. **Footer Remediation (`frontend_project/src/components/footer.vue`)**:
   - Call `cargarConfigLegal()` on mount.
   - Line 81 (`© 2026 Amazonia Viva. RNT No. 12345...`):
     Replace with:
     - `© {{ new Date().getFullYear() }} {{ configLegal.razon_social }}.`
     - `<template v-if="configLegal.nit"> NIT {{ configLegal.nit }}.</template>`
     - `<template v-if="configLegal.rnt"> RNT No. {{ configLegal.rnt }}.</template>`
     - `<template v-else> Plataforma tecnológica de ecoturismo (RNT de cada operador verificable en su ficha).</template>`
     - `Todos los derechos reservados.`
   - Line 60 (`WhatsApp Emergencias 24/7`): Render `{{ configLegal.telefono_soporte }}` ONLY `v-if="configLegal.telefono_soporte"` (no fake 24/7 emergency claim); otherwise omit or show `"Atención en línea a viajeros y operadores"`.
   - Line 64 (`info@amazoniaviva.com`): Render `<a :href="`mailto:${configLegal.correo_soporte}`">{{ configLegal.correo_soporte }}</a>` ONLY `v-if="configLegal.correo_soporte"`; otherwise omit fake email.
   - Line 68: Render `{{ configLegal.ciudad }}`.
   - Lines 77-78: Replace `<a href="#">` with `<router-link to="/terminos">` and `<router-link to="/privacidad">`.
   - Lines 17, 21, 25, 36-39, 47-50: Remove dead `href="#"` placeholders (either route destinations to `/catalogo/tours` and `/estandar-paquetes`, and hide/omit unconfigured social links unless `VITE_SOCIAL_*` env vars are provided, so no footer link is a dead `#` anchor).

---

### Part B: `/terminos`, `/privacidad` (Ley 1581 de 2012), Router & `signup.vue` Consent

1. **Router (`frontend_project/src/router/index.js`)**:
   - Register routes:
     - `{ path: '/terminos', name: 'terminos', component: () => import('@/views/terminos.vue') }`
     - `{ path: '/privacidad', name: 'privacidad', component: () => import('@/views/privacidad.vue') }`
   - Add `'/terminos'` and `'/privacidad'` to `publicPaths` in `router.beforeEach` (`router/index.js:210`).
2. **Views to Create (`frontend_project/src/views/terminos.vue` & `frontend_project/src/views/privacidad.vue`)**:
   - Match the accessible dark-emerald layout pattern of `estandar-paquetes.vue` (`#08150d` background, `<main>`, `<header>`, `<section>`, `← Volver` button, clear headings & tables).
   - Consume `useConfigLegal()` so legal entity name, NIT (if set), RNT (if set, or intermediary notice), support/DPO email, and city stay dynamically synchronized.
   - **`terminos.vue` required sections**:
     1. *Objeto y naturaleza de intermediación*: Marketplace de ecoturismo y productos amazónicos en Colombia; responsabilidad directa de agencias (RNT / NTS turismo aventura ONAC) y proveedores sobre prestación efectiva.
     2. *Registro y cuentas de usuario*: Veracidad de identidad, mayoría de edad / capacidad legal, verificación de correo electrónico, custodia de credenciales.
     3. *Precios, aporte ecológico (1%) y pagos vía Wompi*: Precios en COP calculados en servidor, reserva temporal de 30 minutos (`Pendiente`), procesamiento externo en Wompi sin almacenamiento de tarjetas.
     4. *Política unificada de cancelación, cupos y devoluciones* (exact rules from Part C below, distinguishing `Pendiente`, `Tours`, `Anulación por agencia`, y `Productos físicos` + Ley 1480 de 2011).
     5. *Envíos y entregas de productos físicos*: Obligatoriedad de dirección verificable, estados reales de despacho.
     6. *Turismo sostenible y prevención ESCNNA*: Cumplimiento Ley 679 de 2001 y Ley 1336 de 2009 contra la explotación sexual comercial de niños, niñas y adolescentes.
     7. *Propiedad intelectual, PQR y ley aplicable*: Legislación colombiana y canal de soporte (`configLegal.correo_soporte`).
   - **`privacidad.vue` required sections (Ley 1581 de 2012 & Decreto 1377 de 2013)**:
     1. *Responsable del Tratamiento*: `configLegal.razon_social`, `NIT` (si configurado), `configLegal.ciudad`, `configLegal.correo_privacidad`.
     2. *Categorías de datos recolectados*: Registro, viajeros/manifiesto (`novedades_turistas`), direcciones de envío, datos fiscales/bancarios de empresas (`liquidacion`), ubicación/recorridos GPS (`MEJ-001`, solo bajo activación voluntaria y con TTL 5 min en vivo), referencias de pago Wompi (nunca datos de tarjetas).
     3. *Finalidades del tratamiento*: Operación contractual del marketplace, seguridad antifraude, facturación/retiros, cumplimiento normativo turístico.
     4. *Derechos de los Titulares (ARCO - Art. 8 Ley 1581)*: Acceso/consulta, rectificación, actualización, supresión, revocatoria de autorización, prueba de autorización, y queja ante la **SIC** (Superintendencia de Industria y Comercio).
     5. *Canales y plazos de atención (Arts. 14–15 Ley 1581)*: Consultas en máximo **10 días hábiles** (prorrogables 5 días hábiles); reclamos en máximo **15 días hábiles** (prorrogables 8 días hábiles), vía `configLegal.correo_privacidad`.
     6. *Transferencia a terceros encargados*: Wompi (pagos), Cloudinary (imágenes), agencias y proveedores estrictamente necesarios para prestar el servicio o despachar el pedido.
     7. *Seguridad y almacenamiento local*: Cifrado TLS, tokens JWT, caché offline IndexedDB (`MEJ-001`) y su eliminación al cerrar sesión / limpiar navegador.
3. **`signup.vue` Consent Checkbox (`frontend_project/src/views/signup.vue`)**:
   - Add `acepta_terminos: false` to `formulario` and `MensajeErrorTerminos = ref('')` (reset in `limpiarErrores()`).
   - Render accessible checkbox before the submit button with `<router-link to="/terminos" target="_blank" rel="noopener noreferrer">Términos y Condiciones</router-link>` and `<router-link to="/privacidad" target="_blank" rel="noopener noreferrer">Política de Privacidad (Ley 1581 de 2012)</router-link>`, `aria-invalid`, `aria-describedby="terms-error"`, and `required`.
   - Validate `if (!formulario.value.acepta_terminos)` in `validarDatos()`, and send `acepta_terminos: true` in `POST api/signup/${rol}/`.
4. **Backend Consent Persistence & Validation (`autenticacion/models.py`, `serializers.py`, `tests.py`)**:
   - On `Usuario` (`autenticacion/models.py:10-25`): add `terminos_aceptados_en = models.DateTimeField(null=True, blank=True)` inside the **single `M5` migration `0022_*`** (alongside `P0-09` fields from `explorer_m5_1`).
   - In `PasswordValidationMixin` / `AgenciaSerializer`, `ProveedorSerializers`, `TuristaSerializers` (`autenticacion/serializers.py:48-105`):
     - Add `acepta_terminos = serializers.BooleanField(write_only=True, required=True)` and validate `if attrs.get('acepta_terminos') is not True: raise serializers.ValidationError({'acepta_terminos': ['Debes aceptar los Términos y Condiciones y la Política de Privacidad.']})`.
     - Pop `acepta_terminos` in `create()` and set `terminos_aceptados_en=timezone.now()`.
     - **Non-breaking test update**: Update `autenticacion/tests.py:137` (`test_password_validation_and_hidden_password`) to include `'acepta_terminos': True` in `data`, and add explicit tests verifying `acepta_terminos=False` and omitted `acepta_terminos` both return HTTP `400` on `/api/signup/turista/`, `/api/signup/agencia/`, and `/api/signup/proveedor/`, while valid signup sets `terminos_aceptados_en` is not `None`.

---

### Part C: Unified Cancellation Policy (Backend + Frontend)

#### Canonical Policy Definition (Single Source of Truth)
1. **Pedidos Pendientes (`estado_pago == 'Pendiente'`)**: Cancelables en cualquier momento por el comprador antes de su confirmación (o expiran automáticamente a los 30 minutos). Libera inventario y cupos sin cobro.
2. **Paquetes Turísticos Confirmados (`estado_pago in ('Pagado', 'Simulado')`)**:
   - **El turista** puede cancelar hasta el mismo día del tour (`fecha_actividad >= hoy` en `America/Bogota`); **los cupos se liberan de inmediato en todos los casos (`dias >= 0`)**.
   - **Escala de devolución monetaria por anticipación** (días calendario en `America/Bogota` entre `hoy` y `fecha_actividad`):
     - `>= 30 días`: **100%** del valor del paquete.
     - `15 a 29 días`: **80%** del valor del paquete.
     - `7 a 14 días`: **40%** del valor del paquete.
     - `0 a 6 días (menos de 7 días)`: **0% (Sin reembolso)**.
   - **La agencia** puede anular una reserva o salida (`estado = 'Rechazado'`): aplica **devolución del 100%** al turista.
   - **Conciliación**: El sistema registra la cancelación y el monto/porcentaje estimado; la devolución monetaria **no es automática** y se tramita por conciliación con soporte/operador (salvo anulación `VOIDED` procesada directamente por Wompi).
3. **Productos Físicos Confirmados (`estado_pago in ('Pagado', 'Simulado')`)**:
   - **Cancelación gratuita**: Solo mientras el pedido esté en **`Pendiente de Empaque`**; repone stock automáticamente y aplica devolución del **100%** (sujeta a conciliación si ya fue cobrado).
   - **En ruta (`Enviado`, `En Tránsito`, `Llegó`)**: No admite cancelación en tránsito; el comprador debe esperar la entrega y, si corresponde, solicitar **Devolución** tras la entrega (`Entregado -> Devuelto`, sujeto a verificación / Ley 1480 de 2011 derecho de retracto 5 días hábiles).
   - **Rechazo por proveedor (`Pendiente de Empaque -> Rechazado`)**: Repone stock y aplica devolución del **100%**.

#### Backend Changes
1. **`autenticacion/operaciones_pedidos.py`**:
   - Add pure helper `calcular_politica_cancelacion_tour(fecha_actividad, precio_total=None, fecha_referencia=None, agencia=False)` using `timezone.localdate()` (`America/Bogota`):
     - Returns `{'dias_anticipacion': dias, 'porcentaje_reembolso': pct, 'monto_reembolso_estimado': monto, 'etiqueta': str, 'cupos_restaurados': True}`.
     - If `agencia=True`: `pct = 100`. Else: `>=30 -> 100`, `15..29 -> 80`, `7..14 -> 40`, `0..6 -> 0`.
   - Keep `cancelar_tour(detalle_id, user, agencia=False)` enforcing `reserva.fecha >= timezone.localdate()` (preserving `test_bogota_night_boundary_across_package_checkout_and_cancel`!) and returning `detalle` (or optionally attach computed policy metadata without changing `cancelar_tour`'s return type `Detalles_Venta`).
2. **`autenticacion/views.py`**:
   - **`CancelarReservaView` (`views.py:1848-1860`)**: Fix stale docstring (`8 o más días` -> `fecha_actividad >= hoy` en `America/Bogota`), compute policy via `calcular_politica_cancelacion_tour`, and return `porcentaje_reembolso`, `monto_reembolso_estimado`, `requiere_conciliacion`, `cupos_restaurados: True`, and accurate `mensaje` (`"Reserva cancelada y cupos liberados. Devolución estimada: {pct}% (requiere conciliación)."` or `"Reserva cancelada y cupos liberados. Sin reembolso por cancelación con menos de 7 días de anticipación."`).
   - **`MisReservasView` (`views.py:1692-1840`)**: Include `politica_cancelacion` (from `calcular_politica_cancelacion_tour` when `fecha_actividad` is future/today) on each item so frontend never diverges from backend timezone/day math.
   - **`GestionLogisticaAgenciaAPIView` (`views.py:2045-2060`)**: In `cancelaciones_list`, include `'estado': dc.estado`, `'cancelado_por': 'Agencia' if dc.estado == 'Rechazado' else ('Pasarela' if dc.estado == 'Reembolso' else 'Turista')`, and compute `'porcentaje_reembolso'` & `'monto_reembolso'` truthfully (`100%` when `Rechazado`/`Reembolso`; for `Cancelado`, note if `ReservaFecha` is available or avoid labeling as `REEMBOLSO 100%`).

#### Frontend Changes (All 7 Files Aligned)
1. **`frontend_project/src/views/detalle-paquete.vue:788`**: Replace `Cancelación gratuita (24h)` with `Reembolso hasta 100% cancelando ≥30 días antes` (with link/reference to `/terminos`).
2. **`frontend_project/src/views/carrito.vue:621`**: Replace `Cancelación flexible hasta 24h antes` with `Tours: reembolso hasta 100% ≥30 días · Productos: gratis antes de despacho` (or concise `Cancelación según política vigente` + `<router-link to="/terminos">`).
3. **`frontend_project/src/views/pago.vue:907-948`**:
   - Update modal bullets to exact 4-tier gapless schedule:
     - `30 o más días antes: Reembolso del 100%.`
     - `15 a 29 días antes: Reembolso del 80%.`
     - `7 a 14 días antes: Reembolso del 40%.`
     - `Menos de 7 días (0 a 6 días): Sin reembolso (los cupos se liberan al cancelar).`
   - Add explicit note: *Las devoluciones monetarias de pedidos pagados requieren conciliación con soporte (no son automáticas).*
   - For products (`940-944`), clarify cancellation without cost only in `Pendiente de Empaque`; in `Enviado`, `En Tránsito` or `Llegó`, wait for delivery to request a return (`Devolución`), noting Ley 1480 de 2011 (derecho de retracto dentro de 5 días hábiles).
   - Add links to `<router-link to="/terminos">` and `<router-link to="/privacidad">`.
4. **`frontend_project/src/views/mis-reservas.vue:163-170,564-573,593`**:
   - Fix `politicaCancelacion(dias)`: `dias >= 30 -> 100%`, `dias >= 15 -> 80%`, `dias >= 7 -> 40%`, `dias >= 0 -> Sin reembolso`.
   - Fix modal table text: `30 o más días`, `15 a 29 días`, `7 a 14 días`, `Menos de 7 días (0 a 6 días): Sin reembolso`.
   - Fix line `593` guard from `diasHastaActividad(reservaACanc.fecha_actividad) >= 8` to `>= 0` (truthful: cupos always release for future/same-day cancellations).
   - Clarify reconciliation note in modal when `porcentaje > 0`.
5. **`frontend_project/src/views/mis-productos.vue:418,488-493`**:
   - Keep `"Puedes cancelar sin costo antes del despacho"` for `Pendiente de Empaque`; clarify in `cancelModal` that stock returns automatically and monetary refund is processed via conciliación.
6. **`frontend_project/src/components/perfil/GestionReservas.vue:413`**:
   - Replace hardcoded `REEMBOLSO 100%` with dynamic label from `cancelado.estado` / `cancelado.cancelado_por` (`Rechazado`/`Reembolso` -> `REEMBOLSO 100%`, `Cancelado` -> `CANCELADO POR TURISTA · VER POLÍTICA`).
7. **`frontend_project/src/views/checkout-viajeros.vue:561`**:
   - Link `condiciones de reserva` to `<router-link to="/terminos" target="_blank">` and `tratamiento de datos` to `<router-link to="/privacidad" target="_blank">`.

---

## 5. Verification Method

Once implemented in `M5_auth_legal_mocks`, independently verify with:
1. **Static & Consistency Checks**:
   - `grep -rn "12345\|info@amazoniaviva\.com\|Cancelación gratuita (24h)\|Cancelación flexible hasta 24h\|Menos de 3 días" frontend_project/src/ autenticacion/` returns **0 matches**.
   - `python scripts/versionamiento.py check` exits `0`.
   - `python manage.py check` and `python manage.py makemigrations --check --dry-run` exit `0`.
   - `DEBUG=false python manage.py check --deploy --tag security --fail-level WARNING` exits `0`.
2. **Backend Automated Tests (`python manage.py test autenticacion --noinput`)**:
   - Verify existing `test_bogota_night_boundary_across_package_checkout_and_cancel` and `test_voided_does_not_double_restore_cancelled_or_delivered_product` pass without regression.
   - Add and run unit/API tests covering:
     - `GET /api/config/legal/` returns `200` for anonymous users with empty `rnt`/`nit` by default (never `'12345'`), reflects `CORPORATE_*` settings override, and returns the canonical 4-tier `politica_cancelacion`.
     - `POST /api/signup/{turista,agencia,proveedor}/` rejects `acepta_terminos=False` or missing with `400`, and records `terminos_aceptados_en` when `True`.
     - `calcular_politica_cancelacion_tour` boundary tests at `dias = 30` (100%), `29` (80%), `15` (80%), `14` (40%), `7` (40%), `6` (0%), `0` (0% + `cupos_restaurados=True`), `-1` (`ValidationError`), plus agency rejection (`100%`), and `CancelarReservaView` response payload.
3. **Frontend Build & Route Audit**:
   - `cd frontend_project && npm ci && npm run build` exits `0`.
   - Inspect built routes and `router/index.js`: `/terminos` and `/privacidad` render unauthenticated (`publicPaths`), `footer.vue` links resolve via `router-link`, and `signup.vue` blocks submission without checking `acepta_terminos`.
4. **Invalidation Conditions**:
   - If `explorer_m5_1` already creates migration `0022_*`, `terminos_aceptados_en` must be merged into that same migration (or sequenced as `0023_*` if `0022` is committed first).
   - If the business owner later changes the refund percentages (e.g., 100%/50%/0%), only `calcular_politica_cancelacion_tour` + `ConfigLegalView` + the frontend copy consuming `useConfigLegal()` need updating.
