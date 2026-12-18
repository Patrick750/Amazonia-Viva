# Guía operativa de rotación de credenciales y purga segura del historial Git

Esta guía documenta el procedimiento obligatorio para rotar las credenciales expuestas en commits históricos del repositorio y ejecutar la limpieza segura del historial mediante `git-filter-repo` durante una ventana de mantenimiento coordinada.

> **Advertencia operativa sobre la rama `main`:**
> **No ejecutes reescritura de historial sobre el árbol de trabajo en curso ni modifiques la referencia local o remota de `main` hasta completar la validación de todas las oleadas y coordinar la ventana de mantenimiento con el equipo.** Cualquier limpieza en caliente sobre un clon de trabajo rompe referencias compartidas y puede provocar conflictos en cadena.

---

## 1. Alcance y regla de oro (rotar primero, purgar después)

1. **Toda credencial que haya existido en Git se considera comprometida**, incluso si ya fue retirada de `HEAD`. Limpiar el historial de Git no revoca el acceso de quien ya haya clonado o leído los commits anteriores.
2. **Rotar externamente antes de purgar:** al abrir la ventana de mantenimiento, revoca y sustituye primero las credenciales reales en los servicios externos y en el `.env` del VPS; después ejecuta `git-filter-repo` y la resincronización del repositorio.
3. **Nunca almacenes valores reales de secretos, contraseñas ni archivos de reemplazos dentro del repositorio.** Todo archivo temporal de reemplazos debe vivir fuera del árbol Git (por ejemplo en `/tmp/secret-replacements.txt` con permisos `600`) y eliminarse con `shred -u` inmediatamente después de purgar.

---

## 2. Inventario de exposición histórica

*(Este inventario registra únicamente ubicaciones, rangos de commits y tipos de secretos expuestos; no incluye ningún valor real.)*

| Rango de commits | Archivo(s) | Tipos de credenciales o datos expuestos |
|---|---|---|
| `e99c488` (2026-02-18) .. `250952e` (2026-10-06) | `amazoniaviva/settings.py` | `SECRET_KEY` de Django embebida o usada como `default=` en `config(...)` (incluyendo `fce7974`). |
| `e99c488` (2026-02-18) .. `8a687ae` (2026-04-06) | `amazoniaviva/settings.py` | Credenciales de `DATABASES['default']` (`NAME`, `USER`, `PASSWORD`, `HOST`, `PORT` de PostgreSQL). |
| `787094e` / `806c737` (2026-03-17/18) .. `250952e` (2026-10-06) | `amazoniaviva/settings.py` | Credenciales de Cloudinary (`CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, `CLOUDINARY_API_SECRET`) usadas en `CLOUDINARY_STORAGE` / `cloudinary.config(...)` (incluyendo `fce7974`). |
| `7c12eb4` (2026-04-07) .. `250952e` (2026-10-06) | `amazoniaviva/settings.py` | Configuración SMTP (`EMAIL_HOST_USER` embebido o como `default=`) y lectura de `EMAIL_HOST_PASSWORD` / `PASSWORD_CORREO`. |
| `e99c488` (2026-02-18) .. `639f3cc` | `amazoniaviva/__pycache__/settings.cpython-312.pyc` | Bytecode compilado de `settings.py` con constantes literales incrustadas (`SECRET_KEY`, `DATABASES`, `CLOUDINARY_*`, `EMAIL_HOST_USER`). `--replace-text` de `git-filter-repo` **no** limpia archivos `.pyc` binarios; exige `--invert-paths`. |
| `fce7974` y commits previos en la rama | `db.sqlite3`, `create_test_users.py`, `create_test_products.py`, `update_test_products.py`, `enrich_extra_attributes.py`, `temp_views_0891f6b.py`, `scratch/`, `autenticacion/management/commands/reservar_hoy.py` | Base SQLite local con usuarios, hashes de contraseña y registros operativos/prueba; scripts ad-hoc con contraseñas de prueba y correos personales. |
| Despliegue CI/VPS | `.github/workflows/deploy.yml` (vía GitHub Secrets) | No hay secretos en texto plano en el YAML, pero por higiene previa a producción deben rotarse y auditarse `VPS_SSH_KEY`, `DOCKER_PASSWORD`, `.env` del VPS y llaves `WOMPI_*`. |

---

## 3. Procedimiento de rotación externa de credenciales

Ejecuta estas rotaciones en orden antes de habilitar tráfico público:

### 3.1 Cloudinary (`CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, `CLOUDINARY_API_SECRET`)
1. Ingresar a Cloudinary Console → **Settings → Access Keys** y generar un nuevo par `API Key / API Secret`.
2. Actualizar `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY` y `CLOUDINARY_API_SECRET` en el `.env` del VPS (y en staging si existe).
3. Recrear el backend para recargar el `env_file`:
   ```bash
   docker compose up -d --build --force-recreate --no-deps backend
   ```
