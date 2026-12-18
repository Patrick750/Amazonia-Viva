# Análisis Técnico — `M1_infra_secrets` (`P0-12`: `STORAGES` en `amazoniaviva/settings.py` y `amazoniaviva/Dockerfile`)

**Resumen ejecutivo:** `amazoniaviva/settings.py` usa `DEFAULT_FILE_STORAGE` (línea 89) y `STATICFILES_STORAGE` (línea 220), ambos eliminados en Django 5.1/6.0.2, por lo que actualmente Django los ignora y cae silenciosamente a `FileSystemStorage` / `StaticFilesStorage`; además `'cloudinary_storage'` precede a `'django.contrib.staticfiles'` en `INSTALLED_APPS` (líneas 74–75), lo que con `django-cloudinary-storage==0.3.0` invoca un override de `collectstatic` dependiente de `settings.STATICFILES_STORAGE` y falla con `AttributeError` al migrar a `STORAGES`. Reordenar `'django.contrib.staticfiles'` antes de `'cloudinary_storage'`, definir `CLOUDINARY_STORAGE` + `STORAGES` con fallback seguro a `FileSystemStorage` cuando no hay credenciales Cloudinary en CI/build, ejecutar `collectstatic --noinput` en `amazoniaviva/Dockerfile` con `SECRET_KEY` efímero solo para esa instrucción `RUN`, correr Gunicorn con 3 workers y timeout de 120s bajo usuario no-root `appuser`, y añadir un `HEALTHCHECK` con `X-Forwarded-Proto: https` y `Host` resuelto desde `ALLOWED_HOSTS` resuelve `P0-12` sin exponer secretos ni romper CI/producción.

---

## 1. Inventario de Archivos Inspeccionados

| Archivo | Líneas clave | Hallazgo principal |
|---|---|---|
| `amazoniaviva/settings.py` | 39–42, 59, 67–90, 91–101, 116–122, 149–158, 160–176, 218–220 | Usa `DEFAULT_FILE_STORAGE` y `STATICFILES_STORAGE` removidos en Django 6.0.2; falta `STORAGES` y `CLOUDINARY_STORAGE`; `cloudinary_storage` precede a `django.contrib.staticfiles`; `SECRET_KEY = config('SECRET_KEY')` sin default; `SECURE_SSL_REDIRECT = not DEBUG` con `SECURE_PROXY_SSL_HEADER`. |
| `requirements.txt` | 9–10, 31, 34, 37, 40 | `Django==6.0.2`, `django-cloudinary-storage==0.3.0`, `whitenoise==6.8.2`, `gunicorn` (sin pin), `python-decouple`. |
| `amazoniaviva/Dockerfile` | 1–17 | `python:3.12-slim`; sin `collectstatic`; corre como `root`; Gunicorn sin `--workers`, sin `--timeout`, sin `--access-logfile`/`--error-logfile`; sin `HEALTHCHECK`. |
| `amazoniaviva/wsgi.py` | 1–17 | Estándar (`amazoniaviva.settings`, expone `application`). |
| `amazoniaviva/urls.py` | 21–26 | Rutas raíz: `admin/`, `api/`, `api/schema/` (`SpectacularAPIView`), `api/docs/`. No existe ruta `/health/`. |
| `.github/workflows/deploy.yml` | 47–52, 97–100, 128–135, 161–170 | Job `verify` define `SECRET_KEY`, `DEBUG='true'`, `DATABASE_URL`, `CHECKOUT_MODE`, `ALLOW_WITHDRAWALS`, pero **no** define `CLOUDINARY_*`; ejecuta `check`, `makemigrations --check`, `test`, `DEBUG=false check --deploy`. `build-and-deploy` construye `amazoniaviva/Dockerfile` sin `build-args` ni `.env`. |
| `docker-compose.yml` | 17–18, 24–46 | Servicio `backend` tiene límite `memory: 1G` (reservado `512M`), `env_file: .env`, `expose: "8000"`; `frontend` depende de `backend` sin `condition: service_healthy`. |
| `build.sh` | 13–17 | Ejecuta `test`, `makemigrations --check`, `check --deploy`, `collectstatic --no-input`, `migrate --noinput`. |
| `.dockerignore` | 1–14 | Excluye `.env`, `.env.*` (excepto `.env.example`), `*.sqlite3`; aún no excluye `staticfiles/` ni scripts de prueba (esto último en `P0-11`). |
| `autenticacion/models.py` | 5, 31–32, 52–53, 64–65, 366, 392, 488 | Todos los campos de imagen usan `cloudinary.models.CloudinaryField` (SDK `cloudinary`), no `FileField`/`ImageField` de Django ni `default_storage`. |

