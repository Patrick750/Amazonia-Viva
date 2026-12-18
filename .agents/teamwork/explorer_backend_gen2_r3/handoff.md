# Handoff Report — explorer_backend_gen2_r3

**Informe detallado**: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_backend_gen2_r3/backend_data_report.md`
**Progreso**: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_backend_gen2_r3/progress.md`

---

## 1. Observation

Se realizó inspección de solo lectura (sin modificar archivos del repositorio ni ejecutar `manage.py`/`npm`) sobre los módulos de servidor, lógica de negocio, modelos, migraciones, comandos de administración y scripts en raíz:

- **Servidor y despliegue**:
  - `requirements.txt:9` fija `Django==6.0.2`. `amazoniaviva/settings.py:89,220` configura `DEFAULT_FILE_STORAGE` y `STATICFILES_STORAGE` sin definir `STORAGES`.
  - `amazoniaviva/Dockerfile:17` ejecuta `CMD ["gunicorn", "--bind", "0.0.0.0:8000", "amazoniaviva.wsgi:application"]` sin `--workers`, `--worker-class`, `--timeout` ni `collectstatic`.
  - `amazoniaviva/settings.py:149-158,160-167,25-32`: `DATABASES` sin `CONN_MAX_AGE`, `CONN_HEALTH_CHECKS` ni `OPTIONS` de timeout; `REST_FRAMEWORK` sin `DEFAULT_THROTTLE_CLASSES`; `autenticacion/throttles.py:33-35` usa `REMOTE_ADDR` sin resolver proxy; SMTP sin `EMAIL_TIMEOUT`.
  - `docker-compose.yml:48-63` expone `5433:5432` en `0.0.0.0`, sin servicio/cron de backups ni scheduler para `expirar_pedidos`.
  - `amazoniaviva/urls.py:24-25`: `/api/schema/` y `/api/docs/` sin restricción de acceso.

- **Modelos y migraciones**:
  - `autenticacion/models.py:454-455`: `Detalles_Venta.producto` y `Detalles_Venta.paquete` son `IntegerField` planos sin `ForeignKey` ni índices.
  - `autenticacion/models.py:251,383-384,407-408,429,456-457,507`: ausencia total de `CheckConstraint` (`stock >= 0`, `cantidad > 0`, precios/totales `>= 0`).
  - `autenticacion/models.py:430,506,530,538`: `Venta.usuario` y `SolicitudRetiro.usuario` usan `on_delete=CASCADE` mientras `EventoPago.venta` y `CambioEstadoRetiro.solicitud` usan `on_delete=PROTECT`.
  - `autenticacion/models.py`: ausencia generalizada de `Meta.indexes`/`db_index`, sin `UniqueConstraint` en `Favoritos` (`411-415`) ni en `ExperienciaCalificacion.detalle_venta` (`495-503`); columnas con typo `Agencia.logitud` (`29`) y `Proveedor.logitid` (`50`); `PaqueteTuristico.save()` (`356`) compara contra `timezone.now().date()` (UTC).
  - `autenticacion/migrations/0001..0019`: grafo coherente tras merge `0009`. `0016` ejecuta `AddField` + `RunPython` en la misma transacción atómica y sus `.update()` iniciales asumen `Actividad` ya sembrada.

- **Comandos y scripts raíz**:
  - `create_test_users.py:41-92`, `create_test_products.py:25`, `enrich_extra_attributes.py`, `update_test_products.py`: sin guarda de entorno (`DEBUG`/`CHECKOUT_MODE`), contraseña hardcodeada `"pac131pap"`, copiados en imagen Docker (`amazoniaviva/Dockerfile:14`).
  - `autenticacion/management/commands/reservar_hoy.py:12-14,83-94`: sin guarda de entorno y con correos personales por defecto.
  - `autenticacion/management/commands/seed_categorias_productos.py:28`: ejecuta `Categorias.objects.filter(id__gt=16).delete()`.
  - `.github/workflows/deploy.yml:165`: solo ejecuta `seed_estandar_paquetes`, omitiendo `seed_groups`, `seed_actividades`, `seed_categorias_paquetes` y `seed_categorias_productos`.
  - `autenticacion/management/commands/expirar_pedidos.py`: requiere ejecución cada minuto, inexistente en `docker-compose.yml`/deploy.

