# Handoff Report — `worker_m5_backend_r2` (`M5_auth_legal_mocks`: `P0-09` & `P0-10` Backend)

- **Type**: Hard Handoff (All M5 backend implementation and automated tests complete; static/AST/versioning checks executed)
- **Branch**: `docs/mej-005-pagos`
- **Protected Branch (`main`)**: Untouched at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`

---

## 1. Observation

### 1.1 Prior Partial Work Audited
Upon inspection of `git status` and diffs left by `worker_m5_backend`, the following backend files had already been updated/created on branch `docs/mej-005-pagos` while `autenticacion/tests.py` still lacked M5 test updates and test suites:
- **`amazoniaviva/settings.py:25-62`**: Configured `EMAIL_BACKEND`, `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_USE_TLS`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_TIMEOUT=10`, `DEFAULT_FROM_EMAIL` (fallback `'noreply@amazoniaviva.local'`), `FRONTEND_URL`, `EMAIL_VERIFICATION_REQUIRED=True`, `EMAIL_VERIFICATION_TIMEOUT=86400`, `PASSWORD_RESET_TIMEOUT=3600`, and `CORPORATE_*` (`CORPORATE_LEGAL_NAME`, `CORPORATE_NIT`, `CORPORATE_RNT`, `CORPORATE_SUPPORT_EMAIL`, `CORPORATE_PRIVACY_EMAIL`, `CORPORATE_SUPPORT_PHONE`, `CORPORATE_CITY`).
- **`.env.example:15-32`**: Documented all new email and `CORPORATE_*` environment variables.
- **`autenticacion/models.py:10-77`**: Added `UsuarioManager(UserManager)` setting `email_verificado=True` and `email_verificado_en=timezone.now()` in `create_superuser`; added `email_verificado`, `email_verificado_en`, `verificacion_enviada_en`, `terminos_aceptados_en`, `objects = UsuarioManager()`, and `class Meta(AbstractUser.Meta)` index `idx_usuario_email_verificado` on `Usuario`; added `documentos_verificados_admin = models.BooleanField(default=False)` on `Agencia` and `Proveedor`.
- **`autenticacion/migrations/0022_usuario_verificacion_terminos_docs.py:1-87`**: Single coordinated M5 migration depending on `('autenticacion', '0021_venta_envio_campos')` with `AlterModelManagers` on `usuario`, `agencia`, `proveedor`, `turista` (matching `0001_initial.py`), all 6 `AddField` operations, `AddIndex` (`idx_usuario_email_verificado`), and `RunPython` (`marcar_usuarios_existentes_verificados`) marking existing rows verified.
- **`autenticacion/admin.py:1-51`**: Registered `UsuarioAdmin`, `AgenciaAdmin`, `ProveedorAdmin`, `TuristaAdmin` exposing `documentos_verificados_admin` (`list_editable`), `email_verificado`, and read-only timestamps.
- **`autenticacion/auth_emails.py:1-109`**: Implemented `generar_token_verificacion`, `validar_token_verificacion` (`django.core.signing`, `EMAIL_VERIFICATION_TIMEOUT`), `enviar_correo_verificacion` (60s DB cooldown via `verificacion_enviada_en`, `send_mail(..., fail_silently=False)` caught & logged), and `enviar_correo_recuperacion` (`urlsafe_base64_encode` + `default_token_generator`).
- **`autenticacion/throttles.py:1-54`**: Added `AuthEmailThrottle` (`scope_prefix='auth_email:'`, `max_attempts=5`) and `RegistroThrottle` (`scope_prefix='registro:'`, `max_attempts=10`).
- **`autenticacion/operaciones_pedidos.py:12-61`**: Added `calcular_politica_cancelacion_tour` (`America/Bogota` via `timezone.localdate()`, tiers `>=30: 100%`, `15..29: 80%`, `7..14: 40%`, `0..6: 0%`, `agencia=True: 100%`), preserving `cancelar_tour` (`reserva.fecha >= timezone.localdate()`).
- **`autenticacion/serializers.py`**:
  - `EmailNormalizationMixin` & `PasswordValidationMixin` (`acepta_terminos` required `True`, persists `terminos_aceptados_en=timezone.now()`, `email__iexact` uniqueness, lowercased `email`) on `AgenciaSerializer`, `ProveedorSerializers`, `TuristaSerializers`.
  - `SerializersLogin` (`147-187`): case-insensitive email lookup, `super().validate(attrs)` first (preserving `401` on wrong password), `EmailNotVerifiedError` (`403`, `code='email_not_verified'`, `email_verificado=False`), and `email_verificado` in `data['usuario']`.
  - `VerificarEmailTokenSerializer`, `EmailSolicitudSerializer`, `ConfirmarResetPasswordSerializer` (`190-211`).
  - `SerializerCatalogoTour` (`556-582`) & `SerializerCatalogoProducto` (`626-674`): `proveedor_validado` strictly from `documentos_verificados_admin`, `documentacion_registrada` from `.strip()`.
  - `AgenciaPerfilSerializer` (`962-1095`), `ProveedorPerfilSerializer` (`1097-1180`), `TuristaPerfilSerializer` (`1182-1205`): read-only `email_verificado`, `documentos_verificados_admin`, `documentacion_registrada`; `_normalizar_doc_legal` (`""` -> `None`), `NIT_RUT_REGEX` (`^\d{6,12}(-\d)?$`), `RNT_REGEX` (`^\d{4,10}$`), immutability + 30-day RNT lock (fixed stale `300 segundos` comment).
