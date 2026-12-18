# Project: Amazonia Viva — Producción Readiness Remediation (`v5.28.1`)

- **Working Branch**: `docs/mej-005-pagos` (base `5a6ba920cc6c105ab851c0b534e17f3736f7ae8`)
- **Protected Branch (`DO NOT TOUCH`)**: `main` @ `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (`v5.28.1`)
- **Authoritative Request**: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/ORIGINAL_REQUEST.md`

## Architecture & Code Layout
- **Backend**: Django 6.0.2 + DRF + SimpleJWT + Cloudinary + ReportLab/OpenPyXL in repo root (`amazoniaviva/`, `autenticacion/`).
- **Frontend**: Vue 3 + Vite + Tailwind + Leaflet PWA in `frontend_project/src/`.
- **Infra/CI/Docs**: `amazoniaviva/Dockerfile`, `frontend_project/Dockerfile`, `frontend_project/nginx.conf`, `docker-compose.yml`, `.github/workflows/deploy.yml`, `.gitignore`, `.dockerignore`, `.env.example`, `README.md`, `documentacion/`.
- **Tests**: `autenticacion/tests.py`, `tests/test_versionamiento.py`.
- **Migrations**: `autenticacion/migrations/0001_initial.py` .. `0020_detalles_venta_fk_constraints_indices.py` (subsequent migrations `0021+` strictly serialized across `M3` -> `M5`).

## Feature Inventory (Complete Remediation Mapping)

