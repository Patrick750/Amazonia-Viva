# Dispatch — worker_m1_infra
Milestone: M1_infra_secrets (Oleada 1: P0-11, P0-12, P0-03 infra)
Original Request: /home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/ORIGINAL_REQUEST.md
Explorer Reports:
- /home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m1_git_secrets/analysis.md
- /home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m1_settings_docker/analysis.md
- /home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m1_compose_cron/analysis.md

## 2026-11-20T23:26:23Z
You are `worker_m1_infra` (`teamwork_worker`) implementing Milestone `M1_infra_secrets` (Oleada 1: `P0-11`, `P0-12`, `P0-03` infra).
Exclusive Write Ownership:
1. Git untracking / removal (`P0-11`): `db.sqlite3`, `amazoniaviva/__pycache__/*.pyc` (`--cached`), `create_test_users.py`, `create_test_products.py`, `update_test_products.py`, `enrich_extra_attributes.py`, `temp_views_0891f6b.py`, `autenticacion/management/commands/reservar_hoy.py`, `scratch` (`git rm -r`).
2. `autenticacion/tests.py`: ONLY remove `ReservarHoyCommandTests` and exclusive imports `StringIO`, `CommandError`.
3. `.gitignore` and `.dockerignore`: hardened patterns (keeping `frontend_project/src/assets/public/amazon_logo.png` in build context).
4. `documentacion/rotacion-y-purga-secretos.md` (new) and `documentacion/seguridad-implementada.md` (cross-references).
5. `amazoniaviva/settings.py`: `INSTALLED_APPS` order, `CLOUDINARY_STORAGE`, Django 6 `STORAGES`, `STATIC_URL = '/static/'`, remove legacy storage settings.
6. `amazoniaviva/Dockerfile`: non-root `appuser`, `collectstatic` with ephemeral `SECRET_KEY`, `HEALTHCHECK` on `/admin/login/` with `X-Forwarded-Proto: https` and `Host`, Gunicorn tuning.
7. `docker-compose.yml`: remove `5433:5432`, internal `amazoniaviva-network`, `HEALTHCHECK`s + `service_healthy`, `scheduler` (1-min `expirar_pedidos`), `backup` (`pg_dump -Fc -Z 6`).
Constraints: Work only on `docs/mej-005-pagos`; NEVER touch `main`; DO NOT `git commit`.
