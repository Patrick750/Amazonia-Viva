# Handoff Report — `reviewer_m5_i2_1` (`M5_auth_legal_mocks` Iteration 2 Backend Review & Adversarial Critique)

- **Type**: Hard Handoff
- **Verdict**: **`APPROVE`**
- **Overall Adversarial Risk Assessment**: **LOW** (for M5 code correctness; **HIGH** residual environment caveat solely because Django is absent in this container and `manage.py test` must run in CI/Django runtime before final certification)
- **Branch Reviewed**: `docs/mej-005-pagos`
- **Protected Branch (`main`)**: Untouched at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`

---

## 1. Observation

### 1.1 Environment & Local Check Outputs (Executed Directly)
- `git rev-parse main`: `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (exit `0`).
- `git branch --show-current`: `docs/mej-005-pagos` (exit `0`).
- `python3 scripts/versionamiento.py check`: `Versión consistente: 5.28.1` (exit `0`).
- `python3 -m unittest discover -s tests -v`: `Ran 22 tests in 2.671s` — `OK` (exit `0`).
- Python `ast.parse` across `amazoniaviva/` + `autenticacion/`: `AST_OK: 74 Python files parsed cleanly` (exit `0`).
- `python3 manage.py check`: failed with `ModuleNotFoundError: No module named 'django'` (Django runtime is not installed in this container).
- `grep -rn "prods_.*\.data\['results'\]" autenticacion/`: `NO_RESULTS_INDEX_FOUND` (0 occurrences).
- `grep -rnE "VerificarCredenciales|verificar-credenciales|datos_gobierno|time\.sleep|RNT No\. 12345|info@amazoniaviva\.com" autenticacion/ amazoniaviva/`: only `autenticacion/tests.py:3128, 3130, 3134` (which explicitly assert removal of `datos_gobierno.json`, `VerificarCredenciales`, and `/api/verificar-credenciales/`).
- Standalone AST-loaded Python simulations executed against `autenticacion/serializers.py` (`EmailNotVerifiedError`) and `autenticacion/throttles.py` (`CredentialsThrottle`):
  - `EmailNotVerifiedError({'error': ..., 'code': 'email_not_verified', 'email_verificado': False})` under a DRF `APIException`/`_get_error_details`/`ErrorDetail` stub produced `exc.detail['email_verificado'] is False`, `isinstance(..., bool)` True, `ErrorDetail` preserved on `'error'` and `'code'`, and `json.loads(json.dumps(exc.detail))['email_verificado'] is False`.
  - `CredentialsThrottle` tested against `[]`, `'hello'`, `123`, `None`, `True`, `False` across distinct IPs returned `True` without `AttributeError`, and tested against `QueryDict({'email': ' Test@Example.com '})` + `dict({'email': 'test@example.com'})` across 6 distinct IPs allowed 5 and blocked the 6th (`False`).

### 1.2 Verified Iteration 2 Remediations
1. **`EmailNotVerifiedError` & `SerializersLogin` (`autenticacion/serializers.py:153-201`)**:
   - Lines `153-163`:
     ```python
     class EmailNotVerifiedError(APIException):
         status_code = 403
         default_code = 'email_not_verified'
         default_detail = 'Debes verificar tu correo electrónico antes de iniciar sesión.'

         def __init__(self, detail=None, code=None):
             super().__init__(detail=detail, code=code)
             if isinstance(detail, dict):
                 for key, value in detail.items():
                     if isinstance(value, bool):
                         self.detail[key] = value
     ```
   - Lines `167-182`: `SerializersLogin.validate` normalizes email case-insensitively (`169-173`), executes `data = super().validate(attrs)` (`175`) **first** (preserving `401` on invalid credentials or inactive accounts), and only then checks `EMAIL_VERIFICATION_REQUIRED` and `not self.user.email_verificado` (`177`), raising `EmailNotVerifiedError` (`403`) with `'email_verificado': False`.
2. **`CredentialsThrottle.allow_request` (`autenticacion/throttles.py:14-34`)**:
   - Line `18`: `elif isinstance(request.data, dict) and request.data.get('email'):` safely guards non-dict `request.data` (`[]`, primitives, `None`) while preserving `dict` and Django `QueryDict` (subclass of `MultiValueDict(dict)`) email throttling.