| # | Item / ID | Description | Milestone | Source |
|---|---|---|---|---|
| 1 | `P0-11` | Untrack `db.sqlite3`, `create_test_users.py`, `create_test_products.py`, `update_test_products.py`, `enrich_extra_attributes.py`, `reservar_hoy.py` (+ update `ReservarHoyCommandTests`), `temp_views_0891f6b.py`, `scratch/`; exclude from `.gitignore` & `.dockerignore`; document credential rotation & `git-filter-repo` purge guide for `fce7974`/`e99c488` without altering `main` | `M1_infra_secrets` | R1 / AC1 |
| 2 | `P0-12` + `P0-03` (infra) | Migrate `amazoniaviva/settings.py` to `STORAGES` (remove `STATICFILES_STORAGE`/`DEFAULT_FILE_STORAGE`); `amazoniaviva/Dockerfile` (`collectstatic`, multi-worker Gunicorn, `--timeout`, non-root `USER`, `HEALTHCHECK`); `docker-compose.yml` (remove `5433:5432`, internal network, `HEALTHCHECK`, `depends_on`, automated `pg_dump` backup, 1-min `expirar_pedidos` scheduler) | `M1_infra_secrets` | R1 / AC2 |
| 3 | `P0-08` + `P1-07` | Migrate `Detalles_Venta.producto`/`paquete` to `ForeignKey`, add DB indexes & `CheckConstraint` (`stock >= 0`, `cantidad > 0`, montos `>= 0`), `UniqueConstraint` on `Favoritos` & `ExperienciaCalificacion`, resolve `on_delete` conflicts, `DATABASES` pooling/timeouts, fix `ExportarDespachoProveedorAPIView` (`FieldError` + XML escape) | `M2_data_detalles_venta` | R1 / AC3 |
| 4 | `P0-01` | Add shipping fields to `Venta` (+ migration), validate/save in `CompraSerializer`/`compras.py` & dispatch views, send from `pago.vue` | `M3_checkout_wompi_tz` | R2 / AC4 |
| 5 | `P0-02` | Preserve cart until Wompi payment confirmation (or allow retry), distinguish `Fallido` vs `Pagado` in `pago.vue` (no green success modal on failure, visible error, safe JSON.parse, button guards) | `M3_checkout_wompi_tz` | R2 / AC4 |
| 6 | `P0-03` (queries) | Filter `venta__estado_pago='Pagado'` in `MisReservasView`, `MisProductosTuristaView`, `GestionLogistica*`, `ExportarManifiestoBase`, and `DashboardKPIsView` | `M3_checkout_wompi_tz` | R2 / AC4 |
| 7 | `P0-04` | Restore `Productos.stock` on Wompi `VOIDED` in `wompi.py` and set `'Reembolso'` for package details vs `'Reembolsado'` for product details | `M3_checkout_wompi_tz` | R2 / AC4 |
| 8 | `P0-05` | Unify `TIME_ZONE = 'America/Bogota'` in `settings.py` and date calculations in `compras.py`, `operaciones_pedidos.py`, `models.py`, `views.py` | `M3_checkout_wompi_tz` | R2 / AC5 |
| 9 | `P0-06` | Fix `liquidacion.vue` (decimal 100x bug, required fields `numero`/`cuenta`/`titular`, response keys `retiros_realizados`/`.error`/`.estimado`, validation) & `vistas_liquidacion.py` (exclude `'Llegó'`, align methods without `'pse'`, `nombre_empresa`, pagination bounds `<=0`/non-int, XML escape) | `M4_liquidacion_catalogo_carrito` | R2 / AC6 |
| 10 | `P0-07` | Fix `useCatalogo.js:135` (`itemsCarrito` destructured), `detalle-paquete.vue` + backend flexible date handling, `useCarrito.js` (`stock` hydration, per-user cart isolation via `email` saved in `login.vue`/`signup.vue`), `carrito.vue` (`+7` days only for `flexible`, stock limit checks) | `M4_liquidacion_catalogo_carrito` | R2 / AC6 |
| 11 | `P0-09` | Implement email verification on registration (token/code via `send_mail`, endpoints + UI) & password recovery/reset flow (endpoints + UI + login link) with automated tests | `M5_auth_legal_mocks` | R2 / AC7 |
| 12 | `P0-10` | Remove mock `VerificarCredenciales` (`time.sleep(2)` + `datos_gobierno.json`) & `(Simulación)` UI, remove demo fallback KPIs in `dashboard.vue`, add real T&C (`/terminos`) and Privacy (`/privacidad`, Ley 1581) pages + `signup.vue` checkbox + `footer.vue` links, replace `RNT No. 12345` with configurable setting, unify cancellation policy across backend & frontend | `M5_auth_legal_mocks` | R2 / AC7 |
| 13 | `P1-02` (backend) + `P1-03`..`P1-06` + `P1-08` + `P1-09` | `DetalleFeedbackView` (`IsComprador`, paid/completed check, avoid `MultipleObjectsReturned`), upload magic-byte/size validation & bounded ZIP streaming & Excel `read_only=True`/limits/MEJ-003 validation, `DashboardKPIsView` query param validation, postventa return window, `CredentialsThrottle` proxy IP & auth throttles, `nginx.conf` hardening, `frontend_project/Dockerfile` (`npm ci`, `ARG VITE_API_URL`, non-root), `deploy.yml` from `main` + backup + pinned actions + catalog seeds, `seed_categorias_productos.py` safe idempotency, fix `DEBUG=false` tests & add `expirar_pedidos`/new endpoint tests, update `README.md`, `.env.example`, runbooks | `M6a_p1_backend_ops` | R3 / AC8-9 |
| 14 | `P1-01` + `P1-02` (frontend) + `P1-10` | Fix 4 broken links (`/configuraciones`, `/auth/register`, `/mis-reservas`, `/panel/perfil-empresa`), add 404 route & view, add `meta.roles` on `/panel/compras` & `/panel/mis-productos`, `?redirect=` in router guard; fix `VistaPerfilPublico.vue` (paginated `CatalogoTours`, `https://` social links, handlers), `VentasProveedor.vue` (`Llegó`/`Rechazado` tabs & valid transitions), `catalogo.vue` backend filtering/pagination alignment; surface errors in `experiencias-dashboard.vue`, `GestionReservas.vue`, `productos.vue`, `paquetes.vue`, `MisExperiencias.vue`, accessible buttons, remove simulated `STATE_TIMELINE`/static claims | `M6b_p1_frontend` | R3 / AC8 |
| 15 | Certificación | Execute all runnable validations (`versionamiento.py check`, `test_versionamiento.py`, AST checks, Django/Vite where runtimes exist), verify `main` untouched (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`), document exact CI/staging, Wompi Sandbox E2E, and backup/restore drill checklist before enabling `CHECKOUT_MODE`/`ALLOW_WITHDRAWALS` | `M7_validation_certification` | R3 / AC9 |

## Milestones

| # | Name | Scope | Dependencies | Status |
|---|---|---|---|---|
| 1 | `M1_infra_secrets` | Oleada 1: `P0-11`, `P0-12`, `P0-03` infra (Git hygiene, rotation/purge guide, `STORAGES`, `Dockerfile`, `docker-compose.yml` DB lock-down + `pg_dump` + `expirar_pedidos` cron) | none | `DONE` (Gate PASS in `orchestrator_remediation_gen2/GATE_STATUS.md`) |
| 2 | `M2_data_detalles_venta` | Oleada 1: `P0-08`, `P1-07` (`Detalles_Venta` FKs, indexes, `CheckConstraint`, `UniqueConstraint`, `on_delete`, `DATABASES` pooling, `ExportarDespachoProveedorAPIView`) | `M1_infra_secrets` | `DONE` (Gate PASS in `orchestrator_remediation_gen3/GATE_STATUS.md`) |
| 3 | `M3_checkout_wompi_tz` | Oleada 2: `P0-01`, `P0-02`, `P0-03` queries, `P0-04`, `P0-05` (`Venta` envío, Wompi cart preservation & failure UI, `Pagado` filter, `VOIDED` stock restore, `America/Bogota`) | `M2_data_detalles_venta` | `BLOCKED: reviewer_m3_1 REQUEST_CHANGES (test_partial_cart_preserved 400 vs 201)` |
| 4 | `M4_liquidacion_catalogo_carrito` | Oleada 2: `P0-06`, `P0-07` (`liquidacion.vue` + `vistas_liquidacion.py`, `useCatalogo.js`, `useCarrito.js`, `detalle-paquete.vue`, `carrito.vue`) | `M3_checkout_wompi_tz` | `PLANNED` |
| 5 | `M5_auth_legal_mocks` | Oleada 2: `P0-09`, `P0-10` (Email verification, password reset, remove `VerificarCredenciales` mock & demo KPIs, T&C + Privacy pages, configurable RNT, unified cancellation policy) | `M4_liquidacion_catalogo_carrito` | `PLANNED` |
| 6 | `M6a_p1_backend_ops` | Oleada 3: Backend/Ops/CI/Tests/Docs `P1` (`P1-02` backend, `P1-03`..`P1-06`, `P1-08`, `P1-09`) | `M5_auth_legal_mocks` | `PLANNED` |
| 7 | `M6b_p1_frontend` | Oleada 3: Frontend `P1` (`P1-01`, `P1-02` frontend, `P1-10`) — disjoint from `M6a` (`frontend_project/src/*` only) | `M5_auth_legal_mocks` | `PLANNED` |
| 8 | `M7_validation_certification` | Oleada 3: Final checks, regression verification, `main` branch integrity verification, release readiness & pre-activation report | `M6a_p1_backend_ops`, `M6b_p1_frontend` | `PLANNED` |

## Interface Contracts

### `M1` -> `M2` -> `M3` -> `M5` (`settings.py`, `models.py`, `migrations/`)
- `M1` migrates `amazoniaviva/settings.py` to `STORAGES` (`default`: `cloudinary_storage.storage.MediaCloudinaryStorage` or compatible, `staticfiles`: `whitenoise.storage.CompressedManifestStaticFilesStorage`).
- `M2` owns migration `0020_*` (`Detalles_Venta.producto`/`paquete` FKs, indexes, `CheckConstraint`s, `UniqueConstraint`s) and `DATABASES` pooling/timeouts in `settings.py`.
- `M3` owns migration `0021_*` (`Venta` shipping fields: `envio_nombre`, `envio_telefono`, `envio_direccion`, `envio_apto`, `envio_ciudad`) and `TIME_ZONE = 'America/Bogota'` in `settings.py`.
- `M5` owns migration `0022_*` (email verification & password reset fields/tokens if model-backed).

### `M3` (`Venta` Shipping & Wompi Cart)
- `POST /api/venta/procesar/` accepts optional `envio: { nombre, telefono, direccion, apto, ciudad }`, required whenever `items` contain any physical product (`producto` item).
- `procesar_compra` preserves cart `Items` while `estado_pago == 'Pendiente'` (or clears only upon `Pagado`/`Simulado` confirmation in `wompi.py` / `compras.py`) so failed/abandoned Wompi attempts do not destroy the user's cart; `pago.vue` keeps local cart until `Pagado`/`Simulado` is confirmed.

### `M4` (`Liquidación` & `Carrito`)
- `liquidacion.vue` sends raw numeric decimal `monto`, required `banco`/`tipo_cuenta`/`numero`/`titular` for bank transfer and `cuenta`/`titular` for `nequi`/`daviplata`. `vistas_liquidacion.py` excludes `'Llegó'` from available balance (`estados_disponibles = ['Entregado', 'Realizado', 'Completado']`) and excludes `'pse'` from available methods.
- `login.vue` and `signup.vue` persist `email` in `localStorage`; `useCarrito.js` hydrates `stock` from `GET /api/carrito/`.

### `M5` (`Auth`, `Mocks`, `Legal`, `Cancellation`)
- Email verification & password reset endpoints under `/api/` (with `CredentialsThrottle` or dedicated rate limits) and Vue routes (`/auth/verificar-email`, `/auth/recuperar-password`, `/auth/restablecer-password`).
- Legal routes `/terminos` and `/privacidad` linked from `footer.vue` and `signup.vue` checkbox.
- Unified cancellation policy: Frontend copy (`detalle-paquete.vue`, `carrito.vue`, `pago.vue`, `mis-reservas.vue`, `/terminos`) and backend enforcement (`operaciones_pedidos.py`, `views.py`) must match 100% with zero 24h false claims.

### `M6a` & `M6b` (Disjoint Ownership in Wave 3)
- `M6a` owns: `autenticacion/**`, `amazoniaviva/**`, `frontend_project/Dockerfile`, `frontend_project/nginx.conf`, `.github/**`, `README.md`, `.env.example`, `documentacion/**`, `scripts/**`, `tests/**`.
- `M6b` owns: `frontend_project/src/**`, `frontend_project/index.html`, `frontend_project/vite.config.js`, `frontend_project/public/**`.
- `M6b` aligns with `M6a` contracts: `DetalleFeedbackView` accepts `IsComprador` (`IsTurista | IsAgencia` for products); `CatalogoTours` supports server-side filter/search query params alongside pagination.
