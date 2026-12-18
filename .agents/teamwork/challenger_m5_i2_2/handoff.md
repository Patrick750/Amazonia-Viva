# Empirical Challenge Handoff — `challenger_m5_i2_2` (`M5_auth_legal_mocks`, Iteration 2 Step d)

- **Type**: Hard Handoff
- **Verdict**: **`CONFIRM`**
- **Branch**: `docs/mej-005-pagos`
- **Protected Branch (`main`)**: `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (verified untouched)
- **Repository Files Modified**: None (`0` files edited; all empirical checks executed inline via `python3 - <<'EOF'`, leaving `0` temp scripts)

---

## 1. Observation

### 1.1 Environment, Git State, Versioning & Unit Tests
1. `git rev-parse main` → `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (exit `0`).
2. `git branch --show-current` → `docs/mej-005-pagos` (exit `0`).
3. `which node npm python3` → `/usr/bin/python3` only (`which: no node`, `which: no npm`, exit `1` for `node`/`npm`).
4. `python3 scripts/versionamiento.py check` → `Versión consistente: 5.28.1` (exit `0`).
5. `python3 -m unittest discover -s tests -v` → `Ran 22 tests in 2.941s` / `OK` (exit `0`).

### 1.2 Empirical Parsing of All 26 M5 Frontend Files + Full `frontend_project/src/` Mock Scan
1. **Location correction observed**: `VistaPerfilPublico.vue` resides at `frontend_project/src/components/perfil/VistaPerfilPublico.vue` (not `frontend_project/src/views/VistaPerfilPublico.vue`). All 26 M5 files exist when using the real path `components/perfil/VistaPerfilPublico.vue`.
2. **SFC / HTML / JS / Import Verification** (custom Python SFC/HTML/JS parser executed across all 26 M5 files):
   - `<template>` and `<script>` block structure, HTML tag balance inside `<template>`, JS delimiter balance (`()`, `[]`, `{}` skipping strings, template literals, comments, regexes), and **123 import statements** (`@/` and relative `./` / `../`) all passed with **0** unresolved imports or syntax/balance errors.
3. **Banned / Mock String Scan**:
   - Initial raw `24h` regex matched Tailwind CSS utility classes (`w-24 h-24` in `perfil-empresa.vue:17`, `carrito.vue:314,459`, `detalle-paquete.vue:419`, `VistaPerfilPublico.vue:143`) and an SVG path segment (`21.324h11.495` in `footer.vue:26`).
   - Re-running with word-boundary / non-CSS regex `(?<![-\w\.])24\s*h(?:oras)?\b` alongside all 13 other banned/mock patterns (`VerificarCredenciales`, `verificar-credenciales`, `datos_gobierno`, `Simulación`, `RNT No. 12345`, `info@amazoniaviva.com`, `roleConfigs`, `$45.680.000`, `$28.340.000`, `Menos de 3 días`, `Más de 30 días`, `Viajero Verificado`, `reverificarRNT`) across **all 90 `.vue`/`.js` files** in `frontend_project/src/` returned:
     `Scanned 90 files in frontend_project/src/` → `ZERO BANNED/MOCK STRINGS ACROSS ALL frontend_project/src/ FILES.` (exit `0`).

### 1.3 Empirical Simulation: `GestionReservas.vue` Cancelaciones (`391-437`, `783-792`, `845`)
1. Verified strict guard `v-if="cancelado.monto_reembolso !== null && cancelado.monto_reembolso !== undefined"` appears in both desktop (`396`) and mobile (`429`) templates.
2. Extracted `confirmarAnulacion()`'s optimistic `cancelaciones.value.unshift(...)` keys (`783-792`) and compared against `GestionLogisticaAgenciaAPIView` (`autenticacion/views.py:2302-2311`):
   - Both sets of keys match identically: `['id_reserva', 'paquete_nombre', 'fecha_salida', 'fecha_cancelacion', 'estado', 'cancelado_por', 'porcentaje_reembolso', 'monto_reembolso']`.
3. Empirical simulation output across all required boundary inputs:
   - `monto_reembolso: null` (tourist cancel from `GestionLogisticaAgenciaAPIView`) → Desktop `'REEMBOLSO SEGÚN POLÍTICA'` / `'Por conciliar'`; Mobile `'CANCELADO POR TURISTA · VER POLÍTICA'` / `'Según política'`.
   - `monto_reembolso: undefined` → Desktop `'Por conciliar'`; Mobile `'Según política'`.
   - `monto_reembolso: 0` → `0 !== null && 0 !== undefined` is `true` → Desktop/Mobile `'COP 0'`.
   - `monto_reembolso: 150000` (Turista) → `'COP 150.000'` under `'REEMBOLSO SEGÚN POLÍTICA'`.
   - Optimistic `confirmarAnulacion()` (`estado: 'Rechazado'`, `cancelado_por: 'Agencia'`, `porcentaje_reembolso: 100`, `monto_reembolso: 150000`) → Desktop/Mobile `'REEMBOLSO 100%'` / `'COP 150.000'`.
