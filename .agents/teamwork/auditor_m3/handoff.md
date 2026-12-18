# Forensic Audit Report & Handoff — `auditor_m3` (`M3_checkout_wompi_tz`)

**Work Product**: `M3_checkout_wompi_tz` (`P0-01`..`P0-05`) on branch `docs/mej-005-pagos`  
**Profile**: General Project (2-Phase Forensic Verification; `Integrity mode: development` per `ORIGINAL_REQUEST.md`)  
**Verdict**: **CLEAN**

---

## 1. Observation

### 1.1 Git, Version, Runtime & Pre-populated Artifact Checks
Executed directly in `/home/patrick/Documentos/Proyectos/Amazonia-Viva`:
1. `git rev-parse --abbrev-ref HEAD`: `docs/mej-005-pagos` (exit 0).
2. `git rev-parse main`: `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (untouched; exit 0).
3. `python3 scripts/versionamiento.py check`: `Versión consistente: 5.28.1` (exit 0).
4. `python3 -m unittest discover -s tests -v`: `Ran 22 tests in 6.271s — OK` (exit 0).
5. `which python3 node npm django-admin` & `python3 -c "import django"`: `/usr/bin/python3` present; `node`, `npm`, `django-admin`, and Python `django` (`ModuleNotFoundError: No module named 'django'`) are absent from the host. Neither `worker_m3_backend_r3` nor `worker_m3_frontend_r3` fabricated Django or Vite outputs; both reported the missing runtimes accurately.
6. Pre-populated artifact scan (`find . -maxdepth 4 \( -name '*.log' -o -name '*result*' -o -name '*output*' \) -not -path './.git/*' -not -path './.agents/*' -not -path './frontend_project/node_modules/*'`): empty output (exit 0).
7. Independent syntax/structural verification:
   - `ast.parse` on all 72 `.py` files in `amazoniaviva/` and `autenticacion/`: `AST OK: 72 Python files` (exit 0).
   - HTML `<template>` tag balance check on `carrito.vue`, `detalle-paquete.vue`, `mis-productos.vue`, `mis-reservas.vue`, `pago.vue`: `TEMPLATE OK` on all 5 files (exit 0).

### 1.2 Phase 1 Forensic Inspection (`P0-01`..`P0-05`)
1. **`P0-01` Shipping Persistence & Exposure (`envio`)**:
   - `autenticacion/models.py:491-495` & `autenticacion/migrations/0021_venta_envio_campos.py:8-37`: `Venta` defines `envio_nombre` (150), `envio_telefono` (30), `envio_direccion` (255), `envio_apto` (120), `envio_ciudad` (100) (`blank=True, default=''`), chained cleanly on `0020_detalles_venta_fk_constraints_indices`.
   - `autenticacion/schemas.py:12-24`: `EnvioCompraSerializer` validates lengths; `CompraSerializer` includes `envio = EnvioCompraSerializer(required=False, allow_null=True)`.
   - `autenticacion/compras.py:35-61, 106-111, 174-178`: `normalizar_envio` enforces valid shipping fields when `has_productos` is `True`, allows empty strings for tour-only purchases, hashes `envio` into `huella`, and persists all 5 fields on `Venta`.
   - `autenticacion/views.py:2126-2132` (`GestionLogisticaProveedorAPIView`) & `2321-2327` (`MisProductosTuristaView`): return real `envio` object from `Venta`.
   - `autenticacion/vistas_reportes.py:246-250, 272-275, 348-360, 376-378, 392-477, 513-591`: `ExportarDespachoProveedorAPIView` and `ExportarVentasGlobalesMensualAPIView` export `envio_nombre`, `envio_telefono`, `envio_direccion` (combining `envio_direccion` + `envio_apto`), and `envio_ciudad` across CSV, XLSX, and PDF (`escape()` applied, `colWidths` sum to 730pt).
   - `frontend_project/src/views/pago.vue:73-75, 84-107, 421, 510`: normalizes `checkout_envio`, includes `envio` in `huellaPedido` and `POST api/venta/procesar/` payload when `requiereEnvio` is `true`, and omits `envio` when no physical product is selected.

2. **`P0-02` Cart Preservation & Wompi Failure UI**:
   - `autenticacion/compras.py:114-138, 194-195`: auto-releases expired pending orders (`vence_en__lte=ahora`), rejects `Fallido` key reuse (`400`), blocks duplicate active pending orders (`400` with `venta_id`), and executes `limpiar_carrito_por_venta(venta)` only when `demo` (`CHECKOUT_MODE == 'demo'`), preserving `Items` in `Pendiente`.
   - `autenticacion/wompi.py:149-157, 162-165`: executes `limpiar_carrito_por_venta(venta)` inside `transaction.atomic()` only on `APPROVED` (non-expired); preserves cart on `DECLINED`/`ERROR`/`VOIDED`.
   - `autenticacion/vistas_pagos.py:27-50` & `autenticacion/urls.py:27`: `PedidoPendienteActivoView` at `GET /api/venta/pendiente/` returns active non-expired pending order or `{'venta_id': None}`.
   - `frontend_project/src/views/pago.vue:31-39, 132-199, 232-382, 513-563, 975-1113`: wraps `JSON.parse` in `safeJsonParse` (line 34 is the sole `JSON.parse` in `pago.vue`); renders distinct modal themes/badges/icons/actions per `estado_pago` (`Pagado`, `Simulado`, `Pendiente`, `Fallido`, `Revision`, `Reembolsado`); grep confirmed zero occurrences of `"Pedido registrado"` or `"Volver al Incio"`; `limpiarCompraConfirmada` runs only on `Pagado`/`Simulado` (lines 290-292, 520-522); `Pendiente`/`Fallido` preserve `itemsCarrito` and `checkout_operacion` rotates UUID on `Fallido`/cancel/retry; polling is bounded (`12` tries x `3000ms`, cleaned up on unmount); `esUrlWompiSegura` enforces `https://checkout.wompi.co/`; `400 venta_id` recovery and submit/action button locks are present.