- **`autenticacion/views.py` & `autenticacion/urls.py`**:
  - Deleted `autenticacion/fixtures/datos_gobierno.json`; removed `VerificarCredenciales` (plus unused `import time`/`os` and `from django.core.mail import send_mail`) and `/api/verificar-credenciales/` URL.
  - Updated `RegistroAgencia`, `RegistroProveedor`, `RegistroTurista` (`authentication_classes=[]`, `RegistroThrottle`, `_respuesta_registro`), `VerificarEmail` (`email__iexact`).
  - Added `ConfirmarVerificacionEmailView` (`POST /api/auth/verificar-email/`, `@transaction.atomic` + `select_for_update()`), `ReenviarVerificacionEmailView` (`POST /api/auth/reenviar-verificacion/`), `SolicitarRecuperacionPasswordView` (`POST /api/auth/password-reset/`), `ConfirmarRecuperacionPasswordView` (`POST /api/auth/password-reset/confirm/`, validates `AUTH_PASSWORD_VALIDATORS`, blacklists `OutstandingToken`s), and `ConfigLegalView` (`GET /api/config/legal/`).
  - Updated `CatalogoTours` (`865-866,894-895`) and `CatalogoProductos` (`1021-1022,1039-1040`) to use `COALESCE(documentos_verificados_admin, FALSE) AS proveedor_validado` and `COALESCE(TRIM(...), '') <> '' AS documentacion_registrada`.
  - Updated `MisReservasView` (`2015-2050`), `CancelarReservaView` (`2065-2093`, docstring fixed), and `GestionLogisticaAgenciaAPIView` (`2305-2340`).

### 1.2 Changes Implemented by `worker_m5_backend_r2`
Edited `/home/patrick/Documentos/Proyectos/Amazonia-Viva/autenticacion/tests.py`:
- Added imports (`os`, `parse_qs`, `urlparse`, `settings`, `default_token_generator`, `mail`, `signing`, `BlacklistedToken`) at lines 8-20.
- Updated `test_password_validation_and_hidden_password` at line 143 to pass `'acepta_terminos': True`.
- Appended 3 comprehensive test classes (lines 2686-3432):
  1. `AuthVerificationAndRecoveryTests`: covers all 3 signup roles + email normalization + `mail.outbox` URL, `401` vs `403 email_not_verified` vs `200` after verification, single-use `already_verified` / `token_invalid` / `token_expired`, non-enumerating resend + 60s cooldown + `429` throttle, `EMAIL_VERIFICATION_REQUIRED=False`, non-enumerating password reset + inactive user + `429` throttle, password reset confirmation (`AUTH_PASSWORD_VALIDATORS`, `confirm_password`, `BlacklistedToken` + `401` on refresh, token invalidation), invalid/expired reset tokens, and `Usuario.objects.create_superuser`.
  2. `LegalVerificationRemovalTests`: verifies `datos_gobierno.json` absence, `VerificarCredenciales` removal, `404` on `/api/verificar-credenciales/`, direct `PATCH /api/perfil/` save & regex validation & blank normalization & immutability & 30-day RNT renewal & `documentos_verificados_admin` read-only protection, `CatalogoTours`/`CatalogoProductos` `proveedor_validado` vs `documentacion_registrada` (including empty string `""` SQL bug regression), and `DashboardKPIsView` zero-state & `403` for tourists (checking `chart_data['series'][0]['data']`).
  3. `ConfigLegalAndCancellationTests`: verifies `GET /api/config/legal/` defaults & `@override_settings` overrides, `acepta_terminos` enforcement & `terminos_aceptados_en` persistence across all 3 signup roles, `calcular_politica_cancelacion_tour` boundary values (`30, 29, 15, 14, 7, 6, 0, -1, agencia=True`), `MisReservasView` `politica_cancelacion`, `CancelarReservaView` response fields, and `GestionLogisticaAgenciaAPIView` `cancelaciones` truthfulness (`Rechazado`/`Agencia` `100%` vs `Cancelado`/`Turista` `None`).

