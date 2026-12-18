# Handoff Report — `reviewer_m5_1` (`M5_auth_legal_mocks` Backend Review & Adversarial Critique)

- **Type**: Hard Handoff
- **Verdict**: **`REQUEST_CHANGES`**
- **Overall Adversarial Risk Assessment**: **HIGH** (2 deterministic runtime/test failures when executed under Django; core security/migration architecture is sound once those 2 defects are fixed)
- **Branch Reviewed**: `docs/mej-005-pagos`
- **Protected Branch (`main`)**: Untouched at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`

---

## 1. Observation

### 1.1 Environment & Baseline Command Outputs
- `git rev-parse main`: `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (exit `0`).
- `git branch --show-current`: `docs/mej-005-pagos` (exit `0`).
- `git status -s` & `ls -la autenticacion/fixtures/`: `D autenticacion/fixtures/datos_gobierno.json` and `ls: no se puede acceder a 'autenticacion/fixtures/': No existe el fichero o el directorio` (mock fixture deleted).
- `python3 scripts/versionamiento.py check`: `Versión consistente: 5.28.1` (exit `0`).
- `python3 -m unittest discover -s tests -v`: `Ran 22 tests in 2.688s` — `OK` (exit `0`).
- Python AST parse (`amazoniaviva/` + `autenticacion/`): `AST_OK: 74 Python files parsed cleanly` (exit `0`).
- `grep -rnE "VerificarCredenciales|verificar-credenciales|datos_gobierno|time\.sleep|12345|info@amazoniaviva\.com" autenticacion/ amazoniaviva/`: zero matches in backend production source (`autenticacion/tests.py` lines 3121, 3123, 3127, 3259 only assert removal; `seed_products.py`/`enrich_data.py`/`tests.py` contain unrelated phone/ID digits like `3001234567`, `900123456`, `123456`).
- `python3 manage.py check`: exited non-zero (`ModuleNotFoundError: No module named 'django'`) — Django/Node runtimes are absent in this sandbox.

### 1.2 Observed Defects in M5 Backend Implementation & Tests

1. **`autenticacion/serializers.py:153-156, 170-175` & `autenticacion/tests.py:2818`** — `EmailNotVerifiedError` subclasses DRF `APIException` and raises a dict containing a boolean `False`:
   ```python
   class EmailNotVerifiedError(APIException):
       status_code = 403
       default_code = 'email_not_verified'
       default_detail = 'Debes verificar tu correo electrónico antes de iniciar sesión.'
   ...
   raise EmailNotVerifiedError({
       'error': 'Debes verificar tu correo electrónico antes de iniciar sesión.',
       'code': 'email_not_verified',
       'email_verificado': False,
   })
   ```
   And `autenticacion/tests.py:2818` asserts:
   ```python
   self.assertFalse(blocked.data['email_verificado'])
   ```
   In DRF, `APIException.__init__` passes `detail` through `rest_framework.exceptions._get_error_details(detail, code)`, which calls `force_str(data)` on every non-container leaf and wraps it in `ErrorDetail(text, code)`. Thus `'email_verificado': False` becomes `ErrorDetail('False', code='email_not_verified')`. In Python, `bool(ErrorDetail('False'))` is `True`, and JSON serialization emits `"email_verificado": "False"` instead of `false`.

2. **`autenticacion/tests.py:3191-3219`** vs **`autenticacion/views.py:1073`** — `LegalVerificationRemovalTests.test_catalogo_proveedor_validado_requires_admin_verification_and_blank_strings_ignored` indexes `['results']` on `/api/catalogo/productos/`:
   - `autenticacion/views.py:1073` (`CatalogoProductos.get`): `return Response(resultado)` (returns a Python `list`, matching `frontend_project/src/composables/useCatalogo.js:51` `productos.value = res.data` and `autenticacion/tests.py:2115` `prods = self.client.get('/api/catalogo/productos/').data`).
   - `autenticacion/tests.py:3193, 3206, 3218`:
     ```python
     prod_item = next(x for x in prods_blank.data['results'] if x['id'] == self.producto.pk)
     ...
     prod_item = next(x for x in prods_reg.data['results'] if x['id'] == self.producto.pk)
     ...
     prod_item = next(x for x in prods_verif.data['results'] if x['id'] == self.producto.pk)
     ```
     Indexing `'results'` on a `list` raises `TypeError: list indices must be integers or slices, not str`.

