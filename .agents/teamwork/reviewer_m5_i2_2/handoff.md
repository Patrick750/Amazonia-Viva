# Review & Adversarial Challenge Report — `reviewer_m5_i2_2` (`M5_auth_legal_mocks` Iteration 2 Frontend & Contract Parity)

- **Type**: Hard Handoff (Review Complete)
- **Verdict**: **`APPROVE`**
- **Overall Risk Assessment**: **LOW** (all Iteration 1 Major/Minor findings resolved cleanly; 2 low-impact minor observations documented; Vite/Django runtime execution remains gated on CI/Node+Django environment)
- **Branch**: `docs/mej-005-pagos`
- **Protected Branch (`main`)**: `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (verified untouched)

---

## 1. Observation

### 1.1 Local Checks Executed Directly
1. **Git Branch & Protected `main` Integrity**:
   - `git rev-parse main` → `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (exit `0`).
   - `git branch --show-current` → `docs/mej-005-pagos` (exit `0`).
2. **Versioning Consistency**:
   - `python3 scripts/versionamiento.py check` → `Versión consistente: 5.28.1` (exit `0`).
   - `python3 -m unittest discover -s tests -v` → `Ran 22 tests in 2.632s` / `OK` (exit `0`).
3. **Vue SFC `<template>`/`<script>`/HTML Tag Balance & Import Resolution (26 M5 Frontend Files)**:
   - Verified `<template>`/`<script>` balance, HTML tag balance, and `@/` + relative import resolution across all 26 M5 frontend files including `GestionReservas.vue` and `signup.vue`:
   - Result: `Checked 26 M5 files: ALL_SFC_AND_IMPORT_CHECKS_PASSED` (exit `0`).
4. **Banned / Mock String Grep (`frontend_project/src/` & `autenticacion/`)**:
   - Command: `grep -rnE "12345|info@amazoniaviva\.com|Simulación|verificar-credenciales|\$45\.680\.000|\$28\.340\.000|Cancelación gratuita \(24h\)|Cancelación flexible hasta 24h|Menos de 3 días|Más de 30 días|Viajero Verificado|Verificación legal|Perfil verificado|300 segundos|reverificarRNT|roleConfigs" frontend_project/src/ autenticacion/`
   - Result in `frontend_project/src/`: Only `frontend_project/src/views/liquidacion.vue:1016` (`placeholder="Celular de 10 dígitos (ej. 3001234567)"`, outside M5 scope). **0 matches** across all M5 frontend files.
   - Result in `autenticacion/`: Only test/seed fixtures (`enrich_data.py`, `seed_products.py`) and negative assertions/fixtures in `autenticacion/tests.py` (`3134`, `3266`).
5. **Runtime Tool Availability**:
   - `which node npm` → `which: no node`, `which: no npm` (exit `1`). Node/Vite build (`npm ci && npm run build`) cannot execute locally in this container.

### 1.2 Verified Remediation Code & Backend-Frontend Contract Parity

1. **`frontend_project/src/components/perfil/GestionReservas.vue`** (vs `autenticacion/views.py:2280-2319`):
   - **Desktop cancelaciones (`lines 391-404`)**:
     - Label (`line 393`): `'REEMBOLSO 100%'` when `['Rechazado', 'Reembolso', 'Reembolsado'].includes(cancelado.estado) || ['Agencia', 'Pasarela'].includes(cancelado.cancelado_por)`, otherwise `'REEMBOLSO SEGÚN POLÍTICA'`.
     - Amount (`lines 395-403`): Guarded by `v-if="cancelado.monto_reembolso !== null && cancelado.monto_reembolso !== undefined"`, rendering `COP {{ formatCurrency(cancelado.monto_reembolso) }}` for `0` and positive numeric amounts, and `<span v-else class="font-black text-sm uppercase tracking-wider text-amber-400">Por conciliar</span>` when `null`/`undefined`.
   - **Mobile cancelaciones (`lines 424-437`)**:
     - Label (`line 426`): `'REEMBOLSO 100%'` vs `'CANCELADO POR TURISTA · VER POLÍTICA'`.
     - Amount (`lines 428-436`): Guarded by `v-if="cancelado.monto_reembolso !== null && cancelado.monto_reembolso !== undefined"`, rendering `COP {{ formatCurrency(cancelado.monto_reembolso) }}` for `0` and positive numeric amounts, and `<span v-else class="font-black text-amber-400 text-xs uppercase tracking-wider">Según política</span>` when `null`/`undefined`.
   - **Optimistic `confirmarAnulacion()` (`lines 783-792`)**:
     - `cancelaciones.value.unshift(...)` now sets `estado: 'Rechazado'`, `cancelado_por: 'Agencia'`, `porcentaje_reembolso: 100`, `monto_reembolso: t.monto_total`, matching `GestionLogisticaAgenciaAPIView` (`autenticacion/views.py:2290-2311`) before `await fetchGestionReservas()` (`line 804`) refreshes from the server.

