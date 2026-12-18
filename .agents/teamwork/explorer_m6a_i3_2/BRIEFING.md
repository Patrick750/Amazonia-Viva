# BRIEFING — 2026-12-12T15:34:40Z

## Mission
Perform a deep defensive audit across ALL of `autenticacion/tests.py` vs `autenticacion/models.py`, `autenticacion/migrations/0001..0023`, `autenticacion/throttles.py`, and `amazoniaviva/settings.py` for any latent Python 3.12 / Django 6.0.2 / PostgreSQL 16 / `DEBUG=false` runtime test failures.

## 🔒 My Identity
- Archetype: `teamwork_explorer`
- Roles: investigation, synthesis
- Working directory: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m6a_i3_2/`
- Original parent: `11ae8c99-d735-49da-9ef3-9917475855e1`
- Milestone: `M6a_p1_backend_ops` (Iteration 3, Step a)

## 🔒 Key Constraints
- Read-only investigation — do NOT modify source code or git state
- Only write metadata files to `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m6a_i3_2/`
- NEVER touch, checkout, merge, rebase, reset, or rewrite history on `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`)
- Active branch is `docs/mej-005-pagos`

## Current Parent
- Conversation ID: `11ae8c99-d735-49da-9ef3-9917475855e1`
- Updated: `2026-12-12T15:34:40Z`

## Investigation State
- **Explored paths**: All 4,172 lines of `autenticacion/tests.py` (22 test classes, 194 test methods), `autenticacion/models.py`, `autenticacion/migrations/0001..0023`, `amazoniaviva/settings.py`, `amazoniaviva/urls.py`, `autenticacion/urls.py`, `autenticacion/throttles.py`, `autenticacion/views.py`, `autenticacion/views_productos.py`, `autenticacion/serializers.py`, `autenticacion/serializers_productos.py`, `autenticacion/compras.py`, `autenticacion/operaciones_pedidos.py`, `autenticacion/auth_emails.py`, `autenticacion/uploads.py`, `autenticacion/wompi.py`, `autenticacion/retiros.py`, `autenticacion/vistas_experiencias.py`, `autenticacion/vistas_liquidacion.py`, `autenticacion/vistas_pagos.py`, `autenticacion/vistas_recorridos.py`, `autenticacion/vistas_reportes.py`, `.github/workflows/deploy.yml`, `requirements.txt`, and management commands.
- **Key findings**:
  1. Confirmed the ONLY deterministic runtime failure in `autenticacion/tests.py` is `EndpointValidationAndCarryForwardTests.test_credentials_throttle_trusted_proxy_ip_extraction` at `autenticacion/tests.py:4009-4010` (`REMOTE_ADDR='203.0.113.5'` has `is_private == True` in Python 3.12+ `ipaddress`, causing `CredentialsThrottle.get_ident` at `autenticacion/throttles.py:61` to unwrap `XFF='1.2.3.4'` instead of returning `'203.0.113.5'`).
  2. Verified all other 193 test methods across all 22 test classes have NO latent Python 3.12 / Django 6.0.2 / PostgreSQL 16 / `DEBUG=false` failures (verified `max_length`, `Decimal`, `CheckConstraint`, `UniqueConstraint`, `timezone` `America/Bogota`, `SECRET_KEY`, `override_settings`, `patch(...)`, `SimpleUploadedFile`, `APIClient`, `TransactionTestCase` `reset_sequences`, and WhiteNoise `CompressedManifestStaticFilesStorage` `HashedFilesMixin._url` `DEBUG=True` bypass on `/admin/login/`).
  3. Verified `git rev-parse main` == `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` and `git branch --show-current` == `docs/mej-005-pagos`.
- **Unexplored areas**: Live execution of `manage.py check`, `makemigrations --check --dry-run`, `check --deploy`, and `manage.py test autenticacion --noinput` (requires CI / Docker Python 3.12 + PostgreSQL 16 runtime since `django`/`drf`/`openpyxl` are not installed in host `/usr/bin/python3`).

## Key Decisions Made
- Recommend fixing `autenticacion/tests.py:4009-4010` (`'8.8.8.8'` + optional `'::ffff:8.8.8.8'` assertion) AND hardening `autenticacion/throttles.py:61` with explicit `_is_trusted_proxy_ip(ip)` network checks (RFC 1918 + loopback + link-local + ULA) so RFC 5737/3849 documentation/special ranges are never treated as trusted reverse proxies.

## Artifact Index
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m6a_i3_2/DISPATCH.md` — incoming dispatch record
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m6a_i3_2/BRIEFING.md` — working memory
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m6a_i3_2/progress.md` — liveness heartbeat
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m6a_i3_2/handoff.md` — final 5-component handoff report