3. **`autenticacion/throttles.py:18`** — `CredentialsThrottle.allow_request` (inherited by `AuthEmailThrottle` and `RegistroThrottle`):
   ```python
   elif request.data.get('email'):
       identities.append('email:' + str(request.data['email']).strip().lower())
   ```
   If an unauthenticated request sends a valid JSON array `[]` (or non-dict JSON body) to any throttled endpoint, `request.data` is a `list` and `.get('email')` raises `AttributeError`.

4. **`autenticacion/tests.py:3284-3331`** — `test_signup_requires_acepta_terminos_and_persists_timestamp` executes 9 POST requests (`3` roles × `3` payloads) against `RegistroThrottle` (`max_attempts = 10` per IP per minute).

### 1.3 Verified Areas (`PASS` by Source Inspection)
- **Migration & Model Consistency**:
  - `autenticacion/models.py:10-76`: `UsuarioManager(UserManager)` sets `email_verificado=True` and `email_verificado_en=timezone.now()` in `create_superuser`; `Usuario` adds `email_verificado`, `email_verificado_en`, `verificacion_enviada_en`, `terminos_aceptados_en`, `objects = UsuarioManager()`, and `class Meta(AbstractUser.Meta)` index `idx_usuario_email_verificado`; `Agencia` and `Proveedor` add `documentos_verificados_admin = models.BooleanField(default=False, verbose_name='Documentos verificados por administración')`.
  - `autenticacion/migrations/0022_usuario_verificacion_terminos_docs.py:1-87`: depends on `('autenticacion', '0021_venta_envio_campos')`, includes `AlterModelManagers` for `usuario`, `agencia`, `proveedor`, `turista` matching `0001_initial.py`, adds all 6 fields and `idx_usuario_email_verificado` with identical signatures, and runs `marcar_usuarios_existentes_verificados` via `RunPython` (`reverse_code=migrations.RunPython.noop`).
- **`P0-09` Auth Security & Backward Compatibility**:
  - `SerializersLogin.validate` (`autenticacion/serializers.py:160-194`) runs case-insensitive lookup and `super().validate(attrs)` **before** checking `email_verificado`, preserving `401` on wrong password/unknown email/inactive user.
  - `ConfirmarVerificacionEmailView` (`autenticacion/views.py:151-215`) sets `authentication_classes = []`, uses `@transaction.atomic` (`with transaction.atomic():`) + `select_for_update()`, enforces `already_verified` (`400`) for single-use, and distinguishes `token_expired` vs `token_invalid`.
  - `ReenviarVerificacionEmailView` (`views.py:218-239`) and `SolicitarRecuperacionPasswordView` (`views.py:242-263`) are strictly non-enumerating (`200` on any valid email format) and use `AuthEmailThrottle` + 60s DB cooldown (`auth_emails.py:39-44`).
  - `ConfirmarRecuperacionPasswordView` (`views.py:266-330`) catches `(TypeError, ValueError, OverflowError)` on `urlsafe_base64_decode` (covering non-UTF8 `UnicodeDecodeError` and bad-padding `binascii.Error`, both subclasses of `ValueError`, plus `BigAutoField` `ValueError`), checks token before `validate_password`, re-checks under `select_for_update()`, invalidates `default_token_generator` tokens via `set_password`, and blacklists all `OutstandingToken`s.
  - `autenticacion/tests.py:143` updates `test_password_validation_and_hidden_password` with `'acepta_terminos': True`; `test_login_throttled` (`157-161`) and all `SecurityTests`..`CarritoPaquetesTests` suites remain intact.