4. `actualizarEstadoPedido` (`GestionReservas.vue:843-846`) posts `{ id_detalle: turista.id_detalle, estado: nuevoEstado }` to `/api/proveedor/gestion-logistica/actualizar-estado/` (`views.py:2480-2490`). (Note: pre-existing provider UI button at `line 322` sending `'Entregado'` from `'En Tránsito'` instead of `'Llegó'` is documented in `PROJECT.md:31` under `M6b_p1_frontend`, not an M5 defect.)

### 1.4 Empirical Simulation: `signup.vue:284-320` Error-Handling Matrix
1. Verified template bindings for all 7 error refs (`errorGeneral` 9x, `MensajeErrorTerminos` 8x, `MensejeErrorEmail` 8x, `MensejeErrorUsername` 8x, `MensajeErrorIdentidad` 10x, `MensajeErrorTelefono` 8x, `MensajeErrorContraseña` 12x).
2. Empirical simulation across all 10 matrix cases in `registrarCuenta()`'s `catch (error)`:
   - `429` throttle → `errorGeneral = 'Demasiados intentos. Espera un minuto e inténtalo de nuevo.'`
   - `detail` → `errorGeneral = 'Detalle del servidor.'`
   - `username` → `MensejeErrorUsername` + `errorGeneral` both populated.
   - `numero_identidad` → `MensajeErrorIdentidad` + `errorGeneral` both populated.
   - `numero_telefonico` → `MensajeErrorTelefono` + `errorGeneral` both populated.
   - `email` → `MensejeErrorEmail` + `errorGeneral` both populated.
   - `password` → `MensajeErrorContraseña` + `errorGeneral` both populated.
   - `acepta_terminos` → `MensajeErrorTerminos` + `errorGeneral` both populated.
   - `non_field_errors` → `errorGeneral` populated.
   - Network error (`error.response === undefined`) → `errorGeneral = 'No pudimos conectar con el servicio. Comprueba tu conexión e inténtalo de nuevo.'`
3. Edge case observed (non-blocking, matches `reviewer_m5_i2_2`): `#tourist-phone` (`line 445`) lacks an inline `MensajeErrorTelefono` `<small>` element (still shown in `#signup-error` via `errorGeneral`), and `#agency-name`/`#company-name` (`454-464`) lack `maxlength="50"` / `nombre_agencia`/`nombre_empresa` fallback keys in `errorGeneral`.

### 1.5 Empirical AST Execution & Cross-Contract Parity (`frontend_project/src/**` vs `autenticacion/**`)
1. **AST-Loaded `EmailNotVerifiedError` (`autenticacion/serializers.py:153-163`)**:
   - Executed directly from AST against DRF `APIException` / `ErrorDetail` semantics: `exc.status_code == 403`, `exc.detail['email_verificado'] is False`, and `json.loads(json.dumps(exc.detail))['email_verificado'] is False`.
   - `api/axios.js:16-19` only intercepts `401` (and skips `login/`, `confirmar-password/`, `token/refresh/`, `auth/`), letting `403` and `429` reach `login.vue:90-94`.
2. **AST-Loaded `CredentialsThrottle` (`autenticacion/throttles.py:9-54`)**:
   - Executed directly from AST with `request.data` in `([], "hello", 123, None, True)` and `{"email": "test@example.com"}`: all 5 non-dict payloads pass without `AttributeError`, 6th attempt from same IP throttles cleanly (`False`), and dict `email` buckets properly.
