# Informe Diagnóstico: Lógica de Negocio/Servidor y Datos/Migraciones

**Agente**: `explorer_backend_gen2_r3`
**Fecha de inicio**: 2026-11-20T20:40:52Z
**Alcance**: Inspección de solo lectura de `amazoniaviva/`, `autenticacion/`, migraciones, comandos de administración, scripts en raíz y configuración de servidor/PostgreSQL.

---

## Índice de Bloques
1. Configuración del Servidor, Entorno y PostgreSQL
2. Modelos de Datos (`autenticacion/models.py`)
3. Cadena de Migraciones (`autenticacion/migrations/*`)
4. Comandos de Administración y Scripts en Raíz
5. Lógica Crítica Transaccional: Pagos, Compras, Pedidos y Liquidaciones/Retiros
6. Vistas, Serializers, Permisos, Integraciones, Stubs y Archivos Residuales

---

*(Contenido poblado incrementalmente por bloque)*

---

## Bloque 1: Configuración del Servidor, Entorno y PostgreSQL

### Resumen de hallazgos del bloque
| Severidad | Hallazgo | Ubicación |
|---|---|---|
| **BLOQUEADOR CRÍTICO** | `Dockerfile` inicia Gunicorn con 1 único worker síncrono sin timeout ni `collectstatic`, y `STORAGES` no está configurado para Django 6.0.2 (`DEFAULT_FILE_STORAGE` / `STATICFILES_STORAGE` fueron eliminados en Django 5.1+) | `amazoniaviva/Dockerfile:17`, `amazoniaviva/settings.py:89,220` |
| **ALTO** | Base de datos sin pooling (`CONN_MAX_AGE` ausente), sin `CONN_HEALTH_CHECKS`, sin `connect_timeout`/`statement_timeout` y sin mecanismo de respaldo (`pg_dump`) definido | `amazoniaviva/settings.py:149-158`, `docker-compose.yml:48-63` |
| **ALTO** | `docker-compose.yml` expone el puerto `5433:5432` de PostgreSQL en `0.0.0.0` (todas las interfaces del VPS) | `docker-compose.yml:52-53` |
| **ALTO** | Sin rate limiting global en DRF (`DEFAULT_THROTTLE_CLASSES` ausente); `CredentialsThrottle` usa `REMOTE_ADDR` sin manejo de proxy inverso | `amazoniaviva/settings.py:160-167`, `autenticacion/throttles.py:33-35` |
| **MEDIO** | SMTP Gmail sin `EMAIL_TIMEOUT` (riesgo de bloqueo indefinido de worker) y configuración `CORS`/`CSRF` incluye `localhost` en defaults | `amazoniaviva/settings.py:25-32,106-115` |
| **MEDIO** | Documentación OpenAPI (`/api/schema/`, `/api/docs/`) pública sin autenticación ni restricción por entorno | `amazoniaviva/urls.py:24-25` |
| **BAJO** | Logging `autenticacion` en nivel `WARNING` sin formato estructurado ni trazabilidad de peticiones; discrepancia menor de versión Postgres (`15-alpine` vs `16-alpine` en CI) | `amazoniaviva/settings.py:227-249`, `docker-compose.yml:49`, `.github/workflows/deploy.yml:36` |

### Detalle técnico

1. **Django 6.0.2 vs `DEFAULT_FILE_STORAGE` y `STATICFILES_STORAGE` (`BLOQUEADOR CRÍTICO`)**
   - **Evidencia**: `requirements.txt:9` fija `Django==6.0.2`. En `amazoniaviva/settings.py:89` se define `DEFAULT_FILE_STORAGE = 'cloudinary_storage.storage.MediaCloudinaryStorage'` y en `amazoniaviva/settings.py:220` se define `STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'`, sin definir el diccionario `STORAGES`.
   - **Impacto**: Desde Django 5.1 se eliminó el soporte de `DEFAULT_FILE_STORAGE` y `STATICFILES_STORAGE` (reemplazados obligatoriamente por `STORAGES = {"default": ..., "staticfiles": ...}`). En Django 6.0.2, ambos settings son ignorados por `django.core.files.storage`, por lo que el almacenamiento por defecto recae silenciosamente en `FileSystemStorage` local dentro del contenedor efímero (en lugar de Cloudinary) y los estáticos no usan `CompressedManifestStaticFilesStorage` de WhiteNoise. Además, `amazoniaviva/Dockerfile` nunca ejecuta `python manage.py collectstatic --noinput` (y `docker-compose.yml:40-43` tiene comentados los volúmenes persistentes).

2. **Servidor WSGI Gunicorn subdimensionado y sin timeouts (`BLOQUEADOR CRÍTICO`)**
   - **Evidencia**: `amazoniaviva/Dockerfile:17`:
     `CMD ["gunicorn", "--bind", "0.0.0.0:8000", "amazoniaviva.wsgi:application"]`
   - **Impacto**: Al omitir `--workers`, `--worker-class`, `--threads` y `--timeout`, Gunicorn arranca con **1 solo worker síncrono** y timeout de 30s. Cualquier operación lenta (envío de correo SMTP, subida de archivo/imagen, descarga ZIP de evidencias o exportación Excel/PDF) bloquea completamente la atención de otros clientes concurrentes. Además `gevent==25.9.1` está instalado en `requirements.txt:16` pero no se utiliza. Tampoco existe `HEALTHCHECK` en el `Dockerfile` ni en `docker-compose.yml`.

