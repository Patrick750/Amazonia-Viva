# Handoff Report — `P0-09`: Email Verification & Password Recovery/Reset (`M5_auth_legal_mocks`)

**Core Summary**: `Usuario` currently lacks email-verification state (`is_active` defaults to `True`), `signup/*` activates accounts immediately without sending any email, `signup.vue` auto-logs in immediately after registration, and no password recovery/reset endpoints or UI views exist. The recommended design adds `email_verificado`, `email_verificado_en`, and `verificacion_enviada_en` to `Usuario` (migration `0022_*` with backfill for existing production rows), enforces verification inside `SerializersLogin` (preserving 100% compatibility with existing `tests.py` `force_authenticate` fixtures and `test_login_throttled`), uses `django.core.signing` (24h) for email verification and `default_token_generator` + `uidb64` (1h) + SimpleJWT `OutstandingToken` blacklisting for password reset, and adds the 3 `/auth/*` Vue routes/views inside `<AuthLayout>`.

---

## 1. Observation

### 1.1 Settings, Environment & JWT Configuration
- `amazoniaviva/settings.py:25-32`:
  ```python
  EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
  EMAIL_HOST = 'smtp.gmail.com'
  EMAIL_PORT = 587
  EMAIL_USE_TLS = True
  EMAIL_HOST_USER = config('EMAIL_HOST_USER', default='')
  EMAIL_HOST_PASSWORD = os.environ.get('PASSWORD_CORREO') or os.environ.get('EMAIL_HOST_PASSWORD', '')
  DEFAULT_FROM_EMAIL = f"Amazonia Viva <{EMAIL_HOST_USER}>"
  ```
  - No `FRONTEND_URL`, `EMAIL_TIMEOUT`, `EMAIL_VERIFICATION_REQUIRED`, `EMAIL_VERIFICATION_TIMEOUT`, or explicit `PASSWORD_RESET_TIMEOUT` (defaults to Django's 259200s / 3 days) are configured.
  - When `EMAIL_HOST_USER` is empty (`''`), `DEFAULT_FROM_EMAIL` evaluates to `"Amazonia Viva <>"`.
- `amazoniaviva/settings.py:79`: `'rest_framework_simplejwt.token_blacklist'` is installed.
- `amazoniaviva/settings.py:201-217`:
  - `REST_FRAMEWORK`: `DEFAULT_PERMISSION_CLASSES = ('rest_framework.permissions.IsAuthenticated',)`, `DEFAULT_THROTTLE_RATES = {'credentials': '5/minute'}`.
  - `SIMPLE_JWT`: `ACCESS_TOKEN_LIFETIME = 15m`, `REFRESH_TOKEN_LIFETIME = 7d`, `ROTATE_REFRESH_TOKENS = True`, `BLACKLIST_AFTER_ROTATION = True`.
- `amazoniaviva/settings.py:222-235`: `AUTH_PASSWORD_VALIDATORS` configures `UserAttributeSimilarityValidator`, `MinimumLengthValidator`, `CommonPasswordValidator`, `NumericPasswordValidator`.
- `amazoniaviva/settings.py:243`: `TIME_ZONE = 'America/Bogota'`, `USE_TZ = True`.
- `amazoniaviva/settings.py:264`: `AUTH_USER_MODEL = 'autenticacion.Usuario'`. `AUTHENTICATION_BACKENDS` is not overridden (uses Django's `ModelBackend`, which checks `user.is_active`).
- `.env.example:13-14,24`: Contains `EMAIL_HOST_USER=`, `EMAIL_HOST_PASSWORD=`, and `WOMPI_REDIRECT_URL=http://localhost:5173/pago`, but omits `FRONTEND_URL` and `EMAIL_VERIFICATION_REQUIRED`.

### 1.2 User Models & Latest Migration
- `autenticacion/models.py:10-25`:
  ```python
  class Usuario(AbstractUser):
      group = models.ManyToManyField(Group, related_name='usuarios', blank=True)
      user_permissions = models.ManyToManyField(Permission, blank=True, related_query_name="usuario")
      email = models.EmailField(unique=True)

      USERNAME_FIELD = 'email'
      REQUIRED_FIELDS = ['username']
  ```
- `autenticacion/models.py:26-67`: `Agencia(Usuario)`, `Proveedor(Usuario)`, `Turista(Usuario)` use multi-table inheritance from `Usuario` (`user_ptr`).
- `autenticacion/models.py:621-624`: `IntentosCredenciales` stores DB-backed rate-limit buckets (`clave`, `inicio`, `intentos`).
- `autenticacion/migrations/0021_venta_envio_campos.py:8-10`: Latest migration depends on `('autenticacion', '0020_detalles_venta_fk_constraints_indices')`. `M5` owns `0022_*` (`PROJECT.md:53`).

### 1.3 Backend Auth Views, Serializers, URLs & Throttles
- `autenticacion/views.py:32`: `from django.core.mail import send_mail` is imported, and `grep` across `autenticacion/` confirms `send_mail` is never called anywhere.
- `autenticacion/views.py:44-83`: `RegistroAgencia`, `RegistroProveedor`, `RegistroTurista` (`permission_classes = [AllowAny]`, no `throttle_classes`, no `authentication_classes = []`) validate `AgenciaSerializer` / `ProveedorSerializers` / `TuristaSerializers` and return `{"mensaje": "...", "exito": True}` (`201`).
- `autenticacion/serializers.py:48-105`:
  - `PasswordValidationMixin` (`48-56`) runs `validate_password(...)`.
  - `AgenciaSerializer`, `ProveedorSerializers`, `TuristaSerializers` (`59-105`) create the subclass instance, call `set_password(password)`, `.save()`, and assign Django `Group` (`agencia`/`proveedor`/`turista`). None normalize `email` to lowercase or check case-insensitive uniqueness (`email__iexact`).
- `autenticacion/views.py:86-113`: `VerificarEmail` (`POST /api/verificaremail/`, `AllowAny`, `CredentialsThrottle`) only checks availability of `email`, `username`, or `identidad` for signup pre-validation (`{'email': bool}`).
- `autenticacion/views.py:115-117`: `Login(TokenObtainPairView)` uses `throttle_classes = [CredentialsThrottle]` and `serializer_class = SerializersLogin`.
- `autenticacion/serializers.py:108-128`: `SerializersLogin(TokenObtainPairSerializer)` calls `super().validate(attrs)` and appends `'usuario': {...}`.
- `autenticacion/views.py:1641-1661`: `ConfirmarPasswordView` (`POST /api/confirmar-password/`, `IsAuthenticated`, `CredentialsThrottle`) verifies the current logged-in user's password for sensitive profile tabs (`perfil-empresa.vue:251`).
- `autenticacion/throttles.py:9-38`: `CredentialsThrottle` rate-limits by `ip:<REMOTE_ADDR>`, `user:<pk>` (if authenticated), or `email:<lower>` (`5/minute`) via `IntentosCredenciales`.
- `autenticacion/management/commands/invalidar_sesiones.py:10-15`: Demonstrates the repo's established pattern for invalidating SimpleJWT refresh tokens via `OutstandingToken` + `BlacklistedToken.objects.get_or_create(token=token)`.

### 1.4 Existing Automated Tests (`autenticacion/tests.py`)
- `autenticacion/tests.py:30-38`: `fixtures()` creates `agencia`, `proveedor`, `turista`, `otro` via `Agencia.objects.create_user(...)`, `Proveedor.objects.create_user(...)`, `Turista.objects.create_user(...)` without passing `email_verificado`.
- Across all `2678` lines of `autenticacion/tests.py`, `grep` confirms:
  - Authenticated tests use `self.client.force_authenticate(...)` (never calling `POST /api/login/`).
  - `test_password_validation_and_hidden_password` (`135-145`) posts to `/api/signup/turista/` and asserts `201` + hidden `password`, without logging in afterward.
  - `test_login_throttled` (`151-155`) posts `{'email': self.turista.email, 'password': 'wrong'}` to `/api/login/` 5 times (expects `401`) and a 6th time (expects `429`).
  - `test_refresh_rotation_and_logout` (`161-170`) generates `RefreshToken.for_user(self.turista)` directly.
  - No existing test calls `/api/login/` expecting a `200` login.

### 1.5 Frontend Auth Views, Router, Layout & Axios
- `frontend_project/src/views/signup.vue:168-222`:
  - `registrarCuenta()` posts to `api/signup/${rol}/`. Upon `respuesta.data.exito`, line `212` immediately executes `await iniciarSesion()` (`POST api/login/`) and `window.location.assign('/')`.
  - `signup.vue:65-82` calls `POST api/verificaremail/` for pre-validation.
- `frontend_project/src/views/login.vue:15-46,68-123`:
  - Calls `POST api/login/`; on error (`39-43`), treats every HTTP error response identically as `'El correo o la contraseña no son correctos...'`.
  - Has no `"¿Olvidaste tu contraseña?"` link and no resend-verification action.
- `frontend_project/src/views/perfil-turista.vue:29`: Hardcodes badge `"Viajero Verificado"` unconditionally.
- `frontend_project/src/router/index.js:33-42,210-224`:
  - Only defines `/auth/signup` and `/auth/login`.
  - `publicPaths` (`210`) = `['/', '/auth/login', '/auth/signup', '/catalogo', '/estandar-paquetes']`. Any unauthenticated visit to a path not matching `publicPaths` (or `/catalogo/`, `perfil_publico`) redirects to `'/'` (`214-217`).
  - Line `222` redirects authenticated users away from `['/auth/login', '/auth/signup']` to `'/'`.
- `frontend_project/src/App.vue:9`:
  ```javascript
  const esRutaAutenticacion = computed(() => ['/auth/login', '/auth/signup'].includes(route.path));
  ```
  Header and Footer are hidden only when `esRutaAutenticacion` is `true`.
- `frontend_project/src/api/axios.js:14-45`: Intercepts `401` responses unless URL matches `/(?:login|confirmar-password|token\/refresh)\//`.

---

## 2. Logic Chain (Design Rationale & Backward Compatibility)

1. **`email_verificado` field on `Usuario` vs `is_active=False`**:
   - From 1.1 & 1.3, Django's `ModelBackend` rejects `is_active=False` inside `TokenObtainPairSerializer.validate()` (`super().validate(attrs)`) with the exact same generic `401` as a bad password.
   - Using dedicated fields on `Usuario` (`email_verificado`, `email_verificado_en`, `verificacion_enviada_en`) while keeping `is_active=True` allows `SerializersLogin.validate()` to:
     1. Run `super().validate(attrs)` first — invalid email or wrong password still returns `401` (zero user enumeration, and `test_login_throttled` at `tests.py:151-155` keeps passing with `401`/`429`).
     2. Only **after** valid credentials are proven, check `if getattr(settings, 'EMAIL_VERIFICATION_REQUIRED', True) and not self.user.email_verificado:` and raise `403 Forbidden` with `{"error": "...", "code": "email_not_verified", "email_verificado": False}`.
     3. `login.vue` can then safely offer an inline **"Reenviar correo de verificación"** button without leaking account existence to unauthenticated attackers.
     4. `is_active` remains cleanly reserved for administrative suspension.

2. **Migration `0022_*` & `tests.py` Compatibility**:
   - From 1.2 & 1.4, adding `email_verificado = models.BooleanField(default=False)` directly without a data migration would lock out all existing production accounts upon deploy.
   - Including a `migrations.RunPython` step in `0022_*` that marks pre-existing `Usuario` rows as `email_verificado=True` (with `email_verificado_en=timezone.now()`) protects existing production accounts.
   - On a fresh test database, `0022_*` runs against an empty table, so all new users created via `POST /api/signup/*/` start with `email_verificado=False`, enabling real enforcement tests.
   - Because all existing `tests.py` suites use `force_authenticate(...)` (observation 1.4) and do not call `/api/login/` for a `200`, adding the check inside `SerializersLogin` (rather than inside `ProcesarPagoView` or `SolicitarRetiroView`) breaks **zero** existing tests while genuinely blocking unverified signups from obtaining JWTs. (In addition, a custom `UsuarioManager` or `create_superuser` override should default `email_verificado=True` for superusers so CLI admin creation works seamlessly).

3. **Separate Token Mechanisms for Email Verification (24h) vs Password Reset (1h)**:
   - From 1.1, Django's `default_token_generator` reads `settings.PASSWORD_RESET_TIMEOUT` globally. Setting `PASSWORD_RESET_TIMEOUT = 3600` (1 hour) gives password reset a tight window, while using `django.core.signing.dumps` / `loads` with `salt='autenticacion.email_verification'` and `max_age=settings.EMAIL_VERIFICATION_TIMEOUT` (`86400` = 24 hours) avoids coupling both expiration windows.
   - **Single-use invalidation**:
     - Email verification: token embeds `{'uid': user.pk, 'email': user.email.lower()}`; `ConfirmarVerificacionEmailView` checks `if user.email_verificado:` inside `@transaction.atomic` with `select_for_update()` and rejects reuse (`400`, `code: "already_verified"`). Once verified, the token cannot be used again.
     - Password reset: `uidb64` + `default_token_generator` embeds `user.password` hash and `user.last_login`. Calling `user.set_password(new_password)` immediately invalidates the reset token (and all prior reset tokens for that user). Additionally, blacklisting all active `OutstandingToken` records for `user` (pattern from `invalidar_sesiones.py:13-14`) revokes compromised refresh sessions.

4. **Frontend Auth Flow & Route Guarding**:
   - From 1.5, `signup.vue:212` currently calls `iniciarSesion()` immediately after signup. With `email_verificado=False`, that would trigger a `403` on `/api/login/`. Therefore `signup.vue` must branch on `respuesta.data.requiere_verificacion`: when `true`, switch to a confirmation state showing the registered email, a cooldown-protected resend button, and a link to `/auth/login`.
   - From 1.5, both `router/index.js:210` (`publicPaths`) and `App.vue:9` (`esRutaAutenticacion`) must include `/auth/verificar-email`, `/auth/recuperar-password`, and `/auth/restablecer-password` so email links render properly for unauthenticated users without header/footer chrome and without being bounced to `/`.

---

## 3. Caveats

1. **Runtime Environment**: As documented in `INFORME_DIAGNOSTICO.md:17,45`, this sandbox lacks `django`, `node`, `npm`, and `docker`. All observations are verified directly from source inspection; migration generation (`makemigrations`), Django tests, and `npm run build` must be executed by the implementer/CI in an environment with project dependencies installed.
2. **SMTP Delivery in Production**: `amazoniaviva/settings.py:25-32` uses Gmail SMTP (`smtp.gmail.com:587`). Production `.env` must have valid `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` (or `PASSWORD_CORREO`), and `FRONTEND_URL=https://amazoniaviva.adsoproject.dev`. If Gmail blocks or rate-limits SMTP, `send_mail(..., fail_silently=False)` is caught and logged via `logger.exception` so registration/reset endpoints do not return 500s or leak user existence, and users can retry via resend.
3. **Coordinated `M5` Files**: `signup.vue` is also touched by `P0-10` (Ley 1581 privacy/terms checkbox). Backend/frontend implementers in `M5` must coordinate changes to `frontend_project/src/views/signup.vue` cleanly.
4. **Proxy IP Throttling (`P1-05`)**: `CredentialsThrottle.get_ident` (`autenticacion/throttles.py:33-35`) currently reads `REMOTE_ADDR`, which is scheduled for proxy-header hardening in `M6a` (`P1-05`). New auth endpoints should reuse `CredentialsThrottle` (or subclass it) so `M6a`'s fix automatically covers all auth endpoints.

---

## 4. Conclusion — Complete Implementation Specification for `P0-09`

### 4.1 Settings & Environment (`amazoniaviva/settings.py`, `.env.example`)

Update `amazoniaviva/settings.py:25-32` and add `EMAIL_VERIFICATION_*` / `PASSWORD_RESET_TIMEOUT`:
```python
# --- Configuración de Correo Electrónico SMTP ---
EMAIL_BACKEND = config('EMAIL_BACKEND', default='django.core.mail.backends.smtp.EmailBackend')
EMAIL_HOST = config('EMAIL_HOST', default='smtp.gmail.com')
EMAIL_PORT = config('EMAIL_PORT', default=587, cast=int)
EMAIL_USE_TLS = config('EMAIL_USE_TLS', default=True, cast=bool)
EMAIL_HOST_USER = config('EMAIL_HOST_USER', default='')
EMAIL_HOST_PASSWORD = os.environ.get('PASSWORD_CORREO') or os.environ.get('EMAIL_HOST_PASSWORD', '')
EMAIL_TIMEOUT = config('EMAIL_TIMEOUT', default=10, cast=int)
DEFAULT_FROM_EMAIL = config(
    'DEFAULT_FROM_EMAIL',
    default=f"Amazonia Viva <{EMAIL_HOST_USER}>" if EMAIL_HOST_USER else 'noreply@amazoniaviva.local',
)

FRONTEND_URL = config(
    'FRONTEND_URL',
    default='http://localhost:5173' if DEBUG else 'https://amazoniaviva.adsoproject.dev',
).rstrip('/')
EMAIL_VERIFICATION_REQUIRED = config('EMAIL_VERIFICATION_REQUIRED', default=True, cast=bool)
EMAIL_VERIFICATION_TIMEOUT = config('EMAIL_VERIFICATION_TIMEOUT', default=86400, cast=int)  # 24 horas
PASSWORD_RESET_TIMEOUT = config('PASSWORD_RESET_TIMEOUT', default=3600, cast=int)  # 1 hora
```

Update `.env.example` (append under email settings):
```dotenv
DEFAULT_FROM_EMAIL=
FRONTEND_URL=http://localhost:5173
EMAIL_VERIFICATION_REQUIRED=true
```

---

### 4.2 Models & Migration `0022_*` (`autenticacion/models.py`, `autenticacion/migrations/0022_usuario_verificacion_email.py`)

#### Model changes in `autenticacion/models.py:10-25`
Add a lightweight `UsuarioManager` (extending `django.contrib.auth.models.UserManager`) so `create_superuser` sets `email_verificado=True` by default, and add 3 fields to `Usuario`:
```python
from django.contrib.auth.models import AbstractUser, Group, Permission, UserManager

class UsuarioManager(UserManager):
    def create_superuser(self, username, email=None, password=None, **extra_fields):
        extra_fields.setdefault('email_verificado', True)
        extra_fields.setdefault('email_verificado_en', timezone.now())
        return super().create_superuser(username, email=email, password=password, **extra_fields)

class Usuario(AbstractUser):
    ...
    email = models.EmailField(unique=True)
    email_verificado = models.BooleanField(default=False)
    email_verificado_en = models.DateTimeField(null=True, blank=True)
    verificacion_enviada_en = models.DateTimeField(null=True, blank=True)

    objects = UsuarioManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username']

    class Meta:
        indexes = [
            models.Index(fields=['email_verificado'], name='idx_usuario_email_verificado'),
        ]
```
*(Note: Keep `AbstractUser`'s `Meta` inheritance or omit `class Meta` if `AbstractUser.Meta` isn't needed — wait: `Usuario` currently has NO `class Meta`, and `AbstractUser` has `swappable = 'AUTH_USER_MODEL'`. Since `AUTH_USER_MODEL = 'autenticacion.Usuario'`, `Usuario._meta.db_table` is `autenticacion_usuario`. Adding `class Meta(AbstractUser.Meta):` with `indexes = [...]` or simply relying on `email`'s unique index + `email_verificado` index preserves `AbstractUser.Meta` cleanly. Always verify via `makemigrations --check --dry-run`!)*

#### Exact Migration `autenticacion/migrations/0022_usuario_verificacion_email.py`
```python
from django.db import migrations, models
from django.utils import timezone
import autenticacion.models


def marcar_usuarios_existentes_verificados(apps, schema_editor):
    Usuario = apps.get_model('autenticacion', 'Usuario')
    Usuario.objects.filter(email_verificado=False).update(
        email_verificado=True,
        email_verificado_en=timezone.now(),
    )


class Migration(migrations.Migration):

    dependencies = [
        ('autenticacion', '0021_venta_envio_campos'),
    ]

    operations = [
        migrations.AlterModelManagers(
            name='usuario',
            managers=[
                ('objects', autenticacion.models.UsuarioManager()),
            ],
        ),
        migrations.AddField(
            model_name='usuario',
            name='email_verificado',
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name='usuario',
            name='email_verificado_en',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='usuario',
            name='verificacion_enviada_en',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.RunPython(
            marcar_usuarios_existentes_verificados,
            reverse_code=migrations.RunPython.noop,
        ),
    ]
```
- **Why this works**: Existing production users get `email_verificado=True` during deploy; empty test DB has 0 rows during `migrate`, so new test signups start with `email_verificado=False`.

---

### 4.3 Auth Email & Token Service (`autenticacion/auth_emails.py`)

Create a focused service module `autenticacion/auth_emails.py`:
- **Constants**:
  - `EMAIL_VERIFICATION_SALT = 'autenticacion.email_verification.v1'`
  - `REENVIO_COOLDOWN_SEGUNDOS = 60`
- **Functions**:
  1. `generar_token_verificacion(usuario) -> str`:
     ```python
     return signing.dumps(
         {'uid': usuario.pk, 'email': usuario.email.strip().lower()},
         salt=EMAIL_VERIFICATION_SALT,
     )
     ```
  2. `validar_token_verificacion(token: str) -> dict`:
     - Calls `signing.loads(token, salt=EMAIL_VERIFICATION_SALT, max_age=settings.EMAIL_VERIFICATION_TIMEOUT)`.
     - Lets `signing.SignatureExpired` and `signing.BadSignature` propagate (or raises typed errors) so the view distinguishes `token_expired` vs `token_invalid`.
  3. `enviar_correo_verificacion(usuario, force: bool = False) -> bool`:
     - If `usuario.email_verificado`: return `False`.
     - If `not force` and `usuario.verificacion_enviada_en` and `(timezone.now() - usuario.verificacion_enviada_en) < timedelta(seconds=REENVIO_COOLDOWN_SEGUNDOS)`: return `False` (DB-backed multi-worker cooldown).
     - Builds URL: `f"{settings.FRONTEND_URL}/auth/verificar-email?token={quote(generar_token_verificacion(usuario))}"`.
     - Calls `send_mail(subject='Verifica tu correo electrónico — Amazonia Viva', message=..., from_email=settings.DEFAULT_FROM_EMAIL, recipient_list=[usuario.email], fail_silently=False)` inside `try/except Exception`:
       - On success: updates `usuario.verificacion_enviada_en = timezone.now()`, `usuario.save(update_fields=['verificacion_enviada_en'])`, returns `True`.
       - On exception: `logger.exception('No se pudo enviar el correo de verificación al usuario %s', usuario.pk)`, returns `False`.
  4. `enviar_correo_recuperacion(usuario) -> bool`:
     - Checks `usuario.is_active` and `usuario.has_usable_password()`.
     - Generates `uid = urlsafe_base64_encode(force_bytes(usuario.pk))` and `token = default_token_generator.make_token(usuario)`.
     - Builds URL: `f"{settings.FRONTEND_URL}/auth/restablecer-password?uid={uid}&token={quote(token)}"`.
     - Calls `send_mail(subject='Recuperación de contraseña — Amazonia Viva', message=..., from_email=settings.DEFAULT_FROM_EMAIL, recipient_list=[usuario.email], fail_silently=False)` inside `try/except Exception`:
       - Logs `logger.exception(...)` on failure and returns `False`; returns `True` on success.

---

### 4.4 Serializers (`autenticacion/serializers.py`)

1. **`EmailNormalizationMixin`** (used alongside `PasswordValidationMixin` in `AgenciaSerializer`, `ProveedorSerializers`, `TuristaSerializers`):
   - `validate_email(self, value)`:
     ```python
     email = (value or '').strip().lower()
     if Usuario.objects.filter(email__iexact=email).exists():
         raise serializers.ValidationError('Este correo electrónico ya está registrado.')
     return email
     ```
2. **`SerializersLogin(TokenObtainPairSerializer)`** (`autenticacion/serializers.py:108-128`):
   - Normalize `email` lookup or keep `super().validate(attrs)` and add email-verification enforcement **after** password authentication succeeds:
     ```python
     class EmailNotVerifiedError(APIException):
         status_code = 403
         default_code = 'email_not_verified'
         default_detail = 'Debes verificar tu correo electrónico antes de iniciar sesión.'

     class SerializersLogin(TokenObtainPairSerializer):
         def validate(self, attrs):
             if self.username_field in attrs and isinstance(attrs[self.username_field], str):
                 attrs[self.username_field] = attrs[self.username_field].strip()
             data = super().validate(attrs)
             if getattr(settings, 'EMAIL_VERIFICATION_REQUIRED', True) and not self.user.email_verificado:
                 raise EmailNotVerifiedError({
                     'error': 'Debes verificar tu correo electrónico antes de iniciar sesión.',
                     'code': 'email_not_verified',
                     'email_verificado': False,
                 })
             ...
             data['usuario'] = {
                 ...,
                 'email_verificado': self.user.email_verificado,
             }
             return data
     ```
   - Also check case-insensitive login compatibility: if a user registered `User@Test.com` previously and types `user@test.com`, `ModelBackend` queries `email__exact`. Optionally override `authenticate` or normalize `email` in `AgenciaSerializer`/`ProveedorSerializers`/`TuristaSerializers` + lookup `Usuario.objects.filter(email__iexact=raw_email).values_list('email', flat=True).first()` in `SerializersLogin.validate` before `super().validate(attrs)` so mixed-case legacy emails work too.
3. **Profile Serializers** (`AgenciaPerfilSerializer`, `ProveedorPerfilSerializer`, `TuristaPerfilSerializer`):
   - Include `'email_verificado'` in `fields` and `read_only_fields` (used by `perfil-turista.vue` / `perfil-empresa.vue`).
4. **Input Validation Serializers for New Endpoints**:
   - `VerificarEmailTokenSerializer`: `token = serializers.CharField(required=True, allow_blank=False)`
   - `EmailSolicitudSerializer`: `email = serializers.EmailField(required=True)` (lowercases & strips in `validate_email`)
   - `ConfirmarResetPasswordSerializer`: `uid = serializers.CharField(required=True)`, `token = serializers.CharField(required=True)`, `new_password = serializers.CharField(required=True, write_only=True)`, `confirm_password = serializers.CharField(required=False, write_only=True)` (if `confirm_password` is provided and `!= new_password`, raise `ValidationError`).

---

### 4.5 Views & URLs (`autenticacion/views.py`, `autenticacion/urls.py`)

#### Registration Views (`RegistroAgencia`, `RegistroProveedor`, `RegistroTurista` at `views.py:44-83`)
- Add `authentication_classes = []` and `throttle_classes = [CredentialsThrottle]` (or `RegistroThrottle` `10/minute` using `IntentosCredenciales` with prefix `'registro:'` so signup doesn't share the 5/min login bucket).
- After `usuario = serializer.save()`:
  - If `getattr(settings, 'EMAIL_VERIFICATION_REQUIRED', True)`:
    - `enviado = enviar_correo_verificacion(usuario, force=True)`
    - Return `201 Created`:
      ```json
      {
        "mensaje": "... Revisa tu correo electrónico para verificar tu cuenta.",
        "exito": true,
        "requiere_verificacion": true,
        "email_enviado": true
      }
      ```
  - Else:
    - `usuario.email_verificado = True; usuario.email_verificado_en = timezone.now(); usuario.save(...)`
    - Return `201 Created` with `"requiere_verificacion": false`.

#### Existing `VerificarEmail` (`views.py:86-113`)
- Keep `/api/verificaremail/` untouched in contract (use `email__iexact` on `Usuario.objects.filter(email__iexact=formEmail)` for consistency).

#### New Endpoints in `autenticacion/urls.py`
| Route | View | Auth / Perm / Throttle | Request | Responses |
|---|---|---|---|---|
| `POST /api/auth/verificar-email/` | `ConfirmarVerificacionEmailView` | `authentication_classes = []`, `AllowAny`, `CredentialsThrottle` | `{ "token": "..." }` | `200`: `{"exito": true, "mensaje": "..."}` <br> `400`: `{"error": "...", "code": "token_expired" \| "token_invalid" \| "already_verified"}` |
| `POST /api/auth/reenviar-verificacion/` | `ReenviarVerificacionEmailView` | `authentication_classes = []`, `AllowAny`, `CredentialsThrottle` | `{ "email": "..." }` | `200`: `{"exito": true, "mensaje": "Si el correo existe y está pendiente de verificación, recibirás un nuevo enlace."}` (always 200 on valid email format — non-enumeration) <br> `400`: invalid email format <br> `429`: throttled |
| `POST /api/auth/password-reset/` | `SolicitarRecuperacionPasswordView` | `authentication_classes = []`, `AllowAny`, `CredentialsThrottle` | `{ "email": "..." }` | `200`: `{"exito": true, "mensaje": "Si existe una cuenta asociada a ese correo, recibirás las instrucciones para restablecer tu contraseña."}` (always 200 — non-enumeration) <br> `400`: invalid email format <br> `429`: throttled |
| `POST /api/auth/password-reset/confirm/` | `ConfirmarRecuperacionPasswordView` | `authentication_classes = []`, `AllowAny`, `CredentialsThrottle` | `{ "uid": "...", "token": "...", "new_password": "...", "confirm_password": "..." }` | `200`: `{"exito": true, "mensaje": "Contraseña restablecida exitosamente."}` <br> `400`: `token_invalid`, password mismatch, or Django `AUTH_PASSWORD_VALIDATORS` errors <br> `429`: throttled |

#### Behavioral Details
- **`ConfirmarVerificacionEmailView`**:
  - Inside `@transaction.atomic`:
    - Validates signature & `max_age=settings.EMAIL_VERIFICATION_TIMEOUT`.
    - Locks row: `user = Usuario.objects.select_for_update().filter(pk=payload['uid'], is_active=True).first()`.
    - Verifies `user is not None` and `user.email.strip().lower() == payload['email']`.
    - If `user.email_verificado` is already `True` -> returns `400` (`code: 'already_verified'`) for strict single-use invalidation.
    - Sets `user.email_verificado = True`, `user.email_verificado_en = timezone.now()`, `user.save(update_fields=['email_verificado', 'email_verificado_en'])`.
- **`ConfirmarRecuperacionPasswordView`**:
  - Decodes `uid` safely (`urlsafe_base64_decode` catching `(TypeError, ValueError, OverflowError)`).
  - Checks `user` exists, `user.is_active`, and `default_token_generator.check_token(user, token)`.
  - Validates `new_password` via `django.contrib.auth.password_validation.validate_password(new_password, user)`.
  - Inside `@transaction.atomic`:
    - `user.set_password(new_password)`
    - If `not user.email_verificado`: sets `email_verificado = True`, `email_verificado_en = timezone.now()`.
    - `user.save(...)` (changing `user.password` automatically invalidates all `default_token_generator` tokens!).
    - Blacklists all `OutstandingToken.objects.filter(user=user)` via `BlacklistedToken.objects.get_or_create(token=ot)`.
- **Throttle Isolation**: Subclass `CredentialsThrottle` (or parameterize `scope_prefix`) for email/reset views (`AuthEmailThrottle` with prefix `'auth_email:'` vs `'login:'`), OR keep `CredentialsThrottle` (`5/minute` per IP/email). Using an endpoint-scoped subclass reusing `IntentosCredenciales` prevents a user's signup + resend + reset within 1 minute from colliding with the login bucket while maintaining DB-backed `5/minute` protection.

---

### 4.6 Frontend Specification (`frontend_project/src/`)

1. **Router (`frontend_project/src/router/index.js`)**:
   - Add routes (lazy-loaded):
     - `{ path: '/auth/verificar-email', name: 'auth_verificar_email', component: () => import('@/views/verificar-email.vue') }`
     - `{ path: '/auth/recuperar-password', name: 'auth_recuperar_password', component: () => import('@/views/recuperar-password.vue') }`
     - `{ path: '/auth/restablecer-password', name: 'auth_restablecer_password', component: () => import('@/views/restablecer-password.vue') }`
   - Update `publicPaths` (`line 210`): add `'/auth/verificar-email'`, `'/auth/recuperar-password'`, `'/auth/restablecer-password'`.
   - Keep `if (['/auth/login', '/auth/signup'].includes(to.path))` (`line 222`) restricted to login/signup so email-link landings work even if a token exists in `localStorage`.

2. **App Shell (`frontend_project/src/App.vue:9`)**:
   - Update `esRutaAutenticacion` to `computed(() => route.path.startsWith('/auth/'))` so `<Header>` and `<Footer>` stay hidden across all 5 `<AuthLayout>` pages.

3. **Axios Interceptor (`frontend_project/src/api/axios.js:17`)**:
   - Extend skip regex to `/(?:login|confirmar-password|token\/refresh|auth\/)\//`.

4. **`frontend_project/src/views/signup.vue`**:
   - Modify `registrarCuenta()` (`lines 206-214`):
     - If `respuesta.data.requiere_verificacion !== false`: do **not** call `iniciarSesion()`. Set `registroPendienteVerificacion = true`, `emailRegistrado = datos.email`, `emailEnviado = respuesta.data.email_enviado !== false`.
     - Render pending-verification panel inside `<AuthLayout>` with:
       - Clear message showing `emailRegistrado`
       - Warning if `emailEnviado === false`
       - **"Reenviar correo de verificación"** button (`POST api/auth/reenviar-verificacion/`) with 60s countdown cooldown and status banner
       - `<router-link to="/auth/login">Ir a iniciar sesión</router-link>`

5. **`frontend_project/src/views/login.vue`**:
   - Add `<router-link to="/auth/recuperar-password">¿Olvidaste tu contraseña?</router-link>` in the password field header/footer.
   - Update `catch (error)` (`lines 39-43`):
     - `403` with `error.response?.data?.code === 'email_not_verified'`: display verification-required alert + **"Reenviar correo de verificación"** button (`POST api/auth/reenviar-verificacion/` with `{ email }`, 60s cooldown, feedback state).
     - `429`: display rate-limit message (`"Demasiados intentos. Espera un minuto e inténtalo de nuevo."`).
     - Other `error.response`: keep wrong-credentials message.

6. **New Views (all wrapped in `<AuthLayout>` matching `login.vue` styles)**:
   - **`frontend_project/src/views/verificar-email.vue`**:
     - On mount, reads `route.query.token`.
     - If token present, calls `POST api/auth/verificar-email/` with `{ token }`.
     - Displays `cargando` spinner -> `200` success card with `<router-link to="/auth/login">Iniciar sesión</router-link>`, or `400` (`already_verified` -> friendly message + login link; `token_expired` / `token_invalid` -> error + inline resend email form calling `POST api/auth/reenviar-verificacion/`).
   - **`frontend_project/src/views/recuperar-password.vue`**:
     - Email form calling `POST api/auth/password-reset/` with `{ email }`.
     - Shows generic success confirmation upon `200` + back link to `/auth/login`.
   - **`frontend_project/src/views/restablecer-password.vue`**:
     - Reads `route.query.uid` and `route.query.token`; if missing, shows invalid-link state with link to `/auth/recuperar-password`.
     - Form with `new_password` and `confirm_password` (client-side min 8 chars + equality check, show/hide toggles).
     - Submits `POST api/auth/password-reset/confirm/`; on `200`, shows success state + `<router-link to="/auth/login">Iniciar sesión</router-link>`; on `400`, renders server validation errors (`new_password` / `error`) and link to request a new token if expired/invalid.

---

### 4.7 Automated Test Plan (`autenticacion/tests.py`)

Add a dedicated `AuthVerificationAndRecoveryTests(TestCase)` class (with `@override_settings(DEBUG=True, SECURE_SSL_REDIRECT=False, FRONTEND_URL='https://amazoniaviva.adsoproject.dev', EMAIL_VERIFICATION_REQUIRED=True, PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])`):

1. **`test_signup_creates_unverified_user_and_sends_verification_email`** (for tourist, agency, and provider):
   - `POST /api/signup/turista/` (and `/agencia/`, `/proveedor/`) returns `201` with `requiere_verificacion=True`, `email_enviado=True`.
   - User created with `email_verificado=False`, `is_active=True`, `email` normalized lowercase.
   - `len(mail.outbox) == 1`, recipient matches user email, body contains `https://amazoniaviva.adsoproject.dev/auth/verificar-email?token=`.
2. **`test_login_blocked_until_email_verified_and_allowed_after`**:
   - Unverified user with **correct** password gets `403` with `code='email_not_verified'`.
   - Unverified user with **wrong** password still gets `401` (non-enumeration).
   - `POST /api/auth/verificar-email/` with extracted token returns `200`, sets `email_verificado=True` and `email_verificado_en` not null.
   - Subsequent `POST /api/login/` with valid credentials returns `200` with `access`, `refresh`, and `usuario.email_verificado=True`.
3. **`test_verification_token_single_use_invalid_and_expired`**:
   - Reusing the already-verified token returns `400` (`code='already_verified'`).
   - Tampered/malformed token returns `400` (`code='token_invalid'`).
   - Expired token (simulated via `@override_settings(EMAIL_VERIFICATION_TIMEOUT=-1)` or `patch` on `signing.loads` raising `SignatureExpired`) returns `400` (`code='token_expired'`).
4. **`test_resend_verification_non_enumeration_cooldown_and_throttle`**:
   - Unknown email (`nonexistent@example.test`) and already-verified email both return `200` and produce `0` emails in `mail.outbox`.
   - Unverified user beyond cooldown receives a new verification email (`len(mail.outbox) == 1`); immediate second resend within 60s returns `200` without sending duplicate email; exceeding `5/minute` returns `429`.
5. **`test_email_verification_flag_disabled_allows_immediate_login`**:
   - With `@override_settings(EMAIL_VERIFICATION_REQUIRED=False)`, `POST /api/login/` succeeds (`200`) even if `email_verificado=False`.
6. **`test_password_reset_request_non_enumeration_and_sends_email`**:
   - Unknown email returns `200` and `len(mail.outbox) == 0`.
   - Existing user (including mixed-case input `'  Turista@Example.Test  '`) returns `200`, `len(mail.outbox) == 1`, body contains `/auth/restablecer-password?uid=...&token=...`.
   - Inactive user (`is_active=False`) returns `200` and sends `0` emails.
   - Exceeding throttle returns `429`.
7. **`test_password_reset_confirm_validates_password_blacklists_jwt_and_invalidates_token`**:
   - Issue a `RefreshToken.for_user(user)` prior to reset.
   - Weak password (`'123'`) or mismatched `confirm_password` returns `400` and leaves password unchanged.
   - Valid `POST /api/auth/password-reset/confirm/` returns `200`.
   - Old password rejected (`401`); new password accepted (`200`) on `POST /api/login/`.
   - Old `RefreshToken` is blacklisted (`POST /api/token/refresh/` returns `401`).
   - Replaying the same `uid` + `token` a second time returns `400` (`code='token_invalid'`).
8. **`test_password_reset_confirm_rejects_invalid_or_expired_token`**:
   - Bad `uid`, bad `token`, or `@override_settings(PASSWORD_RESET_TIMEOUT=-1)` returns `400` (`code='token_invalid'`).
9. **Existing regression checks**:
   - `test_password_validation_and_hidden_password` (`tests.py:135`) and `test_login_throttled` (`tests.py:151`) continue passing without modification.

---

## 5. Verification Method

Once implemented in `M5_auth_legal_mocks`, independently verify in an environment with Django 6.0.2 and Node/Vite installed:

1. **Django system & migration checks**:
   ```bash
   python manage.py check
   python manage.py makemigrations --check --dry-run
   DEBUG=false python manage.py check --deploy --tag security --fail-level WARNING
   ```
   - **Pass criteria**: All 3 commands exit `0` with no unapplied model changes (`0022_usuario_verificacion_email.py` in sync).

2. **Backend test suite**:
   ```bash
   python manage.py test autenticacion --noinput
   ```
   - **Pass criteria**: All existing `126+` tests and all new `AuthVerificationAndRecoveryTests` cases pass (`exit 0`), confirming `test_login_throttled`, `test_password_validation_and_hidden_password`, `mail.outbox` assertions, single-use token invalidation, and JWT blacklisting.

3. **Frontend build & route inspection**:
   ```bash
   cd frontend_project && npm ci && npm run build
   ```
   - **Pass criteria**: Vite production build exits `0` with no broken imports for `verificar-email.vue`, `recuperar-password.vue`, `restablecer-password.vue`, `login.vue`, `signup.vue`, `router/index.js`, or `App.vue`.

4. **Invalidation Conditions**:
   - Any failure in `makemigrations --check --dry-run` (model/migration drift).
   - Any `403`/`401` regression in existing `autenticacion/tests.py` tests.
   - Any enumeration leak (non-`200` status or differing response body for unknown vs known emails on `/api/auth/password-reset/` or `/api/auth/reenviar-verificacion/`).
   - Any reuse of a verification or password-reset token returning `200`.
