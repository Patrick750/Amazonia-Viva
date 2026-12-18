# Certificación de Preparación para Producción (`v5.28.1`)

## 1. Encabezado de Versión y Estado de Lanzamiento

| Campo | Valor verificado |
|---|---|
| **Versión objetivo** | `5.28.1` (`VERSION = 5.28.1`, `python3 scripts/versionamiento.py check`) |
| **Rama de remediación auditada** | `docs/mej-005-pagos` |
| **Rama protegida (`main`)** | `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` *(intacta, sin modificaciones locales)* |
| **Salvaguardas por defecto en producción** | `CHECKOUT_MODE=disabled`, `ALLOW_WITHDRAWALS=false` y `PAYMENT_PROVIDER=none` (`.env.example:55-58`, `amazoniaviva/settings.py:64-68`) |
| **Veredicto de liberación** | **LISTO EN CÓDIGO PARA PR / STAGING — BLOQUEADO PARA TRÁFICO REAL / ACTIVACIÓN DE PAGOS Y RETIROS HASTA COMPLETAR LAS 4 COMPUERTAS EXTERNAS** |

> **Regla de liberación**: Mantener `CHECKOUT_MODE=disabled` y `ALLOW_WITHDRAWALS=false` durante el despliegue inicial hasta ejecutar y firmar las **4 Compuertas Obligatorias Pre-Activación** de la Sección 4.

---

## 2. Matriz de Trazabilidad AC1–AC9 (`P0-01`..`P0-12` y `P1-01`..`P1-10`)

### 2.1 Criterios de Aceptación (`AC1`–`AC9`)