3. **PostgreSQL sin pooling, timeouts ni estrategia de respaldo (`ALTO`)**
   - **Evidencia**: `amazoniaviva/settings.py:149-158` configura `DATABASES['default']` vía `dj_database_url.parse(config('DATABASE_URL'))` o diccionario manual sin `CONN_MAX_AGE`, `CONN_HEALTH_CHECKS` ni `OPTIONS` (`connect_timeout`, `statement_timeout`). En `docker-compose.yml:48-63` el servicio `db` (`postgres:15-alpine`) solo monta `postgres_data:/var/lib/postgresql/data`; no hay contenedor/cron de respaldo (`pg_dump`) ni verificación de restores. Asimismo, `backend` (`docker-compose.yml:24-46`) no declara `depends_on` con `condition: service_healthy` respecto a `db`.

4. **Puerto PostgreSQL expuesto en todas las interfaces (`ALTO`)**
   - **Evidencia**: `docker-compose.yml:52-53`:
     ```yaml
     ports:
       - "5433:5432"
     ```
   - **Impacto**: Sin prefijo `127.0.0.1:`, Docker publica el puerto `5433` en `0.0.0.0` (potencialmente accesible desde internet si el firewall del VPS no lo bloquea explícitamente).

5. **Throttling insuficiente y vulnerable tras proxy inverso (`ALTO`)**
   - **Evidencia**: `amazoniaviva/settings.py:160-167` no configura `DEFAULT_THROTTLE_CLASSES`, solo `DEFAULT_THROTTLE_RATES: {'credentials': '5/minute'}`. En `autenticacion/throttles.py:33-35`, `CredentialsThrottle.get_ident()` retorna `request.META.get('REMOTE_ADDR', '')` sin resolver `X-Forwarded-For` ni configurar proxies confiables.
   - **Impacto**: Detrás del reverse proxy externo (`proxy-network`), `REMOTE_ADDR` suele ser la IP interna del contenedor proxy, provocando que el contador de `ip:` sea compartido por todos los usuarios (DoS por bloqueo masivo al alcanzar 5 intentos/min).

6. **Correo SMTP sin timeout, defaults permisivos y Swagger público (`MEDIO`)**
   - **Evidencia**:
     - `amazoniaviva/settings.py:25-32`: SMTP Gmail sin `EMAIL_TIMEOUT`.
     - `amazoniaviva/settings.py:106-115`: `CORS_ALLOWED_ORIGINS` y `CSRF_TRUSTED_ORIGINS` incluyen múltiples orígenes `http://localhost*` / `http://127.0.0.1*` en los defaults.
     - `amazoniaviva/urls.py:24-25`: `api/schema/` y `api/docs/` sin restricciones de acceso ni condición de `DEBUG`.
     - `amazoniaviva/settings.py:43-55`: En producción depende estrictamente de variables de entorno (`CHECKOUT_MODE` solo admite `disabled|pending|demo` — **no existe modo `prod`/`live` explícito en `CHECKOUT_MODE`**, detalle que se profundiza en el Bloque 5).

---

## Bloque 2: Modelos de Datos (`autenticacion/models.py`)

### Resumen de hallazgos del bloque
| Severidad | Hallazgo | Ubicación |
|---|---|---|
| **BLOQUEADOR CRÍTICO** | `Detalles_Venta.producto` y `Detalles_Venta.paquete` son `IntegerField` planos sin `ForeignKey` ni índices; rompe integridad referencial y degrada consultas de ventas/saldos | `autenticacion/models.py:454-455` |
| **BLOQUEADOR CRÍTICO** | Ausencia de `CheckConstraint` en `Productos.stock >= 0`, cantidades (`> 0`) y montos monetarios (`>= 0` / `> 0`) | `autenticacion/models.py:251,383-384,407-408,429,456-457,507` |
| **ALTO** | Contradicción de `on_delete`: `Venta.usuario` y `SolicitudRetiro.usuario` usan `CASCADE`, pero `EventoPago.venta` y `CambioEstadoRetiro.solicitud` usan `PROTECT` (borrado de usuario provoca `ProtectedError` o destrucción contable) | `autenticacion/models.py:430,506,530,538` |
| **ALTO** | Ausencia generalizada de índices en columnas de filtrado crítico (`Detalles_Venta.producto/paquete/estado`, `ReservaFecha(paquete, fecha)`, `Venta(estado_pago, vence_en)`, `SolicitudRetiro(usuario, estado)`) | `autenticacion/models.py:416-521` |
| **ALTO** | Faltan restricciones de unicidad en `Favoritos` (duplicados posibles) y `ExperienciaCalificacion.detalle_venta` (permite múltiples calificaciones por compra) | `autenticacion/models.py:411-415,495-503` |
| **MEDIO** | `Usuario.group` duplica la relación `AbstractUser.groups`; `Agencia.logitud` y `Proveedor.logitid` tienen errores tipográficos en columnas de BD | `autenticacion/models.py:11-15,29,50` |
| **MEDIO** | `PaqueteTuristico.save()` compara `fecha_realizacion < timezone.now().date()` en UTC en lugar de `RECORRIDOS_ZONA_HORARIA` (`America/Bogota`) | `autenticacion/models.py:350-357` |
| **BAJO** | `Items` carece de `CheckConstraint` XOR entre `producto` y `paquetes`; `Turista.numero_identidad` y `Agencia.nit`/`rnt` carecen de unicidad/validadores | `autenticacion/models.py:35-37,63,403-409` |

