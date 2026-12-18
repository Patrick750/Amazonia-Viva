# Handoff Report — `challenger_m5_i2_1` (`M5_auth_legal_mocks` Iteration 2 Empirical Backend Verification)

- **Type**: Hard Handoff
- **Verdict**: **`CONFIRM`**
- **Branch**: `docs/mej-005-pagos`
- **Protected Branch (`main`)**: `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (untouched)
- **Timestamp**: `2026-12-10T19:57:50Z`

---

## 1. Observation

### 1.1 Repository & Environment Checks (Executed Directly)

| Check | Command | Output / Result | Exit |
|---|---|---|---|
| Protected branch SHA | `git rev-parse main` | `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` | `0` |
| Active branch | `git branch --show-current` | `docs/mej-005-pagos` | `0` |
| Versioning consistency | `python3 scripts/versionamiento.py check` | `Versión consistente: 5.28.1` | `0` |
| Repository unit tests | `python3 -m unittest discover -s tests -v` | `Ran 22 tests in 3.193s` — `OK` | `0` |
| Django / DRF availability | `python3 -c "import importlib.util; print('django:', importlib.util.find_spec('django')); print('rest_framework:', importlib.util.find_spec('rest_framework'))"` | `django: None` / `rest_framework: None` | `0` |
| Owned backend diff scope | `git diff --name-only autenticacion/serializers.py autenticacion/throttles.py autenticacion/tests.py` | `autenticacion/serializers.py`, `autenticacion/tests.py`, `autenticacion/throttles.py` (no files altered by challenger) | `0` |

### 1.2 Empirical Verification Harness Outputs (Executed Directly Against Repo Source via AST/SQLite/DRF-Stub Harnesses)

1. **`EmailNotVerifiedError` & `SerializersLogin.validate` (`autenticacion/serializers.py:153-201`)**:
   - Compiled `EmailNotVerifiedError` AST directly from `autenticacion/serializers.py` against faithful DRF `ErrorDetail(str)`, `_get_error_details`, `_get_codes`, `APIException`, and `json.dumps` (`JSONRenderer` semantics).
   - Observed:
     - `EmailNotVerifiedError()` (`detail=None`): `status_code == 403`, `isinstance(detail, ErrorDetail)` True, `detail.code == 'email_not_verified'`.
     - `EmailNotVerifiedError({'error': 'Debes verificar...', 'code': 'email_not_verified', 'email_verificado': False})`: `type(exc.detail['email_verificado']) is bool` and `exc.detail['email_verificado'] is False`; `error` and `code` remain `ErrorDetail` with `code='email_not_verified'`; `json.dumps` output `{"error": "...", "code": "email_not_verified", "email_verificado": false}` parses back to Python `False` (`bool`).
     - AST line-order check on `SerializersLogin.validate`: `super().validate(attrs)` at line `175` strictly precedes `raise EmailNotVerifiedError(...)` at line `178`, preserving `401` on invalid credentials or inactive users.

2. **`CredentialsThrottle.allow_request`, `AuthEmailThrottle`, `RegistroThrottle` (`autenticacion/throttles.py:9-54`)**:
   - Compiled `autenticacion/throttles.py` against an in-memory SQLite-backed `IntentosCredenciales` store, `transaction.atomic()`, `timezone.now()`, `BaseThrottle`, and a `QueryDict`-like `dict` subclass (`FakeQueryDict(dict)`).
   - Observed:
     - Non-dict `request.data` payloads `[]`, `'string'`, `123`, `None`, `True`, `False` across distinct IPs all returned `True` without `AttributeError`.
     - Email normalization across mixed `FakeQueryDict({'email': ' Test@Example.COM '})` and `dict({'email': 'test@example.com'})` over 6 distinct IPs returned `[True, True, True, True, True, False]`.
     - IP-only `CredentialsThrottle` over 6 calls returned `[True, True, True, True, True, False]`, and reset to `True` after advancing clock `+61s` (`wait() == 60`).
     - `AuthEmailThrottle` (`scope_prefix='auth_email:'`, `max_attempts=5`) returned `[True]*5 + [False]`; `RegistroThrottle` (`scope_prefix='registro:'`, `max_attempts=10`) returned `[True]*10 + [False]` independently of `CredentialsThrottle`.

3. **`autenticacion/tests.py` M5 Suite AST & Throttle Budget Audit (`autenticacion/tests.py:2696-3439`)**:
   - Regex check `prods_[^.\s]+\.data\['results'\]`: `0` matches across `autenticacion/tests.py`; `prods_blank.data`, `prods_reg.data`, `prods_verif.data` iterate as lists (`3200, 3213, 3225`), while `tours_blank.data['results']`, `tours_reg.data['results']`, `tours_verif.data['results']` (`3194, 3208, 3221`) match `CatalogoTours` pagination.
   - `test_login_blocked_until_email_verified_and_allowed_after` (`2818-2819`) explicitly asserts both `self.assertIs(blocked.data['email_verificado'], False)` and `self.assertIs(blocked.json()['email_verificado'], False)`.
   - Per-method AST throttle budget audit across all 18 test methods in `AuthVerificationAndRecoveryTests` (10 methods), `LegalVerificationRemovalTests` (4 methods), and `ConfigLegalAndCancellationTests` (4 methods), accounting for `IntentosCredenciales.objects.all().delete()` resets (`2923, 2994, 3052, 3327`):
     - `test_signup_creates_unverified_user_and_sends_verification_email`: `{'RegistroThrottle': 4, 'CredentialsThrottle': 1, 'AuthEmailThrottle': 0}`
     - `test_login_blocked_until_email_verified_and_allowed_after`: `{'RegistroThrottle': 1, 'CredentialsThrottle': 3, 'AuthEmailThrottle': 1}`
     - `test_verification_token_single_use_invalid_and_expired`: `{'RegistroThrottle': 1, 'CredentialsThrottle': 0, 'AuthEmailThrottle': 4}`
     - `test_resend_verification_non_enumeration_cooldown_and_throttle`: `{'RegistroThrottle': 1, 'CredentialsThrottle': 0, 'AuthEmailThrottle': 6}` (intentional `429` on 6th call after `delete()` at `2923`)
     - `test_email_verification_flag_disabled_allows_immediate_login`: `{'RegistroThrottle': 1, 'CredentialsThrottle': 1, 'AuthEmailThrottle': 0}`
     - `test_password_reset_request_non_enumeration_and_sends_email`: `{'RegistroThrottle': 0, 'CredentialsThrottle': 0, 'AuthEmailThrottle': 6}` (intentional `429` on 6th call after `delete()` at `2994`)
     - `test_password_reset_confirm_validates_password_blacklists_jwt_and_invalidates_token`: `{'RegistroThrottle': 0, 'CredentialsThrottle': 2, 'AuthEmailThrottle': 4}` (reset at `3052` before `replay`)
     - `test_password_reset_confirm_rejects_invalid_or_expired_token`: `{'RegistroThrottle': 0, 'CredentialsThrottle': 0, 'AuthEmailThrottle': 3}`
     - `test_create_superuser_sets_email_verificado_true`: `{0, 0, 0}`
     - `test_auth_throttles_handle_non_dict_json_body_without_500`: `{'RegistroThrottle': 0, 'CredentialsThrottle': 1, 'AuthEmailThrottle': 1}`
     - `ConfigLegalAndCancellationTests.test_signup_requires_acepta_terminos_and_persists_timestamp`: `{'RegistroThrottle': 3, 'CredentialsThrottle': 0, 'AuthEmailThrottle': 0}` (per `subTest` after `delete()` at `3327`)
     - All remaining 7 methods in `LegalVerificationRemovalTests` / `ConfigLegalAndCancellationTests`: `{0, 0, 0}`.

4. **`calcular_politica_cancelacion_tour` (`autenticacion/operaciones_pedidos.py:12-61`) & `ConfigLegalView` (`autenticacion/views.py:1810-1839`)**:
   - Compiled `calcular_politica_cancelacion_tour` AST directly from `autenticacion/operaciones_pedidos.py`.
   - Observed boundary results with `precio_total=Decimal('200.50')`:
     - `30` days → `100%` (`Decimal('200.50')`)
     - `29` days → `80%` (`Decimal('160.40')`)
     - `15` days → `80%` (`Decimal('160.40')`)
     - `14` days → `40%` (`Decimal('80.20')`)
     - `7` days → `40%` (`Decimal('80.20')`)
     - `6` days → `0%` (`Decimal('0.00')`)
     - `0` days → `0%` (`Decimal('0.00')`)
     - `-1` days → raises `ValidationError`
     - `agencia=True` at `0` days → `100%` (`Decimal('200.50')`)
   - Verified `ConfigLegalView.get` (`autenticacion/views.py:1825-1830`) exposes identical tiers (`min_dias`: `30/15/7/0`, `porcentaje`: `100/80/40/0`).

5. **`CatalogoTours` / `CatalogoProductos` SQL & Legal Doc Regexes / 30-Day RNT Lock (`autenticacion/views.py:859-885, 1017-1030`; `autenticacion/serializers.py:14-22, 969-1153`)**:
   - Extracted raw SQL queries from `CatalogoTours.get` and `CatalogoProductos.get` via AST and executed them against an in-memory SQLite3 schema (`%s` → `?`).
   - Observed `(proveedor_validado, documentacion_registrada)`:
     - Blank/whitespace docs (`''`, `'   '`, `NULL`) with `documentos_verificados_admin=0` → `(False, False)` for both tours and products.
     - Registered NIT (`'901888777-2'`) with `documentos_verificados_admin=0` → `(False, True)` for both tours and products.
     - `documentos_verificados_admin=1` → `(True, True)` for both tours and products.
   - Executed `NIT_RUT_REGEX`, `RNT_REGEX`, `_normalizar_doc_legal`, and `AgenciaPerfilSerializer` / `ProveedorPerfilSerializer` validators:
     - Blank normalization `'   '` → `None`; `' 901888777-2 '` → `'901888777-2'`.
     - `NIT_RUT_REGEX` accepts `123456`, `900111222`, `901888777-2`, `123456789012-9`; rejects `12345`, `1234567890123`, `ABC-1`, `901888777-`, `901888777-12`, `901.888.777`.
     - `RNT_REGEX` accepts `1234`, `78452`, `1234567890`; rejects `123`, `12345678901`, `RNT-123`, `78452-1`.
     - 30-day RNT lock (`ahora <= limite_edicion`): blocked at exact 30-day boundary and when `rnt_registrado_at=None` with `date_joined` 10 days ago; allowed at 31 days (`rnt_registrado_at` updated to `now`); deletion (`None`) blocked even after 31 days; NIT/RUT immutability enforced on both `AgenciaPerfilSerializer` and `ProveedorPerfilSerializer`.

6. **Empirical Reproduction of `reviewer_m5_i2_1`'s Non-Blocking Carry-Forward**:
   - Executed `VerificarEmail.post` (`autenticacion/views.py:125-128`) AST with `request.data = []` → raised `AttributeError: 'list' object has no attribute 'get'`. Confirmed this is a legacy endpoint outside M5's new/remediated endpoints and already logged as a minor `M6a_p1_backend_ops` carry-forward.

---

## 2. Logic Chain

1. Observation 1.2(1) empirically confirms `EmailNotVerifiedError` resolves the DRF `ErrorDetail('False')` serialization bug while preserving `ErrorDetail` metadata and `401`-before-`403` ordering in `SerializersLogin.validate`.
2. Observation 1.2(2) empirically confirms `CredentialsThrottle.allow_request` safely handles non-dict JSON payloads (`[]`, primitives, `None`, `bool`), treats `dict` and `QueryDict` identically, and enforces exact 5/6 (`CredentialsThrottle`, `AuthEmailThrottle`) and 10/11 (`RegistroThrottle`) limits across isolated scopes.
3. Observation 1.2(3) empirically confirms `autenticacion/tests.py` has zero remaining `prods_*.data['results']` mismatches, tests strict boolean `False` on both `blocked.data` and `blocked.json()`, and keeps all 18 M5 test methods strictly within throttle limits prior to intentional `429` checks.
4. Observation 1.2(4) and 1.2(5) empirically confirm `calcular_politica_cancelacion_tour`, `CatalogoTours`/`CatalogoProductos` SQL verification flags, and `AgenciaPerfilSerializer`/`ProveedorPerfilSerializer` legal validation/immutability rules operate accurately across boundary and adversarial inputs.
5. Observation 1.1 confirms `main` is untouched at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`, `docs/mej-005-pagos` is active, versioning is consistent (`5.28.1`), and all 22 runnable `tests/` unit tests pass, with only the missing container `django`/`rest_framework` packages preventing live Django test execution here.