| Criterio | Ítems cubiertos | Evidencia verificada en repositorio (archivos, migraciones y pruebas) | Estado actual |
|---|---|---|---|
| **AC1** | `P0-11` | `.gitignore:7-34`, `.dockerignore:1-35`, `documentacion/rotacion-y-purga-secretos.md`, `documentacion/despliegue-y-operacion.md:9-23`; rama `main` intacta en `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`. Los archivos obsoletos fueron eliminados del árbol de trabajo y bloqueados para Docker/futuros commits, pero **19 rutas heredadas permanecen registradas en `.git/index`** (ver detalle abajo) por montaje de solo lectura de `.git` en el sandbox. | **LISTO EN CONFIG/DOCS — PENDIENTE `git rm --cached` EN HOST + ROTACIÓN/PURGA EXTERNA (Compuerta 1)** |
| **AC2** | `P0-12`, `P0-03` (infra) | `amazoniaviva/settings.py:121-137,295-296` (`STORAGES`, `WhiteNoiseMiddleware`, cero `STATICFILES_STORAGE`), `amazoniaviva/Dockerfile:1-31` (`python:3.12-slim`, `appuser`, `collectstatic`, 3 `workers`, `--timeout 120`, `HEALTHCHECK`), `docker-compose.yml:1-204` (puerto `5433` cerrado, red `amazoniaviva-network` `internal: true`, `HEALTHCHECK` en 5 servicios, `backup` `pg_dump -Fc -Z 6`, `scheduler` cada 60s ejecutando `expirar_pedidos`), `autenticacion/management/commands/expirar_pedidos.py:13-22`, `autenticacion/tests.py:3468-3565` (`ExpirarPedidosCommandTests`). | **LISTO EN CÓDIGO/CONFIG — PENDIENTE VALIDACIÓN DOCKER/CI (Compuertas 2 y 4)** |
| **AC3** | `P0-08`, `P1-07` | Migraciones `0001_initial` .. `0023_detalles_venta_entregado_en` (24 archivos, DAG unificado a una sola hoja tras el merge `0009` de las ramas `0006–0008`, sin migraciones huérfanas); `0020_detalles_venta_fk_constraints_indices.py` (`Detalles_Venta.producto`/`paquete` a `ForeignKey` con `PROTECT`, 11 índices y 18 `CheckConstraint`/`UniqueConstraint`, paridad AST exacta con `autenticacion/models.py`: 25 constraints y 12 índices); `amazoniaviva/settings.py:220-235` (`CONN_MAX_AGE`, `CONN_HEALTH_CHECKS`, timeouts PG); `autenticacion/vistas_reportes.py:173-328` (`ExportarDespachoProveedorAPIView` con `producto__proveedor_id` y `select_related('producto')`); `autenticacion/tests.py:1699-1910` (`DataIntegrityAndReportsTests`). | **LISTO EN CÓDIGO — PENDIENTE `makemigrations --check` Y TESTS PG EN CI (Compuerta 2)** |
| **AC4** | `P0-01`, `P0-02`, `P0-03` (queries), `P0-04` | `autenticacion/models.py:519-523` + `0021_venta_envio_campos.py` (5 campos `envio_*`); `autenticacion/schemas.py:12-24`, `autenticacion/compras.py:35-61,108-113,177-220` (`normalizar_envio`, `liberar_pedido`, carrito preservado mientras `Pendiente`); `autenticacion/wompi.py:136-182` (`Pagado`/`Simulado` vs `Fallido`, `Revision`, `VOIDED` repone `Productos.stock` una sola vez y marca `'Reembolso'`/`'Reembolsado'`); `autenticacion/vistas_pagos.py:27-75`; `autenticacion/views.py:1587,1606,1689,1729,1754,2152,2377,2599,2805` (`venta__estado_pago='Pagado'`); `autenticacion/vistas_reportes.py` y `vistas_liquidacion.py`; `frontend_project/src/views/pago.vue:73-107,237-375,520-566,665-736`; `autenticacion/tests.py:414-496,656-990,1918-2150` (`SecurityTests`, `WompiTests`, `OperationalPaymentFilterTests`). | **LISTO EN CÓDIGO — PENDIENTE WOMPI SANDBOX E2E (Compuerta 3)** |
| **AC5** | `P0-05` | `amazoniaviva/settings.py:279-289` (`TIME_ZONE = 'America/Bogota'`, `RECORRIDOS_ZONA_HORARIA = 'America/Bogota'`, `USE_TZ = True`); `autenticacion/compras.py:26,30`; `autenticacion/operaciones_pedidos.py:25-44,108-112,139`; `autenticacion/views.py`, `vistas_liquidacion.py`, `vistas_reportes.py` (`timezone.localdate` / `timezone.localtime`); `frontend_project/src/utils/fechaColombia.js:5-52` integrado en `carrito.vue`, `detalle-paquete.vue`, `liquidacion.vue`, `mis-reservas.vue`, `mis-productos.vue`, `pago.vue`, `almacenOffline.js`; `autenticacion/tests.py:2159-2253` (`TimezoneBogotaTests`). | **LISTO EN CÓDIGO — PENDIENTE TESTS PG EN CI (Compuerta 2)** |
| **AC6** | `P0-06`, `P0-07` | `autenticacion/vistas_liquidacion.py:16,47-63,126-240,319-446,592-600` (`Decimal`, `'Llegó'` excluido de retiros, solo `transferencia_bancaria`/`nequi`/`daviplata`, paginación validada, `xml.sax.saxutils.escape` y `_safe_cell`); `frontend_project/src/views/liquidacion.vue:75-138,227-274,741-771,968-1014` (sin multiplicador 100x); `frontend_project/src/composables/useCatalogo.js:26-91,128-136,168-251`, `useCarrito.js:68-229`, `detalle-paquete.vue:40-84,243-289,687-770`, `carrito.vue:23-163,345-431`; `autenticacion/tests.py:2262-2708` (`LiquidacionP006Tests`, `CarritoPaquetesTests`). | **LISTO EN CÓDIGO — PENDIENTE TESTS/BUILD EN CI (Compuerta 2)** |
| **AC7** | `P0-09`, `P0-10` | `0022_usuario_verificacion_terminos_docs.py`; `autenticacion/auth_emails.py:15-108`; `autenticacion/views.py:65-129,172-351,2049-2078` (`ConfirmarVerificacionEmailView`, `ReenviarVerificacionEmailView`, `SolicitarRecuperacionPasswordView`, `ConfirmarRecuperacionPasswordView` con revocación de `OutstandingToken`, `ConfigLegalView`); `frontend_project/src/views/verificar-email.vue`, `recuperar-password.vue`, `restablecer-password.vue`, `terminos.vue`, `privacidad.vue`; retiro de `VerificarCredenciales` / `datos_gobierno.json` y KPIs demo de `dashboard.vue`; `CORPORATE_*` configurables en `.env.example:47-53`; regla unificada en `operaciones_pedidos.py` y UI; `autenticacion/tests.py:2721-3463` (`AuthVerificationAndRecoveryTests`, `LegalVerificationRemovalTests`, `ConfigLegalAndCancellationTests`). | **LISTO EN CÓDIGO — PENDIENTE SMTP Y DATOS LEGALES REALES EN STAGING (Compuerta 2)** |
| **AC8** | `P1-01`..`P1-10` | Frontend: `router/index.js:72-230,239-298` (guard `meta.roles` en `280-295`), `NotFound.vue`, `safeRedirect.js`, `VistaPerfilPublico.vue`, `VentasProveedor.vue`, `GestionReservas.vue`, `catalogo.vue`, `footer.vue`, `navigation.js`. Backend: `vistas_experiencias.py:180-303,374-483` (`DetalleFeedbackView`, `DescargarEvidenciasZipView`), `uploads.py:27-150`, `views.py:712-714,922-999`, `views_productos.py:207-209,310-377`, `throttles.py:10-111`, `0023_detalles_venta_entregado_en.py`, `seed_categorias_productos.py`. Infra/CI: `frontend_project/nginx.conf`, `frontend_project/Dockerfile` (`npm ci`, `USER nginx`), `.github/workflows/deploy.yml` (`branches: [main]`, acciones fijadas por SHA, `verify` + backup previo). Suites `autenticacion/tests.py:3570-4175` (`SeedCategoriasProductosTests`..`DeploySecuritySettingsTests`). | **LISTO EN CÓDIGO — PENDIENTE BUILD/NGINX/CI EN STAGING (Compuerta 2)** |
| **AC9** | Certificación y compuertas | Validaciones locales ejecutadas en host y registradas abajo (`versionamiento.py check`, `tests/test_versionamiento.py` 22/22, AST Python 80/80, YAML 4/4, Vue SFC/imports/enlaces); comandos diferidos a CI/staging y 4 compuertas previas a la activación de `CHECKOUT_MODE=pending` y `ALLOW_WITHDRAWALS=true` documentadas en este documento y en `despliegue-y-operacion.md`. | **LOCALES APROBADAS — COMPUERTAS EXTERNAS ABIERTAS** |

