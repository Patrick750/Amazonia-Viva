# Hard Handoff Report — `explorer_m6a_i2_2` (`M6a_p1_backend_ops` Iteration 2: Throttle XFF & `request.data` Dict Guards Remediation Plan)

- **Type**: Hard Handoff
- **Milestone**: `M6a_p1_backend_ops` (Iteration 2)
- **Timestamp (UTC)**: `2026-12-12T15:21:00Z`
- **Active Branch**: `docs/mej-005-pagos`
- **Protected Branch (`main`)**: `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (verified untouched)

---

## Summary

1. **Major Finding 3 (`autenticacion/throttles.py:43-57`)**: `CredentialsThrottle.get_ident` validates every entry in `HTTP_X_FORWARDED_FOR` instead of only the `trusted_proxies` rightmost entries (`candidates[-trusted_proxies:]`), allowing malformed client-supplied leftmost hops (`X-Forwarded-For: invalid, 198.51.100.20`) to throw `ValueError` and fall back to the shared proxy `REMOTE_ADDR`. It should parse only `candidates[-trusted_proxies:]` (unwrapping `ipv4_mapped` and normalizing IPv6/IPv4), with unit tests added to `EndpointValidationAndCarryForwardTests.test_credentials_throttle_trusted_proxy_ip_extraction` (`autenticacion/tests.py:3898-3909`).
2. **Minor Finding 5 (`autenticacion/views.py` & `autenticacion/views_productos.py` & `autenticacion/compras.py`)**: In addition to `NewPack.post` (`views.py:412`) and `UpdatePack.put` (`views.py:444`), an AST audit of all `autenticacion/*.py` views identified **three sibling endpoints** that call dict methods on `request.data` without an `isinstance(request.data, dict)` guard: `ProductosAPIView.post` (`views_productos.py:59`), `ProductoDetalleAPIView.put` (`views_productos.py:93`), and `ProcesarPagoView.post` (`views.py:2096` -> `compras.py:87`). Furthermore, `views_productos.py:61,95` calls `request.data.getlist(key)` unconditionally, which raises `AttributeError` (500) on JSON `dict` payloads containing `imagenes_eliminar`/`archivos_subidos`.

---

## 1. Observation

### 1.1 Git State Verification (Verbatim)
- `git rev-parse main` -> `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (exit `0`)
- `git branch --show-current` -> `docs/mej-005-pagos` (exit `0`)

### 1.2 Throttle & Proxy Configuration (`Major Finding 3`)
1. `amazoniaviva/settings.py:180`:
   ```python
   TRUSTED_PROXY_COUNT = config('TRUSTED_PROXY_COUNT', default=1, cast=int)
   ```
2. `amazoniaviva/urls.py:24-27`:
   ```python
   def admin_login_throttled(request, *args, **kwargs):
       if request.method == 'POST' and not AdminLoginThrottle().allow_request(request, None):
           return HttpResponse('Demasiados intentos. Intente nuevamente en un minuto.', status=429)
       return admin.site.login(request, *args, **kwargs)
   ```
   `AdminLoginThrottle`, `AuthEmailThrottle`, `RegistroThrottle`, and `TokenRefreshThrottle` (`autenticacion/throttles.py:63-84`) all inherit `get_ident` from `CredentialsThrottle`.
3. `autenticacion/throttles.py:43-57`:
   ```python
   43:     def get_ident(self, request):
   44:         remote_addr = (request.META.get('REMOTE_ADDR') or '').strip()
   45:         trusted_proxies = max(0, int(getattr(settings, 'TRUSTED_PROXY_COUNT', 0) or 0))
   46:         xff = request.META.get('HTTP_X_FORWARDED_FOR')
   47:         if xff and trusted_proxies > 0 and remote_addr:
   48:             try:
   49:                 remote_ip = ipaddress.ip_address(remote_addr)
   50:                 if remote_ip.is_private or remote_ip.is_loopback:
   51:                     candidates = [part.strip() for part in xff.split(',') if part.strip()]
   52:                     parsed_ips = [str(ipaddress.ip_address(cand)) for cand in candidates]
   53:                     if len(parsed_ips) >= trusted_proxies:
   54:                         return parsed_ips[-trusted_proxies]
   55:             except ValueError:
   56:                 pass
   57:         return remote_addr or 'unknown'
   ```
4. Python 3.14 `ipaddress` probe (verified directly via `python3 -c`):
   - `ipaddress.ip_address('::ffff:198.51.100.20').is_private` evaluates to `True`, while its `.ipv4_mapped` attribute is `IPv4Address('198.51.100.20')` (`is_private == False`).
   - `str(ipaddress.ip_address('2001:0db8:0000:0000:0000:0000:0000:0001'))` normalizes to `'2001:db8::1'`.
5. `autenticacion/tests.py:3898-3909`:
   ```python
   3898:     @override_settings(TRUSTED_PROXY_COUNT=1)
   3899:     def test_credentials_throttle_trusted_proxy_ip_extraction(self):
   3900:         from .throttles import CredentialsThrottle
   3901:         rf = RequestFactory()
   3902:         throttle = CredentialsThrottle()
   3903: 
   3904:         req_trusted = rf.post('/api/login/', REMOTE_ADDR='172.18.0.10', HTTP_X_FORWARDED_FOR='1.2.3.4, 198.51.100.20')
   3905:         self.assertEqual(throttle.get_ident(req_trusted), '198.51.100.20')
   3906: 
   3907:         req_public = rf.post('/api/login/', REMOTE_ADDR='203.0.113.5', HTTP_X_FORWARDED_FOR='1.2.3.4')
   3908:         self.assertEqual(throttle.get_ident(req_public), '203.0.113.5')
   ```

### 1.3 `request.data` Dict Guard Audit (`Minor Finding 5` & Sibling Endpoints)
AST scan across all non-test `.py` files in `autenticacion/` for every `post`/`put`/`patch`/`delete` handler referencing `request.data`:

| Endpoint | File & Line | Current Pattern | Non-dict JSON (`['bad']`) Behavior |
|---|---|---|---|
| `NewPack.post` | `autenticacion/views.py:411-416` | `nombre = request.data.get('nombre')` | **500** (`AttributeError` caught at line 430) |
| `UpdatePack.put` | `autenticacion/views.py:438-451` | `nombre = request.data.get('nombre')` | **500** (`AttributeError` uncaught) |
| `ProductosAPIView.post` | `autenticacion/views_productos.py:48-81` | `for key in request.data.keys():` (line 59) + `request.data.getlist(key)` (line 61) | **500** (`AttributeError` caught at line 80); also **500** if JSON `dict` sends `imagenes_eliminar: [1]` |
| `ProductoDetalleAPIView.put` | `autenticacion/views_productos.py:86-110` | `for key in request.data.keys():` (line 93) + `request.data.getlist(key)` (line 95) | **500** (`AttributeError` uncaught); also **500** if JSON `dict` sends `imagenes_eliminar: [1]` |
| `ProcesarPagoView.post` | `autenticacion/views.py:2087-2101` -> `compras.py:85-87` | `procesar_compra(request.user, request.data)` -> `data.get('clave_operacion')` | **500** (`AttributeError` caught at `views.py:2099`) when `CHECKOUT_MODE != 'disabled'` |
| `WompiWebhookView.post` | `vistas_pagos.py:22-24` -> `wompi.py:55-85` | `evento['event']` wrapped in `except (KeyError, TypeError, ValueError, AttributeError): raise ValidationError(...)` | **400** (safe) |
| `VerificarEmail`, `Logout`, `FavoritoView`, `CarritoView` (`post`/`patch`), `ConfirmarPasswordView`, `GestionAnularReserva*`, `GestionActualizarEstadoPedidoAPIView`, `SolicitarDevolucionAPIView`, `CancelarPedidoTuristaAPIView`, `GestionAnularSalidaAgenciaAPIView`, `DetalleFeedbackView`, `Exportar*APIView` | `views.py`, `vistas_experiencias.py`, `vistas_reportes.py` | Explicit `if not isinstance(request.data, dict): return Response(..., 400)` | **400** (safe) |
| `Registro*`, `ConfirmarVerificacionEmailView`, `ReenviarVerificacionEmailView`, `SolicitarRecuperacionPasswordView`, `ConfirmarRecuperacionPasswordView`, `PerfilView.patch`, `SolicitarRetiroView`, `RecorridosAgenciaView`, `PuntosRecorridoView`, `FinalizarRecorridoView`, `GrupoRecorridoView` | `views.py`, `vistas_liquidacion.py`, `vistas_recorridos.py` | Passed directly to DRF `Serializer(data=request.data)` -> `is_valid()` rejects non-`Mapping` with `400` | **400** (safe) |

Also observed directly:
- In Django, `QueryDict` inherits from `MultiValueDict(dict)`, so `isinstance(request.data, dict)` is `True` for `multipart/form-data` uploads (`NewPack`, `UpdatePack`, `ProductosAPIView`, `ProductoDetalleAPIView`) as well as JSON objects, while returning `False` for JSON lists (`[]`), strings, numbers, booleans, and `None`.
- `NewPack.post` (`views.py:413`) and `UpdatePack.put` (`views.py:448`) pass `nombre` directly into `PaqueteTuristico.objects.filter(..., nombre__iexact=nombre)` without verifying `nombre` is scalar (e.g. a JSON body `{"nombre": ["foo"]}` would pass a `list` to `__iexact`).

---

## 2. Logic Chain

1. From Observation 1.2(3), `autenticacion/throttles.py:52` iterates over every hop in `X-Forwarded-For` (`for cand in candidates`), including untrusted leftmost client-supplied tokens. When `TRUSTED_PROXY_COUNT >= 1`, any malformed leftmost entry (e.g., `X-Forwarded-For: invalid, 198.51.100.20`) raises `ValueError` before `candidates[-trusted_proxies]` is read, dropping to line 57 (`remote_addr`) and collapsing distinct attackers into the single reverse-proxy container IP bucket.
2. From Observation 1.2(3–4), parsing **only** `candidates[-trusted_proxies:]` (after verifying `REMOTE_ADDR` is a valid private/loopback IP and `len(candidates) >= trusted_proxies`) guarantees:
   - Malformed untrusted leftmost hops (`candidates[:-trusted_proxies]`) are ignored and cannot force fallback to `REMOTE_ADDR`.
   - Malformed trusted rightmost hops (`candidates[-trusted_proxies:]`) still trigger `ValueError` and fall back to the normalized `remote_ip`, preventing an attacker from injecting a fake IP to the left of a corrupted trusted hop.
   - `trusted_proxies <= 0` skips `XFF` entirely.
   - Unwrapping `getattr(ip, 'ipv4_mapped', None)` avoids treating dual-stack public IPv4 clients (`::ffff:203.0.113.5`) as `is_private=True` and normalizes IPv6/IPv4 representations consistently.
3. From Observation 1.3, `NewPack.post`, `UpdatePack.put`, `ProductosAPIView.post`, `ProductoDetalleAPIView.put`, and `ProcesarPagoView.post`/`procesar_compra` perform dict operations (`.get()`, `.keys()`, `.getlist()`) on `request.data` before any DRF serializer `Mapping` check, causing 500 `AttributeError` on non-dict JSON payloads (`['bad']`) — and `ProductosAPIView.post`/`ProductoDetalleAPIView.put` additionally crash with 500 on valid JSON `dict` payloads containing `imagenes_eliminar`/`archivos_subidos` because plain `dict` lacks `.getlist()`.

---

## 3. Caveats

1. **Django / DRF Runtime Absent in Sandbox**: `django` and `rest_framework` are not installed in this host environment, so line-numbered patches were verified by static inspection and Python 3.14 AST/`ipaddress` execution rather than live `manage.py test`.
2. **Related Minor Finding 4 (`views_productos.py:128-162`)**: Not part of this task's primary scope, but `CargaMasivaProductosAPIView.get()` still creates `wb = openpyxl.Workbook()` without `try ... finally: wb.close()` as noted in `reviewer_m6a_1/handoff.md`.

---

## 4. Conclusion — Concrete Remediation Plan for `worker_m6a_i2`

Apply the following exact edits on branch `docs/mej-005-pagos` (do NOT touch `main`):

### Step 1: Fix `CredentialsThrottle.get_ident` (`autenticacion/throttles.py:43-57`)
Replace lines 43–57 of `autenticacion/throttles.py` with:
```python
    @staticmethod
    def _parse_ip(raw):
        ip = ipaddress.ip_address(raw)
        if getattr(ip, 'ipv4_mapped', None) is not None:
            ip = ip.ipv4_mapped
        return ip

    def get_ident(self, request):
        remote_addr = (request.META.get('REMOTE_ADDR') or '').strip()
        if not remote_addr:
            return 'unknown'
        try:
            remote_ip = self._parse_ip(remote_addr)
        except ValueError:
            return remote_addr

        trusted_proxies = max(0, int(getattr(settings, 'TRUSTED_PROXY_COUNT', 0) or 0))
        xff = request.META.get('HTTP_X_FORWARDED_FOR')
        if isinstance(xff, str) and xff and trusted_proxies > 0 and (remote_ip.is_private or remote_ip.is_loopback):
            candidates = [part.strip() for part in xff.split(',') if part.strip()]
            if len(candidates) >= trusted_proxies:
                try:
                    trusted_hops = [str(self._parse_ip(hop)) for hop in candidates[-trusted_proxies:]]
                    return trusted_hops[0]
                except ValueError:
                    pass
        return str(remote_ip)
```

### Step 2: Add `isinstance(request.data, dict)` & Related Guards (`autenticacion/views.py`, `autenticacion/views_productos.py`, `autenticacion/compras.py`)
1. **`autenticacion/views.py:411-415` (`NewPack.post`)**:
   ```python
    def post(self, request):
        if not isinstance(request.data, dict):
            return Response({'error': 'Formato de solicitud inválido.'}, status=status.HTTP_400_BAD_REQUEST)
        nombre = request.data.get('nombre')
        nombre_val = nombre if isinstance(nombre, str) else (str(nombre) if isinstance(nombre, (int, float)) and not isinstance(nombre, bool) else None)
        if nombre_val and PaqueteTuristico.objects.filter(agencia_id=request.user.pk, nombre__iexact=nombre_val).exists():
            return Response({"nombre": ["Ya tienes un paquete con este nombre."]}, status=status.HTTP_400_BAD_REQUEST)
   ```
2. **`autenticacion/views.py:438-450` (`UpdatePack.put`)**:
   ```python
    def put(self, request, pk):
        if not isinstance(request.data, dict):
            return Response({'error': 'Formato de solicitud inválido.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            paquete = PaqueteTuristico.objects.get(pk=pk, agencia_id=request.user.pk)
        except PaqueteTuristico.DoesNotExist:
            return Response({"error": "Paquete no encontrado"}, status=status.HTTP_404_NOT_FOUND)

        nombre = request.data.get('nombre')
        nombre_val = nombre if isinstance(nombre, str) else (str(nombre) if isinstance(nombre, (int, float)) and not isinstance(nombre, bool) else None)
        # Solo se exige un nombre único cuando se cambia: hay paquetes anteriores con nombres repetidos
        # y no deben quedar imposibles de editar por ello.
        cambia_nombre = bool(nombre_val) and nombre_val.strip().lower() != paquete.nombre.strip().lower()
        if cambia_nombre and PaqueteTuristico.objects.filter(agencia_id=request.user.pk, nombre__iexact=nombre_val).exclude(pk=pk).exists():
            return Response({"nombre": ["Ya tienes un paquete con este nombre."]}, status=status.HTTP_400_BAD_REQUEST)
   ```
3. **`autenticacion/views.py:2095-2097` (`ProcesarPagoView.post`)** and **`autenticacion/compras.py:85-86` (`procesar_compra`)**:
   - In `views.py` right before line 2095 (`try:`):
     ```python
        if not isinstance(request.data, dict):
            return Response({'error': 'Formato de solicitud inválido.'}, status=status.HTTP_400_BAD_REQUEST)
     ```
   - In `compras.py` line 86 (start of `procesar_compra`):
     ```python
    if not isinstance(data, dict):
        raise ValidationError({'error': 'Formato de solicitud inválido.'})
     ```
4. **`autenticacion/views_productos.py:57-62` (`ProductosAPIView.post`)**:
   - After `if not proveedor:` (line 56):
     ```python
            if not isinstance(request.data, dict):
                return Response({'error': 'Formato de solicitud inválido.'}, status=status.HTTP_400_BAD_REQUEST)
     ```
   - Replace line 61 (`data[key] = request.data.getlist(key)`):
     ```python
                    data[key] = request.data.getlist(key) if hasattr(request.data, 'getlist') else request.data.get(key)
     ```
5. **`autenticacion/views_productos.py:92-96` (`ProductoDetalleAPIView.put`)**:
   - Before `data = {}` (line 92):
     ```python
        if not isinstance(request.data, dict):
            return Response({'error': 'Formato de solicitud inválido.'}, status=status.HTTP_400_BAD_REQUEST)
     ```
   - Replace line 95 (`data[key] = request.data.getlist(key)`):
     ```python
                data[key] = request.data.getlist(key) if hasattr(request.data, 'getlist') else request.data.get(key)
     ```

### Step 3: Expand Unit Tests (`autenticacion/tests.py:3898-3934`)
1. In `EndpointValidationAndCarryForwardTests.test_credentials_throttle_trusted_proxy_ip_extraction` (`autenticacion/tests.py:3898-3909`), add assertions covering:
   - Malformed leftmost hop (`HTTP_X_FORWARDED_FOR='invalid, 198.51.100.20'`, `REMOTE_ADDR='172.18.0.10'`, `TRUSTED_PROXY_COUNT=1`) -> `'198.51.100.20'`.
   - Malformed rightmost hop (`HTTP_X_FORWARDED_FOR='1.2.3.4, invalid'`, `REMOTE_ADDR='172.18.0.10'`, `TRUSTED_PROXY_COUNT=1`) -> `'172.18.0.10'`.
   - IPv6 normalization (`HTTP_X_FORWARDED_FOR='invalid, 2001:0db8:0000:0000:0000:0000:0000:0001'`, `REMOTE_ADDR='::1'`, `TRUSTED_PROXY_COUNT=1`) -> `'2001:db8::1'`.
   - `TRUSTED_PROXY_COUNT=0` and `TRUSTED_PROXY_COUNT=-1` with `HTTP_X_FORWARDED_FOR='198.51.100.20'`, `REMOTE_ADDR='172.18.0.10'` -> `'172.18.0.10'`.
   - `TRUSTED_PROXY_COUNT=2`: valid right hops (`'invalid, 198.51.100.20, 10.0.0.5'` -> `'198.51.100.20'`) and malformed rightmost hop (`'1.2.3.4, 198.51.100.20, invalid'` -> `'172.18.0.10'`).
2. In `EndpointValidationAndCarryForwardTests.test_non_dict_and_carry_forward_validations` (`autenticacion/tests.py:3924-3950`), add non-dict `['bad']` `400` assertions for:
   - Agency: `POST /api/createnewpack/` (`['bad']` -> `400`), `PUT /api/updatepack/{self.paquete.pk}/` (`['bad']` -> `400`).
   - Provider: `POST /api/productos/` (`['bad']` -> `400`), `PUT /api/productos/{self.producto.pk}/` (`['bad']` -> `400`), plus `PUT /api/productos/{self.producto.pk}/` with JSON `{'imagenes_eliminar': [999999]}` returning `200` (not `500`).
   - Buyer (under `@override_settings(CHECKOUT_MODE='demo')`): `POST /api/venta/procesar/` (`['bad']` -> `400`).

---

## 5. Verification Method

1. **Static & Git Integrity (local)**:
   ```bash
   git rev-parse main                                  # expect: 8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7
   git branch --show-current                           # expect: docs/mej-005-pagos
   python3 scripts/versionamiento.py check             # expect: Versión consistente: 5.28.1
   python3 -m unittest discover -s tests -v            # expect: 22 tests OK
   python3 -B -c "import ast, pathlib; files = sorted(p for p in pathlib.Path('.').rglob('*.py') if not any(x in p.parts for x in ('.git','.agents','venv','.venv','scratch')) and 'temp_views_' not in p.name); [ast.parse(p.read_text(encoding='utf-8'), filename=str(p)) for p in files]; print(f'AST_OK: {len(files)}')"
   ```
2. **Django Runtime Suite (in CI / Docker environment with dependencies)**:
   ```bash
   python manage.py check
   python manage.py makemigrations --check --dry-run
   DEBUG=false python manage.py test autenticacion --noinput
   ```
3. **Invalidation Conditions**:
   - `CredentialsThrottle.get_ident` returns `'172.18.0.10'` instead of `'198.51.100.20'` for `HTTP_X_FORWARDED_FOR='invalid, 198.51.100.20'` with `TRUSTED_PROXY_COUNT=1`, or returns `'1.2.3.4'` for `'1.2.3.4, invalid'`.
   - Any of `/api/createnewpack/`, `/api/updatepack/<pk>/`, `/api/productos/`, `/api/productos/<pk>/`, or `/api/venta/procesar/` returns `500` instead of `400` on JSON `['bad']`.
   - `git rev-parse main` != `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`.