---

## 2. Análisis de Migración a `STORAGES` (Django 6.0.2 + `django-cloudinary-storage==0.3.0` + `whitenoise==6.8.2`)

### 2.1 Estado actual y fallo silencioso en Django 6.0.2
En `amazoniaviva/settings.py`:
- Línea 89: `DEFAULT_FILE_STORAGE = 'cloudinary_storage.storage.MediaCloudinaryStorage'`
- Línea 220: `STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'`
- Líneas 91–94: `WhiteNoiseMiddleware` está correctamente ubicado justo después de `SecurityMiddleware`.
- Líneas 218–219: `STATIC_URL = 'static/'`, `STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')`.

En **Django 5.1+ / 6.0.2**, `DEFAULT_FILE_STORAGE` y `STATICFILES_STORAGE` fueron **eliminados** (deprecados en 4.2, removidos en 5.1). Como `STORAGES` no está definido en `settings.py`, Django 6.0.2 ignora ambas variables y cae silenciosamente a sus valores por defecto:
- `default` -> `django.core.files.storage.FileSystemStorage`
- `staticfiles` -> `django.contrib.staticfiles.storage.StaticFilesStorage` (sin compresión ni hashing/manifest de WhiteNoise).

### 2.2 Dos trampas críticas de `django-cloudinary-storage==0.3.0` en Django 6.0.2

#### Trampa A: Override de `collectstatic` por orden de `INSTALLED_APPS`
En `amazoniaviva/settings.py:74-75`:
```python
INSTALLED_APPS = [
    ...
    'cloudinary_storage',
    'django.contrib.staticfiles',
    'cloudinary',
    ...
]
```
`django-cloudinary-storage==0.3.0` incluye `cloudinary_storage/management/commands/collectstatic.py`. En Django, cuando dos apps definen el mismo management command, la app que aparece **antes** en `INSTALLED_APPS` sobrescribe a la posterior (`get_commands()` recorre `reversed(apps.get_app_configs())`).

En la versión `0.3.0`, el `collectstatic` personalizado de `cloudinary_storage` inspecciona `settings.STATICFILES_STORAGE` directamente. Si se migra a `STORAGES` y se elimina `STATICFILES_STORAGE` **sin reordenar `INSTALLED_APPS`**, `python manage.py collectstatic --noinput` fallará con:
```text
AttributeError: 'Settings' object has no attribute 'STATICFILES_STORAGE'
```
**Solución:** Amazonia Viva sirve estáticos con **WhiteNoise** (`CompressedManifestStaticFilesStorage`), no con Cloudinary (`StaticHashedCloudinaryStorage`). Conforme a la propia documentación de `django-cloudinary-storage` para uso exclusivo de media, se debe colocar `'django.contrib.staticfiles'` **antes** de `'cloudinary_storage'` en `INSTALLED_APPS`:
```python
    'django.contrib.staticfiles',
    'cloudinary_storage',
    'cloudinary',
```
Así `python manage.py collectstatic --noinput` ejecuta el comando nativo de `django.contrib.staticfiles`, que lee `STORAGES['staticfiles']` (`whitenoise.storage.CompressedManifestStaticFilesStorage`) sin tocar `settings.STATICFILES_STORAGE` ni credenciales Cloudinary.

#### Trampa B: `CLOUDINARY_STORAGE` faltante y comportamiento sin credenciales en CI / Docker build
Actualmente `amazoniaviva/settings.py:82-87` solo llama a `cloudinary.config(...)` y **no define `CLOUDINARY_STORAGE`**. En `django-cloudinary-storage==0.3.0`, si algún código, check o prueba instancia `storages['default']` (`MediaCloudinaryStorage`), el paquete exige `CLOUDINARY_STORAGE = {'CLOUD_NAME': ..., 'API_KEY': ..., 'API_SECRET': ...}` (o `CLOUDINARY_URL`) con valores no vacíos, lanzando `ImproperlyConfigured` si están vacíos o ausentes.

Sin embargo:
- En `.github/workflows/deploy.yml:47-52`, el job `verify` **no** define `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY` ni `CLOUDINARY_API_SECRET`.
- En `docker build` (`amazoniaviva/Dockerfile`), tampoco existen secretos de Cloudinary.
- En `autenticacion/models.py`, todas las imágenes reales usan `cloudinary.models.CloudinaryField` (SDK `cloudinary`, configurado por `cloudinary.config(...)`), no `default_storage`.

