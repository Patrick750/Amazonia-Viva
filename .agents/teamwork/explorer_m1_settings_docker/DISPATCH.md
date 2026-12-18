# Dispatch — explorer_m1_settings_docker
Milestone: M1_infra_secrets (P0-12 STORAGES & Dockerfile)
Original Request: /home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/ORIGINAL_REQUEST.md
## 2026-11-20T23:11:30Z
Sender: 308a5c8f-25c8-4389-b0ed-b3354831c667
Task (`M1_infra_secrets` — `P0-12` `STORAGES` & `amazoniaviva/Dockerfile`):
1. Read `amazoniaviva/settings.py` completely, `requirements.txt`, `amazoniaviva/Dockerfile`, `amazoniaviva/wsgi.py`, `amazoniaviva/urls.py`, and `.github/workflows/deploy.yml` (backend build/check steps).
2. Analyze Django 6.0.2 `STORAGES` migration (`STATICFILES_STORAGE`, `DEFAULT_FILE_STORAGE`, `STATIC_ROOT`, `STATIC_URL`, `CLOUDINARY_STORAGE`, `WhiteNoiseMiddleware`, `django-cloudinary-storage==0.3.0` behavior during `collectstatic`, build-time env/secrets handling).
3. Design exact `amazoniaviva/Dockerfile` upgrades (`collectstatic --noinput`, Gunicorn `--workers`, `--timeout`, logging, non-root user, `HEALTHCHECK`).
4. Write `analysis.md` and `handoff.md`, then send a concise `send_message` to `308a5c8f-25c8-4389-b0ed-b3354831c667`.