4. Verificar carga y eliminación de una imagen de prueba y **revocar/deshabilitar** la `API Key` antigua.

### 3.2 Base de datos PostgreSQL (`POSTGRES_PASSWORD`, `DATABASE_URL`)
1. Tomar respaldo previo en formato custom antes de modificar roles:
   ```bash
   docker compose exec -T backup sh -c 'pg_dump -h db -p 5432 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc -Z 6 -f "/backups/pre_rotation_$(date -u +%Y%m%dT%H%M%SZ).dump"'
   ```
2. Cambiar la contraseña del rol PostgreSQL desde la red interna (sin exponer puertos al host):
   ```bash
   docker compose exec -T db psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "ALTER USER <usuario> WITH PASSWORD '<nueva_clave_fuerte>';"
   ```
3. Verificar que `docker-compose.yml` no publique `5433:5432` ni adjunte `db` a `proxy-network`.
4. Actualizar `POSTGRES_PASSWORD` y `DATABASE_URL` (`postgresql://<usuario>:<nueva_clave_fuerte>@db:5432/<db>`) en el `.env` del VPS y recrear `backend`, `scheduler` y `backup` (`--force-recreate`).

### 3.3 Correo SMTP (`EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`)
1. En la cuenta de correo configurada (`smtp.gmail.com`) o proveedor SMTP transaccional dedicado, generar una nueva **App Password** exclusiva para producción.
2. Actualizar `EMAIL_HOST_USER` y `EMAIL_HOST_PASSWORD` en el `.env` del VPS (retirar la variable heredada `PASSWORD_CORREO` si existiera para evitar ambigüedades).
3. Revocar la contraseña de aplicación anterior y comprobar el envío de correo con una prueba controlada en staging/VPS.

### 3.4 Django `SECRET_KEY`, sesiones y JWT
1. Generar una clave nueva de alta entropía (>= 50 caracteres):
   ```bash
   python3 -c "import secrets; print(secrets.token_urlsafe(64))"
   ```
2. Actualizar `SECRET_KEY` en el `.env` del VPS y recrear `backend` y `scheduler`:
   ```bash
   docker compose up -d --force-recreate --no-deps backend scheduler
   ```
3. Invalidar todas las sesiones Django y revocar refresh tokens registrados en `token_blacklist`:
   ```bash
   docker compose exec -T backend python manage.py invalidar_sesiones
   ```

### 3.5 VPS, SSH, GitHub Secrets, Docker Hub y Wompi
1. Generar un nuevo par de llaves SSH exclusivo para el flujo de despliegue:
   ```bash
   ssh-keygen -t ed25519 -C "deploy-amazoniaviva"
   ```
2. Añadir la clave pública nueva a `~/.ssh/authorized_keys` del usuario de despliegue en el VPS, confirmar la conexión desde CI/consola y **eliminar la clave pública anterior**.
3. Actualizar en **GitHub → Settings → Secrets and variables → Actions**:
   - `VPS_SSH_KEY` (nueva llave privada).
   - `DOCKER_PASSWORD` (nuevo Access Token de Docker Hub con permisos mínimos de lectura/escritura sobre las imágenes del proyecto).
4. Verificar y, si hubo exposición o uso previo en pruebas, regenerar las llaves de comercio en el panel de Wompi (`WOMPI_PUBLIC_KEY`, `WOMPI_PRIVATE_KEY`, `WOMPI_INTEGRITY_SECRET`, `WOMPI_EVENTS_SECRET`) asegurándose de no mezclar llaves de sandbox con ambiente `prod`.

---

## 4. Procedimiento seguro de purga con `git-filter-repo`

> **Recordatorio:** Ejecutar únicamente sobre un **clon `--mirror` independiente** durante la ventana de mantenimiento acordada, nunca sobre el directorio de trabajo actual ni sobre `main` antes de terminar la integración y validación de todas las oleadas.

