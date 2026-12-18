# Handoff Report — `explorer_m5_2` (`M5_auth_legal_mocks` / `P0-10`)

**Summary**: `VerificarCredenciales` (`autenticacion/views.py:1586-1639`, `autenticacion/urls.py:10,65`) and `autenticacion/fixtures/datos_gobierno.json` form a `2s`-sleeping mock consumed exclusively by `frontend_project/src/components/perfil/InformacionAvanzada.vue` (inside `perfil-empresa.vue`, not `signup.vue`), while `frontend_project/src/components/dashboard.vue:51-235` falls back to fabricated hardcoded KPI numbers (`$45.680.000`, `$28.340.000`, etc.) on loading, error, or role mismatch. The remediation removes the mock endpoint and fixture completely, replaces `InformacionAvanzada.vue`'s simulated verifier with direct format-validated `PATCH /api/perfil/` persistence + an honest manual-verification notice (plus truthful `proveedor_validado`/badge semantics), and strips all numeric fallbacks from `dashboard.vue` in favor of explicit loading/error/retry/empty states.

---

## 1. Observation

### 1.1 Repository Search & Branch Verification
- **Branch**: `docs/mej-005-pagos` (confirmed via `git branch --show-current`).
- **Repo-wide grep** for `VerificarCredenciales|verificar-credenciales|verificar_credenciales|datos_gobierno|Simulación|simulacion|12345|DEMO|demo|fallback|mock|proveedor_validado` (and word-boundary grep for `nit|rnt|rut|verificar|roleConfigs|DashboardKPIsView`) identified all occurrences across backend, frontend, migrations, tests, and docs.

### 1.2 Backend Mock Verifier (`VerificarCredenciales` & `datos_gobierno.json`)
- **`autenticacion/fixtures/datos_gobierno.json:1-5`**:
  ```json
  {
      "NIT": ["900123456", "800555666", "700111222"],
      "RNT": ["45678", "12345", "99999"],
      "RUT": ["123456789-0", "101020202-5", "987654321-1"]
  }
  ```
- **`autenticacion/views.py:15,18,1586-1639`** *(note: line numbers shifted from `~1552-1604` due to prior M1-M4 edits; `import time` on line 15 and `import os` on line 18 are used **only** inside `VerificarCredenciales`)*:
  ```python
  # --- VISTA MOCK PARA VALIDACIÓN DE CREDENCIALES LEGALES ---
  class VerificarCredenciales(APIView):
      throttle_classes = [CredentialsThrottle]
      ...
      def post(self, request):
          ...
          # 1. Simular latencia de red (2 segundos asíncronos en el cliente)
          time.sleep(2)
          # 2. Leer base de datos mock
          fixture_path = os.path.join(settings.BASE_DIR, 'autenticacion', 'fixtures', 'datos_gobierno.json')
          ...
              if str(numero) in [str(x) for x in lista_blanca]:
                  return Response({
                      "valido": True,
                      "mensaje": f"El {tipo} {numero} ha sido verificado exitosamente en la base de datos del Estado."
                  }, status=status.HTTP_200_OK)
  ```
- **`autenticacion/urls.py:10,65`**:
  - Line 10 imports `VerificarCredenciales` from `.views`.
  - Line 65 registers `path("verificar-credenciales/", VerificarCredenciales.as_view(), name="verificar_credenciales"),`.

### 1.3 Frontend Credential UI (`InformacionAvanzada.vue`, `perfil-empresa.vue`, `signup.vue`)
- **`frontend_project/src/components/perfil/InformacionAvanzada.vue:3-66,189-294`** (mounted inside `frontend_project/src/views/perfil-empresa.vue:148`):
  - Line 12: `<h3 class="text-sm font-bold text-slate-800">Verificador RUES / RNT (Simulación)</h3>`
  - Line 13: `<p class="text-xs text-slate-500">Valida tus documentos legales contra la base de datos nacional.</p>`
  - Lines 21-27: `<select>` only offers `NIT` and `RUT` (omits `RNT`, although `reverificarRNT()` at line 285 sets `verificationForm.tipo = 'RNT'`).
  - Line 51: `{{ isLoading ? 'Consultando RUES...' : 'Verificar Identidad' }}`
  - Lines 218-223: `esCampoBloqueado(campo)` returns `true` unconditionally for `['nit', 'rnt', 'rut']` (`if (['nit', 'rnt', 'rut'].includes(campo)) return true`), completely preventing manual entry.
  - Lines 242-258: Calls `clienteAxios.post('api/verificar-credenciales/', { tipo, numero })`, and only on mock `200` does it `PATCH api/perfil/` with `{ [campo]: verificationForm.numero }`.
  - Lines 195-203: Comment says `300 segundos para la prueba` while formula uses `2592000000` ms (30 days) on `rnt_registrado_at || date_joined`.
