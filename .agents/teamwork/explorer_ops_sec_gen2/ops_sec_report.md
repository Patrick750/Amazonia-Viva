# Informe Diagnóstico: Seguridad, Secretos, Despliegue/Operación y Documentación — Amazonia Viva

- **Agente:** `explorer_ops_sec_gen2` (Teamwork Explorer — solo lectura)
- **Rama inspeccionada:** `docs/mej-005-pagos` (`5a6ba92`), con `main` en `8702a23` (`v5.28.1`)
- **Fecha de inspección:** 2026-11-20T19:54Z – 20:18Z
- **Alcance:** Evaluación punto por punto de:
  1. **Seguridad y manejo de secretos**
  2. **Despliegue, infraestructura y operación**
  3. **Documentación operativa y versionamiento**

---

## Resumen Ejecutivo y Veredicto del Área

**Veredicto en estas dimensiones:** **NO LISTO para producción general con clientes reales** (múltiples bloqueadores críticos de seguridad operativa, despliegue y continuidad del servicio).

La aplicación cuenta con una base de endurecimiento relevante implementada en la versión 5.0.0 (`documentacion/seguridad-implementada.md`, `autenticacion/permissions.py`, `autenticacion/compras.py`, `autenticacion/wompi.py`, `autenticacion/throttles.py`), como autenticación JWT por defecto, rotación/blacklist de refresh tokens, validación transaccional y atómica de compras, integración server-side con Wompi y permisos de propiedad en recursos clave. Sin embargo, persisten **bloqueadores críticos y riesgos altos** que impiden lanzar a clientes reales de forma segura y confiable:

### Tabla Resumen de Hallazgos

