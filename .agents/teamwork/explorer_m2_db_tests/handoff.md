# Handoff Report — `explorer_m2_db_tests` (`M2_data_detalles_venta`: `P0-08` + `P1-07`)

**Core Summary**: In `amazoniaviva/settings.py:171-180`, `CONN_MAX_AGE`, `CONN_HEALTH_CHECKS`, and PostgreSQL `OPTIONS` (`connect_timeout`, `-c statement_timeout=... -c lock_timeout=...`) must be applied conditionally only when `ENGINE` is `django.db.backends.postgresql` (merging into any existing `OPTIONS`) so SQLite local/CI tests do not fail with `TypeError`. In `autenticacion/tests.py`, four direct `Detalles_Venta.objects.create(...)` calls currently pass `0` for the unused `producto`/`paquete` field (`lines 58, 435, 949, 1190`) and must be updated to `None` when migrated to FKs; `autenticacion/admin.py` is unaffected; and new focused tests are needed for `Detalles_Venta` FKs/`select_related`, `CheckConstraint`s, `UniqueConstraint`s, `on_delete=PROTECT` on `Usuario`, and `ExportarDespachoProveedorAPIView` (200 XLSX/PDF + `& < >` XML escaping).

---

## 1. Observation

### 1.1 `amazoniaviva/settings.py`, `requirements.txt`, and Runtime Context
- `requirements.txt:8-9,20`:
  - `dj-database-url==3.1.2`
  - `Django==6.0.2`
  - `psycopg2-binary==2.9.11`
- `amazoniaviva/settings.py:171-180`:
  ```python
  DATABASES = {'default': dj_database_url.parse(config('DATABASE_URL'))} if config('DATABASE_URL', default='') else {
      'default': {
          'ENGINE': 'django.db.backends.postgresql',
          'NAME': config('POSTGRES_DB', default='amazoniaviva'),
          'USER': config('POSTGRES_USER', default='postgres'),
          'PASSWORD': config('POSTGRES_PASSWORD', default=''),
          'HOST': config('DB_HOST', default='localhost'),
          'PORT': config('DB_PORT', default='5432'),
      }
  }
  ```
- `amazoniaviva/Dockerfile:31`: Gunicorn runs with `--workers 3 --timeout 120` (synchronous workers).
- `.github/workflows/deploy.yml:35-53,97-100,164-165`:
  - CI runs against `postgres:16-alpine` via `DATABASE_URL: postgresql://postgres:test-only-password@localhost:5432/amazonia_test`.
  - Production VPS runs `docker compose run --rm backend python manage.py migrate --noinput` against `postgres:15-alpine`.
  - Local developers frequently pass `DATABASE_URL=sqlite:///db.sqlite3` or `sqlite:///:memory:`.

### 1.2 `autenticacion/admin.py`
- `autenticacion/admin.py:1-15`: Only registers `EstandarPaquete`, `ModalidadTurismo`, `PrincipioEstandarPaquete`, `FuenteEstandarPaquete`. Does NOT reference `Detalles_Venta`, `Venta`, `Productos`, `PaqueteTuristico`, `Usuario`, `Favoritos`, or `ExperienciaCalificacion`.

### 1.3 `autenticacion/tests.py` Audit
- **Tests creating `Detalles_Venta` directly** (passing `0` as sentinel for the unused side):
  1. `SecurityTests.paid_detail` (`autenticacion/tests.py:56-58`):
     `Detalles_Venta.objects.create(venta=venta, producto=self.producto.pk, paquete=0, cantidad=1, precio_unitario='100.25', estado='Entregado')`
     (Used by tests at lines `109, 292, 301, 306, 321, 329, 348, 362`.)
  2. `ConcurrencyTests.test_two_withdrawals_cannot_overcommit_balance` (`autenticacion/tests.py:435`):
     `Detalles_Venta.objects.create(venta=venta, producto=self.producto.pk, paquete=0, cantidad=1, precio_unitario='100.25', estado='Entregado')`
  3. `RecorridosGpsTests.reserva` (`autenticacion/tests.py:949`):
     `Detalles_Venta.objects.create(venta=venta, producto=0, paquete=self.paquete.pk, cantidad=1, precio_unitario='100', estado=estado_detalle)`
  4. `GrupoRecorridoTests.reservar` (`autenticacion/tests.py:1190`):
     `Detalles_Venta.objects.create(venta=venta, producto=0, paquete=paquete.pk, cantidad=1, precio_unitario='100', estado='Confirmado')`
