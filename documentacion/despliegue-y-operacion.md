# Guía de Despliegue y Operación en Producción (`v5.28.1`)

Este runbook consolida los procedimientos obligatorios de despliegue, operación, verificación en Wompi Sandbox, respaldo/restauración y reversión para Amazonia Viva sobre VPS con Docker Compose, Nginx y PostgreSQL.

> **Importante**: Mantener `CHECKOUT_MODE=disabled` y `ALLOW_WITHDRAWALS=false` hasta completar todas las verificaciones previas al lanzamiento descritas en este documento.

---

## 1. Higiene Git y Secretos antes de liberar

1. **Verificar índice de Git en el host de desarrollo/CI** (ejecutar fuera de entornos con `.git` de solo lectura):
   ```bash
   git rm --cached db.sqlite3 \
     amazoniaviva/__pycache__/__init__.cpython-312.pyc \
     amazoniaviva/__pycache__/urls.cpython-312.pyc \
     amazoniaviva/__pycache__/wsgi.cpython-312.pyc 2>/dev/null || true
   git add -u
   git ls-files db.sqlite3 create_test_users.py create_test_products.py \
     update_test_products.py enrich_extra_attributes.py temp_views_0891f6b.py \
     scratch autenticacion/management/commands/reservar_hoy.py 'amazoniaviva/__pycache__/*.pyc'
   # Resultado obligatorio: salida vacía
   ```
2. **Rotación externa y purga histórica**: ejecutar en ventana de mantenimiento el procedimiento de [rotacion-y-purga-secretos.md](rotacion-y-purga-secretos.md) para las credenciales expuestas históricamente en los commits `fce7974` y `e99c488`. Nunca usar credenciales antiguas como fallback.

---

## 2. Proxy Inverso y TLS en el VPS

El contenedor `frontend` (`nginx.conf`, puerto `80` interno, usuario no-root `nginx`) y `backend` (`gunicorn` puerto `8000`) se conectan a la red externa `proxy-network`. El proxy inverso perimetral (Nginx / Traefik / Caddy del host) debe:

1. Terminar TLS (HTTPS con certificados válidos) para `amazoniaviva.adsoproject.dev` (frontend) y `apiamazoniaviva.workingdevs.tech` (backend) y redirigir HTTP (`:80`) a HTTPS (`301`).
2. **Sobrescribir** cabeceras de reenvío para evitar suplantación desde Internet:
   - `proxy_set_header Host $host;`
   - `proxy_set_header X-Forwarded-Proto $scheme;` (`https`)
   - `proxy_set_header X-Real-IP $remote_addr;`
   - `proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;` (si hay un solo proxy delante de Django, mantener `TRUSTED_PROXY_COUNT=1` en `.env`; si hay Cloudflare + Nginx del VPS, usar `TRUSTED_PROXY_COUNT=2` o restaurar la IP real en Nginx y dejar `1`).
3. Permitir cargas de hasta `25m` (`client_max_body_size 25m;`) para fotos de perfil/paquetes/productos y cargas masivas.
4. Verificar desde fuera del VPS:
   ```bash
   curl -I https://amazoniaviva.adsoproject.dev/
   curl -I https://apiamazoniaviva.workingdevs.tech/api/config/legal/
   # Confirmar Strict-Transport-Security, X-Content-Type-Options: nosniff, X-Frame-Options: DENY y Content-Security-Policy
   ```
5. **Dominios personalizados / staging (`VITE_API_URL`) y registro Docker**:
   - `frontend_project/nginx.conf` restringe `connect-src` de la CSP a `https://apiamazoniaviva.workingdevs.tech` para producción. Si un ambiente de staging o dominio personalizado sobrescribe `VITE_API_URL` (mediante `vars.VITE_API_URL` en GitHub Actions o `--build-arg VITE_API_URL`), se debe actualizar también `connect-src` en `frontend_project/nginx.conf` junto con `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS` y `CSRF_TRUSTED_ORIGINS` en `.env`.
   - En `.github/workflows/deploy.yml`, `secrets.DOCKER_USERNAME` debe coincidir con el namespace `patrick190` definido en `docker-compose.yml` (`patrick190/amazoniaviva_backend` y `patrick190/amazoniaviva_frontend`).

---

## 3. PostgreSQL, Zona Horaria (`America/Bogota`), Catálogos y `expirar_pedidos`