| ID | Dimensión | Hallazgo | Severidad | Evidencia principal |
|---|---|---|---|---|
| SEC-01 | Secretos / Git | Commits con secretos incrustados (`fce7974`, `e99c488`) siguen alcanzables en historial Git y credenciales de prueba/BD local (`db.sqlite3`) están versionadas | **BLOQUEADOR CRÍTICO** | `git cat-file -t fce7974/e99c488`; `documentacion/seguridad-implementada.md:116-118`; `git ls-files` (`db.sqlite3`, `create_test_users.py:41`) |
| SEC-02 | Autenticación / Flujo cliente | Sin verificación de email al registrarse ni flujo de recuperación/restablecimiento de contraseña | **BLOQUEADOR CRÍTICO** | `autenticacion/serializers.py:59-105`; `autenticacion/urls.py`; `frontend_project/src/views/login.vue` |
| SEC-03 | Subida de archivos / DoS | Endpoints de evidencias, productos y carga masiva sin validación de magic bytes ni límite de tamaño; ZIP de evidencias sin tope en memoria | **ALTO** | `autenticacion/vistas_experiencias.py:115-139,281-348`; `autenticacion/serializers_productos.py:20-24`; `autenticacion/views.py:390-582,1481-1502`; `autenticacion/views_productos.py:155-287` |
| SEC-04 | Seguridad Django 6 / Storage | `DEFAULT_FILE_STORAGE` y `STATICFILES_STORAGE` obsoletos (eliminados en Django 5.1+/6.0) en lugar de `STORAGES` | **BLOQUEADOR CRÍTICO** | `amazoniaviva/settings.py:89,220` (`Django==6.0.2` en `requirements.txt:9`) |
| SEC-05 | Seguridad de cuentas / Admin | `VerificarCredenciales` usa fixture mock con `time.sleep(2)`; `/admin/` expuesto sin rate limit ni restricción; `TokenRefreshView` y `signup/*` sin throttle | **ALTO** | `autenticacion/views.py:44-84,1516-1568`; `autenticacion/fixtures/datos_gobierno.json`; `amazoniaviva/urls.py:22`; `autenticacion/urls.py:30` |
| SEC-06 | Estabilidad / DoS / Inyección | Parámetros de paginación/rango sin tope (`months`, `page_size`), bare `except:`, `CSV/Excel formula injection` y XML sin escapar en PDF ReportLab | **MEDIO** | `autenticacion/views.py:625,1026`; `autenticacion/vistas_liquidacion.py:398-525`; `autenticacion/vistas_reportes.py:286-460` |
| SEC-07 | Frontend / XSS / Tokens | JWT (`token`, `refresh_token`) almacenado en `localStorage` (vulnerable ante XSS); `v-html` presente solo para iconos internos estáticos | **MEDIO** | `frontend_project/src/api/axios.js:9,20,26-27`; `frontend_project/src/views/login.vue:27-28`; `dashboard.vue:444,449` |
| OPS-01 | Despliegue / Staticfiles | Ni `amazoniaviva/Dockerfile` ni `.github/workflows/deploy.yml` ejecutan `collectstatic` (Admin/Swagger y WhiteNoise rotos o sin manifiesto) | **BLOQUEADOR CRÍTICO** | `amazoniaviva/Dockerfile:1-17`; `.github/workflows/deploy.yml:161-170`; `amazoniaviva/settings.py:218-220` |
| OPS-02 | Infraestructura / Base de datos | PostgreSQL (`db`) expone puerto `5433:5432` al host y está conectado a la red externa `proxy-network`; ausencia total de backups automáticos | **BLOQUEADOR CRÍTICO** | `docker-compose.yml:48-63,89-90`; `.github/workflows/deploy.yml:152-170` |
| OPS-03 | Operación / Pagos | `expirar_pedidos` (que libera stock/cupos tras 30 min) NO tiene scheduler/cron configurado en Docker, Compose ni workflows | **BLOQUEADOR CRÍTICO** | `autenticacion/management/commands/expirar_pedidos.py:8`; `documentacion/seguridad-implementada.md:109`; `docker-compose.yml` |
| OPS-04 | CI/CD / Despliegue | `deploy.yml` despliega a producción en `push` de rama temporal `codex/mej-003-estandar-paquetes`, ejecuta `up -d --build` tras `pull`, usa `appleboy/ssh-action@master` sin pin de versión y carece de rollback | **ALTO** | `.github/workflows/deploy.yml:5-13,78-84,146,162-168` |
| OPS-05 | Contenedores / Resiliencia | Contenedores `backend` y `frontend` corren como `root`, sin `HEALTHCHECK`, sin `depends_on` hacia `db`, Gunicorn con 1 worker por defecto, `npm install` en lugar de `npm ci`, Nginx sin cabeceras de seguridad ni compresión | **ALTO** | `amazoniaviva/Dockerfile:1-17`; `frontend_project/Dockerfile:6,11-18`; `frontend_project/nginx.conf:1-23`; `docker-compose.yml:3-63` |
| OPS-06 | Observabilidad / Logs | Solo `StreamHandler` a consola (`level=WARNING`), sin correlación de requests, sin rotación/agregación externa ni alertas/monitoreo (Sentry/Prometheus/Uptime) | **MEDIO** | `amazoniaviva/settings.py:227-249`; `autenticacion/vistas_experiencias.py:197,210,275` (`print()`) |
| DOC-01 | Documentación operativa | `README.md` desactualizado (menciona Render/Neon en lugar de VPS/Docker Compose); faltan runbooks de instalación en producción, proxy inverso, backup/restore, rollback y respuesta a incidentes | **ALTO** | `README.md:18-20`; `documentacion/seguridad-implementada.md:102-143`; `docker-compose.yml` |
| DOC-02 | Artefactos residuales en repo | Archivos de scratch, backups temporales y scripts de prueba versionados en la raíz del repo (`temp_views_0891f6b.py`, `scratch/*`, `db.sqlite3`, `correcciones.md`) | **BAJO** | `git ls-files` en raíz y `scratch/` |
| DOC-03 | Versionamiento | `VERSION` (`5.28.1`), `package.json`, `package-lock.json`, `README.md` consistentes; `scripts/versionamiento.py check` y 22 pruebas pasan | **OK** | `VERSION`; `scripts/versionamiento.py`; `tests/test_versionamiento.py` |

---

## Dimensión 1: Seguridad y Manejo de Secretos

### 1.1 Configuración de Seguridad en Django (`amazoniaviva/settings.py` y `urls.py`)