- **`P0-10` Legal Config, Profile Validation, Catalog SQL, Cancellation Policy**:
  - `amazoniaviva/settings.py:25-62` and `.env.example:15-32` cleanly configure `EMAIL_*`, `FRONTEND_URL`, `EMAIL_VERIFICATION_*`, `PASSWORD_RESET_TIMEOUT`, and `CORPORATE_*` without hardcoded fake RNT/email.
  - `AgenciaPerfilSerializer` and `ProveedorPerfilSerializer` (`serializers.py:962-1147`) normalize `""` / whitespace to `None`, validate `NIT_RUT_REGEX` / `RNT_REGEX`, preserve immutability & 30d RNT lock, and mark `documentos_verificados_admin` strictly `read_only=True`.
  - `CatalogoTours` (`views.py:865-866,894-895`) and `CatalogoProductos` (`views.py:1021-1022,1039-1040`) compute `proveedor_validado` from `COALESCE(..., FALSE)` on `documentos_verificados_admin` and `documentacion_registrada` safely with `COALESCE(TRIM(...), '') <> ''` (SQLite & PostgreSQL compatible).
  - `ConfigLegalView`, `calcular_politica_cancelacion_tour` (`>=30:100`, `15..29:80`, `7..14:40`, `0..6:0`, `agencia=True:100`), `CancelarReservaView`, `MisReservasView`, and `GestionLogisticaAgenciaAPIView` match frontend contracts (`useConfigLegal.js`, `mis-reservas.vue`, `GestionReservas.vue`, `pago.vue`).

---

## 2. Logic Chain
1. From Observation 1.2(1), DRF's `APIException` converts every primitive leaf in a `dict` detail into an `ErrorDetail` string via `force_str()`. Therefore, `EmailNotVerifiedError({'email_verificado': False, ...})` produces `blocked.data['email_verificado'] == ErrorDetail('False')`, which evaluates truthy in Python, causing `autenticacion/tests.py:2818` (`self.assertFalse(blocked.data['email_verificado'])`) to fail and returning `"False"` instead of JSON `false`.
2. From Observation 1.2(2), `CatalogoProductos` returns a flat `list` (`Response(resultado)`), unlike `CatalogoTours` which returns `{'results': [...]}`. Therefore, lines `3193`, `3206`, and `3218` of `autenticacion/tests.py` (`prods_*.data['results']`) will raise `TypeError` when `python manage.py test autenticacion --noinput` executes.
3. Because both failures are deterministic under Django/DRF execution and prevent `autenticacion/tests.py` from passing, the M5 backend cannot be approved until both are fixed.
4. No integrity violations (fabricated test outputs, dummy implementations, or cheating) were detected; `worker_m5_backend_r2` accurately reported that Django was unavailable in the sandbox.

---

## 3. Review Summary

**Verdict**: **`REQUEST_CHANGES`**

### Findings

#### [Critical] Finding 1: `EmailNotVerifiedError` coerces boolean `email_verificado=False` to truthy `ErrorDetail('False')`
- **What**: `EmailNotVerifiedError` subclasses DRF `APIException` and passes `'email_verificado': False` in `detail`. DRF `_get_error_details` coerces `False` to `ErrorDetail('False')`, breaking `self.assertFalse(blocked.data['email_verificado'])` and returning `"False"` (string) instead of `false` (boolean) in HTTP 403 JSON.
- **Where**: `autenticacion/serializers.py:153-156, 171-175` and `autenticacion/tests.py:2818`.
- **Why**: Fails automated test suite (`AssertionError: 'False' is not false`) and violates JSON boolean API contract.
- **Suggestion**: Override `EmailNotVerifiedError.__init__` to preserve raw `dict` types (or handle `EmailNotVerifiedError` in `Login` / custom DRF exception handling to return `Response({'error': ..., 'code': 'email_not_verified', 'email_verificado': False}, status=403)`), and assert `self.assertIs(blocked.data['email_verificado'], False)` in `tests.py`.

#### [Critical] Finding 2: `LegalVerificationRemovalTests` indexes `['results']` on `/api/catalogo/productos/` (`list`)
- **What**: `test_catalogo_proveedor_validado_requires_admin_verification_and_blank_strings_ignored` accesses `prods_blank.data['results']`, `prods_reg.data['results']`, and `prods_verif.data['results']`.
- **Where**: `autenticacion/tests.py:3193, 3206, 3218` (vs `autenticacion/views.py:1073`).
- **Why**: `CatalogoProductos` returns a `list`, not a paginated `dict`, so indexing `'results'` raises `TypeError: list indices must be integers or slices, not str`.
- **Suggestion**: Replace `prods_*.data['results']` with `prods_*.data` on lines 3193, 3206, and 3218 (consistent with `tests.py:2115` and `useCatalogo.js:51`).

#### [Minor] Finding 3: `CredentialsThrottle.allow_request` does not guard non-dict `request.data`
- **What**: `request.data.get('email')` assumes `request.data` is a mapping.
- **Where**: `autenticacion/throttles.py:18`.
- **Why**: Sending a valid JSON array `[]` to unauthenticated throttled endpoints (`/api/auth/*`, `/api/signup/*`, `/api/login/`) raises `AttributeError` (`500`).
- **Suggestion**: Guard with `elif isinstance(request.data, dict) and request.data.get('email'):`.