- **`frontend_project/src/views/perfil-empresa.vue:31-36,281,339-341,357-364`**:
  - Lines 31-35: Unconditionally displays badge `"Perfil verificado"` for every `Agencia`/`Proveedor` regardless of legal documents or admin verification.
  - Lines 361-363: Basic-info `guardar()` sends `nit: perfil.nit, rut: perfil.rut, rnt: perfil.rnt` on every save (if initialized/empty, sends `""`).
- **`frontend_project/src/views/signup.vue:1-486`**:
  - Verified directly: `signup.vue` does **not** import or call `/api/verificar-credenciales/`, does **not** reference `datos_gobierno`, and does **not** ask for `nit`, `rnt`, or `rut`.
  - `signup.vue:65-82` calls `api/verificaremail/` only to check uniqueness of `email`, `username`, and `numero_identidad` (`autenticacion/views.py:86-113`).
  - `signup.vue` currently lacks any T&C / Ley 1581 privacy checkbox (handled alongside the legal pages task in `M5`).

### 1.4 Unverified `proveedor_validado` / Trust Badges Tied to `nit`/`rnt`/`rut`
- **`autenticacion/views.py:647`** (`CatalogoTours`):
  ```sql
  (CASE WHEN (a.nit IS NOT NULL OR a.rut IS NOT NULL OR a.rnt IS NOT NULL) THEN TRUE ELSE FALSE END) AS proveedor_validado,
  ```
- **`autenticacion/views.py:800`** (`CatalogoProductos`):
  ```sql
  (CASE WHEN (pr.nit IS NOT NULL OR pr.rut IS NOT NULL) THEN TRUE ELSE FALSE END) AS proveedor_validado,
  ```
  *(Note: In SQL, `'' IS NOT NULL` evaluates to `TRUE`, so even an empty string marks `proveedor_validado = True`.)*
- **`autenticacion/serializers.py:469-470,528-529`**: `get_proveedor_validado` returns `bool(obj.agencia.nit or obj.agencia.rut or obj.agencia.rnt)` / `bool(obj.proveedor.nit or obj.proveedor.rut)`.
- **`autenticacion/serializers.py:858-971`** (`AgenciaPerfilSerializer`, `ProveedorPerfilSerializer`):
  - Enforces immutability of `nit`/`rut` once non-empty (`current_val and current_val != attrs[field]`) and `rnt` 30-day lock (`timedelta(days=30)` with stale comment `"300 segundos (5 min)"` at line 891).
  - Performs **zero format validation** on `nit`, `rnt`, `rut` (accepts arbitrary strings or `""`).
  - Note `seed_users.py:59` generates NITs in `900XXXXXX-X` format and `tests.py:1838` uses `nit='900123456'`.
- **Frontend trust claims**:
  - `frontend_project/src/components/catalogo/tarjeta-tour.vue:91-98`: `"Verificación legal"` (`title="Toda la documentación legal de esta agencia está verificada."`).
  - `frontend_project/src/components/catalogo/tarjeta-producto.vue:48-55`: `"Verificación legal"` (`title="Toda la documentación legal de este proveedor está verificada."`).
  - `frontend_project/src/components/perfil/VistaPerfilPublico.vue:155,216-221`: renders blue shield + `"Validado"` when `perfil.nit || perfil.rut`.
  - `frontend_project/src/views/perfil-turista.vue:27-30`: renders `"Viajero Verificado"` unconditionally.

