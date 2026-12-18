# BRIEFING — 2026-11-20T23:25:00Z

## Mission
Analyze Django 6.0.2 `STORAGES` migration (`P0-12`) in `amazoniaviva/settings.py` and design `amazoniaviva/Dockerfile` upgrades (`collectstatic`, multi-worker Gunicorn, `--timeout`, non-root user, `HEALTHCHECK`) for `M1_infra_secrets`.

## 🔒 My Identity
- Archetype: teamwork_explorer
- Roles: explorer, synthesizer
- Working directory: /home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m1_settings_docker/
- Original parent: 308a5c8f-25c8-4389-b0ed-b3354831c667
- Milestone: M1_infra_secrets

## 🔒 Key Constraints
- Read-only investigation — do NOT implement or modify any repository source files
- NEVER touch/checkout/modify `main`
- Write reports (`analysis.md`, `handoff.md`) only inside `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m1_settings_docker/`

## Current Parent
- Conversation ID: 308a5c8f-25c8-4389-b0ed-b3354831c667
- Updated: 2026-11-20T23:25:00Z

## Investigation State
- **Explored paths**: `amazoniaviva/settings.py`, `requirements.txt`, `amazoniaviva/Dockerfile`, `amazoniaviva/wsgi.py`, `amazoniaviva/urls.py`, `.github/workflows/deploy.yml`, `docker-compose.yml`, `.dockerignore`, `.gitignore`, `.env.example`, `build.sh`, `autenticacion/models.py`, `autenticacion/urls.py`, `autenticacion/tests.py`
- **Key findings**:
  - `DEFAULT_FILE_STORAGE` & `STATICFILES_STORAGE` are ignored in Django 6.0.2; must migrate to `STORAGES` and remove legacy vars.
  - `'cloudinary_storage'` precedes `'django.contrib.staticfiles'` in `INSTALLED_APPS`, which in `django-cloudinary-storage==0.3.0` overrides `collectstatic` and accesses `settings.STATICFILES_STORAGE` (`AttributeError` once removed). Must place `'django.contrib.staticfiles'` before `'cloudinary_storage'`.
  - `CLOUDINARY_STORAGE` is missing; CI/build lack `CLOUDINARY_*`, so gating `MediaCloudinaryStorage` on `_CLOUDINARY_CONFIGURED` (fallback `FileSystemStorage`) avoids `ImproperlyConfigured`.
  - `Dockerfile` needs inline ephemeral `SECRET_KEY` (>=50 chars) on `RUN collectstatic --noinput` (no `ENV`), non-root `appuser`, Gunicorn `--workers 3 --timeout 120`, and Python `urllib.request` `HEALTHCHECK` on `/admin/login/` with `X-Forwarded-Proto: https` and `Host` from `ALLOWED_HOSTS`.
- **Unexplored areas**: None within assigned scope (local execution blocked by missing Django/Docker in sandbox; documented in Caveats & Verification Method).

## Key Decisions Made
- Recommended `/admin/login/` with `X-Forwarded-Proto: https` and dynamic `Host` from `ALLOWED_HOSTS` for `HEALTHCHECK` (zero API surface change, tests `staticfiles.json`, avoids `/api/schema/` CPU overhead).
- Recommended moving `'django.contrib.staticfiles'` before `'cloudinary_storage'` + adding `CLOUDINARY_STORAGE` + `_CLOUDINARY_CONFIGURED` fallback for CI/build safety.

## Artifact Index
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m1_settings_docker/DISPATCH.md` — Dispatch log
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m1_settings_docker/BRIEFING.md` — Persistent working memory
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m1_settings_docker/progress.md` — Liveness log
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m1_settings_docker/analysis.md` — Detailed technical analysis & `before -> after` diffs
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m1_settings_docker/handoff.md` — 5-component handoff report