| Control | Estado Observado | Severidad | Evidencia |
|---|---|---|---|
| `SECRET_KEY` | Obligatoria vía `decouple.config('SECRET_KEY')`; exige `len >= 50` cuando `DEBUG=False` | **OK** | `amazoniaviva/settings.py:39-42` |
| `DEBUG` | `config('DEBUG', default=False, cast=bool)` (por defecto `False`) | **OK** | `amazoniaviva/settings.py:40` |
| `ALLOWED_HOSTS` | Lista explícita vía env con default `localhost,127.0.0.1,api.adsoproject.dev` (sin `'*'`) | **OK** | `amazoniaviva/settings.py:59` |
| `CORS_*` | `CORS_ALLOW_ALL_ORIGINS = False`, `CORS_ALLOW_CREDENTIALS = True`, orígenes explícitos vía env | **OK** | `amazoniaviva/settings.py:102-110` |
| `CSRF_TRUSTED_ORIGINS` | Orígenes explícitos vía env (incluye locales + `https://api.adsoproject.dev`, `https://amazoniaviva.adsoproject.dev`) | **OK** | `amazoniaviva/settings.py:111-115` |
| HTTPS / HSTS / Cookies / Proxy | `SECURE_SSL_REDIRECT`, `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, `SECURE_HSTS_SECONDS = 31536000`, `SECURE_HSTS_INCLUDE_SUBDOMAINS`, `SECURE_HSTS_PRELOAD` activos cuando `not DEBUG`; `SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')`. `XFrameOptionsMiddleware` activo (default `DENY`) | **OK (condicionado al proxy)** | `amazoniaviva/settings.py:100,116-122` |
| **Storage en Django 6.0.2** | Usa `DEFAULT_FILE_STORAGE = 'cloudinary_storage.storage.MediaCloudinaryStorage'` y `STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'`. En Django 6.0 (`requirements.txt:9`), ambas variables fueron eliminadas/reemplazadas por `STORAGES`, por lo que Django ignora `STATICFILES_STORAGE` / `DEFAULT_FILE_STORAGE` o falla en checks/runtime según versión de `django-cloudinary-storage` (`0.3.0`) | **BLOQUEADOR CRÍTICO** | `amazoniaviva/settings.py:89,220`; `requirements.txt:9-10,31` |
| `CHECKOUT_MODE` y `ALLOW_WITHDRAWALS` | Seguros por defecto (`disabled` y `False`), validados al arrancar | **OK** | `amazoniaviva/settings.py:43-46` |
| Validadores de contraseña | Los 4 validadores estándar de Django configurados y ejecutados en registro mediante `PasswordValidationMixin` | **OK** | `amazoniaviva/settings.py:181-194`; `autenticacion/serializers.py:48-56` |
| Documentación OpenAPI (`/api/schema/`, `/api/docs/`) | Expuestos en `urls.py` sin `permission_classes` propios; heredan `DEFAULT_PERMISSION_CLASSES = ('rest_framework.permissions.IsAuthenticated',)` (cualquier usuario autenticado puede descargar el esquema completo de la API) | **BAJO** | `amazoniaviva/urls.py:24-25`; `amazoniaviva/settings.py:164` |
| Panel `/admin/` | Expuesto en la ruta por defecto `/admin/` sin rate limiting ni protección adicional contra fuerza bruta (`CredentialsThrottle` solo cubre endpoints DRF) | **MEDIO** | `amazoniaviva/urls.py:22` |
| Cabeceras HTTP en Frontend Nginx | `frontend_project/nginx.conf` no define `X-Frame-Options`, `X-Content-Type-Options`, `Referrer-Policy`, `Content-Security-Policy`, `Permissions-Policy` ni `server_tokens off` | **ALTO** | `frontend_project/nginx.conf:1-23` |

### 1.2 Autenticación, Autorización / RBAC, IDOR y Flujos de Cuenta

- **Autenticación por defecto y JWT (`OK` con observaciones):**
  - `REST_FRAMEWORK['DEFAULT_PERMISSION_CLASSES'] = ('rest_framework.permissions.IsAuthenticated',)` (`amazoniaviva/settings.py:164`).
  - `SIMPLE_JWT` con `ACCESS_TOKEN_LIFETIME = 15 min`, `REFRESH_TOKEN_LIFETIME = 7 días`, `ROTATE_REFRESH_TOKENS = True`, `BLACKLIST_AFTER_ROTATION = True` (`amazoniaviva/settings.py:168-176`).
  - `Logout` verifica titularidad (`str(token['user_id']) != str(request.user.pk)`) y revoca el refresh token (`autenticacion/views.py:119-132`).
- **RBAC y control de propiedad / IDOR (`OK` en flujos principales):**
  - Clases dedicadas `IsAgencia`, `IsProveedor`, `IsTurista`, `IsEmpresa`, `IsComprador` (`autenticacion/permissions.py:4-29`).
  - Paquetes (`UpdatePack`, `DeletePack`), Productos (`ProductoDetalleAPIView`), Recorridos (`recorrido_de_la_agencia`), Evidencias (`SubirEvidenciaView`, `DescargarEvidenciasZipView`), Feedback (`DetalleFeedbackView`), Pedidos (`EstadoPedidoView`, `CancelarPedidoPendienteView`, `operaciones_pedidos.py`), Liquidación (`_get_user_item_info`, `RetirosView`) y Reportes (`ExportarManifiestoAgenciaAPIView`, `ExportarDespachoProveedorAPIView`) filtran por `request.user` / propietario del recurso.
  - Los serializers de registro (`AgenciaSerializer`, `ProveedorSerializers`, `TuristaSerializers`) y edición (`NewPack`, `ProductoSerializer`, `*PerfilSerializer`) bloquean asignación directa de roles, `agencia`/`proveedor` e inmutabilidad de `nit`/`rut`/`numero_identidad`.
- **Ausencia de verificación de cuenta al registrarse (`BLOQUEADOR CRÍTICO`):**
  - `RegistroAgencia`, `RegistroProveedor` y `RegistroTurista` (`autenticacion/views.py:44-83`; `autenticacion/serializers.py:59-105`) crean cuentas activas inmediatamente (`is_active=True`) sin enviar código/enlace de verificación al correo ingresado. Cualquier usuario puede suplantar el correo de otra persona.