#### Detalle exacto de las 19 rutas heredadas aún presentes en `.git/index` (`AC1` / `P0-11`)

Verificadas en el host mediante `git ls-files db.sqlite3 create_test_users.py create_test_products.py update_test_products.py enrich_extra_attributes.py temp_views_0891f6b.py scratch autenticacion/management/commands/reservar_hoy.py 'amazoniaviva/__pycache__/*.pyc'`:

1. `amazoniaviva/__pycache__/__init__.cpython-312.pyc` (presente en disco y `.git/index`)
2. `amazoniaviva/__pycache__/urls.cpython-312.pyc` (presente en disco y `.git/index`)
3. `amazoniaviva/__pycache__/wsgi.cpython-312.pyc` (presente en disco y `.git/index`)
4. `db.sqlite3` (presente en disco y `.git/index`)
5. `autenticacion/management/commands/reservar_hoy.py` (borrado del árbol de trabajo `D`, aún en `.git/index`)
6. `create_test_products.py` (borrado `D`, aún en `.git/index`)
7. `create_test_users.py` (borrado `D`, aún en `.git/index`)
8. `enrich_extra_attributes.py` (borrado `D`, aún en `.git/index`)
9. `temp_views_0891f6b.py` (borrado `D`, aún en `.git/index`)
10. `update_test_products.py` (borrado `D`, aún en `.git/index`)
11. `scratch/extract_changelog.py` (borrado `D`, aún en `.git/index`)
12. `scratch/refactor_views.py` (borrado `D`, aún en `.git/index`)
13. `scratch/test_axios.js` (borrado `D`, aún en `.git/index`)
14. `scratch/test_upload.py` (borrado `D`, aún en `.git/index`)
15. `scratch/test_zip.py` (borrado `D`, aún en `.git/index`)
16. `scratch/ux-form-audit/before-desktop.png` (borrado `D`, aún en `.git/index`)
17. `scratch/ux-form-audit/before-mobile.png` (borrado `D`, aún en `.git/index`)
18. `scratch/ux-form-audit/before-report.json` (borrado `D`, aún en `.git/index`)
19. `scratch/ux-form-audit/before-tablet.png` (borrado `D`, aún en `.git/index`)

---

### 2.2 Trazabilidad completa de hallazgos `P0-01`..`P0-12` y `P1-01`..`P1-10`