3. **`P0-03` Strict `venta__estado_pago='Pagado'` Filtering**:
   - `autenticacion/views.py`: `PaquetesTuristicos` (`268-269`), `CatalogoTours` (`649-650`), `CatalogoProductos` (`802-803`), `DashboardKPIsView` (`1087-1188`, `1229-1298`), `MisReservasView` (`1671-1675`), `GestionLogisticaAgenciaAPIView` (`1860-2013`), `GestionLogisticaProveedorAPIView` (`2066-2091`), `MisProductosTuristaView` (`2267-2270`) filter `venta__estado_pago='Pagado'` (and `detalle_venta__venta__estado_pago='Pagado'` for ratings) and exclude `'Cancelado', 'Rechazado', 'Reembolso', 'Reembolsado'` (+ `'Devuelto'` for products), while keeping active `Pendiente` holds in `ReservaFecha` capacity checks.
   - `autenticacion/vistas_reportes.py`, `autenticacion/vistas_experiencias.py`, `autenticacion/vistas_recorridos.py`, `autenticacion/serializers.py`, `autenticacion/serializers_productos.py`: all consistently filter `venta__estado_pago='Pagado'` / `detalle_venta__venta__estado_pago='Pagado'`.

4. **`P0-04` `VOIDED` Stock Restoration & Refund States**:
   - `autenticacion/wompi.py:166-183`: on `VOIDED` for `venta.estado_pago in {'Pagado', 'Simulado'}`, locks details with `select_for_update().order_by('producto_id', 'paquete_id', 'pk')`; restores `producto.stock += detalle.cantidad` strictly when `detalle.estado == 'Pendiente de Empaque'` (preventing double-restore of `Cancelado`/`Rechazado` or invalid restore of `Entregado` items); sets `detalle.estado = 'Reembolsado'` for products and `'Reembolso'` for packages; deletes `venta.reservas_fecha_venta.all()`; updates `venta.estado_pago = 'Reembolsado'` and `venta.estado = 'Cancelado'`.

5. **`P0-05` Timezone (`America/Bogota`) & Security Defaults**:
   - `amazoniaviva/settings.py:39-46, 243, 253`: `TIME_ZONE = 'America/Bogota'`, `USE_TZ = True`, `DEBUG = config('DEBUG', default=False, cast=bool)`, `SECRET_KEY = config('SECRET_KEY')` (enforcing `len >= 50` when `not DEBUG`), `CHECKOUT_MODE = config('CHECKOUT_MODE', default='disabled')`, `ALLOW_WITHDRAWALS = config('ALLOW_WITHDRAWALS', default=False, cast=bool)`. `.env.example` preserves `DEBUG=false`, `CHECKOUT_MODE=disabled`, `ALLOW_WITHDRAWALS=false`.
   - `autenticacion/wompi.py:44`: `checkout_url` converts `vence_en` to `dt_timezone.utc` before emitting UTC `Z` for Wompi.
   - Residual naive/UTC date scan (`grep -rnE "timezone\.now\(\)\.date\(\)|tz\.now\(\)\.date\(\)|date\.today\(\)|\.fecha\.date\(\)|fecha_subida\.strftime|venta\.fecha\.strftime" amazoniaviva/ autenticacion/ | grep -v migrations | grep -v tests.py`): zero matches.
   - Frontend: `frontend_project/src/utils/fechaColombia.js` defines `America/Bogota` utilities used across `almacenOffline.js`, `carrito.vue`, `detalle-paquete.vue`, `mis-reservas.vue`, `mis-productos.vue`, and `pago.vue`.

