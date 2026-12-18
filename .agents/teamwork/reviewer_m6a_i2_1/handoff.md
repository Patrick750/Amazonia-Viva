# Hard Handoff Report — `reviewer_m6a_i2_1` (`M6a_p1_backend_ops` Iteration 2 Review & Adversarial Critique)

- **Type**: Hard Handoff
- **Milestone**: `M6a_p1_backend_ops` (Iteration 2, Step c — 1st Independent Review)
- **Timestamp (UTC)**: `2026-12-12T15:29:00Z`
- **Verdict**: **REQUEST_CHANGES**
- **Active Branch**: `docs/mej-005-pagos`
- **Protected Branch (`main`)**: `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (verified untouched)
- **Integrity Check**: No integrity violations detected (no hardcoded test results, no dummy/facade implementations, no fabricated verification outputs; `worker_m6a_i2` accurately reported missing `django`/`rest_framework`/`openpyxl` packages in the host environment).

---

## Review Summary

**Verdict**: **REQUEST_CHANGES**

`worker_m6a_i2` cleanly resolved **all three** Iteration 1 findings (`DetalleFeedbackHardeningTests` duplicate `ExperienciaCalificacion` crash, `DeploySecuritySettingsTests` `security.W009` single-char `SECRET_KEY`, and `CredentialsThrottle.get_ident` leftmost-XFF `ValueError` fallback), as well as the Iteration 2 `request.data` dict/scalar/getlist guards, int32 overflow bounds, OOXML corrupted-XML 400 handling, `CargaMasivaProductosAPIView.get` `wb.close()` cleanup, `frontend_project/Dockerfile` PID `sed` order, and `documentacion/despliegue-y-operacion.md` notes, while strictly respecting all ownership boundaries.

However, adversarial execution of `CredentialsThrottle.get_ident` logic in Python uncovered **one remaining deterministic CI test failure** in `autenticacion/tests.py` (pre-existing from Iteration 1 and still present in Iteration 2):

1. **[Critical] `EndpointValidationAndCarryForwardTests.test_credentials_throttle_trusted_proxy_ip_extraction` fails deterministically on `REMOTE_ADDR='203.0.113.5'`** (`autenticacion/tests.py:4009-4010` vs `autenticacion/throttles.py:61`): in Python `ipaddress` (both Python 3.12 used in CI/Docker and Python 3.14 on host), `203.0.113.0/24` (`TEST-NET-3`, RFC 5737) is listed in `_IPv4Constants._private_networks`, so `ipaddress.ip_address('203.0.113.5').is_private` is **`True`** (and `is_global` is **`False`**). Consequently, `throttle.get_ident(req_public)` treats `'203.0.113.5'` as a private/trusted proxy, extracts `HTTP_X_FORWARDED_FOR='1.2.3.4'`, and fails `self.assertEqual('1.2.3.4', '203.0.113.5')` with `AssertionError`!

---

## 1. Observation

### 1.1 Local Verification Commands Executed (Verbatim)
1. `git rev-parse main` → `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (exit `0`)
2. `git branch --show-current` → `docs/mej-005-pagos` (exit `0`)
3. `python3 scripts/versionamiento.py check` → `Versión consistente: 5.28.1` (exit `0`)
4. `python3 -m unittest discover -s tests -v` → `Ran 22 tests in 3.305s` / `OK` (exit `0`)
5. Python AST parse across all non-scratch `.py` files → `AST_OK: 80` (exit `0`)
6. `git diff --stat -- VERSION CHANGELOG.md frontend_project/package.json frontend_project/package-lock.json` → empty (exit `0`)
7. `head -n 5 README.md` → `Versión: **5.28.1**` at line 3 (exit `0`)
8. Adversarial `ipaddress` probe (`python3 -c`):
   ```
   Python 3.14.10
   203.0.113.5 is_private= True is_loopback= False is_global= False
   198.51.100.20 is_private= True is_loopback= False is_global= False
   1.2.3.4 is_private= False is_loopback= False is_global= True
   8.8.8.8 is_private= False is_loopback= False is_global= True
   172.18.0.10 is_private= True is_loopback= False is_global= False
   ::1 is_private= True is_loopback= True is_global= False
   2001:db8::1 is_private= True is_loopback= False is_global= False
   ```
   - `inspect.getsource(ipaddress._IPv4Constants)` confirms `IPv4Network('203.0.113.0/24')` is in `_private_networks` (identical in Python 3.12 per CPython `ipaddress` specification).
   - Executing `_parse_ip` + `get_ident` on `REMOTE_ADDR='::ffff:203.0.113.5', HTTP_X_FORWARDED_FOR='1.2.3.4', TRUSTED_PROXY_COUNT=1` failed `assert get_ident(...) == '203.0.113.5'` because it returned `'1.2.3.4'`.