| ID | Resumen del hallazgo diagnóstico | Remediación verificada en el repositorio | Criterio / Compuerta |
|---|---|---|---|
| **P0-01** | Envío físico capturado y descartado en checkout | `Venta.envio_*` (`0021_venta_envio_campos.py`), `EnvioCompraSerializer`, `normalizar_envio` (`compras.py`), despacho en `pago.vue` y reportes | **AC4** / Compuerta 3 |
| **P0-02** | Ciclo Wompi borraba carrito y mostraba éxito en `Fallido` | Carrito preservado hasta `Pagado`/`Simulado`, `liberar_pedido`, UI diferenciada y reintento en `pago.vue`, `CHECKOUT_MODE=disabled` por defecto | **AC4** / Compuerta 3 |
| **P0-03** | Sin scheduler `expirar_pedidos` y listings con órdenes impagas | Servicio `scheduler` cada 60s en `docker-compose.yml` + filtros `venta__estado_pago='Pagado'` en listados, manifiestos y `DashboardKPIsView` | **AC2, AC4** / Compuertas 2 y 3 |
| **P0-04** | `VOIDED` no reponía `Productos.stock` | `wompi.py:166-182` repone `Productos.stock` para ítems `'Pendiente de Empaque'`, borra `ReservaFecha` y marca `'Reembolso'`/`'Reembolsado'` | **AC4** / Compuerta 3 |
| **P0-05** | Desfase horario `UTC` vs `America/Bogota` | `TIME_ZONE = 'America/Bogota'`, `timezone.localdate/localtime` en backend y `fechaColombia.js` en frontend | **AC5** / Compuerta 2 |
| **P0-06** | Liquidaciones/retiros rotos y multiplicador 100x | `Decimal` en `vistas_liquidacion.py`, `parseMontoRaw`/`toFixed(2)` en `liquidacion.vue`, `'Llegó'` en pendiente, métodos válidos y `escape()` XML | **AC6** / Compuerta 2 |
| **P0-07** | Carrito roto (`useCatalogo.js:135`, fechas, hidratación) | `obtenerTourPorId`, hidratación completa en `useCarrito.js`, validación fija/flexible y cupos en `detalle-paquete.vue` y `carrito.vue` | **AC6** / Compuerta 2 |
| **P0-08** | `Detalles_Venta` sin FK/constraints y crash 500 en despacho | Migración `0020_detalles_venta_fk_constraints_indices.py` (25 constraints, 12 índices en modelos) y `ExportarDespachoProveedorAPIView` corregido | **AC3** / Compuerta 2 |
| **P0-09** | Sin verificación de email ni recuperación de contraseña | `0022`, `auth_emails.py`, 4 endpoints en `views.py`/`urls.py`, vistas Vue y `AuthVerificationAndRecoveryTests` | **AC7** / Compuerta 2 |
| **P0-10** | Links legales muertos, RNT ficticio, KPIs demo, mock RUES | `ConfigLegalView`, `terminos.vue`, `privacidad.vue`, `CORPORATE_*` sin `12345`, política unificada, retiro de `VerificarCredenciales` y KPIs demo | **AC7** / Compuerta 2 |
| **P0-11** | Secretos históricos (`fce7974`, `e99c488`), `db.sqlite3`, scripts | `.gitignore`, `.dockerignore`, borrado en working tree, `rotacion-y-purga-secretos.md`, `despliegue-y-operacion.md` | **AC1** / Compuerta 1 |
| **P0-12** | `STATICFILES_STORAGE` obsoleto, Gunicorn 1 worker, PG `5433` | `STORAGES`, `collectstatic`, 3 workers + `--timeout 120` + `appuser` + `HEALTHCHECK`, `db` sin puertos en red interna y servicio `backup` | **AC2** / Compuertas 2 y 4 |
| **P1-01** | 4 enlaces rotos, sin 404 ni `meta.roles` completo | `NotFound.vue` (`/:pathMatch(.*)*`), enlaces corregidos en `header.vue`, `home.vue`, `feedback-experiencia.vue`, `VentasProveedor.vue` y `meta.roles` en 20 rutas | **AC8** / Compuerta 2 |
| **P1-02** | Contratos `VistaPerfilPublico`, `catalogo`, `VentasProveedor`, feedback | Paginación en `VistaPerfilPublico.vue` y `useCatalogo.js`, transiciones/envío en `VentasProveedor.vue`, `IsComprador` y calificaciones en `DetalleFeedbackView` | **AC8** / Compuerta 2 |
| **P1-03** | Uploads/CSV/XLSX/ZIP sin magic bytes ni cotas | `uploads.py` (`validar_archivo_imagen`, `validar_xlsx_zip_seguro`), límites CSV/XLSX y streaming acotado en `DescargarEvidenciasZipView` | **AC8** / Compuerta 2 |
| **P1-04** | Postventa sin ventana ni reglas, `DashboardKPIsView` 500 | `0023_detalles_venta_entregado_en.py`, ventana de 5 días hábiles, `DetalleFeedbackView` solo pagados/entregados, validación de query params en KPIs | **AC8** / Compuerta 2 |
| **P1-05** | Throttles con `REMOTE_ADDR`, `nginx.conf`, Dockerfiles | `_TRUSTED_PROXY_NETWORKS`, `AuthEmailThrottle`/`RegistroThrottle`/`TokenRefreshThrottle`/`AdminLoginThrottle`, cabeceras CSP/HSTS/`nginx.conf`, `npm ci` + `USER nginx` | **AC8** / Compuerta 2 |
| **P1-06** | `deploy.yml` en rama temporal, sin backup ni seeds completos | `deploy.yml` solo desde `main` con acciones fijadas por SHA, `pre_deploy_*.dump`, 5 comandos `seed_*` idempotentes y `seed_categorias_productos.py` seguro | **AC8** / Compuerta 2 |
| **P1-07** | `CASCADE` vs `PROTECT`, índices faltantes y pooling PG | `on_delete=PROTECT` en `0020`, 12 índices y 25 constraints, `CONN_MAX_AGE`/`CONN_HEALTH_CHECKS`/timeouts en `settings.py` | **AC3, AC8** / Compuerta 2 |
| **P1-08** | Brechas de cobertura y tests fallando con `DEBUG=false` | `autenticacion/tests.py` ampliado a 194 métodos en 22 clases (incluye `DeploySecuritySettingsTests` con `DEBUG=false` y suites de regresión M1–M6) | **AC8, AC9** / Compuerta 2 |
| **P1-09** | `README.md` y `.env.example` obsoletos sin runbooks | `README.md` y `.env.example` actualizados; guías en `despliegue-y-operacion.md`, `seguridad-implementada.md`, `rotacion-y-purga-secretos.md`, `certificacion-produccion.md` | **AC8, AC9** / Compuertas 1–4 |
| **P1-10** | Errores silenciados en UI, cifras estáticas/ETA simulado | Superficies de error y reintento en componentes Vue; retiro de cifras/claims simulados en vistas públicas y dashboard | **AC8** / Compuerta 2 |

