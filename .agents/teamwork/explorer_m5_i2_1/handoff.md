# Handoff Report — `explorer_m5_i2_1` (`M5_auth_legal_mocks` Iteration 2 Investigation)

- **Type**: Hard Handoff
- **Summary**: Confirmed both Finding 1 (`EmailNotVerifiedError` coercing `False` into truthy `ErrorDetail('False')` via DRF `APIException.__init__`) and Finding 3 (`CredentialsThrottle.allow_request` calling `.get('email')` on non-dict `request.data`), and produced exact line-level edits for `worker_m5_i2`.

---

## 1. Observation

### 1.1 `EmailNotVerifiedError`, `Login`, `REST_FRAMEWORK`, `login.vue`, and `tests.py`
1. **`autenticacion/serializers.py:153-175`**:
   ```python
   153: class EmailNotVerifiedError(APIException):
   154:     status_code = 403
   155:     default_code = 'email_not_verified'
   156:     default_detail = 'Debes verificar tu correo electrónico antes de iniciar sesión.'
   ...
   170:         if getattr(settings, 'EMAIL_VERIFICATION_REQUIRED', True) and not self.user.email_verificado:
   171:             raise EmailNotVerifiedError({
   172:                 'error': 'Debes verificar tu correo electrónico antes de iniciar sesión.',
   173:                 'code': 'email_not_verified',
   174:                 'email_verificado': False,
   175:             })
   ```
2. **`autenticacion/views.py:333-335`**:
   ```python
   333: class Login(TokenObtainPairView):
   334:     throttle_classes = [CredentialsThrottle]
   335:     serializer_class = SerializersLogin
   ```
   `Login` does not override `post()` or `handle_exception()`; `SimpleJWT`'s `TokenViewBase.post` only catches `TokenError` and lets `APIException` propagate to DRF's `APIView.handle_exception`.
3. **`amazoniaviva/settings.py:222-229`**:
   ```python
   222: REST_FRAMEWORK = {
   223:     'DEFAULT_AUTHENTICATION_CLASSES': (
   224:         'rest_framework_simplejwt.authentication.JWTAuthentication',
   225:     ),
   226:     'DEFAULT_PERMISSION_CLASSES': ('rest_framework.permissions.IsAuthenticated',),
   227:     'DEFAULT_THROTTLE_RATES': {'credentials': '5/minute'},
   228:     'DEFAULT_SCHEMA_CLASS': 'drf_spectacular.openapi.AutoSchema',
   229: }
   ```
   No custom `'EXCEPTION_HANDLER'` is configured, so DRF uses `rest_framework.views.exception_handler`.
4. **`requirements.txt:12`**: `djangorestframework==3.16.1`.
   - In DRF `rest_framework/exceptions.py`, `APIException.__init__(self, detail=None, code=None)` sets `self.detail = _get_error_details(detail, code)`. `_get_error_details` recursively walks `list`/`tuple`/`dict` containers and converts every leaf value via `ErrorDetail(force_str(data), code)`.
   - `ErrorDetail` is a `str` subclass. Therefore, `False` becomes `ErrorDetail('False', code='email_not_verified')`.
   - In DRF `rest_framework/views.py`, `exception_handler(exc, context)` checks `isinstance(exc, exceptions.APIException)`, sees `isinstance(exc.detail, (list, dict))`, and directly returns `Response(exc.detail, status=exc.status_code, headers=headers)` without re-running `_get_error_details`.
   - `APIException.get_full_details()` returns `{'message': ..., 'code': ...}` nested structs and is **not** called by DRF's default `exception_handler`.
5. **`autenticacion/tests.py:2811-2818`**:
   ```python
   2811:         blocked = self.client.post(
   2812:             '/api/login/',
   2813:             {'email': '  VIAJEROVERIF@Example.Test ', 'password': 'A-strong-pass-123!'},
   2814:             format='json',
   2815:         )
   2816:         self.assertEqual(blocked.status_code, 403)
   2817:         self.assertEqual(blocked.data['code'], 'email_not_verified')
   2818:         self.assertFalse(blocked.data['email_verificado'])
   ```
6. **`frontend_project/src/views/login.vue:90-93`**:
   ```js
   90:     if (error.response?.status === 403 && error.response?.data?.code === 'email_not_verified') {
   91:       emailNoVerificado.value = true
   92:       errorCredenciales.value = error.response.data.error || 'Debes verificar tu correo electrónico antes de iniciar sesión.'
   93:     }
   ```
   `login.vue` expects HTTP `403`, JSON `code === 'email_not_verified'`, and `error` string; the API contract and `tests.py:2818` additionally require `email_verificado === false` (JSON boolean `false`, Python `bool` `False`).