- **Tests creating `Detalles_Venta` indirectly & querying it**:
  - `SecurityTests.test_soft_delete_preserves_history` (`108-114`): `Detalles_Venta.objects.count()`.
  - `SecurityTests.test_server_price_and_pending_payment` (`158-167`): `venta.detalles_venta.get()` via `POST /api/venta/procesar/` (`compras.py:101-103`).
  - `SecurityTests.test_demo_is_identified_and_not_liquidable` (`278-284`): `Detalles_Venta.objects.get()`.
  - `SecurityTests.test_provider_cannot_reject_pending_payment` (`353-359`): `Detalles_Venta.objects.get().pk`.
  - `WompiTests.test_approved_notification_and_retry_only_one_effect` (`536`) & `test_voided_payment_excluded_from_liquidation` (`594`): `self.venta.detalles_venta.get()`.
  - `RecorridosGpsTests.test_reserva_de_hoy_no_pasa_a_realizado_por_la_noche_en_colombia` (`1140`): `Detalles_Venta.objects.get(paquete=self.paquete.pk).estado`.
- **Tests calling `User.delete()`**:
  - **0 occurrences** in `autenticacion/tests.py`. All `.delete()` calls in `tests.py` are HTTP `DELETE` endpoint calls (`deletepack`, `productos`, `recorridos`, `grupo`, `perfil/foto`).
- **Tests creating negative prices, negative stocks, or zero quantities**:
  - **0 DB-level constraint tests**. All ORM `.create()` calls use valid positive values.
  - API-level negative/zero rejection tests exist only at serializer/view layer:
    - `tests.py:169-178` (`cantidad` in `[-1, 0, ...]`, `id` in `[0, -1, ...]`)
    - `tests.py:214` (`total: -1000, precio: -1` ignored on idempotent retry)
    - `tests.py:231-234` (`precio: -1` ignored on `/api/carrito/`, `cantidad: -1` returns 400)
    - `tests.py:331-333` (`monto` in `['-1', '0', ...]` returns 400 on `/api/liquidacion/solicitar-retiro/`)
- **Tests calling `ExportarDespachoProveedorAPIView` (`/api/proveedor/gestion-logistica/exportar/`)**:
  - Only `SecurityTests.test_wrong_role_forbidden` (`tests.py:70`): `('/api/proveedor/gestion-logistica/exportar/', 'get')` as `self.turista` expecting `403`.
  - **0 tests** call `POST /api/proveedor/gestion-logistica/exportar/` as a `Proveedor` (`autenticacion/urls.py:83`).

### 1.4 `autenticacion/vistas_reportes.py` & `autenticacion/models.py` Details Relevant to Tests
- `autenticacion/vistas_reportes.py:134,146,151`: `ExportarDespachoProveedorAPIView.post()` executes `.select_related('venta', 'venta__usuario', 'producto')` and filters `producto__proveedor_id=request.user.pk` (line 134). Line 175 reads `det.producto.nombre`.
- `autenticacion/vistas_reportes.py:269` (`ExportarVentasGlobalesMensualAPIView`): `'item': prod_map.get(det.producto, f'Prod#{det.producto}')` currently expects `det.producto` to be an `int` (must be updated to `det.producto_id` or `det.producto.nombre` when `producto` becomes FK).
- `autenticacion/vistas_reportes.py:415-416,425,430` (`ExportarManifiestoBase._export_pdf`): passes `tour_name`, `fecha`, `row['nombre']`, `row['estado']` directly into `ReportLab` `Paragraph(...)` without `xml.sax.saxutils.escape(...)`.
- `autenticacion/models.py:174-235,426,566-611`: Existing constraints in Django 6.0.2 use `models.UniqueConstraint(...)`; no `CheckConstraint`s exist yet (note: Django 6.0 requires `CheckConstraint(condition=..., name=...)` — the old `check=` kwarg was removed in Django 6.0).
- `autenticacion/migrations/`: Linear chain `0001_initial.py` .. `0019_ubicacion_compartida.py`. Next migration is `0020_*`.

