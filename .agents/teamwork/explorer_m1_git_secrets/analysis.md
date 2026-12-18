# Análisis y Plan de Remediación `P0-11` (`M1_infra_secrets`)

**Resumen ejecutivo:** Todos los artefactos objetivo (`db.sqlite3`, 4 scripts raíz de prueba/enriquecimiento, `temp_views_0891f6b.py`, 9 archivos bajo `scratch/`, `autenticacion/management/commands/reservar_hoy.py` y 3 `.pyc` residuales en `amazoniaviva/__pycache__/`) siguen rastreados por Git en `docs/mej-005-pagos`. La exposición histórica de secretos abarca desde `e99c488` (2026-02-18) pasando por `fce7974` (2026-06-18) hasta `250952e` (2026-10-06), incluyendo `SECRET_KEY`, credenciales de `DATABASES`, claves `CLOUDINARY_*`, `EMAIL_HOST_USER` y bytecode compilado `amazoniaviva/__pycache__/settings.cpython-312.pyc`.

---

## 1. Inventario de Archivos Rastreados e Impacto

| Ruta | Estado actual (`git ls-files`) | Contenido / Riesgo observado | Acción recomendada |
|---|---|---|---|
| `db.sqlite3` | Rastreado (`1,056,768` bytes) | Base SQLite local con 37 tablas: 91 usuarios (incl. `amazon@gmail.com`), 396 ventas, 455 paquetes, 20 productos, 1 retiro. Ya figura en `.gitignore:8` pero sigue en el índice Git. | `git rm --cached db.sqlite3` |
| `create_test_users.py` | Rastreado (98 líneas) | Crea/resetea 20 agencias y 50 turistas con contraseña hardcodeada (`"pac131pap"` en líneas 41 y 66). | `git rm create_test_users.py` |
| `create_test_products.py` | Rastreado (94 líneas) | Crea proveedor `proveer@gmail.com` con contraseña hardcodeada (línea 25) y 18 productos de prueba. | `git rm create_test_products.py` |
| `update_test_products.py` | Rastreado (77 líneas) | Modifica proveedor `proveer@gmail.com` e inserta `ProductoImagen` dummy (`"v1234567/sample_product_image"`, línea 69). | `git rm update_test_products.py` |
| `enrich_extra_attributes.py` | Rastreado (56 líneas) | Enriquece categorías y productos de `proveer@gmail.com` con datos aleatorios. | `git rm enrich_extra_attributes.py` |
| `autenticacion/management/commands/reservar_hoy.py` | Rastreado (95 líneas) | Sin guardia `DEBUG`/`CHECKOUT_MODE`; contiene correos personales en `CORREOS` (línea 12) y crea `Venta(estado_pago='Simulado')`. Referenciado solo por `ReservarHoyCommandTests` y `CHANGELOG.md`. | `git rm autenticacion/management/commands/reservar_hoy.py` |
| `temp_views_0891f6b.py` | Rastreado (`176,046` bytes, UTF-16LE) | Volcado temporal de `views.py` del commit `0891f6b`. | `git rm temp_views_0891f6b.py` |
| `scratch/*` (9 archivos) | Rastreado (`extract_changelog.py`, `refactor_views.py`, `test_axios.js`, `test_upload.py`, `test_zip.py`, `ux-form-audit/before-*.{png,json}`) | Scripts ad-hoc con rutas locales (`/home/patrickortiz/...`) y capturas de auditoría. | `git rm -r scratch` |
| `amazoniaviva/__pycache__/*.pyc` (3 archivos) | Rastreados (`__init__`, `urls`, `wsgi` `.cpython-312.pyc`) | Binarios compilados ignorados en `.gitignore:7` pero aún en el índice Git. | `git rm --cached amazoniaviva/__pycache__/*.pyc` |

**Nota sobre otros comandos `seed_*` / `setup_demo.py` / `enrich_data.py`:** Se verificó mediante `git grep` que `enrich_data.py`, `seed_compras_agencias.py`, `seed_paquetes.py`, `seed_products.py`, `seed_users.py`, `seed_ventas.py` y `setup_demo.py` exigen explícitamente `if not settings.DEBUG or settings.CHECKOUT_MODE != 'demo': raise CommandError(...)` y `seed_paquetes` está cubierto por pruebas en `autenticacion/tests.py`. No deben eliminarse en `P0-11`.

---

