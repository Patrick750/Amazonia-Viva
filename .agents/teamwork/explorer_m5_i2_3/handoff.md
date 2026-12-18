# Investigation & Fix Design Report — `explorer_m5_i2_3` (`M5_auth_legal_mocks` Iteration 2)

- **Type**: Hard Handoff (Investigation Complete)
- **Branch**: `docs/mej-005-pagos`
- **Protected Branch (`main`)**: `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (verified untouched)
- **Summary**: Confirmed all three `reviewer_m5_2` findings (`GestionReservas.vue` `COP 0` on null `monto_reembolso`, `GestionReservas.vue` optimistic `unshift` missing `estado`/`cancelado_por`, and `signup.vue` missing `429` + field-level error surfacing), designed exact `before -> after` patches, and verified via repo-wide grep that no other M5 frontend file has a `formatCurrency(val || 0)` or null-coercion defect on M5 fields.

---

## 1. Observation

### 1.1 `GestionReservas.vue` & `GestionLogisticaAgenciaAPIView` (Findings 1 & 3)

- **`autenticacion/views.py:2280-2319`** (`GestionLogisticaAgenciaAPIView.get`):
  ```python
  for dc in detalles_cancelados:
      p_info = next((p for p in paquetes_list if p['id'] == dc.paquete_id), None)
      reserva_fecha = ReservaFecha.objects.filter(venta=dc.venta, paquete_id=dc.paquete_id).first()
      precio_total_item = float((dc.precio_unitario or Decimal('0.00')) * (dc.cantidad or 1))
      if dc.estado == 'Rechazado':
          cancelado_por = 'Agencia'
          porcentaje_reembolso = 100
          monto_reembolso = precio_total_item
      elif dc.estado in ('Reembolso', 'Reembolsado'):
          cancelado_por = 'Pasarela'
          porcentaje_reembolso = 100
          monto_reembolso = precio_total_item
      else:
          cancelado_por = 'Turista'
          porcentaje_reembolso = None
          monto_reembolso = None
      cancelaciones_list.append({
          'id_reserva': f"{dc.venta.id}",
          'paquete_nombre': p_info['nombre'] if p_info else "Paquete",
          'fecha_salida': str(reserva_fecha.fecha) if reserva_fecha else "N/A",
          'fecha_cancelacion': str(timezone.localdate(dc.venta.fecha)),
          'estado': dc.estado,
          'cancelado_por': cancelado_por,
          'porcentaje_reembolso': porcentaje_reembolso,
          'monto_reembolso': monto_reembolso,
      })
  ```
- **`autenticacion/views.py:2342, 2445`** (`GestionLogisticaProveedorAPIView.get`): initializes `cancelaciones_list = []` (suppliers do not use the `'cancelaciones'` tab; `GestionReservas.vue:562-575` only includes `{ id: 'cancelaciones', name: 'Cancelaciones' }` for `agencia`).
- **`autenticacion/views.py:2461-2464`** (`GestionAnularReservaAgenciaAPIView.post`): calls `cancelar_tour(request.data.get('id_detalle'), request.user, agencia=True)` which sets `detalle.estado = 'Rechazado'`.
- **`frontend_project/src/components/perfil/GestionReservas.vue:391-396`** (Desktop table cell):
  ```html
  <td class="px-8 py-6 text-right text-rose-500">
    <span class="text-[10px] font-black uppercase tracking-widest block mb-1">
      {{ ['Rechazado', 'Reembolso', 'Reembolsado'].includes(cancelado.estado) || ['Agencia', 'Pasarela'].includes(cancelado.cancelado_por) ? 'REEMBOLSO 100%' : 'VALOR RESERVA (VER POLÍTICA)' }}
    </span>
    <span class="font-black text-lg tracking-tighter">COP {{ formatCurrency(cancelado.monto_reembolso) }}</span>
  </td>
  ```
- **`frontend_project/src/components/perfil/GestionReservas.vue:416-421`** (Mobile card footer):
  ```html
  <div class="flex justify-between items-center border-t border-white/5 pt-4 relative z-10">
     <span class="text-[8px] font-black text-rose-500 uppercase tracking-[0.2em]">
       {{ ['Rechazado', 'Reembolso', 'Reembolsado'].includes(cancelado.estado) || ['Agencia', 'Pasarela'].includes(cancelado.cancelado_por) ? 'REEMBOLSO 100%' : 'CANCELADO POR TURISTA · VER POLÍTICA' }}
     </span>
     <span class="font-black text-rose-500 text-base tracking-tighter">COP {{ formatCurrency(cancelado.monto_reembolso) }}</span>
  </div>
  ```
- **`frontend_project/src/components/perfil/GestionReservas.vue:464`** (Confirmation modal):
  ```html
  <span class="font-black text-rose-500 text-xl md:text-2xl tracking-tighter">COP {{ formatCurrency(cancelModal.turista?.monto_total) }}</span>
  ```
  (`monto_total` is always populated for active reservations by `views.py:2249`.)
- **`frontend_project/src/components/perfil/GestionReservas.vue:766-773`** (`confirmarAnulacion`):
  ```js
  await axios.post(`${labels.value.apiBase}anular/`, { id_detalle: t.id_detalle })
  cancelaciones.value.unshift({ 
    id_reserva: t.id_transaccion, 
    paquete_nombre: selectedPackage.value.paquete.nombre, 
    fecha_salida: selectedDate.value, 
    fecha_cancelacion: new Date().toISOString(), 
    monto_reembolso: t.monto_total 
  })
  ```
- **`frontend_project/src/components/perfil/GestionReservas.vue:845`**:
  ```js
  const formatCurrency = (val) => new Intl.NumberFormat('es-CO').format(val || 0)
  ```

### 1.2 `signup.vue` & Auth Error Contracts (Finding 2)

- **`autenticacion/views.py:81-118`**:
  - `RegistroAgencia`, `RegistroProveedor`, `RegistroTurista` use `throttle_classes = [RegistroThrottle]` (`autenticacion/throttles.py:50-53`, `max_attempts = 10` per minute, returning HTTP `429` with DRF `{"detail": "..."}`) and return `serializers.errors` on `400 Bad Request`.
  - `VerificarEmail` (`views.py:120-124`), called inside `signup.vue:183-187` during `validarDatos()`, uses `throttle_classes = [CredentialsThrottle]` (`max_attempts = 5` per minute, also raising HTTP `429` inside `registrarCuenta()`'s `try` block).
- **`autenticacion/serializers.py:88-150`**:
  - `AgenciaSerializer` fields: `['id', 'nombre_agencia', 'username', 'email', 'numero_telefonico', 'password', 'acepta_terminos']`
  - `ProveedorSerializers` fields: `['id', 'nombre_empresa', 'username', 'email', 'numero_telefonico', 'password', 'acepta_terminos']`
  - `TuristaSerializers` fields: `['id', 'first_name', 'last_name', 'username', 'fecha_nacimiento', 'numero_identidad', 'email', 'numero_telefonico', 'password', 'acepta_terminos']`
- **`frontend_project/src/views/signup.vue:44-49, 284-297`**:
  - Field-level error refs exist: `MensajeErrorContraseña`, `MensajeErrorTelefono`, `MensejeErrorEmail`, `MensejeErrorUsername`, `MensajeErrorIdentidad`, `MensajeErrorTerminos` (rendered inline at lines `417`, `441`, `458`, `485`, `529`, `550`), plus top banner `errorGeneral` (rendered at line `376`).
  - Current `catch` block (`lines 284-297`):
    ```js
    } catch (error) {
      const data = error.response?.data
      if (data?.acepta_terminos?.[0]) {
        MensajeErrorTerminos.value = data.acepta_terminos[0]
      }
      errorGeneral.value = data?.mensaje
        || data?.error
        || data?.email?.[0]
        || data?.password?.[0]
        || data?.acepta_terminos?.[0]
        || (error.response
          ? 'No fue posible crear la cuenta. Revisa la información e inténtalo de nuevo.'
          : 'No pudimos conectar con el servicio. Comprueba tu conexión e inténtalo de nuevo.')
    }
    ```
- **Sibling auth views for parity**:
  - `frontend_project/src/views/login.vue:93-94`: checks `else if (error.response?.status === 429)` -> `'Demasiados intentos. Espera un minuto e inténtalo de nuevo.'`
  - `frontend_project/src/views/recuperar-password.vue:25-26`: identical `429` check and Spanish message.
  - `frontend_project/src/views/restablecer-password.vue:47-48`: identical `429` check and Spanish message.
  - `frontend_project/src/views/verificar-email.vue:80-81`: checks `if (error.response?.status === 429)` -> `'Demasiados intentos. Espera un minuto antes de solicitar otro correo.'`

### 1.3 Repo-Wide `formatCurrency` & Null-Coercion Audit Across `frontend_project/src/`

Executed:
- `grep -rnE "formatCurrency|Intl\.NumberFormat|\|\| 0" frontend_project/src/`
- `grep -rnE "\?\? 0|Number\([^)]*\)\s*\|\|\s*0|parseFloat\([^)]*\)\s*\|\|\s*0|parseInt\([^)]*\)\s*\|\|\s*0" frontend_project/src/`
- `grep -rn "formatPrecio\|politica_cancelacion\|reembolso" frontend_project/src/views/mis-reservas.vue frontend_project/src/views/pago.vue frontend_project/src/views/mis-productos.vue frontend_project/src/components/dashboard.vue`

Verified findings across all M5 surfaces:
- `frontend_project/src/components/perfil/GestionReservas.vue:395, 420, 845`: **Only** M5 surface coercing a nullable field (`cancelado.monto_reembolso`) to `0`.
- `frontend_project/src/views/mis-reservas.vue:82-83, 456-457`: `formatPrecio` (`v || 0`) is called only with `r.precio_total` and `r.precio_unitario`, both non-null totals. Cancellation modal (`lines 564-612`) displays percentage tiers and `"La devolución monetaria no es automática y se tramita mediante conciliación con soporte"` without formatting a null refund amount.
- `frontend_project/src/views/pago.vue:78-79, 768, 782, 800, 808, 817, 1030`: `formatPrecio` (`valor || 0`) is called only on computed cart/order totals (`subtotalTours`, `tarifaEcologica`, `totalFinal`, `resultadoPedido?.total`).
- `frontend_project/src/views/mis-productos.vue:223-226, 462`: `formatCOP` checks `isNaN(n) ? '—' : ...` (no `|| 0` coercion) on `order.precio_total`.
- `frontend_project/src/components/dashboard.vue:175-191`: Uses explicit `'—'` fallback for missing KPIs; charts receive backend numeric arrays (`chartData`, `monthlyChartData`) with empty-state guards (`lines 468-521`).
- `frontend_project/src/views/liquidacion.vue:50, 508` (`Number(v) || 0`, `saldos.retiros_realizados ?? 0`): `M4` scope (already passed gate; backend `vistas_liquidacion.py` returns `Decimal`/`float` balances, never `None` for these fields).
- `frontend_project/src/components/perfil/VistaPerfilPublico.vue:43-50`: `formatearMoneda` returns `'$0'` if `!valor` on package/product catalog prices (non-nullable).

---

## 2. Logic Chain

1. **Major Finding 1 (`GestionReservas.vue`)**:
   - From Observation 1.1, `GestionLogisticaAgenciaAPIView` explicitly emits `monto_reembolso: None` (`null` in JSON) and `porcentaje_reembolso: None` whenever `dc.estado == 'Cancelado'` (`cancelado_por = 'Turista'`).
   - `GestionReservas.vue:395` and `420` unconditionally call `formatCurrency(cancelado.monto_reembolso)`, which executes `new Intl.NumberFormat('es-CO').format(val || 0)` (`line 845`), turning `null` into `0` (`COP 0`).
   - Simultaneously, desktop `line 393` labels that cell `'VALOR RESERVA (VER POLÍTICA)'`. Paired with `COP 0`, the UI misleads agencies into believing every tourist-cancelled booking had a value/refund of `COP 0`.
   - Guarding both desktop and mobile templates with `cancelado.monto_reembolso !== null && cancelado.monto_reembolso !== undefined` preserves `COP 0` only if a real numeric `0` were ever returned while rendering `'Por conciliar'` (or `'Según política'`) for `null`/`undefined`. Updating the desktop label from `'VALOR RESERVA (VER POLÍTICA)'` to `'REEMBOLSO SEGÚN POLÍTICA'` aligns the heading with what is shown (`'Por conciliar'` or `'Según política'`), and keeps `'REEMBOLSO 100%'` for `Agencia`/`Pasarela` cancellations.

2. **Minor Finding 3 (`GestionReservas.vue`)**:
   - From Observation 1.1, `confirmarAnulacion()` (`lines 767-773`) pushes an optimistic entry into `cancelaciones.value` before `await fetchGestionReservas()` (`line 785`) refreshes the list.
   - Because the optimistic object lacks `estado` and `cancelado_por`, the template checks at `lines 382`, `393`, and `418` evaluate `['Rechazado', 'Reembolso', 'Reembolsado'].includes(undefined) || ['Agencia', 'Pasarela'].includes(undefined)` -> `false`, briefly classifying an agency-rejected reservation as `'CANCELADO POR TURISTA · VER POLÍTICA'` / `'REEMBOLSO SEGÚN POLÍTICA'`.
   - Including `estado: 'Rechazado', cancelado_por: 'Agencia'` (matching `GestionAnularReservaAgenciaAPIView` + `GestionLogisticaAgenciaAPIView`) in the `unshift` payload fixes the optimistic state immediately.

3. **Minor Finding 2 (`signup.vue`)**:
   - From Observation 1.2, both `api/verificaremail/` (`CredentialsThrottle`) and `api/signup/${rol}/` (`RegistroThrottle`) can respond with HTTP `429` (`{"detail": "..."}`), and DRF serializers (`AgenciaSerializer`, `ProveedorSerializers`, `TuristaSerializers`) can reject `username`, `numero_identidad`, `numero_telefonico`, `nombre_agencia`, `nombre_empresa`, `fecha_nacimiento`, or `non_field_errors` with HTTP `400`.
   - Checking `error.response?.status === 429` first provides the exact rate-limit UX used in `login.vue:93-94`, `recuperar-password.vue:25-26`, and `restablecer-password.vue:47-48`.
   - Extending the `errorGeneral.value` fallback chain to include `data?.detail || ... || data?.username?.[0] || data?.numero_identidad?.[0] || data?.numero_telefonico?.[0]` (and syncing field errors into `MensejeErrorEmail`, `MensejeErrorUsername`, `MensajeErrorIdentidad`, `MensajeErrorTelefono`, `MensajeErrorContraseña` alongside `MensajeErrorTerminos`) ensures no backend `429` or `400` validation reason is swallowed by the generic error fallback.

4. **Repo-Wide M5 Null-Coercion Check**:
   - From Observation 1.3, no other M5 file passes a nullable field through `|| 0` or `?? 0` into a currency formatter.

---

## 3. Caveats

1. **Runtime Build & Test Execution**: `node`, `npm`, and `django` are absent in this container (`reviewer_m5_2/handoff.md:104`), so Vite build and Django test execution must still run in CI or a local Node+Django environment after the Iteration 2 edits.
2. **Out-of-Scope Pre-existing Files**: `VistaPerfilPublico.vue:62-67` (`M6b_p1_frontend`) and `liquidacion.vue` (`M4_liquidacion_catalogo_carrito`) are outside M5 scope.
3. **Read-Only Investigation**: No repository source files were modified during this investigation; `git rev-parse main` remains `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`.

---

## 4. Conclusion — Exact Recommended Fixes

Apply the following three localized edits (no backend changes required):

### Fix 1 & 3 — `frontend_project/src/components/perfil/GestionReservas.vue`

#### A. Desktop Cancelaciones cell (`lines 391-396`)
**Before**:
```html
                    <td class="px-8 py-6 text-right text-rose-500">
                      <span class="text-[10px] font-black uppercase tracking-widest block mb-1">
                        {{ ['Rechazado', 'Reembolso', 'Reembolsado'].includes(cancelado.estado) || ['Agencia', 'Pasarela'].includes(cancelado.cancelado_por) ? 'REEMBOLSO 100%' : 'VALOR RESERVA (VER POLÍTICA)' }}
                      </span>
                      <span class="font-black text-lg tracking-tighter">COP {{ formatCurrency(cancelado.monto_reembolso) }}</span>
                    </td>