### 1.5 Read-Only Inspection of `db.sqlite3`
- Executed `sqlite3` in `?mode=ro` URI mode (zero writes):
  - `autenticacion_detalles_venta`: `774` rows total; `360` with `producto = 0`; `414` with `paquete = 0`; `0` with both `= 0`; `0` with both `> 0`; `0` orphan `producto` IDs; `0` orphan `paquete` IDs.
  - Existing data violation counts: `productos.stock < 0`: `0`, `productos.stock = 0`: `0`, `productos.precio <= 0`: `0`, `paqueteturistico.precio <= 0`: `0`, `detalles_venta.cantidad <= 0`: `0`, `detalles_venta.precio_unitario <= 0`: `0`, `venta.total <= 0`: `0`, `items.cantidad <= 0`: `0`, `items.precio <= 0`: `0`, `reservafecha.cantidad <= 0`: `0`, `solicitudretiro.monto <= 0`: `0`.
  - Duplicate `Favoritos`: `[]`; duplicate `ExperienciaCalificacion`: `[]`; `Favoritos` or `Items` with both FKs null or both non-null: `0`.

---

## 2. Logic Chain

1. **PostgreSQL Pooling & Timeouts (`amazoniaviva/settings.py:171-180`)**:
   - `dj_database_url.parse(config('DATABASE_URL'))` returns `ENGINE: 'django.db.backends.sqlite3'` when `DATABASE_URL` is `sqlite:///...`. Passing psycopg2-specific `OPTIONS` (`connect_timeout`, `options='-c statement_timeout=... -c lock_timeout=...'`) to `sqlite3.connect()` raises `TypeError` and breaks local/SQLite test runs.
   - Furthermore, overwriting `OPTIONS` unconditionally would discard query-string options parsed by `dj_database_url.parse` (e.g., `sslmode=require`).
   - Therefore, constructing `_default_db` first, checking `_default_db.get('ENGINE') in {'django.db.backends.postgresql', 'django.db.backends.postgresql_psycopg2'}`, setting `CONN_MAX_AGE` (default `60`s) and `CONN_HEALTH_CHECKS = True`, and merging `connect_timeout` + `options` into `dict(_default_db.get('OPTIONS') or {})` guarantees:
     - PostgreSQL gets persistent health-checked connections and bounded query/lock timeouts;
     - SQLite remains completely untouched in local/CI tests.

   **Exact recommended `DATABASES` block for `amazoniaviva/settings.py:171-180`**:
   ```python
   _default_db = (
       dj_database_url.parse(config('DATABASE_URL'))
       if config('DATABASE_URL', default='')
       else {
           'ENGINE': 'django.db.backends.postgresql',
           'NAME': config('POSTGRES_DB', default='amazoniaviva'),
           'USER': config('POSTGRES_USER', default='postgres'),
           'PASSWORD': config('POSTGRES_PASSWORD', default=''),
           'HOST': config('DB_HOST', default='localhost'),
           'PORT': config('DB_PORT', default='5432'),
       }
   )

   if _default_db.get('ENGINE') in {
       'django.db.backends.postgresql',
       'django.db.backends.postgresql_psycopg2',
   }:
       _default_db['CONN_MAX_AGE'] = config('DB_CONN_MAX_AGE', default=60, cast=int)
       _default_db['CONN_HEALTH_CHECKS'] = True
       _pg_options = dict(_default_db.get('OPTIONS') or {})
       _pg_options.setdefault('connect_timeout', config('DB_CONNECT_TIMEOUT', default=10, cast=int))
       _stmt_timeout_ms = config('DB_STATEMENT_TIMEOUT_MS', default=30000, cast=int)
       _lock_timeout_ms = config('DB_LOCK_TIMEOUT_MS', default=10000, cast=int)
       _existing_opts = _pg_options.get('options', '').strip()
       _timeout_opts = f'-c statement_timeout={_stmt_timeout_ms} -c lock_timeout={_lock_timeout_ms}'
       _pg_options['options'] = f'{_existing_opts} {_timeout_opts}'.strip() if _existing_opts else _timeout_opts
       _default_db['OPTIONS'] = _pg_options

   DATABASES = {'default': _default_db}
   ```
   - `CONN_MAX_AGE=60` with `CONN_HEALTH_CHECKS=True` is safe for 3 sync Gunicorn workers (`amazoniaviva/Dockerfile:31`) + 1 scheduler (4 DB connections total vs PostgreSQL default `max_connections=100`).
   - `statement_timeout=30000` (30s) and `lock_timeout=10000` (10s) are configurable via env vars (so long migrations or custom environments can override without code edits) while protecting against hung queries and `select_for_update()` lock pileups.