6. **Test Integrity (`autenticacion/tests.py`)**:
   - Tests in `SecurityTests`, `WompiTests`, `OperationalPaymentFilterTests`, and `TimezoneBogotaTests` exercise real models, views, transactions, DB constraints, and edge cases (`Fallido` key reuse, `400 venta_id` recovery, `VOIDED` idempotency and non-double-restoration on `Cancelado`/`Entregado`, `America/Bogota` 22:00/21:00 COT boundaries, and `Pagado`-only KPIs/exports). No hardcoded PASS/FAIL strings or facade test logic detected.

### Phase Results
- **Hardcoded test results / self-certifying tests**: PASS — None found.
- **Facade / dummy `envio` or checkout logic**: PASS — Full DB persistence, validation, and exposure verified.
- **Fabricated verification outputs / pre-populated artifacts**: PASS — None found; missing `django`/`node`/`npm` runtimes honestly reported.
- **Cart preservation & failure modal integrity (`P0-02`)**: PASS — Cart preserved on `Pendiente`/`Fallido`, cleared only on `Pagado`/`Simulado`/`APPROVED`; no green success modal on non-paid states.
- **Strict `Pagado` query filtering (`P0-03`)**: PASS — Operational views, KPIs, catalogs, experiences, recorridos, and exports enforce `venta__estado_pago='Pagado'`.
- **`VOIDED` stock restoration & states (`P0-04`)**: PASS — Idempotent, `Pendiente de Empaque`-guarded stock restore, `'Reembolsado'` for products, `'Reembolso'` for packages.
- **Timezone & security defaults (`P0-05`)**: PASS — `America/Bogota` unified across backend & frontend; Wompi `checkout_url` still emits UTC `Z`; `DEBUG`, `SECRET_KEY`, `CHECKOUT_MODE`, `ALLOW_WITHDRAWALS` defaults intact.
- **Git & version integrity**: PASS — `main` untouched at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`; `versionamiento.py check` and 22 `tests/test_versionamiento.py` tests pass.

---

## 2. Logic Chain

1. **Phase 1 Empirical Verification**: Direct inspection of `git diff`, source files, AST/HTML parsing, regex scans, and repo scripts established that every `P0-01`..`P0-05` requirement is authentically implemented across models, migrations, serializers, transactional services, views, reports, tests, and Vue SFCs, with zero security default regressions and `main` preserved at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`.
2. **Phase 2 Flagging (`ORIGINAL_REQUEST.md` -> `Integrity mode: development` + Wave 2 AC)**: Zero prohibited patterns (no hardcoded outputs, no facades, no fabricated test logs, no `main` branch alteration, and no functional/security integrity violations in `P0-01`..`P0-05`) were observed.
3. **Verdict**: All forensic checks pass; the `M3_checkout_wompi_tz` work product is **CLEAN**.

---

## 3. Caveats

1. **Missing Host Runtimes (`django`, `node`, `npm`)**: Django/PostgreSQL and Node.js/Vite are not installed on this host sandbox, so `python manage.py check`, `makemigrations --check --dry-run`, `python manage.py test autenticacion --noinput`, and `npm ci && npm run build` could not be executed locally and must run in CI/Docker before release.
2. **Minor Non-Blocking Observation (`GestionAnularSalidaAgenciaAPIView`)**: `autenticacion/views.py:2385` queries `Detalles_Venta.objects.filter(venta_id__in=ventas, paquete=paquete.pk, estado='Confirmado')` without pre-filtering `venta__estado_pago='Pagado'`. Downstream `cancelar_tour` (`operaciones_pedidos.py:58`) rejects unpaid rows (`ValidationError`), which safely prevents corrupting unpaid orders, though a legacy unpaid `Confirmado` row on that exact date could abort the batch `transaction.atomic()` until filtered or cleaned. Not an integrity violation.

---

## 4. Conclusion

**Verdict**: **CLEAN**

All `M3_checkout_wompi_tz` (`P0-01`..`P0-05`) backend and frontend deliverables pass forensic integrity verification on branch `docs/mej-005-pagos`, with `main` untouched at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`. Proceed to CI/Docker execution of the Django test suite and Vite production build as the live runtime verification gate.

---

## 5. Verification Method

Run locally (already verified):
```bash
git rev-parse main                         # must equal 8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7
python3 scripts/versionamiento.py check    # expects "Versión consistente: 5.28.1"
python3 -m unittest discover -s tests -v   # expects 22 tests OK
```

Run in CI / Docker (with Django, PostgreSQL, and Node.js >=20.19):
```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py migrate --noinput
python manage.py test autenticacion --noinput
DEBUG=false python manage.py check --deploy --tag security --fail-level WARNING
cd frontend_project && npm ci && npm run build
```

**Invalidation conditions**:
- Any change to `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`).
- Any failure in `manage.py check`, `makemigrations --check --dry-run`, `manage.py test autenticacion`, or `npm run build`.