### Requisitos previos
1. Instalar [`git-filter-repo`](https://github.com/newren/git-filter-repo) (por ejemplo `pipx install git-filter-repo` o paquete del sistema operativo).
2. Congelar temporalmente `push` y `merge` de todo el equipo en GitHub.

### Paso 1 — Respaldo íntegro previo a la reescritura
```bash
git clone --mirror <URL_REMOTO_ORIGIN> amazonia-viva-mirror.git
cd amazonia-viva-mirror.git
git bundle create ../amazonia-viva-prepurge.bundle --all
```

### Paso 2 — Construir archivo privado de reemplazos fuera del repositorio
Crear `/tmp/secret-replacements.txt` con permisos restringidos (`chmod 600`) fuera de cualquier árbol Git (el patrón `*replacements*.txt` también está bloqueado en `.gitignore` y `.dockerignore`):

```bash
umask 077
cat > /tmp/secret-replacements.txt <<'EOF'
literal:<VALOR_SECRET_KEY_HISTORICO>==>***REMOVED_SECRET_KEY***
literal:<VALOR_CLOUDINARY_API_KEY_HISTORICO>==>***REMOVED_CLOUDINARY_KEY***
literal:<VALOR_CLOUDINARY_API_SECRET_HISTORICO>==>***REMOVED_CLOUDINARY_SECRET***
literal:<VALOR_DB_PASSWORD_HISTORICO>==>***REMOVED_DB_PASSWORD***
literal:<VALOR_EMAIL_HISTORICO>==>***REMOVED_EMAIL***
EOF
```
*(Extraer los valores exactos localmente inspeccionando `git show e99c488:amazoniaviva/settings.py` y `git show fce7974:amazoniaviva/settings.py` sobre el espejo antes de ejecutar el filtrado.)*

### Paso 3 — Ejecutar `git-filter-repo` sobre el espejo `--mirror`
```bash
# A. Reemplazar literales secretos en todos los blobs de texto del historial
git filter-repo --replace-text /tmp/secret-replacements.txt

# B. Eliminar binarios, bytecode y scripts con datos locales/credenciales de todo el historial
git filter-repo --force --invert-paths \
  --path db.sqlite3 \
  --path-glob '*.pyc' \
  --path create_test_users.py \
  --path create_test_products.py \
  --path update_test_products.py \
  --path enrich_extra_attributes.py \
  --path temp_views_0891f6b.py \
  --path scratch \
  --path autenticacion/management/commands/reservar_hoy.py
```

### Paso 4 — Destruir el archivo de reemplazos y verificar el espejo purgado
```bash
shred -u /tmp/secret-replacements.txt

# Verificar que ni db.sqlite3 ni archivos .pyc ni scripts retirados permanecen en ninguna rama/tag
git log --all --oneline -- db.sqlite3 '*.pyc' create_test_users.py create_test_products.py \
  update_test_products.py enrich_extra_attributes.py temp_views_0891f6b.py scratch \
  autenticacion/management/commands/reservar_hoy.py
```
El comando anterior debe devolver **salida vacía**. Verificar también mediante búsqueda histórica (`git log -S "<prefijo_del_secreto_antiguo>" --all`) que ningún commit residual conserva literales sensibles.

### Paso 5 — Publicación coordinada y resincronización
1. Volver a registrar el remoto en el espejo (`git-filter-repo` lo elimina por seguridad):
   ```bash
   git remote add origin <URL_REMOTO_ORIGIN>
   ```
2. Desproteger temporalmente la rama `main` en GitHub si tiene reglas de protección contra force-push, publicar historial limpio y restaurar la protección inmediatamente:
   ```bash
   git push origin --force --all
   git push origin --force --tags
   ```
3. **Todo colaborador** debe eliminar su clon antiguo y realizar un `git clone` fresco (no hacer `git pull` ni `git merge` desde clones previos, para evitar reintroducir commits pre-purga).
4. En el VPS (`~/Amazonia-Viva`), respaldar el `.env` fuera del directorio si es necesario, reemplazar o resincronizar el repositorio contra el nuevo historial purgado y verificar que los archivos `.gitignore` / `.dockerignore` bloqueen futuras adiciones accidentales.
5. Eliminar cachés y artefactos antiguos de GitHub Actions y revisar posibles forks; si el repositorio fue público en algún momento, solicitar al soporte de GitHub la limpieza de vistas cacheadas de commits huérfanos.