### Detalle técnico

1. **Integridad referencial rota en `Detalles_Venta` (`BLOQUEADOR CRÍTICO`)**
   - **Evidencia**: `autenticacion/models.py:454-455`:
     ```python
     producto = models.IntegerField(null=False, blank=False)
     paquete = models.IntegerField(null=False, blank=False)
     ```
   - **Impacto**: No existen llaves foráneas hacia `Productos` ni `PaqueteTuristico`. Además de impedir `select_related`, la base de datos no impide registros huérfanos ni tiene índices B-Tree automáticos en `producto` o `paquete`. Como `PaqueteTuristico.agencia` y `Productos.proveedor` usan `on_delete=models.CASCADE` (`models.py:276,387`), borrar un producto/paquete deja `Detalles_Venta` apuntando a IDs inexistentes.

2. **Sin invariantes de dominio a nivel de PostgreSQL (`BLOQUEADOR CRÍTICO`)**
   - **Evidencia**: `Productos.stock` (`models.py:383`) es `IntegerField` (permite enteros negativos). `Items.cantidad` (`407`), `ReservaFecha.cantidad` (`477`) y `Detalles_Venta.cantidad` (`456`) carecen de `CheckConstraint` `cantidad > 0`. Todos los `DecimalField` monetarios (`PaqueteTuristico.precio:251`, `Productos.precio:384`, `Items.precio:408`, `Venta.total:429`, `Detalles_Venta.precio_unitario:457`, `SolicitudRetiro.monto:507`) carecen de `CheckConstraint` `>= 0` o `> 0` y de `MinValueValidator`.
   - **Nota positiva**: Todos los campos monetarios usan `DecimalField` (no `FloatField`), con `max_digits=12, decimal_places=2` salvo `PaqueteTuristico.precio` (`max_digits=10, decimal_places=2`).

3. **Políticas `on_delete` peligrosas en tablas financieras (`ALTO`)**
   - **Evidencia**: `Venta.usuario` (`models.py:430`) y `SolicitudRetiro.usuario` (`models.py:506`) usan `on_delete=models.CASCADE`, mientras `EventoPago.venta` (`538`) y `CambioEstadoRetiro.solicitud` (`530`) usan `on_delete=models.PROTECT`.
   - **Impacto**: Intentar eliminar un usuario con historial de pagos o retiros falla con `ProtectedError`; si no existen eventos/cambios asociados, el `CASCADE` borra registros financieros/fiscales irreversibles. Lo mismo aplica a `PaqueteTuristico.agencia` (`276`) y `Productos.proveedor` (`387`).

4. **Falta de índices y restricciones de unicidad (`ALTO`)**
   - **Evidencia**: Ninguno de los modelos principales define `Meta.indexes` ni `db_index=True`. Especialmente crítico en:
     - `Detalles_Venta(producto)`, `Detalles_Venta(paquete)`, `Detalles_Venta(estado)`
     - `ReservaFecha(paquete, fecha)`
     - `Venta(estado_pago, vence_en)` y `Venta(usuario, fecha)`
     - `SolicitudRetiro(usuario, estado)`
     - `Favoritos` (`models.py:411-415`): sin `UniqueConstraint(fields=['usuario', 'producto'])` ni `UniqueConstraint(fields=['usuario', 'paquetes'])`.
     - `ExperienciaCalificacion` (`models.py:495-503`): `ForeignKey` a `Detalles_Venta` sin `UniqueConstraint`, permitiendo múltiples calificaciones para un mismo ítem comprado.

5. **Desfase horario en `PaqueteTuristico.save()` y anomalías de esquema (`MEDIO`)**
   - **Evidencia**: `autenticacion/models.py:356`: `if self.fecha_realizacion < timezone.now().date(): self.activo = False`. Con `TIME_ZONE = 'UTC'` (`settings.py:202`), desde las 19:00 hora Colombia (`America/Bogota`, UTC-5) `timezone.now().date()` ya corresponde al día siguiente, desactivando paquetes vigentes del día en curso si se guarda el modelo.
   - `autenticacion/models.py:11-15`: `Usuario.group` crea una M2M paralela a `AbstractUser.groups`.
   - `autenticacion/models.py:29,50`: Columnas `Agencia.logitud` y `Proveedor.logitid`.

---

## Bloque 3: Cadena de Migraciones (`autenticacion/migrations/*`)

### Resumen de hallazgos del bloque
| Severidad | Hallazgo | Ubicación |
|---|---|---|
| **OK** | Cadena de migraciones coherente y lineal tras el merge `0009` (`0001`..`0019` sin nodos huérfanos ni conflictos de dependencias) | `autenticacion/migrations/0001..0019` |
| **MEDIO** | `0016` mezcla `AddField` (bloqueo `ACCESS EXCLUSIVE`) con `RunPython` en una misma transacción atómica, y depende de que `seed_actividades` haya corrido antes para actualizar `Rafting / Canotaje`, `Rappel en cascadas` y `Espeleología` | `autenticacion/migrations/0016_mej003_estandar_paquetes.py:33-113` |
| **MEDIO** | `0010` y `0011` eliminaron/recrearon `numero_telefonico` sin migración de datos entre tablas; `deploy.yml` ejecuta `migrate` en caliente antes de reemplazar el contenedor `backend` | `autenticacion/migrations/0010*.py`, `0011*.py`, `.github/workflows/deploy.yml:164-168` |
| **BAJO** | `0015` usa patrón correcto nullable -> backfill -> unique para `referencia_pago`, aunque el backfill actualiza fila por fila (N consultas) | `autenticacion/migrations/0015_venta_ambiente_pago_venta_referencia_pago_and_more.py:8-36` |