---

## 3. Registro de Validaciones Ejecutadas vs. Diferidas

### 3.1 Validaciones locales ejecutadas en el host

Entorno observado en el host de auditoría: `Python 3.14.10`, `git`, `PyYAML`, `Pillow`. No están instalados en este host `django`, `djangorestframework`, `psycopg`/`psycopg2`, `node`, `npm`, `docker`, `psql` ni `nginx`.

| # | Validación ejecutada | Comando | Resultado observado |
|---|---|---|---|
| 1 | Integridad de rama `main` y rama activa | `git rev-parse main && git branch --show-current` | `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` / `docs/mej-005-pagos` (exit `0`) |
| 2 | Consistencia de versionamiento (`VERSION`, `CHANGELOG.md`, `package.json`, `README.md`) | `python3 scripts/versionamiento.py check` | `Versión consistente: 5.28.1` (exit `0`) |
| 3 | Pruebas unitarias de versionamiento | `python3 -m unittest discover -s tests -v` | `Ran 22 tests` / `OK` (exit `0`) |
| 4 | Análisis sintáctico AST de todo el código Python | Parseo `ast.parse` sobre todos los `.py` del repo (excluyendo `.git`/`.agents`) | `PYTHON_AST: checked=80 errors=0` (exit `0`) |
| 5 | Validación de sintaxis YAML (`docker-compose.yml` y 3 workflows) | `yaml.safe_load` sobre `.yml` del repositorio | `YAML_PARSE: checked=4 errors=0` (exit `0`) |
| 6 | Inventario AST de pruebas backend | Conteo AST de clases y métodos `test_*` en `autenticacion/tests.py` | `TESTS_PY_INVENTORY: classes=22 test_methods=194` |
| 7 | Auditoría estática de SFCs, imports y rutas estáticas en `frontend_project/src/` | Script Python sobre `*.vue`, `*.js` y `router/index.js` | `VUE_SFC: vue_files=67 js_files=25 sfc_issues=6 import_errors=0` (los 6 corresponden a SFCs Vue 3 solo-template sin `<script>`: `WelcomeItem.vue` y `components/icons/Icon*.vue`); `STATIC_LINKS: total=115 unmatched=0` (ocurrencias literales `to=`, `router.push(` y `path:` en `*.vue`/`*.js` fuera de `router/index.js`; `89` excluyendo `path:`) |
| 8 | Comprobación de comandos Django en este host | `python3 manage.py check` | Bloqueado por ausencia de Django en el host (`ModuleNotFoundError: No module named 'django'` / `ImportError: Couldn't import Django.`, exit `1`) |