2. **`frontend_project/src/views/signup.vue`** (vs `autenticacion/serializers.py:88-150`, `autenticacion/views.py:81-118`, `autenticacion/throttles.py:9-54`):
   - **`catch (error)` (`lines 284-320`)**:
     - Explicit `error.response?.status === 429` check (`lines 285-286`) setting `errorGeneral.value = 'Demasiados intentos. Espera un minuto e inténtalo de nuevo.'`.
     - Populates all inline field error refs independently (`lines 289-306`): `MensajeErrorTerminos` (`acepta_terminos[0]`), `MensejeErrorEmail` (`email[0]`), `MensejeErrorUsername` (`username[0]`), `MensajeErrorIdentidad` (`numero_identidad[0]`), `MensajeErrorTelefono` (`numero_telefonico[0]`), `MensajeErrorContraseña` (`password[0]`).
     - Populates `errorGeneral.value` (`lines 307-319`) with full fallback chain: `data?.mensaje || data?.error || data?.detail || data?.email?.[0] || data?.username?.[0] || data?.numero_identidad?.[0] || data?.numero_telefonico?.[0] || data?.password?.[0] || data?.acepta_terminos?.[0] || data?.non_field_errors?.[0] || (error.response ? ... : ...)`.

3. **Backend-Frontend Auth Contract Parity (`EmailNotVerifiedError` + `login.vue` + `axios.js` + `throttles.py`)**:
   - `autenticacion/serializers.py:153-163`: `EmailNotVerifiedError.__init__` restores Python `bool` values (`self.detail[key] = value`) after `super().__init__`, keeping `'email_verificado': False` as JSON `false` while retaining flat `'error'` and `'code': 'email_not_verified'` in the HTTP `403` response.
   - `frontend_project/src/views/login.vue:90-94`: Handles `403` with `code === 'email_not_verified'` (`emailNoVerificado.value = true`) and `429` rate limits cleanly.
   - `frontend_project/src/api/axios.js:14-19`: Only intercepts `401` (and skips `login/`, `confirmar-password/`, `token/refresh/`, `auth/`), letting `403` and `429` pass directly to `login.vue` and `signup.vue`.
   - `autenticacion/throttles.py:18`: `elif isinstance(request.data, dict) and request.data.get('email'):` protects `CredentialsThrottle`, `AuthEmailThrottle`, and `RegistroThrottle` against non-dict JSON payloads (`[]`, primitives) across all auth/signup endpoints.

---

## 2. Logic Chain

1. In `GestionReservas.vue:395-403` and `428-436`, using strict inequality `!== null && !== undefined` instead of truthiness (`if (val)`) separates missing/unreconciled tourist refund amounts (`null`/`undefined` → `'Por conciliar'` / `'Según política'`) from legitimate numeric `0` (`0 !== null && 0 !== undefined` is `true` → `formatCurrency(0)` renders `'COP 0'`). This resolves `reviewer_m5_2` Major Finding 1 without introducing a falsy-zero regression.
2. In `GestionReservas.vue:783-792`, adding `estado: 'Rechazado'`, `cancelado_por: 'Agencia'`, and `porcentaje_reembolso: 100` ensures the optimistic cancellation entry matches `GestionLogisticaAgenciaAPIView` (`views.py:2290-2311`) and enters the `'REEMBOLSO 100%'` display branch immediately, resolving Minor Finding 3.
3. In `signup.vue:284-320`, handling `429` before parsing `error.response.data`, assigning all 6 field error refs, and chaining `detail`, `username`, `numero_identidad`, `numero_telefonico`, and `non_field_errors` into `errorGeneral` ensures neither `RegistroThrottle`/`CredentialsThrottle` rate limits nor DRF serializer errors are masked by generic copy, resolving Minor Finding 2.
4. Because `EmailNotVerifiedError` preserves JSON `false` for `email_verificado` without altering the flat DRF error payload (`error`, `code: 'email_not_verified'`) and `axios.js` does not swallow `403` or `429`, frontend and backend auth/legal/cancellation contracts are aligned across all 26 M5 frontend files.

---

## 3. Caveats

1. **Runtime Build & Test Execution Gap (Environment Limit)**: `node` and `npm` (`which: no node`, `which: no npm`) and `django` (established in prior runs) are absent in this container. Consequently, `cd frontend_project && npm ci && npm run build`, `python manage.py check`, `python manage.py makemigrations --check --dry-run`, `DEBUG=false python manage.py check --deploy --tag security --fail-level WARNING`, and `python manage.py test autenticacion --noinput` could not execute locally here and remain required in CI / a Node+Django environment.
2. **Pre-existing Out-of-Scope Item**: `frontend_project/src/views/liquidacion.vue:1016` (`3001234567` placeholder) is outside M5 scope (`M4` / `M6b`).

