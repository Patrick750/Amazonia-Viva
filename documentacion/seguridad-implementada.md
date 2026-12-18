# Implementación del plan de seguridad

Versión de referencia: **5.28.1** (`TIME_ZONE = 'America/Bogota'`).

## Estado del plan

| Etapa | Resultado | Pendiente para operación real |
| --- | --- | --- |
| Contención | Compras y retiros bloqueados por defecto (`CHECKOUT_MODE=disabled`, `ALLOW_WITHDRAWALS=false`); secretos retirados de settings; `db.sqlite3`, scripts de prueba, `scratch/` y `reservar_hoy.py` excluidos en `.gitignore`/`.dockerignore` y eliminados del árbol de trabajo; despliegue sin demo. | Confirmar en el host antes del push que `git ls-files db.sqlite3 create_test_users.py create_test_products.py update_test_products.py enrich_extra_attributes.py temp_views_0891f6b.py scratch autenticacion/management/commands/reservar_hoy.py 'amazoniaviva/__pycache__/*.pyc'` esté vacío (`git rm --cached` si persiste algún registro en `.git/index`), y ejecutar en ventana de mantenimiento la rotación externa y purga del historial descritas en [rotacion-y-purga-secretos.md](rotacion-y-purga-secretos.md). |
| Permisos y Auth | Autenticación JWT por defecto, permisos de rol (`IsComprador`, `IsAgencia`, `IsProveedor`, `IsTurista`), verificación de correo electrónico en registro, recuperación de contraseña sin mocks, validación de cargas (magic bytes + Pillow, zip-bomb `.xlsx` y streaming ZIP acotado) y endpoints de feedback/reportes endurecidos. | Revisar cuentas y sesiones existentes después de rotar claves (`python manage.py invalidar_sesiones`). |
| Compras y Datos | Precios y tarifa ecológica calculados en servidor con `Decimal`; `Detalles_Venta` migrado a `ForeignKey`, índices y `CheckConstraint`; dirección de envío persistida en `Venta`; carrito conservado mientras `Pendiente` y limpiado únicamente tras confirmación `Pagado`/`Simulado`; ventana postventa de 5 días hábiles desde `entregado_en`. | Ejecutar sobre datos operativos reconciliados y validar flujo completo en staging. |
| Pagos (Wompi) | Checkout firmado, webhook autenticado, consulta privada a `/v1/transactions/{id}`, verificación de referencia/importe/COP, eventos idempotentes, reposición de `Productos.stock` y cupos en `VOIDED` y exclusión de sandbox en saldos. | Configurar claves reales de comercio y webhook; completar el checklist E2E en Wompi Sandbox antes de habilitar `CHECKOUT_MODE=pending`. |
| Retiros | Reserva de `Pendiente`/`Procesando`/`Pagado`; exclusión de `'Llegó'` (solo `'Entregado'`, `'Realizado'`, `'Completado'`); validación de método/monto/longitudes de destinatario; bloqueo transaccional del titular; referencia UUID; cambios auditados. | Reconciliar retiros antiguos y ventas con evidencia externa antes de activar `ALLOW_WITHDRAWALS=true`. |
| Publicación y CI/CD | CORS/CSRF localhost restringidos a `DEBUG=true`, `STORAGES`, HTTPS/cookies/HSTS, `nginx.conf` con CSP/cabeceras/dotfile block, contenedor frontend no-root con `npm ci`, `deploy.yml` solo desde `main` con acciones pineadas por SHA, backup `pg_dump` previo a migraciones y scheduler `expirar_pedidos`. | Ejecutar el simulacro de backup/restore y la verificación de proxy TLS en el VPS descritos en [despliegue-y-operacion.md](despliegue-y-operacion.md). |

El workflow `.github/workflows/deploy.yml` bloquea la construcción y publicación si fallan `versionamiento.py check`, `manage.py check`, `makemigrations --check --dry-run`, `manage.py test autenticacion`, `DEBUG=false manage.py check --deploy --tag security --fail-level WARNING` o `npm ci && npm run build`.

Las ventas heredadas sin evidencia de cobro reciben `estado_pago='Pendiente'`: un estado antiguo `Completado` no prueba cobro real ni genera saldo retirable. Los artículos cancelados, rechazados, devueltos o reembolsados no aportan saldo. Una pérdida de respaldo después de un retiro aparece como `saldo_por_recuperar` y requiere conciliación del operador.