3. **`autenticacion/tests.py` Fixes & Coverage**:
   - Lines `2816-2819`: `self.assertEqual(blocked.status_code, 403)`, `self.assertEqual(blocked.data['code'], 'email_not_verified')`, `self.assertIs(blocked.data['email_verificado'], False)`, `self.assertIs(blocked.json()['email_verificado'], False)`.
   - Lines `3200, 3213, 3225`: `prods_blank.data`, `prods_reg.data`, and `prods_verif.data` are iterated directly as lists, matching `CatalogoProductos.get` (`autenticacion/views.py:1073`: `return Response(resultado)`).
   - Line `3052`: `IntentosCredenciales.objects.all().delete()` added before `replay` in `test_password_reset_confirm_validates_password_blacklists_jwt_and_invalidates_token` (preventing 5/5 `AuthEmailThrottle` collision).
   - Line `3327`: `IntentosCredenciales.objects.all().delete()` added per `subTest(path=path)` in `test_signup_requires_acepta_terminos_and_persists_timestamp` (preventing `RegistroThrottle` exhaustion across the 3 roles × 3 payloads).
   - Lines `3109-3112`: `test_auth_throttles_handle_non_dict_json_body_without_500` sends `[]` (`format='json'`) to `/api/login/` and `/api/auth/password-reset/` and asserts `400`.
4. **Migration `0022`, Models, Settings & `.env.example` Consistency**:
   - `autenticacion/migrations/0022_usuario_verificacion_terminos_docs.py:1-87` depends on `0021_venta_envio_campos`, mirrors `UsuarioManager` on `usuario`/`agencia`/`proveedor`/`turista`, adds all 6 fields + `idx_usuario_email_verificado` matching `autenticacion/models.py:10-76`, and backfills `email_verificado=True` via `RunPython`.
   - `amazoniaviva/settings.py:25-63` and `.env.example:15-32` remain consistent without hardcoded fake RNT/email defaults.

---

## 2. Logic Chain
1. From Observation 1.2(1), `EmailNotVerifiedError.__init__` restores Python `bool` values after DRF `APIException.__init__` wraps `detail` via `_get_error_details`, ensuring `self.detail['email_verificado']` is Python `False` (`bool`). Because DRF's default `exception_handler` passes `exc.detail` directly to `Response(data, status=403)` and DRF's `JSONEncoder` serializes `False` as JSON `false`, both `blocked.data['email_verificado'] is False` and `blocked.json()['email_verificado'] is False` hold, while `super().validate(attrs)` at `serializers.py:175` preserves `401` on wrong passwords or inactive users.
2. From Observation 1.2(2), checking `isinstance(request.data, dict)` in `autenticacion/throttles.py:18` eliminates `AttributeError` on non-dict `request.data` while still matching `dict` and Django `QueryDict` (a `dict` subclass). Combined with DRF serializer validation in `Login`, `Registro*`, and the 4 `/api/auth/*` endpoints, non-dict JSON payloads (`[]`) now cleanly return `400`.
3. From Observation 1.2(3), removing `['results']` from `prods_*.data` aligns `LegalVerificationRemovalTests` with `CatalogoProductos.get` (`list`), and clearing `IntentosCredenciales` in `tests.py:3052, 3327` keeps all `AuthVerificationAndRecoveryTests` and `ConfigLegalAndCancellationTests` methods strictly within `AuthEmailThrottle` (`5/min`), `CredentialsThrottle` (`5/min`), and `RegistroThrottle` (`10/min`) limits.
4. No integrity violations (hardcoded outputs, facade implementations, fabricated logs) were found; `worker_m5_i2` accurately reported the absence of `django`, `node`, and `npm` in the container.

---

## 3. Review Summary

**Verdict**: **`APPROVE`**

### Findings

