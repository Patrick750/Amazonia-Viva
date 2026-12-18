# Handoff Report — `explorer_m5_i2_2` (`M5_auth_legal_mocks` Iteration 2 Test Suite Audit)

- **Type**: Hard Handoff
- **Scope**: Exhaustive audit of `autenticacion/tests.py:2680-3432` against `autenticacion/views.py`, `autenticacion/serializers.py`, `autenticacion/urls.py`, `autenticacion/models.py`, `autenticacion/throttles.py`, `autenticacion/auth_emails.py`, `autenticacion/operaciones_pedidos.py`, `autenticacion/permissions.py`, and `amazoniaviva/settings.py`.

**Core Summary**: `reviewer_m5_1` Finding 1 (`tests.py:2818` vs `EmailNotVerifiedError` in `serializers.py:153-175`) and Finding 2 (`tests.py:3193, 3206, 3218` indexing `['results']` on `CatalogoProductos`'s `list` response) are the only deterministic runtime failures in `autenticacion/tests.py:2680-3432`. Finding 4 (`tests.py:3284-3331` consuming 9/10 of `RegistroThrottle`) and a 5/5 `AuthEmailThrottle` ceiling in `tests.py:2998-3057` are valid fragility risks; all other endpoint URLs, HTTP methods, response keys, status codes, and field types match backend views and serializers verbatim.

---

## 1. Observation

### 1.1 Confirmed Mismatches & Fragilities in `autenticacion/tests.py:2680-3432`

1. **Finding 2 (Critical — `TypeError` on `CatalogoProductos`)**:
   - `autenticacion/views.py:1073` (`CatalogoProductos.get`) returns `Response(resultado)` where `resultado` is a Python `list` (`[]` initialized at `views.py:1035`).
   - `autenticacion/tests.py:2115` (`prods = self.client.get('/api/catalogo/productos/').data`) already treats it as a `list`.
   - `autenticacion/tests.py:3193, 3206, 3218` (`LegalVerificationRemovalTests.test_catalogo_proveedor_validado_requires_admin_verification_and_blank_strings_ignored`) index `['results']`:
     - Line `3193`: `prod_item = next(x for x in prods_blank.data['results'] if x['id'] == self.producto.pk)`
     - Line `3206`: `prod_item = next(x for x in prods_reg.data['results'] if x['id'] == self.producto.pk)`
     - Line `3218`: `prod_item = next(x for x in prods_verif.data['results'] if x['id'] == self.producto.pk)`
   - Contrast with `CatalogoTours.get` (`autenticacion/views.py:919-925`), which returns `{'count': ..., 'page': ..., 'page_size': ..., 'total_pages': ..., 'results': resultado}`; therefore `tours_blank.data['results']`, `tours_reg.data['results']`, and `tours_verif.data['results']` at `tests.py:3187, 3201, 3214` are correct.

2. **Finding 1 (Critical — `EmailNotVerifiedError` Boolean Coercion Check)**:
   - `autenticacion/serializers.py:153-156, 171-175` raises `EmailNotVerifiedError({'error': ..., 'code': 'email_not_verified', 'email_verificado': False})`. Under stock DRF `APIException`, `False` is coerced to `ErrorDetail('False', code='email_not_verified')`.
   - `autenticacion/tests.py:2818` asserts `self.assertFalse(blocked.data['email_verificado'])`.
   - Once `EmailNotVerifiedError` is fixed in `serializers.py`, tightening `tests.py:2818` to `self.assertIs(blocked.data['email_verificado'], False)` guarantees the value is a genuine JSON boolean `False` and not a string.

3. **Finding 4 (Minor — `RegistroThrottle` 9/10 Budget in Single `TestCase` Method)**:
   - `autenticacion/throttles.py:50-53`: `RegistroThrottle` sets `scope_prefix = 'registro:'` and `max_attempts = 10` per IP (`ip:` + `REMOTE_ADDR`) per 60s window.
   - `autenticacion/tests.py:3284-3331` (`test_signup_requires_acepta_terminos_and_persists_timestamp`) makes `3 roles × 3 POSTs = 9` requests within a single `TestCase` method (`res_missing`, `res_false`, `res_true` for turista, agencia, proveedor), consuming `9/10` IP attempts.

4. **Additional Minor Throttle Ceiling Observation (`tests.py:2998-3057`)**:
   - `autenticacion/throttles.py:44-47`: `AuthEmailThrottle` has `max_attempts = 5` per IP per 60s window.
   - `autenticacion/tests.py:2998-3057` (`test_password_reset_confirm_validates_password_blacklists_jwt_and_invalidates_token`) executes **5** calls to `AuthEmailThrottle`-protected endpoints (`/api/auth/password-reset/` at line `3009`, and `/api/auth/password-reset/confirm/` at lines `3014`, `3022`, `3030`, `3051`).
   - Similarly, `test_verification_token_single_use_invalid_and_expired` (`tests.py:2838-2877`) executes **4** `AuthEmailThrottle` calls (lines `2855`, `2858`, `2862`, `2875`).
   - Both pass under `TestCase` per-method transaction rollback (5 <= 5 and 4 <= 5), but `3051` sits at the exact 5/5 ceiling.

### 1.2 Full Endpoint-by-Endpoint Audit Matrix (`tests.py:2680-3432`)

| Test Range | Endpoint / Function | View / Target | Response Shape & Field Verification | Status |
|---|---|---|---|---|
| `2680-2684` | `POST /api/carrito/` | `CarritoView.post` (`views.py:1213-1252`) | `200`, `Items` updated (`cantidad=2`, `fecha_reserva=fecha_flex`) | `PASS` |
| `2707-2786` | `POST /api/signup/{turista,agencia,proveedor}/`, `POST /api/verificaremail/` | `Registro*`, `_respuesta_registro` (`views.py:53-117`), `VerificarEmail` (`views.py:120-148`) | `201` `{exito, requiere_verificacion, email_enviado}`; `400` `'email'` key; `200` `{'email': True}`; `4/10` `RegistroThrottle`, `1/5` `CredentialsThrottle` | `PASS` |
| `2788-2836` | `POST /api/signup/turista/`, `POST /api/login/`, `POST /api/auth/verificar-email/` | `SerializersLogin` (`serializers.py:160-194`), `ConfirmarVerificacionEmailView` (`views.py:151-215`) | Line `2818` fails on `ErrorDetail('False')` unless `EmailNotVerifiedError` is fixed; `2820-2836` (`exito`, `access`, `refresh`, `usuario.email_verificado`) match; `3/5` `CredentialsThrottle`, `1/5` `AuthEmailThrottle` | `FAIL (Finding 1)` |
| `2838-2877` | `POST /api/signup/turista/`, `POST /api/auth/verificar-email/` | `ConfirmarVerificacionEmailView` (`views.py:151-215`), `auth_emails.py:19-32` | `200`, `400` `code` (`already_verified`, `token_invalid`, `token_expired`); `EMAIL_VERIFICATION_TIMEOUT=-1` triggers `SignatureExpired` (`0 > -1`); `4/5` `AuthEmailThrottle` | `PASS` |
| `2879-2928` | `POST /api/auth/reenviar-verificacion/`, `POST /api/signup/turista/` | `ReenviarVerificacionEmailView` (`views.py:218-239`), `auth_emails.py:35-74` | `200` non-enumerating; 60s cooldown via `verificacion_enviada_en`; resets `IntentosCredenciales` at `2922`, tests 5×`200` + 6th `429` | `PASS` |
| `2929-2961` | `POST /api/login/`, `POST /api/signup/turista/` (`EMAIL_VERIFICATION_REQUIRED=False`) | `SerializersLogin`, `_respuesta_registro` (`views.py:66-77`) | `200` with `access`; `201` with `requiere_verificacion=False` and `email_verificado=True` | `PASS` |
| `2963-2996` | `POST /api/auth/password-reset/` | `SolicitarRecuperacionPasswordView` (`views.py:242-263`), `EmailSolicitudSerializer` (`serializers.py:201-205`) | `EmailField` trims whitespace before validation (`2987`); `200` non-enumerating; resets `IntentosCredenciales` at `2993`, tests 5×`200` + 6th `429` | `PASS` |
| `2998-3058` | `POST /api/auth/password-reset/`, `/confirm/`, `/api/login/`, `/api/token/refresh/` | `ConfirmarRecuperacionPasswordView` (`views.py:266-330`), `ConfirmarResetPasswordSerializer` (`serializers.py:208-217`) | `400` `new_password` (`3020`), `confirm_password` (`3028`), `200` `exito` (`3036`), JWT blacklisted (`3040`, `3049`), `400` `token_invalid` (`3057`); **5/5** `AuthEmailThrottle` | `PASS (5/5 ceiling)` |
| `3059-3096` | `POST /api/auth/password-reset/confirm/` | `ConfirmarRecuperacionPasswordView` (`views.py:280-293`) | Invalid `uid` `'YWJj'` (`ValueError`), bad token, `PASSWORD_RESET_TIMEOUT=-1` -> all `400` `code='token_invalid'`; `3/5` `AuthEmailThrottle` | `PASS` |
| `3098-3105` | `Usuario.objects.create_superuser(...)` | `UsuarioManager` (`models.py:10-14`) | Sets `email_verificado=True`, `email_verificado_en` populated | `PASS` |
| `3118-3128` | `POST /api/verificar-credenciales/` | `urls.py` & `views.py` | Fixture file absent, view removed, `404` for anon & all roles | `PASS` |
| `3130-3179` | `PATCH /api/perfil/` | `PerfilView` (`views.py:1667-1720`), `AgenciaPerfilSerializer` (`962-1073`), `ProveedorPerfilSerializer` (`1076-1146`) | Regex validation (`400`), `documentos_verificados_admin` `read_only` (`False`), `documentacion_registrada`, `nit`/`rut` immutable (`400`), 30-day `rnt` lock (`400` then `200` after `-31d`), blank normalization to `None` when unset | `PASS` |
| `3181-3219` | `GET /api/catalogo/tours/`, `GET /api/catalogo/productos/` | `CatalogoTours` (`views.py:805-925`), `CatalogoProductos` (`views.py:994-1077`) | `tours_*.data['results']` matches `CatalogoTours` dict; `prods_*.data['results']` at `3193, 3206, 3218` fails with `TypeError` because `CatalogoProductos` returns a `list` | `FAIL (Finding 2)` |
| `3221-3239` | `GET /api/dashboard/stats/` | `DashboardKPIsView` (`views.py:1315-1633`), `IsEmpresa` (`permissions.py:23-24`) | Exact titles (`Ingresos Totales`, `Tours Vendidos`, `Total Productos Vendidos`), `'$0'`, `'0'`, zero series, `403` for `Turista` | `PASS` |
| `3253-3282` | `GET /api/config/legal/` | `ConfigLegalView` (`views.py:1810-1839`), `settings.py:56-62` | Keys `razon_social`, `nit`, `rnt`, `correo_soporte`, `correo_privacidad`, `telefono_soporte`, `ciudad`, `politica_cancelacion.{tours, pedidos_pendientes_minutos, requiere_conciliacion}` match verbatim | `PASS` |
| `3284-3331` | `POST /api/signup/{turista,agencia,proveedor}/` | `Registro*`, `*Serializer`, `RegistroThrottle` | `400` `'acepta_terminos'` when missing/`False`, `201` + `terminos_aceptados_en` when `True`; uses **9/10** `RegistroThrottle` IP attempts | `PASS (9/10 fragile - Finding 4)` |
| `3333-3374` | `calcular_politica_cancelacion_tour` | `operaciones_pedidos.py:12-61` | Tiers `30->100`, `29/15->80`, `14/7->40`, `6/0->0`, `agencia=True->100`, `<0 -> ValidationError` | `PASS` |
| `3376-3431` | `GET /api/mis-reservas/`, `PATCH /api/mis-reservas/<pk>/cancelar/`, `POST /api/agencia/gestion-logistica/anular/`, `GET /api/agencia/gestion-logistica/` | `MisReservasView` (`1892-2061`), `CancelarReservaView` (`2064-2096`), `GestionAnularReservaAgenciaAPIView` (`2454-2464`), `GestionLogisticaAgenciaAPIView` (`2099-2324`) | All response types (`list` for `mis-reservas`, `dict` for others) and keys (`politica_cancelacion`, `cupos_restaurados`, `porcentaje_reembolso`, `requiere_conciliacion`, `monto_reembolso_estimado`, `mensaje`, `estado`, `cancelaciones[].{id_reserva, estado, cancelado_por, porcentaje_reembolso}`) match verbatim | `PASS` |

---

## 2. Logic Chain

1. From Observation 1.1(1), `CatalogoProductos.get` (`views.py:1073`) returns `Response(resultado)` (a Python `list`), whereas `CatalogoTours.get` (`views.py:919-925`) returns a paginated `dict` with key `'results'`. Indexing `prods_*.data['results']` at `autenticacion/tests.py:3193, 3206, 3218` deterministically raises `TypeError: list indices must be integers or slices, not str`.
2. From Observation 1.1(2), once `EmailNotVerifiedError` in `autenticacion/serializers.py` is updated to preserve raw dict types, updating `autenticacion/tests.py:2818` from `assertFalse(...)` to `assertIs(..., False)` prevents false positives from truthy/falsy string representations and enforces the boolean API contract.
3. From Observation 1.1(3) and 1.1(4), Django `TestCase` isolates database rows per test method via transaction rollback, so `IntentosCredenciales` does not leak across test methods. However, within single test methods, `test_signup_requires_acepta_terminos_and_persists_timestamp` (`3284-3331`) consumes `9/10` of `RegistroThrottle` and `test_password_reset_confirm_validates_password_blacklists_jwt_and_invalidates_token` (`2998-3057`) consumes `5/5` of `AuthEmailThrottle`. Clearing `IntentosCredenciales.objects.all().delete()` between sub-phases/subtests removes both fragility ceilings without weakening throttle tests (`2923-2927`, `2994-2996`).
4. From Observation 1.2, every other endpoint, URL, serializer validation rule, permission class, and response field asserted in `autenticacion/tests.py:2680-3432` matches the backend implementation verbatim.

---

## 3. Caveats

- **No local Django runtime**: `django` is not installed in this sandbox (`ModuleNotFoundError: No module named 'django'`), so all findings are established by static cross-reference of source files rather than live `manage.py test` execution.
- **Environment-sensitive default test (`tests.py:3254-3260`)**: `test_config_legal_public_defaults_and_settings_override` asserts `razon_social == 'Amazonia Viva'`, `nit == ''`, `rnt == ''` without `@override_settings` on `CORPORATE_*` for the first `GET /api/config/legal/`. There is no `.env` file in the repository (`NO_DOTENV`), so defaults apply in clean CI environments; if run in a shell with `CORPORATE_NIT`/`CORPORATE_RNT` exported, those assertions would reflect the exported env vars.

---

## 4. Conclusion — Exact Line-Level Test Fixes for `worker_m5_i2`

Apply the following edits to `autenticacion/tests.py` (in addition to fixing `EmailNotVerifiedError` in `autenticacion/serializers.py:153-156` and guarding `isinstance(request.data, dict)` in `autenticacion/throttles.py:18`):

### Fix 1 (Required — Finding 2): `autenticacion/tests.py:3191-3219`
Remove `['results']` when indexing `CatalogoProductos` (`prods_blank`, `prods_reg`, `prods_verif`):

```python
# Line 3193 (before -> after)
-        prod_item = next(x for x in prods_blank.data['results'] if x['id'] == self.producto.pk)
+        prod_item = next(x for x in prods_blank.data if x['id'] == self.producto.pk)

# Line 3206 (before -> after)
-        prod_item = next(x for x in prods_reg.data['results'] if x['id'] == self.producto.pk)
+        prod_item = next(x for x in prods_reg.data if x['id'] == self.producto.pk)

# Line 3218 (before -> after)
-        prod_item = next(x for x in prods_verif.data['results'] if x['id'] == self.producto.pk)
+        prod_item = next(x for x in prods_verif.data if x['id'] == self.producto.pk)
```

### Fix 2 (Required — Finding 1 strictness): `autenticacion/tests.py:2818`
Enforce strict Python `bool` `False` (matching JSON `false`, not `'False'`):

```python
# Line 2818 (before -> after)
-        self.assertFalse(blocked.data['email_verificado'])
+        self.assertIs(blocked.data['email_verificado'], False)
```

### Fix 3 (Recommended — Finding 4 throttle resilience): `autenticacion/tests.py:3318-3320`
Reset `IntentosCredenciales` per role subtest so `test_signup_requires_acepta_terminos_and_persists_timestamp` does not sit at `9/10` of `RegistroThrottle`:

```python
# Lines 3318-3320 (before -> after)
         for path, base_payload in endpoints:
             with self.subTest(path=path):
+                IntentosCredenciales.objects.all().delete()
                 res_missing = self.client.post(path, base_payload, format='json')
```

### Fix 4 (Optional — 5/5 throttle headroom): `autenticacion/tests.py:3050-3052`
Give `replay` headroom under `AuthEmailThrottle` (`5/5` -> `1/5`):

```python
# Before line 3051 (optional)
+        IntentosCredenciales.objects.all().delete()
         replay = self.client.post(
```

---

## 5. Verification Method

After `worker_m5_i2` applies the test fixes (and `serializers.py` / `throttles.py` fixes), verify in an environment with Django 6.0.2 + project dependencies installed:

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
DEBUG=false python manage.py check --deploy --tag security --fail-level WARNING
python manage.py test autenticacion --noinput
python3 scripts/versionamiento.py check
python3 -m unittest discover -s tests -v
```

**Invalidation conditions**:
- Any failure or `TypeError` in `AuthVerificationAndRecoveryTests`, `LegalVerificationRemovalTests`, or `ConfigLegalAndCancellationTests`.
- Any `429 Too Many Requests` in `test_signup_requires_acepta_terminos_and_persists_timestamp` or `test_password_reset_confirm_validates_password_blacklists_jwt_and_invalidates_token`.
- `blocked.data['email_verificado']` not strictly `is False`.