#### [Minor] Finding 4: `test_signup_requires_acepta_terminos_and_persists_timestamp` uses 9/10 of `RegistroThrottle` limit
- **What**: Executes 9 POSTs against `RegistroThrottle` (`max_attempts = 10` per IP).
- **Where**: `autenticacion/tests.py:3284-3331`.
- **Why**: Fragile if any extra signup call is added to that test method; resetting `IntentosCredenciales` or explicitly testing the `429` boundary separately keeps the test resilient.

### Verified Claims
- `git rev-parse main == 8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` → verified via `git rev-parse main` → **PASS**.
- `autenticacion/fixtures/datos_gobierno.json` deleted → verified via `git status -s` and `ls -la` → **PASS**.
- `python3 scripts/versionamiento.py check` → verified via command execution (`Versión consistente: 5.28.1`) → **PASS**.
- `python3 -m unittest discover -s tests -v` → verified via command execution (`Ran 22 tests in 2.688s OK`) → **PASS**.
- 74 Python files parse cleanly via `ast.parse` → verified via Python script → **PASS**.
- `VerificarCredenciales`, `time.sleep`, `RNT No. 12345`, `info@amazoniaviva.com` removed from backend source → verified via `grep` → **PASS**.
- `EmailNotVerifiedError` & `AuthVerificationAndRecoveryTests` / `LegalVerificationRemovalTests` compatibility under Django → verified via DRF source semantics & `views.py:1073` inspection → **FAIL (Findings 1 & 2)**.

### Coverage Gaps & Unverified Items
- **`python manage.py check` / `makemigrations --check --dry-run` / `check --deploy --tag security --fail-level WARNING` / `python manage.py test autenticacion --noinput`** — **risk level: HIGH** — could not be executed in this sandbox because `django` is not installed (`ModuleNotFoundError: No module named 'django'`). Must be executed in CI / Django runtime environment immediately after fixing Findings 1 and 2.

---

## 4. Adversarial Challenge Report

**Overall Risk Assessment**: **HIGH** (due to Findings 1 & 2 and unexecuted Django runtime suite)

### Challenges
1. **[High] Challenge 1 — DRF Exception Wrapping & Client Type Contract**
   - **Assumption challenged**: Passing a Python `dict` with `False` into `APIException` preserves JSON boolean types.
   - **Attack scenario**: Unverified user logs in with valid credentials (`POST /api/login/`). DRF `_get_error_details` converts `False` to `ErrorDetail('False')` -> HTTP 403 returns `"email_verificado": "False"` and Python test `assertFalse("False")` fails.
   - **Blast radius**: Breaks `AuthVerificationAndRecoveryTests` CI gate and produces `"False"` truthy string for any consumer checking `if (!data.email_verificado)` in JS.
   - **Mitigation**: Fix `EmailNotVerifiedError` / `Login` response construction to emit raw JSON boolean `False`.

2. **[High] Challenge 2 — Unverified Test Suite in Sandbox Without Runtime**
   - **Assumption challenged**: Writing new tests by static inspection matches runtime response shapes.
   - **Attack scenario**: `LegalVerificationRemovalTests` assumed `CatalogoProductos` returned `{results: [...]}` like `CatalogoTours`, causing `TypeError` on 3 lines.
   - **Blast radius**: `python manage.py test autenticacion --noinput` fails in CI.
   - **Mitigation**: Fix `prods_*.data` indexing and run full Django test suite in CI before closing `M5`.

3. **[Low] Challenge 3 — Malformed Non-Dict JSON Body on Throttled Auth Endpoints**
   - **Assumption challenged**: `request.data` on POST endpoints is always a `dict`.
   - **Attack scenario**: Client posts `[]` (`Content-Type: application/json`) to `/api/auth/password-reset/`. `CredentialsThrottle.allow_request` runs before serializer validation and calls `request.data.get('email')`, triggering `500 AttributeError`.
   - **Blast radius**: Unhandled 500 error in logs for malformed client payloads.
   - **Mitigation**: Check `isinstance(request.data, dict)` in `CredentialsThrottle.allow_request`.