### 3.2 Validaciones diferidas a CI / Staging / Docker (obligatorias antes de operar)

Las siguientes validaciones requieren el entorno completo (`Python 3.12`, `PostgreSQL 16` y `Node 24` en `.github/workflows/deploy.yml`; `python:3.12-slim`, `postgres:15-alpine`, `node:22-slim` y `nginx:alpine` en `docker-compose.yml` y Dockerfiles), además de un archivo `.env` válido (`SECRET_KEY` >= 50 caracteres y variables PostgreSQL requeridas por `amazoniaviva/settings.py:42-45` y `env_file` en `docker-compose.yml`) y la red externa `proxy-network` (`docker network create proxy-network`, requerida por `docker-compose.yml:199-200`). En un entorno de staging nuevo, ejecutar previamente `migrate --noinput` y los 5 comandos `seed_*` (`seed_groups`, `seed_actividades`, `seed_estandar_paquetes`, `seed_categorias_paquetes`, `seed_categorias_productos`, `.github/workflows/deploy.yml:189-195`):

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
DEBUG=false python manage.py check --deploy --tag security --fail-level WARNING
python manage.py test autenticacion --noinput
cd frontend_project && npm ci && npm run build
docker compose config -q
docker compose build
docker compose run --rm --no-deps --entrypoint nginx frontend -t
```

---

## 4. Lista de Verificación Obligatoria Pre-Activación (4 Compuertas)

**Ninguna de las variables `CHECKOUT_MODE=pending` o `ALLOW_WITHDRAWALS=true` puede habilitarse hasta completar y firmar las 4 compuertas siguientes:**

### Compuerta 1 — Higiene de Índice Git en Host + Rotación y Purga Externa de Secretos (`AC1` / `P0-11`)
- [ ] Ejecutar en el host (fuera de sandbox read-only) la limpieza de `.git/index` en `docs/mej-005-pagos`:
  ```bash
  git rm --cached db.sqlite3 \
    amazoniaviva/__pycache__/__init__.cpython-312.pyc \
    amazoniaviva/__pycache__/urls.cpython-312.pyc \
    amazoniaviva/__pycache__/wsgi.cpython-312.pyc 2>/dev/null || true
  git add -u
  ```
- [ ] **Criterio de aprobación**: el comando siguiente devuelve **salida vacía (0 filas)**:
  ```bash
  git ls-files db.sqlite3 create_test_users.py create_test_products.py \
    update_test_products.py enrich_extra_attributes.py temp_views_0891f6b.py \
    scratch autenticacion/management/commands/reservar_hoy.py 'amazoniaviva/__pycache__/*.pyc'
  ```
- [ ] Confirmar `git rev-parse main` intacto hasta aprobar PR/merge hacia `main`.
- [ ] Ejecutar rotación externa de credenciales comprometidas históricamente (Cloudinary, PostgreSQL, SMTP, `SECRET_KEY` + `python manage.py invalidar_sesiones`, SSH VPS, GitHub Secrets, Docker Hub y llaves Wompi) y programar/ejecutar la purga con `git-filter-repo` en clon `--mirror` durante ventana de mantenimiento para `fce7974` y `e99c488` conforme a [rotacion-y-purga-secretos.md](rotacion-y-purga-secretos.md).

### Compuerta 2 — Validación Completa en CI / Staging (`AC2`, `AC3`, `AC5`–`AC8`)
- [ ] Ejecutar en `.github/workflows/deploy.yml` (job `verify` con Python `3.12`, PostgreSQL `16`, Node `24`) y en staging Docker todos los comandos diferidos de la Sección 3.2 con código de salida `0` (`194` pruebas en `autenticacion/tests.py`, `22` en `tests/test_versionamiento.py`, `collectstatic` y `npm ci && npm run build`).
- [ ] Verificar cabeceras TLS/seguridad desde fuera del VPS (`curl -I https://amazoniaviva.adsoproject.dev/` y `curl -I https://apiamazoniaviva.workingdevs.tech/api/config/legal/`): confirmar `Strict-Transport-Security`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY` y `Content-Security-Policy`.
- [ ] Confirmar salud de contenedores (`docker compose ps` con los 5 servicios `healthy`), ejecución periódica de `expirar_pedidos` y `/tmp/scheduler.heartbeat` actualizado en `scheduler`.
- [ ] Verificar envío real de correo SMTP (verificación de correo en registro y recuperación de contraseña, confirmando en `.env` `FRONTEND_URL=https://amazoniaviva.adsoproject.dev` y `EMAIL_VERIFICATION_REQUIRED=true` en lugar del valor local de `.env.example:42`).
- [ ] Verificar los datos legales corporativos reales en ambas capas: en el `.env` de runtime del backend (`CORPORATE_LEGAL_NAME`, `CORPORATE_NIT`, `CORPORATE_RNT`, `CORPORATE_SUPPORT_EMAIL`, `CORPORATE_PRIVACY_EMAIL`, `CORPORATE_SUPPORT_PHONE`, `CORPORATE_CITY`, las 7 variables leídas por `amazoniaviva/settings.py:56-62`) y en los `ARG` de build-time del frontend configurados como GitHub Repository Variables `vars.VITE_*` (`VITE_API_URL`, `VITE_CORPORATE_LEGAL_NAME`, `VITE_CORPORATE_NIT`, `VITE_CORPORATE_RNT`, `VITE_SUPPORT_EMAIL`, `VITE_PRIVACY_EMAIL`, `VITE_SUPPORT_PHONE`, `VITE_CORPORATE_CITY` y `VITE_SOCIAL_*`, inyectados en `frontend_project/Dockerfile:8-30` desde `.github/workflows/deploy.yml:138-148`, ya que el servicio `frontend` en `docker-compose.yml` no monta `.env` en runtime), confirmando su respuesta en `GET /api/config/legal/`, `/terminos` y `/privacidad`.
- [ ] Ejecutar auditoría de integridad operativa:
  ```bash
  docker compose exec -T backend python manage.py auditar_operaciones
  ```