- **Ausencia de recuperación/restablecimiento de contraseña (`BLOQUEADOR CRÍTICO`):**
  - No existe ningún endpoint en `autenticacion/urls.py` ni pantalla/enlace en `frontend_project/src/views/login.vue` para recuperar contraseña olvidada. En producción con clientes reales, cualquier usuario que olvide su contraseña queda bloqueado de su cuenta o requiere intervención manual en BD.
- **Validación legal de NIT/RNT simulada (`ALTO`):**
  - `VerificarCredenciales` (`autenticacion/views.py:1516-1568`) realiza `time.sleep(2)` bloqueando el worker de Gunicorn y valida contra un JSON estático de juguete (`autenticacion/fixtures/datos_gobierno.json:1-6` con 3 NITs/RNTs falsos como `"900123456"`).
- **Rate Limiting / Brute-force (`MEDIO`):**
  - `CredentialsThrottle` (`autenticacion/throttles.py:9-39`) usa PostgreSQL con `select_for_update()` (5/min por IP + user/email) en `Login`, `VerificarEmail`, `VerificarCredenciales` y `ConfirmarPasswordView`.
  - **Brechas observadas:**
    1. `get_ident()` lee únicamente `request.META.get('REMOTE_ADDR', '')` (`throttles.py:35`): detrás de un proxy inverso (Docker `proxy-network`), `REMOTE_ADDR` será la IP del contenedor proxy salvo que el proxy reescriba/preserve el protocolo o limite por su cuenta; de lo contrario, **todos los clientes comparten un único bucket IP** y 5 fallos de un usuario bloquean a todos los demás en `VerificarEmail`/`Login`.
    2. `TokenRefreshView` (`autenticacion/urls.py:30`) y los 3 endpoints `signup/*` (`views.py:44-84`) no tienen throttling.
    3. `signup.vue:147-151` dispara 2 llamadas a `/api/verificaremail/` por intento de registro, agotando rápidamente el límite de 5/min.
    4. `/admin/login/` carece de throttling.

### 1.3 Integridad Financiera, Pagos y Liquidaciones

- **Compras (`autenticacion/compras.py`) — `OK`:**
  - Calcula precios y tarifa ecológica (1% `ROUND_HALF_UP`) exclusivamente en servidor usando `Decimal`; ignora montos enviados por el cliente; valida cantidades enteras `1..1000` y máx. 100 ítems; usa `@transaction.atomic`, `select_for_update()` en usuario/producto/paquete y `clave_operacion` UUID + `huella_operacion` SHA-256 para idempotencia.
- **Wompi (`autenticacion/wompi.py`, `vistas_pagos.py`) — `OK` en lógica de verificación:**
  - Firma de integridad en `checkout_url`, validación de `checksum` con `hmac.compare_digest` en `validar_evento`, verificación obligatoria contra API privada (`/v1/transactions/{id}`) sin redirecciones y contrastando referencia, importe en centavos, moneda `COP`, ambiente y ventana de expiración (`vence_en`). Registra `EventoPago` con `checksum` único.
- **Retiros (`autenticacion/vistas_liquidacion.py`, `retiros.py`) — `OK` con brecha operativa:**
  - Bloqueado por defecto (`ALLOW_WITHDRAWALS=False`), serializado con `select_for_update()` sobre `Usuario`, descuenta retiros `Pendiente`, `Procesando` y `Pagado`. La transición a `Pagado` requiere comando CLI `cambiar_estado_retiro` con actor `is_staff`.
- **Bloqueador operativo en pagos (`expirar_pedidos`) — ver OPS-03.**

### 1.4 Subida de Archivos, Sanitización, XSS, SQLi y DoS

- **Subida de archivos (`ALTO`):**
  - `PerfilFotoView` (`autenticacion/views.py:1488-1491`) valida únicamente `archivo.content_type` (cabecera HTTP falsificable por el cliente) y tamaño máx. 20 MB, sin validar firma real de imagen (`Pillow`/`Image.verify`).
  - `SubirEvidenciaView` (`autenticacion/vistas_experiencias.py:115-139`) y `ProductoSerializer.archivos_subidos` (`autenticacion/serializers_productos.py:20-24` usa `FileField()` en vez de `ImageField()`) **no validan ni formato ni tamaño**.
  - `CargaMasivaPaquetesAPIView` (`views.py:390-582`) y `CargaMasivaProductosAPIView` (`views_productos.py:155-287`) cargan archivos `.csv`/`.xlsx` completos en memoria (`archivo.read()`, `openpyxl.load_workbook`) sin límite de tamaño ni número máximo de filas.
  - `DescargarEvidenciasZipView` (`vistas_experiencias.py:281-348`) descarga todas las imágenes de Cloudinary en `io.BytesIO()` en RAM sin tope de tamaño/cantidad (riesgo de OOM en contenedor de 1 GB).
