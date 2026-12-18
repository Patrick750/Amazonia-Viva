# Review & Adversarial Challenge Report — `reviewer_m5_2` (`M5_auth_legal_mocks` Frontend & Backend Contract Parity)

- **Type**: Hard Handoff (Review Complete)
- **Verdict**: **`REQUEST_CHANGES`**
- **Overall Risk Assessment**: **MEDIUM** (1 Major contract-parity display defect in `GestionReservas.vue`, 2 Minor UX/state notes, plus runtime build/test gap due to absent Node/Django in container)
- **Branch**: `docs/mej-005-pagos` (`5a6ba92`)
- **Protected Branch (`main`)**: `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (verified untouched)

---

## 1. Observation

### 1.1 Static, Structural & Git Verification Results Executed Directly
1. **SFC / HTML Tag Balance & Import Resolution (Python AST/HTMLParser across all 26 M5 files)**:
   - Command: Python check verifying existence, `@/` and relative import resolution, `<template>`/`<script>` block balance, and HTML tag balance for all 26 M5 files.
   - Result: `Checked 26 files.` → `ALL_SFC_AND_IMPORT_CHECKS_PASSED` (exit `0`).
2. **Banned / Stale String Grep across `frontend_project/src/` and `autenticacion/`**:
   - Command: `grep -rnE "12345|info@amazoniaviva\.com|Simulación|verificar-credenciales|\$45\.680\.000|\$28\.340\.000|Cancelación gratuita \(24h\)|Cancelación flexible hasta 24h|Menos de 3 días|Más de 30 días|Viajero Verificado|Verificación legal|Perfil verificado|300 segundos|reverificarRNT|roleConfigs" frontend_project/src/ autenticacion/`
   - Result in `frontend_project/src/`: Only `frontend_project/src/views/liquidacion.vue:1016` (`placeholder="Celular de 10 dígitos (ej. 3001234567)"`, outside M5 scope). **0 matches** across all 26 M5 frontend files.
   - Result in `autenticacion/`: Only phone/NIT/account test fixtures in seed/management commands and negative assertions in `autenticacion/tests.py` (`test_verificar_credenciales_and_mock_fixture_removed` at line 3127, `assertNotIn('12345', ...)` at line 3259).
3. **Additional Cancellation Copy Grep across the 7 Cancellation Surfaces**:
   - Checked `24h|24 horas|cancelaci|reembols|Simulaci|12345|info@amazoniaviva` across `detalle-paquete.vue`, `carrito.vue`, `pago.vue`, `mis-reservas.vue`, `mis-productos.vue`, `GestionReservas.vue`, `checkout-viajeros.vue`. Zero remaining `24h` or `Menos de 3 días` claims.
4. **Runtime & Tooling Check**:
   - `which node npm` → `which: no node`, `which: no npm` (Vite build cannot execute locally).
   - `python3 scripts/versionamiento.py check` → `Versión consistente: 5.28.1` (exit `0`).
   - `python3 manage.py check` → `ModuleNotFoundError: No module named 'django'` (Django not installed in container).
5. **Git Integrity**:
   - `git branch --show-current` → `docs/mej-005-pagos`
   - `git rev-parse main` → `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`

### 1.2 Observed Contract Parity & Code Inspection

#### A. `P0-09` Auth Flows & Routing (`8/8` files verified)
- `frontend_project/src/router/index.js:44-67,235-260`:
  - `/auth/verificar-email`, `/auth/recuperar-password`, `/auth/restablecer-password`, `/terminos`, `/privacidad` are registered with lazy imports and all 5 are included in `publicPaths`.
  - Authenticated redirect at line 258 remains scoped to `['/auth/login', '/auth/signup']`.
- `frontend_project/src/App.vue:9,14,19`:
  - `esRutaAutenticacion = computed(() => route.path.startsWith('/auth/'))` hides `<Header>` and `<Footer>` on all `/auth/*` routes while displaying them on `/terminos` and `/privacidad`.
- `frontend_project/src/api/axios.js:17`:
  - Skip regex `/(?:login\/|confirmar-password\/|token\/refresh\/|auth\/)/.test(original.url || '')` cleanly matches `api/login/`, `api/confirmar-password/`, `api/token/refresh/`, and all `api/auth/*` endpoints without triggering refresh/redirect loops.
- `frontend_project/src/views/signup.vue:41,119,176-179,235,273-283,533-551`:
  - Enforces `acepta_terminos` in `validarDatos()` and `<input type="checkbox" required>` with links to `/terminos` and `/privacidad`; sends `acepta_terminos: true` matching `AgenciaSerializer`, `ProveedorSerializers`, `TuristaSerializers`.
  - When `respuesta.data.requiere_verificacion !== false` (line 273), skips `iniciarSesion()` and renders the pending-verification panel with 60s resend cooldown (`POST api/auth/reenviar-verificacion/`) and `/auth/login` link.
- `frontend_project/src/views/login.vue:39-60,90-99,124-135,158`:
  - Includes `<router-link to="/auth/recuperar-password">¿Olvidaste tu contraseña?</router-link>`.
  - Handles `403` with `code === 'email_not_verified'` (shows alert + inline resend button with 60s cooldown) and `429`.
- `frontend_project/src/views/verificar-email.vue:37-88`:
  - Sends `POST api/auth/verificar-email/` with `{ token }`, handles `200`, `400` (`already_verified`, `token_expired`, `token_invalid`), missing query token, and inline resend form (`POST api/auth/reenviar-verificacion/`). Matches `ConfirmarVerificacionEmailView` & `ReenviarVerificacionEmailView`.
- `frontend_project/src/views/recuperar-password.vue:12-35`:
  - Sends `POST api/auth/password-reset/` with `{ email }`, handles `200`, `429`, and `400` (`email[0]`, `error`). Matches `SolicitarRecuperacionPasswordView`.
- `frontend_project/src/views/restablecer-password.vue:9-11,22-62`:
  - Reads `uid` and `token` from `route.query`, renders invalid-link state if missing, validates min 8 chars + confirmation match, sends `POST api/auth/password-reset/confirm/` with `{ uid, token, new_password, confirm_password }`, and handles `429`, `code === 'token_invalid'`, `new_password`, `confirm_password`, `error`. Matches `ConfirmarRecuperacionPasswordView` & `ConfirmarResetPasswordSerializer`.

#### B. `P0-10` Mock Removal, Truthful Badges & Dashboard KPIs (`7/7` files verified)
- `frontend_project/src/components/perfil/InformacionAvanzada.vue:1-355`:
  - Removes `(Simulación)`, `api/verificar-credenciales/`, `reverificarRNT()`, and `12345` placeholders.
  - Unlocks empty `nit`/`rut`/`rnt` and expired RNT (`(Date.now() - startTime) > 2592000000`, matching `AgenciaPerfilSerializer` 30-day check at `serializers.py:1042-1046`), validates with `NIT_RUT_REGEX = /^\d{6,12}(-\d)?$/` and `RNT_REGEX = /^\d{4,10}$/` (exact match to `serializers.py:14-15`), persists via `PATCH api/perfil/`, and displays honest manual-review notice.
- `frontend_project/src/views/perfil-empresa.vue:32-50,381-383`:
  - `guardar()` omits empty `nit`/`rut`/`rnt` from payload; header displays truthful `Verificado por administración` (`documentos_verificados_admin`) vs `Documentación registrada` vs `Documentación pendiente`.
- `frontend_project/src/components/catalogo/tarjeta-tour.vue:91-101`, `tarjeta-producto.vue:48-58`, `VistaPerfilPublico.vue:155,216-227`, `perfil-turista.vue:27-39`:
  - Catalog cards & public profile accurately separate `proveedor_validado === true` (`documentos_verificados_admin`) → `Verificado por administración` from `documentacion_registrada` → `Doc. registrada` and unverified (`Sin verificar`). `git diff` on `VistaPerfilPublico.vue` confirms only the verification badge/text lines (`155`, `216-227`) changed with zero regressions.
  - `perfil-turista.vue` replaces `"Viajero Verificado"` with `perfil.email_verificado ? 'Correo verificado' : 'Cuenta de Viajero'`.
- `frontend_project/src/components/dashboard.vue:51-200,370-523`:
  - Zero `roleConfigs`, zero hardcoded demo KPIs, zero `'invitado'`/`'turista'`/`'proveedor'` fallback numbers.
  - Exact title parity with `DashboardKPIsView` (`autenticacion/views.py:1430-1456,1576-1614`).
  - Proper unauthorized state, loading skeletons (`aria-busy="true"`), `role="alert"` error banner + `"Reintentar"`, `'—'` fallback, and dynamic `availableYears`.

#### C. `P0-10` Legal, Footer & Unified Cancellation (`11/11` files inspected — **1 defect found**)
- `frontend_project/src/composables/useConfigLegal.js:1-67`: Single-flight promise deduplication (`promesaCarga`), fetches `api/config/legal/`, safe defaults with zero `12345` or `info@amazoniaviva.com`.
- `frontend_project/src/views/terminos.vue` & `privacidad.vue`: Complete coverage of Ley 1581 de 2012, ARCO, SIC, Ley 679/1336 (ESCNNA), Ley 1480, Wompi, and unified cancellation policy consuming `useConfigLegal()`.
- `frontend_project/src/components/footer.vue`: Dynamically renders `configLegal` without `RNT No. 12345`, `info@amazoniaviva.com`, `WhatsApp Emergencias 24/7`, or dead `#` anchors; links `/terminos` and `/privacidad` via `<router-link>`.
- **Cancellation surfaces**:
  - `detalle-paquete.vue:789-790`, `carrito.vue:622-623`, `pago.vue:898-953`, `mis-reservas.vue:163-170,564-612`, `mis-productos.vue:418,492`, `checkout-viajeros.vue:561-565`: All match `calcular_politica_cancelacion_tour` (`>=30:100%`, `15-29:80%`, `7-14:40%`, `0-6:0%`, cupo release `>=0`, manual reconciliation notice, `America/Bogota` day calculation via `diasDesdeHoyColombia`).
  - **Defect in `frontend_project/src/components/perfil/GestionReservas.vue:391-396,416-421`**:
    - Backend `GestionLogisticaAgenciaAPIView` (`autenticacion/views.py:2298-2311`) sets:
      ```python
      else:
          cancelado_por = 'Turista'
          porcentaje_reembolso = None
          monto_reembolso = None
      ```
    - Frontend `GestionReservas.vue:391-396` (desktop) and `416-421` (mobile) render:
      ```html
      <span class="text-[10px] font-black uppercase tracking-widest block mb-1">
        {{ ['Rechazado', 'Reembolso', 'Reembolsado'].includes(cancelado.estado) || ['Agencia', 'Pasarela'].includes(cancelado.cancelado_por) ? 'REEMBOLSO 100%' : 'VALOR RESERVA (VER POLÍTICA)' }}
      </span>
      <span class="font-black text-lg tracking-tighter">COP {{ formatCurrency(cancelado.monto_reembolso) }}</span>
      ```
    - Where `formatCurrency = (val) => new Intl.NumberFormat('es-CO').format(val || 0)` (`GestionReservas.vue:845`).

---

## 2. Logic Chain

1. From Observation 1.2.C, when a tourist cancels a confirmed package reservation (`dc.estado == 'Cancelado'`), `GestionLogisticaAgenciaAPIView` intentionally returns `monto_reembolso: None` and `porcentaje_reembolso: None` because the refund depends on advance-notice policy and manual reconciliation.
2. However, `GestionReservas.vue:395, 420` unconditionally formats `cancelado.monto_reembolso` through `formatCurrency(val || 0)`, coercing `null` to `0` (`COP 0`).
3. Furthermore, `GestionReservas.vue:393` labels that cell `'VALOR RESERVA (VER POLÍTICA)'`. Paired with `COP 0`, an agency viewing the Cancelaciones tab sees **`VALOR RESERVA (VER POLÍTICA)` → `COP 0`** on desktop and **`CANCELADO POR TURISTA · VER POLÍTICA` → `COP 0`** on mobile for **every** tourist cancellation, falsely reporting a zero-COP reservation value / refund even for 30+ day (100% refundable) cancellations.
4. Although the remaining 25 M5 frontend files achieve full contract parity with `P0-09` and `P0-10`, this direct backend-to-frontend contract mismatch in `GestionReservas.vue` breaks truthful cancellation reporting and requires a targeted fix before approving M5.

---

## 3. Caveats

1. **Runtime Build & Test Execution Gap**: `node`, `npm`, and `django` are not installed in this container (`which: no node`, `which: no npm`, `ModuleNotFoundError: No module named 'django'`). Consequently, `cd frontend_project && npm ci && npm run build`, `python manage.py check`, `python manage.py makemigrations --check --dry-run`, and `python manage.py test autenticacion --noinput` remain unverified at runtime here and must execute in CI or a Node+Django environment.
2. **Pre-existing Out-of-Scope Issues**: `VistaPerfilPublico.vue:62-67` (`res.data.map` on paginated `CatalogoTours`) and `liquidacion.vue:1016` (`3001234567` phone placeholder) are outside M5 ownership (`M6b_p1_frontend` and `M4` respectively) and were verified not to have been introduced or altered by M5.

---

## 4. Findings & Adversarial Challenges

### Review Findings

#### [Major] Finding 1 — `GestionReservas.vue` renders `COP 0` for all tourist cancellations (`monto_reembolso: null`)
- **What**: When `cancelado.cancelado_por === 'Turista'` (`cancelado.estado === 'Cancelado'`), `GestionReservas.vue` displays `COP 0` (paired with `'VALOR RESERVA (VER POLÍTICA)'` on desktop and `'CANCELADO POR TURISTA · VER POLÍTICA'` on mobile).
- **Where**: `frontend_project/src/components/perfil/GestionReservas.vue:391-396, 416-421, 845` (vs `autenticacion/views.py:2298-2311`).
- **Why**: `GestionLogisticaAgenciaAPIView` sends `monto_reembolso: None` for tourist cancellations, and `formatCurrency(val || 0)` coerces `null` to `0`, falsely telling the agency that the reservation value / refund amount is `COP 0`.
- **Suggestion**: Guard the amount rendering on `cancelado.monto_reembolso !== null && cancelado.monto_reembolso !== undefined`:
  - Render `COP {{ formatCurrency(cancelado.monto_reembolso) }}` only when a numeric `monto_reembolso` is present; otherwise render `'Según política'` (or `'Por conciliar'`).
  - Update line 393 label from `'VALOR RESERVA (VER POLÍTICA)'` to `'REEMBOLSO SEGÚN POLÍTICA'` so it accurately describes what is shown.

#### [Minor] Finding 2 — `signup.vue` generic fallback on `429` and field-level registration errors
- **What**: `registrarCuenta()` catch block (`signup.vue:285-296`) checks `data?.mensaje || data?.error || data?.email?.[0] || data?.password?.[0] || data?.acepta_terminos?.[0]`, omitting `429` (`detail` from `RegistroThrottle`) and serializer field errors like `username`, `numero_identidad`, or `numero_telefonico`.
- **Where**: `frontend_project/src/views/signup.vue:284-296`.
- **Why**: If an agency or tourist hits `RegistroThrottle` (`10/minute` -> `429`) or a backend-only `numero_telefonico`/`username` rejection, the user sees the generic `'No fue posible crear la cuenta...'` message rather than a clear rate-limit or field message.
- **Suggestion**: Add an explicit `error.response?.status === 429` check (matching `login.vue:93-94`) and fallback to `data?.detail || data?.username?.[0] || data?.numero_identidad?.[0] || data?.numero_telefonico?.[0]`.

#### [Minor] Finding 3 — `GestionReservas.vue` optimistic cancellation item lacks `estado` / `cancelado_por`
- **What**: `confirmarAnulacion()` (`GestionReservas.vue:767-773`) pushes `{ id_reserva, paquete_nombre, fecha_salida, fecha_cancelacion, monto_reembolso: t.monto_total }` without `estado: 'Rechazado'` and `cancelado_por: 'Agencia'`.
- **Where**: `frontend_project/src/components/perfil/GestionReservas.vue:767-773`.
- **Why**: Before `await fetchGestionReservas()` completes on line 785, any render of that optimistic row would fall into the `'CANCELADO POR TURISTA · VER POLÍTICA'` branch instead of `'REEMBOLSO 100%'`.
- **Suggestion**: Include `estado: 'Rechazado', cancelado_por: 'Agencia'` in the `unshift` object.

### Adversarial Challenges & Coverage Gaps
- **[Medium] Runtime Build & E2E Gap**: Vite production compilation (`npm ci && npm run build`) and Django test execution (`python manage.py test autenticacion --noinput`) could not run in this container because `node`, `npm`, and `django` are not installed.
- **Verified Claims**:
  - All 26 M5 files exist, pass `<template>`/`<script>`/HTML tag balance, and resolve all `@/` and relative imports → **PASS** (Python check).
  - Banned strings (`12345`, `info@amazoniaviva.com`, `Simulación`, `verificar-credenciales`, `$45.680.000`, `$28.340.000`, `24h` claims, `Menos de 3 días`, `Más de 30 días`, `Viajero Verificado`, `Verificación legal`, `Perfil verificado`, `300 segundos`, `reverificarRNT`, `roleConfigs`) → **0 matches in all 26 M5 files** → **PASS**.
  - `python3 scripts/versionamiento.py check` → `Versión consistente: 5.28.1` → **PASS**.
  - `git rev-parse main` == `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` → **PASS**.
  - Backend contract parity across all 26 M5 files → **FAIL** on `GestionReservas.vue:393-395,417-420` (Major Finding 1); **PASS** on the other 25 files.

---

## 5. Conclusion

**Verdict: `REQUEST_CHANGES`**

25 of the 26 `M5_auth_legal_mocks` frontend files are cleanly aligned with the backend `P0-09` and `P0-10` contracts. However, `frontend_project/src/components/perfil/GestionReservas.vue` (`lines 393-395, 417-420`) must be updated so tourist cancellations (`monto_reembolso: null`) do not display **`COP 0`** under `'VALOR RESERVA (VER POLÍTICA)'`. After that fix (and optionally addressing Minor Findings 2 & 3), run the CI/Node Vite build and Django tests to certify M5.

---

## 6. Verification Method

1. **After fixing `GestionReservas.vue`**:
   - Inspect `frontend_project/src/components/perfil/GestionReservas.vue:391-422` and verify that when `cancelado.monto_reembolso === null || cancelado.monto_reembolso === undefined`, neither desktop nor mobile renders `COP 0`.
2. **Re-run static checks**:
   ```bash
   python3 scripts/versionamiento.py check
   git rev-parse main  # must equal 8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7
   ```
3. **In CI / Node + Django environment**:
   ```bash
   cd frontend_project && npm ci && npm run build
   python manage.py check
   python manage.py makemigrations --check --dry-run
   DEBUG=false python manage.py check --deploy --tag security --fail-level WARNING
   python manage.py test autenticacion --noinput
   ```
4. **Invalidation Conditions**:
   - `GestionReservas.vue` still displaying `COP 0` when `monto_reembolso` is `null`
   - Any non-zero exit from `npm run build`, `manage.py check`, `makemigrations --check --dry-run`, or `manage.py test autenticacion`