4. **[Low] Challenge 4 — Concurrent Resend Verification Race**
   - **Assumption challenged**: `verificacion_enviada_en` prevents simultaneous duplicate verification emails.
   - **Attack scenario**: Two parallel requests to `POST /api/auth/reenviar-verificacion/` read `verificacion_enviada_en` before either sends SMTP and writes the timestamp.
   - **Blast radius**: At most a small burst of duplicate emails capped by `AuthEmailThrottle` (`5/min`).
   - **Mitigation**: Acceptable for M5; optionally lock user row or update `verificacion_enviada_en` atomically before `send_mail` if desired later.

### Stress Test Results (Static Trace)
- `ConfirmarVerificacionEmailView` concurrent replay (`select_for_update` inside `transaction.atomic`) → second request blocks and returns `400 already_verified` → **PASS (static)**.
- `ConfirmarRecuperacionPasswordView` malformed `uid` (`"YWJj"`, `"a"`, `"gA=="` non-UTF8) → `ValueError`/`UnicodeDecodeError`/`binascii.Error` caught by `(TypeError, ValueError, OverflowError)` → `400 token_invalid` → **PASS (static)**.
- `CatalogoTours` / `CatalogoProductos` SQL with `nit=""` or `nit="   "` → `COALESCE(TRIM(...), '') <> ''` evaluates `False` on both SQLite & Postgres → **PASS (static)**.
- `AgenciaPerfilSerializer` `PATCH` with `{"nit": ""}` when already set vs when unset; `{"rnt": same_rnt}` during basic profile save → rejects clearing existing doc (`400`), normalizes unset `""` -> `None`, allows unchanged `rnt` → **PASS (static)**.

### Unchallenged Areas
- Live execution of Django migrations (`0022_*` on SQLite and PostgreSQL), `makemigrations --check --dry-run`, `check --deploy`, and `manage.py test autenticacion --noinput` (no Django runtime in sandbox).

---

## 5. Caveats
- All observations above are verified directly from repository source files and local non-Django checks (`git`, `versionamiento.py`, `unittest`, `ast.parse`, `grep`).
- Django runtime commands (`manage.py check`, `makemigrations --check --dry-run`, `check --deploy`, `manage.py test autenticacion --noinput`) could not run locally because `django` is not installed in this environment.
- No repository files were modified during this review; `main` remains untouched at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`.

---

## 6. Conclusion
Verdict is **`REQUEST_CHANGES`**. The M5 backend architecture (`0022_*`, `UsuarioManager`, `auth_emails.py`, non-enumerating auth endpoints, `AgenciaPerfilSerializer`/`ProveedorPerfilSerializer` validation, SQL `documentos_verificados_admin` + `TRIM` fixes, `ConfigLegalView`, and `calcular_politica_cancelacion_tour`) is well-structured and adheres to `P0-09`/`P0-10` specifications, **but two deterministic runtime defects** must be fixed before approval:
1. Fix `EmailNotVerifiedError` (`autenticacion/serializers.py:153-175`) so `email_verificado` is returned as boolean `False` (not DRF `ErrorDetail('False')`), and verify `autenticacion/tests.py:2818`.
2. Fix `prods_*.data['results']` -> `prods_*.data` in `autenticacion/tests.py:3193, 3206, 3218` (`CatalogoProductos` returns a `list`).
3. (Recommended minor fix) Guard `isinstance(request.data, dict)` in `autenticacion/throttles.py:18`.

---

## 7. Verification Method
After applying the requested fixes, run in an environment with Django 6.0.2 + project dependencies installed:
```bash
git rev-parse main  # must equal 8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7
test ! -f autenticacion/fixtures/datos_gobierno.json
python3 scripts/versionamiento.py check
python3 -m unittest discover -s tests -v
python manage.py check
python manage.py makemigrations --check --dry-run
DEBUG=false python manage.py check --deploy --tag security --fail-level WARNING
python manage.py test autenticacion --noinput
```
And verify specifically on `POST /api/login/` for an unverified user with valid credentials that `response.json()['email_verificado'] is False` (JSON boolean `false`, not `"False"`).

**Invalidation conditions**:
- Any test failure in `AuthVerificationAndRecoveryTests`, `LegalVerificationRemovalTests`, `ConfigLegalAndCancellationTests`, or existing `autenticacion` suites.
- `makemigrations --check --dry-run` reporting pending changes.
- Any modification to `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`).