- **SQL Injection (`OK` con observación):**
  - Las consultas SQL manuales en `PaquetesTuristicos` (`views.py:254-281`), `CatalogoTours` (`views.py:633,639-664`) y `CatalogoProductos` (`views.py:794-806`) usan placeholders parametrizados `%s` (no interpolan input del usuario directamente en SQL). No obstante, `agencia_id`/`proveedor_id` no se validan como enteros antes de pasarlos a PostgreSQL (un string no numérico provocará `DataError` -> 500).
- **DoS por parámetros sin cota / Exportaciones (`MEDIO`):**
  - `DashboardKPIsView` (`views.py:1026`): `months_range = int(request.query_params.get('months', 24))` sin límite superior ni manejo de `ValueError`.
  - `CatalogoTours` (`views.py:625`): `page_size` sin cota máxima.
  - `vistas_liquidacion.py:398-525` y `vistas_reportes.py:286-460`: exportaciones CSV/XLSX sin neutralización de **CSV/Formula Injection** (valores que empiezan con `=`, `+`, `-`, `@`); exportaciones PDF con ReportLab interpolan `nombre_empresa`, `tour_name`, `row['nombre']` sin `xml.sax.saxutils.escape` dentro de `Paragraph(...)`, pudiendo romper la generación del PDF si contienen `<` o `&`.
  - `CatalogoTours.get` (`views.py:598-602`) ejecuta escritura (`UPDATE`) en una petición `GET` pública.
- **Frontend XSS y manejo de tokens (`MEDIO`):**
  - `v-html` aparece en `dashboard.vue:444,449`, `MenuLateralPerfil.vue:61`, `VentasProveedor.vue:413` y `perfil-empresa.vue:124`, exclusivamente con definiciones de iconos SVG internas del código (no entradas de usuario).
  - Los tokens JWT (`token` y `refresh_token`) se guardan en `localStorage` (`frontend_project/src/api/axios.js:9,20,26-27`; `login.vue:27-28`; `signup.vue:174-175`). Aunque es funcional para SPA cross-domain, cualquier vulnerabilidad XSS futura permitiría exfiltrar ambos tokens (a diferencia de cookies `HttpOnly`).

### 1.5 Manejo de Secretos, `.env.example`, `.gitignore` e Historial

