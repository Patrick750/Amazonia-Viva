# Hard Handoff Report — `explorer_m6a_1` (`M6a_p1_backend_ops` Backend P1 Security, Uploads, Endpoints & M2–M5 Carry-Forwards)

- **Type**: Hard Handoff
- **Timestamp (UTC)**: `2026-12-10T20:06:34Z`
- **Branch**: `docs/mej-005-pagos` (`main` untouched at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`)
- **Ownership Respected**: Only `autenticacion/**`, `amazoniaviva/**`, `.env.example`, and `tests/**` are targeted for edits. Zero edits recommended to `frontend_project/src/**`.

**Core Summary**: All 5 backend investigation scopes for `M6a_p1_backend_ops` were verified line-by-line across `autenticacion/` and `amazoniaviva/`, uncovering critical concrete implementation details including a required test fixture update (`ImagenesPerfilTests.imagen` dummy bytes `'x' * tamano`), an existing `Detalles_Venta` timestamp gap requiring migration `0023` (`entregado_en`) for the 5-business-day postventa return window, and confirmation that the `vistas_experiencias.py:186` stale comment was already removed in M3.

---

## 1. Observation

### Scope 1 — `DetalleFeedbackView` (`autenticacion/vistas_experiencias.py:144-224`, `autenticacion/urls.py:96`, `autenticacion/permissions.py:27-28`, `autenticacion/tests.py:75-77, 318-330, 2088-2090`)

1. **`autenticacion/vistas_experiencias.py:10, 144-224`**:
   ```python
   10: from .permissions import IsAgencia, IsTurista
   ...
   144: class DetalleFeedbackView(APIView):
   145:     """Vista para que el turista vea las fotos y califique"""
   146:     permission_classes = [IsTurista]
   147:
   148:     def get(self, request, pk):
   149:         detalle = get_object_or_404(
   150:             Detalles_Venta.objects.select_related('paquete'),
   151:             pk=pk,
   152:             venta__usuario=request.user,
   153:             venta__estado_pago='Pagado',
   154:         )
   ...
   166:     def post(self, request, pk):
   167:         detalle = get_object_or_404(
   168:             Detalles_Venta,
   169:             pk=pk,
   170:             venta__usuario=request.user,
   171:             venta__estado_pago='Pagado',
   172:         )
   173:         if detalle.estado in ('Cancelado', 'Rechazado', 'Reembolso', 'Reembolsado', 'Devuelto', 'Pendiente de Pago'):
   174:             raise ValidationError({'error': 'Solo puedes calificar compras pagadas y activas.'})
   175:         puntuacion = request.data.get('puntuacion')
   176:         comentario = request.data.get('comentario', '')
   ...
   183:         calificacion, created = ExperienciaCalificacion.objects.update_or_create(
   184:             detalle_venta=detalle,
   185:             defaults={
   186:                 'puntuacion': puntuacion,
   187:                 'comentario': comentario
   188:             }
   189:         )
   ```
2. **Caller & Contract Observations**:
   - `frontend_project/src/views/mis-productos.vue:160` calls `POST /api/experiencias/${rateModal.value.orderId}/feedback/` for both `Turista` and `Agencia` (`MisProductosTuristaView` at `autenticacion/views.py:2494` uses `IsComprador`). Currently `DetalleFeedbackView` uses `IsTurista`, returning `403` to `Agencia` buyers.
   - `DetalleFeedbackView.post` only blocks `('Cancelado', 'Rechazado', 'Reembolso', 'Reembolsado', 'Devuelto', 'Pendiente de Pago')`, so a buyer can rate a product still in `'Pendiente de Empaque'`, `'Enviado'`, `'En Tránsito'`, or `'Llegó'`, or a tour still in `'Confirmado'` before its date has passed.
   - `mis-reservas.vue:462` only enables rating on `estado === 'Realizado'`, and `mis-productos.vue:422-441` only enables rating on `estado === 'Entregado'`. `SecurityTests.paid_detail()` (`tests.py:75-77`) creates a product detail with `estado='Entregado'`, `venta.estado='Completado'`, `venta.estado_pago='Pagado'`.
   - `ExperienciaCalificacion.objects.update_or_create(...)` (`vistas_experiencias.py:183`) calls `.get(detalle_venta=detalle)` internally, which raises `MultipleObjectsReturned` if duplicate rows exist and `IntegrityError` under concurrent POST races without locking.
   - `vistas_experiencias.py:175-176` does not guard `isinstance(request.data, dict)` or validate `isinstance(comentario, str)` (a JSON `[]` raises `AttributeError` 500; non-string `comentario` or `None` can crash or write invalid types).
   - `_update_package_rating` (`vistas_experiencias.py:199-210`) and `_update_product_rating` (`vistas_experiencias.py:212-224`) do not exclude cancelled/refunded/returned details from the `Avg` query and use `print(...)` instead of `logger`.

---

### Scope 2 — Upload, ZIP & Excel Hardening

1. **Image Uploads**:
   - `autenticacion/views.py:1723-1798` (`PerfilFotoView.post`):
     ```python
     1723: IMAGEN_PERFIL_MAX_BYTES = 20 * 1024 * 1024
     1724: IMAGEN_PERFIL_FORMATOS = {'image/jpeg', 'image/png', 'image/webp', 'image/gif'}
     ...
     1783:         if archivo.content_type not in IMAGEN_PERFIL_FORMATOS:
     1784:             return Response({'error': 'Solo se permiten imágenes JPG, PNG, WEBP o GIF.'}, status=status.HTTP_400_BAD_REQUEST)
     1785:         if archivo.size > IMAGEN_PERFIL_MAX_BYTES:
     1786:             return Response({'error': f'La imagen no puede superar los {IMAGEN_PERFIL_MAX_BYTES // (1024 * 1024)} MB.'}, status=status.HTTP_400_BAD_REQUEST)
     ```
     - Only validates client-spoofable `archivo.content_type` and `archivo.size`; does NOT verify magic bytes or decode with `PIL.Image` (`pillow==12.1.1` is in `requirements.txt:19`).
     - **CRITICAL TEST IMPACT**: `autenticacion/tests.py:1595-1596` (`ImagenesPerfilTests.imagen`) creates `SimpleUploadedFile('foto.png', b'x' * tamano, content_type=tipo)` — dummy `b'x'` bytes! Adding magic-byte/Pillow verification requires updating `ImagenesPerfilTests.imagen()` in `tests.py` to emit valid minimal PNG/image bytes (while keeping oversized-file tests rejecting `> 20 MB` before Pillow decoding).
   - `autenticacion/serializers_productos.py:20-24` (`ProductoSerializer`):
     ```python
     20:     archivos_subidos = serializers.ListField(
     21:         child=serializers.FileField(), 
     22:         write_only=True, 
     23:         required=False
     24:     )
     ```
     - Uses `FileField()` (accepts `.html`, `.svg`, `.exe`, arbitrary sizes, unbounded list count).
   - `autenticacion/serializers.py:247-251` (`SerializersCreateNewPack`):
     ```python
     247:     archivos_subidos = serializers.ListField(
     248:         child=serializers.ImageField(), 
     249:         write_only=True, 
     250:         required=False
     251:     )
     ```
     - Uses `ImageField()` without file size limit, format allowlist (accepts BMP/ICO/TIFF), or list `max_length`.
   - `autenticacion/vistas_experiencias.py:117-141` (`SubirEvidenciaView.post`):
     ```python
     125:         archivos = request.FILES.getlist('imagenes')
     126:         
     127:         if not archivos:
     128:             return Response({'error': 'No se proporcionaron imágenes.'}, status=status.HTTP_400_BAD_REQUEST)
     129:             
     130:         creados = []
     131:         for archivo in archivos:
     132:             evidencia = ExperienciaEvidencia.objects.create(
     ```
     - Zero file count limit, zero size check, zero MIME/magic-byte/Pillow check, and creates DB/Cloudinary records sequentially before validating subsequent files. Also does not check `detalle.venta.estado_pago == 'Pagado'`.

2. **ZIP Download & ZIP-Bomb Protection**:
   - `autenticacion/vistas_experiencias.py:296-364` (`DescargarEvidenciasZipView.get`):
     - Line 313: `buffer = io.BytesIO()` accumulates the entire ZIP in container RAM (`memory: 1G` in `docker-compose.yml:40`).
     - Line 331-333: `img_resp = session.get(ev.imagen.url, timeout=30)` + `content = img_resp.content` downloads unbounded bodies without `stream=True`, without URL scheme/domain validation, without per-file size cap, without total ZIP byte cap, and without file count cap.
     - Line 356: `f'Error fatal al generar el ZIP: {'Error interno'}'` (nested single quotes).
   - **`.xlsx` ZIP-bomb risk**: `openpyxl.load_workbook` opens OOXML `.xlsx` files (which are ZIP archives). Neither `views.py:767` nor `views_productos.py:259` inspects the ZIP container before `openpyxl.load_workbook(...)` decompresses it.

3. **Excel & CSV Bulk Uploads**:
   - `autenticacion/views.py:569-803` (`CargaMasivaPaquetesAPIView`):
     - Template (`579-590`) omits MEJ-003 columns (`modalidades_turismo`, `fecha_realizacion`, `requisitos_participantes`, `condiciones_operacion`, `medidas_seguridad`, `informacion_sostenibilidad`).
     - `post()` (`610-802`): no file size limit; accepts `.xls` extension (`766`) though `openpyxl` only reads `.xlsx`; no zip-bomb check; `openpyxl.load_workbook(archivo, data_only=True)` (`767`) lacks `read_only=True` and `wb.close()`; `list(ws.iter_rows(values_only=True))` (`769`) loads entire sheet into RAM; no max rows/cols/cell-length limits; silently synthesizes dummy `nombre`/`descripcion`/`duracion`/`ubicacion` (`657-664`); accepts `precio == 0` (`674`); ignores MEJ-003 fields (`modalidades_turismo`, adventure safety/certification rules from `SerializersCreateNewPack`); bypasses `PaqueteTuristico.save()` for `fijo` expiration; runs `bulk_create`/`bulk_update` outside `transaction.atomic()`.
   - `autenticacion/views_productos.py:114-287` (`CargaMasivaProductosAPIView`):
     - `post()` (`155-287`): no file size limit; accepts `.xls` extension (`258`); no zip-bomb check; `openpyxl.load_workbook(archivo, data_only=True)` (`259`) lacks `read_only=True` and `wb.close()`; `list(ws.iter_rows(values_only=True))` (`261`) loads entire sheet into RAM; no max rows/cols/cell-length limits; allows empty `nombre`/`sku` and exceeds `max_length` (`nombre=40`, `sku=150`); coerces invalid/negative `stock` and `precio` to `0` (`203-213`); accepts `precio == 0`; converts `precio` with `float()` instead of `Decimal`; creates `"General"` category silently on invalid `categoria_id` (`229-232`).

---

### Scope 3 — `DashboardKPIsView` & Postventa

1. **`DashboardKPIsView` (`autenticacion/views.py:1315-1634`)**:
   - Lines `1320-1327`:
     ```python
     1320:         months_range = int(request.query_params.get('months', 24))
     1321:         filter_month = request.query_params.get('month')
     1322:         filter_year = request.query_params.get('year')
     ...
     1326:         month = int(filter_month) if filter_month else now.month
     1327:         year = int(filter_year) if filter_year else now.year
     ```
     - Non-numeric `months`, `month`, or `year` raises `ValueError` (HTTP 500).
     - Out-of-range `month` (e.g. `0`, `13`) or `year` (e.g. `0`, `99999`) raises `ValueError` in `date(year, month, 1)` (`1341, 1482`).
     - Unbounded `months` (e.g. `<= 0` or `9999999`) causes empty/infinite-like loop or `ValueError` (`year 0 is out of range`) at `date(rel_year, rel_month, 1)` (`1406, 1552`).
   - Lines `1406-1411` & `1552-1557` (**`M3` note on `TruncMonth`**):
     ```python
     1406:         start_date_range = date(rel_year, rel_month, 1)
     1407:         ventas_mensuales = detalles_base.exclude(estado__in=estados_excluidos).annotate(
     1408:             mes_trunc=TruncMonth('venta__fecha')
     1409:         ).filter(mes_trunc__gte=start_date_range).values('mes_trunc').annotate(
     ```
     - Compares `TruncMonth('venta__fecha')` (`DateTimeField`) against a naive `datetime.date` (`start_date_range`), triggering `RuntimeWarning: DateTimeField received a naive datetime` under `USE_TZ=True`. Also `TruncDate` (`1376, 1524`) and `TruncMonth` (`1408, 1554`) do not pass `tzinfo=timezone.get_current_timezone()` explicitly.

2. **Postventa Return Window (`autenticacion/operaciones_pedidos.py:64-96`, `autenticacion/models.py:526-565`, `autenticacion/views.py:1834, 2629-2640`)**:
   - `ConfigLegalView` (`views.py:1834`) and `terminos.vue:97` declare `'retracto_dias_habiles': 5` (*"5 días hábiles siguientes a la entrega del bien"*, Ley 1480 de 2011).
   - `Detalles_Venta` (`models.py:544-550`) currently has NO `entregado_en` timestamp field (`DateTimeField(null=True, blank=True)`).
   - `cambiar_producto` (`operaciones_pedidos.py:84-96`) allows `'Entregado' -> 'Devuelto'` for any `not proveedor` buyer indefinitely without checking elapsed business days since delivery.
   - `SolicitarDevolucionAPIView.post` (`views.py:2636-2639`) and `CancelarPedidoTuristaAPIView.post` (`views.py:2649-2652`) call `request.data.get('id_detalle')` without checking `isinstance(request.data, dict)`.

---

### Scope 4 — Throttles & Auth Hardening

1. **`CredentialsThrottle` & Auth Throttles (`autenticacion/throttles.py:9-54`, `autenticacion/urls.py:33`, `autenticacion/views.py:333-351`, `amazoniaviva/urls.py:22`, `amazoniaviva/settings.py:165, 222-229`)**:
   - `autenticacion/throttles.py:36-38`:
     ```python
     36:     def get_ident(self, request):
     37:         # El proxy debe preservar REMOTE_ADDR o aplicar su propio límite por IP real.
     38:         return request.META.get('REMOTE_ADDR', '')
     ```
     - Behind Docker `proxy-network` (`docker-compose.yml:65`), `REMOTE_ADDR` is the reverse proxy container IP, causing all users to share one `ip:` bucket (global 5/min lockout).
     - Naive `X-Forwarded-For.split(',')[0]` would allow client IP spoofing. Safe extraction requires taking the right-most `TRUSTED_PROXY_COUNT`-th validated IP from `HTTP_X_FORWARDED_FOR` ONLY when `REMOTE_ADDR` is a private/loopback IP and `TRUSTED_PROXY_COUNT >= 1`, falling back to `REMOTE_ADDR` otherwise.
   - Unthrottled auth endpoints:
     - `autenticacion/urls.py:33`: `path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh')` has NO throttle.
     - `amazoniaviva/urls.py:22`: `path('admin/', admin.site.urls)` has NO throttle on `POST /admin/login/`. (Note: `GET /admin/login/` is used by `docker-compose.yml:56` and `amazoniaviva/Dockerfile:29` `HEALTHCHECK`, so only `POST` to `/admin/login/` should be throttled!).
     - Note: `Registro*`, `Login`, `VerificarEmail`, `ConfirmarVerificacionEmailView`, `ReenviarVerificacionEmailView`, `SolicitarRecuperacionPasswordView`, `ConfirmarRecuperacionPasswordView`, and `ConfirmarPasswordView` already have `RegistroThrottle`/`AuthEmailThrottle`/`CredentialsThrottle`.

2. **`M5` Carry-Forward (`autenticacion/views.py:126, 1849`)**:
   - `VerificarEmail.post` (`autenticacion/views.py:125-148`) and `ConfirmarPasswordView.post` (`autenticacion/views.py:1848-1861`) call `request.data.get(...)` directly without `if not isinstance(request.data, dict):` -> JSON body `[]` passes `CredentialsThrottle` (`throttles.py:18`) and raises `AttributeError` (`500`).
   - Same `request.data.get(...)` exposure exists on `Logout.post` (`340`), `FavoritoView.post` (`1098`), `CarritoView.post` (`1188`), `GestionAnularReservaAgenciaAPIView.post` (`2463`), `GestionAnularReservaProveedorAPIView.post` (`2476`), `GestionActualizarEstadoPedidoAPIView.post` (`2489`), `SolicitarDevolucionAPIView.post` (`2638`), `CancelarPedidoTuristaAPIView.post` (`2651`), `GestionAnularSalidaAgenciaAPIView.post` (`2667`).

---

### Scope 5 — M2–M4 Backend Carry-Forwards

1. **`vistas_experiencias.py:186` stale comment**:
   - **Already resolved**: Checked `autenticacion/vistas_experiencias.py:180-225` and ran `grep -rn "Integer" autenticacion/vistas_experiencias.py` (0 matches). No action needed for the stale comment.
2. **`FavoritoView.post` (`autenticacion/views.py:1109-1117`)**:
   ```python
   1109:             def _parse_pos_int(val):
   1110:                 if isinstance(val, bool):
   1111:                     return None
   1112:                 if isinstance(val, int):
   1113:                     return val if val > 0 else None
   1114:                 if isinstance(val, str) and val.strip().isdigit():
   1115:                     parsed = int(val.strip())
   1116:                     return parsed if parsed > 0 else None
   1117:                 return None
   ```
   - Missing `<= 2147483647` int32 upper bound (`10**25` causes PostgreSQL `DataError` 500) and missing `.isascii()` before `.isdigit()` (`'²'.isdigit()` is `True`, then `int('²')` raises `ValueError` 500).
3. **`ExportarDespachoProveedorAPIView` & `ExportarManifiestoAgenciaAPIView` (`autenticacion/vistas_reportes.py:31-67, 142-185`)**:
   - `ExportarDespachoProveedorAPIView.post` (`153, 175-182`): `isinstance(producto_id, bool)` rejects `bool`, NOT `float` (`1.5` truncates to `1`), nor `> 2147483647`, nor non-ASCII `isdigit()`; `detalles_ids` (`153`) lacks `x <= 2147483647` and list length cap.
   - `ExportarManifiestoAgenciaAPIView.post` (`31-67`):
     - Line `35`: `request.data.get('formato', 'XLS').upper()` crashes if `formato` is `None`/non-str.
     - Line `40`: `paquete_id` passed unvalidated into `get_object_or_404` (`"abc"`, `1.5`, `10**25` -> 500).
     - Lines `48-57`: `mes.split('-')` lacks `len(parts) == 2`, `1900 <= y <= 9999`, `1 <= m <= 12`, and uses bare `except:`.
     - Lines `59-64`: `fecha` passed raw into `ReservaFecha.objects.filter(..., fecha=fecha)` without `date.fromisoformat()` -> invalid date raises Django `ValidationError` (500).
4. **`GestionAnularSalidaAgenciaAPIView` (`autenticacion/views.py:2655-2679`, shifted from `views.py:2385`)**:
   - Lines `2670-2672`:
     ```python
     2670:         paquete = get_object_or_404(PaqueteTuristico, pk=request.data.get('paquete_id'), agencia_id=request.user.pk)
     2671:         ventas = ReservaFecha.objects.filter(paquete=paquete, fecha=fecha).values_list('venta_id', flat=True)
     2672:         detalles = list(Detalles_Venta.objects.filter(venta_id__in=ventas, paquete=paquete.pk, estado='Confirmado').select_related('venta'))
     ```
     - Does not filter `venta__estado_pago__in=('Pagado', 'Simulado')`, so a legacy unpaid/review `Confirmado` row causes `cancelar_tour` (`operaciones_pedidos.py:113`) to abort the whole batch. Also `paquete_id` is not validated as positive int32 before `get_object_or_404`, and `fecha < timezone.localdate()` is not checked upfront if `detalles` is empty or before locking.
5. **`SolicitudRetiroSerializer` (`autenticacion/vistas_liquidacion.py:318-338`, `autenticacion/models.py:628-632`)**:
   - `DictField` allows `child=CharField(max_length=150)`, exceeding `SolicitudRetiro` DB column lengths (`banco: 100`, `cuenta: 100`, `tipo_cuenta: 50`, `numero_documento: 50`), risking PostgreSQL `DataError` (500).
   - Line `333`: `datos['cuenta'].isdigit()` lacks `.isascii()`.

---

## 2. Logic Chain & Exact Implementation Plan for `worker_m6a`

### Edit Group A — New Shared Upload/File Hardening Helper (`autenticacion/uploads.py`, new file)
Create `autenticacion/uploads.py` to centralize image, ZIP-bomb, and tabular upload validation:
- Constants:
  - `IMAGEN_FORMATOS_PERMITIDOS = {'image/jpeg', 'image/png', 'image/webp', 'image/gif'}`
  - `PIL_FORMATOS_PERMITIDOS = {'JPEG', 'PNG', 'WEBP', 'GIF'}`
  - `MAX_IMAGEN_BYTES = 10 * 1024 * 1024` (10 MB for products/evidences/packages; `PerfilFotoView` keeps `20 * 1024 * 1024` to match `useImagenPerfil.js:7` & `tests.py:1650`)
  - `MAX_IMAGE_PIXELS = 25_000_000`
  - `MAX_BULK_FILE_BYTES = 5 * 1024 * 1024`
  - `MAX_XLSX_ENTRIES = 200`
  - `MAX_XLSX_UNCOMPRESSED_BYTES = 25 * 1024 * 1024`
  - `MAX_BULK_ROWS = 500`
  - `MAX_BULK_COLS = 50`
  - `MAX_CELL_CHARS = 2000`
- Function `validar_archivo_imagen(archivo, max_bytes=MAX_IMAGEN_BYTES)`:
  1. Check `archivo` exists and `0 < getattr(archivo, 'size', 0) <= max_bytes`; else raise DRF `ValidationError`.
  2. Check `content_type = (getattr(archivo, 'content_type', '') or '').lower().split(';')[0].strip()` is in `IMAGEN_FORMATOS_PERMITIDOS`; else raise `ValidationError`.
  3. Read first 16 bytes -> `archivo.seek(0)` -> verify magic bytes (`\xff\xd8\xff` for JPEG, `\x89PNG\r\n\x1a\n` for PNG, `GIF87a`/`GIF89a` for GIF, `RIFF....WEBP` for WEBP); else raise `ValidationError`.
  4. Verify with Pillow (`PIL.Image`): temporarily guard pixel count (`width * height <= MAX_IMAGE_PIXELS`, catching `Image.DecompressionBombError`, `UnidentifiedImageError`, `OSError`), open with `Image.open(archivo)`, assert `img.format in PIL_FORMATOS_PERMITIDOS` and matches magic-byte family, call `img.verify()`, close, and ALWAYS `archivo.seek(0)` in `finally:`.
- Function `validar_xlsx_zip_seguro(archivo)`:
  1. Verify `archivo.size <= MAX_BULK_FILE_BYTES` and first 4 bytes == `b'PK\x03\x04'`; `archivo.seek(0)`.
  2. Open `zipfile.ZipFile(archivo, 'r')`: reject `BadZipFile`, `len(infolist) > MAX_XLSX_ENTRIES`, path traversal (`..` or leading `/` or `\`), and missing `'[Content_Types].xml'` or `'xl/workbook.xml'`.
  3. Stream-read every entry in 64 KB chunks up to a cumulative `MAX_XLSX_UNCOMPRESSED_BYTES` counter (catching spoofed `info.file_size` headers -> raise `ValidationError` on zip bomb); always `archivo.seek(0)` in `finally:`.

### Edit Group B — `autenticacion/serializers_productos.py` & `autenticacion/serializers.py`
1. `autenticacion/serializers_productos.py:20-24`:
   - Import `validar_archivo_imagen, MAX_IMAGEN_BYTES` from `.uploads`.
   - Change `archivos_subidos` to:
     ```python
     archivos_subidos = serializers.ListField(
         child=serializers.ImageField(validators=[validar_archivo_imagen]),
         max_length=10,
         write_only=True,
         required=False,
     )
     ```
2. `autenticacion/serializers.py:247-251`:
   - Import `validar_archivo_imagen` from `.uploads`.
   - Update `SerializersCreateNewPack.archivos_subidos` to:
     ```python
     archivos_subidos = serializers.ListField(
         child=serializers.ImageField(validators=[validar_archivo_imagen]),
         max_length=10,
         write_only=True,
         required=False,
     )
     ```

### Edit Group C — `autenticacion/vistas_experiencias.py` (`DetalleFeedbackView`, `SubirEvidenciaView`, `DescargarEvidenciasZipView`)
1. Imports (`line 1-18`): add `import logging`, `import tempfile`, `from urllib.parse import urlsplit`, `from django.db import IntegrityError, transaction`, `from django.conf import settings`, `from .permissions import IsAgencia, IsComprador, IsTurista`, `from .uploads import validar_archivo_imagen`, and `logger = logging.getLogger('autenticacion')`.
2. `SubirEvidenciaView.post` (`121-141`):
   - Check `detalle.venta.estado_pago == 'Pagado'` and `detalle.estado in ('Confirmado', 'Realizado')`; else `raise ValidationError({'error': 'Solo puedes subir evidencias de reservas pagadas y activas.'})`.
   - Check `1 <= len(archivos) <= 20` (400 if empty or >20).
   - Validate **all** files via `validar_archivo_imagen(archivo)` in a loop BEFORE creating any `ExperienciaEvidencia` (and wrap creation in `with transaction.atomic():` or only after all pass validation).
3. `DetalleFeedbackView` (`144-224`):
   - Change line 146 to `permission_classes = [IsComprador]`.
   - In `get` (`148-164`):
     - `select_related('paquete', 'producto', 'venta')`, filter `pk=pk, venta__usuario=request.user, venta__estado_pago='Pagado'`.
     - If `detalle.estado in ('Cancelado', 'Rechazado', 'Reembolso', 'Reembolsado', 'Devuelto', 'Pendiente de Pago')`: `raise ValidationError({'error': 'Esta compra no admite calificaciones.'})`.
     - `'tour_nombre': paquete_obj.nombre if paquete_obj else (detalle.producto.nombre if detalle.producto else "Experiencia")`.
   - In `post` (`166-198`):
     - Guard `if not isinstance(request.data, dict): raise ValidationError({'error': 'Formato de solicitud inválido.'})`.
     - Validate `puntuacion` (`not isinstance(puntuacion, bool) and isinstance(puntuacion, int) and 1 <= puntuacion <= 5`) and `comentario` (`''` if `None`, must be `str`, `len <= 2000`).
     - Inside `with transaction.atomic():`:
       - Lock `detalle = get_object_or_404(Detalles_Venta.objects.select_for_update().select_related('venta', 'paquete', 'producto'), pk=pk, venta__usuario=request.user, venta__estado_pago='Pagado')`.
       - Verify `detalle.venta.estado == 'Completado'` (or if legacy test has `'Pagado'`, wait: `wompi.py` sets `Completado` and `tests.py` sets `Completado`; checking `detalle.venta.estado_pago == 'Pagado'` + completed `detalle.estado` is exact).
       - If `detalle.paquete_id`:
         - If `detalle.estado == 'Confirmado'`: check `ReservaFecha.objects.filter(venta=detalle.venta, paquete_id=detalle.paquete_id).first()`, `fecha_act = res.fecha if res else detalle.paquete.fecha_realizacion`. If `fecha_act and fecha_act < fecha_de_hoy()`: promote `detalle.estado = 'Realizado'; detalle.save(update_fields=['estado'])`.
         - Require `detalle.estado == 'Realizado'`; else `raise ValidationError({'error': 'Solo puedes calificar experiencias ya realizadas y pagadas.'})`.
       - Else if `detalle.producto_id`:
         - Require `detalle.estado == 'Entregado'`; else `raise ValidationError({'error': 'Solo puedes calificar productos entregados y pagados.'})`.
       - Else: `raise ValidationError({'error': 'Detalle sin artículo asociado.'})`.
       - Eliminate `MultipleObjectsReturned` & race `IntegrityError`:
         ```python
         qs = ExperienciaCalificacion.objects.select_for_update().filter(detalle_venta=detalle).order_by('-id')
         calificacion = qs.first()
         if calificacion:
             calificacion.puntuacion = puntuacion
             calificacion.comentario = comentario
             calificacion.save(update_fields=['puntuacion', 'comentario'])
             if qs.count() > 1:
                 qs.exclude(pk=calificacion.pk).delete()
         else:
             calificacion = ExperienciaCalificacion.objects.create(
                 detalle_venta=detalle,
                 puntuacion=puntuacion,
                 comentario=comentario,
             )
         ```
   - In `_update_package_rating` & `_update_product_rating` (`199-224`):
     - Add `.exclude(detalle_venta__estado__in=['Cancelado', 'Rechazado', 'Reembolso', 'Reembolsado', 'Devuelto'])`.
     - Replace `print(...)` (lines `210, 223, 290`) with `logger.exception(...)`.
   - Clean duplicate `permission_classes = [IsTurista]` at line `228`/`230`.
4. `DescargarEvidenciasZipView.get` (`296-364`):
   - Check `detalle.venta.estado_pago == 'Pagado'`.
   - Cap `evidencias = list(detalle.evidencias.all()[:50])`.
   - Use `tempfile.SpooledTemporaryFile(max_size=5 * 1024 * 1024, mode='w+b')` instead of unbounded `io.BytesIO()`. Close/cleanup on exception (`try ... except: tmp.close(); raise`).
   - Enforce `MAX_EVIDENCE_IMAGE_BYTES = 20 * 1024 * 1024` per image and `MAX_ZIP_TOTAL_BYTES = 100 * 1024 * 1024` across the archive.
   - Validate `ev.imagen.url` scheme == `'https'` (or `'http'` only in `DEBUG`), host in `{'res.cloudinary.com'}` or `.endswith('.cloudinary.com')`.
   - Stream download: `with session.get(ev.imagen.url, timeout=(5, 20), stream=True, allow_redirects=False) as img_resp:`, read via `iter_content(65536)` into a `SpooledTemporaryFile` or bounded `BytesIO` checking per-image and total ZIP caps, then `zip_file.write(...)` / `writestr(...)`.
   - Return `FileResponse(tmp, as_attachment=True, filename=f"experiencia_{pk}.zip", content_type='application/zip')` (`FileResponse` closes `tmp` after streaming).

### Edit Group D — Excel & CSV Bulk Hardening (`autenticacion/views.py:569-803` & `autenticacion/views_productos.py:114-287`)
1. **`CargaMasivaProductosAPIView.post` (`autenticacion/views_productos.py:155-287`)**:
   - Check `archivo.size <= MAX_BULK_FILE_BYTES` (400 if exceeded).
   - Reject `.xls` unless valid `.xlsx` (`PK\x03\x04` + `validar_xlsx_zip_seguro(archivo)`), returning 400 `"Formato no soportado. Use .csv o .xlsx"` for legacy binary `.xls` or unknown files.
   - For `.csv`: read up to `MAX_BULK_FILE_BYTES + 1`, reject `b'\x00' in raw` and decode UTF-8-sig (catch `UnicodeDecodeError` -> 400). Enforce `MAX_BULK_COLS` and `MAX_BULK_ROWS` (400 if >500 non-empty data rows).
   - For `.xlsx`: call `validar_xlsx_zip_seguro(archivo)`, then `wb = openpyxl.load_workbook(archivo, read_only=True, data_only=True)` in `try ... finally: wb.close()`. Stream via `ws.iter_rows(values_only=True)` without `list(...)`; enforce `MAX_BULK_COLS`, `MAX_BULK_ROWS`, and `MAX_CELL_CHARS`.
   - Row validation:
     - Require non-empty `nombre` (`<= 40` chars) and non-empty `sku` (`<= 150` chars); append row error and skip if missing/too long.
     - Parse `stock` as `int` (`>= 0`, reject floats/NaN/negatives -> row error).
     - Parse `precio` as `Decimal` (`is_finite()`, `>= Decimal('0.01')`, `<= Decimal('9999999999.99')` -> row error if `<= 0` or invalid).
     - Validate `categoria_id` if provided (if invalid/not found -> row error, do NOT auto-create `'General'`!).
   - Wrap `Productos.objects.bulk_create(productos_a_crear)` in `with transaction.atomic():`.
2. **`CargaMasivaPaquetesAPIView` (`autenticacion/views.py:569-803`)**:
   - Update `get()` template (`579-590`) to include MEJ-003 columns: `["nombre", "descripcion", "precio", "duracion", "capacidad", "tipo_paquete", "ubicacion", "categoria_id", "modalidades_turismo", "fecha_realizacion", "requisitos_participantes", "condiciones_operacion", "medidas_seguridad", "informacion_sostenibilidad"]`.
   - Same file size, CSV UTF-8/null-byte, zip-bomb (`validar_xlsx_zip_seguro`), `read_only=True` + `wb.close()`, and `MAX_BULK_ROWS`/`MAX_BULK_COLS`/`MAX_CELL_CHARS` limits.
   - Row validation + MEJ-003:
     - Require non-empty `nombre` (`<= 200`), `descripcion`, `duracion` (`<= 100`), `ubicacion` (`<= 255`).
     - Parse `precio` as `Decimal` (`is_finite()`, `>= Decimal('0.01')`, `<= Decimal('99999999.99')`).
     - Parse `capacidad` as `int >= 1`.
     - Add MEJ-003 columns to `campos_base` so they are not treated as `incluido` items.
     - Validate `modalidades_turismo` (comma/semicolon-separated codes) against active `ModalidadTurismo` codes (`estandar__activo=True, activa=True`); require >= 1 valid modality for new tours.
     - If `'aventura'` is in `modalidades_turismo`, require `requisitos_participantes`, `condiciones_operacion`, `medidas_seguridad`, and valid `certificacion_aventura` (or reject `'aventura'` rows lacking certification columns `cert_organismo`, `cert_codigo`, `cert_vigente_hasta` >= `timezone.localdate()`).
     - If `tipo_paquete == 'fijo'`, require valid ISO `fecha_realizacion` (and set `activo = fecha_realizacion >= timezone.localdate()`, mirroring `PaqueteTuristico.save()`).
   - Wrap `bulk_create`/`bulk_update` in `with transaction.atomic():`.

### Edit Group E — `DashboardKPIsView` & Postventa Return Window
1. **`DashboardKPIsView` (`autenticacion/views.py:1315-1634`)**:
   - Replace lines `1320-1327`:
     ```python
     from rest_framework.exceptions import ValidationError
     now = timezone.localtime()

     def _parse_query_int(param_name, default_val, min_val, max_val):
         raw = request.query_params.get(param_name)
         if raw is None or str(raw).strip() == '':
             return default_val
         cleaned = str(raw).strip()
         if not (cleaned.isascii() and cleaned.isdigit()):
             raise ValidationError({param_name: f'El parámetro {param_name} debe ser un entero válido.'})
         val = int(cleaned)
         if not (min_val <= val <= max_val):
             raise ValidationError({param_name: f'El parámetro {param_name} debe estar entre {min_val} y {max_val}.'})
         return val

     months_range = _parse_query_int('months', 24, 1, 60)
     month = _parse_query_int('month', now.month, 1, 12)
     year = _parse_query_int('year', now.year, 2000, 2100)
     ```
   - Fix `TruncMonth` / `TruncDate` naive date comparison (`views.py:1373-1415` and `1521-1561`):
     - Import `datetime` at top of `views.py` (`from datetime import date, datetime, timedelta`).
     - Compute aware start datetime: `bogota_tz = timezone.get_current_timezone()` and `start_dt_range = timezone.make_aware(datetime(rel_year, rel_month, 1, 0, 0, 0), bogota_tz)`.
     - Use `.filter(venta__fecha__gte=start_dt_range).annotate(mes_trunc=TruncMonth('venta__fecha', tzinfo=bogota_tz))` and `TruncDate('venta__fecha', tzinfo=bogota_tz)` — completely eliminates Django's naive `datetime.date` vs `DateTimeField` `RuntimeWarning` under `USE_TZ=True` and matches `America/Bogota`!
2. **Postventa 5-Business-Day Return Window (`autenticacion/models.py`, `autenticacion/migrations/0023_detalles_venta_entregado_en.py`, `autenticacion/operaciones_pedidos.py`)**:
   - In `autenticacion/models.py:550` (`Detalles_Venta`): add `entregado_en = models.DateTimeField(null=True, blank=True)`.
   - Create migration `autenticacion/migrations/0023_detalles_venta_entregado_en.py` depending on `('autenticacion', '0022_usuario_verificacion_terminos_docs')` with `migrations.AddField(model_name='detalles_venta', name='entregado_en', field=models.DateTimeField(blank=True, null=True))`.
   - In `autenticacion/operaciones_pedidos.py`:
     - Add `RETRACT_BUSINESS_DAYS = 5` and `sumar_dias_habiles(fecha_inicio, dias_habiles=5)` (Mon–Fri `weekday() < 5`, matching `ConfigLegalView`'s `retracto_dias_habiles: 5` and `terminos.vue:97`).
     - In `cambiar_producto` (`64-96`):
       - When `nuevo == 'Entregado'`: set `detalle.entregado_en = timezone.now()`, include `'entregado_en'` in `update_fields`.
       - When `nuevo == 'Devuelto'` and `not proveedor`:
         ```python
         fecha_ref_dt = detalle.entregado_en or detalle.venta.fecha
         fecha_entrega = timezone.localdate(fecha_ref_dt)
         fecha_limite = sumar_dias_habiles(fecha_entrega, RETRACT_BUSINESS_DAYS)
         if timezone.localdate() > fecha_limite:
             raise ValidationError({'error': 'El plazo de 5 días hábiles desde la entrega para solicitar la devolución ha vencido.'})
         ```

### Edit Group F — Throttles & Auth Hardening (`amazoniaviva/settings.py`, `amazoniaviva/urls.py`, `autenticacion/throttles.py`, `autenticacion/urls.py`, `autenticacion/views.py`, `.env.example`)
1. `amazoniaviva/settings.py`:
   - Add `TRUSTED_PROXY_COUNT = config('TRUSTED_PROXY_COUNT', default=1, cast=int)` (document in `.env.example`).
2. `autenticacion/throttles.py`:
   - Import `ipaddress` and `from django.conf import settings`.
   - Update `CredentialsThrottle.get_ident(self, request)`:
     ```python
     def get_ident(self, request):
         remote_addr = (request.META.get('REMOTE_ADDR') or '').strip()
         trusted_proxies = max(0, int(getattr(settings, 'TRUSTED_PROXY_COUNT', 0) or 0))
         xff = request.META.get('HTTP_X_FORWARDED_FOR')
         if xff and trusted_proxies > 0 and remote_addr:
             try:
                 remote_ip = ipaddress.ip_address(remote_addr)
                 if remote_ip.is_private or remote_ip.is_loopback:
                     candidates = [part.strip() for part in xff.split(',') if part.strip()]
                     parsed_ips = []
                     for cand in candidates:
                         parsed_ips.append(str(ipaddress.ip_address(cand)))
                     if len(parsed_ips) >= trusted_proxies:
                         return parsed_ips[-trusted_proxies]
             except ValueError:
                 pass
         return remote_addr or 'unknown'
     ```
   - Add `TokenRefreshThrottle(CredentialsThrottle)` (`scope_prefix = 'token_refresh:'`, `max_attempts = 30`) and `AdminLoginThrottle(CredentialsThrottle)` (`scope_prefix = 'admin_login:'`, `max_attempts = 5`).
3. `autenticacion/views.py` & `autenticacion/urls.py`:
   - Add `class RefreshTokenView(TokenRefreshView): throttle_classes = [TokenRefreshThrottle]` in `views.py` (or import in `urls.py:33`: `path('token/refresh/', RefreshTokenView.as_view(), name='token_refresh')`).
   - Note: `RefreshTokenView` should not break `test_refresh_rotation_and_logout` (2 calls < 30/min).
   - Guard `if not isinstance(request.data, dict): return Response({'error': 'Formato de solicitud inválido.'}, status=status.HTTP_400_BAD_REQUEST)` in:
     - `VerificarEmail.post` (`views.py:125`) + validate `formEmail`/`formUsername`/`formIdentidad` are `str` if present.
     - `ConfirmarPasswordView.post` (`views.py:1848`) + validate `isinstance(password, str)`.
     - Also `Logout.post` (`338`), `FavoritoView.post` (`1096`), `CarritoView.post` (`1184`), `CarritoView.patch` (`1222`), `GestionAnularReservaAgenciaAPIView.post` (`2461`), `GestionAnularReservaProveedorAPIView.post` (`2474`), `GestionActualizarEstadoPedidoAPIView.post` (`2487`), `SolicitarDevolucionAPIView.post` (`2636`), `CancelarPedidoTuristaAPIView.post` (`2649`), `GestionAnularSalidaAgenciaAPIView.post` (`2662`).
4. `amazoniaviva/urls.py:22`:
   - Throttle `POST /admin/login/` (WITHOUT throttling `GET /admin/login/` so `docker-compose.yml`/`Dockerfile` `HEALTHCHECK` stays green!) by placing `path('admin/login/', admin_login_throttled)` BEFORE `path('admin/', admin.site.urls)` where `admin_login_throttled(request, *args, **kwargs)` checks `if request.method == 'POST' and not AdminLoginThrottle().allow_request(request, None): return HttpResponse('Demasiados intentos. Intente nuevamente en un minuto.', status=429)` and delegates to `admin.site.login(request, *args, **kwargs)`.

### Edit Group G — M2–M4 Backend Carry-Forwards
1. `autenticacion/vistas_experiencias.py:186`: **No edit needed** (stale comment already removed in M3).
2. `autenticacion/views.py:1109-1117` (`FavoritoView.post._parse_pos_int`):
   - Enforce `1 <= val <= 2147483647` and `cleaned.isascii() and cleaned.isdigit()`.
3. `autenticacion/vistas_reportes.py`:
   - Add shared `_parse_int32_id(val)` helper rejecting `bool`, `float`, non-ASCII digits, `<= 0`, `> 2147483647`.
   - `ExportarDespachoProveedorAPIView.post` (`142-185`): guard `isinstance(request.data, dict)`; use `_parse_int32_id(producto_id)` (explicitly rejecting `float` `1.5` and `> 2147483647`); cap `detalles_ids` elements `<= 2147483647` and `len(detalles_ids) <= 5000`.
   - `ExportarManifiestoAgenciaAPIView.post` (`31-67`): guard `isinstance(request.data, dict)`; fix `formato = str(request.data.get('formato', 'XLS')).upper()`; validate `paquete_id` with `_parse_int32_id`; align `mes` parsing (`len(parts) == 2`, `isascii().isdigit()`, `1900 <= y <= 9999`, `1 <= m <= 12`, `periodo_label = f"Mes_{y:04d}-{m:02d}"`); validate `fecha` with `date.fromisoformat(str(fecha).strip())` returning 400 JSON on `ValueError`/`TypeError`.
   - `ExportarVentasGlobalesMensualAPIView.post` (`291-307`): guard `isinstance(request.data, dict)`; add `.isascii().isdigit()` check on `mes` parts.
4. `autenticacion/views.py:2655-2679` (`GestionAnularSalidaAgenciaAPIView.post`):
   - Guard `isinstance(request.data, dict)`.
   - Validate `paquete_id` via `entero_positivo(request.data.get('paquete_id'), 2147483647)`.
   - Validate `fecha >= timezone.localdate()`.
   - Pre-filter `venta__estado_pago__in=('Pagado', 'Simulado')` on BOTH `ReservaFecha.objects.filter(paquete=paquete, fecha=fecha, venta__estado_pago__in=('Pagado', 'Simulado'))` and `Detalles_Venta.objects.filter(venta_id__in=ventas, paquete=paquete.pk, estado='Confirmado', venta__estado_pago__in=('Pagado', 'Simulado'))`.
5. `autenticacion/vistas_liquidacion.py:318-338` (`SolicitudRetiroSerializer.validate`):
   - Enforce DB column length caps (`len(datos['numero']) <= 50`, `len(datos['cuenta']) <= 100`, `len(datos['titular']) <= 150`; and for `transferencia_bancaria`: `len(datos['banco']) <= 100`, `len(datos['tipo_cuenta']) <= 50`).
   - For wallet (`nequi`, `daviplata`): require `datos['cuenta'].isascii() and datos['cuenta'].isdigit() and len(datos['cuenta']) == 10`.

### Edit Group H — Tests (`autenticacion/tests.py`)
1. Update `ImagenesPerfilTests.imagen()` (`tests.py:1595-1596`) to generate valid minimal PNG bytes (using `PIL.Image.new('RGB', (2, 2), color='green')` saved to `io.BytesIO()`, or padded trailing bytes after valid PNG header/chunks ONLY when testing `> 20 MB`, since size check runs before Pillow verify).
2. Add focused tests covering:
   - `DetalleFeedbackView`: `Agencia` (`IsComprador`) rating a paid & `'Entregado'` product (200); rejecting `'Pendiente de Empaque'`/`'Llegó'`/`'Confirmado'` (future tour) with 400; auto-promoting past `'Confirmado'` tour to `'Realizado'` and allowing rating; preventing `MultipleObjectsReturned` when legacy duplicate rows exist; rejecting non-dict JSON `[]`.
   - Upload/ZIP/Excel hardening: spoofed PNG content-type with `b'not-a-png'` rejected (400); `ProductoSerializer` rejecting `.svg`/`.txt` (400); `SubirEvidenciaView` rejecting invalid image/oversized/>20 files (400); `DescargarEvidenciasZipView` streaming bounded ZIP; `CargaMasivaProductosAPIView`/`CargaMasivaPaquetesAPIView` rejecting zip bombs, `> 500` rows, `precio <= 0`, missing MEJ-003 `modalidades_turismo`, empty names.
   - `DashboardKPIsView` & Postventa: invalid `months`/`month`/`year` (`abc`, `0`, `13`, `999`) -> 400; `TruncMonth` multi-month query without naive datetime warning; `SolicitarDevolucionAPIView` allowing return within 5 business days of `entregado_en` (200) and rejecting on business day 6 (400).
   - Throttles & Carry-forwards: `CredentialsThrottle` `X-Forwarded-For` right-most extraction behind trusted private proxy + spoof resistance; `TokenRefreshView` & `POST /admin/login/` throttling (429) while `GET /admin/login/` remains 200; `VerificarEmail`/`ConfirmarPasswordView` returning 400 on JSON `[]`; `FavoritoView.post` rejecting `2147483648` and `'²'`; `ExportarDespachoProveedorAPIView` rejecting float `1.5` and `ExportarManifiestoAgenciaAPIView` rejecting invalid `fecha`/`mes`/`paquete_id`; `GestionAnularSalidaAgenciaAPIView` skipping unpaid `Confirmado` rows without aborting paid cancellations; `SolicitudRetiroSerializer` rejecting `numero > 50`, `banco > 100`, `cuenta > 100`, and Unicode digits in wallet `cuenta`.

---

## 3. Caveats

1. **Django Runtime Absent in This Container**: `django`, `Pillow`, `openpyxl`, and `psql` are not installed in this host sandbox, so runtime execution of `manage.py check`, `makemigrations --check`, and `manage.py test` could not be performed here and must run in CI / Docker (`M7_validation_certification`).
2. **Migration `0023` Numbering Coordination**: Adding `entregado_en` to `Detalles_Venta` requires `0023_detalles_venta_entregado_en.py`. Ensure no other worker creates a `0023_*` migration concurrently (`M6b` owns `frontend_project/src/**` only, so `M6a` is the sole owner of `autenticacion/migrations/**`).
3. **Out-of-Scope Observation (Informational)**: `CatalogoTours.get` (`views.py:826-847`) and `CatalogoProductos.get` (`views.py:1010-1013`) pass `agencia_id`/`proveedor_id` into raw SQL `%s` without integer validation and `CatalogoTours` has no upper bound on `page_size` — noted for `worker_m6a` only if also addressing catalog P2 hardening; it is separate from the 5 scoped items above.

---

## 4. Conclusion

The backend codebase on `docs/mej-005-pagos` is ready for `worker_m6a` to apply Edit Groups A–H cleanly across `autenticacion/uploads.py` (new), `autenticacion/models.py`, `autenticacion/migrations/0023_detalles_venta_entregado_en.py` (new), `autenticacion/operaciones_pedidos.py`, `autenticacion/serializers.py`, `autenticacion/serializers_productos.py`, `autenticacion/vistas_experiencias.py`, `autenticacion/views_productos.py`, `autenticacion/views.py`, `autenticacion/vistas_reportes.py`, `autenticacion/vistas_liquidacion.py`, `autenticacion/throttles.py`, `autenticacion/urls.py`, `amazoniaviva/settings.py`, `amazoniaviva/urls.py`, `.env.example`, and `autenticacion/tests.py`.

---

## 5. Verification Method

After `worker_m6a` applies the changes, verify with:
1. **Static & Repo Integrity**:
   ```bash
   git rev-parse main  # must equal 8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7
   git branch --show-current  # must equal docs/mej-005-pagos
   python scripts/versionamiento.py check
   python -m unittest discover -s tests -p 'test_versionamiento.py' -v
   python -c "import ast, glob; files = sorted(glob.glob('amazoniaviva/**/*.py', recursive=True) + glob.glob('autenticacion/**/*.py', recursive=True)); [ast.parse(open(f, encoding='utf-8').read(), filename=f) for f in files]; print(f'AST OK: {len(files)}')"
   ```
2. **Django & Security Suite (in CI / Docker runtime with PostgreSQL & requirements installed)**:
   ```bash
   python manage.py check
   python manage.py makemigrations --check --dry-run
   DEBUG=false python manage.py check --deploy --tag security --fail-level WARNING
   python manage.py test autenticacion --noinput
   ```
3. **Invalidation Conditions**:
   - `ImagenesPerfilTests` failing if dummy `b'x' * tamano` bytes are not updated to valid PNG bytes.
   - `makemigrations --check --dry-run` failing if `0023_detalles_venta_entregado_en.py` is omitted or mismatched with `models.py`.
   - Any test in `SecurityTests`, `OperationalPaymentFilterTests`, `TimezoneBogotaTests`, `LiquidacionP006Tests`, `DataIntegrityAndReportsTests`, or new M6a tests failing.
   - `git rev-parse main` != `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`.