### 1.2 Direct File Observations

1. **Deterministic Test Failure — `autenticacion/tests.py:4009-4010` vs `autenticacion/throttles.py:61`**:
   - `autenticacion/throttles.py:61`:
     ```python
     61:         if isinstance(xff, str) and xff and trusted_proxies > 0 and (remote_ip.is_private or remote_ip.is_loopback):
     ```
   - `autenticacion/tests.py:4009-4010`:
     ```python
     4009:         req_public = rf.post('/api/login/', REMOTE_ADDR='203.0.113.5', HTTP_X_FORWARDED_FOR='1.2.3.4')
     4010:         self.assertEqual(throttle.get_ident(req_public), '203.0.113.5')
     ```
   - Because `'203.0.113.5'` is in RFC 5737 `203.0.113.0/24`, `remote_ip.is_private` is `True` in Python 3.12 and 3.14, so `get_ident(req_public)` returns `'1.2.3.4'` instead of `'203.0.113.5'`.

2. **Verified Iteration 2 Fixes in `autenticacion/tests.py`**:
   - Line `6`: `from unittest.mock import MagicMock, patch`.
   - `DetalleFeedbackHardeningTests` (`3641-3717`):
     - `test_future_tour_rejected_past_tour_promoted_and_duplicate_rows_safe` (`3641-3685`): creates zero duplicate `ExperienciaCalificacion` rows directly; executes two sequential `POST /api/experiencias/{det_pas.pk}/feedback/` requests (`2` -> `'2.00'`, then `4` -> `'4.00'`, asserting `count() == 1` and `det_pas.estado == 'Realizado'`).
     - `test_legacy_duplicate_queryset_cleaned_safely` (`3687-3717`): creates one real `cal_keep`, uses `with patch.object(ExperienciaCalificacion.objects, 'select_for_update', return_value=mock_select):` (`mock_qs.first.return_value = cal_keep`, `mock_qs.count.return_value = 2`), asserts `mock_qs.exclude.assert_called_once_with(pk=cal_keep.pk)`, `mock_qs.exclude.return_value.delete.assert_called_once_with()`, `cal_keep.refresh_from_db()` (`5`, `'Consolidado'`), and `count() == 1`. Verified `_update_package_rating` (`vistas_experiencias.py:275-289`) uses `ExperienciaCalificacion.objects.filter(...)` directly without calling `select_for_update`, and `with patch.object(...)` guarantees no leaked patch state.
   - `UploadZipAndExcelValidationTests.test_carga_masiva_productos_and_paquetes_hardening` (`3902-3959`):
     - Matches exact routes in `autenticacion/urls.py:51,53` (`/api/pack/carga-masiva/`, `/api/productos/carga-masiva/`).
     - Corrupted OOXML (`[Content_Types].xml` + `xl/workbook.xml = b'<broken'`) passes `validar_xlsx_zip_seguro` (`uploads.py:138`) and hits `openpyxl.load_workbook`, triggering `ET.ParseError` -> HTTP `400`.
     - `2147483648` overflow rows on `capacidad` and `stock` return HTTP `200` with `creados == 0` and `len(errores) == 1`.
   - `EndpointValidationAndCarryForwardTests.test_credentials_throttle_trusted_proxy_ip_extraction` (`4000-4047`):
     - All other 8 cases (`req_trusted`, `req_bad_left`, `req_bad_right`, `req_ipv6`, `req_zero`, `req_neg`, `req_two_ok`, `req_two_bad`) match `_parse_ip` + `get_ident` behavior cleanly.
   - `EndpointValidationAndCarryForwardTests.test_non_dict_and_carry_forward_validations` (`4073-4098`):
     - `POST /api/createnewpack/` (`urls.py:47`), `PUT /api/updatepack/{pk}/` (`urls.py:48`), `POST /api/productos/` (`urls.py:52`), `PUT /api/productos/{pk}/` (`urls.py:54`), and `POST /api/venta/procesar/` (`urls.py:72`, under `override_settings(CHECKOUT_MODE='demo')`) all match exact routes and return `400` on `['bad']`.
     - `PUT /api/productos/{self.producto.pk}/` with JSON `{'imagenes_eliminar': [999999]}` matches `ProductoDetalleAPIView.put` (`views_productos.py:103`) and `ProductoSerializer.update` (`serializers_productos.py:93-102`), returning `200`.
   - `DeploySecuritySettingsTests` (`4152-4171`):
     - Line `4160`: `SECRET_KEY='test-deploy-secret-key-with-distinct-chars-0123456789-abcdef'` (`len == 60 >= 50`, `len(set) == 25 >= 5`, no `'django-insecure-'` prefix), passing `security.W009` and all `security.W*`/`E*` checks.

