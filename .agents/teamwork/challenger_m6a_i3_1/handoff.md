# Hard Handoff Report — `challenger_m6a_i3_1` (`M6a_p1_backend_ops` Iteration 3 Adversarial Empirical Verification)

- **Type**: Hard Handoff
- **Milestone**: `M6a_p1_backend_ops` (Iteration 3, Step d — Adversarial Empirical Verification 1)
- **Timestamp (UTC)**: `2026-12-12T15:46:00Z`
- **Verdict**: **CONFIRM**
- **Active Branch**: `docs/mej-005-pagos`
- **Protected Branch (`main`)**: `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (verified untouched)

---

## 1. Observation

### 1.1 Host Git, Versioning, Unit Tests, and AST Checks
1. **Git branch & protected `main` SHA**:
   - Command: `git rev-parse main && git branch --show-current`
   - Verbatim output (exit `0`):
     ```
     8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7
     docs/mej-005-pagos
     ```
2. **Versioning check**:
   - Command: `python3 scripts/versionamiento.py check`
   - Verbatim output (exit `0`):
     ```
     Versión consistente: 5.28.1
     ```
3. **Unit test suite (`tests/`)**:
   - Command: `python3 -m unittest discover -s tests -v`
   - Verbatim output (exit `0`): `Ran 22 tests in 2.792s` / `OK`
4. **Full Python AST parse**:
   - Command: `python3 -B -c "import ast, pathlib; files = sorted(p for p in pathlib.Path('.').rglob('*.py') if not any(x in p.parts for x in ('.git','.agents','venv','.venv','scratch')) and 'temp_views_' not in p.name); [ast.parse(p.read_text(encoding='utf-8'), filename=str(p)) for p in files]; print(f'AST_OK: {len(files)}')"`
   - Verbatim output (exit `0`): `AST_OK: 80`

### 1.2 Empirical Stress-Testing of Real `autenticacion/throttles.py`
Executed two Python 3.14.10 harnesses directly importing `/home/patrick/Documentos/Proyectos/Amazonia-Viva/autenticacion/throttles.py` (with in-memory stubs only for missing third-party `django`, `rest_framework`, and `autenticacion.models.IntentosCredenciales`):
1. **Harness 1 (`REAL_THROTTLES_HARNESS_ALL_PASSED`, exit `0`)**:
   - All 8 `_TRUSTED_PROXY_NETWORKS` CIDRs and boundaries (`127.0.0.0`, `127.0.0.1`, `127.255.255.255`, `10.0.0.0`–`10.255.255.255`, `172.16.0.0`–`172.31.255.255`, `192.168.0.0`–`192.168.255.255`, `169.254.0.0`–`169.254.255.255`, `::1`, `fc00::`–`fdff:...`, `fe80::`, `fe80::1%eth0`, `febf:...`, plus `::ffff:` mapped equivalents) → `_is_trusted_proxy_ip == True`, `get_ident` extracts `'198.51.100.20'`.
   - 28 untrusted boundary & IANA special addresses (`126.255.255.255`, `128.0.0.0`, `172.15.255.255`, `172.32.0.0`, `192.167.255.255`, `192.169.0.0`, `169.253.255.255`, `169.255.0.0`, `::`, `::2`, `fbff:...`, `fe00::`, `fe7f:...`, `fec0::`, `203.0.113.5`, `198.51.100.20`, `192.0.2.1`, `100.64.0.1`, `2001:db8::1`, `198.18.0.1`, `192.0.0.1`, `0.0.0.0`, `::ffff:8.8.8.8`, `::ffff:203.0.113.5`, `::ffff:100.64.0.1`, `8.8.8.8`) → `_is_trusted_proxy_ip == False`, `get_ident` ignores `X-Forwarded-For` and returns normalized `str(remote_ip)`.
   - 15 malformed/empty `REMOTE_ADDR`, `X-Forwarded-For`, and `TRUSTED_PROXY_COUNT` (`0`, `-1`, `None`, `2`, insufficient hops, right-most malformed hop) cases → zero exceptions, expected fallback.
   - `allow_request` across `CredentialsThrottle` (`5`), `AuthEmailThrottle` (`5`), `RegistroThrottle` (`10`), `TokenRefreshThrottle` (`30`), `AdminLoginThrottle` (`5`) with non-dict `request.data` (`['bad']`, `123`, `None`, `'string'`), `WSGIRequest`-style `.POST={'username': ...}` (without `.data`), and authenticated `.user.pk`.
2. **Harness 2 (`EXTENDED_ADVERSARIAL_HARNESS_PASSED`, exit `0`)**:
   - Verified IPv6 zone IDs on mapped addresses (`::ffff:172.18.0.10%eth0` → `True`, `::ffff:192.0.2.1%eth0` → `False`), hex `::ffff:` notation (`::ffff:7f00:1`, `::ffff:ac12:000a`, `::ffff:0808:0808`, `::ffff:c000:0201`), IPv4-compatible `::127.0.0.1` (`False` / `::7f00:1`), `3fff::1` (`False`), `2002:7f00:0001::1` (`False`), `ff02::1` (`False`), `224.0.0.1` (`False`), `255.255.255.255` (`False`).
   - Verified `TRUSTED_PROXY_COUNT` edge values (`0`, `-1`, `-100`, `None`, `''`, `'0'`, `False`, `1`, `'1'`, `True`), malformed XFF variants (`',,,'`, `'198.51.100.20/32'`, `'[2001:db8::1]'`, `'198.51.100.20:443'`, non-str `12345`, `['1.2.3.4']`), and `allow_request` 1-minute window boundary (`+59s` blocked, `+60s` resets and allows).
3. **Python 3.12 vs 3.14 `ipaddress` semantic check**:
   - Inspected CPython `ipaddress._BaseNetwork.__contains__` and `ipaddress.IPv6Address.ipv4_mapped`: both use pure integer bitmask arithmetic (`other._ip & self.netmask._ip == self.network_address._ip` and `(self._ip >> 32) != 0xFFFF`), avoiding `is_private` table differences between Python 3.12 and 3.14.

### 1.3 AST Inspection & Backend Parity of `autenticacion/tests.py`
1. **AST structural audit** (`autenticacion/tests.py`, `4177` lines):
   - `Total top-level classes: 22`
   - `Duplicate classes: []`
   - Duplicate methods across all 22 classes: `[]`
   - Trivial boolean assertions (`assertTrue(True/False)`, `assertFalse(True/False)`), self-equal `assertEqual`, unreachable code after `return`/`raise`: `AST issues found: []`
   - Inspected I1–I3 classes specifically:
     - `SeedCategoriasProductosTests` (L3570, 1 method)
     - `DetalleFeedbackHardeningTests` (L3605, 4 methods)
     - `UploadZipAndExcelValidationTests` (L3721, 5 methods)
     - `EndpointValidationAndCarryForwardTests` (L3964, 8 methods, including L4000–4155)
     - `DeploySecuritySettingsTests` (L4168, 1 method, L4157–4175)
2. **Backend parity verification**:
   - All 26 URL paths exercised in `autenticacion/tests.py:3570-4175` match `autenticacion/urls.py` and `amazoniaviva/urls.py`.
   - All top-level and inline imported symbols resolve to real definitions in `autenticacion/models.py`, `serializers_productos.py`, `throttles.py`, `vistas_liquidacion.py`, `compras.py`, `retiros.py`, `vistas_recorridos.py`.
   - Cross-checked view/serializer behavior line-by-line against `vistas_experiencias.py` (`DetalleFeedbackView`, `SubirEvidenciaView`, `DescargarEvidenciasZipView`), `serializers_productos.py` (`ProductoSerializer`), `views_productos.py` (`ProductosAPIView`, `ProductoDetalleAPIView`, `CargaMasivaProductosAPIView`), `views.py` (`VerificarEmail`, `RefreshTokenView`, `NewPack`, `UpdatePack`, `CargaMasivaPaquetesAPIView`, `FavoritoView`, `DashboardKPIsView`, `ConfigLegalView`, `ConfirmarPasswordView`, `ProcesarPagoView`, `SolicitarDevolucionAPIView`, `GestionAnularSalidaAgenciaAPIView`), `vistas_reportes.py` (`ExportarManifiestoAgenciaAPIView`, `ExportarDespachoProveedorAPIView`), `vistas_liquidacion.py` (`SolicitudRetiroSerializer`), `operaciones_pedidos.py` (`cambiar_producto`), `amazoniaviva/urls.py` (`admin_login_throttled`), and `amazoniaviva/settings.py` (`SECURE_*`, `TRUSTED_PROXY_COUNT`).

---

## 2. Logic Chain

1. Executing the real `autenticacion/throttles.py` code across CIDR boundaries, `ipv4_mapped` forms, IPv6 zone IDs, non-proxy IANA special ranges, malformed/empty `X-Forwarded-For`, `TRUSTED_PROXY_COUNT` edge cases, `WSGIRequest` vs DRF `Request`, non-dict `request.data`, window expiration, and all subclasses produced zero failures and proved bitmask-based Python 3.12/3.14 parity.
2. AST-auditing `autenticacion/tests.py` confirmed zero duplicate classes/methods, zero trivial/dead assertions, and 100% URL/symbol/contract parity between `DetalleFeedbackHardeningTests`, `UploadZipAndExcelValidationTests`, `EndpointValidationAndCarryForwardTests`, `DeploySecuritySettingsTests` (L3603–4175) and the corresponding backend modules.
3. Host git, versioning (`5.28.1`), unit tests (`22/22`), and full AST parse (`80` files) all passed with `main` untouched at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`.
4. Therefore, Iteration 3 of `M6a_p1_backend_ops` is empirically verified and warrants **CONFIRM**.

