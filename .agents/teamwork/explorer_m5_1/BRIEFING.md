# BRIEFING — 2026-12-08T17:38:00Z

## Mission
Investigate P0-09 (Email Verification & Password Recovery/Reset) across backend, frontend, settings, and tests, and design a concrete, production-ready implementation specification for M5_auth_legal_mocks.

## 🔒 My Identity
- Archetype: teamwork_explorer
- Roles: investigation, synthesis
- Working directory: /home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m5_1/
- Original parent: 34e6718c-050d-421c-bc0d-56c8b2a6d225
- Milestone: M5_auth_legal_mocks

## 🔒 Key Constraints
- Read-only investigation — do NOT implement or modify any repository files
- Write reports/metadata only to /home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m5_1/
- Follow Handoff Protocol (5-component report in handoff.md)

## Current Parent
- Conversation ID: 34e6718c-050d-421c-bc0d-56c8b2a6d225
- Updated: 2026-12-08T17:38:00Z

## Investigation State
- **Explored paths**:
  - `.agents/teamwork/ORIGINAL_REQUEST.md`, `orchestrator_remediation_gen5/PROJECT.md`, `orchestrator_gen2/INFORME_DIAGNOSTICO.md`, `reviewer_verdict_gen2/review_verdict_report.md`
  - `amazoniaviva/settings.py`, `amazoniaviva/urls.py`, `.env.example`, `requirements.txt`, `docker-compose.yml`
  - `autenticacion/models.py`, `autenticacion/migrations/0021_venta_envio_campos.py`, `autenticacion/serializers.py`, `autenticacion/views.py`, `autenticacion/urls.py`, `autenticacion/throttles.py`, `autenticacion/permissions.py`, `autenticacion/compras.py`, `autenticacion/management/commands/invalidar_sesiones.py`, `autenticacion/management/commands/seed_users.py`, `autenticacion/tests.py`
  - `frontend_project/src/views/login.vue`, `signup.vue`, `perfil-empresa.vue`, `perfil-turista.vue`, `router/index.js`, `App.vue`, `api/axios.js`, `components/auth/AuthLayout.vue`, `components/notificacion.vue`
- **Key findings**:
  - `settings.py` configures Gmail SMTP (`EMAIL_HOST_USER`, `PASSWORD_CORREO`/`EMAIL_HOST_PASSWORD`) but lacks `FRONTEND_URL`, `EMAIL_TIMEOUT`, `EMAIL_VERIFICATION_REQUIRED`, `EMAIL_VERIFICATION_TIMEOUT`, `PASSWORD_RESET_TIMEOUT`, and safe `DEFAULT_FROM_EMAIL` fallback when `EMAIL_HOST_USER` is empty.
  - `Usuario(AbstractUser)` uses `email` as `USERNAME_FIELD`, lacks `email_verificado` / `email_verificado_en` / `verificacion_enviada_en`.
  - `tests.py` creates users via `create_user()` + `force_authenticate()`; only `test_login_throttled` and `test_password_validation_and_hidden_password` hit `/api/login/` (with wrong password) and `/api/signup/turista/` (without logging in). Thus enforcing `email_verificado` in `SerializersLogin` + backfilling existing rows in migration `0022` preserves 100% compatibility with existing tests and existing prod users.
  - `signup.vue:212` immediately calls `iniciarSesion()` after signup and must be updated to show the "verify your email" screen with resend support.
  - `App.vue:9` hardcodes `['/auth/login', '/auth/signup']` for `esRutaAutenticacion` and `router/index.js:210` hardcodes `publicPaths` — both must include the 3 new `/auth/*` routes.
- **Unexplored areas**: None within P0-09 scope.

## Key Decisions Made
- Use `email_verificado` (+ `email_verificado_en`, `verificacion_enviada_en`) on `Usuario` instead of `is_active=False` so `SerializersLogin` can distinguish wrong credentials (401, no enumeration) from unverified email after valid password check (403 `email_not_verified` -> UI resend button).
- Use `django.core.signing.dumps/loads` (24h `EMAIL_VERIFICATION_TIMEOUT`) for email verification and `default_token_generator` + `uidb64` (1h `PASSWORD_RESET_TIMEOUT`) for password reset, plus SimpleJWT `OutstandingToken` blacklisting on password reset confirm.
- Backfill existing DB users to `email_verificado=True` in migration `0022` via `RunPython`.

## Artifact Index
- DISPATCH.md — dispatch record
- BRIEFING.md — working memory
- progress.md — liveness heartbeat
- handoff.md — complete P0-09 specification and evidence report