## 2. Comandos Exactos de Limpieza Git (Rama Actual `docs/mej-005-pagos`)

> **Restricción:** Ejecutar únicamente sobre la rama de trabajo actual (`docs/mej-005-pagos`). **NO** hacer `checkout`, `merge`, `rebase` ni `reset` sobre `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`).

```bash
# 1. Desrastrear base SQLite local y bytecode residual manteniendo copia local en disco
git rm --cached db.sqlite3
git rm --cached amazoniaviva/__pycache__/__init__.cpython-312.pyc \
               amazoniaviva/__pycache__/urls.cpython-312.pyc \
               amazoniaviva/__pycache__/wsgi.cpython-312.pyc

# 2. Eliminar scripts obsoletos de prueba/temporales y comando reservar_hoy.py
git rm create_test_users.py \
       create_test_products.py \
       update_test_products.py \
       enrich_extra_attributes.py \
       temp_views_0891f6b.py \
       autenticacion/management/commands/reservar_hoy.py

# 3. Eliminar carpeta scratch/ completa del repositorio
git rm -r scratch
```

---

## 3. Ediciones Exactas en `autenticacion/tests.py`

Tras eliminar `reservar_hoy.py`, `ReservarHoyCommandTests` fallaría con `CommandError: Unknown command: 'reservar_hoy'`. Además, los imports `StringIO` (línea 2) y `CommandError` (línea 10) solo se usan en esa clase (`call_command` en línea 9 sí se usa en líneas 699, 744, 816, 838, 882, 895, 898, 899).

### Bloque 1 — Imports (`autenticacion/tests.py:1-12`)

```python
# ANTES
from concurrent.futures import ThreadPoolExecutor
from io import StringIO
from datetime import timedelta
from decimal import Decimal
from threading import Barrier
from unittest.mock import patch
from uuid import uuid4
import json
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import close_old_connections, connection

# DESPUÉS
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from decimal import Decimal
from threading import Barrier
from unittest.mock import patch
from uuid import uuid4
import json
from django.core.management import call_command
from django.db import close_old_connections, connection
```

### Bloque 2 — Eliminar `ReservarHoyCommandTests` (`autenticacion/tests.py:1358-1385`)

```python
# ANTES (líneas 1358-1385)
    def test_exige_sesion(self):
        self.assertEqual(APIClient().delete('/api/perfil/foto/?tipo=perfil').status_code, 401)


class ReservarHoyCommandTests(TestCase):
    def setUp(self):
        self.agencia, _, self.turista, self.otro, _, self.paquete = fixtures()

    def ejecutar(self, **kwargs):
        call_command('reservar_hoy', correos=[self.turista.email, self.otro.email], paquete='Selva',
                     agencia=self.agencia.email, stdout=StringIO(), **kwargs)

    def test_crea_una_reserva_para_hoy_por_turista_y_es_idempotente(self):
        self.ejecutar()
        self.ejecutar()
        reservas = ReservaFecha.objects.filter(paquete=self.paquete, fecha=timezone.localdate())
        self.assertEqual(reservas.count(), 2)
        self.assertEqual(Detalles_Venta.objects.filter(paquete=self.paquete.pk, estado='Confirmado').count(), 2)

    def test_dry_run_no_escribe(self):
        self.ejecutar(dry_run=True)
        self.assertFalse(ReservaFecha.objects.exists())

    def test_falla_si_un_correo_no_es_turista(self):
        with self.assertRaises(CommandError):
            call_command('reservar_hoy', correos=['nadie@example.test'], paquete='Selva', agencia=self.agencia.email)
        self.assertFalse(ReservaFecha.objects.exists())

# DESPUÉS
    def test_exige_sesion(self):
        self.assertEqual(APIClient().delete('/api/perfil/foto/?tipo=perfil').status_code, 401)
```

---

## 4. Contenido Exacto para `.gitignore` y `.dockerignore`

### 4.1 `.gitignore`

```gitignore
venv/
env/
.venv/
.env
.DS_Store
Thumbs.db
__pycache__/
*.py[cod]
*$py.class
db.sqlite3
*.sqlite3
*.sqlite3-journal
*.sqlite3-wal
*.sqlite3-shm

.env.*
!.env.example
frontend_project/dist/
frontend_project/node_modules/

# Artefactos temporales, pruebas ad-hoc y respaldos/purga
scratch/
temp_views_*.py
output.txt
backups/
*.dump
*.sql
*replacements*.txt
*.pem
*.key
.pytest_cache/
.coverage
htmlcov/
staticfiles/
```