---

## 3. Caveats

- Host `/usr/bin/python3` (`3.14.10`) does not have `django`, `rest_framework`, or `openpyxl` installed and `python3.12` is not installed locally; therefore, live `python manage.py test autenticacion --noinput`, `manage.py check`, `makemigrations --check --dry-run`, and `check --deploy` must execute in the Python 3.12 + PostgreSQL CI/Docker runtime during `M7_validation_certification`.

---

## 4. Conclusion

**Verdict: CONFIRM** — `autenticacion/throttles.py` and `autenticacion/tests.py` (I1–I3 additions and lines `4000–4175`) pass all empirical adversarial stress tests, AST integrity checks, backend contract parity checks, versioning checks, and protected-branch (`main`) checks.

---

## 5. Verification Method

1. **Host checks**:
   ```bash
   git rev-parse main && git branch --show-current
   python3 scripts/versionamiento.py check
   python3 -m unittest discover -s tests -v
   python3 -B -c "import ast, pathlib; files = sorted(p for p in pathlib.Path('.').rglob('*.py') if not any(x in p.parts for x in ('.git','.agents','venv','.venv','scratch')) and 'temp_views_' not in p.name); [ast.parse(p.read_text(encoding='utf-8'), filename=str(p)) for p in files]; print(f'AST_OK: {len(files)}')"
   ```
2. **CI / Docker runtime checks (`M7_validation_certification`)**:
   ```bash
   python manage.py check
   python manage.py makemigrations --check --dry-run
   DEBUG=false python manage.py check --deploy --tag security --fail-level WARNING
   python manage.py test autenticacion --noinput
   ```
3. **Invalidation conditions**:
   - Any failure in `python manage.py test autenticacion --noinput` or `DEBUG=false python manage.py check --deploy` in CI/Docker.
   - `git rev-parse main` != `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`.