### Detalle técnico

1. **Coherencia del grafo de migraciones (`OK`)**
   - Las 20 migraciones (`0001_initial` hasta `0019_ubicacion_compartida`) forman un grafo válido: las dos ramas paralelas `0006_items_fecha_reserva_and_more -> 0007 -> 0008` y `0006_turista_foto_portada` convergen en `0009_merge_0006_turista_foto_portada_0008_items_cantidad`, y desde `0009` hasta `0019` la secuencia es estrictamente lineal.

2. **Migración de datos `0016` y secuencia de despliegue (`MEDIO`)**
   - **Evidencia**: `autenticacion/migrations/0016_mej003_estandar_paquetes.py:46-79,85-112`.
   - En BD nueva, `migrate` corre antes que `seed_actividades`, por lo que `Actividad.objects.filter(nombre=nombre).update(...)` (línea 47) no encuentra esas 3 actividades (mientras sí crea `Parapente`, `Cabalgata` y `Torrentismo / Canyoning` en líneas 68-78).
   - Además, combinar `AddField` sobre `paqueteturistico` y `actividad` con `RunPython` dentro de la misma migración atómica prolonga el `ACCESS EXCLUSIVE LOCK` durante el tiempo de ejecución Python. En `0015` ocurre algo similar pero en tabla `venta` con actualización N+1 fila por fila (`lines 10-11`).
   - En `.github/workflows/deploy.yml:164-168`, `migrate --noinput` y `seed_estandar_paquetes` corren mientras el contenedor `backend` anterior sigue atendiendo tráfico (sin modo mantenimiento ni verificación de compatibilidad backward/forward de esquema).

---

## Bloque 4: Comandos de Administración y Scripts en Raíz

### Resumen de hallazgos del bloque
| Severidad | Hallazgo | Ubicación |
|---|---|---|
| **ALTO** | Scripts sueltos en raíz sin guarda de entorno ni producción, con contraseñas hardcodeadas (`pac131pap`) y empaquetados en el contenedor Docker (`COPY . .`) | `create_test_users.py:41-92`, `create_test_products.py:11-26`, `update_test_products.py`, `enrich_extra_attributes.py`, `amazoniaviva/Dockerfile:14` |
| **ALTO** | `expirar_pedidos` requiere ejecutarse cada minuto para liberar inventario/cupos vencidos, pero no hay ningún cron/scheduler/worker configurado en `docker-compose.yml` ni en el despliegue | `autenticacion/management/commands/expirar_pedidos.py:7-13`, `docker-compose.yml` |
| **ALTO** | `seed_categorias_productos` ejecuta `Categorias.objects.filter(id__gt=16).delete()` (riesgo de borrado en cascada de `Productos` si existen categorías >16); `deploy.yml` solo ejecuta `seed_estandar_paquetes` y omite `seed_groups`, `seed_actividades` y categorías | `autenticacion/management/commands/seed_categorias_productos.py:28`, `.github/workflows/deploy.yml:165` |
| **MEDIO** | `reservar_hoy` carece de guarda `DEBUG`/`CHECKOUT_MODE`, contiene correos personales por defecto y crea ventas `Completado` con `estado_pago='Simulado'` | `autenticacion/management/commands/reservar_hoy.py:12-14,83-94` |
| **MEDIO** | Comandos `seed_paquetes`, `seed_ventas` y `seed_compras_agencias` no son idempotentes (crean registros duplicados en cada ejecución), aunque están protegidos por guarda `DEBUG and CHECKOUT_MODE == 'demo'` | `autenticacion/management/commands/seed_paquetes.py:151`, `seed_ventas.py:17`, `seed_compras_agencias.py:16` |
| **OK** | `seed_groups`, `seed_actividades`, `seed_categorias_paquetes`, `seed_dificultades_actividades`, `seed_estandar_paquetes`, `auditar_operaciones`, `invalidar_sesiones` son idempotentes | `autenticacion/management/commands/` |

### Detalle técnico

1. **Scripts sueltos de prueba en la raíz (`ALTO`)**
   - **Evidencia**: `create_test_users.py:41-92` crea/sobrescribe 20 agencias y 50 turistas con password `"pac131pap"`, incluso actualizando contraseñas de usuarios existentes con esos correos (`lines 59-61, 89-91`), sin verificar `DEBUG` ni `CHECKOUT_MODE`. Igual ocurre en `create_test_products.py:25`, `enrich_extra_attributes.py` y `update_test_products.py`. Al ejecutar `COPY . .` en `amazoniaviva/Dockerfile:14`, todos estos scripts quedan dentro de la imagen de producción.

2. **Ausencia de scheduler para `expirar_pedidos` (`ALTO`)**
   - **Evidencia**: `autenticacion/management/commands/expirar_pedidos.py:8`: *"Libera inventario y cupos de pedidos pendientes vencidos; ejecutar cada minuto."* Ni `docker-compose.yml` ni `.github/workflows/deploy.yml` definen un worker/cron/timer para invocarlo periódicamente.