```
**After**:
```html
                    <td class="px-8 py-6 text-right text-rose-500">
                      <span class="text-[10px] font-black uppercase tracking-widest block mb-1">
                        {{ ['Rechazado', 'Reembolso', 'Reembolsado'].includes(cancelado.estado) || ['Agencia', 'Pasarela'].includes(cancelado.cancelado_por) ? 'REEMBOLSO 100%' : 'REEMBOLSO SEGÚN POLÍTICA' }}
                      </span>
                      <span
                        v-if="cancelado.monto_reembolso !== null && cancelado.monto_reembolso !== undefined"
                        class="font-black text-lg tracking-tighter"
                      >
                        COP {{ formatCurrency(cancelado.monto_reembolso) }}
                      </span>
                      <span v-else class="font-black text-sm uppercase tracking-wider text-amber-400">
                        Por conciliar
                      </span>
                    </td>
```

#### B. Mobile Cancelaciones card footer (`lines 416-421`)
**Before**:
```html
                 <div class="flex justify-between items-center border-t border-white/5 pt-4 relative z-10">
                    <span class="text-[8px] font-black text-rose-500 uppercase tracking-[0.2em]">
                      {{ ['Rechazado', 'Reembolso', 'Reembolsado'].includes(cancelado.estado) || ['Agencia', 'Pasarela'].includes(cancelado.cancelado_por) ? 'REEMBOLSO 100%' : 'CANCELADO POR TURISTA · VER POLÍTICA' }}
                    </span>
                    <span class="font-black text-rose-500 text-base tracking-tighter">COP {{ formatCurrency(cancelado.monto_reembolso) }}</span>
                 </div>