### 4.2 `.dockerignore` (raíz del repositorio)

> **Hallazgo crítico de verificación:** `autenticacion/vistas_reportes.py` líneas `314` y `396` cargan `os.path.join(settings.BASE_DIR, 'frontend_project', 'src', 'assets', 'public', 'amazon_logo.png')` para generar reportes PDF. Por ello **NO** debe agregarse `frontend_project/` completo al `.dockerignore` raíz (rompería la carga del logo en los reportes PDF en producción). Se deben excluir `**/node_modules`, `frontend_project/dist`, artefactos de dev/CI/agentes/secretos y scripts de prueba, manteniendo `frontend_project/src/assets/public/amazon_logo.png` disponible en el contexto.

```dockerignore
.git
.github
.vscode
.ecc
.agents
.env
.env.*
!.env.example
venv
env
.venv
**/node_modules
**/__pycache__
*.py[cod]
*.sqlite3
*.sqlite3-*
scratch
output.txt
temp_views_*.py
create_test_*.py
update_test_*.py
enrich_extra_attributes.py
setup_dev.bat
backups
*.dump
*.sql
*replacements*.txt
*.pem
*.key
staticfiles
documentacion
tests
frontend_project/dist
frontend_project/.vscode
```

*(Nota: `frontend_project/.dockerignore` ya excluye `node_modules`, `dist`, `.env`, `.env.*`, `venv/`, `env/`, `.venv/`, `.DS_Store`, `Thumbs.db`, `__pycache__`, `db.sqlite3`; puede añadir `*.sqlite3` por consistencia si se desea.)*

---

## 5. Auditoría de Credenciales Expuestas en `e99c488`, `fce7974` e Historial Intermedio

*(Sin incluir ningún valor secreto real.)*