---

## 3. Caveats

- `django` and `rest_framework` are not installed in this container (`find_spec` returned `None`), so `python manage.py check`, `python manage.py makemigrations --check --dry-run`, `DEBUG=false python manage.py check --deploy --tag security --fail-level WARNING`, and `python manage.py test autenticacion --noinput` could not execute locally and remain required in CI / Django runtime before closing `M7_validation_certification`.
- No repository source or test files were modified, and no temporary files were left behind.

---

## 4. Conclusion

**Verdict: `CONFIRM`**. All M5 backend fixes (`worker_m5_i2`) and review findings (`reviewer_m5_i2_1`) are empirically verified against the actual repository source. No blocking M5 defects were found; the minor legacy `VerificarEmail` / `ConfirmarPasswordView` non-dict `request.data` hardening remains a non-blocking carry-forward for `M6a_p1_backend_ops`.

---

## 5. Verification Method

Run locally (verified passing):
```bash
git rev-parse main
git branch --show-current
python3 scripts/versionamiento.py check
python3 -m unittest discover -s tests -v
```

Run in CI / environment with Django 6.0.2 + DRF installed:
```bash
python manage.py check
python manage.py makemigrations --check --dry-run
DEBUG=false python manage.py check --deploy --tag security --fail-level WARNING
python manage.py test autenticacion.tests.AuthVerificationAndRecoveryTests autenticacion.tests.LegalVerificationRemovalTests autenticacion.tests.ConfigLegalAndCancellationTests --noinput
python manage.py test autenticacion --noinput
```

**Invalidation conditions**:
- `git rev-parse main` != `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`
- Any failure in `python manage.py check`, `makemigrations --check --dry-run`, or `python manage.py test autenticacion --noinput`
- Any `prods_*.data['results']` reference or non-boolean `email_verificado` returned by `POST /api/login/`