3. **Verified `autenticacion/throttles.py:43-69`**:
   - `_parse_ip(raw)` unwraps `ipv4_mapped` (`::ffff:172.18.0.10` -> `172.18.0.10`).
   - `get_ident(request)` handles empty/malformed `REMOTE_ADDR`, skips XFF when `TRUSTED_PROXY_COUNT <= 0`, ignores malformed leftmost hops outside `candidates[-trusted_proxies:]`, falls back to normalized `str(remote_ip)` when any hop in `candidates[-trusted_proxies:]` is malformed, and normalizes IPv6 (`2001:0db8:...` -> `2001:db8::1`).

4. **Verified `autenticacion/views.py`, `autenticacion/views_productos.py`, `autenticacion/compras.py`**:
   - `NewPack.post` (`views.py:415-420`) & `UpdatePack.put` (`views.py:445-458`): `isinstance(request.data, dict)` returns `400`, scalar `nombre_val` rejects `bool`, `list`, `dict` before `nombre__iexact`.
   - `ProcesarPagoView.post` (`views.py:2117-2118`) & `procesar_compra` (`compras.py:86-87`): `isinstance(..., dict)` guards return `400` / raise `ValidationError`.
   - `ProductosAPIView.post` (`views_productos.py:61-67`) & `ProductoDetalleAPIView.put` (`views_productos.py:98-103`): `isinstance(request.data, dict)` returns `400`, and `request.data.getlist(key) if hasattr(request.data, 'getlist') else request.data.get(key)` supports both `QueryDict` (multipart) and `dict` (JSON).
   - `CargaMasivaProductosAPIView.get` (`views_productos.py:136-173`): wrapped in `try ... finally: wb.close()`, bare `except:` replaced with `except Exception:`.
   - Int32 upper bound `> 2147483647` enforced on `capacidad` (`views.py:768`) and `stock` (`views_productos.py:242`).
   - Corrupted `.xlsx` handling (`views.py:960-997`, `views_productos.py:338-375`): `try ... finally: wb.close()`, re-raises `(Http404, APIException)`, returns HTTP `400` on `(InvalidFileException, zipfile.BadZipFile, ET.ParseError, KeyError, ValueError, TypeError, EOFError, OSError)`. (`requirements.txt` uses `openpyxl==3.1.2` without `lxml`/`defusedxml`, so stdlib `ET.ParseError` is the active XML exception.)

5. **Verified Iteration 1 Intact & Ownership Boundaries**:
   - `CatalogoTours` (`views.py:1026-1150`) and `CatalogoProductos` (`views.py:1215-1280+`) preserved intact.
   - `frontend_project/Dockerfile:40` orders `s|/var/run/nginx.pid|/tmp/nginx.pid|g; s|/run/nginx.pid|/tmp/nginx.pid|g`.
   - `documentacion/despliegue-y-operacion.md:44-46` documents `VITE_API_URL` ↔ `nginx.conf` `connect-src` parity and `DOCKER_USERNAME == patrick190`.
   - `VERSION`, `CHANGELOG.md`, `frontend_project/package.json`, `frontend_project/package-lock.json`, `README.md` line 3, and `frontend_project/src/**` untouched by `worker_m6a_i2`.

---

## Findings