2. **Existing Tests Affected by `Detalles_Venta` FK Migration**:
   - Because `Detalles_Venta.producto` and `Detalles_Venta.paquete` become nullable `ForeignKey` fields (`null=True, blank=True, on_delete=models.PROTECT`), the 4 places in `autenticacion/tests.py` (`lines 58, 435, 949, 1190`) passing `producto=self.producto.pk, paquete=0` or `producto=0, paquete=self.paquete.pk` will fail unless changed to pass the model instance (or `_id`) and `None` for the unused FK.
   - `autenticacion/admin.py` has no references to these models and needs no edits.

3. **Focused New Unit Tests Design for `autenticacion/tests.py`**:
   - Add a new `TestCase` class (e.g., `DataIntegrityAndReportsTests(TestCase)`) covering:
     1. **`Detalles_Venta` FK & `select_related` + XOR invariant**:
        - Creating product detail (`producto=self.producto, paquete=None`) and tour detail (`producto=None, paquete=self.paquete`); querying `Detalles_Venta.objects.select_related('venta', 'producto', 'producto__proveedor', 'paquete', 'paquete__agencia')` with `assertNumQueries(1)` and verifying `.producto.nombre` / `.paquete.nombre`.
        - Attempting to create `Detalles_Venta` with `producto=None, paquete=None` OR both set (`producto=self.producto, paquete=self.paquete`) raises `IntegrityError` inside `with transaction.atomic():` (note: `transaction.atomic()` wrapper around each `assertRaises(IntegrityError)` is **mandatory** in Django `TestCase` on PostgreSQL so the failed SQL does not poison the outer test transaction!).
     2. **`CheckConstraint`s (DB-level `IntegrityError` via `.objects.create()` / `.update()`)**:
        - `Productos`: `stock=-1` raises `IntegrityError`; `stock=0` succeeds; `precio=Decimal('-0.01')` raises `IntegrityError`; `precio=Decimal('0.00')` succeeds (or fails if `> 0`, matching `montos >= 0` in `ORIGINAL_REQUEST.md`).
        - `PaqueteTuristico`: `precio=Decimal('-1.00')` raises `IntegrityError`.
        - `Items`: `cantidad=0` raises `IntegrityError`; `precio=Decimal('-1.00')` raises `IntegrityError`.
        - `Venta`: `total=Decimal('-1.00')` raises `IntegrityError`.
        - `Detalles_Venta`: `cantidad=0` and `cantidad=-1` raise `IntegrityError`; `precio_unitario=Decimal('-0.01')` raises `IntegrityError`.
        - `ReservaFecha`: `cantidad=0` raises `IntegrityError`.
        - `SolicitudRetiro`: `monto=Decimal('-1.00')` (and `Decimal('0.00')` if `monto > 0`, or `>= 0` per AC — align with implemented constraint!) raises `IntegrityError`.
     3. **`UniqueConstraint`s**:
        - `Favoritos`: creating duplicate `(usuario=self.turista, producto=self.producto, paquetes=None)` raises `IntegrityError`; creating duplicate `(usuario=self.turista, producto=None, paquetes=self.paquete)` raises `IntegrityError`; creating one product favorite and one package favorite for the same user succeeds (verifying partial `condition` handles `NULL`s properly).
        - `ExperienciaCalificacion`: creating a second `ExperienciaCalificacion(detalle_venta=detalle, puntuacion=4)` for the same `Detalles_Venta` raises `IntegrityError`.
     4. **`on_delete=PROTECT` on `Usuario` / `Productos` / `PaqueteTuristico`**:
        - `with self.assertRaises(ProtectedError): self.turista.delete()` when `Venta` exists.
        - `with self.assertRaises(ProtectedError): self.proveedor.delete()` when `Productos` / `SolicitudRetiro` exists.
        - `with self.assertRaises(ProtectedError): self.agencia.delete()` when `PaqueteTuristico` exists.
        - `with self.assertRaises(ProtectedError): self.producto.delete()` and `self.paquete.delete()` when referenced by `Detalles_Venta`.
     5. **`ExportarDespachoProveedorAPIView` (`POST /api/proveedor/gestion-logistica/exportar/`)**:
        - Authenticate as `self.proveedor`, create paid `Venta` + `Detalles_Venta(producto=prod, paquete=None, ...)` where `prod.nombre = "Café & Miel <Especial> >200g"` and buyer `Agencia` (or `Turista`) has `nombre_agencia = "Tours & Ríos <Amazonas>"` (`&`, `<`, `>`).
        - Test `formato='XLS'` with `detalles_ids=[detalle.pk]` -> HTTP `200`, `Content-Type` `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`, non-empty XLSX bytes (`PK` ZIP signature).
        - Test `formato='XLS'` with `paquete_id=prod.pk, mes=timezone.now().strftime('%Y-%m')` -> HTTP `200`.
        - Test `formato='XLS'` with `paquete_id=prod.pk, fecha=str(venta.fecha.date())` -> HTTP `200`.
        - Test `formato='PDF'` with `detalles_ids=[detalle.pk]` (containing `& < >`) -> HTTP `200`, `Content-Type` `application/pdf`, `response.content.startswith(b'%PDF')` (verifies both `FieldError` fix and ReportLab XML escaping!).
        - Test `formato='CSV'` -> HTTP `200`, `text/csv`, contains product/client names.

