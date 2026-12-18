# Handoff — explorer_ops_sec_gen2

## 1. Observation

Inspección diagnóstica de solo lectura ejecutada sobre el repositorio `/home/patrick/Documentos/Proyectos/Amazonia-Viva` (rama actual `docs/mej-005-pagos` en `5a6ba92`; `main` en `8702a23`, tag `v5.28.1`).

Principales observaciones verificadas con archivos, líneas y comandos:
- **Seguridad y secretos:**
  - `amazoniaviva/settings.py:39-42,102-122,164,168-176`: `SECRET_KEY` obligatoria (>=50 chars en prod), `DEBUG=False` por defecto, `ALLOWED_HOSTS`/`CORS_ALLOWED_ORIGINS`/`CSRF_TRUSTED_ORIGINS` restringidos, HSTS/cookies seguras/SSL redirect cuando `not DEBUG`, JWT access 15 min / refresh 7 días con rotación y blacklist.
  - `amazoniaviva/settings.py:89,220` + `requirements.txt:9`: usa `DEFAULT_FILE_STORAGE` y `STATICFILES_STORAGE` (eliminados en Django 5.1+/6.0) sobre `Django==6.0.2` en vez de `STORAGES`.
  - `git cat-file -t fce7974` y `e99c488` devuelven `commit`: el historial con credenciales incrustadas citado en `documentacion/seguridad-implementada.md:116` sigue alcanzable. Además `git ls-files` confirma `db.sqlite3`, `create_test_users.py` (con password hardcoded `pac131pap`), `temp_views_0891f6b.py` y `scratch/*` versionados en Git.
  - `autenticacion/serializers.py:59-105`, `autenticacion/urls.py`, `frontend_project/src/views/login.vue`: no existe verificación de email en el registro ni flujo de recuperación/restablecimiento de contraseña.
  - `autenticacion/views.py:1516-1568` y `autenticacion/fixtures/datos_gobierno.json`: `VerificarCredenciales` usa `time.sleep(2)` y un fixture mock.
  - `autenticacion/vistas_experiencias.py:115-139,281-348`, `autenticacion/serializers_productos.py:20-24`, `autenticacion/views.py:390-582,1481-1502`, `autenticacion/views_productos.py:155-287`: faltan validaciones de magic bytes/límite de tamaño en subidas de imágenes/CSV/XLSX y límite en descarga ZIP en RAM.
  - `autenticacion/throttles.py:35`: `get_ident` usa `REMOTE_ADDR` (riesgo de bucket único tras proxy). `TokenRefreshView`, `signup/*` y `/admin/login/` carecen de throttle.
  - `autenticacion/compras.py`, `autenticacion/wompi.py`, `autenticacion/permissions.py`, `autenticacion/operaciones_pedidos.py`: lógica monetaria server-side, idempotencia UUID, `select_for_update()`, verificación de webhook Wompi y control de propiedad están implementados.
- **Despliegue, infraestructura y operación:**
  - `amazoniaviva/Dockerfile:1-17` y `.github/workflows/deploy.yml:161-170`: ninguno ejecuta `python manage.py collectstatic --no-input`. Gunicorn arranca con 1 worker por defecto y usuario `root`.
  - `docker-compose.yml:48-63,89-90`: PostgreSQL expone `5433:5432` al host y está conectado a `proxy-network` externa; no hay backups, healthchecks ni `depends_on`.
  - `autenticacion/management/commands/expirar_pedidos.py:8` y `documentacion/seguridad-implementada.md:109`: requiere ejecución cada minuto, pero no existe scheduler/cron en el repositorio/compose/workflows.
  - `.github/workflows/deploy.yml:6-8,78-84,146,162-168`: dispara despliegue por `push` en rama `codex/mej-003-estandar-paquetes`, ejecuta `docker compose up -d --build` tras `pull`, usa `appleboy/ssh-action@master`, sin respaldo previo a `migrate` ni rollback.
  - `frontend_project/Dockerfile:6,11-18` y `frontend_project/nginx.conf:1-23`: usa `npm install`, corre Nginx como `root`, sin security headers, gzip ni cache-control diferenciado para PWA.
- **Documentación y versionamiento:**
  - `python3 scripts/versionamiento.py check` -> `Versión consistente: 5.28.1` (exit 0).
  - `python3 -m unittest discover -s tests -p 'test_versionamiento.py'` -> `Ran 22 tests in 5.927s — OK` (exit 0).
  - `README.md:18-20` menciona Render/Neon en lugar de Docker/VPS; faltan runbooks completos de proxy TLS, backup/restore, rollback e incidentes.