### [Critical] Finding 1 — `test_credentials_throttle_trusted_proxy_ip_extraction` fails deterministically on `REMOTE_ADDR='203.0.113.5'`
- **What**: `req_public = rf.post('/api/login/', REMOTE_ADDR='203.0.113.5', HTTP_X_FORWARDED_FOR='1.2.3.4')` expects `throttle.get_ident(req_public) == '203.0.113.5'`.
- **Where**: `autenticacion/tests.py:4009-4010` (interacting with `autenticacion/throttles.py:61`).
- **Why**: `203.0.113.0/24` (`TEST-NET-3`, RFC 5737) is in CPython `ipaddress._IPv4Constants._private_networks` (both Python 3.12 and 3.14), so `ipaddress.ip_address('203.0.113.5').is_private` is `True` (`is_global` is `False`). Therefore `CredentialsThrottle.get_ident` enters the `if ... (remote_ip.is_private or remote_ip.is_loopback)` branch, parses `HTTP_X_FORWARDED_FOR='1.2.3.4'`, and returns `'1.2.3.4'` instead of `'203.0.113.5'`, causing a deterministic `AssertionError` in CI (`python manage.py test autenticacion --noinput`).
- **Suggestion**:
  1. Update `autenticacion/tests.py:4009-4010` to use a genuinely globally-routable public IP (`is_global=True, is_private=False, is_loopback=False`) such as `'8.8.8.8'` or `'93.184.216.34'`.
  2. Optionally (defense in depth in `autenticacion/throttles.py`), define explicit trusted proxy networks (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `127.0.0.0/8`, `169.254.0.0/16`, `::1/128`, `fc00::/7`, `fe80::/10`) via `_is_trusted_proxy_ip(ip)` instead of `ip.is_private or ip.is_loopback`, so non-routable documentation/benchmarking ranges (`192.0.2.0/24`, `198.51.100.0/24`, `203.0.113.0/24`, `198.18.0.0/15`, `2001:db8::/32`) are never treated as trusted reverse proxies.

---

## Adversarial Challenge Report

**Overall risk assessment**: **MEDIUM** (High for CI test pass until Finding 1 is fixed; Low for production backend logic once fixed)

| # | Severity | Assumption Challenged | Attack / Failure Scenario | Blast Radius | Mitigation |
|---|---|---|---|---|---|
| 1 | **Critical** | RFC 5737 `203.0.113.5` has `is_private == False` in Python `ipaddress` | `test_credentials_throttle_trusted_proxy_ip_extraction` sends `REMOTE_ADDR='203.0.113.5'` + `HTTP_X_FORWARDED_FOR='1.2.3.4'`; `ipaddress.is_private` is `True` -> returns `'1.2.3.4'` | Deterministic `AssertionError` failing `manage.py test autenticacion` in CI | Use `'8.8.8.8'` / `'93.184.216.34'` in `tests.py:4009-4010` (and optionally explicit proxy CIDRs in `throttles.py`) |
| 2 | **Low** | `ipaddress.is_private` covers CGNAT `100.64.0.0/10` or excludes `TEST-NET` | Reverse proxy on `100.64.x.x` (`is_private=False`) wouldn't unwrap XFF, whereas `203.0.113.5` (`is_private=True`) would | Minimal in Docker/Nginx (`172.x`/`10.x`/`127.0.0.1`), surprises tests using RFC 5737 IPs | Explicit trusted proxy CIDR helper in `throttles.py` if desired |

### Verified Claims (`worker_m6a_i2`)
- `DetalleFeedbackHardeningTests` (`3641-3717`) fixes duplicate `ExperienciaCalificacion` crash cleanly without leaked mocks → **PASS** (verified by code & `vistas_experiencias.py` inspection)
- `DeploySecuritySettingsTests` (`4160`) satisfies `security.W009` and all `security.W*`/`E*` checks → **PASS** (verified: 60 chars, 25 unique chars, no `django-insecure-` prefix)
- `UploadZipAndExcelValidationTests` (`3902-3959`) + bulk `views.py`/`views_productos.py` guards → **PASS** (verified against `uploads.py`, `urls.py`, `requirements.txt`)
- `EndpointValidationAndCarryForwardTests.test_non_dict_and_carry_forward_validations` (`4073-4098`) + `views.py`/`views_productos.py`/`compras.py` → **PASS**
- `CredentialsThrottle` (`throttles.py:43-69`) leftmost/rightmost XFF & `ipv4_mapped` & IPv6 & `TRUSTED_PROXY_COUNT <= 0` → **PASS**
- `EndpointValidationAndCarryForwardTests.test_credentials_throttle_trusted_proxy_ip_extraction` (`4000-4047`) → **FAIL** at lines `4009-4010` (`203.0.113.5` `is_private=True`)
- `git rev-parse main`, `git branch --show-current`, `versionamiento.py check`, `unittest discover -s tests`, AST parse (`80` files), ownership boundaries → **PASS**