**Solución recomendada:** Definir `CLOUDINARY_STORAGE` junto a `cloudinary.config(...)` y seleccionar `MediaCloudinaryStorage` cuando las 3 variables Cloudinary estén configuradas, con fallback seguro a `FileSystemStorage` cuando estén vacías (build/CI):
```python
CLOUDINARY_CLOUD_NAME = config('CLOUDINARY_CLOUD_NAME', default='')
CLOUDINARY_API_KEY = config('CLOUDINARY_API_KEY', default='')
CLOUDINARY_API_SECRET = config('CLOUDINARY_API_SECRET', default='')
_CLOUDINARY_CONFIGURED = all([CLOUDINARY_CLOUD_NAME, CLOUDINARY_API_KEY, CLOUDINARY_API_SECRET])

cloudinary.config(
    cloud_name=CLOUDINARY_CLOUD_NAME,
    api_key=CLOUDINARY_API_KEY,
    api_secret=CLOUDINARY_API_SECRET,
    secure=True,
)

CLOUDINARY_STORAGE = {
    'CLOUD_NAME': CLOUDINARY_CLOUD_NAME,
    'API_KEY': CLOUDINARY_API_KEY,
    'API_SECRET': CLOUDINARY_API_SECRET,
}

STORAGES = {
    'default': {
        'BACKEND': (
            'cloudinary_storage.storage.MediaCloudinaryStorage'
            if _CLOUDINARY_CONFIGURED
            else 'django.core.files.storage.FileSystemStorage'
        ),
    },
    'staticfiles': {
        'BACKEND': 'whitenoise.storage.CompressedManifestStaticFilesStorage',
    },
}
```
Y eliminar por completo `DEFAULT_FILE_STORAGE` (línea 89) y `STATICFILES_STORAGE` (línea 220).

---

## 3. Comportamiento de `amazoniaviva/settings.py` durante `docker build` (`collectstatic --noinput`)

Al ejecutar `python manage.py collectstatic --noinput` dentro de `docker build` (sin `.env` ni `build-args`):

1. `SECRET_KEY = config('SECRET_KEY')` (`settings.py:39`) **no tiene `default`** -> lanzará `decouple.UndefinedValueError: SECRET_KEY not found.` si no se pasa en el comando `RUN`.
2. `DEBUG = config('DEBUG', default=False, cast=bool)` (`settings.py:40`) -> por defecto es `False`, por lo que `settings.py:41-42` exige `len(SECRET_KEY) >= 50` (si no, lanza `ValueError`).
3. `CHECKOUT_MODE` (`'disabled'`), `PAYMENT_PROVIDER` (`'none'`), `WOMPI_ENVIRONMENT` (`'test'`) (`settings.py:43-55`) -> tienen defaults válidos.
4. `DATABASE_URL` (`settings.py:149-158`) -> `config('DATABASE_URL', default='')` cae al diccionario `postgresql` sin abrir conexión de red durante `collectstatic`.
5. `CLOUDINARY_*` (`settings.py:83-85`) -> `default=''`; con el orden `INSTALLED_APPS` corregido y `_CLOUDINARY_CONFIGURED`, `collectstatic` no contacta a Cloudinary ni lanza `ImproperlyConfigured`.

**Invocación limpia en `Dockerfile` (sin `ENV` persistente ni debilitar `settings.py`):**
```dockerfile
RUN SECRET_KEY=collectstatic-build-only-placeholder-key-0123456789abcdef \
    python manage.py collectstatic --noinput
```
- No usa `ENV SECRET_KEY=...` ni `ENV DEBUG=True`, por lo que **ningún secreto ficticio ni `DEBUG=True` queda grabado en la imagen final**.
- Tiene >= 50 caracteres, por lo que pasa `settings.py:41` incluso con `DEBUG=False`.
- Mantiene intacta la validación estricta de `SECRET_KEY` y `DEBUG=False` en tiempo de ejecución en producción.

---

## 4. Diseño de Mejoras para `amazoniaviva/Dockerfile`