### 1.2 `CredentialsThrottle.allow_request` and Throttled Endpoints
1. **`autenticacion/throttles.py:9-20`**:
   ```python
   9: class CredentialsThrottle(BaseThrottle):
   10:     """Contador compartido entre workers, serializado en la base de datos."""
   11:     scope_prefix = ''
   12:     max_attempts = 5
   13:
   14:     def allow_request(self, request, view):
   15:         identities = ['ip:' + self.get_ident(request)]
   16:         if request.user.is_authenticated:
   17:             identities.append('user:' + str(request.user.pk))
   18:         elif request.data.get('email'):
   19:             identities.append('email:' + str(request.data['email']).strip().lower())
   ```
2. **`grep` across `autenticacion/`**: `CredentialsThrottle` (and subclasses `AuthEmailThrottle`, `RegistroThrottle`) protect 10 views (`autenticacion/views.py:84, 97, 110, 123, 154, 221, 245, 269, 334, 1842`).
3. When an unauthenticated client sends a valid non-object JSON payload (e.g. `[]`, `"text"`, `123`, `true`, `null`) with `Content-Type: application/json`, DRF parses `request.data` as `list`/`str`/`int`/`bool`/`None`. Line 18 executes `request.data.get('email')` before any serializer validation runs, raising `AttributeError` (HTTP `500`). Note that `django.http.QueryDict` (form/multipart data) subclasses `MultiValueDict`, which subclasses `dict`, so `isinstance(request.data, dict)` is `True` for both JSON objects and form/multipart bodies, and `False` for JSON arrays/primitives.

---

## 2. Logic Chain

### 2.1 Finding 1 (`EmailNotVerifiedError` boolean coercion)
1. From Obs 1.1(1)-(4), raising `EmailNotVerifiedError({'email_verificado': False, ...})` triggers `APIException.__init__` -> `_get_error_details()`, turning `False` into `ErrorDetail('False', code='email_not_verified')`.
2. Because `ErrorDetail` subclasses `str`, `bool(ErrorDetail('False'))` is `True` and `JSONRenderer` serializes it as `"False"`. Thus `autenticacion/tests.py:2818` (`self.assertFalse(blocked.data['email_verificado'])`) deterministically fails with `AssertionError: 'False' is not false`, and HTTP 403 clients receive `"email_verificado": "False"` instead of `false`.
3. **Design comparison**:
   - *Reject `get_full_details()`*: produces nested `{'message': ..., 'code': ...}` dictionaries incompatible with `login.vue:90-92` (`data.code`, `data.error`) and `tests.py:2817-2818`.
   - *Why `EmailNotVerifiedError.__init__` override beats `Login.post` catch alone*: Catching `EmailNotVerifiedError` only in `Login.post` leaves `EmailNotVerifiedError.detail` broken if `SerializersLogin` is ever called directly in tests or another view. Conversely, overriding `EmailNotVerifiedError.__init__` fixes the exception payload at its source, works seamlessly with DRF's default `exception_handler` (which passes `exc.detail` directly to `Response` when `isinstance(exc.detail, dict)`), and requires no private DRF imports if we call `super().__init__(detail=detail, code=code)` and restore `bool` values on `self.detail`:
     ```python
     def __init__(self, detail=None, code=None):
         super().__init__(detail=detail, code=code)
         if isinstance(detail, dict):
             for key, value in detail.items():
                 if isinstance(value, bool):
                     self.detail[key] = value
     ```
   - `error` and `code` remain `ErrorDetail` strings (`ErrorDetail('email_not_verified') == 'email_not_verified'` is `True`), while `self.detail['email_verificado']` is literally Python `False` (`bool`), serializing to JSON `false`.
4. Updating `autenticacion/tests.py:2818` to `self.assertIs(blocked.data['email_verificado'], False)` and `self.assertIs(blocked.json()['email_verificado'], False)` verifies both the DRF `Response.data` Python type and the rendered JSON wire format.

### 2.2 Finding 3 (`CredentialsThrottle` non-dict `request.data` guard)
1. From Obs 1.2(1)-(3), `request.data` can be a `list` or JSON primitive on unauthenticated POST requests (`[]` to `/api/login/`, `/api/auth/password-reset/`, `/api/signup/*`, etc.), causing line 18 (`request.data.get('email')`) to raise `AttributeError`.
2. Changing line 18 to `elif isinstance(request.data, dict) and request.data.get('email'):` safely skips email-keyed throttling for non-mapping payloads while preserving throttling by `ip:...`, and preserves support for both JSON dicts and Django `QueryDict` (`isinstance(QueryDict(...), dict) is True`). View/serializer validation then handles the malformed body with a clean `400 Bad Request`.

