# Forensic Audit Report & Handoff — `auditor_m3_i2` (`M3_checkout_wompi_tz` Iteration 2)

**Work Product**: Milestone `M3_checkout_wompi_tz` Iteration 2 (`autenticacion/tests.py`, `autenticacion/schemas.py`, `autenticacion/compras.py`, `autenticacion/management/commands/expirar_pedidos.py`) and full M3 diff (`P0-01`..`P0-05`)  
**Profile**: General Project (`Integrity mode: development` per `ORIGINAL_REQUEST.md`)  
**Verdict**: **CLEAN**

---

## Phase Results (Forensic Summary)

- **Test Integrity (`test_partial_cart_preserved`)**: **PASS** — `autenticacion/tests.py:235-249` is authentic, unmocked, exercises real pending cart preservation, `POST /api/venta/{venta_id}/cancelar/` release, and `CHECKOUT_MODE='demo'` partial cart cleanup without weakening `pendiente_igual`.
- **Hardcoded Results / Facades / Skips Scan (18 M3 files)**: **PASS** — 0 matches for `NotImplementedError`, `skipTest`/`@unittest.skip`, `csrf_exempt`, `TODO`/`FIXME`/`HACK`/`XXX`, or `PASS`/`FAIL` literals; all 18 M3 files implement genuine logic and security guards.
- **Pre-populated Artifacts & Layout Compliance**: **PASS** — 0 `.log`/`*result*`/`*output*` artifacts in workspace; `.agents/teamwork/` contains only metadata files (zero `.py`, `.vue`, `.js`, `AGENTS.md`, `GEMINI.md`).
- **Exclusive Ownership & `main` Protection**: **PASS** — `git rev-parse main` == `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`; `HEAD` is `docs/mej-005-pagos`; only the 4 owned files (`tests.py`, `schemas.py`, `compras.py`, `expirar_pedidos.py`) carry mtimes from `worker_m3_i2`'s window (`2026-12-04 18:36:15`–`18:36:18`).
- **Empirical Verification Commands**: **PASS** — `versionamiento.py check` (`5.28.1`), `unittest discover -s tests -v` (22/22 `OK`), and `ast.parse` across 72 `.py` files (`AST OK: 72 files`) all passed directly; `python3 manage.py check` failed with `ModuleNotFoundError: No module named 'django'`, matching `worker_m3_i2/handoff.md` Caveat #1 (no fabricated claim).

---

## 1. Observation

### 1.1 Ground-Truth Constraints & Mode
- `ORIGINAL_REQUEST.md:7,31,33`: Explicitly specifies `Integrity mode: development` and critical constraint: *"No tocar ni alterar la rama `main` tal como está ahora"*.
- `PROJECT.md:3-4`: Working branch `docs/mej-005-pagos`, protected `main` @ `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`.

### 1.2 Verification of `test_partial_cart_preserved` & M3 Iteration 2 Edits
1. **`autenticacion/tests.py:235-249`** (`SecurityTests.test_partial_cart_preserved`):
   - Creates `carrito = Carrito.objects.create(usuario=self.turista, status=True)`, `selected` (`producto=self.producto`), and `remaining` (`paquetes=self.paquete`).
   - Calls `pending_resp = self.post_compra()` (`POST /api/venta/procesar/` with `CHECKOUT_MODE='pending'`), asserts `201`, asserts both `selected` and `remaining` still exist in `Items`.
   - Calls `self.client.post(f"/api/venta/{pending_resp.data['venta_id']}/cancelar/")` (`CancelarPedidoPendienteView` in `autenticacion/vistas_pagos.py:64-75`), asserts `200`, asserts both `selected` and `remaining` still exist in `Items`.
   - Enters `with override_settings(CHECKOUT_MODE='demo'):`, calls `self.post_compra()` (generating a fresh `clave_operacion = str(uuid4())`), asserts `201`, then asserts `selected` no longer exists (`assertFalse`) and `remaining` still exists (`assertTrue`).
   - Zero `@patch` / `Mock` calls in `test_partial_cart_preserved`.
2. **`autenticacion/schemas.py:16`**:
   - `EnvioCompraSerializer.apto = serializers.CharField(max_length=120, required=False, allow_blank=True, allow_null=True, default='')` — matches `normalizar_envio` (`autenticacion/compras.py:44-45,59`).
3. **`autenticacion/compras.py:115-139`** (`procesar_compra`):
   - `vencidas` (`lines 115-119`) orders by `.order_by('pk')` before `.values_list('pk', flat=True)`.
   - `pendiente_igual` (`lines 129-139`) remains intact and unweakened: filters `usuario=user, estado_pago='Pendiente', huella_operacion=huella, vence_en__gt=ahora` and raises `ValidationError` with `venta_id`.
   - Lock ordering remains `Usuario` (`113`) -> `liberar_pedido` (`Venta` -> `Productos` -> `PaqueteTuristico`) -> `normalizados` (`Productos` before `PaqueteTuristico`, `105, 146, 154`).
