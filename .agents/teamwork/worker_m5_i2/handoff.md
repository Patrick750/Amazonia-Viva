# Handoff Report — `worker_m5_i2` (`M5_auth_legal_mocks` Iteration 2 Remediation)

- **Type**: Hard Handoff
- **Branch**: `docs/mej-005-pagos`
- **Protected Branch (`main`)**: `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (verified untouched)

---

## 1. Observation

### 1.1 Changes Applied Across the 5 Owned Files

1. **`autenticacion/serializers.py:153-163`** (`EmailNotVerifiedError`):
   - Added `__init__(self, detail=None, code=None)` calling `super().__init__(detail=detail, code=code)` and restoring `bool` values (`self.detail[key] = value`) when `isinstance(detail, dict)` and `isinstance(value, bool)`.
   - Keeps `'error'` and `'code'` as DRF `ErrorDetail` strings while keeping `'email_verificado'` as Python `False` (`bool`), serializing to JSON `false` instead of `"False"`.

2. **`autenticacion/throttles.py:18`** (`CredentialsThrottle.allow_request`):
   - Replaced `elif request.data.get('email'):` with `elif isinstance(request.data, dict) and request.data.get('email'):`.

3. **`autenticacion/tests.py`**:
   - **`2818-2819`** (`test_login_blocked_until_email_verified_and_allowed_after`): replaced `self.assertFalse(blocked.data['email_verificado'])` with:
     ```python
     self.assertIs(blocked.data['email_verificado'], False)
     self.assertIs(blocked.json()['email_verificado'], False)
     ```
   - **`3052`** (`test_password_reset_confirm_validates_password_blacklists_jwt_and_invalidates_token`): added `IntentosCredenciales.objects.all().delete()` before `replay = self.client.post(...)` to avoid sitting at the exact 5/5 `AuthEmailThrottle` ceiling.
   - **`3109-3112`** (`AuthVerificationAndRecoveryTests`): added `test_auth_throttles_handle_non_dict_json_body_without_500` testing `[]` (`format='json'`) against `/api/login/` and `/api/auth/password-reset/`, asserting `400`.
   - **`3200, 3213, 3225`** (`test_catalogo_proveedor_validado_requires_admin_verification_and_blank_strings_ignored`): changed `prods_blank.data['results']`, `prods_reg.data['results']`, and `prods_verif.data['results']` to `prods_blank.data`, `prods_reg.data`, and `prods_verif.data`.
   - **`3327`** (`test_signup_requires_acepta_terminos_and_persists_timestamp`): added `IntentosCredenciales.objects.all().delete()` inside `with self.subTest(path=path):` so each role subtest gets a fresh `RegistroThrottle` budget.

4. **`frontend_project/src/components/perfil/GestionReservas.vue`**:
   - **`391-404`** (desktop cancelaciones cell): changed fallback label from `'VALOR RESERVA (VER POLÍTICA)'` to `'REEMBOLSO SEGÚN POLÍTICA'`, guarded `COP {{ formatCurrency(cancelado.monto_reembolso) }}` with `v-if="cancelado.monto_reembolso !== null && cancelado.monto_reembolso !== undefined"`, and added `<span v-else ...>Por conciliar</span>`.
   - **`424-437`** (mobile cancelaciones footer): guarded `COP {{ formatCurrency(cancelado.monto_reembolso) }}` with `v-if="cancelado.monto_reembolso !== null && cancelado.monto_reembolso !== undefined"`, and added `<span v-else ...>Según política</span>`.
   - **`783-792`** (`confirmarAnulacion()` optimistic `unshift`): added `estado: 'Rechazado'`, `cancelado_por: 'Agencia'`, `porcentaje_reembolso: 100`.

5. **`frontend_project/src/views/signup.vue:284-320`**:
   - Updated `catch (error)` in `registrarCuenta()` to check `error.response?.status === 429` (`'Demasiados intentos. Espera un minuto e inténtalo de nuevo.'`), populate inline field error refs (`MensajeErrorTerminos`, `MensejeErrorEmail`, `MensejeErrorUsername`, `MensajeErrorIdentidad`, `MensajeErrorTelefono`, `MensajeErrorContraseña`), and surface `data?.detail`, `data?.username?.[0]`, `data?.numero_identidad?.[0]`, `data?.numero_telefonico?.[0]`, and `data?.non_field_errors?.[0]` in `errorGeneral`.

### 1.2 Verification Outputs Observed

- `git rev-parse main` -> `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (exit `0`).
- `git rev-parse --abbrev-ref HEAD` -> `docs/mej-005-pagos`.
- `python3 scripts/versionamiento.py check` -> `Versión consistente: 5.28.1` (exit `0`).
- `python3 -m unittest discover -s tests -v` -> `Ran 22 tests in 2.430s` / `OK` (exit `0`).
- Python `ast.parse` on `autenticacion/serializers.py`, `autenticacion/throttles.py`, `autenticacion/tests.py` -> `AST OK` for all 3 files; regex check `prods_[^.\s]+\.data\['results'\]` -> `prods_*.data[results] count: 0` (exit `0`).
- Vue SFC `<template>` HTML tag balance + `<script>` check on `GestionReservas.vue` and `signup.vue` -> `Vue SFC OK` for both (exit `0`).
- Standalone Python AST-loaded simulation tests:
  - `EmailNotVerifiedError` loaded directly from `autenticacion/serializers.py` against a DRF `APIException` / `_get_error_details` / `ErrorDetail` stub -> `exc.detail['email_verificado'] is False`, `json.loads(json.dumps(exc.detail))['email_verificado'] is False` (`EmailNotVerifiedError simulation PASS`).
  - `CredentialsThrottle` loaded directly from `autenticacion/throttles.py` against stubbed Django/DRF primitives with `request.data` in `([], 'hello', 123, None, True)` -> `CredentialsThrottle non-dict simulation PASS`.