### 1.5 Dashboard Demo Fallback KPIs & Other Stats Views
- **Actual file path**: `frontend_project/src/components/dashboard.vue` (there is no `frontend_project/src/views/dashboard.vue`; routed at `/panel/dashboard` via `frontend_project/src/router/index.js:5,49-51`).
- **`frontend_project/src/components/dashboard.vue:50-182`**: `roleConfigs` defines hardcoded fabricated numbers & trends:
  - `agencia`: `"Ingresos Totales": "$45.680.000"` (`"+18% este mes"`), `"Tours Vendidos": "156"` (`"+12% este mes"`), `"Satisfacción Promedio": "4.8 ★"` (`"Basado en 89 reseñas"`), `"Reservas Pendientes": "12"` (`"Requiere atención"`).
  - `proveedor`: `"Total Productos Vendidos": "234"` (`"+12% desde el mes pasado"`), `"Ingresos Totales": "$28.340.000"` (`"+18% desde el mes pasado"`), `"Productos Activos": "4"`, `"Pedidos Pendientes": "8"`, `"Calificación Promedio": "4.7 ★"`, `"Total Clientes": "42"`.
  - `turista`: `"Mis Reservas": "Activas"`, `"Mis Experiencias": "Fotos y Reseñas"`.
  - `invitado`: `"Tours Disponibles": "+50"`, `"Destinos Únicos": "Amazonía"`.
- **`dashboard.vue:192-235`**:
  - `fetchKPIs()` calls `GET api/dashboard/stats/?months=...&month=...&year=...`. On error (`catch (error)`), it only calls `console.error(...)` and leaves `kpisData.value = []` with no error UI.
  - `currentConfig` falls back to `roleConfigs['proveedor']` if `userRole.value` is unknown (`roleConfigs[userRole.value] || roleConfigs['proveedor']`), and whenever `kpisData.value.length === 0` (during loading, on API failure, or on title mismatch), it renders the fabricated demo numbers from `roleConfigs`.
  - Line 423 hardcodes `<option v-for="y in [2024, 2025, 2026]" ...>`.
  - Lines 444 & 449 use `v-html` on static icon/watermark SVG paths defined inside `roleConfigs`.
- **Backend `DashboardKPIsView`** (`autenticacion/views.py:1091-1410`):
  - Requires `IsEmpresa` (`Agencia` or `Proveedor`; returns `403` for `turista`).
  - Returns exact KPI titles matching `dashboard.vue`:
    - `agencia`: `"Ingresos Totales"`, `"Tours Vendidos"`, `"Satisfacción Promedio"`, `"Reservas Pendientes"`.
    - `proveedor`: `"Total Productos Vendidos"`, `"Ingresos Totales"`, `"Productos Activos"`, `"Pedidos Pendientes"`, `"Calificación Promedio"`, `"Total Clientes"`.
- **Other dashboard/stats & `12345`/demo occurrences checked**:
  - `frontend_project/src/views/experiencias-dashboard.vue:5,20-31`: initializes `metrics = { total: 0, completadas: 0, pendientes: 0 }` (zeros, no fabricated demo numbers; silent console error is tracked under `P1-10` in `M6b`).
  - `frontend_project/src/composables/useUserStats.js:5-6,27-29`: initializes `0` counts, no fabricated demo numbers.
  - `frontend_project/src/views/home.vue:94-99,489`: static marketing counters (`120+`, `4,800+`, `38`, `98%`) — already assigned to `M6b_p1_frontend` (`P1-10`) in `PROJECT.md:31`.
  - `frontend_project/src/components/footer.vue:81`: `© 2026 Amazonia Viva. RNT No. 12345. Todos los derechos reservados.` — part of `P0-10` legal/RNT remediation in `M5`.
  - `frontend_project/src/views/pago.vue:786`: HTML comment mentions `mockup genérico`, renders `"Cargando carrito... / O no hay items"` (no fake monetary values).

### 1.6 Existing Tests (`autenticacion/tests.py`)
- **0 tests** in `autenticacion/tests.py` import, call, or reference `VerificarCredenciales`, `/api/verificar-credenciales/`, or `datos_gobierno.json`.
- `autenticacion/tests.py:1838` sets `nit='900123456'` when creating a test `Agencia` for `ExportarDespachoProveedorAPIView` (`M2`).
- `autenticacion/tests.py:1981-2001,2218-2222` tests `GET /api/dashboard/stats/` and asserts the exact `title` keys listed above (`'Ingresos Totales'`, `'Tours Vendidos'`, `'Satisfacción Promedio'`, `'Total Productos Vendidos'`, `'Total Clientes'`).

---

## 2. Logic Chain