### 1.3 Command Verification Outputs
- `git rev-parse main && git branch --show-current`:
  - `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (`main` untouched)
  - `docs/mej-005-pagos`
- `python3 scripts/versionamiento.py check`:
  - `Versión consistente: 5.28.1` (exit `0`)
- `python3 -m unittest discover -s tests -v`:
  - `Ran 22 tests in 2.459s` — `OK` (exit `0`)
- Python AST parse across `amazoniaviva/` and `autenticacion/` + fixture check:
  - `AST_OK: 74 Python files parsed cleanly`
  - `FIXTURE_ABSENT_OK`
- `grep -rnE "VerificarCredenciales|verificar-credenciales|datos_gobierno|8 o más días|300 segundos|time\.sleep" autenticacion/ amazoniaviva/`:
  - `0` matches in source files.
- `python3 manage.py check`:
  - Exited with `ModuleNotFoundError: No module named 'django'` (sandbox lacks Django/Node runtimes).

---

## 2. Logic Chain
1. Auditing all prior edits from `worker_m5_backend` confirmed every M5 specification in `explorer_m5_1`, `explorer_m5_2`, and `explorer_m5_3` (including coordinated migration `0022_usuario_verificacion_terminos_docs.py` with `AlterModelManagers` matching `0001_initial.py`, `AuthEmailThrottle`/`RegistroThrottle`, Option B `documentos_verificados_admin`, `ConfigLegalView`, and `calcular_politica_cancelacion_tour`) was accurately implemented, except `autenticacion/tests.py` had not yet been updated.
2. Updating `test_password_validation_and_hidden_password` with `'acepta_terminos': True` keeps existing regression tests compatible with mandatory Ley 1581 consent, while adding `AuthVerificationAndRecoveryTests`, `LegalVerificationRemovalTests`, and `ConfigLegalAndCancellationTests` covers all `P0-09` and `P0-10` backend contracts and edge cases (inspecting `views.py` directly confirmed `chart_data['series'][0]['data']` format).
3. Running `versionamiento.py check`, `tests/test_versionamiento.py`, AST parsing across all 74 Python files, and `git rev-parse main` confirmed syntactic integrity, repo versioning consistency, and `main` preservation.

---

## 3. Caveats
- **Runtime environment**: Python `3.14.9` is installed, but `django` and `node`/`npm` are not installed in this sandbox (`ModuleNotFoundError: No module named 'django'`). Consequently, Django runtime checks (`manage.py check`, `makemigrations --check --dry-run`, `check --deploy`, and `manage.py test autenticacion --noinput`) could not be executed locally and must run in CI / an environment with project dependencies installed.
- **Unmodified scope**: `frontend_project/**` and `autenticacion/compras.py` were not modified by `worker_m5_backend_r2`.

---

## 4. Conclusion
All backend changes and automated tests for `M5_auth_legal_mocks` (`P0-09` and `P0-10`) are complete on branch `docs/mej-005-pagos`, `main` remains untouched at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`, and all locally runnable validations (`versionamiento.py check`, 22/22 `unittest` tests, 74/74 Python AST parses, fixture removal check) pass.

---

## 5. Verification Method
Run in an environment with Django 6.0.2 + project requirements installed:
```bash
git rev-parse main  # must equal 8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7
test ! -f autenticacion/fixtures/datos_gobierno.json
python scripts/versionamiento.py check
python -m unittest discover -s tests -v
python manage.py check
python manage.py makemigrations --check --dry-run
DEBUG=false python manage.py check --deploy --tag security --fail-level WARNING
python manage.py test autenticacion --noinput
```
**Invalidation conditions**:
- Any non-zero exit from `makemigrations --check --dry-run` (drift between `models.py` and `0022_usuario_verificacion_terminos_docs.py`).
- Any failure in `AuthVerificationAndRecoveryTests`, `LegalVerificationRemovalTests`, `ConfigLegalAndCancellationTests`, or existing `autenticacion` tests.
- Any modification to `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`).
