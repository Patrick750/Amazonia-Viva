# Original User Request

## Initial Request — 2026-11-20T19:33:46Z

Revisar el proyecto en su totalidad para evaluar y dictaminar si ya está listo para comenzar a operar en producción general con clientes reales, mediante una inspección de solo diagnóstico (sin modificar archivos del proyecto) que combine revisión completa de código y configuración con la ejecución de las pruebas y compilaciones locales disponibles en el repositorio.

Integrity mode: development

## Requirements

### R1. Inspección integral de preparación para producción
Revisar el proyecto en su totalidad —todas las áreas y capas presentes en el repositorio (lógica de negocio/servidor, interfaz de usuario, datos y migraciones, seguridad y manejo de secretos, flujos principales de usuario, pruebas automatizadas, documentación operativa y despliegue)— frente a las exigencias de un lanzamiento público con clientes reales. Ejecutar las comprobaciones, pruebas automatizadas y compilaciones locales disponibles en el repositorio para verificar el estado real del sistema sin modificar archivos del proyecto.

### R2. Informe diagnóstico, rúbrica por área y veredicto
Entregar un informe diagnóstico estructurado que evalúe punto por punto cada área inspeccionada, respalde cada hallazgo con evidencia concreta observada (rutas de archivos, configuraciones o salidas de comandos ejecutados), clasifique los riesgos o brechas por severidad (bloqueadores críticos frente a mejoras no bloqueantes) y emita un veredicto explícito sobre si el proyecto está listo o no para recibir clientes reales.

## Acceptance Criteria

### Cobertura y verificación objetiva
- [ ] El informe incluye una rúbrica punto por punto que evalúa todas las áreas presentes en el repositorio (lógica de negocio/servidor, interfaz de usuario, datos y migraciones, seguridad y secretos, flujos principales de usuario, pruebas automatizadas y despliegue/operación).
- [ ] Todas las comprobaciones, pruebas y compilaciones locales disponibles en el repositorio fueron ejecutadas y sus resultados reales (éxitos, fallos, advertencias o impedimentos observados) constan en el informe.
- [ ] Cada hallazgo o afirmación de preparación está respaldado por evidencia verificable (ruta de archivo exacta, configuración observada o salida de la comprobación ejecutada).
- [ ] El informe emite un veredicto explícito (listo / no listo / listo con condiciones) acompañado de una lista priorizada de bloqueadores críticos para la entrada de clientes reales.
- [ ] No se han modificado archivos del proyecto en el repositorio durante la inspección.

## Follow-up — 2026-11-20T23:04:26Z

Implementar la hoja de ruta en tres oleadas para resolver los bloqueadores críticos (`P0`) y riesgos altos (`P1`) identificados en el diagnóstico de preparación para producción de Amazonia Viva (`v5.28.1`), dejando el repositorio listo para subir a producción y comenzar con la publicidad.

Working directory: /home/patrick/Documentos/Proyectos/Amazonia-Viva
Integrity mode: development

Restricción crítica del usuario: No tocar ni alterar la rama `main` tal como está ahora para prevenir un error en cadena (no hacer checkout, merge, rebase, reset ni reescritura de historial sobre la referencia de la rama `main`; realizar todos los cambios sobre la rama de trabajo actual sin modificar `main`).