- `which python3 django-admin node npm` -> `/usr/bin/python3` only (`django-admin`, `node`, `npm` absent in this container).

---

## 2. Logic Chain

1. From `explorer_m5_i2_1` and Observation 1.1(1), stock DRF `APIException.__init__` coerces `False` to `ErrorDetail('False')`, which is truthy in Python and serializes as `"False"`. Restoring `bool` values in `EmailNotVerifiedError.__init__` ensures `self.detail['email_verificado']` remains Python `False`, which satisfies both `self.assertIs(blocked.data['email_verificado'], False)` and `self.assertIs(blocked.json()['email_verificado'], False)` while keeping DRF's default `exception_handler` response flat for `login.vue`.
2. From `explorer_m5_i2_1` and Observation 1.1(2), guarding `CredentialsThrottle.allow_request` with `isinstance(request.data, dict)` prevents `AttributeError` (HTTP `500`) on non-dict JSON bodies (`[]`, primitives) while preserving `dict` and Django `QueryDict` (`isinstance(QueryDict, dict)` is `True`) email throttling.
3. From `explorer_m5_i2_2` and Observation 1.1(3), removing `['results']` from `prods_*.data` aligns `LegalVerificationRemovalTests` with `CatalogoProductos.get` returning a `list`, clearing `IntentosCredenciales` prevents `AuthEmailThrottle` (5/5) and `RegistroThrottle` (9/10) fragility, and the new `test_auth_throttles_handle_non_dict_json_body_without_500` covers the throttle guard.
4. From `explorer_m5_i2_3` and Observation 1.1(4)-(5), guarding `monto_reembolso !== null && monto_reembolso !== undefined` in `GestionReservas.vue` eliminates misleading `COP 0` displays for tourist cancellations, adding `estado: 'Rechazado'`, `cancelado_por: 'Agencia'`, and `porcentaje_reembolso: 100` fixes the optimistic `unshift` classification, and updating `signup.vue`'s `catch` block prevents silent fallback masking of HTTP `429` or DRF field errors.

---

## 3. Caveats

- **Runtime environment limits**: `django`, `node`, and `npm` are not installed in this container, so `python manage.py check`, `python manage.py makemigrations --check --dry-run`, `python manage.py test autenticacion --noinput`, and `cd frontend_project && npm ci && npm run build` could not run here and must be executed in CI / a Django + Node environment.
- **Unrelated workspace state**: Branch `docs/mej-005-pagos` already had uncommitted changes from earlier milestone work; `worker_m5_i2` modified only the 5 assigned files and left `main` untouched at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`.

---

## 4. Conclusion

All Iteration 2 remediation fixes for `M5_auth_legal_mocks` (`reviewer_m5_1` & `reviewer_m5_2`) have been applied cleanly across the 5 owned files and passed all local static, unit-test, SFC balance, version-consistency, and Python AST simulation checks.

---

## 5. Verification Method

Run locally (already verified passing):
```bash
git rev-parse main
python3 scripts/versionamiento.py check
python3 -m unittest discover -s tests -v
python3 -c "import ast; [ast.parse(open(f).read()) for f in ['autenticacion/serializers.py', 'autenticacion/throttles.py', 'autenticacion/tests.py']]"
```

Run in a Django + Node environment before merge:
```bash
python manage.py check
python manage.py makemigrations --check --dry-run
DEBUG=false python manage.py check --deploy --tag security --fail-level WARNING
python manage.py test autenticacion --noinput
cd frontend_project && npm ci && npm run build
```

**Invalidation conditions**:
- `git rev-parse main` != `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`.
- Any failure in `python manage.py test autenticacion --noinput` or `npm run build`.
- `blocked.data['email_verificado']` or `blocked.json()['email_verificado']` not strictly `False`.
- Any occurrence of `prods_*.data['results']` in `autenticacion/tests.py`.