```
**After**:
```html
                 <div class="flex justify-between items-center border-t border-white/5 pt-4 relative z-10">
                    <span class="text-[8px] font-black text-rose-500 uppercase tracking-[0.2em]">
                      {{ ['Rechazado', 'Reembolso', 'Reembolsado'].includes(cancelado.estado) || ['Agencia', 'Pasarela'].includes(cancelado.cancelado_por) ? 'REEMBOLSO 100%' : 'CANCELADO POR TURISTA · VER POLÍTICA' }}
                    </span>
                    <span
                      v-if="cancelado.monto_reembolso !== null && cancelado.monto_reembolso !== undefined"
                      class="font-black text-rose-500 text-base tracking-tighter"
                    >
                      COP {{ formatCurrency(cancelado.monto_reembolso) }}
                    </span>
                    <span v-else class="font-black text-amber-400 text-xs uppercase tracking-wider">
                      Según política
                    </span>
                 </div>
```
*(Note: `'Por conciliar'` and `'Según política'` are both valid; using `'Por conciliar'` on desktop under `'REEMBOLSO SEGÚN POLÍTICA'` avoids repeating `"política"`, while `'Según política'` or `'Por conciliar'` works cleanly on mobile under `'CANCELADO POR TURISTA · VER POLÍTICA'`.)*

#### C. Optimistic `unshift` in `confirmarAnulacion()` (`lines 767-773`)
**Before**:
```js
    cancelaciones.value.unshift({ 
      id_reserva: t.id_transaccion, 
      paquete_nombre: selectedPackage.value.paquete.nombre, 
      fecha_salida: selectedDate.value, 
      fecha_cancelacion: new Date().toISOString(), 
      monto_reembolso: t.monto_total 
    })