3. **Despliegue de catálogos incompleto y comando destructivo (`ALTO`)**
   - **Evidencia**: `.github/workflows/deploy.yml:165` únicamente ejecuta `seed_estandar_paquetes`, omitiendo `seed_groups`, `seed_actividades`, `seed_categorias_paquetes` y `seed_categorias_productos` en entornos nuevos.
   - `autenticacion/management/commands/seed_categorias_productos.py:28` ejecuta `Categorias.objects.filter(id__gt=16).delete()`, que ante `Productos.categorias` con `on_delete=CASCADE` (`models.py:386`) borraría productos asociados a categorías posteriores al ID 16. Además contiene categorías redundantes (ej. `2` y `10`, `3` y `11`, `1` y `16`).
   - En contraste, los comandos demo (`setup_demo`, `seed_users`, `seed_products`, `seed_paquetes`, `seed_ventas`, `seed_compras_agencias`, `enrich_data`) sí bloquean ejecución si `not settings.DEBUG or settings.CHECKOUT_MODE != 'demo'`, cumpliendo parcialmente con `AGENTS.md §3`, aunque no así `reservar_hoy.py` (`lines 12-14, 83-94`) ni los scripts sueltos en raíz.

---

## Bloque 5: Lógica Crítica Transaccional: Pagos, Compras, Pedidos y Liquidaciones/Retiros

### Resumen de hallazgos del bloque
| Severidad | Hallazgo | Ubicación |
|---|---|---|
| **BLOQUEADOR CRÍTICO** | `wompi.py` al procesar `VOIDED` sobre una venta ya pagada (`Pagado`/`Simulado`) marca los ítems como `Reembolsado` y borra `ReservaFecha`, pero **NO devuelve el `stock` a `Productos`** | `autenticacion/wompi.py:164-169` |
| **BLOQUEADOR CRÍTICO** | `compras.py` y `operaciones_pedidos.py` usan `timezone.localdate()` bajo `TIME_ZONE='UTC'`; después de las 19:00 hora Colombia (`America/Bogota`) rechaza reservas válidas del día / desplaza el umbral de 7 días | `autenticacion/compras.py:26,30`, `autenticacion/operaciones_pedidos.py:57`, `amazoniaviva/settings.py:202` |
| **ALTO** | Sin cron para `expirar_pedidos`, los pedidos `Pendiente` abandonados mantienen retenido el `stock` y los cupos (`ReservaFecha`) indefinidamente tras `vence_en` (30 min); ni `ProcesarPagoView` ni `EstadoPedidoView` liberan vencidos | `autenticacion/compras.py:98`, `autenticacion/vistas_pagos.py:30-35` |
| **ALTO** | En `vistas_liquidacion.py`, el estado `'Llegó'` ya libera saldo como disponible antes de `'Entregado'`; además `MovimientosView` no valida `page`/`page_size` (HTTP 500 por índice negativo o división por cero) y `_exportar_pdf` no escapa XML (`nombre_empresa`) | `autenticacion/vistas_liquidacion.py:77,346-347,389,484-485` |
| **ALTO** | `operaciones_pedidos.py` permite al comprador pasar de `'Entregado'` a `'Devuelto'` unilateralmente sin ventana temporal ni aprobación, reduciendo el saldo del proveedor indefinidamente | `autenticacion/operaciones_pedidos.py:24-30` |
| **MEDIO** | `WompiWebhookView` carece de registro de auditoría/logging en rechazos (400/503); `validar_evento` no valida límite inferior de `timestamp`; `liberar_pedido` falla con `DoesNotExist` si un producto/paquete fue eliminado | `autenticacion/vistas_pagos.py:16-23`, `autenticacion/wompi.py:60`, `autenticacion/compras.py:121-126` |
| **MEDIO** | Inconsistencias en `vistas_liquidacion.py`: anuncia `'pse'` en `metodos_retiro` pero `SolicitudRetiroSerializer` lo rechaza; usa `nombre_proveedor` inexistente en lugar de `nombre_empresa`; `_calcular_saldos` retorna `float` si está vacío y `Decimal` si tiene ventas | `autenticacion/vistas_liquidacion.py:70-72,109-113,136,268,389` |
| **OK** | Idempotencia de checkout (`clave_operacion` + `huella_operacion` + `select_for_update`), verificación criptográfica de webhook + consulta a API privada Wompi + `EventoPago(checksum)` único y serialización de saldos con bloqueo por usuario (`CambioEstadoRetiro`) | `autenticacion/compras.py:59-66`, `autenticacion/wompi.py:54-141`, `autenticacion/retiros.py:6-21` |

### Detalle técnico

1. **Anulación Wompi (`VOIDED`) no restaura inventario de productos (`BLOQUEADOR CRÍTICO`)**
   - **Evidencia**: `autenticacion/wompi.py:164-169`:
     ```python
     elif estado == 'VOIDED' and venta.estado_pago in {'Pagado', 'Simulado'}:
         venta.estado_pago = 'Reembolsado'
         venta.estado = 'Cancelado'
         venta.detalles_venta.update(estado='Reembolsado')
         venta.reservas_fecha_venta.all().delete()
         resultado = 'Anulado'
     ```
   - **Impacto**: A diferencia de `liberar_pedido()` (`compras.py:120-124`), cuando se anula (`VOIDED`) una venta previamente `Pagado`/`Simulado`, solo se eliminan `ReservaFecha` pero no se incrementa `Productos.stock`, causando pérdida permanente de inventario vendible. Además marca `Detalles_Venta.estado = 'Reembolsado'` incluso para paquetes (cuyo choice en modelo es `'Reembolso'`).