---

## 3. Caveats

1. **Django Runtime Not Installed in Host Python**: `/usr/bin/python3` in this shell does not have `django` installed (`ModuleNotFoundError: No module named 'django'`), so tests and `dj_database_url` could not be executed directly outside Docker/CI. All findings were verified via static file inspection and read-only `sqlite3`.
2. **Mandatory `transaction.atomic()` in `IntegrityError` Tests**: In `TestCase`, any DB `IntegrityError` leaves PostgreSQL in an aborted transaction state (`InFailedSqlTransaction`) for subsequent assertions unless each `assertRaises(IntegrityError)` wraps the DB call in `with transaction.atomic():`. On SQLite this passes without it, but CI uses `postgres:16-alpine` (`.github/workflows/deploy.yml:36`), so `with transaction.atomic():` is required.
3. **`SolicitudRetiro.monto` CheckConstraint (`> 0` vs `>= 0`)**: `ORIGINAL_REQUEST.md` AC3 states `montos >= 0`, while `auditar_operaciones.py:26` checks `monto__lte=0` and `SolicitudRetiro` validates `> 0`. The unit test in `tests.py` should assert `monto = Decimal('-1.00')` raises `IntegrityError` (and only assert `0.00` if `monto > 0` is chosen in `models.py`).
4. **Additional `Detalles_Venta` FK Impact Note for M2 Implementer**: `autenticacion/vistas_reportes.py:269` (`ExportarVentasGlobalesMensualAPIView`) uses `prod_map.get(det.producto, f'Prod#{det.producto}')`, which will fail silently once `det.producto` becomes a `Productos` instance instead of `int` unless updated to `det.producto_id`.
5. **SQLite `DATABASES` in `ConcurrencyTests`**: `ConcurrencyTests` (`tests.py:380-466`) uses `close_old_connections()` in worker threads; applying `CONN_MAX_AGE` only to PostgreSQL avoids introducing SQLite persistent-connection lock contention in local runs.