- **Lógica de negocio, vistas y serializers**:
  - `autenticacion/wompi.py:164-169`: al recibir `VOIDED` sobre venta `Pagado`/`Simulado`, borra `ReservaFecha` pero no restaura `Productos.stock`.
  - `autenticacion/compras.py:26,30` y `autenticacion/operaciones_pedidos.py:57` (también `views.py:601,1811`): usan `timezone.localdate()`/`timezone.now().date()`/`date.today()` en UTC en lugar de `America/Bogota`.
  - `autenticacion/views.py:1516-1568` y `autenticacion/fixtures/datos_gobierno.json`: `VerificarCredenciales` es un mock con `time.sleep(2)` y JSON estático; `CatalogoTours` (`views.py:645`) y `CatalogoProductos` (`views.py:798`) marcan `proveedor_validado=True` si `nit`/`rut`/`rnt` no es `NULL`.
  - `autenticacion/vistas_reportes.py:134,146,151`: `ExportarDespachoProveedorAPIView` falla con `FieldError` por `producto__proveedor_id` y `select_related('producto')` sobre `IntegerField`. `ExportarManifiestoBase._export_pdf` (`415,425,430`) y `vistas_liquidacion.py:484-485` no escapan XML en `Paragraph`.
  - `autenticacion/vistas_liquidacion.py:77,136,268,346-347,389`: libera saldo con estado `'Llegó'` antes de `'Entregado'`; `MovimientosView` no valida `page`/`page_size`; usa `nombre_proveedor` inexistente; anuncia `'pse'` que el serializer rechaza.
  - `autenticacion/operaciones_pedidos.py:24-30`: comprador puede pasar `'Entregado'` a `'Devuelto'` unilateralmente sin límite de tiempo.
  - `autenticacion/views.py:32,37,44-84`: registro sin verificación de correo ni recuperación de contraseña (`send_mail` y `ratelimit` sin uso).
  - `autenticacion/serializers_productos.py:20-24` y `autenticacion/vistas_experiencias.py:115-139,159-184,281-348`: subidas de archivos sin validación de imagen/tamaño; descarga ZIP síncrona en RAM; calificación permitida en pedidos no pagados/cancelados.
  - `autenticacion/views_productos.py:155-287` y `autenticacion/views.py:390-583`: cargas masivas sin `read_only=True`, sin límites de tamaño/filas, aceptando `precio=0` y omitiendo validación MEJ-003.
  - `autenticacion/views.py:1024-1225`: `DashboardKPIsView` cuenta ventas impagas en ingresos y carece de validación de `months`/`month`/`year`.
  - Residuales en raíz: `temp_views_0891f6b.py` (176 KB UTF-16LE), `db.sqlite3`, `scratch/` (excluidos de Docker por `.dockerignore`), más `autenticacion/forms.py` inválido.

---

## 2. Logic Chain

1. **Disponibilidad, archivos y concurrencia en producción**: Con 1 worker síncrono en `Dockerfile:17`, operaciones bloqueantes (`time.sleep(2)` en `VerificarCredenciales`, descargas síncronas en `DescargarEvidenciasZipView`, envíos SMTP sin timeout) detienen el servidor; adicionalmente, al ignorar `DEFAULT_FILE_STORAGE` y `STATICFILES_STORAGE` en Django 6.0.2 (`settings.py:89,220`) y no ejecutar `collectstatic`, cualquier almacenamiento fuera de `CloudinaryField` explícito cae en disco efímero y los estáticos/admin quedan desprovistos de manifest.
2. **Integridad de inventario, pagos y contabilidad**: Aunque `procesar_compra` (`compras.py`), `wompi.py` (verificación HMAC + consulta a API privada + `EventoPago` único) y `retiros.py` implementan bloqueos `select_for_update` coherentes, el sistema pierde inventario al anular compras pagadas (`VOIDED` en `wompi.py:164-169`), retiene stock indefinidamente al faltar un cron de `expirar_pedidos.py`, evalúa fechas en UTC desde las 19:00 COT (`compras.py:26,30`), permite devoluciones unilaterales sin ventana temporal (`operaciones_pedidos.py:24-30`), y carece de `ForeignKey`, índices y `CheckConstraint` en PostgreSQL (`models.py:383,454-455`).
3. **Funcionalidades críticas rotas o simuladas**: La validación legal de agencias/proveedores depende de un mock (`VerificarCredenciales` + `datos_gobierno.json`), la exportación de despachos de proveedor falla en tiempo de ejecución (`FieldError` en `vistas_reportes.py:134,146,151`), no existe verificación de email ni recuperación de contraseña, y un despliegue limpio vía `deploy.yml` no siembra grupos ni catálogos base (`seed_groups`, `seed_actividades`, categorías).