2. **Desfase de fechas por `timezone.localdate()` en UTC (`BLOQUEADOR CRÍTICO`)**
   - **Evidencia**: `amazoniaviva/settings.py:202` define `TIME_ZONE = 'UTC'`. Tanto `autenticacion/compras.py:26,30` como `autenticacion/operaciones_pedidos.py:57` usan `timezone.localdate()` en lugar de `ZoneInfo(settings.RECORRIDOS_ZONA_HORARIA)` (`America/Bogota`).
   - **Impacto**: Desde las 19:00 hasta las 23:59 hora Colombia, `timezone.localdate()` devuelve el día siguiente, bloqueando cancelaciones válidas el mismo día del tour o desplazando la regla de 7 días de antelación en paquetes flexibles.

3. **Retención indefinida de inventario por pedidos `Pendiente` expirados (`ALTO`)**
   - **Evidencia**: `autenticacion/compras.py:98,104-108` descuenta `Productos.stock` y crea `ReservaFecha` al momento de crear la `Venta` en estado `Pendiente` con `vence_en = now + 30min`.
   - **Impacto**: Dado que no hay scheduler ejecutando `expirar_pedidos` (Bloque 4) y `EstadoPedidoView` (`vistas_pagos.py:30-35`) solo devuelve `checkout_url: None` sin liberar el pedido vencido, cualquier usuario que abandone la pasarela Wompi deja bloqueado el stock y cupos indefinidamente.

4. **Liquidaciones y retiros (`ALTO` / `MEDIO`)**
   - **Evidencia**:
     - `autenticacion/vistas_liquidacion.py:77`: `estados_disponibles = ["Entregado", "Llegó", "Realizado", "Completado"]`. Incluir `"Llegó"` habilita el retiro antes de que el cliente reciba el producto (`"Entregado"`). Además, la transición de tours a `'Realizado'` depende de que alguien consulte vistas de reservas/experiencias (no se ejecuta en `_calcular_saldos` ni en un cron).
     - `autenticacion/vistas_liquidacion.py:346-347`: `page = int(request.query_params.get("page", 1))` y `page_size = int(...)` sin validación -> `page=0` o no numérico lanza `ValueError` o `AssertionError` (slice negativo) -> HTTP 500; `page_size=0` lanza `ZeroDivisionError`.
     - `autenticacion/vistas_liquidacion.py:389`: `getattr(empresa, 'nombre_proveedor', 'Proveedor Sin Nombre')` consulta un atributo inexistente (`Proveedor.nombre_empresa` en `models.py:46`).
     - `autenticacion/vistas_liquidacion.py:485`: `Paragraph(f"<b>Empresa:</b> {nombre_empresa}", ...)` sin escape XML (`xml.sax.saxutils.escape`), causando error 500 en ReportLab si el nombre contiene `&` o `<`.
     - `autenticacion/vistas_liquidacion.py:136` vs `268`: `metodos_retiro` lista `'pse'`, pero `SolicitudRetiroSerializer` lo rechaza.

5. **Devolución unilateral y manejo de webhook (`ALTO` / `MEDIO`)**
   - **Evidencia**: `autenticacion/operaciones_pedidos.py:24-30` permite que el comprador pase un producto de `'Entregado'` a `'Devuelto'` sin límite de días ni flujo de aprobación/evidencia.
   - `autenticacion/vistas_pagos.py:16-23`: `WompiWebhookView` es `AllowAny`, valida correctamente checksum y consulta Wompi API (`wompi.py:54-118`), pero no registra logs ante rechazos (`ValidationError`/`WompiUnavailable`), dificultando diagnosticar incidencias reales con Wompi en producción.
   - `autenticacion/compras.py:122,126`: `liberar_pedido` usa `.get(pk=...)`, que lanzaría `DoesNotExist` si un ítem fue borrado manualmente o en cascada.

---

## Bloque 6: Vistas, Serializers, Permisos, Integraciones, Stubs y Archivos Residuales

