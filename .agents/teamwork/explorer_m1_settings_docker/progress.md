# Progress — `explorer_m1_settings_docker`

Last visited: 2026-11-20T23:25:00Z

- Completed full read-only audit of `amazoniaviva/settings.py`, `requirements.txt`, `amazoniaviva/Dockerfile`, `amazoniaviva/wsgi.py`, `amazoniaviva/urls.py`, `.github/workflows/deploy.yml`, `docker-compose.yml`, `build.sh`, `.dockerignore`, `.gitignore`, and `autenticacion/` Cloudinary/storage usages.
- Verified `django-cloudinary-storage==0.3.0` + Django 6.0.2 `STORAGES` / `collectstatic` interaction, build-time `SECRET_KEY`/`DEBUG` constraints, `1G` Gunicorn worker sizing, non-root `appuser` permissions, and `SECURE_SSL_REDIRECT` + `ALLOWED_HOSTS` behavior for `HEALTHCHECK`.
- Wrote `analysis.md` and `handoff.md`; verified `main` untouched (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`) and repository clean.