---

## 3. Exact Line-Level Code Edits for `worker_m5_i2`

> Note: Remember `reviewer_m5_1` Finding 2 (`autenticacion/tests.py:3193, 3206, 3218`: `prods_*.data['results']` -> `prods_*.data`) and Finding 4 are separate items already identified by `reviewer_m5_1`; below are the exact edits for Finding 1 and Finding 3 requested in this investigation.

### Edit 1 — `autenticacion/serializers.py:153-157`
**Before:**
```python
class EmailNotVerifiedError(APIException):
    status_code = 403
    default_code = 'email_not_verified'
    default_detail = 'Debes verificar tu correo electrónico antes de iniciar sesión.'
```
**After:**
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
*(No changes needed in `SerializersLogin.validate` lines 171-175 or `Login` in `autenticacion/views.py:333-335`.)*

### Edit 2 — `autenticacion/throttles.py:18`
**Before:**
```python
        elif request.data.get('email'):
```
**After:**
```python
        elif isinstance(request.data, dict) and request.data.get('email'):
```

### Edit 3 — `autenticacion/tests.py:2816-2819` (strict boolean & JSON verification) and non-dict throttle regression test
**In `test_login_blocked_until_email_verified_and_allowed_after` (`autenticacion/tests.py:2816-2818`):**
**Before:**
```python
        self.assertEqual(blocked.status_code, 403)
        self.assertEqual(blocked.data['code'], 'email_not_verified')
        self.assertFalse(blocked.data['email_verificado'])
```
**After:**
```python
        self.assertEqual(blocked.status_code, 403)
        self.assertEqual(blocked.data['code'], 'email_not_verified')
        self.assertIs(blocked.data['email_verificado'], False)
        self.assertIs(blocked.json()['email_verificado'], False)
```

**Optional focused regression test at end of `AuthVerificationAndRecoveryTests` (`autenticacion/tests.py:3106`):**
```python
    def test_auth_throttles_handle_non_dict_json_body_without_500(self):
        for path in ('/api/login/', '/api/auth/password-reset/'):
            res = self.client.post(path, [], format='json')
            self.assertEqual(res.status_code, 400)
```

---

## 4. Caveats
- **No local Django/DRF runtime**: `python3 manage.py check` cannot execute in this sandbox (`ModuleNotFoundError: No module named 'django'`), so behavior against `djangorestframework==3.16.1` was verified from DRF source semantics and static repository inspection, not live execution.
- **`APIException.get_codes()` / `get_full_details()`**: With a raw `bool` inside `self.detail`, calling `exc.get_codes()` or `exc.get_full_details()` directly on an `EmailNotVerifiedError` instance would fail on `False.code`. Neither DRF's default `exception_handler`, `SimpleJWT`, `drf-spectacular`, nor any code in this repo calls those methods on `APIException` instances.
- **Out-of-scope observation (`VerificarEmail.post`)**: `autenticacion/views.py:126` (`VerificarEmail.post`) also calls `request.data.get('email')` without a `dict` guard; after `CredentialsThrottle` passes a `[]` payload, `VerificarEmail.post` would still raise `AttributeError` if not separately guarded (not part of Finding 1 or Finding 3, noted for awareness).
- No repository files were modified during this investigation; `main` remains untouched.

---

## 5. Conclusion
- **Finding 1** is caused by DRF `APIException.__init__` passing `{'email_verificado': False}` through `_get_error_details()`, coercing `False` into truthy `ErrorDetail('False')`. Overriding `EmailNotVerifiedError.__init__` in `autenticacion/serializers.py:153-156` to restore `bool` values on `self.detail` after `super().__init__` resolves both the test failure and the JSON API contract while keeping `login.vue:90-92` intact.
- **Finding 3** is resolved by adding `isinstance(request.data, dict)` on `autenticacion/throttles.py:18`.

---

## 6. Verification Method
After `worker_m5_i2` applies these edits (plus Finding 2 / Finding 4 edits as scoped), verify in an environment with Django 6.0.2 + `requirements.txt` installed:
```bash
python3 -c "import ast; [ast.parse(open(f).read()) for f in ['autenticacion/serializers.py', 'autenticacion/throttles.py', 'autenticacion/tests.py']]"
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test autenticacion.tests.AuthVerificationAndRecoveryTests --noinput
python manage.py test autenticacion --noinput
```
**Invalidation conditions**:
- `blocked.data['email_verificado']` is not strictly `False` (`is False`) or `blocked.json()['email_verificado']` is `"False"`.
- Any `500` / `AttributeError` when posting `[]` (`format='json'`) to `/api/login/` or `/api/auth/password-reset/`.
- Any test failure in `autenticacion`.