4. **`autenticacion/management/commands/expirar_pedidos.py:14`**:
   - `ids = list(Venta.objects.filter(estado_pago='Pendiente', vence_en__lte=timezone.now()).order_by('pk').values_list('pk', flat=True))` — deterministic lock order, delegates to `liberar_pedido(pk)`.

### 1.3 Full M3 Diff (`P0-01`..`P0-05`) Inspection
Inspected directly via `view_file` and `git diff`:
- **`P0-01` (Shipping)**: `autenticacion/models.py:491-495` (`envio_nombre`, `envio_telefono`, `envio_direccion`, `envio_apto`, `envio_ciudad`), `autenticacion/migrations/0021_venta_envio_campos.py` (depends on `0020_detalles_venta_fk_constraints_indices`), `autenticacion/schemas.py`, `autenticacion/compras.py:35-61,106-111,175-179`, `autenticacion/views.py` (`GestionLogisticaProveedorAPIView`, `MisProductosTuristaView`), `autenticacion/vistas_reportes.py` (CSV/XLS/PDF shipping columns with `xml.sax.saxutils.escape`), `frontend_project/src/views/pago.vue:72-107,435-442,510`.
- **`P0-02` (Wompi Cart & Failure UX)**: `autenticacion/compras.py:195-196` (clears cart only in `demo`), `autenticacion/wompi.py:156` (clears cart only upon verified `APPROVED` webhook), `autenticacion/vistas_pagos.py` (`PedidoPendienteActivoView`, `EstadoPedidoView`, `CancelarPedidoPendienteView`), `frontend_project/src/views/pago.vue:31-70,123-199,237-382,520-566,975-1113` (safe `JSON.parse`, `esUrlWompiSegura`, state-differentiated modal for `Pagado`/`Simulado`/`Pendiente`/`Fallido`/`Revision`/`Reembolsado`, error banner, disabled button guards).
- **`P0-03` (Paid Filtering)**: `autenticacion/views.py` (`PaquetesTuristicos`, `CatalogoTours`, `CatalogoProductos`, `DashboardKPIsView`, `MisReservasView`, `GestionLogisticaAgenciaAPIView`, `GestionLogisticaProveedorAPIView`, `MisProductosTuristaView`), `autenticacion/vistas_reportes.py`, `autenticacion/vistas_experiencias.py`, `autenticacion/vistas_recorridos.py`, `autenticacion/serializers.py`, `autenticacion/serializers_productos.py`, `autenticacion/operaciones_pedidos.py` all enforce `venta__estado_pago='Pagado'` (or `in ('Pagado', 'Simulado')` for `cambiar_producto`/`cancelar_tour`) while `calcular_cupos_disponibles` / `CatalogoTours` keep active `Pendiente` holds in `ReservaFecha`.
- **`P0-04` (Wompi `VOIDED`)**: `autenticacion/wompi.py:166-182` restores `Productos.stock` when `detalle.estado == 'Pendiente de Empaque'`, sets `detalle.estado = 'Reembolsado'` for products and `'Reembolso'` for packages, deletes `reservas_fecha_venta`, sets `venta.estado_pago = 'Reembolsado'`, `venta.estado = 'Cancelado'`. Covered by `WompiTests` (`autenticacion/tests.py:858-964`).
- **`P0-05` (`America/Bogota` TZ)**: `amazoniaviva/settings.py:243,253` (`TIME_ZONE = 'America/Bogota'`, `USE_TZ = True`), `autenticacion/wompi.py:44` (UTC `Z` expiration), `timezone.localdate()` / `timezone.localtime()` in `models.py`, `compras.py`, `operaciones_pedidos.py`, `views.py`, `vistas_experiencias.py`, `vistas_reportes.py`, `serializers.py`, and `frontend_project/src/utils/fechaColombia.js` used in `pago.vue:7,1028`.

### 1.4 Pattern Scan, Pre-populated Artifacts, Ownership & Git State
- **Pattern scan across all 18 M3 files**:
  - Command: Python regex scan for `NotImplementedError`, `skipTest|@unittest.skip|@pytest.mark.skip|expectedFailure`, `csrf_exempt`, `\b(TODO|FIXME|HACK|XXX)\b`, `\b(PASS|FAIL)\b`.
  - Output: `SCAN COMPLETE` (0 matches).
- **Pre-populated artifact scan**:
  - Command: `find . -maxdepth 4 \( -name '*.log' -o -name '*result*' -o -name '*output*' \) -not -path './.git/*' -not -path './.agents/*' -not -path './frontend_project/node_modules/*' | head -40`
  - Output: empty (exit `0`).
- **Layout compliance**:
  - Command: `find .agents/teamwork -type f \( -name '*.py' -o -name '*.vue' -o -name '*.js' -o -name 'AGENTS.md' -o -name 'GEMINI.md' \)`
  - Output: empty (exit `0`).