### 4.1 Gunicorn (`--workers`, `--timeout`, logs) bajo límite `1G`
En `docker-compose.yml:30-35`, `backend` tiene `limits.memory: 1G` (`reservations.memory: 512M`).
- Cada worker síncrono de Gunicorn cargando Django 6 + DRF + ReportLab + OpenPyXL + Pillow consume ~120–180 MB RSS base (con picos al exportar Excel/PDF/ZIP).
- `--workers 3`: ~400–540 MB en reposo (incluyendo master), dejando ~480–600 MB de holgura bajo `1G` para picos de exportación sin riesgo de OOM killer (mientras que 1 worker serializa toda la API y 4 workers acercarían el techo de 1G bajo concurrencia de reportes).
- `--timeout 120`: evita cortes 502/worker timeout en descargas ZIP (`DescargarEvidenciasZipView`), generación de PDF/Excel (`vistas_reportes.py`) o cargas masivas con subida a Cloudinary.
- `--max-requests 1000 --max-requests-jitter 100`: reciclaje preventivo de workers contra fugas graduales de memoria en librerías C/imagen (`Pillow`/`ReportLab`).
- `--access-logfile - --error-logfile -`: envía logs a `stdout`/`stderr` para `docker compose logs`.

### 4.2 Usuario no-root (`groupadd` / `useradd` + `chown`)
La imagen base es Debian (`FROM python:3.12-slim`), donde `groupadd`/`useradd` están siempre disponibles.
- Crear grupo y usuario de sistema `appuser` sin home ni shell interactiva.
- Crear `/app/staticfiles` y asignar propiedad de `/app` a `appuser:appuser` (`COPY --chown=appuser:appuser . .` + `chown -R appuser:appuser /app/staticfiles`), luego cambiar a `USER appuser` **antes** de ejecutar `collectstatic` (así `/app/staticfiles` nace propiedad de `appuser` sin duplicar capas pesadas con `chown -R` sobre todo `/app` después).

### 4.3 `HEALTHCHECK` compatible con `DEBUG=False` (`SECURE_SSL_REDIRECT=True`) y `ALLOWED_HOSTS`
Puntos críticos detectados en `amazoniaviva/settings.py`:
1. **TLS redirect (`settings.py:116,122`):** Con `DEBUG=False`, `SECURE_SSL_REDIRECT = True`. Una petición HTTP plana a `http://127.0.0.1:8000/...` sin cabecera `X-Forwarded-Proto: https` recibe `301` hacia `https://127.0.0.1:8000/...` y falla porque Gunicorn escucha solo HTTP. Al enviar `X-Forwarded-Proto: https`, `SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')` hace que Django reconozca la petición como segura y no redirija.
2. **Host header (`settings.py:59`):** Si en producción `.env` define `ALLOWED_HOSTS=api.adsoproject.dev` (sin `127.0.0.1`), pedir `Host: 127.0.0.1:8000` devolvería `400 DisallowedHost`. Tomar el primer host válido (no vacío, no `*`, no `.wildcard`) de `os.environ.get('ALLOWED_HOSTS', '127.0.0.1')` en Python asegura coincidencia tanto con el default como con `.env` personalizado.
3. **Selección de endpoint:**
   - `/api/schema/` (`SpectacularAPIView`) regenera todo el esquema OpenAPI de ~73 rutas cada 30s (alto consumo CPU innecesario).
   - **`/admin/login/`** (`amazoniaviva/urls.py:22`, **recomendado**): devuelve HTTP `200` sin autenticación, no consulta la base de datos en `GET`, no modifica contratos de API ni requiere añadir vistas nuevas, y además valida que `CompressedManifestStaticFilesStorage` (`staticfiles.json`) está intacto al renderizar `{% static "admin/css/login.css" %}`.
   - *(Alternativa opcional)*: añadir una ruta `/health/` o `/api/health/` que devuelva `JsonResponse({"status": "ok"})` si se prefiere evitar el render HTML del admin; requiere modificar `amazoniaviva/urls.py` y añadir prueba unitaria.
4. `python:3.12-slim` no incluye `curl` por defecto; usar `urllib.request` de la biblioteca estándar evita instalar paquetes adicionales.

---

## 5. Propuesta Exacta de Cambios (`before → after`)

### 5.1 `amazoniaviva/settings.py`

**Bloque 1 — `INSTALLED_APPS` (líneas 67–81):**
```python
# Before (líneas 73-77)
    'django.contrib.messages',
    'cloudinary_storage',
    'django.contrib.staticfiles',
    'cloudinary',
```
```python
# After
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'cloudinary_storage',
    'cloudinary',
```

