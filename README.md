# 🌿 Amazonia Viva

Versión: **5.28.6**

Plataforma web para la gestión y oferta de turismo amazónico. Conecta agencias, proveedores y turistas mediante una interfaz multi-rol con autenticación, paquetes turísticos y gestión de ventas.

## Problema y objetivos
Amazonia viva nace de la idea de integrar una plataforma donde los turistas puedan encontrar paquetes turísticos y productos relacionados con el turismo amazónico, y las agencias puedan ofrecer sus servicios y productos a los turistas. Existen muchas agencias turísticas poco conocidas en el sur del país, por lo que se busca darles visibilidad y ofrecer sus servicios a los turistas.

## 🛠️ Stack Tecnológico

- **Backend:** Django 6 (Python 3.12) + Django REST Framework + Gunicorn (`TIME_ZONE = 'America/Bogota'`)
- **Frontend:** Vue 3 + Vite + Vue Router + Tailwind CSS + Leaflet (PWA servida por Nginx)
- **Base de datos:** PostgreSQL (red interna Docker, respaldos automáticos `pg_dump`)
- **Autenticación:** JWT (SimpleJWT con rotación y blacklist) + verificación de correo y recuperación de contraseña
- **Servicios en la nube:** Cloudinary (imágenes) + GitHub Actions + Wompi (pagos)
- **Control de versiones:** Git
- **Despliegue:** VPS con Docker Compose + Nginx (proxy inverso TLS) + CI/CD desde `main`

---

## 📦 Historial de Versiones

Ver [CHANGELOG.md](./CHANGELOG.md) para el historial completo.

## 🚀 Instalación y Ejecución

### Entorno Docker Compose (recomendado para staging/producción)
```bash
# 1. Configurar .env a partir de .env.example (SECRET_KEY >= 50 chars, POSTGRES_*, SMTP, Wompi, CORPORATE_*)
cp .env.example .env

# 2. Construir y levantar servicios (db, backup, backend, scheduler, frontend)
docker compose up -d --build

# 3. Aplicar migraciones y catálogos base idempotentes (sin datos de demostración)
docker compose run --rm backend python manage.py migrate --noinput
docker compose run --rm backend python manage.py seed_groups
docker compose run --rm backend python manage.py seed_actividades
docker compose run --rm backend python manage.py seed_estandar_paquetes
docker compose run --rm backend python manage.py seed_categorias_paquetes
docker compose run --rm backend python manage.py seed_categorias_productos
```

### Backend (desarrollo local)
```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Configurar .env (para desarrollo local: DEBUG=true; compras y retiros deshabilitados por defecto)
python manage.py migrate
python manage.py seed_groups
python manage.py seed_actividades
python manage.py seed_estandar_paquetes
python manage.py seed_categorias_paquetes
python manage.py seed_categorias_productos

# Validaciones
python manage.py check
python manage.py makemigrations --check --dry-run
DEBUG=false python manage.py check --deploy --tag security --fail-level WARNING
python manage.py test autenticacion --noinput
python manage.py runserver
```

### Frontend (Vue + Vite)
```bash
cd frontend_project

# Instalar dependencias reproducibles y compilar
npm ci
npm run build

# Servidor de desarrollo local
npm run dev
```

---

## 📄 Licencia

Este proyecto fue desarrollado como parte de un proyecto académico/estudiantil.

## Seguridad y operación

- Guía de despliegue, proxy TLS, scheduler `expirar_pedidos`, backup/restore, Wompi Sandbox E2E y rollback: [despliegue-y-operacion.md](documentacion/despliegue-y-operacion.md).
- Controles de seguridad implementados: [seguridad-implementada.md](documentacion/seguridad-implementada.md).
- Rotación externa y purga de secretos históricos (`fce7974`, `e99c488`): [rotacion-y-purga-secretos.md](documentacion/rotacion-y-purga-secretos.md).
- Certificación de preparación para producción, matriz AC1–AC9 y compuertas previas a la activación: [certificacion-produccion.md](documentacion/certificacion-produccion.md).

El despliegue no carga datos de prueba (`setup_demo` exige `DEBUG=true` y `CHECKOUT_MODE=demo`). Wompi está integrado con checkout firmado y webhook verificado; habilitar `CHECKOUT_MODE=pending` y `ALLOW_WITHDRAWALS=true` exige completar primero las verificaciones en CI/staging, simulacro de respaldo/restauración y E2E en Wompi Sandbox descritas en el runbook operativo.

## Versionamiento automático

`VERSION` es la fuente de verdad. Los PR a `main`/`master` se integran con merge commit o rebase, sin squash. El bot incrementa por commit, sincroniza los archivos de versión y el changelog, y crea tags anotados:

| Declaración en commit | Incremento |
| --- | --- |
| `high [1.0.0]` | Mayor |
| `low [0.1.0]` | Menor |
| `parch [0.0.1]` o `patch [0.0.1]` | Parche |

Ejemplo: `feat(api): low [0.1.0] añadir búsquedas`. Los commits sin declaración no incrementan la versión. Ver [flujo, configuración y verificación](documentacion/versionamiento.md) y [instructivo de versionamiento](documentacion/instructivo-versionamiento.md).

## Desarrollo asistido con ECC

El repositorio incluye instrucciones específicas para trabajar con el plugin nativo de [Everything Claude Code](https://ecc.tools/) en Codex. Consulta la [instalación, actualización y uso de ECC](documentacion/ecc.md); las reglas del proyecto están en `AGENTS.md`.