1. **Red interna**: `docker-compose.yml` mantiene PostgreSQL (`db`) únicamente dentro de `amazoniaviva-network` (`internal: true`), sin puertos expuestos en `0.0.0.0` (puerto `5433` cerrado).
2. **Zona horaria**: `TIME_ZONE = 'America/Bogota'` y `RECORRIDOS_ZONA_HORARIA = 'America/Bogota'` (`USE_TZ = True`). Todas las validaciones de fecha de reserva, expiración de paquetes fijos, ventana de retracto de 5 días hábiles y habilitación de recorridos GPS operan en hora oficial de Colombia.
3. **Catálogos idempotentes (sin datos demo)**:
   `.github/workflows/deploy.yml` ejecuta tras `migrate --noinput`:
   ```bash
   docker compose run --rm backend python manage.py seed_groups
   docker compose run --rm backend python manage.py seed_actividades
   docker compose run --rm backend python manage.py seed_estandar_paquetes
   docker compose run --rm backend python manage.py seed_categorias_paquetes
   docker compose run --rm backend python manage.py seed_categorias_productos
   ```
   Los comandos de demostración (`setup_demo`, `seed_users`, etc.) están bloqueados salvo `DEBUG=true` y `CHECKOUT_MODE=demo`.
4. **Scheduler `expirar_pedidos` cada 60 segundos**:
   El servicio `scheduler` de `docker-compose.yml` ejecuta `python manage.py expirar_pedidos` cada 60 segundos y actualiza `/tmp/scheduler.heartbeat`. Supervisar salud:
   ```bash
   docker compose ps scheduler
   docker compose logs --tail=30 scheduler
   ```
   Si `scheduler` deja de estar `healthy`, los pedidos pendientes vencidos no liberarán stock ni cupos.

---

## 4. Respaldo Automático (`pg_dump`) y Simulacro de Restauración

El servicio `backup` ejecuta `pg_dump -h db -p 5432 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc -Z 6` de forma periódica (cada `BACKUP_INTERVAL_SECONDS`, retención `BACKUP_RETENTION_DAYS=14`) en el volumen `postgres_backups:/backups`. Además, `.github/workflows/deploy.yml` toma un respaldo atómico `pre_deploy_<TS>_<SHA>.dump` antes de aplicar migraciones.

### Simulacro obligatorio de restauración (antes de abrir tráfico real)
Comprobar que los archivos `.dump` son restaurables sobre una base aislada:
```bash
# 1. Listar respaldos disponibles
docker compose exec -T backup ls -lh /backups

# 2. Crear base temporal de verificación y restaurar el último dump
DUMP_FILE=$(docker compose exec -T backup sh -c 'ls -1t /backups/*.dump | head -n1' | tr -d '\r')
docker compose exec -T db psql -U "$POSTGRES_USER" -d postgres -c "DROP DATABASE IF EXISTS amazonia_restore_drill;"
docker compose exec -T db psql -U "$POSTGRES_USER" -d postgres -c "CREATE DATABASE amazonia_restore_drill;"
docker compose exec -T backup sh -c "PGPASSWORD=\"\$POSTGRES_PASSWORD\" pg_restore -h db -U \"\$POSTGRES_USER\" -d amazonia_restore_drill --no-owner --no-privileges \"$DUMP_FILE\""

# 3. Verificar conteo de tablas críticas y eliminar base temporal
docker compose exec -T db psql -U "$POSTGRES_USER" -d amazonia_restore_drill -c "\dt"
docker compose exec -T db psql -U "$POSTGRES_USER" -d postgres -c "DROP DATABASE amazonia_restore_drill;"
```

---

## 5. Correo Transaccional, Configuración Legal y Política de Cancelación

Antes del lanzamiento, completar en `.env` (y en variables de build `VITE_*` en GitHub Repository Variables para el frontend):

1. **Correo SMTP** (`EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_USE_TLS`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `DEFAULT_FROM_EMAIL`, `FRONTEND_URL=https://amazoniaviva.adsoproject.dev`, `EMAIL_VERIFICATION_REQUIRED=true`):
   - Verificar envío real de verificación de cuenta y recuperación de contraseña en staging.