### Compuerta 3 — Verificación E2E Obligatoria en Wompi Sandbox (5 Escenarios) (`AC4`)
Sobre base de datos aislada de staging con `PAYMENT_PROVIDER=wompi`, `CHECKOUT_MODE=pending` y `WOMPI_ENVIRONMENT=test` (ver detalle en [despliegue-y-operacion.md](despliegue-y-operacion.md#6-compuerta-obligatoria-checklist-e2e-en-wompi-sandbox)):
- [ ] **Escenario 1 (`APPROVED`)**: pedido mixto (producto físico con `envio` + tour); carrito conservado en `Pendiente`, webhook `200`, transición a `Simulado` (en prod `Pagado`), carrito limpiado, confirmación en `/pago` y `Venta.envio_*` persistido.
- [ ] **Escenario 2 (`DECLINED` / `ERROR`)**: webhook libera `Productos.stock` y elimina `ReservaFecha`, marca `estado_pago='Fallido'`, frontend conserva carrito para reintento y no muestra modal de éxito.
- [ ] **Escenario 3 (`expirar_pedidos`)**: pedido `Pendiente` con `vence_en <= now` es expirado a `Fallido` por `scheduler` (cada 60s), liberando stock y cupos.
- [ ] **Escenario 4 (`VOIDED`)**: evento `VOIDED` verificado sobre compra aprobada excluye respaldo de `/api/liquidacion/saldos/`, repone `Productos.stock`, elimina `ReservaFecha` y marca `'Reembolso'` en tours y `'Reembolsado'` en productos.
- [ ] **Escenario 5 (`Revision`)**: aprobación tardía sobre pedido ya expirado a `Fallido` queda marcada en `Revision` sin volver a descontar inventario ni sumar saldo liquidable.

### Compuerta 4 — Simulacro de Respaldo y Restauración (`pg_dump` + `pg_restore`) (`AC2`)
Ver procedimiento en [despliegue-y-operacion.md](despliegue-y-operacion.md#4-respaldo-automático-pg_dump-y-simulacro-de-restauración):
- [ ] Antes de ejecutar en el host los comandos `docker compose exec -T db psql -U "$POSTGRES_USER" ...` (`documentacion/despliegue-y-operacion.md:86-92`), cargar `.env` en el shell del host (`set -a; . ./.env; set +a`) o invocar `psql` dentro de `sh -c '...'` usando el entorno del contenedor (`\$POSTGRES_USER`) para que `"$POSTGRES_USER"` no se expanda vacío en el host.
- [ ] Confirmar presencia de archivos `.dump` no vacíos generados por `backup` (`docker compose exec -T backup ls -lh /backups`).
- [ ] Restaurar el respaldo más reciente sobre una base aislada `amazonia_restore_drill` con `pg_restore --no-owner --no-privileges` (código de salida `0`).
- [ ] Verificar presencia de tablas (`\dt`) y conteos consistentes en `autenticacion_venta`, `autenticacion_detalles_venta` y `autenticacion_productos`.
- [ ] Eliminar la base temporal (`DROP DATABASE amazonia_restore_drill;`) y registrar fecha y operador responsable.

---

## 5. Secuencia Controlada de Activación y Rollback

### 5.1 Progresión controlada en `.env` (únicamente tras firmar Compuertas 1–4)

1. Mantener durante el primer despliegue `CHECKOUT_MODE=disabled`, `ALLOW_WITHDRAWALS=false` y `PAYMENT_PROVIDER=none` (valores por defecto de `.env.example:55-58`) y validar salud general y Compuertas 2–4.
2. Configurar credenciales reales de comercio Wompi de producción (`WOMPI_ENVIRONMENT=prod`, `WOMPI_PUBLIC_KEY`, `WOMPI_PRIVATE_KEY`, `WOMPI_INTEGRITY_SECRET`, `WOMPI_EVENTS_SECRET`, `WOMPI_REDIRECT_URL=https://amazoniaviva.adsoproject.dev/pago`) y registrar el webhook `https://apiamazoniaviva.workingdevs.tech/api/pagos/wompi/webhook/` en el dashboard de Wompi.
3. Activar el proveedor de pagos y las compras manteniendo retiros bloqueados:
   - Fijar `PAYMENT_PROVIDER=wompi`, `CHECKOUT_MODE=pending` y `ALLOW_WITHDRAWALS=false` en `.env` (sin `PAYMENT_PROVIDER=wompi`, `autenticacion/compras.py:184` guarda `ambiente_pago=''`, `checkout_url` queda en `None` y `autenticacion/wompi.py:25` responde `503 WompiUnavailable`).
   - Recrear servicios (`docker compose restart` no recarga `env_file`):
     ```bash
     docker compose up -d --no-build --force-recreate --no-deps backend scheduler
     ```
4. Ejecutar reconciliación financiera previa a retiros (`docker compose exec -T backend python manage.py auditar_operaciones` y verificación de ventas/retiros históricos con respaldo real).
5. Habilitar retiros:
   - Fijar `ALLOW_WITHDRAWALS=true` en `.env`.
   - Recrear servicios:
     ```bash
     docker compose up -d --no-build --force-recreate --no-deps backend scheduler
     ```

### 5.2 Reversión de emergencia (Rollback)

Ante cualquier anomalía financiera o de seguridad en producción, fijar inmediatamente `CHECKOUT_MODE=disabled` y `ALLOW_WITHDRAWALS=false` en `.env` (y `PAYMENT_PROVIDER=none` si el incidente requiere suspender también `/api/pagos/wompi/webhook/` y la generación de `checkout_url` devolviendo `503` para que Wompi reintente tras mitigar el incidente), recrear `backend` (`docker compose up -d --no-build --force-recreate --no-deps backend`) y ejecutar el procedimiento completo de reversión de código, restauración de `pre_deploy_*.dump`, `invalidar_sesiones` y `auditar_operaciones` documentado en la [Sección 7 de despliegue-y-operacion.md](despliegue-y-operacion.md#7-procedimiento-de-reversión-rollback-e-incidentes).