```
**After**:
```js
    cancelaciones.value.unshift({
      id_reserva: t.id_transaccion,
      paquete_nombre: selectedPackage.value.paquete.nombre,
      fecha_salida: selectedDate.value,
      fecha_cancelacion: new Date().toISOString(),
      estado: 'Rechazado',
      cancelado_por: 'Agencia',
      porcentaje_reembolso: 100,
      monto_reembolso: t.monto_total
    })
```

### Fix 2 — `frontend_project/src/views/signup.vue`

#### `registrarCuenta()` `catch (error)` block (`lines 284-297`)
**Before**:
```js
  } catch (error) {
    const data = error.response?.data
    if (data?.acepta_terminos?.[0]) {
      MensajeErrorTerminos.value = data.acepta_terminos[0]
    }
    errorGeneral.value = data?.mensaje
      || data?.error
      || data?.email?.[0]
      || data?.password?.[0]
      || data?.acepta_terminos?.[0]
      || (error.response
        ? 'No fue posible crear la cuenta. Revisa la información e inténtalo de nuevo.'
        : 'No pudimos conectar con el servicio. Comprueba tu conexión e inténtalo de nuevo.')
  }
```
**After**:
```js
  } catch (error) {
    if (error.response?.status === 429) {
      errorGeneral.value = 'Demasiados intentos. Espera un minuto e inténtalo de nuevo.'
    } else {
      const data = error.response?.data
      if (data?.acepta_terminos?.[0]) {
        MensajeErrorTerminos.value = data.acepta_terminos[0]
      }
      if (data?.email?.[0]) {
        MensejeErrorEmail.value = data.email[0]
      }
      if (data?.username?.[0]) {
        MensejeErrorUsername.value = data.username[0]
      }
      if (data?.numero_identidad?.[0]) {
        MensajeErrorIdentidad.value = data.numero_identidad[0]
      }
      if (data?.numero_telefonico?.[0]) {
        MensajeErrorTelefono.value = data.numero_telefonico[0]
      }
      if (data?.password?.[0]) {
        MensajeErrorContraseña.value = data.password[0]
      }
      errorGeneral.value = data?.mensaje
        || data?.error
        || data?.detail
        || data?.email?.[0]
        || data?.username?.[0]
        || data?.numero_identidad?.[0]
        || data?.numero_telefonico?.[0]
        || data?.password?.[0]
        || data?.acepta_terminos?.[0]
        || data?.non_field_errors?.[0]
        || (error.response
          ? 'No fue posible crear la cuenta. Revisa la información e inténtalo de nuevo.'
          : 'No pudimos conectar con el servicio. Comprueba tu conexión e inténtalo de nuevo.')
    }
  }
