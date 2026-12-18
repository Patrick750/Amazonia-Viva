Implementar la hoja de ruta en tres oleadas para resolver los bloqueadores críticos (`P0`) y riesgos altos (`P1`) identificados en el diagnóstico de preparación para producción de Amazonia Viva (`v5.28.1`), dejando el repositorio listo para subir a producción y comenzar con la publicidad.

Working directory: /home/patrick/Documentos/Proyectos/Amazonia-Viva
Integrity mode: development

Referencias del diagnóstico:
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_gen2/INFORME_DIAGNOSTICO.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/reviewer_verdict_gen2/review_verdict_report.md`

## Requirements

### R1. Oleada 1 — Infraestructura, Secretos y Datos (`P0-11`, `P0-12`, `P0-03`, `P0-08`)
Retirar `db.sqlite3` y los scripts de prueba del seguimiento de Git y de la imagen Docker, y abordar las credenciales históricas expuestas en los commits `fce7974` y `e99c488` (dejando a criterio del equipo la ejecución segura en el repositorio local frente a la guía operativa de rotación externa y purga remota). Migrar `settings.py` a `STORAGES`, configurar `collectstatic` y ajustar `Dockerfile` (`workers`, `timeout`, usuario no-root y `HEALTHCHECK`). En `docker-compose.yml`, cerrar el puerto `5433`, incorporar `HEALTHCHECK`, respaldo automático con `pg_dump` y ejecución programada cada minuto de `expirar_pedidos`. Migrar `Detalles_Venta` a relaciones `ForeignKey`, índices y `CheckConstraint` en base de datos, y corregir `ExportarDespachoProveedorAPIView`.

### R2. Oleada 2 — Flujos Críticos de Negocio, Pagos y Legal (`P0-01`..`P0-07`, `P0-09`, `P0-10`)
Persistir la dirección de envío en `Venta` y enviarla desde `pago.vue`. Corregir el ciclo Wompi preservando el carrito hasta la confirmación o permitiendo reintento, diferenciando `Fallido` de `Pagado`, filtrando `venta__estado_pago='Pagado'` en listados y KPIs, y reponiendo `Productos.stock` ante eventos `VOIDED`. Unificar la zona horaria a `America/Bogota`. Reparar `liquidacion.vue` y `vistas_liquidacion.py`, así como `useCatalogo.js:135`, `useCarrito.js` y `detalle-paquete.vue`. Implementar verificación de correo electrónico y recuperación de contraseña, retirar `VerificarCredenciales` simulado y eliminar los KPIs de demostración en `dashboard.vue`. Incorporar páginas reales de Términos y Condiciones y Política de Privacidad, reemplazar datos corporativos ficticios (`RNT No. 12345`) y unificar la política de cancelación entre frontend y backend según el criterio que defina el equipo.

### R3. Oleada 3 — Remediación `P1` y Certificación de Lanzamiento
Corregir los enlaces internos rotos y agregar ruta 404, reparar `VistaPerfilPublico.vue`, `VentasProveedor.vue` y `DetalleFeedbackView`, añadir validaciones en cargas de archivos/ZIP/Excel, endurecer `nginx.conf`, usar `npm ci` en el build de frontend y configurar `deploy.yml` para desplegar desde `main`. Ejecutar las validaciones disponibles del proyecto y documentar con precisión cualquier prueba de entorno CI/staging, Wompi Sandbox o simulacro de respaldo/restauración pendiente antes de habilitar `CHECKOUT_MODE` y `ALLOW_WITHDRAWALS`.

## Acceptance Criteria

### Oleada 1 — Infraestructura, Secretos y Datos
- [ ] `db.sqlite3` y los scripts de prueba (`create_test_users.py`, `create_test_products.py`, `reservar_hoy.py`) no están rastreados por Git (`git ls-files`) ni se incluyen en la imagen Docker de producción, y existe remediación/guía verificable de rotación y purga para los commits `fce7974` y `e99c488`.
- [ ] `amazoniaviva/settings.py` usa `STORAGES` sin depender de `STATICFILES_STORAGE`; el `Dockerfile` del backend ejecuta `collectstatic`, configura Gunicorn con múltiples `workers`, `--timeout`, `USER` no-root y `HEALTHCHECK`; `docker-compose.yml` no expone `5433` en `0.0.0.0` e incluye `HEALTHCHECK`, respaldo automático `pg_dump` y cron/scheduler cada minuto para `expirar_pedidos`.
- [ ] `Detalles_Venta` cuenta con migraciones de Django válidas que definen `ForeignKey`, índices y `CheckConstraint` (`stock >= 0`, `cantidad > 0`, montos `>= 0`), y `ExportarDespachoProveedorAPIView` ejecuta sin `FieldError`.

### Oleada 2 — Flujos Críticos de Negocio, Pagos y Legal
- [ ] `Venta` almacena los datos de envío enviados desde `pago.vue`; el ciclo Wompi no borra el carrito sin respaldo ante fallos/reintentos, distingue `Fallido` de `Pagado`, los listados y `DashboardKPIsView` filtran por `venta__estado_pago='Pagado'`, y `VOIDED` repone `Productos.stock`.
- [ ] `TIME_ZONE` y los cálculos de fechas de compra/cancelación operan consistentemente en `America/Bogota`.
- [ ] `liquidacion.vue` + `vistas_liquidacion.py` y `useCatalogo.js` / `useCarrito.js` / `detalle-paquete.vue` operan sin los defectos de contrato, cálculo ni estado detectados en el diagnóstico.
- [ ] Existen flujos funcionales con pruebas automatizadas para verificación de correo y recuperación de contraseña; `VerificarCredenciales` mock y los KPIs fallback simulados de `dashboard.vue` fueron retirados; existen páginas reales de Términos y Condiciones y Privacidad, datos de RNT configurables sin valores ficticios y reglas de cancelación consistentes entre backend y frontend.

### Oleada 3 — Remediación `P1`, Validación y Certificación
- [ ] Los enlaces rotos, ruta 404, `VistaPerfilPublico.vue`, `VentasProveedor.vue`, `DetalleFeedbackView`, validaciones de uploads/ZIP/Excel, `nginx.conf`, `frontend_project/Dockerfile` (`npm ci`) y `.github/workflows/deploy.yml` (desde `main`) están corregidos.
- [ ] Se ejecutan y reportan con salidas reales las validaciones aplicables (`python scripts/versionamiento.py check`, `python manage.py check`, `python manage.py makemigrations --check --dry-run`, `DEBUG=false python manage.py check --deploy --tag security --fail-level WARNING`, `python manage.py test autenticacion --noinput` y `npm ci && npm run build` donde existan runtimes), dejando explícitos los pasos exactos de verificación en CI/staging, Wompi Sandbox E2E y simulacro de backup/restore previos a activar `CHECKOUT_MODE` y `ALLOW_WITHDRAWALS`.