| Rango de commits | Archivo(s) | Tipos de credenciales / claves env expuestas |
|---|---|---|
| `e99c488` (2026-02-18) .. `250952e` (2026-10-06) | `amazoniaviva/settings.py` | **`SECRET_KEY`** de Django (literal de 66 caracteres; desde `fce7974` mantenido en `config('SECRET_KEY', default=...)`). |
| `e99c488` (2026-02-18) .. `8a687ae` (2026-04-06) | `amazoniaviva/settings.py` | **`DATABASES['default']`**: `NAME`, `USER`, `PASSWORD`, `HOST`, `PORT` PostgreSQL hardcodeados (rotados/modificados en `ca5a4e7`..`0e29361`). |
| `787094e` / `806c737` (2026-03-17/18) .. `250952e` (2026-10-06) | `amazoniaviva/settings.py` | **Cloudinary**: `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, `CLOUDINARY_API_SECRET` (en `CLOUDINARY_STORAGE` / `cloudinary.config(...)`; desde `fce7974` como `default=` en `config(...)`). |
| `7c12eb4` (2026-04-07) .. `250952e` (2026-10-06) | `amazoniaviva/settings.py` | **SMTP**: `EMAIL_HOST_USER` hardcodeado / default en `os.environ.get('EMAIL_HOST_USER', ...)`; `EMAIL_HOST_PASSWORD` / `PASSWORD_CORREO` leídos de `os.environ.get(...)`. |
| `e99c488` (2026-02-18) .. `639f3cc` | `amazoniaviva/__pycache__/settings.cpython-312.pyc` | **Bytecode compilado** de `settings.py`: contiene constantes literales incrustadas (`SECRET_KEY`, `DATABASES`, `CLOUDINARY_*`, `EMAIL_HOST_USER`). `--replace-text` de `git-filter-repo` **no** limpia archivos `.pyc` binarios; exige `--invert-paths`. |
| `fce7974` y múltiples commits hasta `HEAD` previo | `db.sqlite3`, `create_test_users.py`, `create_test_products.py`, `reservar_hoy.py` | Base SQLite binaria (91 usuarios, hashes de contraseña, registros operativos/prueba) + contraseñas de prueba y correos personales. |
| VPS / CI (`deploy.yml`) | `.github/workflows/deploy.yml` (vía GitHub Secrets) | No hay secretos en texto plano en `deploy.yml`, pero deben rotarse/auditarse preventivamente `VPS_SSH_KEY`, `DOCKER_PASSWORD`, `.env` del VPS y claves `WOMPI_*` por higiene integral previa a producción. |

---

## 6. Estructura y Contenido Propuesto para `documentacion/rotacion-y-purga-secretos.md` y Referencia en `documentacion/seguridad-implementada.md`

### 6.1 `documentacion/rotacion-y-purga-secretos.md`

Debe contener las siguientes secciones obligatorias y accionables:

1. **Alcance y Regla de Oro (Rotar primero, purgar después)**
   - Explicar que cualquier credencial que estuvo en Git debe considerarse comprometida aunque se haya retirado de `HEAD`.
   - Indicar que la rotación externa debe ejecutarse **antes** (o inmediatamente al abrir la ventana) de reescribir el historial remoto.
   - Advertencia explícita: **no ejecutar reescritura de historial sobre el árbol de trabajo en curso ni modificar la referencia local `main` hasta completar la validación de todas las oleadas y coordinar la ventana de mantenimiento.**

2. **Inventario de Exposición Histórica (sin valores reales)**
   - Incluir la tabla de la Sección 5 (commits `e99c488`, `787094e`/`806c737`, `7c12eb4`, `fce7974` hasta `250952e`, bytecode `settings.cpython-312.pyc`, `db.sqlite3` y scripts de prueba).

3. **Procedimiento de Rotación Externa de Credenciales**
   - **Cloudinary (`CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, `CLOUDINARY_API_SECRET`)**:
     1. Entrar a Cloudinary Console → *Settings → Access Keys* → generar nuevo par `API Key / API Secret`.
     2. Actualizar `.env` en el VPS (y variables de entorno de staging/CI si existen).
     3. Recrear backend (`docker compose up -d --build --force-recreate --no-deps backend`).
     4. Verificar carga/eliminación de imagen en staging/producción y **revocar/deshabilitar** la `API Key` antigua.
   - **Base de Datos PostgreSQL (`POSTGRES_PASSWORD`, `DATABASE_URL`)**:
     1. Respaldar primero (`pg_dump -Fc ...`).
     2. Cambiar contraseña del rol en PostgreSQL (`ALTER USER <usuario> WITH PASSWORD '<nueva_clave_fuerte>';`) y revisar `pg_hba.conf` / acceso de red (sin puerto `5433` expuesto públicamente).
     3. Actualizar `POSTGRES_PASSWORD` y `DATABASE_URL` en `.env` del VPS y recrear contenedores (`backend` y `db` si aplica).
   - **SMTP (`EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` / `PASSWORD_CORREO`)**:
     1. En la cuenta de correo configurada (`smtp.gmail.com`), generar una nueva *App Password* dedicada (o migrar a cuenta/servicio SMTP transaccional dedicado).
     2. Actualizar `EMAIL_HOST_USER` y `EMAIL_HOST_PASSWORD` en `.env` del VPS (retirar variable legacy `PASSWORD_CORREO` si aún existiera o unificarla).
     3. Revocar la *App Password* anterior y probar envío con `send_mail`.
   - **Django `SECRET_KEY` y Sesiones/JWT**:
     1. Generar clave de alta entropía (>= 50 chars): `python -c "import secrets; print(secrets.token_urlsafe(64))"`.
     2. Actualizar `SECRET_KEY` en `.env` del VPS y recrear el contenedor `backend` (`--force-recreate`).
     3. Ejecutar `docker compose exec -T backend python manage.py invalidar_sesiones` para limpiar sesiones Django y revocar refresh tokens activos en `token_blacklist`.
   - **VPS / SSH / GitHub Secrets / Docker Hub / Wompi**:
     1. Generar nuevo par de llaves SSH de despliegue (`ssh-keygen -t ed25519 -C "deploy-amazoniaviva"`).
     2. Añadir la clave pública nueva a `~/.ssh/authorized_keys` del usuario de despliegue en el VPS, verificar acceso, y **eliminar la clave pública anterior**.
     3. Actualizar los GitHub Actions Secrets: `VPS_SSH_KEY`, `DOCKER_PASSWORD` (nuevo Access Token de Docker Hub con alcance mínimo), y verificar `WOMPI_PUBLIC_KEY`, `WOMPI_PRIVATE_KEY`, `WOMPI_INTEGRITY_SECRET`, `WOMPI_EVENTS_SECRET`.