---

## 4. Conclusion

- **`amazoniaviva/settings.py`**: Parse/build `_default_db` first and conditionally apply `CONN_MAX_AGE=60` (via `DB_CONN_MAX_AGE`), `CONN_HEALTH_CHECKS=True`, and merged `OPTIONS` (`connect_timeout`, `-c statement_timeout=30000 -c lock_timeout=10000`) **only** when `ENGINE` is `django.db.backends.postgresql` / `postgresql_psycopg2`. This protects production PostgreSQL without breaking SQLite tests.
- **`autenticacion/admin.py`**: No changes required (`0` references to `Detalles_Venta` or `Usuario`).
- **`autenticacion/tests.py`**:
  1. Update the 4 existing `Detalles_Venta.objects.create` calls (`lines 58, 435, 949, 1190`) to replace `0` with `None` and pass model instances.
  2. Add `DataIntegrityAndReportsTests` covering `Detalles_Venta` FK `select_related` + XOR, all `CheckConstraint`s, `UniqueConstraint`s on `Favoritos` and `ExperienciaCalificacion`, `ProtectedError` on `Usuario`/`Productos`/`PaqueteTuristico` `.delete()`, and `ExportarDespachoProveedorAPIView` (`XLS`, `PDF`, `CSV` with `& < >` special characters).

---

## 5. Verification Method

Once M2 changes are implemented, verify independently with:
1. **Static & Settings Check**:
   - Inspect `amazoniaviva/settings.py` `DATABASES` block and test loading settings with `DATABASE_URL=sqlite:///:memory:` vs `DATABASE_URL=postgresql://user:pass@localhost:5432/db?sslmode=require` to confirm SQLite has no `OPTIONS` (`options`/`connect_timeout`) or `CONN_MAX_AGE`, while PostgreSQL preserves `sslmode` and sets `CONN_MAX_AGE`, `CONN_HEALTH_CHECKS`, and `OPTIONS['options']`.
2. **Django System & Migration Checks**:
   ```bash
   python manage.py check
   python manage.py makemigrations --check --dry-run
   ```
3. **Test Suite Execution (both SQLite and PostgreSQL if available)**:
   ```bash
   python manage.py test autenticacion --noinput
   ```
   - Confirm `DataIntegrityAndReportsTests` (all new constraint, FK, `ProtectedError`, and `ExportarDespachoProveedorAPIView` tests) and all existing `SecurityTests`, `ConcurrencyTests`, `WompiTests`, `EstandarPaquetesTests`, `RecorridosGpsTests`, `GrupoRecorridoTests`, `ImagenesPerfilTests` pass with 0 failures/errors.
4. **Invalidation Conditions**:
   - Any `FieldError`, `IntegrityError` leaking outside `transaction.atomic()` on PostgreSQL, `TypeError` on SQLite `connect()`, or `xmlParseEntityRef` 500 error in ReportLab PDF export invalidates the M2 completion claim.