---

## 4. Adversarial Challenge Analysis

### Challenge Summary
**Overall Risk Assessment**: **LOW** (no blocking defects; two low-severity defensive observations noted below).

### Challenges Tested & Results

| Scenario | Predicted / Verified Behavior | Status |
|---|---|---|
| `cancelado.monto_reembolso === null` (tourist cancellation from `GestionLogisticaAgenciaAPIView`) | `v-if` evaluates `false`; desktop shows `REEMBOLSO SEGÚN POLÍTICA` / `Por conciliar`; mobile shows `CANCELADO POR TURISTA · VER POLÍTICA` / `Según política`. | **PASS** |
| `cancelado.monto_reembolso === undefined` | `v-if` evaluates `false`; renders policy fallback copy instead of `COP 0`. | **PASS** |
| `cancelado.monto_reembolso === 0` (numeric zero) | `0 !== null && 0 !== undefined` is `true`; `formatCurrency(0)` returns `'0'` → renders `COP 0` (not falsy-hidden). | **PASS** |
| `cancelado.monto_reembolso === 150000` (positive) | `v-if` evaluates `true`; renders `COP 150.000`. | **PASS** |
| `confirmarAnulacion()` optimistic item before `fetchGestionReservas()` resolves | Object has `estado: 'Rechazado'`, `cancelado_por: 'Agencia'`, `porcentaje_reembolso: 100`, `monto_reembolso: t.monto_total`; renders `'REEMBOLSO 100%'`. | **PASS** |
| `429` thrown by `api/verificaremail/` inside `validarDatos()` OR by `api/signup/{rol}/` | Both sit inside `registrarCuenta()`'s `try` block (`signup.vue:260-286`); `status === 429` shows `'Demasiados intentos...'` rather than generic failure. | **PASS** |
| `400` from `POST api/signup/{rol}/` with `username`, `numero_identidad`, `numero_telefonico`, `non_field_errors`, or `detail` | All populate `errorGeneral` and matching field refs (`MensejeErrorUsername`, `MensajeErrorIdentidad`, `MensajeErrorTelefono`). | **PASS** |
| `403` from `POST api/login/` for unverified user | `EmailNotVerifiedError` emits `status=403`, JSON `email_verificado: false`, `code: 'email_not_verified'`; `axios.js` passes `403` through; `login.vue:90-92` displays alert + resend button. | **PASS** |

### Non-Blocking Minor Observations
1. **[Low] `signup.vue` Tourist Inline Phone Slot & Organization Length**:
   - In `signup.vue:444-446`, the optional tourist phone input (`#tourist-phone`) does not bind `MensajeErrorTelefono` inline (only the agency/provider `#organization-phone` at `line 482` does), and `#agency-name`/`#company-name` (`lines 454-464`) lacks `maxlength="50"` (matching `Agencia.nombre_agencia` / `Proveedor.nombre_empresa` `max_length=50` in `autenticacion/models.py:47,70`) and `nombre_agencia`/`nombre_empresa` fallback keys in `errorGeneral`. However, `numero_telefonico?.[0]` is still surfaced via `errorGeneral` (`#signup-error`), so no phone/throttle/username/identity errors are masked. This can optionally be polished in `M6b_p1_frontend`.

---

## 5. Conclusion

**Verdict: `APPROVE`**

All Iteration 2 frontend and backend-contract parity fixes (`GestionReservas.vue`, `signup.vue`, `EmailNotVerifiedError`, `throttles.py`) accurately resolve every Major and Minor finding from `reviewer_m5_2/handoff.md` with zero banned strings/mocks, clean SFC/import integrity across all 26 M5 frontend files, consistent `5.28.1` versioning (`22/22` `tests/` passing), and `main` untouched at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`. Proceed to Step d/e/f and run the Node Vite build and Django test suite in CI / a Node+Django environment.

---

## 6. Verification Method

Run locally (verified passing in this review):
```bash
git rev-parse main        # 8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7
git branch --show-current # docs/mej-005-pagos
python3 scripts/versionamiento.py check
python3 -m unittest discover -s tests -v
```

Run in a CI / Node + Django environment before release:
```bash
cd frontend_project && npm ci && npm run build
python manage.py check
python manage.py makemigrations --check --dry-run
DEBUG=false python manage.py check --deploy --tag security --fail-level WARNING
python manage.py test autenticacion --noinput
```

**Invalidation conditions**:
- `git rev-parse main` != `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`
- Any failure in `npm ci && npm run build` or `python manage.py test autenticacion --noinput`
- Any regression displaying `COP 0` for `monto_reembolso: null` in `GestionReservas.vue`