2. **Datos legales reales (Ley 1581 / RNT)**:
   - Configurar `CORPORATE_LEGAL_NAME`, `CORPORATE_NIT`, `CORPORATE_RNT`, `CORPORATE_SUPPORT_EMAIL`, `CORPORATE_PRIVACY_EMAIL`, `CORPORATE_SUPPORT_PHONE`, `CORPORATE_CITY` (y sus equivalentes `VITE_*`).
   - Confirmar en `/api/config/legal/`, `/terminos` y `/privacidad` que no aparecen placeholders ni valores ficticios.
3. **Política unificada de cancelación y postventa**:
   - **Tours**: 30+ días (100%), 15–29 días (80%), 7–14 días (40%), 0–6 días (0%), anulación por agencia (100%).
   - **Productos**: cancelación gratuita en `Pendiente de Empaque`; retracto de **5 días hábiles** desde `entregado_en` una vez en `Entregado` (Ley 1480 de 2011).

---

## 6. Compuerta Obligatoria: Checklist E2E en Wompi Sandbox

**No habilitar `CHECKOUT_MODE=pending` ni `ALLOW_WITHDRAWALS=true` en producción hasta completar y registrar estos 5 escenarios en ambiente Sandbox (`WOMPI_ENVIRONMENT=test`, base de datos aislada de pruebas):**

1. **Pago aprobado (`APPROVED`)**:
   - Crear pedido con producto físico (con `envio` completo) y tour.
   - Confirmar que el carrito conserva los ítems mientras `estado_pago='Pendiente'`.
   - Completar pago sandbox en Wompi y verificar llegada de webhook `/api/pagos/wompi/webhook/` (`200`), transición de `estado_pago='Simulado'` (o `'Pagado'` en entorno prod), limpieza de ítems del carrito y confirmación visual en `/pago`.
2. **Pago rechazado / fallido (`DECLINED` / `ERROR`)**:
   - Verificar que el webhook libera `Productos.stock` y elimina `ReservaFecha`, marca `estado_pago='Fallido'`, el frontend **no** muestra modal de éxito y conserva el carrito para reintento.
3. **Expiración automática (`expirar_pedidos`)**:
   - Crear pedido `Pendiente`, esperar o simular `vence_en <= now`, confirmar que `scheduler` ejecuta `expirar_pedidos`, pasa a `Fallido` y restaura stock y cupos.
4. **Anulación posterior (`VOIDED`)**:
   - Simular evento `VOIDED` verificado sobre una venta aprobada y comprobar: exclusión del saldo liquidable en `/api/liquidacion/saldos/`, reposición de `Productos.stock`, eliminación de `ReservaFecha`, estado `'Reembolso'` en tours y `'Reembolsado'` en productos.
5. **Webhook tardío sobre pedido expirado (`Revision`)**:
   - Enviar aprobación tardía de una venta ya expirada a `Fallido` y confirmar que queda marcada en `Revision` sin volver a descontar stock ni sumar saldo liquidable.

Además, antes de habilitar `ALLOW_WITHDRAWALS=true`, ejecutar:
```bash
docker compose exec -T backend python manage.py auditar_operaciones
```
y reconciliar todas las ventas y retiros históricos.

---

## 7. Procedimiento de Reversión (Rollback) e Incidentes

Ante cualquier falla crítica post-despliegue:

1. **Detener operaciones financieras de inmediato**:
   - En `.env` del VPS fijar `CHECKOUT_MODE=disabled` y `ALLOW_WITHDRAWALS=false`.
   - Recrear backend: `docker compose up -d --no-build --force-recreate --no-deps backend`.
2. **Restaurar código e imágenes de la versión anterior conocida**:
   - Identificar el tag `:sha-<COMMIT_ANTERIOR>` en Docker Hub y el commit correspondiente en `main`.
   - Si hubo una migración incompatible que deba revertirse, restaurar el dump `pre_deploy_*.dump` generado antes del despliegue sobre la base de datos (no reactivar una versión de aplicación incompatible con el esquema nuevo sin restaurar su respaldo).
3. **Invalidar sesiones y auditar**:
   ```bash
   docker compose exec -T backend python manage.py invalidar_sesiones
   docker compose exec -T backend python manage.py auditar_operaciones
   ```
4. **Verificar salud tras rollback**:
   ```bash
   docker compose exec -T backend python manage.py check --deploy --tag security --fail-level WARNING
   docker compose exec -T frontend wget -q -O /dev/null http://127.0.0.1:80/healthz
   ```