---

## 2. Logic Chain

1. From Observation 1.1(8) and 1.2(1), CPython `ipaddress` classifies `203.0.113.0/24` inside `_IPv4Constants._private_networks`, making `ipaddress.ip_address('203.0.113.5').is_private == True` in both Python 3.12 (CI/Docker) and Python 3.14 (host).
2. Because `autenticacion/throttles.py:61` gates XFF trust on `(remote_ip.is_private or remote_ip.is_loopback)` and `autenticacion/tests.py:4009` uses `REMOTE_ADDR='203.0.113.5'` with `HTTP_X_FORWARDED_FOR='1.2.3.4'`, `CredentialsThrottle.get_ident` returns `'1.2.3.4'` instead of `'203.0.113.5'`.
3. Therefore `autenticacion/tests.py:4010` will deterministically raise `AssertionError` when `python manage.py test autenticacion --noinput` runs in CI, requiring `REQUEST_CHANGES` even though all other Iteration 2 fixes in `DetalleFeedbackHardeningTests`, `DeploySecuritySettingsTests`, `throttles.py`, `views.py`, `views_productos.py`, `compras.py`, `frontend_project/Dockerfile`, and `despliegue-y-operacion.md` are sound.

---

## 3. Caveats

- **Django / DRF / OpenPyXL Runtime Absent in Host Sandbox**: `django`, `rest_framework`, and `openpyxl` are not installed in `/usr/bin/python3` on this host, so `manage.py check`, `makemigrations --check --dry-run`, `check --deploy`, and `manage.py test autenticacion --noinput` could not be executed live here; they were verified via static inspection and isolated Python 3.14 execution of `ipaddress` and `SECRET_KEY` invariants.

---

## 4. Conclusion

Issue verdict **REQUEST_CHANGES**. Before `M6a_p1_backend_ops` can be approved:
1. Fix `autenticacion/tests.py:4009-4010` to use a genuinely globally-routable IP (`is_global=True, is_private=False`), e.g., `REMOTE_ADDR='8.8.8.8'` (or `'93.184.216.34'`), and optionally add a regression assertion in `test_credentials_throttle_trusted_proxy_ip_extraction` if `autenticacion/throttles.py` is narrowed to explicit private/loopback/link-local/ULA proxy networks.

---

## 5. Verification Method

After the fix is applied, verify via:
1. **Local checks**:
   ```bash
   git rev-parse main                                  # expect: 8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7
   git branch --show-current                           # expect: docs/mej-005-pagos
   python3 scripts/versionamiento.py check             # expect: Versión consistente: 5.28.1
   python3 -m unittest discover -s tests -v            # expect: Ran 22 tests ... OK
   python3 -B -c "import ast, pathlib; files = sorted(p for p in pathlib.Path('.').rglob('*.py') if not any(x in p.parts for x in ('.git','.agents','venv','.venv','scratch')) and 'temp_views_' not in p.name); [ast.parse(p.read_text(encoding='utf-8'), filename=str(p)) for p in files]; print(f'AST_OK: {len(files)}')"
   python3 -c "import ipaddress; ip=ipaddress.ip_address('8.8.8.8'); assert not ip.is_private and not ip.is_loopback and ip.is_global"
   ```
2. **CI / Docker runtime checks (with PostgreSQL & `requirements.txt`)**:
   ```bash
   python manage.py check
   python manage.py makemigrations --check --dry-run
   DEBUG=false python manage.py check --deploy --tag security --fail-level WARNING
   DEBUG=false python manage.py test autenticacion --noinput
   ```
3. **Invalidation Conditions**:
   - `CredentialsThrottle.get_ident` returning `'1.2.3.4'` for the `req_public` test case in `autenticacion/tests.py:4009-4010`.
   - Any failure in `DetalleFeedbackHardeningTests`, `UploadZipAndExcelValidationTests`, `EndpointValidationAndCarryForwardTests`, or `DeploySecuritySettingsTests`.
   - `git rev-parse main` != `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`.