- **`.env.example` (`MEDIO`):**
  - Cubre `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, `CSRF_TRUSTED_ORIGINS`, `DATABASE_URL`, `TEST_DATABASE_URL`, `CLOUDINARY_*`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `CHECKOUT_MODE`, `ALLOW_WITHDRAWALS`, `PAYMENT_PROVIDER`, `WOMPI_*` (`.env.example:1-25`).
  - **Faltantes o desalineaciones:** No documenta `RECORRIDOS_ZONA_HORARIA`, `RECORRIDOS_DISTANCIA_MAXIMA_M`, `POSTGRES_DB`/`POSTGRES_USER`/`POSTGRES_PASSWORD` (usados por `docker-compose.yml:55-57` y `settings.py:152-154`), ni la discrepancia `PASSWORD_CORREO` aceptada en `settings.py:31`.
- **`.gitignore` y `.dockerignore` (`ALTO`):**
  - `.gitignore:4,8,10-11` ignora `.env`, `.env.*` (salvo `!.env.example`) y `db.sqlite3`. **Sin embargo, `db.sqlite3` (1.05 MB) sigue trackeado en Git** (`git ls-files` lo confirma), por lo que permanece en el repositorio remoto.
  - `.dockerignore:1-14` excluye `.git`, `.env`, `.env.*`, `*.sqlite3`, `scratch`, `temp_views_*.py`, `frontend_project/dist`. (Bien para imagen backend, aunque no excluye `db.sqlite3` explícitamente si cambia la extensión, `*.sqlite3` sí lo cubre).
- **Secretos en el código actual vs. historial Git (`BLOQUEADOR CRÍTICO`):**
  - En el árbol de trabajo actual no se encontraron API keys activas de Cloudinary/Wompi/Django `SECRET_KEY` en `settings.py` ni workflows (CI usa placeholders explícitos `test-only-password` y `ci-only-placeholder-key-...` en `deploy.yml:40,48`).
  - Existen contraseñas hardcoded de prueba (`"pac131pap"`) en `create_test_users.py:41,66`, `seed_users.py:42`, `seed_products.py:25` (los comandos `seed_*` exigen `DEBUG=true` y `CHECKOUT_MODE=demo`, pero `create_test_users.py` en raíz **no tiene ese guard**).
  - **Exposición crítica en historial Git:** Los commits `fce7974` y `e99c488` documentados en `documentacion/seguridad-implementada.md:116` como portadores de credenciales incrustadas **siguen presentes y alcanzables en el repositorio Git local/remoto** (`git cat-file -t fce7974` -> `commit`; `git cat-file -t e99c488` -> `commit`). No hay evidencia en el repo de que la limpieza de historial (`git-filter-repo`) ni la rotación en Cloudinary/VPS se hayan completado.

---

## Dimensión 2: Despliegue, Infraestructura y Operación

### 2.1 CI/CD (`.github/workflows/`)

- **`.github/workflows/deploy.yml`:**
  - **Lo positivo:** Ejecuta un job `verify` previo (`deploy.yml:25-108`) con PostgreSQL 16 service container, `scripts/versionamiento.py check`, `test_versionamiento.py`, `manage.py check`, `makemigrations --check --dry-run`, `manage.py test autenticacion --noinput`, `DEBUG=false manage.py check --deploy --tag security --fail-level WARNING` y `npm ci && npm run build`. Resuelve el `release_sha` versionado desde el artifact `versioned-reference` de `Version Bump on Merge` (`deploy.yml:54-90`).
  - **Hallazgos críticos/altos:**
    1. **Rama temporal activa despliegue a producción (`ALTO`):** `deploy.yml:6-8,78-84` dispara el despliegue a producción en cada `push` a `codex/mej-003-estandar-paquetes` sin esperar merge a `main`.
    2. **Falta `collectstatic` en imagen y despliegue (`BLOQUEADOR CRÍTICO`):** Ni `amazoniaviva/Dockerfile` ni `deploy.yml:161-170` ejecutan `python manage.py collectstatic --no-input`. Con `WhiteNoiseMiddleware` y `CompressedManifestStaticFilesStorage` (`settings.py:94,220`), el directorio `staticfiles/` no existirá en producción.
    3. **Contradicción `pull` vs `--build` (`ALTO`):** `deploy.yml:128-143` construye y publica imágenes `:latest` a Docker Hub; luego en el VPS (`deploy.yml:162,168`) ejecuta `docker compose pull` seguido de `docker compose up -d --build`. El `--build` en el VPS reconstruye desde el código fuente en lugar de usar las imágenes inmutables publicadas (desperdicia CPU/RAM en el VPS y rompe la inmutabilidad del artefacto verificado). Además usa etiqueta mutable `:latest` en lugar de SHA/tag de versión (`vX.Y.Z`), impidiendo rollback determinista.
    4. **Sin backup previo a migraciones ni estrategia de zero-downtime / rollback (`BLOQUEADOR CRÍTICO` / `ALTO`):** `deploy.yml:164` ejecuta `migrate --noinput` directamente sobre la BD de producción sin `pg_dump` previo y sin script/paso automático de rollback si falla `check --deploy` o el arranque.
    5. **Acción SSH sin fijar a SHA/tag inmutable (`MEDIO`):** `uses: appleboy/ssh-action@master` (`deploy.yml:146`) apunta a una rama móvil (`@master`).
    6. **Pruebas CI omiten validación de seguridad en `verify` real con `DEBUG=false` al correr tests (`BAJO`):** `verify` usa `DEBUG: 'true'` durante `manage.py test`, y `build.sh` (para Render) queda obsoleto frente al flujo Docker/VPS actual.

- **`.github/workflows/pr-lint.yml` y `version-on-merge.yml` (`OK`):**
  - `pr-lint.yml` usa `permissions: contents: read` y `persist-credentials: false`, validando commits y tests de versionamiento.
  - `version-on-merge.yml` serializa con `concurrency` (`queue: max`), valida tests y publica commits/tags atómicamente.

### 2.2 Contenedores, Servidor Web/Proxy y Persistencia (`Dockerfile*`, `docker-compose.yml`, `nginx.conf`)

- **Exposición de PostgreSQL (`BLOQUEADOR CRÍTICO`):**
  - `docker-compose.yml:52-53`: `db` publica `ports: - "5433:5432"` en todas las interfaces del host (`0.0.0.0:5433`), y además (`docker-compose.yml:62-63`) está unido a la red externa `proxy-network` en lugar de una red interna privada (`amazoniaviva-network` definida en línea 87 pero **sin uso**).
- **Ausencia de scheduler para `expirar_pedidos` (`BLOQUEADOR CRÍTICO`):**
  - `autenticacion/management/commands/expirar_pedidos.py:8` indica *"ejecutar cada minuto"*, y `documentacion/seguridad-implementada.md:109` advierte explícitamente: *"Sin scheduler los pedidos vencidos siguen reservando capacidad; no habilitar pending sin esa tarea"*. No existe contenedor worker/cron, crontab ni servicio systemd en el repositorio que ejecute este comando.
- **Usuario `root` en contenedores (`ALTO`):**
  - `amazoniaviva/Dockerfile:1-17` y `frontend_project/Dockerfile:11-18` no crean ni usan un `USER` no privilegiado.
- **Build de Frontend (`ALTO`):**
  - `frontend_project/Dockerfile:6` usa `RUN npm install` en lugar de `npm ci` (rompe determinismo del lockfile).
  - No recibe `ARG VITE_API_URL` ni variables `VITE_*` en build time (depende del fallback hardcodeado `https://api.adsoproject.dev/` en `frontend_project/src/api/axios.js:3`).