4. **Procedimiento Seguro de Purga con `git-filter-repo` (Sin Alterar `main` Hasta la Ventana)**
   - **Requisitos previos:**
     - Instalar `git-filter-repo` (`pipx install git-filter-repo` o paquete del sistema).
     - Coordinar congelamiento de pushes/PRs con todo el equipo.
   - **Paso 1 — Respaldo íntegro antes de reescribir:**
     ```bash
     git clone --mirror <URL_REMOTO_ORIGIN> amazonia-viva-mirror.git
     cd amazonia-viva-mirror.git
     git bundle create ../amazonia-viva-prepurge.bundle --all
     ```
   - **Paso 2 — Construir archivo privado de reemplazos fuera del repositorio:**
     - Crear `/tmp/secret-replacements.txt` (chmod `600`, fuera de cualquier árbol Git; nombre cubierto además por `*replacements*.txt` en `.gitignore`/`.dockerignore`).
     - Poblarlo extrayendo localmente los valores históricos exactos de `e99c488..250952e` con formato:
       ```text
       literal:<VALOR_SECRET_KEY_HISTORICO>==>***REMOVED_SECRET_KEY***
       literal:<VALOR_CLOUDINARY_KEY_HISTORICO>==>***REMOVED_CLOUDINARY_KEY***
       literal:<VALOR_CLOUDINARY_SECRET_HISTORICO>==>***REMOVED_CLOUDINARY_SECRET***
       literal:<VALOR_DB_PASSWORD_HISTORICO>==>***REMOVED_DB_PASSWORD***
       literal:<VALOR_EMAIL_HISTORICO>==>***REMOVED_EMAIL***
       ```
   - **Paso 3 — Ejecutar `git-filter-repo` sobre el espejo `--mirror`:**
     ```bash
     # A. Reemplazar literales secretos en blobs de texto de todo el historial
     git filter-repo --replace-text /tmp/secret-replacements.txt

     # B. Eliminar binarios/artefactos históricos que contienen secretos o datos locales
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
   - **Paso 4 — Destruir archivo de reemplazos y verificar el espejo purgado:**
     ```bash
     shred -u /tmp/secret-replacements.txt
     git log --all --oneline -- db.sqlite3 'amazoniaviva/__pycache__/settings.cpython-312.pyc'
     # Debe devolver vacío. Verificar también con grep/git log -S sobre fragmentos conocidos.
     ```
   - **Paso 5 — Publicación coordinada y resincronización:**
     1. Restaurar el `origin` remoto en el espejo (`git remote add origin <URL_REMOTO_ORIGIN>`).
     2. Ejecutar `git push origin --force --all` y `git push origin --force --tags` (desproteger temporalmente `main` si tiene branch protection y volver a protegerla inmediatamente).
     3. **Todo colaborador** debe eliminar su clon antiguo y realizar un `git clone` nuevo (no hacer `git pull` ni `merge` desde clones antiguos para no reintroducir commits pre-purga).
     4. En el VPS (`~/Amazonia-Viva`), realizar respaldo del `.env`, clonar limpio o resetear contra el nuevo historial purgado tras la ventana.
     5. Eliminar cachés/artefactos antiguos de GitHub Actions y revisar forks; si el repositorio fue público, solicitar limpieza de caché de vistas en GitHub Support.

### 6.2 Actualización en `documentacion/seguridad-implementada.md`

1. En la tabla `## Estado del plan` (línea 9, fila `Contención`): actualizar texto de `Resultado` y `Pendiente para operación real` indicando que `db.sqlite3`, scripts de prueba, `scratch/` y `reservar_hoy.py` fueron retirados de Git y Docker, y enlazar el procedimiento en `[rotacion-y-purga-secretos.md](rotacion-y-purga-secretos.md)`.
2. En `## Pruebas y límites conocidos` (línea 98): aclarar que `db.sqlite3` local dejó de estar rastreada en Git y excluida del contexto Docker.
3. En `## Historial y credenciales externas` (líneas 114–119): mencionar explícitamente la exposición acumulada (`e99c488`..`250952e`, incluyendo `fce7974` y `amazoniaviva/__pycache__/settings.cpython-312.pyc`) y enlazar `[rotacion-y-purga-secretos.md](rotacion-y-purga-secretos.md)` como guía operativa de rotación externa y purga con `git-filter-repo`.
