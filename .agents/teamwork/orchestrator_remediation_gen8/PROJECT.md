# Project: Amazonia Viva — Producción Readiness Remediation (`v5.28.1`)

- **Working Branch**: `docs/mej-005-pagos` (base `5a6ba920cc6c105ab851c0b534e17f3736f7ae8`)
- **Protected Branch (`DO NOT TOUCH`)**: `main` @ `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (`v5.28.1`)
- **Authoritative Request**: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/ORIGINAL_REQUEST.md`

## Architecture & Code Layout
- **Backend**: Django 6.0.2 + DRF + SimpleJWT + Cloudinary + ReportLab/OpenPyXL in repo root (`amazoniaviva/`, `autenticacion/`).
- **Frontend**: Vue 3 + Vite + Tailwind + Leaflet PWA in `frontend_project/src/`.
- **Infra/CI/Docs**: `amazoniaviva/Dockerfile`, `frontend_project/Dockerfile`, `frontend_project/nginx.conf`, `docker-compose.yml`, `.github/workflows/deploy.yml`, `.gitignore`, `.dockerignore`, `.env.example`, `README.md`, `documentacion/`.
- **Tests**: `autenticacion/tests.py`, `tests/test_versionamiento.py`.
- **Migrations**: `autenticacion/migrations/0001_initial.py` .. `0023_detalles_venta_entregado_en.py`.

## Feature Inventory (Complete Remediation Mapping)