#### [Minor — M6a Carry-Forward, Non-Blocking for M5] Legacy `VerificarEmail` and `ConfirmarPasswordView` call `request.data.get(...)` without `isinstance(request.data, dict)`
- **What**: `VerificarEmail.post` (`autenticacion/views.py:126`) and `ConfirmarPasswordView.post` (`autenticacion/views.py:1849`) both use `throttle_classes = [CredentialsThrottle]` and call `request.data.get(...)` directly without serializer validation or an `isinstance(request.data, dict)` check.
- **Where**: `autenticacion/views.py:120-128` (`VerificarEmail`) and `autenticacion/views.py:1841-1849` (`ConfirmarPasswordView`).
- **Why**: Now that `CredentialsThrottle` handles `[]` without crashing, a `POST` with JSON `[]` to `/api/verificaremail/` (unauthenticated) or `/api/confirmar-password/` (authenticated) passes the throttle and raises `AttributeError` (`500`) inside the view body. All new/remediated M5 endpoints (`Login`, `Registro*`, `/api/auth/*`) use DRF serializers and return `400` safely.
- **Suggestion**: Track as a minor `P1` hardening item in `M6a_p1_backend_ops` (return `400` when `not isinstance(request.data, dict)` in `VerificarEmail` and `ConfirmarPasswordView`).

### Verified Claims (`worker_m5_i2/handoff.md`)
- `EmailNotVerifiedError` preserves `bool` `False` while keeping `ErrorDetail` strings on `error`/`code` → verified via source inspection (`serializers.py:153-163`) + AST simulation → **PASS**.
- `CredentialsThrottle.allow_request` guards non-dict `request.data` while preserving `dict`/`QueryDict` email throttling → verified via source inspection (`throttles.py:18`) + AST simulation → **PASS**.
- `autenticacion/tests.py` fixes (`assertIs(..., False)` at `2818-2819`, `prods_*.data` list access at `3200/3213/3225`, `IntentosCredenciales` cleanup at `3052/3327`, non-dict throttle test at `3109-3112`) → verified via file inspection + grep + throttle budget audit across all test methods → **PASS**.
- `git rev-parse main == 8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`, branch `docs/mej-005-pagos`, `versionamiento.py check` (`5.28.1`), `tests/` unittest (`22/22 OK`), and 74-file `ast.parse` → verified by direct execution → **PASS**.

### Coverage Gaps & Unverified Items
- **`python manage.py check` / `makemigrations --check --dry-run` / `check --deploy --tag security --fail-level WARNING` / `python manage.py test autenticacion --noinput`** — **risk level: HIGH (environment)** — Django is not installed in this sandbox (`ModuleNotFoundError: No module named 'django'`). Must be executed in CI / Django runtime before closing `M7_validation_certification`.

---

## 4. Adversarial Challenge Report

**Overall Risk Assessment**: **LOW** for M5 code changes (all Iteration 1 deterministic failures eliminated); **HIGH** runtime verification caveat until Django suite executes in CI.

### Challenges
1. **[Low] Challenge 1 — `EmailNotVerifiedError` Instantiation Modes & Non-Bool `dict` Values**
   - **Assumption challenged**: `EmailNotVerifiedError.__init__` only handles `detail` dicts cleanly without breaking `default_detail` or DRF `ErrorDetail` attributes (`get_codes()`, `get_full_details()`).
   - **Attack scenario**: Calling `EmailNotVerifiedError()` with `detail=None`, or with nested dicts/bools, or DRF calling `exc.get_full_details()`.
   - **Blast radius**: If `detail=None`, `isinstance(detail, dict)` is `False`, so `super().__init__` handles `default_detail` normally. For flat dict at `serializers.py:178`, `self.detail` has `ErrorDetail` on `'error'`/`'code'` and `False` on `'email_verificado'`. Note that DRF's `APIException.get_full_details()` calls `ErrorDetail` / `_get_error_details` helper recursively only if invoked manually (default `exception_handler` uses `exc.detail`, not `get_full_details()`).
   - **Mitigation**: Adequate as implemented for M5.