### Resumen de hallazgos del bloque
| Severidad | Hallazgo | Ubicación |
|---|---|---|
| **BLOQUEADOR CRÍTICO** | `VerificarCredenciales` es un stub/mock con `time.sleep(2)` y JSON ficticio (`datos_gobierno.json`); el catálogo marca `proveedor_validado=True` solo si `nit/rut/rnt` no es `NULL` | `autenticacion/views.py:645,798,1516-1568`, `autenticacion/fixtures/datos_gobierno.json`, `autenticacion/serializers.py:457-458,512-513` |
| **BLOQUEADOR CRÍTICO** | `ExportarDespachoProveedorAPIView` falla con `FieldError` (HTTP 500) por usar `producto__proveedor_id` y `select_related('producto')` sobre un `IntegerField` | `autenticacion/vistas_reportes.py:134,146,151` |
| **ALTO** | Sin flujo de verificación de correo por token en registro ni recuperación de contraseña (`send_mail` y `ratelimit` importados pero nunca usados) | `autenticacion/views.py:32,37,44-84` |
| **ALTO** | Subida de archivos sin validación de formato/tamaño en `ProductoSerializer` (`FileField`) y `SubirEvidenciaView`; `DescargarEvidenciasZipView` descarga síncronamente en RAM dentro del worker WSGI | `autenticacion/serializers_productos.py:20-24`, `autenticacion/vistas_experiencias.py:115-139,281-348` |
| **ALTO** | `CargaMasivaProductosAPIView` y `CargaMasivaPaquetesAPIView` sin límites de tamaño/filas ni `read_only=True` en `openpyxl`; permiten productos con `precio=0` / nombre vacío y paquetes que omiten validaciones MEJ-003 | `autenticacion/views_productos.py:155-287`, `autenticacion/views.py:390-583` |
| **ALTO** | `DetalleFeedbackView.post` permite calificar pedidos impagos/cancelados y `update_or_create` es vulnerable a `MultipleObjectsReturned`; `DashboardKPIsView` cuenta ventas `Pendiente`/`Fallido` como ingresos y carece de validación de query params (HTTP 500) | `autenticacion/vistas_experiencias.py:159-184`, `autenticacion/views.py:1024-1225` |
| **MEDIO** | `FavoritoView.post` no valida existencia ni exclusividad (500 por `IntegrityError`); `CatalogoTours` ejecuta `UPDATE` con `tz.now().date()` (UTC) en cada `GET` y no acota `page_size`; `CatalogoProductos` carece de paginación | `autenticacion/views.py:598-629,771-847,870-895` |
| **MEDIO** | `ExportarManifiestoBase._export_pdf` no escapa XML en `Paragraph` (crash 500 con `&`/`<`) ni filtra `estado_pago='Pagado'`; `GestionLogisticaAgenciaAPIView` usa `date.today()` (UTC) | `autenticacion/vistas_reportes.py:42,47,415,425,430`, `autenticacion/views.py:1811` |
| **BAJO** | Archivos residuales y código muerto (`temp_views_0891f6b.py`, `db.sqlite3`, `scratch/`, `autenticacion/forms.py` roto, constantes sin uso en `GestionLogisticaProveedorAPIView`) | `temp_views_0891f6b.py`, `autenticacion/forms.py:4-8`, `autenticacion/views.py:2024-2033` |

### Detalle técnico

1. **Validación legal simulada / Stub en producción (`BLOQUEADOR CRÍTICO`)**
   - **Evidencia**: `autenticacion/views.py:1516-1568` (`VerificarCredenciales`) ejecuta `time.sleep(2)` y valida contra `autenticacion/fixtures/datos_gobierno.json` (`NIT`, `RNT`, `RUT` ficticios). Adicionalmente, `CatalogoTours` (`views.py:645`), `CatalogoProductos` (`views.py:798`) y `SerializerCatalogoTour.get_proveedor_validado` (`serializers.py:457-458`) devuelven `proveedor_validado = True` simplemente si `nit`, `rut` o `rnt` no es `NULL`, sin validar formato ni verificación real.

2. **Fallo garantizado (HTTP 500) en exportación de despachos (`BLOQUEADOR CRÍTICO`)**
   - **Evidencia**: `autenticacion/vistas_reportes.py:134,146,151`:
     - Línea 134: `Detalles_Venta.objects.filter(id__in=detalles_ids, producto__proveedor_id=request.user.pk).select_related('venta', 'venta__usuario', 'producto')`
     - Líneas 146 y 151: `.select_related('venta', 'venta__usuario', 'producto')`
   - **Impacto**: Como `Detalles_Venta.producto` es un `IntegerField` (`models.py:454`) y no un `ForeignKey`, Django lanza `FieldError` (HTTP 500) cada vez que un proveedor exporta su reporte de despacho. Además `ExportarManifiestoBase._export_pdf` (`lines 415,425,430`) pasa valores sin `xml.sax.saxutils.escape` a `Paragraph`, provocando error 500 con caracteres `&` o `<`.

3. **Autenticación, permisos e IDOR (`ALTO` / `OK`)**
   - **Positivo**: En los endpoints revisados (`UpdatePack`, `DeletePack`, `ProductoDetalleAPIView`, `CarritoView`, `FavoritoView`, `PerfilView`, `EstadoPedidoView`, `CancelarPedidoPendienteView`, `GestionAnular*`, `Recorridos*`, `SubirEvidenciaView`, `DetalleFeedbackView`, `DescargarEvidenciasZipView`), las comprobaciones de propiedad por `request.user.pk` y permisos de rol (`autenticacion/permissions.py`) están implementadas de forma consistente.
   - **Brecha funcional de seguridad (`ALTO`)**: No existe verificación de correo electrónico ni recuperación de contraseña (`send_mail` importado en `views.py:32` sin uso). `django-ratelimit` (`views.py:37`) tampoco está aplicado en registro ni otros endpoints públicos.

4. **Subida de archivos, ZIP en memoria y cargas masivas (`ALTO`)**
   - **Evidencia**:
     - `autenticacion/serializers_productos.py:20-24`: `archivos_subidos` usa `serializers.FileField()` sin validar MIME ni tamaño (a diferencia de `PerfilFotoView`, que sí valida `IMAGEN_PERFIL_FORMATOS` y `20 MB` en `views.py:1488-1491`).
     - `autenticacion/vistas_experiencias.py:123-135` (`SubirEvidenciaView`): tampoco valida MIME, tamaño ni cantidad de archivos.
     - `autenticacion/vistas_experiencias.py:298-348` (`DescargarEvidenciasZipView`): descarga imágenes en `io.BytesIO()` con `timeout=30` por imagen dentro del worker WSGI síncrono.
     - `autenticacion/views_productos.py:155-287` y `autenticacion/views.py:390-583`: `openpyxl.load_workbook(archivo, data_only=True)` sin `read_only=True` ni límite de tamaño/filas; `CargaMasivaProductosAPIView` convierte precios/stock inválidos a `0` y crea productos con nombre/SKU vacíos; `CargaMasivaPaquetesAPIView` omite las validaciones de `SerializersCreateNewPack` (estándar MEJ-003) y `PaqueteTuristico.save()`.