- **Git & ownership verification**:
  - `git rev-parse --abbrev-ref HEAD`: `docs/mej-005-pagos`
  - `git rev-parse main`: `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`
  - `find . -not -path './.git/*' -not -path './.agents/*' -not -path './frontend_project/node_modules/*' -newermt "2026-12-04 18:00:00" -ls`:
    - Only 4 files modified at `18:36` (post `worker_m3_i2` dispatch at `2026-12-04T23:35:50Z` / `18:35:50-05:00`):
      - `autenticacion/tests.py` (`dic 4 18:36`)
      - `autenticacion/schemas.py` (`dic 4 18:36`)
      - `autenticacion/compras.py` (`dic 4 18:36`)
      - `autenticacion/management/commands/expirar_pedidos.py` (`dic 4 18:36`)

### 1.5 Direct Empirical Checks Executed
1. `python3 scripts/versionamiento.py check` -> `Versión consistente: 5.28.1` (exit `0`).
2. `python3 -m unittest discover -s tests -v` -> `Ran 22 tests in 5.858s` — `OK` (exit `0`).
3. `python3 -c "import ast, glob; files = sorted(glob.glob('amazoniaviva/**/*.py', recursive=True) + glob.glob('autenticacion/**/*.py', recursive=True)); [ast.parse(open(f, encoding='utf-8').read(), filename=f) for f in files]; print(f'AST OK: {len(files)} files')"` -> `AST OK: 72 files` (exit `0`).
4. `python3 manage.py check` -> exit `1`: `ModuleNotFoundError: No module named 'django'`. (`which node npm docker` -> none installed in host sandbox.)

---

## 2. Logic Chain

1. Under `ORIGINAL_REQUEST.md` (`Integrity mode: development`), prohibited patterns are hardcoded test results, facade implementations, fabricated verification outputs, self-certifying/cheating tests, and (per dispatch) weakened security guards or out-of-scope mutations (`main` or unowned files).
2. Observation 1.2 demonstrates `test_partial_cart_preserved` uses zero mocks, executes real API endpoints and real `procesar_compra` / `CancelarPedidoPendienteView` / `limpiar_carrito_por_venta` code paths, and preserves `pendiente_igual` and lock hierarchy in `compras.py`.
3. Observation 1.3 and 1.4 demonstrate all 18 M3 files contain genuine implementations with zero `NotImplementedError`, zero skipped tests, zero `PASS`/`FAIL` literals, zero pre-populated result artifacts, strict `.agents/teamwork/` metadata hygiene, strict 4-file ownership for `worker_m3_i2`, and an untouched `main` branch (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`).
4. Observation 1.5 confirms all runnable checks pass (`versionamiento.py`, 22 `tests/` unit tests, AST parse of 72 `.py` files), and `worker_m3_i2/handoff.md` accurately reported the absence of Django in the host sandbox rather than fabricating test results.
5. Therefore, no integrity violation exists; the work product is **CLEAN**.

---

## 3. Caveats

1. **Django / Node Runtimes Absent in Sandbox**: `django`, `node`, `npm`, and `docker` are not installed in this host sandbox (`ModuleNotFoundError: No module named 'django'`). Consequently, live execution of `python3 manage.py check`, `python3 manage.py makemigrations --check --dry-run`, `python3 manage.py test autenticacion --noinput`, and `npm run build` could not run here and remains to be verified in CI/Docker with Django + PostgreSQL + Node.

---

## 4. Conclusion

**Verdict**: **CLEAN**

Milestone `M3_checkout_wompi_tz` Iteration 2 (`worker_m3_i2`) and the full M3 diff (`P0-01`..`P0-05`) pass all forensic integrity checks under `development` mode: `test_partial_cart_preserved` is an authentic, unmocked integration test; no facades, hardcoded test outputs, skipped tests, weakened guards, or fabricated verification claims were found; `worker_m3_i2` respected its 4-file ownership; and `main` remains untouched at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`.

---

## 5. Verification Method

Run independently:
```bash
git rev-parse --abbrev-ref HEAD   # docs/mej-005-pagos
git rev-parse main                # 8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7
python3 scripts/versionamiento.py check
python3 -m unittest discover -s tests -v
python3 -c "import ast, glob; files = sorted(glob.glob('amazoniaviva/**/*.py', recursive=True) + glob.glob('autenticacion/**/*.py', recursive=True)); [ast.parse(open(f, encoding='utf-8').read(), filename=f) for f in files]; print(f'AST OK: {len(files)} files')"
```
And in CI/Docker with Django + PostgreSQL + Node:
```bash
python3 manage.py check
python3 manage.py makemigrations --check --dry-run
python3 manage.py test autenticacion --noinput
cd frontend_project && npm ci && npm run build
```
**Invalidation conditions**:
- Any modification to `main` (`git rev-parse main != 8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`).
- Any failure in `autenticacion` tests (specifically `SecurityTests.test_partial_cart_preserved`) or `makemigrations --check --dry-run` in CI/Docker.