2. **[Low] Challenge 2 — Non-Dict JSON Payloads Across All `CredentialsThrottle` Endpoints**
   - **Assumption challenged**: Fixing `CredentialsThrottle.allow_request` prevents all `500`s on throttled auth endpoints when receiving `[]`.
   - **Attack scenario**: Unauthenticated `POST /api/verificaremail/` with body `[]` (`Content-Type: application/json`) passes `CredentialsThrottle.allow_request` and triggers `request.data.get('email')` at `autenticacion/views.py:126` -> `500 AttributeError`. Same for authenticated `POST /api/confirmar-password/` at `autenticacion/views.py:1849`.
   - **Blast radius**: Unhandled 500 on malformed JSON array payload to those two legacy endpoints (no data leak or auth bypass, just noisy 500).
   - **Mitigation**: Guard `if not isinstance(request.data, dict): return Response(..., status=400)` in `VerificarEmail` and `ConfirmarPasswordView` during `M6a_p1_backend_ops`.

3. **[Low] Challenge 3 — `TestCase` Throttle Budget Across `AuthVerificationAndRecoveryTests` & `ConfigLegalAndCancellationTests`**
   - **Assumption challenged**: No test method in `autenticacion/tests.py` exceeds `AuthEmailThrottle` (`5/min`), `CredentialsThrottle` (`5/min`), or `RegistroThrottle` (`10/min`) before its intentional 429 assertion.
   - **Attack scenario**: Summing requests per throttle class per test method (`TestCase` rolls back `IntentosCredenciales` between methods).
   - **Blast radius**: Checked all 10 test methods in `AuthVerificationAndRecoveryTests` and `ConfigLegalAndCancellationTests`: max non-reset requests in any method is `4/5` (`test_verification_token_single_use_invalid_and_expired`, `test_resend_verification_non_enumeration_cooldown_and_throttle` before explicit `delete()`, and `test_password_reset_confirm_validates_password_blacklists_jwt_and_invalidates_token` before explicit `delete()` at line `3052`) and `4/10` (`test_signup_creates_unverified_user_and_sends_verification_email`).
   - **Mitigation**: Verified safe (`PASS` by static count).

### Stress Test Results
- `EmailNotVerifiedError` AST simulation (`email_verificado=False`, `json.dumps` round-trip, `detail=None`) → `PASS`.
- `CredentialsThrottle` AST simulation (`[]`, `'hello'`, `123`, `None`, `True`, `False`, `QueryDict`, `dict`, 6th-attempt throttle) → `PASS`.
- All `AuthVerificationAndRecoveryTests` & `ConfigLegalAndCancellationTests` throttle counts → `PASS` (static audit).
- `tests/` unittest suite (22 tests) & `versionamiento.py check` → `PASS` (live execution).

### Unchallenged Areas
- Live execution of `manage.py check`, `makemigrations --check --dry-run`, `check --deploy`, and `manage.py test autenticacion --noinput` (blocked by missing `django` package in container).

---

## 5. Caveats
- No repository source or test files were modified during this review; `main` remains untouched at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` and active branch remains `docs/mej-005-pagos`.
- `django` is not installed in this environment, so `EmailNotVerifiedError` and `CredentialsThrottle` runtime behavior was verified via AST-loaded Python simulations + source trace, and Django's full test suite remains pending execution in CI / Django runtime.

---

## 6. Conclusion
**Verdict: `APPROVE`**. All Iteration 1 defects (`reviewer_m5_1/handoff.md` Findings 1–4) are cleanly resolved in `autenticacion/serializers.py`, `autenticacion/throttles.py`, and `autenticacion/tests.py`, migration `0022` and `P0-09`/`P0-10` backend contracts are sound, and all locally runnable validations pass. One minor legacy finding (`VerificarEmail` and `ConfirmarPasswordView` calling `request.data.get` without `isinstance(request.data, dict)`) is documented as a non-blocking carry-forward for `M6a_p1_backend_ops`.

---

## 7. Verification Method
Run in CI or any environment with Django 6.0.2 + project dependencies installed:
```bash
git rev-parse main  # must equal 8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7
git branch --show-current  # must equal docs/mej-005-pagos
python3 scripts/versionamiento.py check
python3 -m unittest discover -s tests -v
python manage.py check
python manage.py makemigrations --check --dry-run
DEBUG=false python manage.py check --deploy --tag security --fail-level WARNING
python manage.py test autenticacion --noinput
```

**Invalidation conditions**:
- `git rev-parse main` != `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`.
- Any failure in `python manage.py check`, `makemigrations --check --dry-run`, or `python manage.py test autenticacion --noinput`.