3. **Cross-Contract Endpoint Parity**:
   - `POST /api/login/` (`urls.py:43` ↔ `login.vue:72`, `signup.vue:205`): `{ email, password }` → `{ access, refresh, usuario: { nombre_empresa, nombre_agencia, username, nombre, apellido, email, email_verificado, group } }`; `403` emits `{ error, code: 'email_not_verified', email_verificado: false }`.
   - `POST /api/auth/*` (`urls.py:39-42`, `auth_emails.py:48,84` ↔ `router/index.js:44-57`, `verificar-email.vue:47,76`, `recuperar-password.vue:21`, `restablecer-password.vue:38`, `login.vue:48`, `signup.vue:235`): exact paths, payloads (`token`, `email`, `{ uid, token, new_password, confirm_password }`), and error `code`s (`already_verified`, `token_expired`, `token_invalid`) match.
   - `GET /api/config/legal/` (`urls.py:45`, `views.py:1810-1839` ↔ `useConfigLegal.js:40`): all 8 keys (`razon_social`, `nit`, `rnt`, `correo_soporte`, `correo_privacidad`, `telefono_soporte`, `ciudad`, `politica_cancelacion`) match identically.
   - `PATCH /api/perfil/` (`urls.py:69`, `views.py:1667-1720`, `serializers.py:969-1195` ↔ `InformacionAvanzada.vue:323`, `perfil-empresa.vue:396`, `perfil-turista.vue:215`): field names, regexes (`NIT_RUT_REGEX`, `RNT_REGEX`), read-only/immutability rules, and `documentos_verificados_admin`/`rnt_registrado_at`/`date_joined` fields align.
   - `GET /api/dashboard/stats/` (actual route in `urls.py:68` for `DashboardKPIsView`, rather than `/api/dashboard/kpis/`): `dashboard.vue:151` calls `api/dashboard/stats/?months=...&month=...&year=...`. All 4 Agencia KPI titles and all 6 Proveedor KPI titles match backend `DashboardKPIsView` character-for-character (`Ingresos Totales`, `Tours Vendidos`, `Satisfacción Promedio`, `Reservas Pendientes`; `Total Productos Vendidos`, `Ingresos Totales`, `Productos Activos`, `Pedidos Pendientes`, `Calificación Promedio`, `Total Clientes`).
   - `PATCH /api/mis-reservas/<int:pk>/cancelar/` (actual route/method in `urls.py:76` and `views.py:2064-2096` for `CancelarReservaView`, rather than `POST /api/reservas/<id>/cancelar/`): `mis-reservas.vue:140` calls `axios.patch('api/mis-reservas/' + id + '/cancelar/')`. Cancellation thresholds (`>=30` → 100%, `15-29` → 80%, `7-14` → 40%, `0-6` → 0%) match across `operaciones_pedidos.py:33-47`, `ConfigLegalView`, `useConfigLegal.js`, `mis-reservas.vue`, `terminos.vue`, and `pago.vue`.

---

## 2. Logic Chain

1. From Observations 1.1–1.2, every M5 frontend file parses cleanly with balanced SFC blocks, HTML tags, JS delimiters, resolved imports, and zero mock/banned strings across all 90 files in `frontend_project/src/`.
2. From Observations 1.3–1.4, empirical execution of the exact template/JS expressions in `GestionReservas.vue` and `signup.vue` proves `monto_reembolso: null`/`undefined` renders policy copy while `0` renders `COP 0`, optimistic `confirmarAnulacion()` aligns with `GestionLogisticaAgenciaAPIView`, and all 10 `signup.vue` error cases surface actionable feedback without silent fallback masking.
3. From Observation 1.5, direct AST execution of `EmailNotVerifiedError` and `CredentialsThrottle` combined with route/payload/key comparisons proves backend-frontend contract parity across all 6 M5 contract groups (noting exact live routes `GET /api/dashboard/stats/` and `PATCH /api/mis-reservas/<id>/cancelar/`).

---

## 3. Caveats

1. **Runtime Environment Limit**: `node` and `npm` are not installed in this container (`which: no node`, `which: no npm`), and `django` is absent here as well; therefore `cd frontend_project && npm ci && npm run build` and `python manage.py test autenticacion --noinput` remain unexecuted locally and must run in CI / a Node+Django environment.
2. **Non-Blocking Pre-existing / Carry-Forward Observations (`M6b_p1_frontend`)**:
   - `signup.vue`: `#tourist-phone` (`line 445`) lacks inline `MensajeErrorTelefono` display (error still shown in `#signup-error`), and `#agency-name`/`#company-name` lack `maxlength="50"` and `nombre_agencia`/`nombre_empresa` fallback keys in `errorGeneral`.
   - `GestionReservas.vue:322`: provider UI transition from `'En Tránsito'` directly to `'Entregado'` (vs backend `'Llegó'` intermediate state) is already scoped to `M6b_p1_frontend` (`PROJECT.md:31`).

---

## 4. Conclusion

**Verdict: `CONFIRM`**

Empirical verification independently confirms `worker_m5_i2`'s fixes and `reviewer_m5_i2_2`'s `APPROVE` verdict across all 26 M5 frontend files and backend-frontend contracts, with `main` untouched at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`, `versionamiento.py check` (`5.28.1`) passing, and `22/22` `tests/` unit tests passing. Ready for Step e/f gate sign-off, subject to running `npm ci && npm run build` and `python manage.py test autenticacion --noinput` in a Node+Django/CI environment.

---

## 5. Verification Method

Re-run locally:
```bash
git rev-parse main
git branch --show-current
python3 scripts/versionamiento.py check
python3 -m unittest discover -s tests -v
```

Run in Node + Django / CI environment before final release:
```bash
cd frontend_project && npm ci && npm run build
python manage.py check
python manage.py makemigrations --check --dry-run
DEBUG=false python manage.py check --deploy --tag security --fail-level WARNING
python manage.py test autenticacion --noinput
```

**Invalidation conditions**:
- `git rev-parse main` != `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`.
- Any failure in `npm ci && npm run build` or `python manage.py test autenticacion --noinput`.
- Any banned/mock string match or unresolved import in `frontend_project/src/`.