## Configuración

Usar `.env.example` como referencia; generar una `SECRET_KEY` nueva y de alta entropía de al menos 50 caracteres. El despliegue usa `DEBUG=false`. Sin `SECRET_KEY` válida el servicio no inicia. Cloudinary recibe exclusivamente configuración de entorno.

- `CHECKOUT_MODE=disabled`: `POST /api/venta/procesar/` devuelve `503` sin modificar datos.
- `CHECKOUT_MODE=pending`: crea pedido pendiente y reserva stock/cupos durante 30 minutos. Con `PAYMENT_PROVIDER=wompi` entrega un enlace firmado al checkout; solo un webhook verificado confirma el cobro.
- `CHECKOUT_MODE=demo`: solo para base aislada de demostración; pedidos con pago `Simulado`, sin saldo liquidable.
- `ALLOW_WITHDRAWALS=false`: bloquea solicitudes nuevas. Habilitar solamente después de verificar saldo, retiros históricos y pruebas sandbox.
- `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS` y `CSRF_TRUSTED_ORIGINS`: dominios concretos separados por comas (los orígenes `localhost` por defecto solo se habilitan cuando `DEBUG=true`).
- `DATABASE_URL` / `POSTGRES_*`: PostgreSQL en red interna Docker (`@db:5432`). SQLite no sirve para verificar bloqueos concurrentes.
- `TRUSTED_PROXY_COUNT`: número de proxies de confianza delante del backend (por defecto `1`).