- **Nginx Frontend (`ALTO`):**
  - `frontend_project/nginx.conf:1-23` no configura cabeceras de seguridad, ni compresión gzip, ni políticas `Cache-Control` diferenciadas (vital para PWA: `sw.js` e `index.html` deben ser `no-cache` para evitar clientes atrapados en versiones viejas mientras `/assets/` puede ser inmutable).
- **Gunicorn y ciclo de vida (`ALTO`):**
  - `amazoniaviva/Dockerfile:17`: `CMD ["gunicorn", "--bind", "0.0.0.0:8000", "amazoniaviva.wsgi:application"]` — ejecuta 1 solo worker síncrono por defecto, sin `--workers`, `--timeout`, `--access-logfile -`, ni `--error-logfile -`. Con el `time.sleep(2)` en `VerificarCredenciales` o descargas de Cloudinary en `DescargarEvidenciasZipView`, 1 worker bloquea toda la API.
  - `docker-compose.yml` no define `HEALTHCHECK` en `db`, `backend` ni `frontend`, ni `depends_on` con `condition: service_healthy` entre `backend` y `db` (`deploy.yml:163-164` levanta `db` e inmediatamente ejecuta `migrate`, pudiendo fallar si Postgres tarda en inicializar).
  - No hay volumen de media persistente porque las imágenes usan Cloudinary; sin embargo, **no existe configuración de backups de PostgreSQL** (`postgres_data` es un volumen local sin respaldo programado ni retención externa).
- **Monitoreo, logs y alertas (`MEDIO`):**
  - `amazoniaviva/settings.py:227-249` solo configura `StreamHandler` a consola. Existen 3 `print(...)` residuales en `autenticacion/vistas_experiencias.py:197,210,275`. No hay endpoint `/health/` dedicado en Django, ni Sentry/error tracking, ni alertas de caída o métricas.

---

## Dimensión 3: Documentación Operativa y Versionamiento

### 3.1 Realidad del Código vs. Documentación

| Documento | Estado | Hallazgos |
|---|---|---|
| `README.md` | **Desactualizado (`ALTO`)** | Líneas `18-20` indican *"Servicios en la nube: ... Render + Neon"* y *"Despliegue: Render"*, lo cual contradice la arquitectura vigente en `.github/workflows/deploy.yml` y `docker-compose.yml` (Docker Hub + VPS con PostgreSQL en contenedor). Línea `52` instruye `npm install` en vez de `npm ci`. |
| `documentacion/seguridad-implementada.md` | **Muy bueno como registro de seguridad, insuficiente como runbook completo (`MEDIO`)** | Documenta fielmente Wompi, retiros, compras, CORS y pasos generales de despliegue/rotación (`102-143`), además de reconocer explícitamente los pendientes (rotación en Cloudinary, limpieza de historial Git, proxy, backup, `expirar_pedidos`). Sin embargo, faltan procedimientos ejecutables paso a paso para: configurar el proxy inverso externo (`proxy-network`), restaurar un backup paso a paso, ejecutar rollback de imágenes Docker y manejar incidentes en producción. |
| `documentacion/plan-seguridad.md` | **Referencia histórica (`OK`)** | Plan previo ejecutado en v5.0.0; consistente con `seguridad-implementada.md`. |
| `documentacion/versionamiento.md` e `instructivo-versionamiento.md` | **Bien documentado con desfase menor (`BAJO`)** | Explican con precisión el bot, formato de commits y sincronización. Nota menor: `instructivo-versionamiento.md:212` menciona la rama antigua `codex/mej-004-auth-ux` en `deploy.yml`, cuando actualmente `deploy.yml:8` referencia `codex/mej-003-estandar-paquetes`. |
| `documentacion/plan-mejoras-sistema.md` | **Planificación viva (`OK` / Informativo)** | Refleja estado de MEJ-001 a MEJ-005 y reconoce explícitamente qué aspectos no se han probado (dispositivos físicos, GPS real, mosaicos offline a escala). |
| `correcciones.md` y archivos raíz residuales | **Ruido operativo (`BAJO`)** | `correcciones.md` es una auditoría histórica previa; `temp_views_0891f6b.py` (176 KB), `scratch/*`, `create_test_users.py`, `create_test_products.py`, `update_test_products.py`, `enrich_extra_attributes.py` y `db.sqlite3` permanecen versionados en el repositorio. |