**Bloque 2 — Configuración Cloudinary y eliminación de `DEFAULT_FILE_STORAGE` (líneas 82–90):**
```python
# Before (líneas 82-90)
cloudinary.config(
  cloud_name = config('CLOUDINARY_CLOUD_NAME', default=''),
  api_key = config('CLOUDINARY_API_KEY', default=''),
  api_secret = config('CLOUDINARY_API_SECRET', default=''),
  secure = True
)

DEFAULT_FILE_STORAGE = 'cloudinary_storage.storage.MediaCloudinaryStorage'
```
```python
# After
CLOUDINARY_CLOUD_NAME = config('CLOUDINARY_CLOUD_NAME', default='')
CLOUDINARY_API_KEY = config('CLOUDINARY_API_KEY', default='')
CLOUDINARY_API_SECRET = config('CLOUDINARY_API_SECRET', default='')
_CLOUDINARY_CONFIGURED = all([CLOUDINARY_CLOUD_NAME, CLOUDINARY_API_KEY, CLOUDINARY_API_SECRET])

cloudinary.config(
    cloud_name=CLOUDINARY_CLOUD_NAME,
    api_key=CLOUDINARY_API_KEY,
    api_secret=CLOUDINARY_API_SECRET,
    secure=True,
)

CLOUDINARY_STORAGE = {
    'CLOUD_NAME': CLOUDINARY_CLOUD_NAME,
    'API_KEY': CLOUDINARY_API_KEY,
    'API_SECRET': CLOUDINARY_API_SECRET,
}

STORAGES = {
    'default': {
        'BACKEND': (
            'cloudinary_storage.storage.MediaCloudinaryStorage'
            if _CLOUDINARY_CONFIGURED
            else 'django.core.files.storage.FileSystemStorage'
        ),
    },
    'staticfiles': {
        'BACKEND': 'whitenoise.storage.CompressedManifestStaticFilesStorage',
    },
}
```

**Bloque 3 — Archivos estáticos (líneas 218–221):**
```python
# Before (líneas 218-220)
STATIC_URL = 'static/'
STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')
STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'
```
```python
# After
STATIC_URL = '/static/'
STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')
```
*(Nota: `'static/'` también funciona con WhiteNoise, pero `'/static/'` es la forma explícita recomendada para producción detrás de proxy).*

### 5.2 `amazoniaviva/Dockerfile`

```dockerfile
# Before (líneas 1-17)
FROM python:3.12-slim
WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

RUN apt-get update \
    && apt-get install -y libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt 

COPY . .

EXPOSE 8000
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "amazoniaviva.wsgi:application"]
```

```dockerfile
# After
FROM python:3.12-slim
WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

RUN apt-get update \
    && apt-get install -y --no-install-recommends libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

RUN groupadd --system appuser \
    && useradd --system --gid appuser --no-create-home appuser \
    && mkdir -p /app/staticfiles \
    && chown -R appuser:appuser /app

COPY --chown=appuser:appuser . .

USER appuser

RUN SECRET_KEY=collectstatic-build-only-placeholder-key-0123456789abcdef \
    python manage.py collectstatic --noinput

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import os, urllib.request; host = next((h.strip() for h in os.environ.get('ALLOWED_HOSTS', '127.0.0.1').split(',') if h.strip() and h.strip() != '*' and not h.strip().startswith('.')), '127.0.0.1'); req = urllib.request.Request('http://127.0.0.1:8000/admin/login/', headers={'Host': host, 'X-Forwarded-Proto': 'https'}); urllib.request.urlopen(req, timeout=3)" || exit 1

CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "3", "--timeout", "120", "--max-requests", "1000", "--max-requests-jitter", "100", "--access-logfile", "-", "--error-logfile", "-", "amazoniaviva.wsgi:application"]
```

---

## 6. Notas de Coordinación con Otras Tareas de `M1`
- **`P0-11` (`.dockerignore` / `.gitignore`):** Añadir `staticfiles/` a `.gitignore` y `.dockerignore` evita copiar un directorio `staticfiles/` local al contexto de `docker build` antes del `RUN collectstatic --noinput`.
- **`P0-03` infra (`docker-compose.yml`):** El servicio `frontend` (`docker-compose.yml:17-18`) puede pasar a `depends_on: backend: condition: service_healthy` gracias al `HEALTHCHECK` anterior.
- **No-regresión en `deploy.yml`:** El flujo existente de `.github/workflows/deploy.yml` (`check`, `makemigrations --check`, `test`, `DEBUG=false check --deploy`, `docker/build-push-action`) funciona sin cambios en variables de entorno de CI.