---

## 3. Caveats

- No se ejecutaron comandos de `manage.py`/`npm` ni pruebas en vivo (delegado explícitamente a `challenger_checks_gen2`).
- `autenticacion/tests.py` solo se consultó tangencialmente vía `grep`, no en lectura integral, por corresponder al área de pruebas automatizadas.
- La configuración del reverse proxy externo (`proxy-network: external: true` en `docker-compose.yml:89-90`) y variables reales del `.env` en el VPS no están en el repositorio y no pueden auditarse desde aquí.

---

## 4. Conclusion

**Veredicto para las áreas inspeccionadas (`Lógica de negocio y servidor` y `Datos y migraciones`): NO LISTO para operar en producción general con clientes reales.**

Principales bloqueadores críticos que deben resolverse antes del lanzamiento:
1. Corregir `amazoniaviva/Dockerfile` (workers Gunicorn, timeout, `collectstatic`) y migrar `settings.py` a `STORAGES` compatible con Django 6.0.2.
2. Restaurar `Productos.stock` en anulaciones `VOIDED` (`autenticacion/wompi.py:164-169`) y programar cron/scheduler para `expirar_pedidos` (`expirar_pedidos.py`).
3. Unificar cálculo de fechas con `ZoneInfo(settings.RECORRIDOS_ZONA_HORARIA)` (`America/Bogota`) en `compras.py`, `operaciones_pedidos.py`, `models.py:356` y `views.py`.
4. Corregir el `FieldError` (HTTP 500) en `ExportarDespachoProveedorAPIView` (`autenticacion/vistas_reportes.py:134,146,151`) y escapar texto XML en ReportLab.
5. Reemplazar/deshabilitar el stub `VerificarCredenciales` (`views.py:1516-1568`, `datos_gobierno.json`) y la marca `proveedor_validado` sin verificación real.
6. Agregar `ForeignKey`/índices/`CheckConstraint`/`on_delete=PROTECT` adecuados en `autenticacion/models.py` (en particular `Detalles_Venta`, `Productos.stock`, `Venta`, `SolicitudRetiro`), junto con pooling/timeouts/respaldos en PostgreSQL y restricción de puerto `5433`.
7. Retirar o proteger los scripts de prueba en raíz (`create_test_users.py`, `create_test_products.py`, etc.) y completar la inicialización idempotente de catálogos en despliegue.

---

## 5. Verification Method

1. **Inspección de reportes y código**: Revisar las citas de archivo y línea en `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_backend_gen2_r3/backend_data_report.md` contra los archivos fuente.
2. **Validación estática / Django** (sin modificar repo):
   - Verificar en `django.conf.settings.STORAGES` que `DEFAULT_FILE_STORAGE` ya no surte efecto en Django 6.0.2.
   - Reproducir el `FieldError` de `ExportarDespachoProveedorAPIView` en tests invocando `POST /api/proveedor/gestion-logistica/exportar/` con `detalles_ids` o `paquete_id`+`mes`.
   - Verificar `git status --short` para confirmar que no se modificó ningún archivo fuera de `.agents/teamwork/explorer_backend_gen2_r3/`.
3. **Condición de invalidación**: Cualquier commit posterior que modifique `amazoniaviva/settings.py`, `Dockerfile`, `docker-compose.yml`, `models.py`, `wompi.py`, `compras.py`, `vistas_reportes.py` o `views.py` requerirá reevaluar los hallazgos correspondientes.