### 3.2 Versionamiento (`VERSION`, `scripts/versionamiento.py`, `tests/test_versionamiento.py`)

- `VERSION` contiene `5.28.1` y coincide exactamente con `frontend_project/package.json` (`5.28.1`), `frontend_project/package-lock.json` y `README.md` (`Versión: **5.28.1**`).
- `scripts/versionamiento.py` implementa validaciones estrictas de formato SemVer, orden topológico, detección de colisiones de tags, push atómico y sanitización de `<` `>` para `CHANGELOG.md`.

---

## Registro de Comprobaciones Locales Ejecutadas

| Comprobación | Comando | Resultado | Observación |
|---|---|---|---|
| Consistencia de versión | `python3 scripts/versionamiento.py check` | **PASS (exit 0)** | `Versión consistente: 5.28.1` |
| Pruebas de versionamiento | `python3 -m unittest discover -s tests -p 'test_versionamiento.py'` | **PASS (exit 0)** | `Ran 22 tests in 5.927s — OK` |
| Check de Django y despliegue | `python3 manage.py check` / `DEBUG=false ... manage.py check --deploy --tag security` | **NO EJECUTABLE EN ESTE ENTORNO (exit 1)** | `ModuleNotFoundError: No module named 'django'` (no hay virtualenv ni dependencias Python instaladas en este entorno; se requiere correr en entorno con `requirements.txt` instalado) |
| Build Frontend (`npm ci && npm run build`) | `which node npm` | **NO EJECUTABLE EN ESTE ENTORNO** | `node` y `npm` no están instalados en el PATH del entorno actual |
| Validación Docker (`docker`/`docker-compose`) | `which docker docker-compose` | **NO EJECUTABLE EN ESTE ENTORNO** | `docker` no está instalado en el entorno actual |
| Rastreo de historial Git | `git cat-file -t fce7974` / `e99c488` | **VERIFICADO** | Ambos commits históricos siguen existiendo como `commit` alcanzables |

---

## Recomendaciones Priorizadas Antes de Lanzar a Clientes Reales

1. **Bloqueadores inmediatos de Seguridad y Datos:**
   - Rotar **todas** las credenciales posiblemente expuestas en historial (`SECRET_KEY`, `CLOUDINARY_*`, passwords de BD/SMTP), limpiar el historial Git (`git-filter-repo` en coordinación) y eliminar `db.sqlite3` del control de versiones (`git rm --cached db.sqlite3`).
   - Migrar `DEFAULT_FILE_STORAGE` y `STATICFILES_STORAGE` en `amazoniaviva/settings.py` a la sintaxis `STORAGES` de Django 6 y validar con `python manage.py check --deploy`.
   - Implementar verificación de correo electrónico en registro y flujo seguro de restablecimiento de contraseña (`password reset`).
   - Retirar o deshabilitar `VerificarCredenciales` mock en producción (`datos_gobierno.json`).
2. **Bloqueadores inmediatos de Infraestructura y Operación:**
   - Ejecutar `python manage.py collectstatic --no-input` en `amazoniaviva/Dockerfile`.
   - Cerrar el puerto `5433:5432` de `db` en `docker-compose.yml` y mover `db` exclusivamente a una red interna (`internal: true`), dejando solo `frontend` y `backend` en `proxy-network`.
   - Configurar un servicio/cron en producción que ejecute `python manage.py expirar_pedidos` cada minuto antes de activar `CHECKOUT_MODE=pending`.
   - Automatizar respaldo diario (`pg_dump -Fc`) de PostgreSQL fuera del VPS y probar restauración.
   - Corregir `.github/workflows/deploy.yml`: retirar la rama temporal `codex/mej-003-estandar-paquetes` del disparador automático, usar tags inmutables por SHA/versión (sin `--build` en VPS después de `pull`), fijar `appleboy/ssh-action` por commit SHA, respaldar BD antes de `migrate` y añadir healthchecks/rollback.
   - Configurar múltiples workers en Gunicorn, usuarios no-root en Dockerfiles, `npm ci` en `frontend_project/Dockerfile`, cabeceras de seguridad y `Cache-Control` en `nginx.conf`.
3. **Hardening y Documentación Operativa:**
   - Validar magic bytes y tamaño máximo en todas las subidas de archivos (evidencias, productos, CSV/XLSX), acotar tamaño máximo del ZIP de evidencias, capar `page_size`/`months` y sanitizar CSV/XLSX/PDF contra formula/XML injection.
   - Configurar el proxy inverso para preservar IP real / rate limiting y revisar `CredentialsThrottle.get_ident` si hay proxy delante.
   - Actualizar `README.md` a la arquitectura Docker/VPS real y completar runbooks de instalación, proxy TLS, backup/restore, rollback y respuesta a incidentes.