El proxy inverso debe sobrescribir `X-Forwarded-Proto` (`https`) y añadir la IP real del cliente a `X-Forwarded-For`, redirigir HTTP a HTTPS y aplicar límites de tasa por IP real. En Django, `CredentialsThrottle` (5/min en `VerificarEmail`, `Login` y `ConfirmarPasswordView`), `AuthEmailThrottle` (5/min en `ConfirmarVerificacionEmailView`, `ReenviarVerificacionEmailView`, `SolicitarRecuperacionPasswordView` y `ConfirmarRecuperacionPasswordView`), `RegistroThrottle` (10/min en `signup/*`), `TokenRefreshThrottle` (30/min en `/api/token/refresh/`) y `AdminLoginThrottle` (5/min en `POST /admin/login/`, sin bloquear `GET /admin/login/` del `HEALTHCHECK`) se comparten entre workers en PostgreSQL y extraen la IP del cliente contando `TRUSTED_PROXY_COUNT` saltos desde la derecha cuando `REMOTE_ADDR` pertenece a una red de proxy de confianza en `_TRUSTED_PROXY_NETWORKS` (loopback `127.0.0.0/8`, `::1/128`; privada RFC 1918/ULA `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `fc00::/7`; y link-local `169.254.0.0/16`, `fe80::/10`). Tokens de acceso: 15 minutos; refresh: 7 días, con rotación y lista de revocados.

Los comandos que crean datos de demostración (`setup_demo`, `seed_users`, `seed_products`, `enrich_data`, `seed_paquetes`, `seed_ventas`, `seed_compras_agencias`) exigen `DEBUG=true` y `CHECKOUT_MODE=demo`, y no se ejecutan durante el despliegue.

## Endpoints críticos

`POST /api/venta/procesar/` requiere turista o agencia. Las agencias compran productos del catálogo `agencias`; solo turistas reservan paquetes. Si el pedido incluye algún producto físico, el objeto `envio` (`nombre`, `telefono`, `direccion`, `apto` opcional, `ciudad`) es obligatorio y se persiste en `Venta`. Ejemplo:

```json
{
  "clave_operacion": "29f3c7cb-d074-4b78-8a42-25b276562a2c",
  "items": [{"tipo": "producto", "id": 1, "cantidad": 2}],
  "envio": {
    "nombre": "Nombre Receptor",
    "telefono": "3001234567",
    "direccion": "Calle 10 # 20-30",
    "apto": "Apto 201",
    "ciudad": "Leticia"
  },
  "novedades_turistas": []
}
```

Los IDs y cantidades deben ser enteros JSON; cantidad entre 1 y 1000, máximo 100 artículos. `tour` es alias de `paquete`; los paquetes flexibles requieren fecha ISO (`America/Bogota`) con siete días de antelación y los fijos su fecha programada. No se admiten artículos duplicados dentro del pedido. Precios y total del navegador se ignoran. Tarifa ecológica: 1% del subtotal de tours, redondeada a pesos con `ROUND_HALF_UP`.

Respuestas: `201` nueva operación; `200` reintento idempotente con mismo UUID y contenido; `400` datos inválidos o UUID reutilizado con otro contenido; `401` sin autenticación; `403` rol incorrecto; `503` suspendido. Con `CHECKOUT_MODE=pending`, los ítems del carrito **se conservan mientras la venta está `Pendiente`** (permitiendo reintento o cancelación explícita) y se descuentan únicamente cuando se confirma el estado `Pagado` o `Simulado`.

`POST /api/mis-productos/devolucion/` exige que el detalle pertenezca al comprador, esté en estado `'Entregado'` y la solicitud se realice dentro de los **5 días hábiles** posteriores a `Detalles_Venta.entregado_en` (Ley 1480 de 2011).

`POST /api/liquidacion/solicitar-retiro/` requiere agencia/proveedor y `ALLOW_WITHDRAWALS=true`:

```json
{
  "monto": "50000.00",
  "metodo": "nequi",
  "datos_bancarios": {"cuenta": "3001234567", "titular": "Nombre", "numero": "Documento"}
}
```

Métodos: `nequi`, `daviplata`, `transferencia_bancaria`. Transferencia requiere `banco` (<=100 chars) y `tipo_cuenta` `ahorros`/`corriente`; billeteras requieren celular numérico ASCII de 10 dígitos; `numero` (<=50 chars), `cuenta` (<=100 chars) y `titular` (<=150 chars) están acotados al esquema de base de datos. Se valida monto positivo con máximo dos decimales y saldo disponible. La comisión es 8% y solo se liquidan ventas `Pagado` con detalles en estado `Entregado`, `Realizado` o `Completado` (el estado de tránsito `'Llegó'` queda excluido del saldo retirable). `Pendiente`, `Procesando` y `Pagado` permanecen descontados; `Rechazado`/`Cancelado` liberan la reserva. PSE no se ofrece como método de retiro.

Cambios de retiro, con operador staff:

```bash
python manage.py cambiar_estado_retiro ID Procesando --actor ID_OPERADOR
python manage.py cambiar_estado_retiro ID Pagado --actor ID_OPERADOR
```

`Pendiente` permite `Procesando`, `Rechazado` o `Cancelado`; `Procesando` permite `Pagado` o `Rechazado`. `Pagado` es terminal.

`POST /api/token/refresh/` (con `TokenRefreshThrottle`) recibe `{ "refresh": "token" }` y devuelve `access` y `refresh` rotados. `POST /api/logout/` recibe `refresh_token` del usuario autenticado. Nunca registrar cuerpos de estos endpoints.

## Wompi

Configurar `PAYMENT_PROVIDER=wompi`, `CHECKOUT_MODE=pending` y variables `WOMPI_ENVIRONMENT` (`test`/`prod`), `WOMPI_PUBLIC_KEY`, `WOMPI_PRIVATE_KEY`, `WOMPI_INTEGRITY_SECRET`, `WOMPI_EVENTS_SECRET` y `WOMPI_REDIRECT_URL`. Las claves privadas y secretos solo se usan en el servidor; la URL de retorno debe usar HTTPS en producción.

Registrar en el dashboard del ambiente correspondiente la URL HTTPS `/api/pagos/wompi/webhook/`. El webhook no exige JWT: autentica el evento con el secreto de Wompi. Responde `200` cuando se procesa; firma/datos inválidos reciben `400` y la indisponibilidad del proveedor o configuración recibe `503` para permitir reintentos.

El servidor verifica el checksum y consulta `/v1/transactions/{id}` con llave privada. La referencia, moneda, importe y estado utilizados provienen de esa consulta, con URLs fijadas a dominios Wompi y sin seguir redirecciones.

`APPROVED` de producción convierte el pedido en `Pagado` y sus artículos en `Pendiente de Empaque` / `Confirmado`. En sandbox queda `Simulado`. `DECLINED`/`ERROR`/`VOIDED` de un pendiente libera inventario y cupos. `VOIDED` después de aprobación elimina el respaldo liquidable, **repone `Productos.stock` en productos físicos, elimina las reservas en `ReservaFecha`** y registra `'Reembolso'` en detalles de paquetes turísticos y `'Reembolsado'` en detalles de productos. Una aprobación tardía o de un pedido ya liberado queda en `Revision`, no vuelve a consumir inventario ni aporta saldo: el operador debe conciliar manualmente.

`GET /api/venta/{id}/estado/` solo devuelve pedidos del comprador. `POST /api/venta/{id}/cancelar/` cancela todo el pedido pendiente y libera reservas de forma idempotente.

## Pruebas y límites conocidos

La suite automatizada cubre `autenticacion/tests.py` (compras concurrentes, cupos, webhooks Wompi, zona horaria `America/Bogota`, liquidación, verificación de email/reset password, `expirar_pedidos`, `seed_categorias_productos`, feedback/cargas de imágenes/ZIP/Excel, ventana postventa de 5 días hábiles, throttles con proxy de confianza y `DeploySecuritySettingsTests` con `DEBUG=false`) más `tests/test_versionamiento.py` (22 pruebas).

Las validaciones obligatorias antes de publicar (`manage.py check`, `makemigrations --check --dry-run`, `DEBUG=false manage.py check --deploy --tag security --fail-level WARNING`, `manage.py test autenticacion --noinput` y `npm ci && npm run build`) se ejecutan automáticamente en `.github/workflows/deploy.yml` con PostgreSQL 16 y Node 24. La comprobación completa `check --deploy` sin `--tag security` puede emitir avisos informativos de `drf-spectacular` en vistas legacy sin afectar el control obligatorio `--tag security`.

## Despliegue, operación y recuperación

El procedimiento operativo paso a paso (proxy inverso TLS, red interna PostgreSQL, scheduler `expirar_pedidos` y heartbeat, `pg_dump`/simulacro de `pg_restore`, correo SMTP y configuración legal/cancelación, checklist obligatorio en Wompi Sandbox E2E y rollback) se encuentra en [despliegue-y-operacion.md](despliegue-y-operacion.md), y la matriz de trazabilidad AC1–AC9 junto con las 4 compuertas previas a la activación en [certificacion-produccion.md](certificacion-produccion.md).

## Historial y credenciales externas

La revisión del historial alcanzable encontró exposición acumulada de secretos y bytecode compilado entre `e99c488` y `250952e` (incluyendo `fce7974` y `amazoniaviva/__pycache__/settings.cpython-312.pyc`), además de `db.sqlite3` y scripts de prueba en la rama de trabajo. Los valores se retiraron de la configuración activa, pero siguen en el historial Git. Rotar externamente todas las credenciales es obligatorio antes de limpiar o abrir tráfico público.

El procedimiento detallado de rotación externa y purga segura con `git-filter-repo` (reservado para una ventana de mantenimiento coordinada, sin alterar `main` antes de completar las oleadas) está documentado en [rotacion-y-purga-secretos.md](rotacion-y-purga-secretos.md).

## CORS de producción

El frontend se publica en `https://amazoniaviva.adsoproject.dev` y consume el backend `https://apiamazoniaviva.workingdevs.tech`. La configuración CORS y CSRF del backend (`CORS_ALLOWED_ORIGINS`, `CORS_ALLOWED_ORIGIN_REGEXES`, `CORS_ALLOW_ALL_ORIGINS`, `CORS_ALLOW_CREDENTIALS`, `CSRF_TRUSTED_ORIGINS` y `ALLOWED_HOSTS`) se lee desde `.env` (normalizando barras `/` finales en los orígenes). Cuando `DEBUG=false`, los valores por defecto solo incluyen orígenes HTTPS de producción (sin `localhost`). Tras actualizar `.env` en el VPS, recrear el servicio con `docker compose up -d --no-build --force-recreate --no-deps backend` (un `restart` no recarga `env_file`).

Verificar preflight:

```bash
curl -i -X OPTIONS https://apiamazoniaviva.workingdevs.tech/api/login/ \
  -H 'Origin: https://amazoniaviva.adsoproject.dev' \
  -H 'Access-Control-Request-Method: POST' \
  -H 'Access-Control-Request-Headers: content-type,authorization'
```

La respuesta debe incluir `Access-Control-Allow-Origin: https://amazoniaviva.adsoproject.dev` y permitir los encabezados solicitados.