1. **Why `VerificarCredenciales` + `datos_gobierno.json` breaks production onboarding**: Because `InformacionAvanzada.vue:220` locks `nit`, `rnt`, and `rut` inputs and only saves values that pass `POST api/verificar-credenciales/` (which sleeps 2s and checks a 9-entry static JSON whitelist), **no real agency or provider can register a real NIT/RNT/RUT** unless it happens to be `"900123456"` or `"12345"`. Simply deleting `VerificarCredenciales` without unlocking and validating `InformacionAvanzada.vue` + `AgenciaPerfilSerializer` / `ProveedorPerfilSerializer` would leave legal registration permanently broken.
2. **Why `signup.vue` should NOT receive mock credential verification**: `signup.vue` does not collect NIT/RNT/RUT at all (and shouldn't query a fake government API). Keeping NIT/RNT/RUT registration in `InformacionAvanzada.vue` (`perfil-empresa.vue` → `PATCH /api/perfil/`) preserves the existing registration contract while replacing the `(Simulación)` verifier with real format validation and an explicit manual/administrative review notice.
3. **Why `proveedor_validado` and badge copy must be corrected alongside mock removal**: Currently, entering any string (or even `""` via `perfil-empresa.vue:361-363` due to SQL `IS NOT NULL`) causes `CatalogoTours`/`CatalogoProductos` and UI cards (`tarjeta-tour.vue`, `tarjeta-producto.vue`, `VistaPerfilPublico.vue`, `perfil-empresa.vue`) to assert `"Toda la documentación legal... está verificada"` / `"Perfil verificado"`. Even after removing `VerificarCredenciales`, leaving that copy unchanged would continue misrepresenting self-declared numbers as externally verified credentials.
4. **Why `dashboard.vue` leaks fabricated revenue in production**: `roleConfigs` embeds concrete monetary and operational figures (`$45.680.000`, `$28.340.000`) directly inside the template data source. Because `currentConfig` returns `roleConfigs` verbatim whenever `kpisData.value.length === 0` (loading, network error, 401/403, or role fallback to `'proveedor'`), users see fake revenue instead of loading/error states. Separating structural card metadata from fetched data and enforcing explicit loading/error/empty/role states eliminates all fabricated KPIs while preserving exact title matching with `DashboardKPIsView`.

---

## 3. Caveats

1. **Test execution environment**: Per `INFORME_DIAGNOSTICO.md:17,45`, this sandbox lacks `django`, `node`, `npm`, and `docker` runtimes, so runtime tests/builds could not be executed locally during this read-only investigation.
2. **Scope split inside `P0-10` / `M5_auth_legal_mocks`**:
   - This specification covers the mock/simulation & demo KPIs slice of `P0-10` (`VerificarCredenciales`, `datos_gobierno.json`, `InformacionAvanzada.vue`, `signup.vue` check, `proveedor_validado` truthfulness, `dashboard.vue`, and `autenticacion/tests.py`).
   - Other `P0-10` sub-items (`footer.vue` `RNT No. 12345` configurable setting, `/terminos` & `/privacidad` pages + `signup.vue` legal checkbox, cancellation policy unification) and `P0-09` (email verification & password reset) share `M5` and migration `0022_*` sequencing (`PROJECT.md:53`); `M5` implementers should coordinate migration `0022_*` if adding the optional `documentos_verificados_admin` field (Option B in §4.4).
3. **`home.vue` static stats & `experiencias-dashboard.vue` silent catch**: Already scoped to `M6b_p1_frontend` (`P1-10`) per `PROJECT.md:31` and do not contain fake fallback KPIs in `dashboard.vue`.

---

## 4. Conclusion — Exact Remediation Specification (`M5_auth_legal_mocks`)

### 4.1 Remove Backend Mock Endpoint & Fixture
1. **Delete file**: `autenticacion/fixtures/datos_gobierno.json`.
2. **Edit `autenticacion/views.py`**:
   - Remove unused `import time` (line 15) and `import os` (line 18).
   - Remove `class VerificarCredenciales(APIView)` and its `# --- VISTA MOCK ... ---` header (lines 1586-1639).
3. **Edit `autenticacion/urls.py`**:
   - Remove `VerificarCredenciales` from the `.views` import (line 10).
   - Remove `path("verificar-credenciales/", VerificarCredenciales.as_view(), name="verificar_credenciales"),` (line 65).
   - Any request to `/api/verificar-credenciales/` now returns standard `404 Not Found`.

### 4.2 Add Real Format Validation & Empty-String Normalization in `autenticacion/serializers.py`
In `AgenciaPerfilSerializer` (`serializers.py:858-927`) and `ProveedorPerfilSerializer` (`serializers.py:929-971`):
1. Normalize `nit`, `rut`, and (for `Agencia`) `rnt` by stripping whitespace and converting empty strings `""` to `None` (so blank values are never stored as `""` and never trip SQL `IS NOT NULL`).
2. Add regex format validation when a non-empty value is provided:
   - `nit` / `rut`: `^\d{6,12}(-\d)?$` (supports both `900123456` from `tests.py:1838` and `900123456-7` from `seed_users.py:59`).
   - `rnt`: `^\d{4,10}$` (numeric RNT registry code).
   - Clear messages on invalid format, e.g.: `"Ingresa un NIT válido (6 a 12 dígitos, con dígito de verificación opcional separado por guion)."` / `"Ingresa un RNT válido (4 a 10 dígitos numéricos)."`
3. Keep immutability rules:
   - `nit` and `rut` cannot be overwritten once set (`current_val and current_val != new_val`).
   - `rnt` keeps its 30-day renewal lock (`timedelta(days=30)`), and fix the stale comment at `serializers.py:891` (`"300 segundos (5 min)"` → `"30 días"`).
   - If `new_val is None` when `current_val` is already set and the key wasn't explicitly changed, ignore/reject clearing an existing legal document rather than overwriting it with `None`.
4. **In `frontend_project/src/views/perfil-empresa.vue:357-364`**:
   - In `guardar()` (Info Básica), do **not** include `nit`, `rut`, `rnt` in the `PATCH api/perfil/` payload unless non-empty (or remove them from basic profile `guardar()` altogether since Info Avanzada persists them independently).

### 4.3 Replace `(Simulación)` UI in `InformacionAvanzada.vue` (and Confirm `signup.vue` Behavior)
1. **`frontend_project/src/components/perfil/InformacionAvanzada.vue`**:
   - **Remove** the entire `SECCIÓN 1: VERIFICADOR DE CREDENCIALES (MOCK)` block (lines 3-66), `clienteAxios.post('api/verificar-credenciales/', ...)`, `verificationForm`, `reverificarRNT()`, and `'Consultando RUES...'` / `"(Simulación)"` copy.
   - **Unlock direct input** for unregistered fields: change `esCampoBloqueado(campo)` so a field is locked **only when already registered** (`Boolean(props.perfilData[campo])`, except `rnt` when `isRNTExpired` is `true` so an agency can update an expired RNT after 30 days).
   - **Add client-side format validation** matching backend (`NIT`/`RUT`: `/^\d{6,12}(-\d)?$/`, `RNT`: `/^\d{4,10}$/`) and a `"Guardar documentación legal"` button that calls `PATCH api/perfil/` with only the newly entered/modified non-empty fields, displaying inline field/server errors (`error.response?.data?.nit?.[0]`, etc.) and success feedback.
   - **Replace simulated verification copy with an honest manual-review notice**:
     - Info banner: `"Registro documental: ingresa tu NIT, RUT y RNT (si eres agencia). La plataforma valida el formato del documento; la verificación oficial ante RUES/RNT se realiza de forma administrativa manual (no automática). Para correcciones, contacta a soporte."`
     - Change badge labels on registered fields from `"Verificado"` to `"Registrado"` (or `"Pendiente de revisión"` / `"Verificado por administración"` if Option B below is chosen).
   - Clean up stale comment at line 195 (`300 segundos para la prueba` → `30 días`).
2. **`frontend_project/src/views/signup.vue`**:
   - Keep `signup.vue` free of RNT/NIT/RUT mock calls (it already does not call `/api/verificar-credenciales/`).
   - *(Note: `signup.vue` still receives the T&C / Ley 1581 acceptance checkbox and email-verification flow under the sibling `M5` tasks.)*

### 4.4 Fix `proveedor_validado` & Unverified Trust Badges
1. **Fix SQL & Serializer empty-string bug**:
   - `autenticacion/views.py:647` (`CatalogoTours`):
     `NULLIF(BTRIM(a.nit), '') IS NOT NULL OR NULLIF(BTRIM(a.rut), '') IS NOT NULL OR NULLIF(BTRIM(a.rnt), '') IS NOT NULL` *(or in SQLite/Postgres portable SQL: `(COALESCE(TRIM(a.nit), '') <> '' OR COALESCE(TRIM(a.rut), '') <> '' OR COALESCE(TRIM(a.rnt), '') <> '')`)*.
   - `autenticacion/views.py:800` (`CatalogoProductos`):
     `(COALESCE(TRIM(pr.nit), '') <> '' OR COALESCE(TRIM(pr.rut), '') <> '')`.
   - `autenticacion/serializers.py:470,529`: use `.strip()` checks (`bool((obj.agencia.nit or '').strip() or ...)`).
2. **Eliminate false "legally verified" claims (2 options — Option B recommended if `M5` owns migration `0022_*`)**:
   - **Option B (Recommended, admin-verified truth)**: Add `documentos_verificados_admin = models.BooleanField(default=False)` to `Agencia` and `Proveedor` in `M5`'s migration `0022_*` (exposed in Django Admin `autenticacion/admin.py`, **never** writable via `AgenciaPerfilSerializer`/`ProveedorPerfilSerializer` — `read_only=True`). Compute `proveedor_validado` from `documentos_verificados_admin = TRUE` (and expose `documentacion_registrada` if desired).
   - **Option A (Minimal if no schema change for `proveedor_validado`)**: Keep `proveedor_validado` backed by non-empty `nit`/`rut`/`rnt`, **and** update all misleading copy:
     - `tarjeta-tour.vue:91-98` & `tarjeta-producto.vue:48-55`: `"Verificación legal"` (`"Toda la documentación legal... está verificada."`) → `"Doc. registrada"` (`"El operador registró NIT/RNT/RUT en la plataforma."`) vs `"Sin documentación"`.
     - `VistaPerfilPublico.vue:220`: `"Validado"` → `"Documentación registrada"`.
     - `perfil-empresa.vue:34`: replace unconditional `"Perfil verificado"` with role/status badge (`perfil.nit || perfil.rut || perfil.rnt ? 'Documentación registrada' : 'Documentación pendiente'`).
     - `perfil-turista.vue:29`: `"Viajero Verificado"` → `"Cuenta de Viajero"` (or email-verified badge once `P0-09` lands).

### 4.5 Remove Demo Fallback KPIs in `frontend_project/src/components/dashboard.vue`
1. **Replace `roleConfigs` (`dashboard.vue:51-182`) with structural-only `roleMetadata`**:
   - Keep only `header`, `gridClass`, `theme`, and `kpiTemplates` (`title`, `link`, `icon`, `watermark`) for `'agencia'` and `'proveedor'`.
   - **Delete all hardcoded numeric `value`, `trend`, and `trendType` strings** (`"$45.680.000"`, `"156"`, `"4.8 ★"`, `"Basado en 89 reseñas"`, `"12"`, `"234"`, `"$28.340.000"`, `"4"`, `"8"`, `"4.7 ★"`, `"42"`, `"+50"`, `"Amazonía"`).
   - **Remove `'invitado'` and `'turista'` fake configs** and remove the `|| roleConfigs['proveedor']` fallback at line 216. If `userRole.value` is not `'agencia'` or `'proveedor'`, render an explicit unauthorized/empty state and skip calling `api/dashboard/stats/`.
2. **Add explicit loading / error / empty / retry states**:
   - State refs: `isLoading = ref(true)`, `errorMsg = ref('')`, `hasLoaded = ref(false)`.
   - In `fetchKPIs()`:
     - Reset `errorMsg.value = ''`; on failure (`catch`), set `errorMsg.value = error.response?.data?.error || 'No se pudieron cargar las métricas del panel. Intenta nuevamente.'` and `kpisData.value = []` (never show stale/fabricated numbers).
     - On success, set `kpisData.value = Array.isArray(data?.kpis) ? data.kpis : []`, `chartData.value = data?.chart_data || { labels: [], series: [] }`, `monthlyChartData.value = data?.monthly_chart_data || { labels: [], series: [] }`, `hasLoaded.value = true`.
   - In `currentConfig` & template:
     - **While `isLoading`**: render skeleton loading blocks inside KPI cards (no fake numbers).
     - **When `errorMsg`**: render a visible error banner (`role="alert"`) with a `"Reintentar"` button (`@click="fetchKPIs"`); KPI cards show `"—"` / `"Sin datos"` (never demo figures) and chart sections show `"Error al cargar los datos"`.
     - **When loaded with real data**: map each `kpiTemplate` by exact `title` against `kpisData.value`; if a title is missing, show `value: '—'`, `trend: 'Sin datos disponibles'`, `trendType: 'neutral'`. Zero-sales accounts naturally display `$0`, `0`, `0.0 ★` as returned by `DashboardKPIsView`.
   - **Dynamic year selector (`dashboard.vue:423`)**: compute `[currentYear - 2, currentYear - 1, currentYear]` instead of hardcoded `[2024, 2025, 2026]`.

### 4.6 Required Automated Tests in `autenticacion/tests.py`
Add a dedicated `TestCase` (e.g., `LegalVerificationRemovalTests` + extension to `DashboardKPIs` tests):
1. `test_verificar_credenciales_and_mock_fixture_removed`:
   - `os.path.exists(os.path.join(settings.BASE_DIR, 'autenticacion', 'fixtures', 'datos_gobierno.json'))` is `False`.
   - `hasattr(views, 'VerificarCredenciales')` is `False`.
   - `POST /api/verificar-credenciales/` (authenticated as `agencia`, `proveedor`, and `turista`) returns `404`.
2. `test_perfil_legal_fields_direct_save_format_validation_and_immutability`:
   - `PATCH /api/perfil/` as `agencia` with real arbitrary valid NIT (`'901888777-2'`), RUT (`'901888777-2'`), and RNT (`'78452'`) returns `200` and persists without requiring `datos_gobierno.json`.
   - `PATCH /api/perfil/` with invalid `nit` (`'ABC-1'`, `'123'`) or invalid `rnt` (`'12'`, `'RNT-123'`) returns `400`.
   - `PATCH /api/perfil/` with blank `nit: ''` normalizes to `None`/does not cause `proveedor_validado=True` in `GET /api/catalogo/tours/` or `GET /api/catalogo/productos/`.
   - Subsequent `PATCH /api/perfil/` attempting to change an already-saved `nit` or `rut` returns `400` (immutability preserved).
   - *(If Option B is implemented)*: `PATCH /api/perfil/` cannot set `documentos_verificados_admin=True`, and `CatalogoTours`/`CatalogoProductos` return `proveedor_validado=False` until `documentos_verificados_admin=True` is set server-side.
3. `test_dashboard_kpis_zero_state_and_role_restriction`:
   - Fresh `Agencia` and `Proveedor` with zero sales calling `GET /api/dashboard/stats/` receive `200` with `Ingresos Totales == '$0'`, `Tours Vendidos == '0'` / `Total Productos Vendidos == '0'`, and empty/zero chart series (no demo numbers).
   - `Turista` calling `GET /api/dashboard/stats/` receives `403`.

---

## 5. Verification Method

Once implemented in `M5_auth_legal_mocks`, independently verify with:
1. **Absence of mock symbols & files**:
   ```bash
   test ! -f autenticacion/fixtures/datos_gobierno.json
   grep -rnE "VerificarCredenciales|verificar-credenciales|datos_gobierno|Verificador RUES / RNT|Simulación|\$45\.680\.000|\$28\.340\.000" autenticacion/ frontend_project/src/
   # Expected: exit code 1 (0 matches)
   ```
2. **Backend validation & tests** (in CI / Django environment):
   ```bash
   python manage.py check
   python manage.py makemigrations --check --dry-run
   python manage.py test autenticacion --noinput
   python scripts/versionamiento.py check
   ```
3. **Frontend build & manual/E2E verification** (in CI / Node environment):
   ```bash
   cd frontend_project && npm ci && npm run build
   ```
   - Inspect `InformacionAvanzada.vue` in `/perfil` ("Info Avanzada"): verify NIT/RUT/RNT inputs are editable when empty, validate format, save via `PATCH /api/perfil/`, lock after save, and show the non-simulated manual verification notice.
   - Inspect `/panel/dashboard`: verify skeleton on load, real `$0`/numeric data on `200`, and visible error banner + `"Reintentar"` button (with zero fabricated numbers) when `/api/dashboard/stats/` returns `500` or network error.

**Invalidation conditions**:
- Any remaining reference to `datos_gobierno.json`, `/api/verificar-credenciales/`, `time.sleep(2)` in credential checks, or hardcoded numeric KPI strings in `dashboard.vue` invalidates completion.
- Leaving `nit`/`rnt`/`rut` locked in `InformacionAvanzada.vue` after removing `/api/verificar-credenciales/` invalidates onboarding.