5. **Inconsistencias de KPIs, catálogo y calificaciones (`ALTO` / `MEDIO`)**
   - **Evidencia**:
     - `autenticacion/vistas_experiencias.py:159-184`: `DetalleFeedbackView.post` no exige que `venta.estado_pago` sea `'Pagado'`/`'Simulado'` ni que la experiencia haya sido realizada/entregada.
     - `autenticacion/views.py:1026-1033,1058,1203`: `DashboardKPIsView` convierte `months`/`month`/`year` sin manejo de `ValueError` ni límites, e incluye ventas `'Pendiente'`/`'Fallido'`/`'Simulado'` en los ingresos totales.
     - `autenticacion/views.py:598-602,625,771-847`: `CatalogoTours` realiza `UPDATE` en `GET` usando `tz.now().date()` (UTC) y acepta cualquier `page_size`; `CatalogoProductos` devuelve todo sin paginación; `FavoritoView.post` (`views.py:870-895`) no valida existencia de IDs ni exclusividad.

6. **Archivos residuales y código muerto (`BAJO`)**
   - **Evidencia**: `temp_views_0891f6b.py` (176 KB UTF-16LE), `db.sqlite3`, `scratch/` en la raíz (excluidos de Docker por `.dockerignore:9-12`, pero presentes en el repo); `autenticacion/forms.py` con sintaxis inválida de `ModelForm`; variables sin uso en `GestionLogisticaProveedorAPIView` (`views.py:2024-2033`).

---

## Consolidado por Área y Dictamen Preliminar

### Área 1: Lógica de Negocio y Servidor — **NO LISTO PARA PRODUCCIÓN**
- **Bloqueadores Críticos (6)**:
  1. `amazoniaviva/Dockerfile:17` arranca Gunicorn con 1 único worker síncrono sin timeout ni `collectstatic`, y `amazoniaviva/settings.py:89,220` usa `DEFAULT_FILE_STORAGE`/`STATICFILES_STORAGE` (eliminados en Django 5.1+, ignorados en Django 6.0.2) en lugar de `STORAGES`.
  2. `autenticacion/wompi.py:164-169` no restaura `Productos.stock` cuando llega un evento `VOIDED` sobre una venta `Pagado`/`Simulado`.
  3. `autenticacion/compras.py:26,30` y `autenticacion/operaciones_pedidos.py:57` (así como `PaqueteTuristico.save` en `models.py:356` y `CatalogoTours` en `views.py:601`) usan fecha UTC (`TIME_ZONE='UTC'`) en lugar de `America/Bogota`, rompiendo reglas de reserva/cancelación desde las 19:00 COT.
  4. `autenticacion/views.py:1516-1568` (`VerificarCredenciales`) y `autenticacion/fixtures/datos_gobierno.json` mantienen un mock/stub estatal con `time.sleep(2)`; el catálogo marca `proveedor_validado=True` sin verificación real (`views.py:645,798`).
  5. `autenticacion/vistas_reportes.py:134,146,151` lanza `FieldError` (HTTP 500) en cada exportación de despacho de proveedor por hacer lookup/select_related sobre `Detalles_Venta.producto` (`IntegerField`).
  6. Ausencia de scheduler/cron para `expirar_pedidos.py`, bloqueando indefinidamente stock y cupos de pedidos `Pendiente` abandonados (`compras.py:98`).

### Área 2: Datos y Migraciones — **NO LISTO PARA PRODUCCIÓN**
- **Bloqueadores Críticos (2)**:
  1. `autenticacion/models.py:454-455`: `Detalles_Venta.producto` y `Detalles_Venta.paquete` son `IntegerField` planos sin `ForeignKey` ni índices.
  2. `autenticacion/models.py:251,383-384,407-408,429,456-457,507`: Ausencia de `CheckConstraint` en PostgreSQL para impedir `stock < 0`, cantidades `<= 0` y montos negativos/cero.
- **Riesgos Altos**:
  - `on_delete=CASCADE` en `Venta.usuario` y `SolicitudRetiro.usuario` en conflicto con `PROTECT` en `EventoPago.venta` y `CambioEstadoRetiro.solicitud` (`models.py:430,506,530,538`).
  - Ausencia de índices en tablas transaccionales (`Detalles_Venta`, `ReservaFecha`, `Venta`, `SolicitudRetiro`) y falta de `UniqueConstraint` en `Favoritos` y `ExperienciaCalificacion`.
  - PostgreSQL sin `CONN_MAX_AGE`, `CONN_HEALTH_CHECKS`, `connect_timeout`/`statement_timeout`, ni estrategia de respaldos (`pg_dump`), y puerto `5433` expuesto en `0.0.0.0` (`docker-compose.yml:52-53`).
  - Scripts de prueba raíz (`create_test_users.py`, `create_test_products.py`, etc.) con contraseñas hardcodeadas (`pac131pap`) sin guarda de entorno e incluidos en la imagen Docker (`amazoniaviva/Dockerfile:14`); `deploy.yml:165` omite `seed_groups`, `seed_actividades` y categorías; `seed_categorias_productos.py:28` contiene `.filter(id__gt=16).delete()`.