- **Comandos no ejecutables en este entorno:**
  - `python3 manage.py check` falló con `ModuleNotFoundError: No module named 'django'` (sin dependencias instaladas en `/usr/bin/python3`). Tampoco hay `node`, `npm` ni `docker` en PATH.

El análisis completo punto por punto con severidades y líneas exactas se encuentra en:
`/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_ops_sec_gen2/ops_sec_report.md`

## 2. Logic Chain

1. A partir de las observaciones en `settings.py` (Django 6.0.2 con `STATICFILES_STORAGE`/`DEFAULT_FILE_STORAGE` obsoletos), `amazoniaviva/Dockerfile` y `deploy.yml` (ausencia de `collectstatic`), la aplicación no sirve correctamente sus archivos estáticos en producción y presenta riesgo de fallo en checks/storage.
2. A partir de `docker-compose.yml` (`db` expuesto en `5433:5432` y en `proxy-network`), la persistencia queda innecesariamente expuesta en red pública/host y sin estrategia de respaldo/recuperación.
3. A partir de `expirar_pedidos.py` sin scheduler en Docker/Compose/VPS y la ausencia de verificación de email y recuperación de contraseña, los flujos críticos de clientes reales (registro seguro, olvido de clave, liberación de inventario por pagos vencidos) quedan incompletos u operativamente rotos en producción.
4. A partir del historial Git intacto (`fce7974`, `e99c488`), `db.sqlite3` trackeado y la falta de validación en subidas/ZIP/exportaciones, persisten riesgos críticos/altos de seguridad.
5. Por lo tanto, aunque el núcleo de compras/Wompi/RBAC tiene una base sólida (v5.0.0+), el sistema **NO está listo** para operar en producción general con clientes reales hasta resolver los bloqueadores críticos documentados.

## 3. Caveats

- En el entorno de ejecución local no estaban instalados `django` (ni virtualenv con `requirements.txt`), `node`/`npm` ni `docker`/`docker-compose`; por ello `manage.py check`, `manage.py check --deploy`, `manage.py test autenticacion` y `npm run build` quedaron documentados como no ejecutables en este sandbox y deben ser validados por el agente o entorno que disponga de las dependencias/servicios.
- La configuración real del proxy inverso externo en el VPS (Traefik/Nginx Proxy Manager conectado a `proxy-network`), los secretos reales configurados en GitHub/VPS/Cloudinary/Wompi y el crontab externo del VPS no están en el repositorio y no pudieron inspeccionarse directamente.
- No se modificó ningún archivo del repositorio fuera de `.agents/teamwork/explorer_ops_sec_gen2/`.

## 4. Conclusion

**No listo para producción general con clientes reales.** Existen 7 hallazgos clasificados como `BLOQUEADOR CRÍTICO` (historial Git con secretos y `db.sqlite3` trackeado, ausencia de verificación de email y recuperación de contraseña, `DEFAULT_FILE_STORAGE`/`STATICFILES_STORAGE` obsoletos en Django 6, ausencia de `collectstatic`, PostgreSQL expuesto en `5433:5432` y `proxy-network` sin backups, ausencia de scheduler para `expirar_pedidos`) y 5 hallazgos `ALTO` en despliegue, contenedores, Nginx, validación de uploads/ZIP y documentación operativa.

## 5. Verification Method

1. Revisar el informe completo en `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_ops_sec_gen2/ops_sec_report.md`.
2. Verificar las comprobaciones ejecutables localmente en la raíz del repositorio:
   ```bash
   python3 scripts/versionamiento.py check
   python3 -m unittest discover -s tests -p 'test_versionamiento.py'
   git cat-file -t fce7974 e99c488
   git ls-files db.sqlite3 temp_views_0891f6b.py create_test_users.py
   ```
3. En un entorno con el virtualenv/dependencias instaladas (`requirements.txt`, Node 20+/24, PostgreSQL), ejecutar:
   ```bash
   python manage.py check
   python manage.py makemigrations --check --dry-run
   DEBUG=false SECRET_KEY='clave-prueba-al-menos-cincuenta-caracteres-1234567890' python manage.py check --deploy --tag security --fail-level WARNING
   python manage.py test autenticacion --noinput
   cd frontend_project && npm ci && npm run build
   ```
4. Verificar que el árbol de trabajo del repositorio no fue alterado (`git status --short` solo muestra `.agents/`).