| # | Item / ID | Description | Milestone | Source |
|---|---|---|---|---|
| 1 | `P0-11` | Untrack `db.sqlite3` & test scripts, `.gitignore`/`.dockerignore`, rotation/purge guide for `fce7974`/`e99c488` without altering `main` | `M1_infra_secrets` | R1 / AC1 |
| 2 | `P0-12` + `P0-03` (infra) | `STORAGES`, `collectstatic`, Gunicorn `workers`/`--timeout`/non-root `USER`/`HEALTHCHECK`, `docker-compose.yml` closed `5433`, `pg_dump`, 1-min `expirar_pedidos` | `M1_infra_secrets` | R1 / AC2 |
| 3 | `P0-08` + `P1-07` | `Detalles_Venta` FKs/indexes/`CheckConstraint`s/`UniqueConstraint`s, `DATABASES` pooling, `ExportarDespachoProveedorAPIView` fix | `M2_data_detalles_venta` | R1 / AC3 |
| 4 | `P0-01` | `Venta` shipping fields (`0021`), validate/save in `CompraSerializer`/`compras.py`, send from `pago.vue` | `M3_checkout_wompi_tz` | R2 / AC4 |
| 5 | `P0-02` | Preserve cart until Wompi confirmation/retry, distinguish `Fallido` vs `Pagado` | `M3_checkout_wompi_tz` | R2 / AC4 |
| 6 | `P0-03` (queries) | Filter `venta__estado_pago='Pagado'` in listings, manifests, and `DashboardKPIsView` | `M3_checkout_wompi_tz` | R2 / AC4 |
| 7 | `P0-04` | Restore `Productos.stock` on `VOIDED` and set `'Reembolso'`/`'Reembolsado'` | `M3_checkout_wompi_tz` | R2 / AC4 |
| 8 | `P0-05` | Unify `TIME_ZONE = 'America/Bogota'` across settings & date calculations | `M3_checkout_wompi_tz` | R2 / AC5 |
| 9 | `P0-06` | Fix `liquidacion.vue` + `vistas_liquidacion.py` (100x bug, `'Llegó'`, methods, pagination, XML escape) | `M4_liquidacion_catalogo_carrito` | R2 / AC6 |
| 10 | `P0-07` | Fix `useCatalogo.js:135`, `detalle-paquete.vue`, `useCarrito.js`, `carrito.vue` | `M4_liquidacion_catalogo_carrito` | R2 / AC6 |
| 11 | `P0-09` | Email verification & password reset flows + automated tests | `M5_auth_legal_mocks` | R2 / AC7 |
| 12 | `P0-10` | Remove mock `VerificarCredenciales` & `dashboard.vue` demo KPIs, add T&C & Privacy pages, configurable RNT, unified cancellation policy | `M5_auth_legal_mocks` | R2 / AC7 |
| 13 | `P1-02` (backend) + `P1-03`..`P1-06` + `P1-08` + `P1-09` + M1-M5 notes | `DetalleFeedbackView`, upload/ZIP/Excel hardening, `DashboardKPIsView`, `0023` postventa return window, `CredentialsThrottle` & auth throttles, `nginx.conf`, `frontend_project/Dockerfile`, `deploy.yml` (`main`), `seed_categorias_productos.py`, `tests.py` (`DEBUG=false` + new suites; I2/I3 fixes in `tests.py`, `throttles.py`, `views_productos.py`, `views.py`, `frontend_project/Dockerfile`), docs | `M6a_p1_backend_ops` | R3 / AC8-9 |
| 14 | `P1-01` + `P1-02` (frontend) + `P1-10` + M3-M5 notes | Broken links, 404 route, `safeRedirect.js`, `meta.roles`, `VistaPerfilPublico.vue`, `VentasProveedor.vue`, `GestionReservas.vue`, `catalogo.vue`, `useCatalogo.js`, error surfacing, A11y, simulated claims removal, M3-M5 carry-forwards | `M6b_p1_frontend` | R3 / AC8 |
| 15 | Certificación | Execute all runnable validations, verify `main` untouched (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`), verify AC1–AC9, document CI/staging, host `git rm --cached`, Wompi Sandbox E2E, and backup/restore drill checklist before enabling `CHECKOUT_MODE`/`ALLOW_WITHDRAWALS` | `M7_validation_certification` | R3 / AC9 |

## Milestones

| # | Name | Scope | Dependencies | Status |
|---|---|---|---|---|
| 1 | `M1_infra_secrets` | Oleada 1: `P0-11`, `P0-12`, `P0-03` infra | none | `DONE` (Gate PASS in `orchestrator_remediation_gen2/GATE_STATUS.md`) |
| 2 | `M2_data_detalles_venta` | Oleada 1: `P0-08`, `P1-07` | `M1_infra_secrets` | `DONE` (Gate PASS in `orchestrator_remediation_gen3/GATE_STATUS.md`) |
| 3 | `M3_checkout_wompi_tz` | Oleada 2: `P0-01`..`P0-05` | `M2_data_detalles_venta` | `DONE` (Gate PASS in `orchestrator_remediation_gen4/GATE_STATUS.md`) |
| 4 | `M4_liquidacion_catalogo_carrito` | Oleada 2: `P0-06`, `P0-07` | `M3_checkout_wompi_tz` | `DONE` (Gate PASS in `orchestrator_remediation_gen5/GATE_STATUS.md`) |
| 5 | `M5_auth_legal_mocks` | Oleada 2: `P0-09`, `P0-10` | `M4_liquidacion_catalogo_carrito` | `DONE` (Gate PASS in `orchestrator_remediation_gen6/GATE_STATUS.md`) |
| 6 | `M6a_p1_backend_ops` | Oleada 3: Backend/Ops/CI/Tests/Docs `P1` + I2/I3 fixes | `M5_auth_legal_mocks` | `DONE` (Gate PASS in `orchestrator_remediation_gen8/GATE_STATUS.md`) |
| 7 | `M6b_p1_frontend` | Oleada 3: Frontend `P1` (`frontend_project/src/**`, `index.html`) | `M5_auth_legal_mocks` | `DONE` (Gate PASS in `orchestrator_remediation_gen7/GATE_STATUS.md`) |
| 8 | `M7_validation_certification` | Oleada 3: Final checks & certification report | `M6a_p1_backend_ops`, `M6b_p1_frontend` | `IN_PROGRESS` (Iteration 1) |

## Interface Contracts
- Inherited unchanged from `orchestrator_remediation_gen7/PROJECT.md`.
- `M6a` owns: `autenticacion/**`, `amazoniaviva/**`, `frontend_project/Dockerfile`, `frontend_project/nginx.conf`, `.github/**`, `README.md`, `.env.example`, `documentacion/**`, `scripts/**`, `tests/**`.
- `M6b` owns: `frontend_project/src/**`, `frontend_project/index.html`, `frontend_project/vite.config.js`, `frontend_project/public/**`.
- `M7` owns: certification documentation (`documentacion/certificacion-produccion.md` if created) and final verification report; minor non-blocking doc sync (`documentacion/seguridad-implementada.md:32`) if appropriate.