Referencias del diagnóstico:
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_gen2/INFORME_DIAGNOSTICO.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/reviewer_verdict_gen2/review_verdict_report.md`

## Requirements

### R1. Oleada 1 — Infraestructura, Secretos y Datos (`P0-11`, `P0-12`, `P0-03`, `P0-08`)
Retirar `db.sqlite3` y los scripts de prueba del seguimiento de Git y de la imagen Docker, y abordar las credenciales históricas expuestas en los commits `fce7974` y `e99c488` (sin alterar la rama `main` tal como está ahora; documentar la guía operativa de rotación externa y purga segura). Migrar `settings.py` a `STORAGES`, configurar `collectstatic` y ajustar `Dockerfile` (`workers`, `timeout`, usuario no-root y `HEALTHCHECK`). En `docker-compose.yml`, cerrar el puerto `5433`, incorporar `HEALTHCHECK`, respaldo automático con `pg_dump` y ejecución programada cada minuto de `expirar_pedidos`. Migrar `Detalles_Venta` a relaciones `ForeignKey`, índices y `CheckConstraint` en base de datos, y corregir `ExportarDespachoProveedorAPIView`.

### R2. Oleada 2 — Flujos Críticos de Negocio, Pagos y Legal (`P0-01`..`P0-07`, `P0-09`, `P0-10`)
Persistir la dirección de envío en `Venta` y enviarla desde `pago.vue`. Corregir el ciclo Wompi preservando el carrito hasta la confirmación o permitiendo reintento, diferenciando `Fallido` de `Pagado`, filtrando `venta__estado_pago='Pagado'` en listados y KPIs, y reponiendo `Productos.stock` ante eventos `VOIDED`. Unificar la zona horaria a `America/Bogota`. Reparar `liquidacion.vue` y `vistas_liquidacion.py`, así como `useCatalogo.js:135`, `useCarrito.js` y `detalle-paquete.vue`. Implementar verificación de correo electrónico y recuperación de contraseña, retirar `VerificarCredenciales` simulado y eliminar los KPIs de demostración en `dashboard.vue`. Incorporar páginas reales de Términos y Condiciones y Política de Privacidad, reemplazar datos corporativos ficticios (`RNT No. 12345`) y unificar la política de cancelación entre frontend y backend según el criterio que defina el equipo.

### R3. Oleada 3 — Remediación `P1` y Certificación de Lanzamiento
Corregir los enlaces internos rotos y agregar ruta 404, reparar `VistaPerfilPublico.vue`, `VentasProveedor.vue` y `DetalleFeedbackView`, añadir validaciones en cargas de archivos/ZIP/Excel, endurecer `nginx.conf`, usar `npm ci` en el build de frontend y configurar `deploy.yml` para desplegar desde `main` (sin tocar ni modificar la rama git `main` actual). Ejecutar las validaciones disponibles del proyecto y documentar con precisión cualquier prueba de entorno CI/staging, Wompi Sandbox o simulacro de respaldo/restauración pendiente antes de habilitar `CHECKOUT_MODE` y `ALLOW_WITHDRAWALS`.

## Acceptance Criteria

### Oleada 1 — Infraestructura, Secretos y Datos
- [ ] `db.sqlite3` y los scripts de prueba (`create_test_users.py`, `create_test_products.py`, `reservar_hoy.py`) no están rastreados por Git (`git ls-files`) ni se incluyen en la imagen Docker de producción, y existe remediación/guía verificable de rotación y purga para los commits `fce7974` y `e99c488`, manteniendo intacta la referencia de la rama `main`.
- [ ] `amazoniaviva/settings.py` usa `STORAGES` sin depender de `STATICFILES_STORAGE`; el `Dockerfile` del backend ejecuta `collectstatic`, configura Gunicorn con múltiples `workers`, `--timeout`, `USER` no-root y `HEALTHCHECK`; `docker-compose.yml` no expone `5433` en `0.0.0.0` e incluye `HEALTHCHECK`, respaldo automático `pg_dump` y cron/scheduler cada minuto para `expirar_pedidos`.
- [ ] `Detalles_Venta` cuenta con migraciones de Django válidas que definen `ForeignKey`, índices y `CheckConstraint` (`stock >= 0`, `cantidad > 0`, montos `>= 0`), y `ExportarDespachoProveedorAPIView` ejecuta sin `FieldError`.

### Oleada 2 — Flujos Críticos de Negocio, Pagos y Legal
- [ ] `Venta` almacena los datos de envío enviados desde `pago.vue`; el ciclo Wompi no borra el carrito sin respaldo ante fallos/reintentos, distingue `Fallido` de `Pagado`, los listados y `DashboardKPIsView` filtran por `venta__estado_pago='Pagado'`, y `VOIDED` repone `Productos.stock`.
- [ ] `TIME_ZONE` y los cálculos de fechas de compra/cancelación operan consistentemente en `America/Bogota`.
- [ ] `liquidacion.vue` + `vistas_liquidacion.py` y `useCatalogo.js` / `useCarrito.js` / `detalle-paquete.vue` operan sin los defectos de contrato, cálculo ni estado detectados en el diagnóstico.
- [ ] Existen flujos funcionales con pruebas automatizadas para verificación de correo y recuperación de contraseña; `VerificarCredenciales` mock y los KPIs fallback simulados de `dashboard.vue` fueron retirados; existen páginas reales de Términos y Condiciones y Privacidad, datos de RNT configurables sin valores ficticios y reglas de cancelación consistentes entre backend y frontend.

### Oleada 3 — Remediación `P1`, Validación y Certificación
- [ ] Los enlaces rotos, ruta 404, `VistaPerfilPublico.vue`, `VentasProveedor.vue`, `DetalleFeedbackView`, validaciones de uploads/ZIP/Excel, `nginx.conf`, `frontend_project/Dockerfile` (`npm ci`) y `.github/workflows/deploy.yml` (desde `main`) están corregidos, sin haber modificado la referencia de la rama `main`.
- [ ] Se ejecutan y reportan con salidas reales las validaciones aplicables (`python scripts/versionamiento.py check`, `python manage.py check`, `python manage.py makemigrations --check --dry-run`, `DEBUG=false python manage.py check --deploy --tag security --fail-level WARNING`, `python manage.py test autenticacion --noinput` y `npm ci && npm run build` donde existan runtimes), dejando explícitos los pasos exactos de verificación en CI/staging, Wompi Sandbox E2E y simulacro de backup/restore previos a activar `CHECKOUT_MODE` y `ALLOW_WITHDRAWALS`.