```

### Task 4 Conclusion
- **No additional M5 files** require changes for `formatCurrency(val || 0)` or null-coercion defects.

---

## 5. Verification Method

1. **Inspect patched files**:
   - View `frontend_project/src/components/perfil/GestionReservas.vue:380-430, 760-785`:
     - Verify `VALOR RESERVA (VER POLÍTICA)` is replaced with `REEMBOLSO SEGÚN POLÍTICA`.
     - Verify both desktop and mobile render `COP {{ formatCurrency(cancelado.monto_reembolso) }}` **only** when `cancelado.monto_reembolso !== null && cancelado.monto_reembolso !== undefined`, and render `'Por conciliar'` / `'Según política'` otherwise.
     - Verify `confirmarAnulacion()` `unshift` includes `estado: 'Rechazado', cancelado_por: 'Agencia'`.
   - View `frontend_project/src/views/signup.vue:280-315`:
     - Verify `error.response?.status === 429` returns `'Demasiados intentos. Espera un minuto e inténtalo de nuevo.'`.
     - Verify `data?.detail`, `data?.username?.[0]`, `data?.numero_identidad?.[0]`, `data?.numero_telefonico?.[0]` are surfaced.
2. **Run local static & integrity checks**:
   ```bash
   python3 scripts/versionamiento.py check
   git rev-parse main  # must remain 8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7
   ```
   plus SFC/HTML tag balance check on `GestionReservas.vue` and `signup.vue`.
3. **Run CI / runtime checks (in Node + Django environment)**:
   ```bash
   cd frontend_project && npm ci && npm run build
   python manage.py check
   python manage.py makemigrations --check --dry-run
   python manage.py test autenticacion --noinput
   ```
4. **Invalidation Conditions**:
   - Any code path in `GestionReservas.vue` rendering `COP 0` when `monto_reembolso` is `null` or `undefined`.
   - `signup.vue` returning the generic fallback on HTTP `429` or on `username`/`numero_identidad`/`numero_telefonico` serializer errors.
   - Any non-zero exit from `npm run build` or `python3 scripts/versionamiento.py check`.
